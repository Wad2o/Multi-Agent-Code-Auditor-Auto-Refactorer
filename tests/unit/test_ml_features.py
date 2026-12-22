from code_auditor.analyzers.treesitter.calls import extract_calls
from code_auditor.analyzers.treesitter.symbols import extract_symbols
from code_auditor.core.models.finding import Confidence, Finding, Severity, Tool
from code_auditor.core.models.location import SourceLocation
from code_auditor.ml.features import extract_finding_features


def make_finding(file: str, line: int, fingerprint: str) -> Finding:
    return Finding(
        tool=Tool.BANDIT,
        rule_id="B101",
        category="assert_used",
        message="Assert used",
        severity=Severity.LOW,
        confidence=Confidence.HIGH,
        fingerprint=fingerprint,
        location=SourceLocation(
            file=file, start_line=line, end_line=line, start_column=1, end_column=1
        ),
    )


def test_features_use_full_scan_context() -> None:
    file = "example.py"
    source = (
        b"def caller():\n"
        b"    assert 1\n"
        b"    return target()\n"
        b"\n"
        b"def target():\n"
        b"    assert 2\n"
        b"\n"
        b"assert 3\n"
    )
    symbols = extract_symbols(source, file)
    calls = extract_calls(source, file, symbols)
    findings = [make_finding(file, line, str(line)) for line in (2, 6, 8)]
    result = extract_finding_features(findings, symbols, calls)
    caller, target, module = (features for _, features in result)
    assert caller["group_size"] == target["group_size"] == 2
    assert caller["nb_calls_out"] == target["nb_calls_in"] == 1
    assert caller["findings_same_file"] == 3
    assert caller["findings_same_symbol"] == 1
    assert caller["loc"] == 3
    assert module["group_size"] == 1
    assert module["findings_same_symbol"] == 0
    assert module["is_module_level"]
    assert module["loc"] is None
