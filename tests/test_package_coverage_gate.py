"""This project's own choices for the package coverage threshold and the sdist include list.

The template's tests cover how both work: ``test_package_coverage.py`` and
``test_sdist_contents.py``. These two check the values this project picked.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _pyproject() -> dict[str, Any]:
    with (REPO_ROOT / "pyproject.toml").open("rb") as fh:
        data: dict[str, Any] = tomllib.load(fh)
    return data


def test_package_gate_is_not_looser_than_the_combined_gate() -> None:
    """The package threshold must be a real gate, above the combined one."""
    tool = _pyproject()["tool"]
    combined = tool["coverage"]["report"]["fail_under"]
    assert combined < tool["package_coverage"]["fail_under"] <= 100


def test_sdist_ships_the_package_and_not_the_tooling() -> None:
    """The sdist has an include list: package, its tests, docs, licence, README, changelog."""
    sdist = _pyproject()["tool"]["hatch"]["build"]["targets"]["sdist"]
    include = set(sdist["include"])
    assert {
        "/src/pydatatracker",
        "/tests/package",
        "/docs",
        "/LICENSE",
        "/README.md",
        "/CHANGELOG.md",
    } <= include
    for entry in include:
        top = entry.strip("/").split("/")[0]
        assert top not in {"tools", ".github", ".claude", ".codex", ".agents", "scripts"}, entry
    # The tests of tools/, workflows and docs read files the sdist does not hold, so the whole
    # of tests/ must not be listed.
    assert "/tests" not in include
