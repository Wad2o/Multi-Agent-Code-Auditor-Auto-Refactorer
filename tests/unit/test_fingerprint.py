import re
from typing import Any

from code_auditor.core.fingerprint import fingerprint_finding
from code_auditor.core.models.finding import Tool

BASE: dict[str, Any] = {
    "tool": Tool.BANDIT,
    "rule_id": "B101",
    "file": "a.py",
    "snippet": "assert x > 0",
}


def fp(**overrides: Any) -> str:
    return fingerprint_finding(**{**BASE, **overrides})


def test_fingerprint_is_deterministic() -> None:
    assert fp() == fp()


def test_fingerprint_is_64_hex_characters() -> None:
    assert re.fullmatch(r"[0-9a-f]{64}", fp())


def test_surrounding_whitespace_is_ignored() -> None:
    assert fp(snippet="    assert x > 0  \n") == fp()


def test_each_component_changes_the_fingerprint() -> None:
    assert fp(rule_id="B102") != fp()
    assert fp(file="b.py") != fp()
    assert fp(snippet="assert y > 0") != fp()
    assert fp(tool=Tool.SEMGREP) != fp()


def test_separator_prevents_collisions() -> None:
    assert fp(file="ab", snippet="c") != fp(file="a", snippet="bc")
