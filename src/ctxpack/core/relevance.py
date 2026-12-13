import re
from dataclasses import dataclass
from pathlib import Path

from ctxpack.analyzers.dependency_graph import DependencyGraph
from ctxpack.analyzers.git_analyzer import analyze_git_history
from ctxpack.core.scanner import ScannedFile
from ctxpack.languages import CODE_EXTENSIONS, CONFIG_EXTENSIONS, DOC_EXTENSIONS

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "the", "to", "with", "fix",
    "bug", "issue", "update", "change", "improve", "analyze",
}

@dataclass
class ScoredFile:
    path: str
    size: int
    task_score: float
    dependency_score: float
    git_score: float
    file_type_score: float
    centrality_score: float
    total_score: float

def _words(value: str) -> set[str]:
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value)
    tokens = re.findall(r"[a-zA-Z0-9]+", value.lower())
    aliases = {
        "authentication": "auth", "authenticate": "auth",
        "authenticated": "auth", "authenticating": "auth",
        "diagnosis": "diagnose", "diagnostic": "diagnose",
        "vehicles": "vehicle", "cars": "car",
    }
    return {aliases.get(word, word) for word in tokens
            if len(word) > 1 and word not in STOP_WORDS}

def _task_score(root: Path, file: ScannedFile, task_words: set[str]) -> float:
    if not task_words:
        return 0.0
    path_words = _words(file.path)
    path_matches = task_words & path_words
    try:
        content = (root / file.path).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        content = ""
    content_matches = task_words & _words(content)
    path_ratio = len(path_matches) / len(task_words)
    content_ratio = len(content_matches) / len(task_words)
    # Path matches are more discriminative; content provides supporting evidence.
    return min(100.0, path_ratio * 70.0 + content_ratio * 30.0)

def _file_type_score(file_path: Path) -> float:
    suffix = file_path.suffix.lower()
    if suffix in CODE_EXTENSIONS:
        return 100.0
    if suffix in CONFIG_EXTENSIONS:
        return 80.0
    if suffix in DOC_EXTENSIONS:
        return 40.0
    return 50.0

def _dependency_scores(files, graph, task_scores):
    relevant_files = {path for path, score in task_scores.items() if score > 0}
    scores = {file.path: 0.0 for file in files}
    for source, target in graph.edges:
        if source in relevant_files:
            scores[target] = 100.0
        if target in relevant_files:
            scores[source] = 100.0
    for path in relevant_files:
        if path in scores:
            scores[path] = 100.0
    return scores

def _centrality_scores(files, graph):
    degrees = {file.path: 0 for file in files}
    for source, target in graph.edges:
        if source in degrees:
            degrees[source] += 1
        if target in degrees:
            degrees[target] += 1
    max_degree = max(degrees.values(), default=0)
    if max_degree == 0:
        return {path: 0.0 for path in degrees}
    return {path: degree / max_degree * 100.0 for path, degree in degrees.items()}

def score_files(root: Path, files: list[ScannedFile], task: str,
                graph: DependencyGraph) -> list[ScoredFile]:
    root = root.resolve()
    task_words = _words(task)
    task_scores = {file.path: _task_score(root, file, task_words) for file in files}
    dependency_scores = _dependency_scores(files, graph, task_scores)
    git_scores = analyze_git_history(root, files)
    centrality_scores = _centrality_scores(files, graph)
    results = []
    for file in files:
        task_value = task_scores[file.path]
        dependency_value = dependency_scores[file.path]
        git_value = git_scores[file.path]
        file_type_value = _file_type_score(Path(file.path))
        centrality_value = centrality_scores[file.path]
        total = (task_value * 0.40 + dependency_value * 0.25 +
                 git_value * 0.10 + file_type_value * 0.15 +
                 centrality_value * 0.10)
        results.append(ScoredFile(
            path=file.path, size=file.size,
            task_score=round(task_value, 2),
            dependency_score=round(dependency_value, 2),
            git_score=round(git_value, 2),
            file_type_score=round(file_type_value, 2),
            centrality_score=round(centrality_value, 2),
            total_score=round(total, 2),
        ))
    return sorted(results, key=lambda item: (-item.total_score, item.path.lower()))
