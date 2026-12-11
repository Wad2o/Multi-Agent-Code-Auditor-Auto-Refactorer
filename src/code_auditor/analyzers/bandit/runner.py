import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from code_auditor.errors.tools import (
    ToolExecutionError,
    ToolOutputError,
    ToolTimeoutError,
)
from code_auditor.repository.files import collect_source_files


def build_bandit_command(root: Path, files: list[Path]) -> list[str]:
    return [
        sys.executable,
        "-m",
        "bandit",
        "--format",
        "json",
        "-q",
        *[str(root / file) for file in files],
    ]


def run_bandit(root: Path, timeout: float) -> dict[str, Any]:
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")
    files = collect_source_files(root)
    if not files:
        return {"results": []}
    try:
        result = subprocess.run(
            build_bandit_command(root, files),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as exc:
        raise ToolTimeoutError(f"Bandit timed out after {timeout} seconds") from exc
    except OSError as exc:
        raise ToolExecutionError(f"Could not run Bandit: {exc}") from exc

    if result.returncode not in (0, 1):
        raise ToolExecutionError(
            f"Bandit exited with status {result.returncode}: {result.stderr.strip()[:500]}"
        )

    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ToolOutputError("Bandit returned invalid JSON") from exc

    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise ToolOutputError("Bandit JSON must contain a results list")

    return report
