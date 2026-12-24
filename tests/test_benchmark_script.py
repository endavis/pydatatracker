"""``scripts/benchmark.py`` runs, and every table it prints has a section on the performance page.

The page's figures come from that script, so a table the script gains or renames must reach the
page, and a heading left on the page for a table that no longer exists is a stale claim. The run
is the script's ``--quick`` mode (tiny counts, one repeat), so it checks the shape, not the numbers.
"""

from __future__ import annotations

import functools
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "benchmark.py"
PAGE = REPO_ROOT / "docs" / "usage" / "performance.md"
HEADING = re.compile(r"^#### (.+)$", re.MULTILINE)


@functools.cache
def _quick_run() -> str:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--quick"],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_the_quick_run_prints_every_table_the_page_has() -> None:
    printed = HEADING.findall(_quick_run())
    page = HEADING.findall(PAGE.read_text(encoding="utf-8"))

    assert printed
    assert set(printed) == set(page)


def test_the_page_has_one_set_of_tables_per_python_version() -> None:
    page = HEADING.findall(PAGE.read_text(encoding="utf-8"))
    printed = HEADING.findall(_quick_run())

    assert page == printed * 2
