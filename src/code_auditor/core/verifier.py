from code_auditor.core.comparison import compare_finding_sets
from code_auditor.core.models.finding import Finding


def is_fix_acceptable(target: Finding, before: list[Finding], after: list[Finding]) -> bool:
    """Décide, d'après deux scans, si le patch a corrigé la faille visée."""
    comparison = compare_finding_sets(before, after)

    if target not in comparison.resolved or comparison.new:
        return False

    return True
