import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from code_auditor.analyzers.bandit.runner import build_bandit_command, run_bandit
from code_auditor.errors.tools import ToolExecutionError, ToolOutputError, ToolTimeoutError

RUN = "code_auditor.analyzers.bandit.runner.subprocess.run"


def completed(stdout: str, returncode: int = 0, stderr: str = "") -> SimpleNamespace:
    return SimpleNamespace(stdout=stdout, stderr=stderr, returncode=returncode)


def make_py(root: Path, relative: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x = 1\n")


def test_command_has_one_element_per_file_and_not_the_root() -> None:
    root = Path("a b & c")
    files = [Path("one.py"), Path("sub/two.py")]
    command = build_bandit_command(root, files)

    assert command[:3] == [sys.executable, "-m", "bandit"]
    assert command[-2:] == [str(root / "one.py"), str(root / "sub/two.py")]
    assert str(root) not in command
    assert "-x" not in command
    assert "--recursive" not in command
    assert command[command.index("--format") + 1] == "json"
    assert all(isinstance(part, str) and part for part in command)


def test_run_bandit_passes_subprocess_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    make_py(tmp_path, "a.py")
    calls: list[tuple[list[str], dict[str, object]]] = []

    def fake_run(command: list[str], **kwargs: object) -> SimpleNamespace:
        calls.append((command, kwargs))
        return completed('{"results": []}')

    monkeypatch.setattr(RUN, fake_run)

    assert run_bandit(tmp_path, 5) == {"results": []}
    assert calls[0][0] == build_bandit_command(tmp_path, [Path("a.py")])
    assert calls[0][1] == {
        "capture_output": True,
        "text": True,
        "timeout": 5,
        "check": False,
        "stdin": subprocess.DEVNULL,
    }


def test_run_bandit_without_python_files_does_not_launch_bandit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fail(*_args: object, **_kwargs: object) -> SimpleNamespace:
        raise AssertionError("subprocess.run must not be called")

    monkeypatch.setattr(RUN, fail)

    assert run_bandit(tmp_path, 5) == {"results": []}


def test_run_bandit_ignores_files_in_ignored_directories(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    make_py(tmp_path, "app/.venv/hidden.py")

    def fail(*_args: object, **_kwargs: object) -> SimpleNamespace:
        raise AssertionError("subprocess.run must not be called")

    monkeypatch.setattr(RUN, fail)

    assert run_bandit(tmp_path, 5) == {"results": []}


def test_run_bandit_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(NotADirectoryError):
        run_bandit(tmp_path / "does-not-exist", 5)


def test_run_bandit_accepts_exit_code_one(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    make_py(tmp_path, "a.py")
    monkeypatch.setattr(RUN, lambda *_a, **_k: completed('{"results": [{}]}', returncode=1))

    assert run_bandit(tmp_path, 5) == {"results": [{}]}


def test_run_bandit_chains_timeout(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    make_py(tmp_path, "a.py")
    timeout = subprocess.TimeoutExpired("bandit", 5)

    def fake_run(*_args: object, **_kwargs: object) -> SimpleNamespace:
        raise timeout

    monkeypatch.setattr(RUN, fake_run)

    with pytest.raises(ToolTimeoutError, match="5") as caught:
        run_bandit(tmp_path, 5)
    assert caught.value.__cause__ is timeout


def test_run_bandit_rejects_exit_code_two(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    make_py(tmp_path, "a.py")
    monkeypatch.setattr(RUN, lambda *_a, **_k: completed("", returncode=2, stderr="failure"))

    with pytest.raises(ToolExecutionError, match="status 2"):
        run_bandit(tmp_path, 5)


@pytest.mark.parametrize("stdout", ["pas du json", "[]", '{"results": "x"}'])
def test_run_bandit_rejects_invalid_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, stdout: str
) -> None:
    make_py(tmp_path, "a.py")
    monkeypatch.setattr(RUN, lambda *_a, **_k: completed(stdout))

    with pytest.raises(ToolOutputError):
        run_bandit(tmp_path, 5)


def test_run_bandit_bounds_stderr(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    make_py(tmp_path, "a.py")
    monkeypatch.setattr(RUN, lambda *_a, **_k: completed("", returncode=2, stderr="x" * 10_000))

    with pytest.raises(ToolExecutionError) as caught:
        run_bandit(tmp_path, 5)
    assert len(str(caught.value)) <= 550


def test_run_bandit_wraps_os_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    make_py(tmp_path, "a.py")
    missing = FileNotFoundError("python not found")

    def fake_run(*_args: object, **_kwargs: object) -> SimpleNamespace:
        raise missing

    monkeypatch.setattr(RUN, fake_run)

    with pytest.raises(ToolExecutionError) as caught:
        run_bandit(tmp_path, 5)
    assert caught.value.__cause__ is missing
