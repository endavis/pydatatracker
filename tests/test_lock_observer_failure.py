"""An observer failure during lock()/unlock() must not leave a partly locked tree (#193)."""

from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList


def _boom(entry: ChangeLogEntry) -> None:
    raise ConnectionError("sink is down")


def _boom2(entry: ChangeLogEntry) -> None:
    raise TimeoutError("sink is slow")


def _own_actions(node: TrackedDict | TrackedList | TrackedAttr) -> list[str]:
    return [
        e.extra["action"]
        for e in node.tracking_changes()
        if e.tracked_item_uuid == node._tracking_uuid and e.extra.get("location") is None
    ]


def _tree() -> TrackedDict:
    return TrackedDict({"a": {}, "b": {}}, tracking_auto_convert=True)


def test_lock_observer_failure_locks_whole_tree() -> None:
    parent = _tree()
    parent["a"].tracking_add_observer(_boom)
    with pytest.raises(ConnectionError):
        parent.tracking_lock()
    assert parent._tracking_locked
    assert parent["a"]._tracking_locked
    assert parent["b"]._tracking_locked
    with pytest.raises(RuntimeError):
        parent["b"]["x"] = 1
    assert "lock" in _own_actions(parent)


def test_unlock_observer_failure_unlocks_whole_tree() -> None:
    parent = _tree()
    parent.tracking_lock()
    parent["a"].tracking_add_observer(_boom)
    with pytest.raises(ConnectionError):
        parent.tracking_unlock()
    assert not parent._tracking_locked
    assert not parent["a"]._tracking_locked
    assert not parent["b"]._tracking_locked
    parent["b"]["x"] = 1
    assert "unlock" in _own_actions(parent)


def test_list_parent_lock_observer_failure() -> None:
    parent = TrackedList([[], []], tracking_auto_convert=True)
    parent[0].tracking_add_observer(_boom)
    with pytest.raises(ConnectionError):
        parent.tracking_lock()
    assert parent._tracking_locked
    assert parent[1]._tracking_locked
    assert "lock" in _own_actions(parent)


def test_multiple_observer_failures_raise_group_and_lock_everything() -> None:
    parent = _tree()
    parent["a"].tracking_add_observer(_boom)
    parent["b"].tracking_add_observer(_boom2)
    with pytest.raises(ExceptionGroup) as info:
        parent.tracking_lock()
    assert "2 observers raised during lock()" in str(info.value)
    assert {type(e) for e in info.value.exceptions} == {ConnectionError, TimeoutError}
    assert parent["a"]._tracking_locked
    assert parent["b"]._tracking_locked
    assert "lock" in _own_actions(parent)


def test_trackedattr_lock_observer_failure() -> None:
    obj: Any = TrackedAttr(tracking_auto_convert=True)
    obj.tracking_add_attribute_to_monitor("d")
    obj.tracking_add_attribute_to_monitor("e")
    obj.d = {}
    obj.e = {}
    obj.d.tracking_add_observer(_boom)
    with pytest.raises(ConnectionError):
        obj.tracking_lock()
    assert obj._tracking_locked
    assert obj.d._tracking_locked
    assert obj.e._tracking_locked
    assert obj._tracking_locked_attributes == {"d", "e"}
    assert "lock" in _own_actions(obj)


def test_trackedattr_unlock_observer_failure() -> None:
    obj: Any = TrackedAttr(tracking_auto_convert=True)
    obj.tracking_add_attribute_to_monitor("d")
    obj.tracking_add_attribute_to_monitor("e")
    obj.d = {}
    obj.e = {}
    obj.tracking_lock()
    obj.d.tracking_add_observer(_boom)
    with pytest.raises(ConnectionError):
        obj.tracking_unlock()
    assert not obj._tracking_locked
    assert not obj.d._tracking_locked
    assert not obj.e._tracking_locked
    assert not obj._tracking_locked_attributes
    assert "unlock" in _own_actions(obj)


def test_diamond_child_is_locked_once() -> None:
    shared: Any = TrackedDict()
    left = TrackedDict()
    right = TrackedDict()
    root = TrackedDict()
    root["left"] = left
    root["right"] = right
    left["s"] = shared
    right["s"] = shared
    root.tracking_lock()
    assert shared._tracking_locked
    assert [e.extra["action"] for e in shared.tracking_changes()].count("lock") == 1
    root.tracking_unlock()
    assert not shared._tracking_locked
    assert [e.extra["action"] for e in shared.tracking_changes()].count("unlock") == 1
