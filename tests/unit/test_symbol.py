from typing import Any

import pytest
from pydantic import ValidationError

from code_auditor.core.models.location import SourceLocation
from code_auditor.core.models.symbol import CodeMetrics, CodeSymbol, SymbolKind

VALID: dict[str, Any] = {
    "symbol_id": "app/db.py::get_user",
    "name": "get_user",
    "kind": "function",
    "location": SourceLocation(
        file="app/db.py", start_line=40, start_column=1, end_line=55, end_column=20
    ),
    "signature": "get_user(user_id: int) -> dict",
    "metrics": CodeMetrics(
        loc=16,
        cyclomatic_complexity=3,
        max_nesting_depth=2,
        branch_count=2,
        loop_count=0,
    ),
}


def make(**overrides: Any) -> CodeSymbol:
    return CodeSymbol(**{**VALID, **overrides})


def test_valid_symbol_is_created() -> None:
    symbol = make()
    assert symbol.kind == SymbolKind.FUNCTION
    assert symbol.language == "python"
    assert symbol.metrics.loc == 16


@pytest.mark.parametrize(
    "overrides",
    [
        {"symbol_id": ""},
        {"name": ""},
        {"kind": "nope"},
        {"language": ""},
        {
            "metrics": {
                "loc": 0,
                "cyclomatic_complexity": 1,
                "max_nesting_depth": 0,
                "branch_count": 0,
                "loop_count": 0,
            }
        },
        {
            "metrics": {
                "loc": 5,
                "cyclomatic_complexity": -1,
                "max_nesting_depth": 0,
                "branch_count": 0,
                "loop_count": 0,
            }
        },
    ],
)
def test_invalid_symbols_raise(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        make(**overrides)


def test_signature_is_optional() -> None:
    assert make(signature=None).signature is None


def test_symbol_is_immutable() -> None:
    symbol = make()
    with pytest.raises(ValidationError):
        symbol.name = "x"


def test_metrics_are_immutable() -> None:
    with pytest.raises(ValidationError):
        make().metrics.loc = 99


def test_json_round_trip_gives_equal_object() -> None:
    symbol = make()
    assert CodeSymbol.model_validate_json(symbol.model_dump_json()) == symbol
