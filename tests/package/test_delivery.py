"""How entries reach observers and parents: order, limits and failures (#261)."""

import gc
import re
from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedDict, TrackedList
from pydatatracker.types import _pipeline
from pydatatracker.types._pipeline import _contains

RAISED = "observer failed"


def failing(_entry: ChangeLogEntry) -> None:
    raise ValueError(RAISED)


def keys(node: Any) -> list[Any]:  # noqa: ANN401  # any container
    """Return the last path element of every change the node recorded."""
    return [entry.path[-1] for entry in node.tracking_changes() if entry.path]


# --- limits on observers that react to each other -------------------------------------------


def _overflow(limit: int) -> str:
    return "^" + re.escape(_pipeline._OVERFLOW_MESSAGE.format(limit=limit))


def test_a_chain_of_reactions_stops_at_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_CHAIN", 3)
    data: TrackedDict[int, int] = TrackedDict()
    seen: list[int] = []

    def react(entry: ChangeLogEntry) -> None:
        link = entry.path[0]
        seen.append(link)
        data[link + 1] = 0

    data.tracking_add_observer(react)
    with pytest.raises(RecursionError, match=_overflow(3)):
        data[0] = 0
    assert seen == [0, 1, 2, 3]  # links 0 to the limit are observed
    assert keys(data) == [0, 1, 2, 3, 4]  # the next one is only recorded


def test_the_number_of_second_hand_reactions_is_limited(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_REACTIONS", 3)
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_CHAIN", 2)  # reached, not exceeded
    data: TrackedDict[str, int] = TrackedDict()
    made = 0

    def react(entry: ChangeLogEntry) -> None:
        nonlocal made
        if entry.path == ("start",):
            for index in range(10):  # reactions to the call itself are not counted
                data[f"first{index}"] = 0
        elif entry.path == ("first0",):
            for index in range(10):
                data[f"second{index}"] = 0
                made += 1

    data.tracking_add_observer(react)
    with pytest.raises(RecursionError, match=_overflow(3)):
        data["start"] = 0
    assert made == 3
    assert keys(data) == [
        "start",
        *[f"first{index}" for index in range(10)],
        *[f"second{index}" for index in range(4)],
    ]


def test_the_limit_starts_again_with_the_next_call(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_REACTIONS", 3)
    data: TrackedDict[str, int] = TrackedDict()

    def react(entry: ChangeLogEntry) -> None:
        if len(entry.path[0]) < 5:  # "x" gives links 1 to 4, three of them second-hand
            data[entry.path[0] + "x"] = len(data)

    data.tracking_add_observer(react)
    data["x"] = 0
    data["y"] = 0
    assert len(data) == 10


def test_every_history_is_complete_after_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_CHAIN", 2)
    child: TrackedDict[int, int] = TrackedDict()
    parent: TrackedDict[str, Any] = TrackedDict(c=child)
    seen: list[int] = []

    def react(entry: ChangeLogEntry) -> None:
        link = entry.path[0]
        seen.append(link)
        if link < 100:
            child[link + 1] = 0
            child[link + 101] = 0  # queued behind the entry that breaks the limit

    child.tracking_add_observer(react)
    with pytest.raises(RecursionError):
        child[0] = 0
    assert keys(parent) == keys(child)
    assert 103 not in child
    assert seen == [0, 1, 101, 2]  # nobody is called after the limit was broken


def test_an_observer_cannot_hide_that_the_limit_was_reached(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_CHAIN", 2)
    data: TrackedDict[int, int] = TrackedDict()
    hidden: list[RecursionError] = []

    def react(entry: ChangeLogEntry) -> None:
        try:
            data[entry.path[0] + 1] = 0
        except RecursionError as exc:
            hidden.append(exc)

    data.tracking_add_observer(react)
    with pytest.raises(RecursionError) as info:
        data[0] = 0
    assert hidden == [info.value]


def test_a_group_holding_the_limit_error_is_not_raised_twice(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_pipeline, "MAX_OBSERVER_CHAIN", 1)
    data: TrackedDict[int, int] = TrackedDict()

    def react(entry: ChangeLogEntry) -> None:
        data[entry.path[0] + 1] = 0

    def fail_late(entry: ChangeLogEntry) -> None:
        if entry.path == (1,):
            raise ValueError(RAISED)

    data.tracking_add_observer(react)
    data.tracking_add_observer(fail_late, priority=60)
    with pytest.raises(ExceptionGroup) as info:
        data[0] = 0
    assert [type(e) for e in info.value.exceptions] == [RecursionError, ValueError]


def test_an_exception_is_found_inside_nested_groups() -> None:
    target, other = ValueError("a"), ValueError("a")
    assert _contains(target, target)
    assert not _contains(other, target)
    nested = ExceptionGroup("outer", [other, ExceptionGroup("inner", [other, target])])
    assert _contains(nested, target)
    assert not _contains(ExceptionGroup("outer", [other]), target)


# --- failures -------------------------------------------------------------------------------


def test_failures_of_two_changes_in_one_call_are_raised_together() -> None:
    data: TrackedDict[str, int] = TrackedDict()

    def react(entry: ChangeLogEntry) -> None:
        if entry.path == ("a",):
            data["b"] = 0
        raise ValueError(entry.path[0])

    data.tracking_add_observer(react)
    with pytest.raises(ExceptionGroup, match=r"^2 observers raised during one call") as info:
        data["a"] = 0
    assert [str(e) for e in info.value.exceptions] == ["a", "b"]


def test_a_group_of_one_change_is_flattened_into_the_calls_group() -> None:
    child: TrackedDict[str, int] = TrackedDict()
    parent: TrackedDict[str, Any] = TrackedDict(c=child)

    def also_failing(_entry: ChangeLogEntry) -> None:
        raise KeyError(RAISED)

    child.tracking_add_observer(failing)
    child.tracking_add_observer(also_failing)
    parent.tracking_add_observer(failing)
    with pytest.raises(ExceptionGroup, match=r"^3 observers raised during lock\(\)") as info:
        parent.tracking_lock()
    assert [type(e) for e in info.value.exceptions] == [ValueError, KeyError, ValueError]


def test_a_failure_in_one_parent_does_not_keep_the_entry_from_the_next() -> None:
    class Broken(TrackedDict[str, Any]):
        broken = False

        def _tracking_receive_change(self, change_log_entry: ChangeLogEntry) -> Any:  # noqa: ANN401  # forwarded
            if self.broken:
                raise ValueError("cannot record")
            return super()._tracking_receive_change(change_log_entry)

    child: TrackedDict[str, int] = TrackedDict()
    before: TrackedDict[str, Any] = TrackedDict(c=child)
    broken = Broken(c=child)
    after: TrackedDict[str, Any] = TrackedDict(c=child)
    broken.broken = True
    with pytest.raises(ValueError, match="cannot record"):
        child["x"] = 1
    assert keys(before) == ["x"]
    assert keys(after) == ["x"]


def test_a_parent_that_lets_go_of_the_child_does_not_keep_the_entry_from_the_next() -> None:
    child: TrackedDict[str, int] = TrackedDict()
    first: TrackedDict[str, Any] = TrackedDict(c=child)
    second: TrackedDict[str, Any] = TrackedDict(c=child)
    third: TrackedDict[str, Any] = TrackedDict(c=child)
    seen: list[tuple[Any, ...]] = []

    def drop(_entry: ChangeLogEntry) -> None:
        if "c" in second:
            del second["c"]

    first.tracking_add_observer(drop)
    third.tracking_add_observer(lambda entry: seen.append(entry.path))
    child["x"] = 1
    assert seen == [("c", "x")]
    assert [e.action for e in second.tracking_changes()][-1] == "remove"


# --- order ----------------------------------------------------------------------------------


def test_a_capped_history_keeps_the_newest_change() -> None:
    data: TrackedDict[str, int] = TrackedDict(tracking_max_changes=1)
    parent: TrackedDict[str, Any] = TrackedDict(tracking_max_changes=1)
    parent["d"] = data

    def react(entry: ChangeLogEntry) -> None:
        if entry.path == ("a",):
            data["b"] = 0

    data.tracking_add_observer(react)
    data["a"] = 0
    assert keys(data) == ["b"]
    assert keys(parent) == ["b"]


def test_a_change_made_by_an_observer_is_in_every_history_at_once() -> None:
    child: TrackedDict[str, int] = TrackedDict()
    root: TrackedDict[str, Any] = TrackedDict(c=child)
    seen: list[list[Any]] = []

    def react(entry: ChangeLogEntry) -> None:
        if entry.path == ("a",):
            child["b"] = 0
            seen.append(keys(root))

    child.tracking_add_observer(react)
    child["a"] = 0
    assert seen == [["a", "b"]]


def test_a_change_made_by_a_hook_comes_before_the_call_it_ran_in() -> None:
    class Hooked(TrackedList[Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            if value == "nested":
                self.append(1)
                seen.append([entry.action for entry in root.tracking_changes()])
            return value

    seen: list[list[Any]] = []
    items = Hooked()
    root: TrackedDict[str, Any] = TrackedDict(items=items)
    items.append("nested")
    assert seen == [["init", "add"]]
    assert [e.value for e in items.tracking_changes() if e.action == "add"] == ["1", "'nested'"]


# --- registering observers ------------------------------------------------------------------


class Watcher:
    """An observer whose hash the test chooses, so that different ones share a bucket."""

    def __init__(self, seen: list[str], name: str) -> None:
        self.seen, self.name = seen, name

    def __hash__(self) -> int:
        return 7

    def __eq__(self, other: object) -> bool:
        return self is other

    def __call__(self, _entry: ChangeLogEntry) -> None:
        self.seen.append(self.name)

    def notice(self, _entry: ChangeLogEntry) -> None:
        self.seen.append(f"{self.name}.notice")


def test_adding_an_observer_does_not_compare_it_with_every_other() -> None:
    """Registration must stay cheap, whatever kind of callable the others are."""
    compared = 0

    class Counting:
        def __init__(self, number: int) -> None:
            self.number = number

        def __hash__(self) -> int:
            return self.number

        def __eq__(self, other: object) -> bool:
            nonlocal compared
            compared += 1
            return self is other

        def __call__(self, _entry: ChangeLogEntry) -> None: ...

    data: TrackedDict[str, int] = TrackedDict()
    for number in range(50):
        data.tracking_add_observer(Counting(number))
    assert compared <= 2 * 50


def test_methods_of_many_objects_are_told_apart_without_comparing_them_all() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    owners = [Watcher([], str(number)) for number in range(20)]
    for owner in owners:
        data.tracking_add_observer(owner.notice)
    assert len(data._tracking_observer_index) == 20


def test_a_dead_weak_observer_makes_room_for_one_with_the_same_hash() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    seen: list[str] = []
    dead: list[Watcher] = [Watcher(seen, "dead one"), Watcher(seen, "dead two")]
    for watcher in dead:
        data.tracking_add_observer(watcher, weak=True)
    kept = Watcher(seen, "kept")
    data.tracking_add_observer(kept, weak=True)
    dead.clear()
    del watcher
    gc.collect()
    new = Watcher(seen, "new")
    data.tracking_add_observer(new)
    data.tracking_add_observer(new)
    data.tracking_add_observer(kept)
    data["x"] = 1
    assert seen == ["kept", "new"]
    data.tracking_remove_observer(new)
    data["y"] = 1
    assert seen == ["kept", "new", "kept"]


def test_the_only_observer_of_its_kind_can_be_replaced_after_it_died() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    seen: list[str] = []
    dying: list[Watcher] = [Watcher(seen, "dead")]
    data.tracking_add_observer(dying[0], weak=True)
    dying.clear()
    gc.collect()
    data.tracking_add_observer(Watcher(seen, "new"))
    data["x"] = 1
    assert seen == ["new"]


def test_an_observer_can_change_its_priority_more_than_once() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    seen: list[str] = []
    mover, fixed = Watcher(seen, "mover"), Watcher(seen, "fixed")
    data.tracking_add_observer(mover, priority=10)
    data.tracking_add_observer(fixed, priority=20)
    data.tracking_add_observer(mover, priority=30)
    data["a"] = 1
    data.tracking_add_observer(mover, priority=5)
    data["b"] = 1
    data.tracking_add_observer(mover, priority=30)
    data["c"] = 1
    assert seen == ["fixed", "mover", "mover", "fixed", "fixed", "mover"]


def test_an_observer_added_again_after_removing_it_is_called_once() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    seen: list[str] = []
    first, second = Watcher(seen, "first"), Watcher(seen, "second")
    data.tracking_add_observer(first)
    data.tracking_add_observer(second)
    data.tracking_remove_observer(first)
    data.tracking_add_observer(second)
    data["x"] = 1
    assert seen == ["second"]
    data.tracking_add_observer(first)
    data.tracking_add_observer(first)
    data["y"] = 1
    assert seen == ["second", "second", "first"]


def test_an_observer_that_removes_another_does_not_stop_the_rest() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    seen: list[str] = []
    dying: list[Watcher] = [Watcher(seen, "dying")]
    last = Watcher(seen, "last")

    def remove(_entry: ChangeLogEntry) -> None:
        dying.clear()
        gc.collect()
        data.tracking_remove_observer(failing)

    data.tracking_add_observer(remove)
    data.tracking_add_observer(dying[0], weak=True)
    data.tracking_add_observer(last)
    data["x"] = 1
    assert seen == ["last"]
