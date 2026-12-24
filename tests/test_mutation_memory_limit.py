"""``tests/conftest.py`` limits the memory of a mutation run, and of nothing else (#258)."""

import subprocess
import sys
from pathlib import Path

import pytest

CONFTEST = Path(__file__).parent / "conftest.py"

# Loads the conftest in a process of its own, as a lowered limit stays, and says what it did.
SCRIPT = """
import resource, runpy, sys, types
if sys.argv[2] == "mutation":
    sys.modules["mutmut"] = types.ModuleType("mutmut")
start = int(sys.argv[3])
resource.setrlimit(resource.RLIMIT_AS, (start, resource.getrlimit(resource.RLIMIT_AS)[1]))
wanted = runpy.run_path(sys.argv[1])["MUTATION_MEMORY_LIMIT"]
soft = resource.getrlimit(resource.RLIMIT_AS)[0]
print({start: "unchanged", wanted: "limited"}.get(soft, soft))
"""


@pytest.mark.skipif(
    not sys.platform.startswith("linux"),
    reason="mutation runs happen on Linux; other systems treat RLIMIT_AS differently or lack it",
)
@pytest.mark.parametrize(
    ("run", "start", "expected"),
    [
        ("mutation", 3 * 1024**3, "limited"),
        ("mutation", 1024**3, "unchanged"),  # a lower limit is kept
        ("normal", 3 * 1024**3, "unchanged"),
    ],
)
def test_only_a_mutation_run_is_limited(run: str, start: int, expected: str) -> None:
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT, str(CONFTEST), run, str(start)],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    assert result.stdout.strip() == expected
