from pathlib import Path

import pytest

from code_auditor.analyzers.bandit.runner import run_bandit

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
def test_missing_directory_is_rejected() -> None:
    with pytest.raises(NotADirectoryError):
        run_bandit(FIXTURES / "missing_app", timeout=30)
