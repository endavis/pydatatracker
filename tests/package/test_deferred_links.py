"""Links that have to wait for another thread's tree lock, and what they hold when made (#261).

A call never waits for a second tree lock while it holds one: the link is put off and made
once the thread is free. These tests keep the other tree busy and look at what a caller sees.
"""

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types import _locks
from pydatatracker.types._locks import _LockGroup, _TreeLockHold
from pydatatracker.types._state import _calls

WAIT = 20.0
"""Upper bound of every wait; a test that reaches it has found a hang."""


@contextmanager
def busy(node: Any) -> Iterator[Callable[[], None]]:  # noqa: ANN401  # any container
    """Keep the tree of ``node`` locked in another thread; yields a function that lets go."""
    held, let_go = threading.Event(), threading.Event()

    def hold() -> None:
        with _TreeLockHold(node):
            held.set()
            let_go.wait(WAIT)

    thread = threading.Thread(target=hold, daemon=True)
    thread.start()
    assert held.wait(WAIT)

    def release() -> None:
        let_go.set()
        thread.join(WAIT)

    try:
        yield release
    finally:
        release()


def in_time(work: Callable[[], object]) -> bool:
    """Run ``work`` in a thread; return False if it is still waiting after a while."""
    failures: list[BaseException] = []

    def run() -> None:
        try:
            work()
        except BaseException as exc:  # handed to the test
            failures.append(exc)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(3.0)
    if failures:
        raise failures[0]
    return not thread.is_alive()


def linked(parent: Any, child: Any) -> bool:  # noqa: ANN401  # any containers
    return child._tracking_uuid in parent._tracking_child_tracked_items


def path_of_change(parent: Any, child: Any) -> tuple[Any, ...]:  # noqa: ANN401  # any containers
    """Change ``child`` and return where ``parent`` says it happened."""
    child["changed"] = object()
    entry = parent.tracking_last_change()
    assert entry is not None
    path: tuple[Any, ...] = entry.path
    return path


# --- what a link made late knows ------------------------------------------------------------


def test_a_late_link_reports_the_key_the_child_is_stored_at() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child) as release, _TreeLockHold(parent):
        parent["here"] = child
        assert not linked(parent, child)
        assert _locks._deferred_total == 1
        release()
    assert _locks._deferred_total == 0
    assert linked(parent, child)
    assert path_of_change(parent, child) == ("here", "changed")


def test_a_late_link_takes_over_the_lock_state_the_parent_has_by_then() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child) as release, _TreeLockHold(parent):
        parent["here"] = child
        release()
        parent.tracking_lock()
    with pytest.raises(RuntimeError, match="is locked"):
        child["x"] = 1


def test_a_late_link_counts_every_place_the_child_is_stored_at() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child) as release, _TreeLockHold(parent):
        parent["a"] = child
        parent["b"] = child
        release()
    assert parent._tracking_unlinked_counts == {}
    del parent["a"]
    assert linked(parent, child)
    assert path_of_change(parent, child) == ("b", "changed")
    del parent["b"]
    assert not linked(parent, child)


def test_a_late_link_that_would_close_a_cycle_waits_until_the_cycle_is_broken() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child) as release, _TreeLockHold(parent):
        parent["down"] = child
        release()
        with _TreeLockHold(child):
            child["up"] = parent
    assert linked(child, parent)
    assert not linked(parent, child)
    del child["up"]
    assert linked(parent, child)
    assert path_of_change(parent, child) == ("down", "changed")


def test_a_value_taken_out_before_its_late_link_is_not_linked() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child) as release, _TreeLockHold(parent):
        parent["here"] = child
        del parent["here"]
        release()
    assert not linked(parent, child)
    assert parent._tracking_unlinked_counts == {}


def test_a_value_taken_out_while_the_thread_waits_for_its_tree_is_not_linked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    acquire = parent._tracking_acquire_for_link

    def slow(value: Any) -> Any:  # noqa: ANN401  # forwarded
        del parent["here"]
        return acquire(value)

    with busy(child) as release, _TreeLockHold(parent):
        parent["here"] = child
        release()
        monkeypatch.setattr(parent, "_tracking_acquire_for_link", slow)
    assert "here" not in parent
    assert not linked(parent, child)


# --- who waits, and who does not ------------------------------------------------------------


class Building(TrackedDict[str, Any]):
    """A dict whose hook attaches a new child to ``other`` while the call runs."""

    other: Any = None
    made: Any = None
    release: Callable[[], None] | None = None

    def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
        if value == "build":
            self.made = TrackedDict(tracking_parent=self.other, tracking_location="built")
            assert not linked(self.other, self.made)
            assert self.release is not None
            self.release()
            return 0
        return value


def test_an_attachment_made_inside_a_call_waits_and_is_then_made() -> None:
    other: TrackedDict[str, Any] = TrackedDict()
    owner = Building()
    owner.other = other
    with busy(other) as release:
        owner.release = release
        assert in_time(lambda: owner.__setitem__("x", "build"))
    assert linked(other, owner.made)
    assert path_of_change(other, owner.made) == ("built", "changed")


def test_an_observer_that_attaches_to_a_busy_tree_does_not_wait() -> None:
    """An observer runs after the change is finished, but its thread still holds the lock."""
    source: TrackedDict[str, Any] = TrackedDict()
    other: TrackedDict[str, Any] = TrackedDict()
    made: list[TrackedDict[str, Any]] = []
    in_observer: list[bool] = []
    done = threading.Event()

    def observer(_entry: ChangeLogEntry) -> None:
        made.append(TrackedDict(tracking_parent=other, tracking_location="late"))
        with _TreeLockHold(source):
            pass  # letting go of an inner hold must not make the link either
        in_observer.append(linked(other, made[0]))
        done.set()

    source.tracking_add_observer(observer)
    thread = threading.Thread(target=lambda: source.__setitem__("x", 1), daemon=True)
    with busy(other) as release:
        thread.start()
        assert done.wait(3.0), "the observer waited for the busy tree"
        release()
    thread.join(WAIT)
    assert in_observer == [False]
    assert linked(other, made[0])


@pytest.mark.parametrize("held", ["parent", "child"])
def test_a_thread_that_holds_one_of_the_trees_does_not_wait_for_the_other(held: str) -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    mine, theirs = (parent, child) if held == "parent" else (child, parent)
    returned = threading.Event()

    def work() -> None:
        with _TreeLockHold(mine):
            parent._tracking_add_child_tracked_item("k", child)
            returned.set()

    with busy(theirs) as release:
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        assert returned.wait(3.0), "the thread waited for a second tree lock"
        assert not linked(parent, child)
        release()
    thread.join(WAIT)
    assert linked(parent, child)


def test_storing_a_busy_tree_while_holding_a_lock_does_not_wait() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    returned = threading.Event()

    def work() -> None:
        with _TreeLockHold(parent):
            parent["k"] = child
            returned.set()

    with busy(child) as release:
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        assert returned.wait(3.0), "the store waited for a second tree lock"
        release()
    thread.join(WAIT)
    assert linked(parent, child)


@pytest.mark.parametrize("convert", [False, True], ids=["as-is", "auto-convert"])
@pytest.mark.parametrize(
    "first",
    [lambda: TrackedDict(), lambda: [[1]], lambda: object()],
    ids=["tracked", "nested-plain", "other"],
)
def test_every_argument_is_merged_before_the_call_whatever_comes_first(
    first: Callable[[], object], convert: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The call waits for the busy tree before it starts, so no link has to be put off."""
    put_off: list[object] = []
    original = _locks._DeferredLink.__init__

    def spy(self: Any, *args: Any) -> None:  # noqa: ANN401  # forwarded
        put_off.append(self)
        original(self, *args)

    monkeypatch.setattr(_locks._DeferredLink, "__init__", spy)
    items: TrackedList[Any] = TrackedList(tracking_auto_convert=convert)
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child) as release:
        thread = threading.Thread(target=lambda: items.extend([first(), child]), daemon=True)
        thread.start()
        thread.join(0.2)
        assert thread.is_alive()
        assert len(items) == 0
        release()
    thread.join(WAIT)
    assert linked(items, child)
    assert put_off == []


class _Field(TrackedAttr):
    tracking_fields = ("field",)


def test_a_plain_list_assigned_to_an_attribute_does_not_wait_for_what_it_holds() -> None:
    """The list stays plain, so the tracked item in it is not linked and its tree not needed."""
    owner = _Field()
    child: TrackedDict[str, Any] = TrackedDict()
    with busy(child):
        assert in_time(lambda: setattr(owner, "field", [[child]]))
    assert not linked(owner, child)


# --- the lock group itself ------------------------------------------------------------------


def test_a_lock_group_gives_up_after_its_timeout() -> None:
    group = _LockGroup()
    held, let_go = threading.Event(), threading.Event()

    def hold() -> None:
        with group:
            held.set()
            let_go.wait(WAIT)

    thread = threading.Thread(target=hold, daemon=True)
    thread.start()
    assert held.wait(WAIT)
    results: list[bool] = []
    try:
        assert in_time(lambda: results.append(group.acquire(True, 0.01)))
        assert results == [False]
    finally:
        let_go.set()
        thread.join(WAIT)


def test_releasing_a_lock_that_is_not_held_says_so() -> None:
    with pytest.raises(
        RuntimeError, match=r"^cannot release a tree lock this thread does not hold$"
    ):
        _LockGroup().release()


def test_no_link_is_left_waiting() -> None:
    assert _calls.deferred == []
    assert _locks._deferred_total == 0
