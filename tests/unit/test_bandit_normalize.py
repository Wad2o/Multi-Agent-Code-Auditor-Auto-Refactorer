from pathlib import Path
from typing import Any

import pytest

from code_auditor.analyzers.bandit.normalize import (
    normalize_bandit_finding,
    normalize_bandit_report,
)
from code_auditor.core.models.finding import Confidence, Severity, Tool
from code_auditor.errors.tools import ToolOutputError


def raw_entry(root: Path, **overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "code": "1 def f(v):\n2     assert v > 0\n3     return v\n",
        "col_offset": 4,
        "end_col_offset": 20,
        "filename": str(root / "pkg" / "validation.py"),
        "issue_confidence": "HIGH",
        "issue_cwe": {"id": 703, "link": "https://cwe.mitre.org/data/definitions/703.html"},
        "issue_severity": "LOW",
        "issue_text": "Use of assert detected.",
        "line_number": 2,
        "line_range": [2],
        "test_id": "B101",
        "test_name": "assert_used",
    }
    return {**base, **overrides}


def test_valid_entry_maps_every_field(tmp_path: Path) -> None:
    finding = normalize_bandit_finding(raw_entry(tmp_path), tmp_path)

    assert finding.tool == Tool.BANDIT
    assert finding.rule_id == "B101"
    assert finding.category == "assert_used"
    assert finding.severity == Severity.LOW
    assert finding.confidence == Confidence.HIGH
    assert finding.location.file == "pkg/validation.py"
    assert finding.location.start_line == 2
    assert finding.location.start_column == 5  # col_offset 4 + 1
    assert finding.location.end_column == 21  # end_col_offset 20 + 1
    assert finding.symbol_id is None
    assert len(finding.fingerprint) == 64


def test_relative_filename_is_resolved_against_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    raw = raw_entry(tmp_path, filename="pkg/validation.py")
    assert normalize_bandit_finding(raw, tmp_path).location.file == "pkg/validation.py"


def test_file_outside_root_raises(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    raw = raw_entry(root, filename=str(tmp_path / "elsewhere.py"))
    with pytest.raises(ToolOutputError):
        normalize_bandit_finding(raw, root)


@pytest.mark.parametrize(
    "key",
    [
        "test_id",
        "test_name",
        "issue_text",
        "issue_severity",
        "issue_confidence",
        "filename",
        "line_number",
        "col_offset",
    ],
)
def test_missing_required_key_raises(tmp_path: Path, key: str) -> None:
    raw = raw_entry(tmp_path)
    del raw[key]
    with pytest.raises(ToolOutputError, match=key):
        normalize_bandit_finding(raw, tmp_path)


def test_unknown_severity_raises_without_leaking_code(tmp_path: Path) -> None:
    raw = raw_entry(tmp_path, issue_severity="EXTREME", code="2 SECRET_TOKEN = 'x'\n")
    with pytest.raises(ToolOutputError) as caught:
        normalize_bandit_finding(raw, tmp_path)
    assert "SECRET_TOKEN" not in str(caught.value)


def test_fingerprint_ignores_line_number_and_context(tmp_path: Path) -> None:
    moved = raw_entry(
        tmp_path,
        code="10 # new comment\n11     assert v > 0\n12     return v\n",
        line_number=11,
        line_range=[11],
    )
    original = normalize_bandit_finding(raw_entry(tmp_path), tmp_path)
    assert normalize_bandit_finding(moved, tmp_path).fingerprint == original.fingerprint


def test_end_column_never_precedes_start_on_same_line(tmp_path: Path) -> None:
    finding = normalize_bandit_finding(raw_entry(tmp_path, end_col_offset=0), tmp_path)
    assert finding.location.end_column >= finding.location.start_column


def test_empty_report_gives_empty_list(tmp_path: Path) -> None:
    assert normalize_bandit_report({"results": []}, tmp_path) == []


def test_report_is_sorted(tmp_path: Path) -> None:
    late = raw_entry(tmp_path, filename=str(tmp_path / "z.py"))
    early = raw_entry(tmp_path, filename=str(tmp_path / "a.py"))
    findings = normalize_bandit_report({"results": [late, early]}, tmp_path)
    assert [f.location.file for f in findings] == ["a.py", "z.py"]


def test_report_without_results_list_raises(tmp_path: Path) -> None:
    with pytest.raises(ToolOutputError):
        normalize_bandit_report({"results": "x"}, tmp_path)
