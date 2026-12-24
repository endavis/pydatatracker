"""Parents are forwarded through the child's parent table, and observers are unique."""

import copy
import gc
import pickle
from collections.abc import Callable, ItemsView
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase
from pydatatracker.utils.changelog import ChangeLogEntry


class Declared(TrackedAttr):
    """TrackedAttr whose attribute is declared in ``_tracking_fields``."""

    _tracking_fields = ("data",)
    data: Any

    def __init__(self, data: object) -> None:
        self.data = data
        super().__init__(tracking_auto_convert=False)


class Added(TrackedAttr):
    """TrackedAttr whose attribute is added with ``tracking_add_attribute_to_monitor``."""

    def __init__(self, data: object) -> None:
        super().__init__(tracking_auto_convert=False)
        self.data = data
        self.tracking_add_attribute_to_monitor("data")


def _entries(tracked: TrackBase) -> int:
    return sum(len(v) for v in tracked._tracking_observers.values())


def _store_dict(child: TrackBase) -> TrackedDict:
    parent = TrackedDict(tracking_record_init=False)
    parent["c"] = child
    return parent


# ---- dead parents leave nothing -------------------------------------------


@pytest.mark.parametrize("make", [_store_dict, Declared, Added])
def test_collected_parents_leave_nothing_on_the_child(
    make: Callable[[TrackBase], TrackBase],
) -> None:
    shared = TrackedDict({"mode": "prod"})
    for _ in range(50):
        parent = make(shared)
        assert shared._tracking_parents
        del parent
    gc.collect()
    assert shared._tracking_parents == {}
    assert _entries(shared) == 0
    shared["x"] = 1
    assert shared._tracking_parents == {}


def test_parent_entry_is_removed_as_soon_as_the_parent_dies() -> None:
    child = TrackedDict()
    parent = _store_dict(child)
    assert len(child._tracking_parents) == 1
    del parent
    gc.collect()
    assert child._tracking_parents == {}


def test_death_callback_after_the_child_died_does_nothing() -> None:
    child = TrackedDict()
    parent = _store_dict(child)
    del child
    gc.collect()
    del parent
    gc.collect()


def test_death_callback_keeps_a_replaced_entry() -> None:
    child = TrackedDict()
    parent = _store_dict(child)
    old = child._tracking_parents[parent._tracking_uuid]
    other = child._tracking_parent_ref(parent)
    child._tracking_parents[parent._tracking_uuid] = other
    callback = old.__callback__
    callback(old)
    assert child._tracking_parents[parent._tracking_uuid] is other


def test_snapshot_survives_an_entry_removed_during_iteration() -> None:
    child = TrackedDict()
    keep = _store_dict(child)
    gone = _store_dict(child)
    parents = child._tracking_parents
    real_items = parents.items
    calls = {"n": 0}

    class Flaky(dict):
        def items(self) -> ItemsView[str, object]:  # type: ignore[override]
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("dictionary changed size during iteration")
            return real_items()

    child._tracking_parents = Flaky(parents)
    assert child._tracking_live_parents() == [keep, gone]
    assert calls["n"] == 2


def test_dead_parent_is_not_forwarded_to() -> None:
    child = TrackedDict()
    seen: list[ChangeLogEntry] = []
    child.tracking_add_observer(seen.append)
    parent = _store_dict(child)
    del parent
    gc.collect()
    child["a"] = 1
    assert len(seen) == 1


# ---- forwarding order and exactly-once -------------------------------------


def test_parents_are_notified_after_all_observers_in_link_order() -> None:
    child = TrackedDict(tracking_record_init=False)
    order: list[str] = []

    def user(name: str) -> Callable[[ChangeLogEntry], None]:
        def observer(_entry: ChangeLogEntry) -> None:
            order.append(name)

        return observer

    first = TrackedDict(tracking_record_init=False)
    second = TrackedDict(tracking_record_init=False)
    first.tracking_add_observer(user("first"))
    second.tracking_add_observer(user("second"))
    first["c"] = child
    second["c"] = child
    child.tracking_add_observer(user("late"), priority=99)
    child.tracking_add_observer(user("early"), priority=1)
    order.clear()
    child["a"] = 1
    assert order == ["early", "late", "first", "second"]


def test_one_child_in_two_parents_forwards_once_per_parent() -> None:
    child = TrackedDict(tracking_record_init=False)
    one = _store_dict(child)
    two = _store_dict(child)
    child["a"] = 1
    for parent in (one, two):
        entries = [e for e in parent.tracking_changes() if e.extra.get("location") == "c:a"]
        assert len(entries) == 1


def test_same_child_held_twice_by_one_parent_forwards_once() -> None:
    child = TrackedDict(tracking_record_init=False)
    parent = TrackedList(tracking_record_init=False)
    parent.append(child)
    parent.append(child)
    child["a"] = 1
    forwarded = [
        e for e in parent.tracking_changes() if str(e.extra.get("location", "")).endswith("a")
    ]
    assert len(forwarded) == 1


def test_observer_unlinking_the_child_mid_round_records_nothing_in_the_former_parent() -> None:
    child = TrackedDict(tracking_record_init=False)
    parent = _store_dict(child)
    child.tracking_add_observer(lambda _e: parent.pop("c"))
    child["a"] = 1
    assert [e for e in parent.tracking_changes() if e.extra.get("location") == "c:a"] == []
    assert child._tracking_parents == {}


def test_parent_observer_failure_is_collected_with_the_note() -> None:
    child = TrackedDict(tracking_record_init=False)
    parent = _store_dict(child)

    def boom(_entry: ChangeLogEntry) -> None:
        raise ValueError("parent observer")

    parent.tracking_add_observer(boom)
    with pytest.raises(ValueError, match="parent observer") as caught:
        child["a"] = 1
    assert any("already committed" in note for note in caught.value.__notes__)
    assert child["a"] == 1


def test_child_and_parent_failures_form_a_group_and_every_parent_still_runs() -> None:
    child = TrackedDict(tracking_record_init=False)
    one = _store_dict(child)
    two = _store_dict(child)
    seen: list[ChangeLogEntry] = []

    def boom(_entry: ChangeLogEntry) -> None:
        raise ValueError("x")

    child.tracking_add_observer(boom)
    one.tracking_add_observer(boom)
    two.tracking_add_observer(seen.append)
    with pytest.raises(ExceptionGroup) as caught:
        child["a"] = 1
    assert len(caught.value.exceptions) == 2
    assert len(seen) == 1


# ---- copying, pickling, tracking_parent= ------------------------------------


def test_tracking_parent_argument_links_and_forwards() -> None:
    parent = TrackedDict(tracking_record_init=False)
    child = TrackedDict(tracking_parent=parent, tracking_location="k", tracking_record_init=False)
    child["a"] = 1
    assert parent.tracking_changes()[-1].extra["location"] == "k:a"
    assert _entries(child) == 0


@pytest.mark.parametrize("clone", [copy.deepcopy, lambda t: pickle.loads(pickle.dumps(t))])
def test_copies_keep_forwarding(clone: Callable[[TrackedDict], TrackedDict]) -> None:
    parent = TrackedDict(tracking_auto_convert=True)
    parent["c"] = {}
    restored = clone(parent)
    restored["c"]["a"] = 1
    assert restored.tracking_changes()[-1].extra["location"] == "c:a"
    assert len(restored["c"]._tracking_parents) == 1


# ---- the same observer twice ------------------------------------------------


def test_reregistering_at_another_priority_moves_the_observer() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    seen: list[ChangeLogEntry] = []
    order: list[str] = []
    tracked.tracking_add_observer(seen.append, priority=10)
    tracked.tracking_add_observer(lambda _e: order.append("mid"), priority=20)
    tracked.tracking_add_observer(seen.append, priority=30)
    tracked["a"] = 1
    assert len(seen) == 1
    assert tracked._tracking_observers[10] == []
    assert len(tracked._tracking_observers[30]) == 1
    assert _entries(tracked) == 2


def test_reregistering_at_the_same_priority_keeps_its_place() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    order: list[str] = []

    def first(_entry: ChangeLogEntry) -> None:
        order.append("first")

    tracked.tracking_add_observer(first)
    tracked.tracking_add_observer(lambda _e: order.append("second"))
    tracked.tracking_add_observer(first)
    tracked["a"] = 1
    assert order == ["first", "second"]


class _Obs:
    def __init__(self) -> None:
        self.calls = 0

    def on_change(self, _entry: ChangeLogEntry) -> None:
        self.calls += 1


def test_equal_bound_methods_are_one_observer_across_priorities() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    obs = _Obs()
    tracked.tracking_add_observer(obs.on_change, priority=5)
    tracked.tracking_add_observer(obs.on_change, priority=70, weak=True)
    tracked["a"] = 1
    assert obs.calls == 1
    assert _entries(tracked) == 1


def test_distinct_owners_of_one_method_are_distinct_observers() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    one, two = _Obs(), _Obs()
    tracked.tracking_add_observer(one.on_change, priority=1)
    tracked.tracking_add_observer(two.on_change, priority=2)
    tracked["a"] = 1
    assert (one.calls, two.calls) == (1, 1)


def test_builtin_bound_methods_are_deduplicated() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    sink: list[ChangeLogEntry] = []
    tracked.tracking_add_observer(sink.append, priority=1)
    tracked.tracking_add_observer(sink.append, priority=2)
    tracked["a"] = 1
    assert len(sink) == 1


class _Unhashable:
    __hash__ = None  # type: ignore[assignment]

    def __init__(self, tag: str) -> None:
        self.tag = tag
        self.calls = 0

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Unhashable) and other.tag == self.tag

    def __call__(self, _entry: ChangeLogEntry) -> None:
        self.calls += 1


def test_unhashable_observers_are_deduplicated_by_equality() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    one, same, other = _Unhashable("a"), _Unhashable("a"), _Unhashable("b")
    tracked.tracking_add_observer(one, priority=1)
    tracked.tracking_add_observer(same, priority=2)
    tracked.tracking_add_observer(other, priority=3)
    tracked["a"] = 1
    assert (one.calls, same.calls, other.calls) == (1, 0, 1)


def test_removal_clears_the_lookup_so_the_observer_can_return() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    seen: list[ChangeLogEntry] = []
    tracked.tracking_add_observer(seen.append, priority=1)
    tracked.tracking_remove_observer(seen.append)
    assert tracked._tracking_observer_index == {}
    tracked.tracking_add_observer(seen.append, priority=2)
    tracked["a"] = 1
    assert len(seen) == 1


def test_collected_weak_observer_is_dropped_from_the_lookup() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    obs = _Obs()
    tracked.tracking_add_observer(obs.on_change, weak=True)
    del obs
    gc.collect()
    tracked["a"] = 1
    assert tracked._tracking_observer_index == {}
    assert _entries(tracked) == 0
