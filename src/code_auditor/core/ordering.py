from code_auditor.core.models.finding import Finding


def finding_sort_key(finding: Finding) -> tuple[str, int, int, str, str]:
    loc = finding.location
    return (loc.file, loc.start_line, loc.start_column, finding.rule_id, finding.fingerprint)
