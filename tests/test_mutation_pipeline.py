"""Every mutation goes through one pipeline: what it records, and when observers run.

A call that changes nothing records nothing, an equal value of the same type included.
Observers run after the call's own state is final, in the order the changes happened.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._pipeline import MAX_OBSERVER_CHAIN, MAX_OBSERVER_REACTIONS
from pydatatracker.types._trackbase import TrackBase, _calls, _same_value
from pydatatracker.utils.changelog import ChangeLogEntry


class _Declared(TrackedAttr):
    """A ``TrackedAttr`` whose monitored attribute is declared in ``tracking_fields``."""

    tracking_fields = ("kid",)


class _Added(TrackedAttr):
    """A ``TrackedAttr`` whose attribute is added with ``tracking_add_attribute_to_monitor``."""

    def __init__(self) -> None:
        super().__init__()
        self.kid: Any = None
        self.tracking_add_attribute_to_monitor("kid")


class _EqualAlways:
    """Compares equal to every other instance."""

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _EqualAlways)

    __hash__ = object.__hash__


class _EqualRaises:
    """Raises when compared."""

    def __eq__(self, other: object) -> bool:
        raise ValueError("cannot compare")

    __hash__ = object.__hash__


class _EqualNotBool:
    """Returns a truthy value that is not a ``bool`` from ``==``."""

    def __eq__(self, other: object) -> Any:  # noqa: ANN401  # not a bool on purpose
        return "yes"

    __hash__ = object.__hash__


def _boom(_entry: ChangeLogEntry) -> None:
    raise ValueError("boom")


def _view(container: TrackBase, start: int = 0) -> list[tuple[str, Any]]:
    """Return ``(action, location)`` of the entries from ``start`` on."""
    return [
        (e.extra["action"], e.extra.get("location")) for e in container.tracking_changes()[start:]
    ]


def _size(container: TrackBase) -> int:
    return len(container.tracking_changes())


def _is_held(parent: TrackBase, child: TrackBase) -> bool:
    if isinstance(parent, TrackedAttr):
        return bool(parent.__dict__.get("kid") is child)
    if isinstance(parent, TrackedDict):
        return any(value is child for value in parent.values())
    return isinstance(parent, TrackedList) and any(value is child for value in parent)


# -- same-value assignment records nothing


def test_same_value_list_index_records_nothing() -> None:
    tracked = TrackedList([1, "a"])
    before = _size(tracked)
    tracked[0] = 1
    tracked[1] = "a"
    assert _size(tracked) == before
    tracked[0] = 2
    assert _view(tracked, before) == [("update", 0)]


def test_same_value_equal_length_slice_records_nothing() -> None:
    tracked = TrackedList([1, "a", 3])
    before = _size(tracked)
    tracked[0:2] = [1, "a"]
    tracked[::2] = [1, 3]
    assert _size(tracked) == before
    tracked[0:2] = [1, "b"]
    assert _view(tracked, before) == [("update", "slice(0, 2, None)")]


def test_slice_of_another_length_still_records() -> None:
    tracked = TrackedList([1, 2])
    before = _size(tracked)
    tracked[0:2] = [1]
    assert _view(tracked, before) == [("update", "slice(0, 2, None)")]


def test_same_value_dict_key_records_nothing() -> None:
    tracked = TrackedDict({"a": 1})
    before = _size(tracked)
    tracked["a"] = 1
    assert _size(tracked) == before
    tracked["a"] = 2
    assert _view(tracked, before) == [("update", "a")]


def test_same_value_none_records_nothing() -> None:
    tracked = TrackedDict({"a": None})
    before = _size(tracked)
    tracked["a"] = None
    assert _size(tracked) == before


def test_same_value_update_records_nothing() -> None:
    tracked = TrackedDict({"a": 1, "b": 2})
    before = _size(tracked)
    tracked.update(a=1)
    tracked.update({"a": 1, "b": 2})
    tracked |= {"b": 2}
    assert _size(tracked) == before


def test_update_with_a_new_or_changed_key_records() -> None:
    tracked = TrackedDict({"a": 1})
    before = _size(tracked)
    tracked.update(a=1, z=0)
    tracked.update(a=2)
    assert len(_view(tracked, before)) == 2


@pytest.mark.parametrize("attr_class", [_Declared, _Added])
def test_same_value_attribute_records_nothing(attr_class: type[TrackedAttr]) -> None:
    tracked = attr_class()
    tracked.kid = 1
    before = _size(tracked)
    tracked.kid = 1
    assert _size(tracked) == before
    tracked.kid = 2
    assert _view(tracked, before) == [("update", "kid")]


@pytest.mark.parametrize("new", [1.0, True])
def test_a_different_type_still_records(new: object) -> None:
    as_list = TrackedList([1])
    as_dict = TrackedDict({"k": 1})
    as_declared = _Declared()
    as_declared.kid = 1
    as_added = _Added()
    as_added.kid = 1
    sizes = [_size(c) for c in (as_list, as_dict, as_declared, as_added)]
    as_list[0] = new
    as_dict["k"] = new
    as_declared.kid = new
    as_added.kid = new
    containers = (as_list, as_dict, as_declared, as_added)
    assert [_size(c) - n for c, n in zip(containers, sizes, strict=True)] == [1, 1, 1, 1]


@pytest.mark.parametrize("make", [_EqualRaises, _EqualNotBool])
def test_unusable_equality_records_a_change(make: Callable[[], object]) -> None:
    tracked = TrackedList([make()])
    before = _size(tracked)
    tracked[0] = make()
    assert _size(tracked) == before + 1
    same = tracked[0]
    tracked[0] = same
    assert _size(tracked) == before + 1  # the same object is never a change


def test_same_value_rule() -> None:
    item = _EqualAlways()
    assert _same_value(item, item)
    assert _same_value(_EqualAlways(), _EqualAlways())
    assert not _same_value(1, 1.0)
    assert not _same_value(1, True)
    assert not _same_value(_EqualRaises(), _EqualRaises())
    assert not _same_value(_EqualNotBool(), _EqualNotBool())


def test_the_new_equal_object_is_stored() -> None:
    first, second = _EqualAlways(), _EqualAlways()
    as_list = TrackedList([first])
    as_dict = TrackedDict({"k": first})
    as_attr = _Added()
    as_attr.kid = first
    before = [_size(c) for c in (as_list, as_dict, as_attr)]
    as_list[0] = second
    as_dict["k"] = second
    as_attr.kid = second
    assert as_list[0] is second
    assert as_dict["k"] is second
    assert as_attr.kid is second
    assert [_size(c) for c in (as_list, as_dict, as_attr)] == before


def _store_into(kind: str, old: TrackedDict) -> tuple[Any, Callable[[TrackedDict], None]]:
    """Return a parent holding ``old`` and a function that stores another value in its place."""
    if kind == "list":
        parent_list = TrackedList([old])
        return parent_list, lambda new: parent_list.__setitem__(0, new)
    if kind == "slice":
        parent_slice = TrackedList([old])
        return parent_slice, lambda new: parent_slice.__setitem__(slice(0, 1), [new])
    if kind == "dict":
        parent_dict = TrackedDict({"k": old})
        return parent_dict, lambda new: parent_dict.__setitem__("k", new)
    if kind == "update":
        parent_update = TrackedDict({"k": old})
        return parent_update, lambda new: parent_update.update(k=new)
    parent_attr = _Declared() if kind == "declared" else _Added()
    parent_attr.kid = old
    return parent_attr, lambda new: setattr(parent_attr, "kid", new)


@pytest.mark.parametrize("kind", ["list", "slice", "dict", "update", "declared", "added"])
def test_an_equal_but_distinct_child_replaces_the_old_one_silently(kind: str) -> None:
    old = TrackedDict({"a": 1})
    new = TrackedDict({"a": 1})
    parent, store = _store_into(kind, old)  # parent stays referenced: children hold it weakly
    before = _size(parent)

    store(new)

    assert _size(parent) == before
    assert _is_held(parent, new)
    assert not _is_held(parent, old)
    new["z"] = 1
    assert _size(parent) == before + 1
    assert str(parent.tracking_changes()[-1].extra["location"]).endswith("z")
    old["q"] = 1
    assert _size(parent) == before + 1


# -- list.remove records the element it removed, and empty operations record nothing


def test_remove_records_the_stored_element_not_the_argument() -> None:
    tracked = TrackedList([1])
    before = _size(tracked)
    tracked.remove(True)
    entry = tracked.tracking_changes()[before]
    assert entry.extra["value"] == "1"
    assert entry.extra["location"] == 0


def test_remove_of_a_tracked_dict_records_and_unlinks_the_held_one() -> None:
    child = TrackedDict({"a": 1})
    tracked = TrackedList([0, child])
    before = _size(tracked)
    tracked.remove({"a": 1})
    assert _view(tracked, before) == [("remove", 1)]
    assert tracked.tracking_changes()[before].extra["value"] == repr(child)
    assert child._tracking_uuid not in tracked._tracking_child_tracked_items
    child["z"] = 1
    assert _size(tracked) == before + 1


def test_remove_of_a_missing_item_raises_the_builtin_error() -> None:
    tracked = TrackedList([1])
    before = _size(tracked)
    with pytest.raises(ValueError, match=r"list\.remove\(x\): x not in list"):
        tracked.remove(5)
    assert _size(tracked) == before


# -- M5: a failing observer cannot leave a call half done


def _locked_child_with_failing_observer() -> TrackedDict:
    child = TrackedDict()
    child.tracking_lock()
    child.tracking_add_observer(_boom)
    return child


def _parents_that_store(kind: str, child: TrackedDict) -> tuple[Any, Callable[[], None]]:
    if kind == "setitem":
        parent_dict = TrackedDict()
        return parent_dict, lambda: parent_dict.__setitem__("k", child)
    if kind == "setdefault":
        parent_default = TrackedDict()
        return parent_default, lambda: parent_default.setdefault("k", child)
    if kind == "update":
        parent_update = TrackedDict()
        return parent_update, lambda: parent_update.update(k=child)
    if kind == "append":
        parent_append = TrackedList()
        return parent_append, lambda: parent_append.append(child)
    if kind == "insert":
        parent_insert = TrackedList()
        return parent_insert, lambda: parent_insert.insert(0, child)
    if kind == "extend":
        parent_extend = TrackedList()
        return parent_extend, lambda: parent_extend.extend([child])
    if kind == "slice":
        parent_slice = TrackedList([0])
        return parent_slice, lambda: parent_slice.__setitem__(slice(0, 1), [child])
    if kind == "index":
        parent_index = TrackedList([0])
        return parent_index, lambda: parent_index.__setitem__(0, child)
    parent_attr = _Declared() if kind == "declared" else _Added()
    return parent_attr, lambda: setattr(parent_attr, "kid", child)


@pytest.mark.parametrize(
    "kind",
    [
        "setitem",
        "setdefault",
        "update",
        "append",
        "insert",
        "extend",
        "slice",
        "index",
        "declared",
        "added",
    ],
)
def test_child_observer_failure_leaves_the_child_stored_and_linked(kind: str) -> None:
    child = _locked_child_with_failing_observer()
    parent, store = _parents_that_store(kind, child)
    before = _size(parent)

    with pytest.raises(ValueError, match="boom"):
        store()

    assert _is_held(parent, child)
    assert child._tracking_uuid in parent._tracking_child_tracked_items
    assert not child._tracking_locked
    if kind != "declared":  # a declared field's first assignment records no entry
        assert _size(parent) > before
    assert not _calls.scopes
    assert not _calls.stack


def test_a_failing_conversion_hook_undoes_the_batch_and_the_child_lock() -> None:
    class _Refuses(TrackedList):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            if value == "bad":
                raise TypeError("bad value")
            return super().tracking_convert_item(value, location)

    child = _locked_child_with_failing_observer()
    parent = _Refuses()
    before = _size(parent)

    with pytest.raises(TypeError, match="bad value"):
        parent.extend([child, "bad"])

    assert len(parent) == 0
    assert child._tracking_locked
    assert not child._tracking_parents
    assert [action for action, _ in _view(parent, before)] == ["unlock"]  # no entry for the batch
    assert not _calls.scopes


# -- M6: observers run once the call is final, in the order the changes happened


def _view_of(entry: ChangeLogEntry) -> tuple[str, Any]:
    return (entry.extra["action"], entry.extra.get("location"))


def test_an_observer_that_mutates_is_seen_in_order_by_later_observers() -> None:
    tracked = TrackedDict()
    seen: list[tuple[str, Any]] = []

    def mutate(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "A":
            tracked["B"] = 1

    tracked.tracking_add_observer(mutate, priority=10)
    tracked.tracking_add_observer(lambda e: seen.append(_view_of(e)), priority=20)
    before = _size(tracked)

    tracked["A"] = 1

    assert seen == [("add", "A"), ("add", "B")]
    assert _view(tracked, before) == seen


def test_list_observer_that_mutates_is_seen_in_order() -> None:
    tracked = TrackedList()
    seen: list[tuple[str, Any]] = []

    def mutate(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == 0:
            tracked.append(2)

    tracked.tracking_add_observer(mutate, priority=10)
    tracked.tracking_add_observer(lambda e: seen.append(_view_of(e)), priority=20)
    before = _size(tracked)

    tracked.append(1)

    assert seen == [("add", 0), ("add", 1)]
    assert _view(tracked, before) == seen


@pytest.mark.parametrize("attr_class", [_Declared, _Added])
def test_attribute_observer_that_mutates_is_seen_in_order(attr_class: type[TrackedAttr]) -> None:
    tracked = attr_class()
    tracked.kid = 0
    seen: list[tuple[str, Any]] = []
    done: list[bool] = []

    def mutate(entry: ChangeLogEntry) -> None:
        if entry.extra.get("value") == "1" and not done:
            done.append(True)
            tracked.kid = 2

    tracked.tracking_add_observer(mutate, priority=10)
    tracked.tracking_add_observer(lambda e: seen.append(_view_of(e)), priority=20)
    before = _size(tracked)

    tracked.kid = 1

    assert seen == [("update", "kid"), ("update", "kid")]
    assert [e.extra["value"] for e in tracked.tracking_changes()[before:]] == ["1", "2"]


def test_a_parent_history_keeps_the_order_when_an_observer_mutates() -> None:
    root = TrackedDict()
    child = TrackedDict()
    root["c"] = child
    seen: list[tuple[str, Any]] = []
    before = _size(root)

    def mutate(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "k":
            child["z"] = 1
            root["log"] = 1

    child.tracking_add_observer(mutate)
    root.tracking_add_observer(lambda e: seen.append(_view_of(e)))

    child["k"] = 1

    expected = [("add", "c:k"), ("add", "c:z"), ("add", "log")]
    assert _view(root, before) == expected
    assert seen == expected


def test_a_parent_observer_that_mutates_the_child_is_seen_in_order() -> None:
    root = TrackedDict()
    child = TrackedDict()
    root["c"] = child
    first: list[tuple[str, Any]] = []
    own: list[tuple[str, Any]] = []
    before = _size(root)

    def mutate(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "c:k":
            child["z"] = 1

    root.tracking_add_observer(mutate, priority=1)
    root.tracking_add_observer(lambda e: first.append(_view_of(e)), priority=2)
    child.tracking_add_observer(lambda e: own.append(_view_of(e)))

    child["k"] = 1

    assert first == [("add", "c:k"), ("add", "c:z")]
    assert own == [("add", "k"), ("add", "z")]
    assert _view(root, before) == first


def test_state_is_final_when_the_first_observer_runs() -> None:
    child = TrackedDict()
    parent = TrackedList()
    states: list[tuple[int, bool]] = []
    parent.tracking_add_observer(
        lambda e: states.append(
            (len(parent), child._tracking_uuid in parent._tracking_child_tracked_items)
        )
    )

    parent.extend([child, 1, 2])

    assert states == [(3, True)]


def test_a_nested_observer_failure_is_raised_by_the_outermost_call() -> None:
    tracked = TrackedDict()
    caught: list[BaseException] = []

    def observer(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "a":
            try:
                tracked["b"] = 1
            except ValueError as exc:  # pragma: no cover - must not happen
                caught.append(exc)
        else:
            raise ValueError("nested")

    tracked.tracking_add_observer(observer)

    with pytest.raises(ValueError, match="nested"):
        tracked["a"] = 1

    assert not caught
    assert dict(tracked) == {"a": 1, "b": 1}
    assert not _calls.scopes


def test_several_failures_become_an_exception_group() -> None:
    tracked = TrackedDict()

    def observer(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "a":
            tracked["b"] = 1
        raise ValueError(f"at {entry.extra.get('location')}")

    tracked.tracking_add_observer(observer)

    with pytest.raises(ExceptionGroup) as info:
        tracked["a"] = 1

    assert [str(e) for e in info.value.exceptions] == ["at a", "at b"]
    assert not _calls.scopes


def test_a_body_that_raises_wins_over_observer_failures() -> None:
    class _Fails(TrackedList):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            if value == "bad":
                raise TypeError("bad value")
            return super().tracking_convert_item(value, location)

    child = _locked_child_with_failing_observer()
    parent = _Fails()

    with pytest.raises(TypeError, match="bad value") as info:
        parent.extend([child, "bad"])

    assert any("also raised" in note for note in info.value.__notes__)


def test_a_base_exception_propagates_and_leaves_no_scope_open() -> None:
    tracked = TrackedDict()

    def interrupt(_entry: ChangeLogEntry) -> None:
        raise KeyboardInterrupt

    tracked.tracking_add_observer(interrupt)

    with pytest.raises(KeyboardInterrupt):
        tracked["a"] = 1

    assert not _calls.scopes
    assert not _calls.stack
    tracked._tracking_observers.clear()
    tracked["b"] = 1  # the thread still works


def test_another_tree_delivers_immediately() -> None:
    inner = TrackedDict()
    outer = TrackedDict()
    log: list[str] = []

    def outer_observer(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "a":
            log.append("outer a")
            inner["x"] = 1
            log.append("after inner call")

    outer.tracking_add_observer(outer_observer)
    inner.tracking_add_observer(lambda e: log.append("inner observer"))

    outer["a"] = 1

    assert log == ["outer a", "inner observer", "after inner call"]


def test_lock_records_every_entry_before_the_first_observer_runs() -> None:
    child = TrackedDict()
    parent = TrackedDict()
    parent["c"] = child
    parent_before = _size(parent)
    child_before = _size(child)
    seen: list[tuple[int, int]] = []
    child.tracking_add_observer(
        lambda e: seen.append((_size(child) - child_before, _size(parent) - parent_before))
    )

    parent.tracking_lock()

    # the child's entry and the parent's one summary entry are all there
    assert seen[0] == (1, 1)
    assert child._tracking_locked


def test_unlock_records_every_entry_before_the_first_observer_runs() -> None:
    child = TrackedDict()
    parent = TrackedDict()
    parent["c"] = child
    parent.tracking_lock()
    parent_before = _size(parent)
    seen: list[int] = []
    child.tracking_add_observer(lambda e: seen.append(_size(parent) - parent_before))

    parent.tracking_unlock()

    assert seen[0] == 1  # the parent's one summary entry is there


def test_lock_failures_keep_their_group_message() -> None:
    first, second = TrackedDict(), TrackedDict()
    parent = TrackedList([first, second])
    first.tracking_add_observer(_boom)
    second.tracking_add_observer(_boom)

    with pytest.raises(ExceptionGroup, match=r"observers raised during lock\(\)"):
        parent.tracking_lock()


@pytest.mark.parametrize("kind", ["list", "dict"])
def test_a_mutation_before_init_raises_attribute_error(kind: str) -> None:
    class _EarlyList(TrackedList):
        def __init__(self) -> None:
            self.append(1)
            super().__init__()

    class _EarlyDict(TrackedDict):
        def __init__(self) -> None:
            self["x"] = 1
            super().__init__()

    with pytest.raises(AttributeError):
        _EarlyList() if kind == "list" else _EarlyDict()


class _Runaway(BaseException):
    """Stops a test whose observer chain is not ended by the limit (propagates at once)."""


def _runaway_guard(calls: list[int], bound: int) -> None:
    calls.append(1)
    if len(calls) > bound:
        raise _Runaway(f"more than {bound} observer calls")


def _history_is_complete(container: TrackBase, expected_changes: int) -> bool:
    return len(container.tracking_changes()) == expected_changes


def test_a_chain_of_single_changes_ends_with_recursion_error() -> None:
    calls: list[int] = []
    d = TrackedDict({"n": 0})

    def observer(_entry: ChangeLogEntry) -> None:
        _runaway_guard(calls, MAX_OBSERVER_CHAIN + 5)
        d["n"] = len(calls) + 1000

    d.tracking_add_observer(observer)
    before = len(d.tracking_changes())
    with pytest.raises(RecursionError, match="observers keep changing the tree"):
        d["n"] = -1
    # the outermost call's entry, one per link and the over-limit one: all recorded
    assert len(calls) == MAX_OBSERVER_CHAIN + 1
    assert _history_is_complete(d, before + MAX_OBSERVER_CHAIN + 2)
    assert not _calls.scopes
    d.tracking_remove_observer(observer)
    d["n"] = 5
    assert d["n"] == 5
    assert len(d.tracking_changes()) == before + MAX_OBSERVER_CHAIN + 3


def test_two_changes_per_event_end_quickly_instead_of_growing_exponentially() -> None:
    calls: list[int] = []
    d = TrackedDict({"n": 0})

    def observer(_entry: ChangeLogEntry) -> None:
        _runaway_guard(calls, 4 * MAX_OBSERVER_REACTIONS)
        d["n"] = len(calls) + 1000
        d["m"] = len(calls) + 2000

    d.tracking_add_observer(observer)
    with pytest.raises(RecursionError, match="observers keep changing the tree"):
        d["n"] = -1
    assert len(calls) <= 2 * MAX_OBSERVER_REACTIONS
    assert not _calls.scopes
    d.tracking_remove_observer(observer)
    d["n"] = 5
    assert d["n"] == 5


def test_a_chain_across_a_child_and_its_parent_ends_and_keeps_both_histories() -> None:
    calls: list[int] = []
    parent = TrackedDict(tracking_auto_convert=True)
    parent["kid"] = {"n": 0}
    kid = parent["kid"]

    def observer(_entry: ChangeLogEntry) -> None:
        _runaway_guard(calls, MAX_OBSERVER_CHAIN + 5)
        kid["n"] = len(calls) + 1000

    parent.tracking_add_observer(observer)
    kid_before = len(kid.tracking_changes())
    parent_before = len(parent.tracking_changes())
    with pytest.raises(RecursionError, match="observers keep changing the tree"):
        kid["n"] = -1
    assert len(calls) <= MAX_OBSERVER_CHAIN + 1
    assert len(kid.tracking_changes()) == kid_before + MAX_OBSERVER_CHAIN + 2
    assert len(parent.tracking_changes()) == parent_before + MAX_OBSERVER_CHAIN + 2
    assert not _calls.scopes
    parent.tracking_remove_observer(observer)
    kid["n"] = 7
    assert parent["kid"]["n"] == 7


def test_a_long_finite_chain_below_the_limit_works() -> None:
    length = MAX_OBSERVER_CHAIN - 10
    d = TrackedDict({"n": 0})

    def observer(entry: ChangeLogEntry) -> None:
        if d["n"] < length:
            d["n"] = d["n"] + 1

    d.tracking_add_observer(observer)
    before = len(d.tracking_changes())
    d["n"] = 1
    assert d["n"] == length
    assert len(d.tracking_changes()) == before + length


def test_one_observer_making_many_changes_for_one_event_works() -> None:
    count = 3 * MAX_OBSERVER_REACTIONS
    items = TrackedList()
    seen: list[int] = []

    def observer(entry: ChangeLogEntry) -> None:
        seen.append(1)
        if len(seen) > 2 * count:
            raise _Runaway("too many deliveries")
        if entry.extra["action"] == "reset":
            return
        if not items or len(items) == 1:
            for i in range(count):
                items.append(i)

    items.tracking_add_observer(observer)
    before = len(items.tracking_changes())
    items.append(-1)
    assert len(items) == count + 1
    assert len(items.tracking_changes()) == before + count + 1


def test_the_limits_are_named_constants_with_sensible_values() -> None:
    assert MAX_OBSERVER_CHAIN >= 10
    assert MAX_OBSERVER_REACTIONS >= 1000
