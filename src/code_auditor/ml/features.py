from collections import Counter, defaultdict
from typing import TypedDict

from code_auditor.core.grouping import attach_symbols, group_findings
from code_auditor.core.models.finding import Confidence, Finding, Severity
from code_auditor.core.models.symbol import CodeSymbol, SymbolKind


class FindingFeatures(TypedDict):
    rule_id: str
    severity: Severity
    confidence: Confidence
    group_size: int
    findings_same_symbol: int
    findings_same_file: int
    is_module_level: bool
    nb_calls_out: int
    nb_calls_in: int
    kind: SymbolKind | None
    loc: int | None
    cyclomatic_complexity: int | None
    max_nesting_depth: int | None
    branch_count: int | None
    loop_count: int | None


def extract_finding_features(
    findings: list[Finding], symbols: list[CodeSymbol], calls: dict[str, set[str]]
) -> list[tuple[Finding, FindingFeatures]]:
    """Return one feature record per finding, in scan order, from a single snapshot."""
    attached = attach_symbols(findings, symbols)
    group_sizes = {
        finding: len(group)
        for group in group_findings(attached, symbols, calls)
        for finding in group
    }
    by_id = {symbol.symbol_id: symbol for symbol in symbols}
    by_name: dict[str, list[str]] = defaultdict(list)
    for candidate in symbols:
        by_name[candidate.name.rsplit(".", 1)[-1]].append(candidate.symbol_id)

    incoming: Counter[str] = Counter()
    for names in calls.values():
        for name in names:
            candidates = by_name.get(name, [])
            if len(candidates) == 1:
                incoming[candidates[0]] += 1

    by_file = Counter(finding.location.file for finding in attached)
    by_symbol = Counter(finding.symbol_id for finding in attached)
    result: list[tuple[Finding, FindingFeatures]] = []
    for finding in attached:
        symbol_id = finding.symbol_id
        symbol = by_id[symbol_id] if symbol_id is not None else None
        metrics = symbol.metrics if symbol is not None else None
        features: FindingFeatures = {
            "rule_id": finding.rule_id,
            "severity": finding.severity,
            "confidence": finding.confidence,
            "group_size": group_sizes[finding],
            "findings_same_symbol": by_symbol[symbol_id] if symbol_id is not None else 0,
            "findings_same_file": by_file[finding.location.file],
            "is_module_level": symbol is None,
            "nb_calls_out": len(calls.get(symbol_id, ())) if symbol_id is not None else 0,
            "nb_calls_in": incoming[symbol_id] if symbol_id is not None else 0,
            "kind": symbol.kind if symbol is not None else None,
            "loc": metrics.loc if metrics is not None else None,
            "cyclomatic_complexity": metrics.cyclomatic_complexity if metrics else None,
            "max_nesting_depth": metrics.max_nesting_depth if metrics else None,
            "branch_count": metrics.branch_count if metrics else None,
            "loop_count": metrics.loop_count if metrics else None,
        }
        result.append((finding, features))
    return result
