"""What a failed call gives back, and which waiting values are linked once a cycle breaks (#261).

A value that would close a cycle is stored but waits unlinked. A call that raises has every
link and count it made undone. Both keep counts, and a wrong count shows much later: a child
is unlinked while still held, or never.
"""

import copy
import gc
import pickle
from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._locks import _TreeLockHold


class HookList(TrackedList[Any]):
    """A list that runs the function it is given to store, and stores 0 in its place."""

    def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
        if callable(value):
            value()
            return 0
        return value


def fail() -> None:
    raise ValueError("rejected")


def linked(parent: Any, child: Any) -> bool:  # noqa: ANN401  # any containers
    return child._tracking_uuid in parent._tracking_child_tracked_items


def count(parent: Any, child: Any) -> int:  # noqa: ANN401  # any containers
    held: int = parent._tracking_child_tracked_items[child._tracking_uuid]["count"]
    return held


def waiting(parent: Any, child: Any) -> int:  # noqa: ANN401  # any containers
    tally: int = parent._tracking_unlinked_counts.get(id(child), 0)
    return tally


# --- a failed call --------------------------------------------------------------------------


@pytest.mark.parametrize("before", [1, 2, 3])
@pytest.mark.parametrize("added", [1, 2])
def test_a_failed_call_gives_back_only_the_waiting_values_it_added(before: int, added: int) -> None:
    items = HookList()
    for _ in range(before):
        items.append(items)
    with pytest.raises(ValueError, match="rejected"):
        items.extend([*[items] * added, fail])
    assert len(items) == before
    assert items._tracking_unlinked_counts == {id(items): before}


def test_a_failed_call_undoes_a_link_made_before_a_waiting_value() -> None:
    items = HookList()
    child: TrackedDict[str, Any] = TrackedDict()
    with pytest.raises(ValueError, match="rejected"):
        items.extend([child, items, fail])
    assert not linked(items, child)
    assert items._tracking_unlinked_counts == {}


@pytest.mark.parametrize("before", [0, 1, 2])
def test_a_failed_call_that_broke_a_cycle_keeps_what_was_held_before(before: int) -> None:
    """The value waited, the hook broke its cycle so it was linked, then the call failed."""
    items = HookList()
    value: TrackedDict[str, Any] = TrackedDict(up=items)
    for _ in range(before):
        items.append(value)
    assert waiting(items, value) == before
    with pytest.raises(ValueError, match="rejected"):
        items.extend([value, lambda: value.pop("up"), fail])
    assert waiting(items, value) == 0
    assert linked(items, value) is (before > 0)
    if before:
        assert count(items, value) == before


def test_a_child_a_hook_stored_itself_stays_when_the_outer_call_fails() -> None:
    items = HookList()
    child: TrackedDict[str, Any] = TrackedDict()
    with pytest.raises(ValueError, match="rejected"):
        items.extend([child, lambda: items.append(child), fail])
    assert list(items) == [child]
    assert linked(items, child)
    assert count(items, child) == 1


def test_a_failed_call_goes_on_past_a_child_the_hook_already_dropped() -> None:
    items = HookList()
    kept_out: TrackedDict[str, Any] = TrackedDict()
    dropped: TrackedDict[str, Any] = TrackedDict()

    def drop() -> None:
        items.append(dropped)
        items.append(dropped)
        items.clear()  # gives back two of the three counts
        list.append(items, dropped)  # behind the container's back
        items.pop()  # gives back the third: the child is unlinked

    with pytest.raises(ValueError, match="rejected"):
        items.extend([kept_out, dropped, drop, fail])
    assert not linked(items, dropped)
    assert not linked(items, kept_out)


def test_a_failed_call_links_the_values_that_waited_longest_first() -> None:
    """Two waiting links exclude each other; the undo removes everything, then scans once."""
    items = HookList()
    d: TrackedDict[str, Any] = TrackedDict()
    e: TrackedDict[str, Any] = TrackedDict()
    w: TrackedDict[str, Any] = TrackedDict(e=e, items=items)
    z: TrackedDict[str, Any] = TrackedDict(d=d, items=items)
    x1: TrackedDict[str, Any] = TrackedDict(d=d)
    x2: TrackedDict[str, Any] = TrackedDict(e=e)

    def store() -> None:
        d["w"] = w
        e["z"] = z
        assert waiting(d, w) == 1
        assert waiting(e, z) == 1

    with pytest.raises(ValueError, match="rejected"):
        items.extend([x1, x2, store, fail])
    assert linked(d, w)
    assert not linked(e, z)


def test_undoing_a_value_linked_late_scans_once_at_the_end() -> None:
    """As above, but one of the links undone was made by breaking a cycle in the call."""
    items = HookList()
    d: TrackedDict[str, Any] = TrackedDict()
    e: TrackedDict[str, Any] = TrackedDict()
    w: TrackedDict[str, Any] = TrackedDict(e=e, items=items)
    z: TrackedDict[str, Any] = TrackedDict(d=d, items=items)
    x1: TrackedDict[str, Any] = TrackedDict(d=d)
    x2: TrackedDict[str, Any] = TrackedDict(e=e, up=items)

    def store() -> None:
        assert linked(items, x2)
        d["w"] = w
        e["z"] = z
        assert waiting(d, w) == 1
        assert waiting(e, z) == 1

    with pytest.raises(ValueError, match="rejected"):
        items.extend([x1, x2, lambda: x2.pop("up"), store, fail])
    assert not linked(items, x2)
    assert linked(d, w)
    assert not linked(e, z)


def test_a_failed_call_keeps_the_place_a_hook_moved_a_child_to() -> None:
    class HookDict(TrackedDict[str, Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            if callable(value):
                value()
            return value

    data = HookDict()
    child: TrackedDict[str, Any] = TrackedDict()
    data["a"] = child

    def move() -> None:
        data["c"] = child
        del data["a"]

    with pytest.raises(ValueError, match="rejected"):
        data.update({"b": child, "go": move, "stop": fail})
    assert dict(data) == {"c": child}
    child["x"] = 1
    entry = data.tracking_last_change()
    assert entry is not None
    assert entry.path == ("c", "x")


def test_attaching_a_child_again_moves_it() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict(tracking_parent=parent, tracking_location="a")
    parent._tracking_add_child_tracked_item("b", child)
    child["x"] = 1
    entry = parent.tracking_last_change()
    assert entry is not None
    assert entry.path == ("b", "x")


def test_a_repeated_list_counts_a_waiting_value_once_per_place() -> None:
    items: TrackedList[Any] = TrackedList()
    items.append(items)
    items *= 3
    assert waiting(items, items) == 3
    items.pop()
    items.pop()
    assert waiting(items, items) == 1


def test_a_value_put_in_behind_the_containers_back_can_be_repeated_and_removed() -> None:
    items: TrackedList[Any] = TrackedList()
    child: TrackedDict[str, Any] = TrackedDict()
    list.append(items, child)
    items *= 2
    assert len(items) == 2
    other: TrackedList[Any] = TrackedList()
    list.append(other, child)
    assert other.pop() is child
    assert other._tracking_unlinked_counts == {}


# --- values that wait for a cycle to break --------------------------------------------------


def test_breaking_one_cycle_links_every_value_that_waited_for_it() -> None:
    top: TrackedDict[str, Any] = TrackedDict()
    hub: TrackedDict[str, Any] = TrackedDict(top=top)
    one: TrackedDict[str, Any] = TrackedDict(hub=hub)
    two: TrackedDict[str, Any] = TrackedDict(hub=hub)
    top["one"] = one
    top["two"] = two
    assert (waiting(top, one), waiting(top, two)) == (1, 1)
    del hub["top"]
    assert linked(top, one)
    assert linked(top, two)


def test_a_value_that_no_longer_waits_does_not_stop_the_next_one() -> None:
    top: TrackedDict[str, Any] = TrackedDict()
    hub: TrackedDict[str, Any] = TrackedDict(top=top)
    one: TrackedDict[str, Any] = TrackedDict(hub=hub)
    two: TrackedDict[str, Any] = TrackedDict(hub=hub)
    top["one"] = one
    top["two"] = two
    del top["one"]
    del hub["top"]
    assert not linked(top, one)
    assert linked(top, two)


def test_a_value_still_in_a_cycle_does_not_stop_the_next_one() -> None:
    top: TrackedDict[str, Any] = TrackedDict()
    hub: TrackedDict[str, Any] = TrackedDict(top=top)
    stuck: TrackedDict[str, Any] = TrackedDict(top=top)
    free: TrackedDict[str, Any] = TrackedDict(hub=hub)
    top["stuck"] = stuck
    top["free"] = free
    del hub["top"]
    assert waiting(top, stuck) == 1
    assert linked(top, free)


def test_waiting_values_of_two_trees_are_all_kept_when_the_trees_join() -> None:
    def tree() -> tuple[TrackedDict[str, Any], TrackedDict[str, Any]]:
        top: TrackedDict[str, Any] = TrackedDict()
        low: TrackedDict[str, Any] = TrackedDict(top=top)
        top["low"] = low
        assert waiting(top, low) == 1
        return top, low

    (top1, low1), (top2, low2) = tree(), tree()
    top1["other"] = top2
    third_top: TrackedDict[str, Any] = TrackedDict()
    top1["third"] = third_top
    third_low: TrackedDict[str, Any] = TrackedDict(top=third_top)
    third_top["low"] = third_low
    for top, low in ((top1, low1), (top2, low2), (third_top, third_low)):
        assert not linked(top, low)
        del low["top"]
        assert linked(top, low)


def test_a_relink_goes_on_when_an_observer_drops_the_next_waiting_value() -> None:
    """An observer runs during the relink, empties one entry and makes the hints be purged."""
    hub: TrackedDict[str, Any] = TrackedDict()
    middle: TrackedDict[str, Any] = TrackedDict(tracking_parent=hub, tracking_location="m")
    holders = [TrackedDict[str, Any]() for _ in range(3)]
    values = [TrackedDict[str, Any](hub=hub) for _ in range(3)]
    for index, (holder, value) in enumerate(zip(holders, values, strict=True)):
        middle[str(index)] = holder
        holder["v"] = value
        assert waiting(holder, value) == 1
    extra: TrackedDict[str, Any] = TrackedDict(holder=holders[1])

    def observer(_entry: ChangeLogEntry) -> None:
        if "extra" not in holders[1]:
            holders[1].pop("v")
            holders[1]._tracking_tree_lock.blocked_limit = 1
            holders[1]["extra"] = extra

    holders[0].tracking_lock()  # so that linking its value locks that one, which is observed
    values[0].tracking_add_observer(observer)
    hub.tracking_detach_child(middle)
    assert waiting(holders[1], extra) == 1
    assert linked(holders[0], values[0])
    assert not linked(holders[1], values[1])
    assert linked(holders[2], values[2])


# --- copies and restores --------------------------------------------------------------------


def test_a_copy_holding_plain_objects_has_nothing_waiting() -> None:
    items: TrackedList[Any] = TrackedList([[1], object(), {"a": 1}])
    assert copy.copy(items)._tracking_unlinked_counts == {}


@pytest.mark.parametrize("copied", [False, True], ids=["original", "copy"])
def test_a_child_held_twice_is_reported_at_its_first_key(copied: bool) -> None:
    child: TrackedDict[str, Any] = TrackedDict()
    parent: TrackedDict[str, Any] = TrackedDict(a=0)
    parent["b"] = child
    parent["a"] = child  # now first, but recorded at "b"
    if copied:
        parent = pickle.loads(pickle.dumps(parent))
        child = parent["a"]
        assert parent["b"] is child
    parent["c"] = child
    del parent["c"]
    child["x"] = 1
    entry = parent.tracking_last_change()
    assert entry is not None
    assert entry.path == ("a", "x")


def _pickled(value: Any) -> Any:  # noqa: ANN401  # any container
    return pickle.loads(pickle.dumps(value))


@pytest.mark.parametrize("start", ["parent", "child"])
def test_a_restored_cycle_reports_a_child_at_its_key(start: str) -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict()
    parent["down"] = child
    child["up"] = parent
    restored = _pickled(parent if start == "parent" else child)
    parent = restored if start == "parent" else restored["up"]
    child = parent["down"]
    assert linked(parent, child)
    child["x"] = 1
    entry = parent.tracking_last_change()
    assert entry is not None
    assert entry.path == ("down", "x")


@pytest.mark.parametrize("start", ["parent", "child"])
def test_a_restored_cycle_reports_an_attached_child_where_it_was_attached(start: str) -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child: TrackedDict[str, Any] = TrackedDict(tracking_parent=parent, tracking_location="side")
    child["up"] = parent
    copied = copy.deepcopy(parent if start == "parent" else child)
    if start == "parent":
        (entry,) = copied._tracking_child_tracked_items.values()
        copied = entry["item"]
    copied["x"] = 1
    last = copied["up"].tracking_last_change()
    assert last is not None
    assert last.path == ("side", "x")


def test_a_locked_child_unlocked_by_its_new_parent_is_reported_at_its_key() -> None:
    child: TrackedDict[str, Any] = TrackedDict()
    child.tracking_lock()
    parent: TrackedDict[str, Any] = TrackedDict()
    parent["k"] = child
    assert [(e.action, e.path) for e in parent.tracking_changes()[1:]] == [
        ("unlock", ("k",)),
        ("add", ("k",)),
    ]


# --- detaching ------------------------------------------------------------------------------

_HELD = r"^the child is held by this container; remove it from the container instead$"


@pytest.mark.parametrize(
    "make",
    [lambda child: TrackedList([child]), lambda child: _cycle_with(child)],
    ids=["linked", "waiting"],
)
def test_a_held_child_cannot_be_detached(make: Callable[[Any], Any]) -> None:
    child: TrackedDict[str, Any] = TrackedDict()
    with pytest.raises(ValueError, match=_HELD):
        make(child).tracking_detach_child(child)


def _cycle_with(child: TrackedDict[str, Any]) -> TrackedList[Any]:
    items: TrackedList[Any] = TrackedList()
    child["up"] = items
    items.append(child)
    assert not linked(items, child)
    return items


def test_detaching_a_stranger_or_a_plain_value_says_which_it_is() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    with pytest.raises(ValueError, match=r"^the child is not attached to this container$"):
        parent.tracking_detach_child(TrackedDict())
    with pytest.raises(TypeError, match=r"^expected a tracked container, got int$"):
        parent.tracking_detach_child(3)  # type: ignore[arg-type]


def test_detaching_does_not_unlock_what_the_parent_did_not_lock() -> None:
    class Fields(TrackedAttr):
        tracking_fields = ("unset",)

    parent = Fields()
    child: TrackedDict[str, Any] = TrackedDict(tracking_parent=parent, tracking_location="c")
    parent.tracking_lock("unset")
    child.tracking_lock()
    parent.tracking_detach_child(child)
    with pytest.raises(RuntimeError, match="is locked"):
        child["x"] = 1


def test_a_dead_parent_is_forgotten() -> None:
    child: TrackedDict[str, Any] = TrackedDict()
    parent: TrackedDict[str, Any] | None = TrackedDict(c=child)
    assert len(child._tracking_parents) == 1
    parent = None
    gc.collect()
    assert parent is None
    assert child._tracking_parents == {}


def test_a_hold_with_nothing_waiting_is_left_quietly() -> None:
    node: TrackedDict[str, Any] = TrackedDict()
    with _TreeLockHold(node), _TreeLockHold(node):
        node["x"] = 1
    assert node["x"] == 1
