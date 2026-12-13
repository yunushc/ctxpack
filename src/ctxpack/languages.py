"""Central language and file-type registry used across ctxpack."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    name: str
    extensions: frozenset[str]
    source: bool = True

LANGUAGES = (
    Language("python", frozenset({".py"})),
    Language("javascript", frozenset({".js", ".jsx", ".mjs", ".cjs"})),
    Language("typescript", frozenset({".ts", ".tsx", ".mts", ".cts"})),
    Language("dart", frozenset({".dart"})),
    Language("java", frozenset({".java"})),
    Language("csharp", frozenset({".cs"})),
    Language("web", frozenset({".html", ".css"})),
    Language("sql", frozenset({".sql"})),
    Language("shell", frozenset({".sh", ".ps1", ".bat"})),
)
CONFIG_EXTENSIONS = frozenset({
    ".json", ".toml", ".yaml", ".yml", ".xml", ".ini", ".cfg",
    ".properties", ".gradle", ".kts", ".plist",
})
DOC_EXTENSIONS = frozenset({".md", ".rst", ".txt"})
OTHER_EXTENSIONS = frozenset({".gitignore", ".dockerignore"})

SOURCE_EXTENSIONS = frozenset(ext for language in LANGUAGES for ext in language.extensions)
SUPPORTED_EXTENSIONS = SOURCE_EXTENSIONS | CONFIG_EXTENSIONS | DOC_EXTENSIONS | frozenset({
    ".sh", ".ps1", ".bat", ".gitignore", ".dockerignore"
})
CODE_EXTENSIONS = SOURCE_EXTENSIONS

def language_for_path(path):
    suffix = getattr(path, "suffix", "").lower()
    for language in LANGUAGES:
        if suffix in language.extensions:
            return language.name
    return None

def is_source_path(path):
    return language_for_path(path) is not None
