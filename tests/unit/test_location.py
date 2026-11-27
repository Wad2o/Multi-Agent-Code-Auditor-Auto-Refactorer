from typing import Any

import pytest
from pydantic import ValidationError

from code_auditor.core.models.location import SourceLocation

VALID: dict[str, Any] = {
    "file": "app/db.py",
    "start_line": 2,
    "start_column": 3,
    "end_line": 5,
    "end_column": 1,
}


def make(**overrides: Any) -> SourceLocation:
    return SourceLocation(**{**VALID, **overrides})


def test_valid_source_location_is_created() -> None:
    loc = make()
    assert loc.file == "app/db.py"
    assert loc.start_line == 2
    assert loc.end_line == 5


@pytest.mark.parametrize(
    "overrides",
    [
        {"end_line": 2, "end_column": 3},  # position d'un seul point
        {"start_line": 4, "end_line": 4, "start_column": 2, "end_column": 2},
        {"start_line": 4, "end_line": 4, "start_column": 2, "end_column": 9},
        {"start_line": 3, "start_column": 10, "end_line": 5, "end_column": 2},  # fin plus bas
    ],
)
def test_valid_positions_are_accepted(overrides: dict[str, Any]) -> None:
    make(**overrides)


@pytest.mark.parametrize(
    "overrides",
    [
        {"file": ""},
        {"start_line": 0},
        {"start_column": 0},
        {"end_line": 1},  # fin avant début (lignes)
        {"start_line": 4, "end_line": 4, "start_column": 9, "end_column": 2},
    ],
)
def test_invalid_positions_raise(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        make(**overrides)


def test_source_location_is_immutable() -> None:
    loc = make()
    with pytest.raises(ValidationError):
        loc.start_line = 99


def test_json_round_trip_gives_equal_object() -> None:
    loc = make()
    assert SourceLocation.model_validate_json(loc.model_dump_json()) == loc
