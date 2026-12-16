from collections import defaultdict

from pydantic import BaseModel, ConfigDict

from code_auditor.core.models.finding import Finding
from code_auditor.core.ordering import finding_sort_key


class MovedFinding(BaseModel):
    model_config = ConfigDict(frozen=True)

    before: Finding
    after: Finding


class ScanComparison(BaseModel):
    model_config = ConfigDict(frozen=True)

    new: list[Finding]
    resolved: list[Finding]
    unchanged: list[Finding]
    moved: list[MovedFinding]


def _group(findings: list[Finding]) -> dict[str, list[Finding]]:
    groups: dict[str, list[Finding]] = defaultdict(list)
    for finding in sorted(findings, key=finding_sort_key):
        groups[finding.fingerprint].append(finding)
    return groups


def compare_finding_sets(before: list[Finding], after: list[Finding]) -> ScanComparison:
    before_groups = _group(before)
    after_groups = _group(after)
    new: list[Finding] = []
    resolved: list[Finding] = []
    unchanged: list[Finding] = []
    moved: list[MovedFinding] = []

    for fingerprint in sorted(before_groups.keys() | after_groups.keys()):
        before_rest = list(before_groups.get(fingerprint, []))
        after_rest = list(after_groups.get(fingerprint, []))

        # 1) identical positions: unchanged
        for old in list(before_rest):
            match = next((n for n in after_rest if n.location == old.location), None)
            if match is not None:
                unchanged.append(match)
                before_rest.remove(old)
                after_rest.remove(match)

        # 2) remaining ones paired in order: moved
        paired = min(len(before_rest), len(after_rest))
        for old, current in zip(before_rest, after_rest, strict=False):
            moved.append(MovedFinding(before=old, after=current))

        # 3) surplus: resolved / new
        resolved.extend(before_rest[paired:])
        new.extend(after_rest[paired:])

    return ScanComparison(
        new=sorted(new, key=finding_sort_key),
        resolved=sorted(resolved, key=finding_sort_key),
        unchanged=sorted(unchanged, key=finding_sort_key),
        moved=sorted(moved, key=lambda m: finding_sort_key(m.after)),
    )
