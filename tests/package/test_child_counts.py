"""A container counts the occurrences of each child it holds instead of rescanning for them."""

from __future__ import annotations

import copy
import operator
import pickle
import sys
from collections.abc import Callable, Iterable
from functools import partial
from types import FrameType
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase
from pydatatracker.utils.changelog import ChangeLogEntry


def _entry(container: TrackBase, child: TrackBase) -> dict[str, Any]:
    entry: dict[str, Any] = container._tracking_child_tracked_items[child._tracking_uuid]
    return entry


def _held(container: Any) -> list[Any]:  # noqa: ANN401  # any tracked container
    if isinstance(container, TrackedList):
        return list(list.__iter__(container))
    if isinstance(container, TrackedDict):
        return list(dict.values(container))
    return [container.__dict__.get(name) for name in container._tracking_attributes_to_monitor]


def assert_counts_match(container: Any) -> None:  # noqa: ANN401  # any tracked container
    """Every linked child's count equals its real occurrences; nothing else is linked."""
    held = [value for value in _held(container) if isinstance(value, TrackBase)]
    linked = container._tracking_child_tracked_items
    unlinked = container._tracking_unlinked_counts
    for entry in linked.values():
        item = entry["item"]
        occurrences = sum(1 for value in held if value is item)
        # A child linked through ``tracking_parent=`` and never stored has count 0.
        assert entry["count"] == occurrences, (entry["count"], occurrences)
    for value in held:
        if value._tracking_uuid not in linked:
            assert unlinked.get(id(value), 0) == sum(1 for other in held if other is value)
    assert all(count > 0 for count in unlinked.values())


def _forwarded(parent: Any, child: Any, number: int) -> int:  # noqa: ANN401  # any container
    before = len(parent.tracking_changes())
    child["probe"] = number
    return len(parent.tracking_changes()) - before


def _latest_location(parent: Any) -> Any:  # noqa: ANN401  # any container
    return parent.tracking_changes()[-1].extra["location"]


def _list_with(child: TrackedDict, times: int = 2) -> TrackedList:
    parent = TrackedList()
    for _ in range(times):
        parent.append(child)
    return parent


# -- counts follow every list mutation


def test_list_counts_follow_each_mutation() -> None:
    child = TrackedDict()
    parent = TrackedList([child, 1, child])
    assert _entry(parent, child)["count"] == 2

    parent.append(child)
    parent.insert(0, child)
    parent.extend([child, child])
    assert _entry(parent, child)["count"] == 6
    assert_counts_match(parent)

    parent[1] = 5
    del parent[0]
    parent.pop()
    parent.remove(child)
    assert_counts_match(parent)
    parent[0:2] = [child, child, child]
    assert_counts_match(parent)
    del parent[0:2]
    parent.reverse()
    assert_counts_match(parent)
    parent *= 3
    assert_counts_match(parent)
    parent.clear()
    assert child._tracking_uuid not in parent._tracking_child_tracked_items
    assert_counts_match(parent)


def test_list_unlinks_only_after_the_last_occurrence() -> None:
    child = TrackedDict()
    parent = _list_with(child, 3)
    parent.pop()
    parent.pop()
    assert _forwarded(parent, child, 1) == 1
    parent.pop()
    assert _forwarded(parent, child, 2) == 0
    assert_counts_match(parent)


def test_list_imul_multiplies_the_counts() -> None:
    child = TrackedDict()
    parent = TrackedList([child, 1, child])
    parent *= 3
    assert _entry(parent, child)["count"] == 6
    parent *= 1
    assert _entry(parent, child)["count"] == 6
    parent *= 0
    assert not parent._tracking_child_tracked_items
    assert_counts_match(parent)


def test_list_self_assignment_keeps_the_count() -> None:
    child = TrackedDict()
    parent = TrackedList([child])
    parent[0] = parent[0]
    parent[0:1] = [parent[0]]
    assert _entry(parent, child)["count"] == 1
    assert _forwarded(parent, child, 1) == 1


def test_list_slice_assignment_counts_each_old_and_new_occurrence() -> None:
    child, other = TrackedDict(), TrackedDict()
    parent = TrackedList([child, other, child])
    parent[0:2] = [other, other]
    assert _entry(parent, other)["count"] == 2
    assert _entry(parent, child)["count"] == 1
    parent[::2] = [child, child]
    assert_counts_match(parent)
    assert other._tracking_uuid in parent._tracking_child_tracked_items


# -- recorded removed items keep their value


def test_removed_items_still_record_what_the_change_log_always_did() -> None:
    first, second = TrackedDict(), TrackedDict()
    parent = TrackedList([first, second])
    parent[0] = parent[0]
    assert "removed_items" not in parent.tracking_changes()[-1].extra

    parent[0:2] = [first]
    assert parent.tracking_changes()[-1].extra["removed_items"] == repr([second])

    dct = TrackedDict({"a": 1, "b": 2})
    before = len(dct.tracking_changes())
    dct.update(a=dct["a"])
    assert len(dct.tracking_changes()) == before  # an equal value records nothing
    dct.update(a=dct["a"], c=3)
    assert dct.tracking_changes()[-1].extra["removed_items"] == "[]"


# -- the location of a held child


def test_list_reports_the_first_index_of_a_repeated_child() -> None:
    child = TrackedDict()
    parent = TrackedList([1, child, child])
    child["x"] = 1
    assert _latest_location(parent) == "1:x"
    parent.pop(1)
    child["x"] = 2
    assert _latest_location(parent) == "1:x"
    parent.insert(0, 0)
    child["x"] = 3
    assert _latest_location(parent) == "2:x"
    parent.reverse()
    child["x"] = 4
    assert _latest_location(parent) == "0:x"


def test_list_forwarding_does_not_search_when_nothing_moved(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    child = TrackedDict()
    parent = TrackedList([1, 2, child])
    calls: list[int] = []
    real = operator.indexOf

    def spy(items: Iterable[object], value: object) -> int:
        calls.append(1)
        return real(items, value)

    monkeypatch.setattr(operator, "indexOf", spy)
    child["x"] = 1
    child["x"] = 2
    assert calls == []

    parent.insert(0, 0)
    child["x"] = 3
    assert _latest_location(parent) == "3:x"
    assert len(calls) == 1
    child["x"] = 4
    assert len(calls) == 1


# -- dict: the first key holding a child


def test_dict_first_key_moves_when_an_earlier_key_takes_the_child() -> None:
    first, second = TrackedDict(), TrackedDict()
    parent = TrackedDict({"k1": 5, "k2": first, "k3": first})
    del parent["k3"]
    parent["k1"] = first
    del parent["k2"]
    first["x"] = 1
    assert _latest_location(parent) == "k1:x"
    assert second is not first


def test_dict_location_moves_to_the_first_key_after_a_relocating_removal() -> None:
    child = TrackedDict()
    parent = TrackedDict({"k1": 5, "k2": child, "k3": child})
    parent["k1"] = child
    del parent["k3"]
    child["x"] = 1
    assert _latest_location(parent) == "k1:x"
    assert_counts_match(parent)


def test_dict_counts_follow_each_mutation() -> None:
    child = TrackedDict()
    parent = TrackedDict({"a": child, "b": child})
    assert _entry(parent, child)["count"] == 2
    parent["c"] = child
    parent.setdefault("d", child)
    parent.update(e=child, f=child)
    assert _entry(parent, child)["count"] == 6
    del parent["a"]
    parent.pop("b")
    parent.popitem()
    parent["c"] = 1
    parent.update(d=2)
    assert_counts_match(parent)
    assert _forwarded(parent, child, 1) == 1
    parent.clear()
    assert _forwarded(parent, child, 2) == 0
    assert_counts_match(parent)


def test_dict_overwriting_a_key_with_the_same_child_keeps_the_count() -> None:
    child = TrackedDict()
    parent = TrackedDict({"a": child})
    parent["a"] = parent["a"]
    parent.update(a=parent["a"])
    assert _entry(parent, child)["count"] == 1
    assert_counts_match(parent)


def test_dict_setdefault_whose_hook_sets_the_key_releases_the_default() -> None:
    child = TrackedDict()

    class Hooked(TrackedDict):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
            if location == "k" and not dict.__contains__(self, "k"):
                dict.__setitem__(self, "k", "set by the hook")
            return value

    parent = Hooked()
    assert parent.setdefault("k", child) == "set by the hook"
    assert child._tracking_uuid not in parent._tracking_child_tracked_items
    assert_counts_match(parent)


# -- a call that raises puts links and counts back


class _BoomError(Exception):
    pass


class _FailingList(TrackedList):
    """Raises for a value named ``"boom"``, after earlier items were stored."""

    def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
        if value == "boom":
            raise _BoomError
        return value


class _FailingDict(TrackedDict):
    def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
        if value == "boom":
            raise _BoomError
        return value


def _failing_calls(parent: Any, items: list[Any]) -> list[Callable[[], Any]]:  # noqa: ANN401  # any container
    if isinstance(parent, TrackedList):
        return [
            lambda: parent.extend([*items, "boom"]),
            lambda: parent.__setitem__(slice(0, 1), [*items, "boom"]),
            lambda: parent.__iadd__([*items, "boom"]),
        ]
    keys = [f"n{i}" for i in range(len(items))]
    return [
        lambda: parent.update({**dict(zip(keys, items, strict=True)), "z": "boom"}),
    ]


@pytest.mark.parametrize("kind", ["list", "dict"])
def test_a_hook_that_raises_leaves_no_new_link_and_keeps_old_counts(kind: str) -> None:
    held = TrackedDict()
    fresh = TrackedDict()
    parent: Any = _FailingList([held, 1]) if kind == "list" else _FailingDict({"a": held})
    for call in _failing_calls(parent, [held, fresh]):
        with pytest.raises(_BoomError):
            call()
        assert _entry(parent, held)["count"] == 1
        assert fresh._tracking_uuid not in parent._tracking_child_tracked_items
        assert fresh._tracking_parents == {}
        assert_counts_match(parent)


def test_a_hook_that_raises_restores_the_lock_state_of_a_new_child() -> None:
    child = TrackedDict()
    parent = _FailingList()
    parent.tracking_lock()
    with pytest.raises(RuntimeError):
        parent.append(child)
    assert child._tracking_locked is False

    parent.tracking_unlock()
    locked_child = TrackedDict()
    locked_child.tracking_lock()
    with pytest.raises(_BoomError):
        parent.extend([locked_child, "boom"])
    assert locked_child._tracking_locked is True
    assert not parent._tracking_child_tracked_items


def test_a_pre_linked_child_stays_linked_when_a_call_fails() -> None:
    parent = _FailingList()
    child = TrackedDict(tracking_parent=parent, tracking_location="slot")
    with pytest.raises(_BoomError):
        parent.extend([child, "boom"])
    assert child._tracking_uuid in parent._tracking_child_tracked_items
    assert _entry(parent, child)["count"] == 0
    assert _entry(parent, child)["location"] == "slot"


def test_a_child_a_hook_links_through_tracking_parent_is_unlinked_on_failure() -> None:
    built: list[TrackedDict] = []

    class Builder(TrackedList):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
            if value == "build":
                child = TrackedDict(tracking_parent=self, tracking_location=location)
                built.append(child)
                return child
            if value == "boom":
                raise _BoomError
            return value

    parent = Builder()
    with pytest.raises(_BoomError):
        parent.extend(["build", "boom"])
    assert not parent._tracking_child_tracked_items
    assert built[0]._tracking_parents == {}

    with pytest.raises(_BoomError):
        parent.append("boom")
    parent.append("build")
    assert _entry(parent, built[1])["count"] == 1


def test_a_single_append_whose_hook_builds_a_child_then_raises_leaves_no_link() -> None:
    class Builder(TrackedList):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
            TrackedDict(tracking_parent=self, tracking_location=location)
            raise _BoomError

    parent = Builder()
    with pytest.raises(_BoomError):
        parent.append(1)
    assert not parent._tracking_child_tracked_items


def test_a_builtin_write_that_fails_after_the_hook_leaves_no_link() -> None:
    child = TrackedDict()

    class Shrinking(TrackedList):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
            if value is child:
                del self[:]
            return value

    shrinking = Shrinking([1, 2, 3])
    with pytest.raises(IndexError):
        shrinking[2] = child
    assert not shrinking._tracking_child_tracked_items
    assert_counts_match(shrinking)


def test_a_nested_store_in_a_hook_keeps_its_child_when_the_outer_call_fails() -> None:
    nested = TrackedDict()

    class Nesting(TrackedList):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value, as the hook does
            if value == "nest":
                self.append(nested)
                raise _BoomError
            return value

    parent = Nesting()
    with pytest.raises(_BoomError):
        parent.append("nest")
    assert list(parent) == [nested]
    assert _entry(parent, nested)["count"] == 1
    assert_counts_match(parent)


def test_an_observer_that_mutates_the_container_does_not_break_the_counts() -> None:
    child = TrackedDict()
    parent = TrackedList([child])

    def drain(entry: ChangeLogEntry) -> None:
        if entry.extra.get("action") == "add" and len(parent) < 6:
            parent.append(child)

    parent.tracking_add_observer(drain)
    parent.append(child)
    assert len(parent) == 6
    assert_counts_match(parent)


# -- a child that cannot be linked is tallied


def test_a_store_that_would_close_a_cycle_is_tallied_not_linked() -> None:
    outer = TrackedList()
    inner = TrackedList([outer])
    assert outer._tracking_unlinked_counts == {}
    outer.append(inner)
    outer.append(inner)
    assert inner._tracking_uuid not in outer._tracking_child_tracked_items
    assert outer._tracking_unlinked_counts[id(inner)] == 2
    assert_counts_match(outer)
    outer.pop()
    assert outer._tracking_unlinked_counts[id(inner)] == 1
    outer.pop()
    assert outer._tracking_unlinked_counts == {}
    assert_counts_match(outer)


def test_a_failed_call_gives_back_a_tallied_store() -> None:
    parent = _FailingList()
    with pytest.raises(_BoomError):
        parent.extend([parent, "boom"])
    assert parent._tracking_unlinked_counts == {}


def test_a_clone_holds_children_it_never_linked_and_links_one_on_a_later_store() -> None:
    child = TrackedDict()
    original = TrackedList([child])
    clone = copy.copy(original)
    assert not clone._tracking_child_tracked_items
    assert clone._tracking_unlinked_counts[id(child)] == 1
    assert_counts_match(clone)

    clone.append(child)
    assert _entry(clone, child)["count"] == 2
    assert clone._tracking_unlinked_counts == {}
    clone.pop()
    assert _forwarded(clone, child, 1) == 1
    clone.pop()
    assert _forwarded(clone, child, 2) == 0
    assert_counts_match(clone)


def test_a_clone_keeps_the_link_when_an_unlinked_occurrence_is_appended_then_popped() -> None:
    child = TrackedDict()
    clone = copy.copy(TrackedList([child]))
    clone.append(clone[0])
    clone.pop()
    assert _entry(clone, child)["count"] == 1
    assert _forwarded(clone, child, 1) == 1


# -- copies keep the counts


@pytest.mark.parametrize("how", ["deepcopy", "pickle"])
def test_copies_count_what_they_hold(how: str) -> None:
    child = TrackedDict()
    parent = TrackedList([child, 1, child])
    # The pickle is this test's own object, never untrusted input.
    clone = copy.deepcopy(parent) if how == "deepcopy" else pickle.loads(pickle.dumps(parent))
    assert_counts_match(clone)
    twin = clone[0]
    assert _entry(clone, twin)["count"] == 2
    clone.pop(0)
    assert _forwarded(clone, twin, 1) == 1

    mapping = TrackedDict({"a": child, "b": child})
    mapped = copy.deepcopy(mapping)
    assert _entry(mapped, mapped["a"])["count"] == 2
    del mapped["a"]
    assert _forwarded(mapped, mapped["b"], 1) == 1


# -- TrackedAttr


class _Bag(TrackedAttr):
    """A ``TrackedAttr`` that gets monitored attributes added after construction."""

    a: Any
    b: Any


class _Holder(TrackedAttr):
    tracking_fields = ("first", "second")

    first: Any
    second: Any

    def __init__(self) -> None:
        self.first = None
        self.second = None
        super().__init__()


def test_attr_counts_declared_attributes() -> None:
    holder = _Holder()
    child = TrackedDict()
    holder.first = child
    holder.second = child
    assert _entry(holder, child)["count"] == 2
    holder.first = None
    assert _entry(holder, child)["count"] == 1
    assert _entry(holder, child)["location"] == "second"
    holder.second = None
    assert child._tracking_uuid not in holder._tracking_child_tracked_items
    assert_counts_match(holder)


def test_attr_counts_added_attributes_and_deletion() -> None:
    holder = _Bag()
    child = TrackedDict()
    holder.a = child
    holder.b = child
    holder.tracking_add_attribute_to_monitor("a")
    holder.tracking_add_attribute_to_monitor("b")
    assert _entry(holder, child)["count"] == 2
    del holder.a
    assert _entry(holder, child)["count"] == 1
    assert _entry(holder, child)["location"] == "b"
    del holder.b
    assert child._tracking_uuid not in holder._tracking_child_tracked_items
    assert_counts_match(holder)


def test_attr_delete_unlinks_even_when_an_observer_raises() -> None:
    holder = _Bag()
    child = TrackedDict()
    holder.a = child
    holder.tracking_add_attribute_to_monitor("a")

    def fail(_: ChangeLogEntry) -> None:
        raise _BoomError

    holder.tracking_add_observer(fail)
    with pytest.raises(_BoomError):
        del holder.a
    assert child._tracking_uuid not in holder._tracking_child_tracked_items


def test_attr_self_assignment_keeps_the_count_and_location() -> None:
    holder = _Bag()
    child = TrackedDict()
    holder.a = child
    holder.tracking_add_attribute_to_monitor("a")
    holder.a = holder.a
    assert _entry(holder, child)["count"] == 1
    assert _entry(holder, child)["location"] == "a"


def test_attr_copy_counts_what_it_holds() -> None:
    holder = _Bag()
    child = TrackedDict()
    holder.a = child
    holder.b = child
    holder.tracking_add_attribute_to_monitor("a")
    holder.tracking_add_attribute_to_monitor("b")
    clone = copy.deepcopy(holder)
    assert_counts_match(clone)
    assert _entry(clone, clone.a)["count"] == 2


# -- work per call does not grow with the list


def _lines_in_package(call: Callable[[], None]) -> int:
    """Count the line events inside ``pydatatracker`` while ``call`` runs."""
    lines = 0

    def local(frame: FrameType, event: str, _arg: object) -> Any:  # noqa: ANN401  # any value, as the hook does
        nonlocal lines
        if event == "line":
            lines += 1
        return local

    def trace(frame: FrameType, event: str, _arg: object) -> Any:  # noqa: ANN401  # any value, as the hook does
        return local if "pydatatracker" in frame.f_code.co_filename else None

    sys.settrace(trace)
    try:
        call()
    finally:
        sys.settrace(None)
    return lines


@pytest.mark.parametrize(
    "operation",
    [
        lambda parent, child: parent.pop(),
        lambda parent, child: parent.append(child),
        lambda parent, child: parent.__setitem__(0, 7),
        lambda parent, child: parent.__delitem__(-1),
        lambda parent, child: parent.insert(0, 1),
        lambda parent, child: parent.pop(0),
    ],
    ids=["pop", "append", "setitem", "delitem", "insert-front", "pop-front"],
)
def test_list_steps_per_mutation_do_not_grow_with_the_list(
    operation: Callable[[TrackedList, TrackedDict], Any],
) -> None:
    counts: list[int] = []
    for size in (200, 2000):
        child = TrackedDict()
        parent = TrackedList([*range(size), child, child])
        counts.append(_lines_in_package(partial(operation, parent, child)))
    assert counts[1] <= counts[0] + 5


def test_dict_steps_per_mutation_do_not_grow_with_the_dict() -> None:
    counts: list[int] = []
    for size in (200, 2000):
        child = TrackedDict()
        parent = TrackedDict({i: i for i in range(size)})
        parent["a"] = child
        parent["b"] = child
        counts.append(_lines_in_package(partial(parent.pop, "b")))
    assert counts[1] <= counts[0] + 5
