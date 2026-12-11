from pathlib import Path

import pytest

from code_auditor.analyzers.bandit.runner import run_bandit

VULNERABLE = "import subprocess\nsubprocess.run('ls', shell=True)\n"


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.mark.integration
def test_vulnerable_app_has_bandit_findings() -> None:
    report = run_bandit(FIXTURES / "vulnerable_app", timeout=30)

    assert isinstance(report, dict)
    assert report["errors"] == []
    assert report["results"]
    assert any(item["test_id"] == "B101" for item in report["results"])


@pytest.mark.integration
def test_clean_app_has_no_bandit_findings() -> None:
    report = run_bandit(FIXTURES / "clean_app", timeout=30)

    assert report["errors"] == []
    assert report["results"] == []


@pytest.mark.integration
def test_nested_venv_source_is_excluded(tmp_path: Path) -> None:
    (tmp_path / "visible.py").write_text("assert True\n", encoding="utf-8")
    venv_source = tmp_path / "nested" / ".venv" / "y.py"
    venv_source.parent.mkdir(parents=True)
    venv_source.write_text("assert True\n", encoding="utf-8")

    report = run_bandit(tmp_path, timeout=30)

    assert any(item["test_id"] == "B101" for item in report["results"])
    assert all(".venv" not in Path(item["filename"]).parts for item in report["results"])


@pytest.mark.integration
def test_missing_directory_is_rejected() -> None:
    with pytest.raises(NotADirectoryError):
        run_bandit(FIXTURES / "missing_app", timeout=30)


@pytest.mark.integration
def test_nested_ignored_directory_is_not_scanned(tmp_path: Path) -> None:
    visible = tmp_path / "app" / "visible.py"
    hidden = tmp_path / "app" / ".venv" / "hidden.py"
    for path in (visible, hidden):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(VULNERABLE)

    report = run_bandit(tmp_path, 30)

    scanned = {Path(r["filename"]).name for r in report["results"]}
    assert "visible.py" in scanned
    assert "hidden.py" not in scanned
