"""Mutators must record a change even when a stored value's repr() raises (#196)."""

from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase
from pydatatracker.utils.changelog import ChangeLogEntry
from pydatatracker.utils.safe_repr import safe_repr


class Handle:
    """Stand-in for a closed resource whose repr() raises."""

    def __repr__(self) -> str:
        raise ValueError("connection closed")


class Sample(TrackedAttr):
    def __init__(self) -> None:
        super().__init__()
        self.res: Any = 1
        self.tracking_add_attribute_to_monitor("res")


def _observe(tracked: TrackBase) -> list[ChangeLogEntry]:
    seen: list[ChangeLogEntry] = []
    tracked.tracking_add_observer(seen.append)
    return seen


def test_safe_repr_passthrough() -> None:
    assert safe_repr([1, "a"]) == "[1, 'a']"


def test_safe_repr_placeholder() -> None:
    assert safe_repr(Handle()) == "<unrepresentable Handle: ValueError>"


@pytest.mark.parametrize("snapshots", [False, True])
def test_list_append_records_and_notifies(snapshots: bool) -> None:
    items = TrackedList([1], tracking_capture_snapshots=snapshots)
    seen = _observe(items)
    before = len(items.tracking_changes())
    items.append(Handle())
    assert len(items) == 2
    assert len(items.tracking_changes()) == before + 1
    assert len(seen) == 1


@pytest.mark.parametrize("snapshots", [False, True])
def test_dict_setitem_records_and_notifies(snapshots: bool) -> None:
    data = TrackedDict(tracking_capture_snapshots=snapshots)
    seen = _observe(data)
    before = len(data.tracking_changes())
    data["k"] = Handle()
    assert len(data.tracking_changes()) == before + 1
    assert len(seen) == 1


def test_list_pop_and_replace_record_one_entry_each() -> None:
    items = TrackedList([Handle(), 2])
    seen = _observe(items)
    before = len(items.tracking_changes())
    items[1] = Handle()
    assert len(items.tracking_changes()) == before + 1
    items.pop(0)
    assert len(items.tracking_changes()) == before + 2
    assert len(seen) == 2


def test_dict_del_and_replace_record_one_entry_each() -> None:
    data = TrackedDict({"a": Handle(), "b": Handle()})
    seen = _observe(data)
    before = len(data.tracking_changes())
    data["a"] = 1
    assert len(data.tracking_changes()) == before + 1
    del data["b"]
    assert len(data.tracking_changes()) == before + 2
    assert len(seen) == 2


def test_attribute_set_replace_and_delete() -> None:
    sample = Sample()
    seen = _observe(sample)
    before = len(sample.tracking_changes())
    sample.res = Handle()
    assert len(sample.tracking_changes()) == before + 1
    sample.res = Handle()
    assert len(sample.tracking_changes()) == before + 2
    sample.res = 3
    assert len(sample.tracking_changes()) == before + 3
    assert len(seen) == 3


def test_nested_container_holding_raising_value() -> None:
    outer = TrackedList()
    seen = _observe(outer)
    before = len(outer.tracking_changes())
    outer.append([Handle()])
    outer.append({"h": Handle()})
    assert len(outer.tracking_changes()) == before + 2
    assert len(seen) == 2


def test_construction_with_raising_content_records_init() -> None:
    items = TrackedList([Handle()], tracking_record_init=True)
    data = TrackedDict({"h": Handle()}, tracking_record_init=True)
    assert [c.extra.get("action") for c in items.tracking_changes()].count("init") == 1
    assert [c.extra.get("action") for c in data.tracking_changes()].count("init") == 1
