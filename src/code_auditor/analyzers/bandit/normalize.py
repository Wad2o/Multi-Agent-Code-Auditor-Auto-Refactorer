import re
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from code_auditor.core.fingerprint import fingerprint_finding
from code_auditor.core.models.finding import Confidence, Finding, Severity, Tool
from code_auditor.core.models.location import SourceLocation
from code_auditor.core.ordering import finding_sort_key
from code_auditor.errors.tools import ToolOutputError

_NUMBERED_LINE = re.compile(r"^(\d+) ?(.*)$")


def _require(raw: dict[str, Any], key: str) -> Any:
    try:
        return raw[key]
    except KeyError as exc:
        raise ToolOutputError(f"Bandit result is missing key: {key}") from exc


def _require_str(raw: dict[str, Any], key: str) -> str:
    value = _require(raw, key)
    if not isinstance(value, str):
        raise ToolOutputError(f"Bandit result key must be a string: {key}")
    return value


def _require_int(raw: dict[str, Any], key: str) -> int:
    value = _require(raw, key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolOutputError(f"Bandit result key must be an integer: {key}")
    return value


def _relative_path(filename: str, root: Path) -> str:
    try:
        return Path(filename).resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ToolOutputError(
            f"Bandit reported a file outside the scanned root: {filename}"
        ) from exc


def _target_line_text(code: object, line_number: int) -> str:
    """Return only the flagged line: context lines would make fingerprints fragile."""
    if not isinstance(code, str):
        return ""
    others: list[str] = []
    for line in code.splitlines():
        match = _NUMBERED_LINE.match(line)
        if match is None:
            others.append(line)
        elif int(match.group(1)) == line_number:
            return match.group(2)
        else:
            others.append(match.group(2))
    return "\n".join(others)


def _end_line(raw: dict[str, Any], start_line: int) -> int:
    line_range = raw.get("line_range")
    if not isinstance(line_range, list) or not line_range:
        return start_line
    integer_lines: list[int] = []
    for number in line_range:
        if not isinstance(number, int):
            return start_line
        integer_lines.append(number)
    return max(start_line, max(integer_lines))


def normalize_bandit_finding(raw: dict[str, Any], root: Path) -> Finding:
    if not isinstance(raw, dict):
        raise ToolOutputError("Bandit result must be an object")

    rule_id = _require_str(raw, "test_id")
    category = _require_str(raw, "test_name")
    message = _require_str(raw, "issue_text")
    severity_text = _require_str(raw, "issue_severity")
    confidence_text = _require_str(raw, "issue_confidence")
    file = _relative_path(_require_str(raw, "filename"), root)
    start_line = _require_int(raw, "line_number")
    start_column = _require_int(raw, "col_offset") + 1  # Bandit: 0-indexed, us: 1-indexed

    try:
        severity = Severity(severity_text.lower())
        confidence = Confidence(confidence_text.lower())
    except ValueError as exc:
        raise ToolOutputError(f"Unknown Bandit severity or confidence in {file}") from exc

    end_line = _end_line(raw, start_line)
    end_offset = raw.get("end_col_offset")
    if isinstance(end_offset, int) and not isinstance(end_offset, bool) and end_offset >= 0:
        end_column = end_offset + 1
    else:
        end_column = start_column
    if end_line == start_line:
        end_column = max(end_column, start_column)

    snippet = _target_line_text(raw.get("code"), start_line)
    try:
        return Finding(
            tool=Tool.BANDIT,
            rule_id=rule_id,
            category=category,
            message=message,
            fingerprint=fingerprint_finding(Tool.BANDIT, rule_id, file, snippet),
            severity=severity,
            confidence=confidence,
            location=SourceLocation(
                file=file,
                start_line=start_line,
                start_column=start_column,
                end_line=end_line,
                end_column=end_column,
            ),
        )
    except ValidationError as exc:
        raise ToolOutputError(f"Invalid Bandit result for {file}:{start_line}") from exc


def normalize_bandit_report(report: dict[str, Any], root: Path) -> list[Finding]:
    results = report.get("results")
    if not isinstance(results, list):
        raise ToolOutputError("Bandit report must contain a results list")
    findings = [normalize_bandit_finding(raw, root) for raw in results]
    return sorted(findings, key=finding_sort_key)
