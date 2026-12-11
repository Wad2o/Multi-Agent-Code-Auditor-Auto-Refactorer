"""Source-file discovery and directories excluded from repository scans."""

from pathlib import Path

IGNORED = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
    }
)


def collect_source_files(root: Path) -> list[Path]:
    files = []
    for path in root.rglob("*.py"):
        relative_path = path.relative_to(root)
        if any(part in IGNORED for part in relative_path.parts[:-1]):
            continue
        files.append(relative_path)
    return sorted(files)
