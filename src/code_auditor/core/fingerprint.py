import hashlib

from code_auditor.core.models.finding import Tool

_SEPARATOR = "\x1f"


def normalize_snippet(snippet: str) -> str:
    lines = (line.strip() for line in snippet.splitlines())
    return "\n".join(line for line in lines if line)


def fingerprint_finding(tool: Tool, rule_id: str, file: str, snippet: str) -> str:
    parts = (tool.value, rule_id, file, normalize_snippet(snippet))
    return hashlib.sha256(_SEPARATOR.join(parts).encode("utf-8")).hexdigest()
