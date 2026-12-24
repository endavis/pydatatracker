"""Containers built while another is being filled, input that refers to itself, and the
decorators that read a call's arguments (#261)."""

import threading
from collections.abc import Iterator
from typing import Any

import pytest

from pydatatracker import TrackedDict, TrackedList
from pydatatracker.types._locks import _TreeLockHold
from pydatatracker.types._state import _call_context, _calls
from pydatatracker.types._trackbase import (
    check_lock,
    materialises_iterables,
    merges_trees,
    track_changes,
)


def complete(node: Any) -> bool:  # noqa: ANN401  # any container
    """Whether ``node``, built from nested plain input, had its values converted."""
    return isinstance(node["inner"], TrackedDict) and node["inner"]["deep"] == 1


def build() -> TrackedDict[str, Any]:
    return TrackedDict({"inner": {"deep": 1}}, tracking_auto_convert=True)


class BuildsInRepr:
    """A value that builds a container of its own whenever it is rendered."""

    def __init__(self) -> None:
        self.built: list[bool] = []

    def __repr__(self) -> str:
        self.built.append(complete(build()))
        return "value"


def test_a_container_built_while_a_value_is_rendered_is_complete() -> None:
    value = BuildsInRepr()
    data = TrackedDict({"a": {"b": {"value": value}}}, tracking_auto_convert=True)
    assert isinstance(data["a"]["b"], TrackedDict)
    assert value.built
    assert all(value.built)


def test_a_container_a_hook_builds_after_the_default_conversion_is_complete() -> None:
    built: list[bool] = []

    class Hooked(TrackedDict[str, Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            converted = super().tracking_convert_item(value, location)
            built.append(complete(build()))
            return converted

    Hooked({"a": {"x": 1}, "b": {"x": 1}}, tracking_auto_convert=True)
    assert built == [True, True]


REFERS = (
    r"^cannot convert a {kind} that refers to itself: the input contains itself, "
    r"directly or through other containers$"
)


@pytest.mark.parametrize("with_value", [False, True], ids=["plain", "building-in-repr"])
def test_a_dict_that_contains_itself_is_refused(with_value: bool) -> None:
    value = BuildsInRepr()
    data: dict[str, Any] = {"value": value} if with_value else {}
    data["self"] = data
    with pytest.raises(RecursionError, match=REFERS.format(kind="dict")):
        TrackedDict(data, tracking_auto_convert=True)
    assert len(value.built) < 10  # found at the first repetition, not at the recursion limit


def test_a_list_that_contains_itself_through_a_dict_is_refused() -> None:
    items: list[Any] = []
    items.append({"back": items})
    with pytest.raises(RecursionError, match=REFERS.format(kind="list")):
        TrackedDict({"items": items}, tracking_auto_convert=True)


def test_a_cycle_cannot_be_turned_into_plain_values() -> None:
    message = r"^cannot convert a container that refers to itself to plain values$"
    top: TrackedDict[str, Any] = TrackedDict()
    top["self"] = top
    with pytest.raises(RecursionError, match=message):
        top.copy()
    one: TrackedDict[str, Any] = TrackedDict()
    two: TrackedList[Any] = TrackedList([one])
    one["two"] = two
    outside: TrackedDict[str, Any] = TrackedDict(one=one)
    with pytest.raises(RecursionError, match=message):
        outside.copy()


def test_a_container_held_twice_is_not_a_cycle() -> None:
    shared: TrackedDict[str, Any] = TrackedDict(x=1)
    top: TrackedDict[str, Any] = TrackedDict(a=shared, b=TrackedList([shared]))
    assert top.copy() == {"a": {"x": 1}, "b": [{"x": 1}]}


# --- arguments that are read once -----------------------------------------------------------


class Keyed:
    """Has ``keys()`` like a mapping, and iterates over something else."""

    def keys(self) -> list[str]:
        return ["k"]

    def __getitem__(self, key: str) -> int:
        return 9

    def __iter__(self) -> Iterator[int]:
        return iter([1, 2])


def test_a_list_takes_what_an_object_iterates_over() -> None:
    items: TrackedList[Any] = TrackedList()
    items.extend(Keyed())
    assert items == [1, 2]
    data: TrackedDict[str, Any] = TrackedDict()
    data.update(Keyed())
    assert data == {"k": 9}


def test_an_old_style_sequence_is_read_before_the_lock_is_taken() -> None:
    items: TrackedList[Any] = TrackedList()
    free: list[bool] = []

    class Sequence:
        def __getitem__(self, index: int) -> int:
            if index:
                raise IndexError(index)
            other = threading.Thread(target=items.append, args=("other",), daemon=True)
            other.start()
            other.join(2.0)
            free.append(not other.is_alive())
            return 5

    items.extend(Sequence())  # type: ignore[arg-type]
    assert free == [True]
    assert items == ["other", 5]


def test_the_decorators_give_a_new_method_the_behavior_of_the_built_in_ones() -> None:
    class Custom(TrackedList[Any]):
        @materialises_iterables(lambda *args: range(len(args)))
        @merges_trees
        @check_lock
        @track_changes
        def add_all(self, values: Any) -> int:  # noqa: ANN401  # any iterable
            assert type(values) is list
            ctx = _call_context(self)
            for value in values:
                self._tracking_link_stored_value(value, len(self))
                list.append(self, value)
            ctx.update(action="add all", value=values, location=0)
            return len(self)

    child: TrackedDict[str, Any] = TrackedDict()
    items = Custom()
    assert items.add_all(value for value in (1, child)) == 2
    entry = items.tracking_last_change()
    assert entry is not None
    assert (entry.action, entry.method) == ("add all", "add_all")
    child["x"] = 1
    entry = items.tracking_last_change()
    assert entry is not None
    assert entry.path == (1, "x")

    assert items.add_all(Keyed()) == 4
    assert items[2:] == [1, 2]

    items.tracking_lock()
    unread = iter([1])
    with pytest.raises(RuntimeError, match=r"^Custom is locked and cannot be modified\.$"):
        items.add_all(unread)
    assert next(unread) == 1


def _busy(node: Any) -> tuple[threading.Thread, threading.Event]:  # noqa: ANN401  # any container
    """Hold the tree lock of ``node`` in another thread until the returned event is set."""
    held, let_go = threading.Event(), threading.Event()

    def hold() -> None:
        with _TreeLockHold(node):
            held.set()
            let_go.wait(20.0)

    thread = threading.Thread(target=hold, daemon=True)
    thread.start()
    assert held.wait(20.0)
    return thread, let_go


@pytest.mark.parametrize("pairs", [False, True])
def test_a_method_waits_for_the_values_of_pairs_only_when_it_stores_them(pairs: bool) -> None:
    decorate: Any = merges_trees(pairs=True) if pairs else merges_trees

    class Custom(TrackedList[Any]):
        @decorate
        def take(self, items: list[tuple[str, Any]]) -> int:
            return len(items)

    child: TrackedDict[str, Any] = TrackedDict()
    items = Custom()
    results: list[int] = []
    holder, let_go = _busy(child)
    caller = threading.Thread(
        target=lambda: results.append(items.take([("k", child)])), daemon=True
    )
    caller.start()
    caller.join(0.3 if pairs else 3.0)
    waited = caller.is_alive()
    let_go.set()
    holder.join(20.0)
    caller.join(20.0)
    assert waited is pairs
    assert results == [1]


@pytest.mark.parametrize("value", [{"x": 1}, [1]], ids=["dict", "list"])
def test_a_hook_can_change_the_converted_child_under_the_key_it_goes_to(value: Any) -> None:  # noqa: ANN401  # either kind
    class Marking(TrackedDict[str, Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            child = super().tracking_convert_item(value, location)
            child.clear()
            return child

    parent = Marking(tracking_auto_convert=True)
    parent["key"] = value
    entries = parent.tracking_changes()[1:]
    assert [(entry.action, entry.path) for entry in entries] == [
        ("remove", ("key",)),
        ("add", ("key",)),
    ]


def test_a_method_body_run_outside_its_call_says_so() -> None:
    message = r"^a tracked method body ran outside its tracked call$"
    data: TrackedDict[str, Any] = TrackedDict()
    with pytest.raises(RuntimeError, match=message):
        _call_context(data)
    other: TrackedDict[str, Any] = TrackedDict()
    _calls.stack.append((other, {}, []))
    try:
        with pytest.raises(RuntimeError, match=message):
            _call_context(data)
    finally:
        _calls.stack.pop()
