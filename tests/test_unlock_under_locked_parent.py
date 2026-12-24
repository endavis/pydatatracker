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
    parent.lock()
    child = parent["c"]
    with pytest.raises(RuntimeError, match=r"locked by a parent.*unlock the parent"):
        child.unlock()
    assert child._tracking_locked
    assert parent._tracking_locked


def test_refusal_changes_nothing_and_logs_nothing() -> None:
    parent = _dict_tree()
    parent.lock()
    child = parent["c"]
    before_child = len(child.tracking_changes())
    before_parent = len(parent.tracking_changes())
    with pytest.raises(RuntimeError):
        child.unlock()
    assert len(child.tracking_changes()) == before_child
    assert len(parent.tracking_changes()) == before_parent
    with pytest.raises(RuntimeError):
        child["x"] = 2
    assert child.copy() == {"x": 1}


@pytest.mark.parametrize("make", [_dict_tree, _list_tree, _attr_tree])
def test_child_unlock_works_after_parent_unlock(make: Callable[[], TrackedDict]) -> None:
    parent = make()
    parent.lock()
    parent.unlock()
    child = parent["c"]
    assert not child._tracking_locked
    child.unlock()
    assert not child._tracking_locked


def test_parent_unlock_still_unlocks_children() -> None:
    parent = _dict_tree()
    parent.lock()
    parent.unlock()
    parent["c"]["x"] = 5
    assert parent["c"].copy() == {"x": 5}


def test_unlocked_parent_allows_child_unlock() -> None:
    parent = _dict_tree()
    child = parent["c"]
    child.lock()
    child.unlock()
    assert not child._tracking_locked
    child["x"] = 3


def test_standalone_child_unlock_works() -> None:
    child = TrackedDict({"x": 1})
    child.lock()
    child.unlock()
    child["x"] = 2


def test_multi_parent_child_unlockable_only_when_no_parent_locks() -> None:
    shared = TrackedDict({"x": 1})
    p1 = TrackedDict()
    p2 = TrackedDict()
    p1["c"] = shared
    p2["c"] = shared
    p1.lock()
    p2.lock()
    with pytest.raises(RuntimeError):
        shared.unlock()
    p1.unlock()
    assert _is_locked(shared)
    with pytest.raises(RuntimeError):
        shared.unlock()
    p2.unlock()
    assert not _is_locked(shared)
    shared.unlock()


def test_grandchild_unlock_raises_under_locked_root() -> None:
    root = TrackedDict({"a": {"b": {"x": 1}}}, tracking_auto_convert=True)
    root.lock()
    with pytest.raises(RuntimeError):
        root["a"]["b"].unlock()
    assert root["a"]["b"]._tracking_locked


def test_list_child_in_list_parent() -> None:
    parent = TrackedList([[1]], tracking_auto_convert=True)
    parent.lock()
    with pytest.raises(RuntimeError):
        parent[0].unlock()


def test_attribute_unlock_keeps_value_and_object_locked() -> None:
    root = _attr_tree()
    root.lock()
    holder = root["c"]
    holder.unlock("profile")
    assert holder._tracking_locked
    assert holder.profile._tracking_locked
    with pytest.raises(RuntimeError):
        holder.profile["score"] = 2
    with pytest.raises(RuntimeError):
        holder.profile = {"score": 3}


def test_attribute_unlock_on_unlocked_parent_unlocks_value() -> None:
    holder = _Holder()
    holder.lock("profile")
    holder.unlock("profile")
    holder.profile["score"] = 2
    assert holder.profile.copy() == {"score": 2}


def test_attribute_locked_by_parent_attribute_lock() -> None:
    root = _Outer()
    root.lock("inner")
    with pytest.raises(RuntimeError):
        root.inner.unlock()
    root.unlock("inner")
    root.inner.unlock()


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
    child.unlock()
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
    obj.unlock()
    assert owned
    assert all(owned)
