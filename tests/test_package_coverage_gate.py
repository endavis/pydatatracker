"""The package-only coverage gate and the sdist include list.

The combined gate (`[tool.coverage.report] fail_under`) measures the package and `tools/`
together, so it can pass with no package coverage. A second check measures `src/pydatatracker`
alone, in `doit code_coverage` and in the CI coverage job. Upstream template issues:
endavis/pyproject-template#1525 (sdist) and #1527 (package coverage).
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DOIT_TESTING = REPO_ROOT / "tools" / "doit" / "testing.py"
CI_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"
PACKAGE_GATE = re.compile(
    r"coverage report --include='src/pydatatracker/\*' --omit='\*/_version\.py' "
    r"--fail-under=(\d+)"
)


def _pyproject() -> dict[str, Any]:
    with (REPO_ROOT / "pyproject.toml").open("rb") as fh:
        data: dict[str, Any] = tomllib.load(fh)
    return data


def test_package_gate_runs_in_doit_and_ci_with_the_same_threshold() -> None:
    """`doit code_coverage` and the CI coverage job run the same package-only check."""
    thresholds = {}
    for path in (DOIT_TESTING, CI_WORKFLOW):
        # Join adjacent string literals so a command split over lines still matches.
        text = re.sub(r'"\s*\n\s*"', "", path.read_text(encoding="utf-8"))
        found = PACKAGE_GATE.findall(text)
        assert len(found) == 1, f"{path.name} must run the package-only coverage check once"
        thresholds[path.name] = int(found[0])
    assert len(set(thresholds.values())) == 1, thresholds


def test_package_gate_is_not_looser_than_the_combined_gate() -> None:
    """The package threshold must be a real gate, above the combined one."""
    combined = _pyproject()["tool"]["coverage"]["report"]["fail_under"]
    text = CI_WORKFLOW.read_text(encoding="utf-8")
    package = int(PACKAGE_GATE.findall(text)[0])
    assert combined < package <= 100


def test_package_gate_runs_after_the_combined_gate_in_ci() -> None:
    """The check reads the data the pytest step wrote, so it must come after it."""
    text = CI_WORKFLOW.read_text(encoding="utf-8")
    assert text.index("--cov-report=xml:tmp/coverage.xml") < text.index(
        "Check the package coverage"
    )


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
