"""Edges of a change entry: limits, layout, read-only errors and its actor and stack (#261)."""

import copy
from collections.abc import Iterator
from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedDict
from pydatatracker.observers import ConfigKeyError
from pydatatracker.utils import changelog
from pydatatracker.utils.changelog import FrozenList, bound_text


def view() -> ChangeLogEntry:
    """Return a child's entry as its parent sees it."""
    child: TrackedDict[str, Any] = TrackedDict()
    parent: TrackedDict[str, Any] = TrackedDict(c=child)
    child["x"] = 1
    entry = parent.tracking_last_change()
    assert entry is not None
    return entry


class Named:
    """An object with a chosen repr whose ``str`` raises."""

    def __init__(self, text: str) -> None:
        self.text = text

    def __repr__(self) -> str:
        return self.text

    def __str__(self) -> str:
        raise ValueError("no text")


# --- reading a history that changes ---------------------------------------------------------


class Busy:
    """A history that fails to iterate a number of times."""

    def __init__(self, failures: int) -> None:
        self.failures, self.reads = failures, 0

    def __iter__(self) -> Iterator[int]:
        self.reads += 1
        if self.reads <= self.failures:
            raise RuntimeError("deque mutated during iteration")
        return iter([1, 2])


def test_a_busy_history_is_read_again_up_to_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "_SNAPSHOT_ATTEMPTS", 3)
    assert changelog._snapshot(Busy(0)) == [1, 2]
    assert changelog._snapshot(Busy(2)) == [1, 2]
    always = Busy(100)
    with pytest.raises(RuntimeError, match="mutated"):
        changelog._snapshot(always)
    assert always.reads == 3


# --- text limits ----------------------------------------------------------------------------


def test_text_as_long_as_the_limit_is_not_cut() -> None:
    assert bound_text("abc", 3) == ("abc", False)
    cut, was_cut = bound_text("abcd", 3)
    assert was_cut
    assert cut.startswith("abc...")


# --- identity and immutability --------------------------------------------------------------


def test_every_id_has_32_characters() -> None:
    child: TrackedDict[int, int] = TrackedDict()
    parent: TrackedDict[str, Any] = TrackedDict(c=child)
    for number in range(100):
        child[number] = number
    entries = [*child.tracking_changes(), *parent.tracking_changes()]
    assert {len(entry.uuid) for entry in entries} == {32}
    assert len({entry.uuid for entry in entries}) == len(entries)


def test_a_copy_has_its_own_id() -> None:
    entry = view()
    other = entry.copy("Other", "0" * 32)
    assert isinstance(other.uuid, str)
    assert len(other.uuid) == 32
    assert other.uuid != entry.uuid


def test_a_path_given_as_a_list_is_kept_as_a_tuple() -> None:
    assert ChangeLogEntry("x", path=["a", 1]).path == ("a", 1)
    assert type(ChangeLogEntry("x", path=["a", 1]).path) is tuple


def test_writing_to_an_entry_says_what_is_refused() -> None:
    entry = view()
    with pytest.raises(AttributeError, match=r"^ChangeLogEntry is immutable: cannot set 'actor'$"):
        entry.actor = "me"
    with pytest.raises(
        AttributeError, match=r"^ChangeLogEntry is immutable: cannot delete 'actor'$"
    ):
        del entry.actor
    with pytest.raises(TypeError, match=r"^ReadOnlyDict is read-only$"):
        entry.extra["value"] = 2


@pytest.mark.parametrize("make", [view, lambda: ChangeLogEntry("x")], ids=["view", "entry"])
@pytest.mark.parametrize("name", ["nope", "x", "_private"])
def test_an_unknown_attribute_is_named(make: Any, name: str) -> None:  # noqa: ANN401  # either maker
    entry = make()
    assert not hasattr(entry, name)
    with pytest.raises(AttributeError) as info:
        getattr(entry, name)
    assert str(info.value) == name


def test_a_view_that_is_not_filled_in_yet_has_no_attributes() -> None:
    """``copy`` and ``pickle`` ask such an object for its methods."""
    empty = type(view()).__new__(type(view()))
    assert not hasattr(empty, "_origin")
    assert not hasattr(empty, "_loc")
    assert copy.copy(view()).path == ("c", "x")


def test_a_frozen_list_differs_from_other_items_only() -> None:
    items = FrozenList([1, 2])
    assert not (items != [1, 2])  # noqa: SIM202  # the operator under test
    assert items != [1]
    assert not (items != (1, 2))  # noqa: SIM202  # the operator under test
    assert items != 5


# --- actor and stack ------------------------------------------------------------------------


def test_a_file_is_resolved_once_to_tell_whether_it_is_the_packages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(changelog, "_PACKAGE_FRAME_CACHE", {})
    resolved: list[str] = []
    real = changelog.os.path.realpath

    def realpath(path: str) -> str:
        resolved.append(path)
        return real(path)

    monkeypatch.setattr(changelog.os.path, "realpath", realpath)
    own = changelog.__file__
    for _ in range(3):
        assert changelog._is_package_file(own) is True
        assert changelog._is_package_file(__file__) is False
    assert resolved == [own, __file__]


def test_a_stack_of_package_frames_only_is_shown_as_it_is(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "_is_package_file", lambda _name: True)
    stack = ChangeLogEntry("x").stack
    assert stack
    assert all(line.startswith('File "') for line in stack)


# --- layout ---------------------------------------------------------------------------------


def _headers(lines: list[str], width: int) -> list[str]:
    assert all(line[width : width + 3] == " : " for line in lines), lines
    return [line[:width].strip() for line in lines if line[:width].strip()]


def test_the_layout_uses_the_width_and_the_line_limit_everywhere() -> None:
    long = [f"item number {number} of a long list" for number in range(20)]
    entry = ChangeLogEntry("x", capture_stack=False, action="update", value=long, default=long)
    lines = entry.format_detailed(data_lines_to_show=3, header_column_width=30)
    assert _headers(lines, 30) == [
        "Change UUID",
        "Object UUID",
        "Created Time",
        "Action",
        "Value",
        "Default",
    ]
    for header in ("Value", "Default"):
        start = next(i for i, line in enumerate(lines) if line.startswith(header))
        block = lines[start : start + 4]
        assert [line[:30].strip() for line in block] == [header, "", "", ""]
        assert block[3].endswith(" : ...")


def test_the_old_value_is_shown_right_after_the_new_one() -> None:
    entry = ChangeLogEntry("x", capture_stack=False, extra_note="n", value=2, old_value=1)
    assert _headers(entry.format_detailed(), 17)[-3:] == ["Value", "Old Value", "Extra Note"]


def test_a_value_that_is_not_text_is_rendered() -> None:
    entry = ChangeLogEntry("x", value=1).replace(extra={"value": [1]})
    assert entry.format_data("value", 5, 5) == ["Value : [1]"]


def test_a_value_with_an_empty_repr_is_shown_empty() -> None:
    entry = ChangeLogEntry("x", value=Named(""))
    assert entry.format_data("value", 5, 5) == ["Value : "]


def test_a_location_without_text_is_shown_by_its_repr() -> None:
    entry = ChangeLogEntry("x", location=Named("the place"))
    assert entry.format_data("location", 5, 8) == ["Location : the place"]


def test_a_configuration_error_without_a_message_has_no_text() -> None:
    assert str(ConfigKeyError()) == ""
    assert str(ConfigKeyError("missing 'a'")) == "missing 'a'"
