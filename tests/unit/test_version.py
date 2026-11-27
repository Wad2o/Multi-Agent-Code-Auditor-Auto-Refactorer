import tomllib
from importlib.metadata import PackageNotFoundError
from pathlib import Path

import pytest

import code_auditor


def fake_version(name: str) -> str:
    raise PackageNotFoundError(name)


def test_get_version_matches_pyproject() -> None:
    pyproject_path = Path(__file__).resolve().parents[2] / "pyproject.toml"
    with open(pyproject_path, "rb") as f:
        data = tomllib.load(f)
    assert code_auditor.get_version() == data["project"]["version"]


def test_get_version_raises_when_package_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(code_auditor, "version", fake_version)
    with pytest.raises(PackageNotFoundError):
        code_auditor.get_version()
