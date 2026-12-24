"""A value stored while it would close a cycle is linked once the cycle is broken.

The store is tallied as an unlinked occurrence and registered in the tree's lock group as
a hint. Any removal of a link in that tree re-checks the waiting values and links each one
that no longer closes a cycle.
"""

from __future__ import annotations

import copy
import itertools
import pickle
import threading
from collections.abc import Callable, Sequence
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import _TALLY, TrackBase, _DeferredLink, _TreeLockHold


class _Declared(TrackedAttr):
    """A ``TrackedAttr`` whose monitored attribute is declared in ``tracking_fields``."""

    tracking_fields = ("kid",)
    kid: Any = None


class _Added(TrackedAttr):
    """A ``TrackedAttr`` whose attribute is added with ``tracking_add_attribute_to_monitor``."""

    def __init__(self, *, tracking_record_init: bool = True) -> None:
        super().__init__(tracking_record_init=tracking_record_init)
        self.kid: Any = None
        self.tracking_add_attribute_to_monitor("kid")


class _BoomList(TrackedList):
    """A list whose conversion hook raises for the value ``"boom"``."""

    def tracking_convert_item(self, value: object, location: object = "") -> object:
        if isinstance(value, str) and value == "boom":
            raise ValueError("boom")
        return super().tracking_convert_item(value, location)


class _BoomDict(TrackedDict):
    """A dict whose conversion hook raises for the value ``"boom"``."""

    def tracking_convert_item(self, value: object, location: object = "") -> object:
        if isinstance(value, str) and value == "boom":
            raise ValueError("boom")
        return super().tracking_convert_item(value, location)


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
        occurrences = sum(1 for value in held if value is entry["item"])
        assert entry["count"] == occurrences, (entry["count"], occurrences)
    for value in held:
        if value._tracking_uuid not in linked:
            assert unlinked.get(id(value), 0) == sum(1 for other in held if other is value)
    assert all(count > 0 for count in unlinked.values())


KINDS = ["list", "dict", "declared", "added"]


def make(kind: str) -> Any:  # noqa: ANN401  # any container kind
    """Return an empty container of the kind."""
    if kind == "list":
        return TrackedList()
    if kind == "dict":
        return TrackedDict()
    if kind == "declared":
        return _Declared(tracking_record_init=False)
    return _Added(tracking_record_init=False)


def put(container: Any, value: Any) -> None:  # noqa: ANN401  # any container
    """Store ``value`` in the container (a list appends, a dict adds a key, an attribute sets)."""
    if isinstance(container, TrackedList):
        container.append(value)
    elif isinstance(container, TrackedDict):
        container[f"k{len(container)}"] = value
    else:
        container.kid = value


def drop(container: Any, value: Any) -> None:  # noqa: ANN401  # any container
    """Remove the first occurrence of ``value`` (by identity) from the container."""
    if isinstance(container, TrackedList):
        for index, item in enumerate(list.__iter__(container)):
            if item is value:
                del container[index]
                return
    elif isinstance(container, TrackedDict):
        for key, item in list(dict.items(container)):
            if item is value:
                del container[key]
                return
    elif container.kid is value:
        container.kid = None
        return
    raise AssertionError("value not held")


def holds(container: Any, value: Any) -> bool:  # noqa: ANN401  # any container
    """Return True if ``value`` is a linked child of the container."""
    return bool(value._tracking_uuid in container._tracking_child_tracked_items)


def waiting(container: Any, value: Any) -> int:  # noqa: ANN401  # any container
    """Return how many unlinked occurrences of ``value`` the container holds."""
    return int(container._tracking_unlinked_counts.get(id(value), 0))


def location_of(container: Any, value: Any) -> Any:  # noqa: ANN401  # any container
    """Return where the container holds ``value``: index, key or attribute name."""
    if isinstance(container, TrackedList):
        return next(i for i, item in enumerate(list.__iter__(container)) if item is value)
    if isinstance(container, TrackedDict):
        return next(k for k, item in dict.items(container) if item is value)
    return "kid"


def assert_forwards(parent: Any, child: Any) -> None:  # noqa: ANN401  # any container
    """A change to ``child`` is recorded once at ``parent`` with the path through ``child``."""
    before = len(parent.tracking_changes())
    if isinstance(child, TrackedList):
        child.append(1)
    elif isinstance(child, TrackedDict):
        child["poke"] = 1
    else:
        child.kid = 1
    changes = parent.tracking_changes()
    assert len(changes) - before == 1
    assert changes[-1].path[0] == location_of(parent, child)


def cycle(kind_a: str, kind_b: str) -> tuple[Any, Any]:
    """Return ``(a, b)`` where a holds b (linked) and b stores a (tallied, not linked)."""
    a, b = make(kind_a), make(kind_b)
    put(a, b)
    put(b, a)
    assert holds(a, b)
    assert not holds(b, a)
    assert waiting(b, a) == 1
    return a, b


PAIRS = list(itertools.product(KINDS, KINDS))


def _ids(pairs: Sequence[tuple[str, ...]]) -> list[str]:
    return ["-".join(pair) for pair in pairs]


# ---- a broken cycle links the waiting value --------------------------------


@pytest.mark.parametrize(("kind_a", "kind_b"), PAIRS, ids=_ids(PAIRS))
def test_removing_the_edge_next_to_the_waiting_value_links_it(kind_a: str, kind_b: str) -> None:
    a, b = cycle(kind_a, kind_b)
    drop(a, b)
    assert holds(b, a)
    assert waiting(b, a) == 0
    assert b._tracking_unlinked_counts == {}
    assert_counts_match(b)
    assert_counts_match(a)
    assert_forwards(b, a)


TRIPLES = [
    ("list", "list", "list"),
    ("dict", "dict", "dict"),
    ("declared", "declared", "declared"),
    ("added", "added", "added"),
    ("list", "dict", "declared"),
    ("dict", "added", "list"),
    ("declared", "list", "dict"),
]


@pytest.mark.parametrize("kinds", TRIPLES, ids=_ids(TRIPLES))
@pytest.mark.parametrize("cut", ["first-edge", "second-edge", "own-holding"])
def test_cycle_of_three_relinks_whichever_edge_goes(kinds: tuple[str, str, str], cut: str) -> None:
    a, b, c = (make(kind) for kind in kinds)
    put(a, b)
    put(b, c)
    put(c, a)
    assert not holds(c, a)
    assert waiting(c, a) == 1
    if cut == "first-edge":
        drop(a, b)
    elif cut == "second-edge":
        drop(b, c)
    else:
        drop(c, a)
    if cut == "own-holding":
        assert not holds(c, a)
        assert c._tracking_unlinked_counts == {}
    else:
        assert holds(c, a)
        assert c._tracking_unlinked_counts == {}
        assert_forwards(c, a)
    assert_counts_match(c)


@pytest.mark.parametrize("kind", ["list", "dict"])
def test_value_held_twice_relinks_with_both_occurrences(kind: str) -> None:
    a, b = make(kind), make(kind)
    put(a, b)
    put(b, a)
    put(b, a)
    assert waiting(b, a) == 2
    drop(a, b)
    assert holds(b, a)
    assert b._tracking_child_tracked_items[a._tracking_uuid]["count"] == 2
    assert_counts_match(b)
    drop(b, a)
    assert holds(b, a)
    assert b._tracking_child_tracked_items[a._tracking_uuid]["count"] == 1
    assert_counts_match(b)
    drop(b, a)
    assert not holds(b, a)
    assert b._tracking_uuid not in a._tracking_parents
    assert_counts_match(b)


@pytest.mark.parametrize("kind", KINDS)
def test_two_waiting_containers_relink_independently(kind: str) -> None:
    a = TrackedList()
    b1, b2 = make(kind), make(kind)
    a.append(b1)
    a.append(b2)
    put(b1, a)
    put(b2, a)
    assert waiting(b1, a) == 1
    assert waiting(b2, a) == 1
    drop(a, b1)
    assert holds(b1, a)
    assert not holds(b2, a)
    assert waiting(b2, a) == 1
    drop(a, b2)
    assert holds(b2, a)
    assert_counts_match(b1)
    assert_counts_match(b2)
    assert_forwards(b1, a)
    assert_forwards(b2, a)


@pytest.mark.parametrize("kind", ["list", "dict", "declared", "added"])
def test_one_removal_can_relink_several_values(kind: str) -> None:
    root = TrackedList()
    pairs = [make(kind) for _ in range(3)]
    for item in pairs:
        root.append(item)
        put(item, root)
    assert all(waiting(item, root) == 1 for item in pairs)
    root.clear()
    assert all(holds(item, root) for item in pairs)
    for item in pairs:
        assert_counts_match(item)


def _list_breaks() -> list[Callable[[TrackedList, Any], None]]:
    return [
        lambda a, b: a.clear(),
        lambda a, b: a.pop(),
        lambda a, b: a.__delitem__(0),
        lambda a, b: a.__setitem__(slice(0, 1), []),
        lambda a, b: a.__setitem__(0, 5),
        lambda a, b: a.remove(b),
        lambda a, b: a.__delitem__(slice(0, 1)),
    ]


def _dict_breaks() -> list[Callable[[TrackedDict, Any], None]]:
    return [
        lambda a, b: a.clear(),
        lambda a, b: a.popitem(),
        lambda a, b: a.__delitem__("k0"),
        lambda a, b: a.pop("k0"),
        lambda a, b: a.__setitem__("k0", 5),
    ]


@pytest.mark.parametrize("index", range(len(_list_breaks())))
@pytest.mark.parametrize("kind_b", KINDS)
def test_list_breaking_calls(index: int, kind_b: str) -> None:
    a, b = TrackedList(), make(kind_b)
    a.append(b)
    put(b, a)
    _list_breaks()[index](a, b)
    assert holds(b, a)
    assert_counts_match(b)


@pytest.mark.parametrize("index", range(len(_dict_breaks())))
@pytest.mark.parametrize("kind_b", KINDS)
def test_dict_breaking_calls(index: int, kind_b: str) -> None:
    a, b = TrackedDict(), make(kind_b)
    put(a, b)
    put(b, a)
    _dict_breaks()[index](a, b)
    assert holds(b, a)
    assert_counts_match(b)


@pytest.mark.parametrize("kind_a", ["declared", "added"])
@pytest.mark.parametrize("kind_b", KINDS)
def test_attribute_breaking_calls(kind_a: str, kind_b: str) -> None:
    for how in ("replace", "delete"):
        a, b = make(kind_a), make(kind_b)
        put(a, b)
        put(b, a)
        if how == "replace":
            a.kid = 5
        else:
            del a.kid
        assert holds(b, a), how
        assert_counts_match(b)


def test_attribute_added_later_with_monitor_relinks() -> None:
    a = TrackedAttr()
    b = TrackedList()
    a.holder = b
    a.tracking_add_attribute_to_monitor("holder")
    b.append(a)
    assert a._tracking_uuid not in b._tracking_child_tracked_items
    a.holder = None
    assert holds(b, a)
    assert_counts_match(b)


# ---- still blocked --------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_stays_waiting_while_another_path_remains(kind: str) -> None:
    a = TrackedList()
    b, c = make(kind), TrackedList()
    a.append(b)
    a.append(c)
    put(c, b)
    put(b, a)
    assert waiting(b, a) == 1
    drop(a, b)
    assert not holds(b, a)
    assert waiting(b, a) == 1
    before = len(b.tracking_changes())
    a.append(1)
    assert len(b.tracking_changes()) == before
    drop(c, b)
    assert holds(b, a)
    assert_counts_match(b)
    assert_forwards(b, a)


@pytest.mark.parametrize("kind", KINDS)
def test_unrelated_removal_leaves_the_value_waiting(kind: str) -> None:
    a, b = cycle("list", kind)
    other = TrackedDict()
    a.append(other)
    drop(a, other)
    assert not holds(b, a)
    assert waiting(b, a) == 1
    drop(a, b)
    assert holds(b, a)


def test_self_store_never_links() -> None:
    a = TrackedList()
    a.append(a)
    a.append(1)
    a.clear()
    a.append(a)
    del a[0]
    assert not holds(a, a)
    a.append(a)
    group = a._tracking_tree_lock
    assert not group.blocked


# ---- failures and undo ----------------------------------------------------


def test_failed_call_that_stored_the_waiting_value_leaves_no_trace() -> None:
    a, b = TrackedList(), _BoomList()
    a.append(b)
    with pytest.raises(ValueError, match="boom"):
        b.extend([a, "boom"])
    assert len(b) == 0
    assert waiting(b, a) == 0
    assert b._tracking_unlinked_counts == {}
    drop(a, b)
    assert not holds(b, a)
    assert_counts_match(b)


def test_failed_dict_update_that_stored_the_waiting_value_leaves_no_trace() -> None:
    a, b = TrackedList(), _BoomDict()
    a.append(b)
    with pytest.raises(ValueError, match="boom"):
        b.update({"a": a, "b": "boom"})
    assert waiting(b, a) == 0
    a.clear()
    assert not holds(b, a)
    assert_counts_match(b)


def test_failed_call_keeps_other_waiting_values_consistent() -> None:
    a, b = cycle("list", "list")
    other = _BoomList()
    a.append(other)
    with pytest.raises(ValueError, match="boom"):
        other.extend([a, "boom"])
    assert waiting(b, a) == 1
    assert waiting(other, a) == 0
    drop(a, b)
    assert holds(b, a)
    assert not holds(other, a)
    assert_counts_match(b)
    assert_counts_match(other)


def test_undo_gives_back_an_occurrence_a_relink_already_moved_into_the_link() -> None:
    a, b = cycle("list", "list")
    drop(a, b)
    assert b._tracking_child_tracked_items[a._tracking_uuid]["count"] == 1
    with _TreeLockHold(b):
        b._tracking_undo_journal([(a, _TALLY, None)])
    assert not holds(b, a)
    assert a._tracking_uuid not in set(b._tracking_child_tracked_items)


def test_undo_removes_without_scanning_and_scans_once_after() -> None:
    holder, other = cycle("list", "list")
    scans: list[bool] = []
    original = TrackedList._tracking_remove_child_tracked_item

    def spy(self: TrackBase, item: TrackBase, scan: bool = True) -> None:
        scans.append(scan)
        original(self, item, scan=scan)

    TrackedList._tracking_remove_child_tracked_item = spy  # type: ignore[method-assign,assignment]
    try:
        with _TreeLockHold(holder):
            extra = TrackedList()
            holder._tracking_link_child(0, extra, sync_lock=True)
            holder._tracking_undo_journal([(extra, None, False)])
    finally:
        TrackedList._tracking_remove_child_tracked_item = original  # type: ignore[method-assign]
    assert scans == [False]
    assert not holds(holder, extra)
    # The wait of the unrelated cycle is untouched by that scan.
    assert waiting(other, holder) == 1
    assert not holds(other, holder)


def test_a_deferred_link_that_now_closes_a_cycle_waits_and_relinks_later() -> None:
    a, b = cycle("list", "list")
    group = a._tracking_tree_lock
    group.blocked = None
    record = _DeferredLink(b, a, 0, True)
    record.counted = True
    b._tracking_settle_link(record)
    assert not holds(b, a)
    assert waiting(b, a) == 1
    assert group.blocked
    drop(a, b)
    assert holds(b, a)
    assert_counts_match(b)


# ---- no loops, copies, locks ------------------------------------------------


@pytest.mark.parametrize(("kind_a", "kind_b"), PAIRS, ids=_ids(PAIRS))
def test_lock_unlock_and_copies_work_before_and_after_the_relink(kind_a: str, kind_b: str) -> None:
    a, b = cycle(kind_a, kind_b)
    for stage in ("waiting", "relinked"):
        for node in (a, b):
            # While waiting, an attribute container's value locks its own parent.
            if stage == "relinked" or node is a:
                node.tracking_lock()
                node.tracking_unlock()
            copy.copy(node)
            copy.deepcopy(node)
            # A round trip of an object this test just built; no untrusted data is loaded.
            pickle.loads(pickle.dumps(node))
        if stage == "waiting":
            drop(a, b)
    assert holds(b, a)
    assert_forwards(b, a)


def test_the_clone_of_a_waiting_structure_stays_consistent() -> None:
    a, _b = cycle("list", "dict")
    clone = copy.deepcopy(a)
    clone_b = clone[0]
    assert isinstance(clone_b, TrackedDict)
    assert_counts_match(clone_b)
    assert_counts_match(clone)
    # The documented limit: a copy does not carry the wait over.
    clone.clear()
    assert_counts_match(clone_b)


@pytest.mark.parametrize("kind", KINDS)
def test_relinking_takes_no_second_lock_and_releases_the_one_it_has(kind: str) -> None:
    a, b = cycle("list", kind)
    group = a._tracking_tree_lock
    assert b._tracking_tree_lock is group
    drop(a, b)
    assert holds(b, a)
    assert a._tracking_tree_lock is group
    assert group.owner is None
    assert group.depth == 0
    done: list[bool] = []

    def other_thread() -> None:
        a.append(2)
        done.append(True)

    worker = threading.Thread(target=other_thread)
    worker.start()
    worker.join(10)
    assert not worker.is_alive()
    assert done == [True]


@pytest.mark.parametrize("kind_a", ["list", "dict"])
@pytest.mark.parametrize("kind_b", ["list", "dict"])
def test_relinking_under_a_locked_container_locks_the_value(kind_a: str, kind_b: str) -> None:
    a, b = cycle(kind_a, kind_b)
    b.tracking_lock()
    assert not a._tracking_locked
    drop(a, b)
    assert holds(b, a)
    assert a._tracking_locked
    b.tracking_unlock()
    assert not a._tracking_locked


# ---- threads and merges -----------------------------------------------------


def test_two_threads_removing_edges_in_one_tree_keep_counts_exact() -> None:
    root = TrackedList()
    pairs: list[tuple[TrackedList, TrackedList]] = []
    for _ in range(40):
        a, b = TrackedList(), TrackedList()
        root.append(a)
        a.append(b)
        b.append(a)
        pairs.append((a, b))
    assert all(waiting(b, a) == 1 for a, b in pairs)
    errors: list[BaseException] = []

    def work(chosen: list[tuple[TrackedList, TrackedList]]) -> None:
        try:
            for a, _b in chosen:
                a.clear()
        except BaseException as exc:
            errors.append(exc)

    threads = [
        threading.Thread(target=work, args=(pairs[0::2],)),
        threading.Thread(target=work, args=(pairs[1::2],)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    for a, b in pairs:
        assert holds(b, a)
        assert_counts_match(b)
    assert root._tracking_tree_lock.owner is None


def test_waiting_entries_follow_a_merge_of_two_trees() -> None:
    a, b = cycle("list", "list")
    c = TrackedList()
    heavy = TrackedList()
    for _ in range(6):
        heavy.append(TrackedList())
    heavy.append(c)
    survivor = heavy._tracking_tree_lock
    assert a._tracking_tree_lock is not survivor
    # A second path from a to b, through the other tree: the trees merge here.
    a.append(c)
    c.append(b)
    assert a._tracking_tree_lock is survivor
    assert b._tracking_tree_lock is survivor
    drop(a, b)
    assert waiting(b, a) == 1
    assert not holds(b, a)
    drop(c, b)
    assert holds(b, a)
    assert_counts_match(b)


# ---- the ordinary path stays free -------------------------------------------


def test_nothing_is_registered_without_a_waiting_value() -> None:
    a, b = TrackedList(), TrackedList()
    a.append(b)
    b.append(1)
    assert a._tracking_tree_lock.blocked is None
    a.remove(b)
    a.append(TrackedDict({"x": 1}))
    a.clear()
    assert not a._tracking_tree_lock.blocked


def test_a_stale_entry_is_dropped_by_the_next_removal() -> None:
    a, b = cycle("list", "list")
    group = a._tracking_tree_lock
    assert group.blocked
    b.pop()
    assert group.blocked
    drop(a, b)
    assert not group.blocked
    assert not holds(b, a)


def test_the_registry_stays_small_when_entries_go_stale() -> None:
    x = TrackedList()
    for _ in range(200):
        v = TrackedList()
        x.append(v)
        v.append(x)
        v.pop()
    group = x._tracking_tree_lock
    assert group.blocked is not None
    assert len(group.blocked) <= 64
    assert isinstance(x, TrackBase)
