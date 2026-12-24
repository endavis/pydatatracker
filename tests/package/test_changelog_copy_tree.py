"""Tests: the tree and stack of an entry and of its copies cannot be changed (#52, #224)."""

import pytest

from pydatatracker import TrackedDict
from pydatatracker.utils.changelog import ChangeLogEntry


def test_copy_keeps_the_tree_and_it_cannot_be_changed() -> None:
    entry = ChangeLogEntry("uuid-1", capture_stack=False, type="set").replace(
        tree=[{"type": "TrackedDict", "uuid": "a"}]
    )
    copied = entry.copy("set", "uuid-2")
    assert copied.tree == [{"type": "TrackedDict", "uuid": "a"}]
    with pytest.raises(AttributeError):
        copied.tree.append("b")  # type: ignore[attr-defined]
    with pytest.raises(TypeError):
        copied.tree[0]["uuid"] = "b"
    with pytest.raises(AttributeError):
        copied.tree = []  # type: ignore[assignment]
    assert entry.tree == [{"type": "TrackedDict", "uuid": "a"}]


def test_copy_keeps_the_stack_and_it_cannot_be_changed() -> None:
    entry = ChangeLogEntry("uuid-1", capture_stack=False, type="set").replace(stack=["frame1"])
    copied = entry.copy("set", "uuid-2")
    assert copied.stack == ["frame1"]
    with pytest.raises(AttributeError):
        copied.stack.append("frame2")  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        copied.stack = []  # type: ignore[assignment]
    assert entry.stack == ["frame1"]


def test_nested_change_does_not_leak_into_child_tree() -> None:
    d = TrackedDict({"c": {}}, tracking_auto_convert=True)
    c = d["c"]
    c["x"] = 1
    child_entry = c.tracking_changes()[-1]
    parent_entry = d.tracking_changes()[-1]
    assert len(child_entry.tree) == 1
    assert len(parent_entry.tree) == 2
    assert parent_entry.tree[1:] == child_entry.tree


def test_two_ancestors_each_get_own_tree() -> None:
    d = TrackedDict({"a": {"b": {}}}, tracking_auto_convert=True)
    b = d["a"]["b"]
    b["x"] = 1
    a = d["a"]
    entries = [b.tracking_changes()[-1], a.tracking_changes()[-1], d.tracking_changes()[-1]]
    assert len({id(e.tree) for e in entries}) == 3
    assert len(entries[0].tree) == 1
    assert len(entries[1].tree) == len(entries[0].tree) + 1
    assert len(entries[2].tree) == len(entries[1].tree) + 1
