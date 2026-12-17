from code_auditor.analyzers.treesitter.calls import extract_calls
from code_auditor.analyzers.treesitter.symbols import extract_symbols
from code_auditor.core.grouping import attach_symbols, group_findings
from code_auditor.core.models.finding import Confidence, Finding, Severity, Tool
from code_auditor.core.models.location import SourceLocation

SOURCE = b"""def read():
    return eval(input())


def main():
    assert read()


def alone():
    exec("1")
"""


def finding(line: int) -> Finding:
    return Finding(
        tool=Tool.BANDIT,
        rule_id="B000",
        category="c",
        message="m",
        fingerprint=str(line),
        severity=Severity.LOW,
        confidence=Confidence.HIGH,
        location=SourceLocation(
            file="a.py", start_line=line, start_column=1, end_line=line, end_column=2
        ),
    )


def test_linked_findings_are_grouped_after_isolated_ones() -> None:
    symbols = extract_symbols(SOURCE, "a.py")
    findings = attach_symbols([finding(2), finding(6), finding(10)], symbols)
    groups = group_findings(findings, symbols, extract_calls(SOURCE, "a.py", symbols))
    assert [[f.location.start_line for f in g] for g in groups] == [[10], [2, 6]]


def test_module_level_findings_stay_isolated() -> None:
    groups = group_findings([finding(1), finding(2)], [], {})
    assert [len(g) for g in groups] == [1, 1]
