from pathlib import Path

import pytest

from code_auditor.analyzers.bandit.normalize import normalize_bandit_report
from code_auditor.analyzers.bandit.runner import run_bandit

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.mark.integration
def test_run_then_normalize_gives_valid_findings() -> None:
    root = FIXTURES / "vulnerable_app"
    findings = normalize_bandit_report(run_bandit(root, 30), root)

    assert findings
    assert all(not Path(f.location.file).is_absolute() for f in findings)
    assert all("\\" not in f.location.file for f in findings)
