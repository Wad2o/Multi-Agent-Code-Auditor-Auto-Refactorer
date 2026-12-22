from pathlib import Path

import pytest

from code_auditor.analyzers.bandit.normalize import normalize_bandit_report
from code_auditor.analyzers.bandit.runner import run_bandit
from code_auditor.core.models.finding import Finding
from code_auditor.core.verifier import is_fix_acceptable

pytestmark = pytest.mark.integration

BEFORE = "def read(text):\n    return eval(text)\n"


def scan(root: Path, code: str) -> list[Finding]:
    root.mkdir()
    (root / "a.py").write_text(code, encoding="utf-8")
    return normalize_bandit_report(run_bandit(root, 60), root)


@pytest.mark.parametrize(
    ("after", "expected"),
    [
        ("import ast\n\ndef read(text):\n    return ast.literal_eval(text)\n", True),
        (BEFORE, False),
        ("def read(text):\n    exec(text)\n", False),
    ],
)
def test_is_fix_acceptable(tmp_path: Path, after: str, expected: bool) -> None:
    before_findings = scan(tmp_path / "before", BEFORE)
    after_findings = scan(tmp_path / "after", after)

    assert is_fix_acceptable(before_findings[0], before_findings, after_findings) is expected
