"""Static, best-effort dependency analysis for supported languages."""
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from ctxpack.languages import SOURCE_EXTENSIONS, language_for_path


@dataclass
class ImportInfo:
    source_file: str
    imported_module: str
    imported_names: list[str]
    level: int = 0

@dataclass
class DependencyGraph:
    files: list[str]
    edges: list[tuple[str, str]]
    unresolved_imports: list[ImportInfo]
    standard_library_imports: list[ImportInfo]
    external_imports: list[ImportInfo]

def _module_name(file_path: Path, root: Path) -> str:
    parts = list(file_path.relative_to(root).with_suffix("").parts)
    if parts and parts[0] == "src":
        parts = parts[1:]
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)

def analyze_python_file(file_path: Path, root: Path) -> list[ImportInfo]:
    try:
        tree = ast.parse(file_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, SyntaxError):
        return []
    relative = file_path.relative_to(root).as_posix()
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(ImportInfo(relative, alias.name, []) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append(ImportInfo(relative, node.module or "",
                                      [alias.name for alias in node.names], node.level))
    return imports

def _resolve_relative_import(item: ImportInfo, source_module: str) -> str | None:
    package = source_module.rpartition(".")[0]
    if not package:
        return None
    parts = package.split(".")
    remove_count = item.level - 1
    if remove_count >= len(parts):
        return None
    if remove_count:
        parts = parts[:-remove_count]
    if item.imported_module:
        parts.extend(item.imported_module.split("."))
    return ".".join(parts)

_PATTERNS = {
    "dart": re.compile(r"""(?:import|export|part)\s+['"]([^'"]+)['"]"""),
    "javascript": re.compile(r"""(?:import\s+(?:.*?\s+from\s+)?|export\s+.*?\s+from\s+|require\s*\()\s*['"]([^'"]+)['"]"""),
    "typescript": re.compile(r"""(?:import\s+(?:.*?\s+from\s+)?|export\s+.*?\s+from\s+|require\s*\()\s*['"]([^'"]+)['"]"""),
    "java": re.compile(r"""\bimport\s+(?:static\s+)?([\w.]+)\s*;"""),
    "csharp": re.compile(r"""\busing\s+([\w.]+)\s*;"""),
}

def _generic_imports(file_path: Path, root: Path, language: str) -> list[ImportInfo]:
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    relative = file_path.relative_to(root).as_posix()
    return [ImportInfo(relative, match, []) for match in _PATTERNS[language].findall(content)]

def _candidate_paths(specifier: str, source: Path, root: Path, language: str):
    candidates = []
    if language == "dart":
        if specifier.startswith("package:"):
            package_path = specifier[len("package:"):]
            # The first path segment is the pub package name; local lib paths
            # begin after it (package:my_app/services/x.dart -> lib/services/x.dart).
            parts = Path(package_path).parts
            if len(parts) > 1:
                candidates.append(root / "lib" / Path(*parts[1:]))
            candidates.append(root / "lib" / package_path)
        elif ":" not in specifier:
            # Dart permits both './file.dart' and 'lib-relative/file.dart'.
            candidates.append(source.parent / specifier)
    elif language in {"javascript", "typescript"} and specifier.startswith("."):
        base = source.parent / specifier
        candidates.append(base)
        for ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json"):
            candidates.append(base.with_suffix(ext))
        for ext in (".ts", ".tsx", ".js", ".jsx"):
            candidates.append(base / ("index" + ext))
    elif language in {"java", "csharp"}:
        dotted = specifier.removeprefix("static ")
        relative = Path(*dotted.split("."))
        candidates.extend([root / relative.with_suffix(".java"),
                           root / relative.with_suffix(".cs")])
        # Also map namespace/package suffixes to a matching source filename.
        candidates.extend(root.rglob(relative.name + (".java" if language == "java" else ".cs")))
    return candidates

def build_dependency_graph(root: Path) -> DependencyGraph:
    root = root.resolve()
    excluded = {".git", ".venv", "venv", "__pycache__", "node_modules",
                ".pytest_cache", ".ruff_cache", ".dart_tool", "build", "dist",
                "target", "bin", "obj"}
    source_files = sorted(
        file for file in root.rglob("*")
        if file.is_file() and not file.is_symlink()
        and file.suffix.lower() in SOURCE_EXTENSIONS
        and not any(part in excluded or part.endswith(".egg-info")
                    for part in file.relative_to(root).parts)
    )
    file_map = {}
    for file in source_files:
        if file.suffix.lower() == ".py":
            file_map[_module_name(file, root)] = file
    edges, unresolved, standard_library, external = set(), [], [], []
    for file_path in source_files:
        relative = file_path.relative_to(root).as_posix()
        language = language_for_path(file_path)
        if language == "python":
            imports = analyze_python_file(file_path, root)
            source_module = _module_name(file_path, root)
            for item in imports:
                target = item.imported_module
                if item.level:
                    target = _resolve_relative_import(item, source_module) or ""
                    if not target:
                        unresolved.append(item)
                        continue
                candidates = [target] if target else []
                candidates.extend(f"{target}.{name}" for name in item.imported_names if name != "*")
                parts = target.split(".") if target else []
                candidates.extend(".".join(parts[:i]) for i in range(len(parts)-1, 0, -1))
                destination = next((file_map[c] for c in candidates if c in file_map), None)
                if destination and destination != file_path:
                    edges.add((relative, destination.relative_to(root).as_posix()))
                elif target and not item.level:
                    top = target.split(".")[0]
                    (standard_library if top in sys.stdlib_module_names else external).append(item)
                else:
                    unresolved.append(item)
            continue
        if language not in _PATTERNS:
            continue
        for item in _generic_imports(file_path, root, language):
            specifier = item.imported_module
            resolved = None
            for candidate in _candidate_paths(specifier, file_path, root, language):
                try:
                    candidate = candidate.resolve()
                    if candidate.is_file() and candidate.is_relative_to(root):
                        resolved = candidate
                        break
                except (OSError, ValueError):
                    continue
            if resolved and resolved != file_path:
                edges.add((relative, resolved.relative_to(root).as_posix()))
            elif language == "dart" and (specifier.startswith(("dart:", "package:"))):
                continue
            elif specifier.startswith(".") or language in {"java", "csharp"}:
                unresolved.append(item)
            else:
                external.append(item)
    return DependencyGraph(
        files=[file.relative_to(root).as_posix() for file in source_files],
        edges=sorted(edges),
        unresolved_imports=unresolved,
        standard_library_imports=standard_library,
        external_imports=external,
    )
