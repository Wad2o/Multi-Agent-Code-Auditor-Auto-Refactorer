from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from tokenize import open as open_python_source

from code_auditor.analyzers.bandit.normalize import normalize_bandit_report
from code_auditor.analyzers.bandit.runner import run_bandit
from code_auditor.analyzers.treesitter.calls import extract_calls
from code_auditor.analyzers.treesitter.symbols import extract_symbols
from code_auditor.core.comparison import compare_finding_sets
from code_auditor.core.grouping import attach_symbols
from code_auditor.core.models.finding import Finding
from code_auditor.core.models.symbol import CodeSymbol, SymbolKind
from code_auditor.errors.tools import ToolOutputError
from code_auditor.ml.features import FindingFeatures, extract_finding_features
from code_auditor.repository.files import collect_source_files


@dataclass(frozen=True)
class ResolvedFindingExample:
    finding: Finding
    features: FindingFeatures
    fix_symbol_changed_lines: int
    fix_symbol_changed_ratio: float


def build_resolved_examples(
    before: list[tuple[Finding, FindingFeatures]],
    after_findings: list[Finding],
    after_symbols: list[CodeSymbol],
    changed_lines_by_symbol: Mapping[str, int],
) -> list[ResolvedFindingExample]:
    """Label resolved alerts using patch churn per pre-fix function or method."""
    comparison = compare_finding_sets([finding for finding, _ in before], after_findings)
    resolved = Counter(comparison.resolved)
    new_rules_by_symbol = {
        (finding.symbol_id, finding.tool, finding.rule_id)
        for finding in attach_symbols(comparison.new, after_symbols)
    }
    examples = []
    for finding, features in before:
        if not resolved[finding]:
            continue
        resolved[finding] -= 1
        symbol_id = finding.symbol_id
        loc = features["loc"]
        if (
            symbol_id is None
            or loc is None
            or features["kind"]
            not in (
                SymbolKind.FUNCTION,
                SymbolKind.METHOD,
            )
        ):
            continue
        changed_lines = changed_lines_by_symbol.get(symbol_id, 0)
        if changed_lines < 0:
            raise ValueError(f"Patch line count for {symbol_id} must be non-negative")
        if not changed_lines:
            continue
        # An edited alert line can have a new fingerprint while triggering the same rule.
        if (symbol_id, finding.tool, finding.rule_id) in new_rules_by_symbol:
            continue
        examples.append(
            ResolvedFindingExample(
                finding=finding,
                features=features,
                fix_symbol_changed_lines=changed_lines,
                fix_symbol_changed_ratio=changed_lines / loc,
            )
        )
    return examples


def _scan_findings(root: Path, timeout: float) -> list[Finding]:
    report = run_bandit(root, timeout)
    if report.get("errors"):
        raise ToolOutputError(f"Bandit returned scan errors for {root}")
    return normalize_bandit_report(report, root)


def build_snapshot_examples(
    before_root: Path,
    after_root: Path,
    changed_lines_by_symbol: Mapping[str, int],
    *,
    timeout: float = 60.0,
) -> list[ResolvedFindingExample]:
    """Scan local snapshots and label alerts in paths present in both snapshots.

    Patch line counts are keyed by pre-fix symbol ID. The caller provides both
    snapshots with the same file-selection policy. Paths that disappeared are
    skipped because a rename or an incomplete snapshot can look like a fix.
    """
    before_findings = _scan_findings(before_root, timeout)
    after_findings = _scan_findings(after_root, timeout)
    after_files = set(collect_source_files(after_root))
    after_finding_files = {finding.location.file for finding in after_findings}

    before_symbols: list[CodeSymbol] = []
    calls: dict[str, set[str]] = {}
    for path in collect_source_files(before_root):
        file = path.as_posix()
        with open_python_source(before_root / path) as stream:
            source = stream.read().encode("utf-8")
        symbols = extract_symbols(source, file)
        before_symbols.extend(symbols)
        calls.update(extract_calls(source, file, symbols))

    after_symbols: list[CodeSymbol] = []
    for path in sorted(after_files):
        file = path.as_posix()
        if file in after_finding_files:
            with open_python_source(after_root / path) as stream:
                source = stream.read().encode("utf-8")
            after_symbols.extend(extract_symbols(source, file))

    comparable_files = {path.as_posix() for path in after_files}
    before = extract_finding_features(before_findings, before_symbols, calls)
    return build_resolved_examples(
        [
            (finding, features)
            for finding, features in before
            if finding.location.file in comparable_files
        ],
        after_findings,
        after_symbols,
        changed_lines_by_symbol,
    )
