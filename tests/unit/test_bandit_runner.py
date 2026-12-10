import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from code_auditor.analyzers.bandit.runner import build_bandit_command, run_bandit
from code_auditor.errors.tools import ToolExecutionError, ToolOutputError, ToolTimeoutError
from code_auditor.repository.files import IGNORED


def completed(stdout: str, returncode: int = 0, stderr: str = "") -> SimpleNamespace:
    return SimpleNamespace(stdout=stdout, stderr=stderr, returncode=returncode)


def test_build_bandit_command_preserves_root_and_excludes_directories() -> None:
    root = Path("a b & c")
    command = build_bandit_command(root)

    assert command[:3] == [sys.executable, "-m", "bandit"]
    assert command[-1] == str(root)
    assert command.count(str(root)) == 1
    assert "--recursive" in command
    assert command[command.index("--format") + 1] == "json"
    exclusions = command[command.index("-x") + 1].split(",")
    assert {str(root / name) for name in IGNORED} <= set(exclusions)
    assert all(isinstance(part, str) and part for part in command)


def test_run_bandit_passes_subprocess_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: list[tuple[list[str], dict[str, object]]] = []

    def fake_run(command: list[str], **kwargs: object) -> SimpleNamespace:
        calls.append((command, kwargs))
        return completed('{"results": []}')

    monkeypatch.setattr("code_auditor.analyzers.bandit.runner.subprocess.run", fake_run)

    assert run_bandit(tmp_path, 5) == {"results": []}
    assert calls[0][0] == build_bandit_command(tmp_path)
    assert calls[0][1] == {
        "capture_output": True,
        "text": True,
        "timeout": 5,
        "check": False,
        "stdin": subprocess.DEVNULL,
    }


def test_run_bandit_chains_timeout(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    timeout = subprocess.TimeoutExpired("bandit", 5)

    def fake_run(*_args: object, **_kwargs: object) -> SimpleNamespace:
        raise timeout

    monkeypatch.setattr("code_auditor.analyzers.bandit.runner.subprocess.run", fake_run)

    with pytest.raises(ToolTimeoutError, match="5") as caught:
        run_bandit(tmp_path, 5)
    assert caught.value.__cause__ is timeout


def test_run_bandit_rejects_exit_code_two(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "code_auditor.analyzers.bandit.runner.subprocess.run",
        lambda *_args, **_kwargs: completed("", returncode=2, stderr="failure"),
    )

    with pytest.raises(ToolExecutionError, match="status 2"):
        run_bandit(tmp_path, 5)


@pytest.mark.parametrize("stdout", ["pas du json", "[]", '{"results": "x"}'])
def test_run_bandit_rejects_invalid_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, stdout: str
) -> None:
    monkeypatch.setattr(
        "code_auditor.analyzers.bandit.runner.subprocess.run",
        lambda *_args, **_kwargs: completed(stdout),
    )

    with pytest.raises(ToolOutputError):
        run_bandit(tmp_path, 5)


def test_run_bandit_bounds_stderr(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        "code_auditor.analyzers.bandit.runner.subprocess.run",
        lambda *_args, **_kwargs: completed("", returncode=2, stderr="x" * 10_000),
    )

    with pytest.raises(ToolExecutionError) as caught:
        run_bandit(tmp_path, 5)
    assert len(str(caught.value)) <= 550


def test_run_bandit_wraps_file_not_found(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    missing = FileNotFoundError("python not found")

    def fake_run(*_args: object, **_kwargs: object) -> SimpleNamespace:
        raise missing

    monkeypatch.setattr("code_auditor.analyzers.bandit.runner.subprocess.run", fake_run)

    with pytest.raises(ToolExecutionError) as caught:
        run_bandit(tmp_path, 5)
    assert caught.value.__cause__ is missing
