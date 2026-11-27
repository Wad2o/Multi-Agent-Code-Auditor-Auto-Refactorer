from typing import Any

import pytest
from pydantic import ValidationError

from code_auditor.core.models.finding import Confidence, Finding, Severity
from code_auditor.core.models.location import SourceLocation

VALID: dict[str, Any] = {
    "tool": "bandit",
    "rule_id": "B608",
    "category": "injection",
    "severity": "high",
    "confidence": "medium",
    "location": SourceLocation(
        file="app/db.py", start_line=42, start_column=5, end_line=42, end_column=30
    ),
    "message": "SQL injection",
    "fingerprint": "abc123",
}


def make(**overrides: Any) -> Finding:
    return Finding(**{**VALID, **overrides})


def test_valid_finding_is_created() -> None:
    finding = make()
    assert finding.severity == Severity.HIGH
    assert finding.confidence == Confidence.MEDIUM
    assert finding.location.start_line == 42


@pytest.mark.parametrize(
    "overrides",
    [
        {"rule_id": ""},
        {"fingerprint": ""},
        {"severity": "nope"},
        {"confidence": "nope"},
        {
            "location": {
                "file": "a.py",
                "start_line": 0,
                "start_column": 1,
                "end_line": 1,
                "end_column": 1,
            }
        },
    ],
)
def test_invalid_findings_raise(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        make(**overrides)


def test_symbol_id_is_optional() -> None:
    assert make().symbol_id is None


def test_finding_is_immutable() -> None:
    finding = make()
    with pytest.raises(ValidationError):
        finding.message = "x"


def test_json_round_trip_gives_equal_object() -> None:
    finding = make()
    assert Finding.model_validate_json(finding.model_dump_json()) == finding
