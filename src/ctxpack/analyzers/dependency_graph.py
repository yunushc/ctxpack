import ast
import sys
from dataclasses import dataclass
from pathlib import Path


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
    """Convert a Python file path into its importable module name."""

    parts = list(file_path.relative_to(root).with_suffix("").parts)

    # Support the common src/ package layout.
    if parts and parts[0] == "src":
        parts = parts[1:]

    # __init__.py represents the package itself.
    if parts and parts[-1] == "__init__":
        parts.pop()

    return ".".join(parts)


def analyze_python_file(file_path: Path, root: Path) -> list[ImportInfo]:
    try:
        source = file_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (OSError, UnicodeError, SyntaxError):
        return []

    relative = file_path.relative_to(root).as_posix()
    imports: list[ImportInfo] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(
                    ImportInfo(
                        source_file=relative,
                        imported_module=alias.name,
                        imported_names=[],
                    )
                )

        elif isinstance(node, ast.ImportFrom):
            imports.append(
                ImportInfo(
                    source_file=relative,
                    imported_module=node.module or "",
                    imported_names=[alias.name for alias in node.names],
                    level=node.level,
                )
            )

    return imports


def _resolve_relative_import(item: ImportInfo, source_module: str) -> str | None:
    """Resolve a relative import to an absolute module name."""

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


def build_dependency_graph(root: Path) -> DependencyGraph:
    root = root.resolve()

    excluded = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".pytest_cache",
        ".ruff_cache",
    }

    python_files = sorted(
        file
        for file in root.rglob("*.py")
        if file.is_file()
        and not any(
            part in excluded or part.endswith(".egg-info") for part in file.relative_to(root).parts
        )
    )

    # Map importable module names to their source files.
    file_map: dict[str, Path] = {}

    for file in python_files:
        module = _module_name(file, root)
        if module:
            file_map[module] = file

    edges: set[tuple[str, str]] = set()
    unresolved: list[ImportInfo] = []
    standard_library: list[ImportInfo] = []
    external: list[ImportInfo] = []

    for file_path in python_files:
        source = file_path.relative_to(root).as_posix()
        source_module = _module_name(file_path, root)

        for item in analyze_python_file(file_path, root):
            target = item.imported_module

            if item.level:
                resolved = _resolve_relative_import(item, source_module)

                if resolved is None:
                    unresolved.append(item)
                    continue

                target = resolved

            candidates: list[str] = []

            if target:
                candidates.append(target)

                # For "from package import module", try package.module first.
                candidates.extend(f"{target}.{name}" for name in item.imported_names if name != "*")

                # Also try parent packages for imports from a package.
                parts = target.split(".")
                candidates.extend(".".join(parts[:index]) for index in range(len(parts) - 1, 0, -1))

            destination = next(
                (file_map[candidate] for candidate in candidates if candidate in file_map),
                None,
            )

            if destination is not None:
                destination_name = destination.relative_to(root).as_posix()

                if source != destination_name:
                    edges.add((source, destination_name))

                continue

            top_level = target.split(".")[0] if target else ""

            if item.level:
                unresolved.append(item)
            elif top_level in sys.stdlib_module_names:
                standard_library.append(item)
            else:
                external.append(item)

    return DependencyGraph(
        files=[file.relative_to(root).as_posix() for file in python_files],
        edges=sorted(edges),
        unresolved_imports=unresolved,
        standard_library_imports=standard_library,
        external_imports=external,
    )
