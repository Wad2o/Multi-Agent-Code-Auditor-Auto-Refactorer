from code_auditor.core.comparison import compare_finding_sets
from code_auditor.core.models.finding import Confidence, Finding, Severity, Tool
from code_auditor.core.models.location import SourceLocation


def finding(fingerprint: str, line: int = 10) -> Finding:
    return Finding(
        tool=Tool.BANDIT,
        rule_id="B101",
        category="assert_used",
        message="m",
        fingerprint=fingerprint,
        severity=Severity.LOW,
        confidence=Confidence.HIGH,
        location=SourceLocation(
            file="a.py", start_line=line, start_column=1, end_line=line, end_column=5
        ),
    )


def test_empty_inputs_give_empty_comparison() -> None:
    result = compare_finding_sets([], [])
    assert (result.new, result.resolved, result.unchanged, result.moved) == ([], [], [], [])


def test_only_in_after_is_new() -> None:
    assert compare_finding_sets([], [finding("a")]).new == [finding("a")]


def test_only_in_before_is_resolved() -> None:
    assert compare_finding_sets([finding("a")], []).resolved == [finding("a")]


def test_same_fingerprint_same_position_is_unchanged() -> None:
    assert compare_finding_sets([finding("a")], [finding("a")]).unchanged == [finding("a")]


def test_same_fingerprint_other_line_is_moved() -> None:
    result = compare_finding_sets([finding("a", 10)], [finding("a", 25)])
    assert len(result.moved) == 1
    assert result.moved[0].before.location.start_line == 10
    assert result.moved[0].after.location.start_line == 25
    assert result.new == []
    assert result.resolved == []


def test_duplicates_are_matched_one_to_one() -> None:
    before = [finding("a", 10), finding("a", 20)]
    after = [finding("a", 10)]
    result = compare_finding_sets(before, after)
    assert result.unchanged == [finding("a", 10)]
    assert result.resolved == [finding("a", 20)]
    assert result.new == []


def test_output_is_independent_of_input_order() -> None:
    before = [finding("b", 5), finding("a", 3)]
    after = [finding("a", 3), finding("b", 5)]
    assert compare_finding_sets(before, after) == compare_finding_sets(before[::-1], after[::-1])
