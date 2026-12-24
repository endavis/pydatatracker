"""Run the Python examples in the user documentation, so a wrong example fails a test.

Every fenced ``python`` block in ``README.md``, ``docs/index.md``, ``docs/getting-started/``
and ``docs/usage/`` is executed. The rules for writing an example are in
``docs/development/coding-standards.md`` (Documentation examples); in short:

* The blocks of one page share one namespace and run in order, so a later block may use a name
  an earlier one defined. Each page runs in its own empty temporary directory.
* An example states its result with an ``assert``. A comment such as ``# -> 3`` is not checked.
* A block that cannot run (it needs a network, a service or an optional dependency) has the
  line ``<!-- doc-example-skip: <reason> -->`` directly above its opening fence. The comment is
  not rendered. A marker without a reason, or not followed by a python fence, fails the test.
* ``DeprecationWarning`` is an error in these runs, so a page cannot teach a deprecated name.
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

PAGES: tuple[Path, ...] = (
    REPO_ROOT / "README.md",
    REPO_ROOT / "docs" / "index.md",
    REPO_ROOT / "docs" / "getting-started" / "installation.md",
    *sorted((REPO_ROOT / "docs" / "usage").glob("*.md")),
)

# Fewer blocks than this on a page means the extractor, or the page, broke. Raise a number
# when a page gains examples; the count of every page with examples is held here.
MINIMUM_BLOCKS = {
    "README.md": 1,
    "docs/index.md": 1,
    "docs/getting-started/installation.md": 1,
    "docs/usage/basics.md": 10,
    "docs/usage/change-entries.md": 1,
    "docs/usage/debugging.md": 9,
}
MINIMUM_TOTAL = 20

_OPEN = re.compile(r"^(?P<indent> *)(?P<fence>`{3,}|~{3,})\s*(?P<info>[^`\s]*)\s*$")
_MARKER = re.compile(r"^\s*<!--\s*doc-example-skip\s*(?::\s*(?P<reason>.*?))?\s*-->\s*$")


@dataclass(frozen=True)
class Block:
    """One python block of a page."""

    page: str
    line: int  # 1-based line of the first line of code
    source: str
    skip_reason: str | None


def extract_blocks(text: str, page: str = "page.md") -> list[Block]:
    """Return the python blocks of ``text``, in order.

    Raises:
        ValueError: A skip marker has no reason, or is not followed by a python fence.

    """
    lines = text.splitlines()
    blocks: list[Block] = []
    index = 0
    pending: tuple[int, str] | None = None  # (line number, reason) of the marker just read
    while index < len(lines):
        line = lines[index]
        marker = _MARKER.match(line)
        if marker:
            if pending is not None:
                msg = f"{page}:{pending[0]}: skip marker not followed by a python block"
                raise ValueError(msg)
            reason = (marker.group("reason") or "").strip()
            if not reason:
                msg = f"{page}:{index + 1}: doc-example-skip needs a reason"
                raise ValueError(msg)
            pending = (index + 1, reason)
            index += 1
            continue
        opening = _OPEN.match(line)
        if opening is None:
            if pending is not None and line.strip():
                msg = f"{page}:{pending[0]}: skip marker not followed by a python block"
                raise ValueError(msg)
            index += 1
            continue
        fence = opening.group("fence")
        indent = len(opening.group("indent"))
        body: list[str] = []
        start = index + 2
        index += 1
        while index < len(lines):
            current = lines[index]
            if current.strip() == fence and len(current) - len(current.lstrip()) == indent:
                break
            body.append(current[indent:] if current[:indent].strip() == "" else current)
            index += 1
        else:
            msg = f"{page}:{start - 1}: code fence never closed"
            raise ValueError(msg)
        index += 1
        if opening.group("info") in ("python", "py"):
            reason = pending[1] if pending else None
            blocks.append(Block(page, start, "\n".join(body) + "\n", reason))
        elif pending is not None:
            msg = f"{page}:{pending[0]}: skip marker not followed by a python block"
            raise ValueError(msg)
        pending = None
    if pending is not None:
        msg = f"{page}:{pending[0]}: skip marker not followed by a python block"
        raise ValueError(msg)
    return blocks


def _relative(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


def _page_ids() -> list[str]:
    return [_relative(path) for path in PAGES]


# ---- the extractor ---------------------------------------------------------------------


def test_extract_finds_python_blocks_only() -> None:
    text = "intro\n\n```python\nx = 1\n```\n\n```bash\nls\n```\n\n```py\ny = 2\n```\n"
    blocks = extract_blocks(text)
    assert [(block.line, block.source) for block in blocks] == [(4, "x = 1\n"), (12, "y = 2\n")]
    assert all(block.skip_reason is None for block in blocks)


def test_extract_reads_a_skip_marker_with_its_reason() -> None:
    text = "<!-- doc-example-skip: needs a service -->\n```python\nx = 1\n```\n"
    (block,) = extract_blocks(text)
    assert block.skip_reason == "needs a service"


@pytest.mark.parametrize(
    "marker",
    ["<!-- doc-example-skip -->", "<!-- doc-example-skip: -->", "<!-- doc-example-skip:   -->"],
)
def test_extract_rejects_a_marker_without_a_reason(marker: str) -> None:
    with pytest.raises(ValueError, match="needs a reason"):
        extract_blocks(f"{marker}\n```python\nx = 1\n```\n")


def test_extract_rejects_a_marker_that_marks_nothing() -> None:
    with pytest.raises(ValueError, match="not followed by a python block"):
        extract_blocks("<!-- doc-example-skip: why -->\n\ntext\n```python\nx = 1\n```\n")
    with pytest.raises(ValueError, match="not followed by a python block"):
        extract_blocks("<!-- doc-example-skip: why -->\n```bash\nls\n```\n")
    with pytest.raises(ValueError, match="not followed by a python block"):
        extract_blocks("<!-- doc-example-skip: why -->\n")


def test_extract_rejects_an_unclosed_fence() -> None:
    with pytest.raises(ValueError, match="never closed"):
        extract_blocks("```python\nx = 1\n")


def test_a_failing_block_fails_the_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    page = "```python\nassert 1 + 1 == 3\n```\n"
    monkeypatch.chdir(tmp_path)
    with pytest.raises(AssertionError):
        _run(extract_blocks(page, "wrong.md"))


def test_a_deprecated_name_fails_the_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    page = "```python\nfrom pydatatracker import TrackedDict\nTrackedDict().last_change()\n```\n"
    monkeypatch.chdir(tmp_path)
    with pytest.raises(DeprecationWarning):
        _run(extract_blocks(page, "old.md"))


# ---- the pages -------------------------------------------------------------------------


def _run(blocks: list[Block]) -> int:
    """Run the blocks of one page in one namespace; return how many ran."""
    namespace: dict[str, object] = {"__name__": "__doc_example__"}
    ran = 0
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        for block in blocks:
            if block.skip_reason is not None:
                continue
            # Padding keeps line numbers in a traceback equal to the page's.
            code = compile("\n" * (block.line - 1) + block.source, block.page, "exec")
            exec(code, namespace)
            ran += 1
    return ran


def test_the_pages_exist() -> None:
    assert all(path.is_file() for path in PAGES), [p for p in PAGES if not p.is_file()]


def test_the_extractor_finds_a_plausible_number_of_blocks() -> None:
    counts = {
        _relative(path): len(extract_blocks(path.read_text(encoding="utf-8"), _relative(path)))
        for path in PAGES
    }
    for page, minimum in MINIMUM_BLOCKS.items():
        assert counts[page] >= minimum, (page, counts[page], minimum)
    assert sum(counts.values()) >= MINIMUM_TOTAL, counts


def test_every_skipped_block_names_a_reason() -> None:
    for path in PAGES:
        for block in extract_blocks(path.read_text(encoding="utf-8"), _relative(path)):
            assert block.skip_reason is None or block.skip_reason.strip(), block


@pytest.mark.parametrize("page", PAGES, ids=_page_ids())
def test_page_examples_run(page: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    name = _relative(page)
    blocks = extract_blocks(page.read_text(encoding="utf-8"), name)
    monkeypatch.chdir(tmp_path)  # an example that writes a file leaves nothing behind
    _run(blocks)
