from pathlib import Path

import pytest

from code_auditor.errors.tools import ToolOutputError
from code_auditor.ml.dataset import build_snapshot_examples

pytestmark = pytest.mark.integration


def test_v2_labels_only_resolved_alerts(tmp_path: Path) -> None:
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    (before / "example.py").write_text(
        "def removed(value):\n"
        "    assert value > 0\n"
        "    return value\n"
        "\n"
        "def reworded(value):\n"
        "    assert value > 1\n"
        "\n"
        "def moved(value):\n"
        "    assert value > 2\n",
        encoding="utf-8",
    )
    (after / "example.py").write_text(
        "def removed(value):\n"
        "    return value\n"
        "\n"
        "def reworded(value):\n"
        "    assert value >= 2\n"
        "\n"
        "def moved(value):\n"
        "    value = int(value)\n"
        "    assert value > 2\n",
        encoding="utf-8",
    )
    (before / "renamed.py").write_text("def removed_file():\n    assert True\n", encoding="utf-8")
    (after / "new_name.py").write_text("def removed_file():\n    assert True\n", encoding="utf-8")

    examples = build_snapshot_examples(
        before,
        after,
        {
            "example.py::removed": 1,
            "example.py::reworded": 2,
            "example.py::moved": 1,
            "renamed.py::removed_file": 2,
        },
    )

    (example,) = examples
    assert example.finding.symbol_id == "example.py::removed"
    assert example.features["findings_same_file"] == 3
    assert example.features["loc"] == 3
    assert example.fix_symbol_changed_ratio == pytest.approx(1 / 3)


def test_v2_rejects_failed_after_scan(tmp_path: Path) -> None:
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    (before / "example.py").write_text("def sample():\n    assert True\n", encoding="utf-8")
    (after / "example.py").write_text("def sample(:\n", encoding="utf-8")

    with pytest.raises(ToolOutputError, match="scan errors"):
        build_snapshot_examples(before, after, {"example.py::sample": 1})
