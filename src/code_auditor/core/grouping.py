from collections import defaultdict

from code_auditor.analyzers.treesitter.symbols import find_enclosing_symbol
from code_auditor.core.models.finding import Finding, Severity
from code_auditor.core.models.symbol import CodeSymbol

_RANK = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}


def attach_symbols(findings: list[Finding], symbols: list[CodeSymbol]) -> list[Finding]:
    attached: list[Finding] = []
    for finding in findings:
        location = finding.location
        symbol = find_enclosing_symbol(symbols, location.file, location.start_line)
        symbol_id = symbol.symbol_id if symbol else None
        attached.append(finding.model_copy(update={"symbol_id": symbol_id}))
    return attached


def group_findings(
    findings: list[Finding], symbols: list[CodeSymbol], calls: dict[str, set[str]]
) -> list[list[Finding]]:
    """Group linked findings (same symbol, or direct call). Smallest groups come first."""
    by_name: dict[str, list[str]] = defaultdict(list)
    for symbol in symbols:
        by_name[symbol.name.split(".")[-1]].append(symbol.symbol_id)

    parent = list(range(len(findings)))

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    indexes: dict[str, list[int]] = defaultdict(list)
    for i, finding in enumerate(findings):
        if finding.symbol_id is not None:
            indexes[finding.symbol_id].append(i)

    for symbol_id, members in indexes.items():
        for i in members[1:]:
            parent[root(i)] = root(members[0])
        for name in calls.get(symbol_id, set()):
            targets = by_name.get(name, [])
            # an ambiguous name (defined twice) creates no link
            if len(targets) == 1 and targets[0] in indexes:
                parent[root(indexes[targets[0]][0])] = root(members[0])

    groups: dict[int, list[Finding]] = defaultdict(list)
    for i, finding in enumerate(findings):
        groups[root(i)].append(finding)

    return sorted(
        groups.values(),
        key=lambda g: (
            len(g),
            -max(_RANK[f.severity] for f in g),
            g[0].location.file,
            g[0].location.start_line,
        ),
    )
