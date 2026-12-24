"""A child cannot be unlocked on its own while a parent locks it (#194)."""

from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList


class _Holder(TrackedAttr):
    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)
        self.profile = {"score": 1}
        self.tracking_add_attribute_to_monitor("profile")


class _Outer(TrackedAttr):
    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)
        self.inner = _Holder()
        self.tracking_add_attribute_to_monitor("inner")


def _is_locked(node: TrackedDict) -> bool:
    return bool(node._tracking_locked)


def _dict_tree() -> TrackedDict:
    return TrackedDict({"c": {"x": 1}}, tracking_auto_convert=True)


def _list_tree() -> TrackedDict:
    return TrackedDict({"c": [1]}, tracking_auto_convert=True)


def _attr_tree() -> TrackedDict:
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = _Holder()
    return root


@pytest.mark.parametrize("make", [_dict_tree, _list_tree, _attr_tree])
def test_child_unlock_raises_under_locked_parent(make: Callable[[], TrackedDict]) -> None:
    parent = make()
    parent.tracking_lock()
    child = parent["c"]
    with pytest.raises(RuntimeError, match=r"locked by a parent.*unlock the parent"):
        child.tracking_unlock()
    assert child._tracking_locked
    assert parent._tracking_locked


def test_refusal_changes_nothing_and_logs_nothing() -> None:
    parent = _dict_tree()
    parent.tracking_lock()
    child = parent["c"]
    before_child = len(child.tracking_changes())
    before_parent = len(parent.tracking_changes())
    with pytest.raises(RuntimeError):
        child.tracking_unlock()
    assert len(child.tracking_changes()) == before_child
    assert len(parent.tracking_changes()) == before_parent
    with pytest.raises(RuntimeError):
        child["x"] = 2
    assert child.copy() == {"x": 1}


@pytest.mark.parametrize("make", [_dict_tree, _list_tree, _attr_tree])
def test_child_unlock_works_after_parent_unlock(make: Callable[[], TrackedDict]) -> None:
    parent = make()
    parent.tracking_lock()
    parent.tracking_unlock()
    child = parent["c"]
    assert not child._tracking_locked
    child.tracking_unlock()
    assert not child._tracking_locked


def test_parent_unlock_still_unlocks_children() -> None:
    parent = _dict_tree()
    parent.tracking_lock()
    parent.tracking_unlock()
    parent["c"]["x"] = 5
    assert parent["c"].copy() == {"x": 5}


def test_unlocked_parent_allows_child_unlock() -> None:
    parent = _dict_tree()
    child = parent["c"]
    child.tracking_lock()
    child.tracking_unlock()
    assert not child._tracking_locked
    child["x"] = 3


def test_standalone_child_unlock_works() -> None:
    child = TrackedDict({"x": 1})
    child.tracking_lock()
    child.tracking_unlock()
    child["x"] = 2


def test_multi_parent_child_unlockable_only_when_no_parent_locks() -> None:
    shared = TrackedDict({"x": 1})
    p1 = TrackedDict()
    p2 = TrackedDict()
    p1["c"] = shared
    p2["c"] = shared
    p1.tracking_lock()
    p2.tracking_lock()
    with pytest.raises(RuntimeError):
        shared.tracking_unlock()
    p1.tracking_unlock()
    assert _is_locked(shared)
    with pytest.raises(RuntimeError):
        shared.tracking_unlock()
    p2.tracking_unlock()
    assert not _is_locked(shared)
    shared.tracking_unlock()


def test_grandchild_unlock_raises_under_locked_root() -> None:
    root = TrackedDict({"a": {"b": {"x": 1}}}, tracking_auto_convert=True)
    root.tracking_lock()
    with pytest.raises(RuntimeError):
        root["a"]["b"].tracking_unlock()
    assert root["a"]["b"]._tracking_locked


def test_list_child_in_list_parent() -> None:
    parent = TrackedList([[1]], tracking_auto_convert=True)
    parent.tracking_lock()
    with pytest.raises(RuntimeError):
        parent[0].tracking_unlock()


def test_attribute_unlock_keeps_value_and_object_locked() -> None:
    root = _attr_tree()
    root.tracking_lock()
    holder = root["c"]
    holder.tracking_unlock("profile")
    assert holder._tracking_locked
    assert holder.profile._tracking_locked
    with pytest.raises(RuntimeError):
        holder.profile["score"] = 2
    with pytest.raises(RuntimeError):
        holder.profile = {"score": 3}


def test_attribute_unlock_on_unlocked_parent_unlocks_value() -> None:
    holder = _Holder()
    holder.tracking_lock("profile")
    holder.tracking_unlock("profile")
    holder.profile["score"] = 2
    assert holder.profile.copy() == {"score": 2}


def test_attribute_locked_by_parent_attribute_lock() -> None:
    root = _Outer()
    root.tracking_lock("inner")
    with pytest.raises(RuntimeError):
        root.inner.tracking_unlock()
    root.tracking_unlock("inner")
    root.inner.tracking_unlock()


def test_check_runs_while_the_tree_lock_is_held(monkeypatch: pytest.MonkeyPatch) -> None:
    """The parent-lock check and the flag changes must be atomic under the tree lock."""
    owned: list[bool] = []
    original = TrackedDict._tracking_any_parent_locks

    def recording(self: TrackedDict) -> bool:
        lock: Any = self._tracking_tree_lock
        owned.append(bool(lock._is_owned()))
        return original(self)

    monkeypatch.setattr(TrackedDict, "_tracking_any_parent_locks", recording)
    child = TrackedDict()
    child.tracking_unlock()
    assert owned
    assert all(owned)


def test_trackedattr_check_runs_while_the_tree_lock_is_held(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The whole-object TrackedAttr unlock checks under the tree lock too."""
    owned: list[bool] = []
    original = TrackedAttr._tracking_any_parent_locks

    def recording(self: TrackedAttr) -> bool:
        lock: Any = self._tracking_tree_lock
        owned.append(bool(lock._is_owned()))
        return original(self)

    monkeypatch.setattr(TrackedAttr, "_tracking_any_parent_locks", recording)
    obj = TrackedAttr()
    obj.tracking_unlock()
    assert owned
    assert all(owned)
