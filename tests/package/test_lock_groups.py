"""Tests for the merge-only lock groups that serialise a tree of tracked containers."""

import copy
import itertools
import pickle
import threading
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._locks import _acquire_node_lock
from pydatatracker.types._trackbase import (
    TrackBase,
    _lock_owned,
    _LockGroup,
)
from pydatatracker.utils.changelog import ChangeLogEntry

WAIT = 20.0
"""Upper bound for every wait; a test that reaches it has found a hang, not a slow run."""


def _in_thread(target: Callable[[], Any]) -> Any:  # noqa: ANN401  # returns whatever the target returns
    """Run ``target`` in another thread, join it with a bound and return its result."""
    outcome: list[Any] = []

    def _run() -> None:
        try:
            outcome.append(target())
        except BaseException as exc:  # reported to the caller, not lost in the thread
            outcome.append(exc)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    thread.join(timeout=WAIT)
    assert not thread.is_alive(), "thread still running: deadlock"
    return outcome[0]


def _free_elsewhere(group: _LockGroup) -> bool:
    """Return True if another thread can take ``group`` without blocking."""

    def _try() -> bool:
        if group.acquire(blocking=False):
            group.release()
            return True
        return False

    return bool(_in_thread(_try))


class _SignalLock:
    """A real ``RLock`` that records which threads try to acquire it, and signals the first."""

    def __init__(self, ignore: int) -> None:
        self._lock = threading.RLock()
        self._ignore = ignore
        self.attempted = threading.Event()
        self.attempts = 0

    def acquire(self, *args: Any, **kwargs: Any) -> bool:  # noqa: ANN401  # stand-in for threading.RLock.acquire, which takes any args
        if threading.get_ident() != self._ignore:
            self.attempts += 1
            self.attempted.set()
        return self._lock.acquire(*args, **kwargs)

    def release(self) -> None:
        self._lock.release()


def _heavy_tree() -> TrackedDict:
    """Return a tree whose group has merged several others, so it wins a merge."""
    root = TrackedDict({"a": {}, "b": {}, "c": {}}, tracking_auto_convert=True)
    assert len(root._tracking_child_tracked_items) == 3
    return root


def _state(group: _LockGroup) -> tuple[int | None, int, _LockGroup | None]:
    return group.owner, group.depth, group.forward


# --- the group itself -------------------------------------------------------


def test_a_fresh_group_is_a_free_root() -> None:
    group = _LockGroup()
    assert group.root() is group
    assert _state(group) == (None, 0, None)
    assert group.weight == 1
    assert not _lock_owned(group)


def test_acquire_and_release_track_owner_and_depth() -> None:
    group = _LockGroup()
    assert group.acquire()
    assert group.acquire(blocking=False)
    assert (group.owner, group.depth) == (threading.get_ident(), 2)
    group.release()
    assert (group.owner, group.depth) == (threading.get_ident(), 1)
    group.release()
    assert _state(group) == (None, 0, None)


def test_a_failed_acquire_records_nothing() -> None:
    group = _LockGroup()
    group.acquire()
    assert _in_thread(lambda: group.acquire(blocking=False)) is False
    assert (group.owner, group.depth) == (threading.get_ident(), 1)
    group.release()


def test_release_by_a_non_owner_raises_and_leaves_the_depth() -> None:
    group = _LockGroup()
    group.acquire()
    group.acquire()
    outcome = _in_thread(group.release)
    assert isinstance(outcome, RuntimeError)
    assert (group.owner, group.depth) == (threading.get_ident(), 2)
    group.release()
    group.release()
    with pytest.raises(RuntimeError):
        group.release()
    assert group.depth == 0


def test_the_group_works_as_a_context_manager() -> None:
    group = _LockGroup()
    with group:
        assert _lock_owned(group)
        assert not _free_elsewhere(group)
    assert _free_elsewhere(group)


# --- merging at depth ---------------------------------------------------------


def _hold(group: _LockGroup, times: int) -> None:
    for _ in range(times):
        group.acquire()


@pytest.mark.parametrize("self_wins", [True, False], ids=["self-wins", "other-wins"])
@pytest.mark.parametrize("loser_depth", range(4))
@pytest.mark.parametrize("survivor_depth", range(4))
def test_merge_at_depth_keeps_exclusion_until_the_last_release(
    survivor_depth: int, loser_depth: int, self_wins: bool
) -> None:
    survivor, loser = _LockGroup(), _LockGroup()
    first, second = (survivor, loser) if self_wins else (loser, survivor)
    if not self_wins:
        survivor.weight = 2
    _hold(survivor, survivor_depth)
    _hold(loser, loser_depth)

    assert first.merge(second) is survivor
    assert loser.parent is survivor
    assert survivor.root() is survivor
    assert loser.root() is survivor
    assert survivor.depth == survivor_depth + loser_depth
    assert survivor.weight == (2 if self_wins else 3)
    assert (loser.forward is survivor) == (loser_depth > 0)

    remaining = survivor_depth + loser_depth
    for _ in range(loser_depth):
        loser.release()
        remaining -= 1
        assert survivor.depth == remaining
        assert _free_elsewhere(survivor) == (remaining == 0)
    for _ in range(survivor_depth):
        survivor.release()
        remaining -= 1
        assert survivor.depth == remaining
        assert _free_elsewhere(survivor) == (remaining == 0)

    assert _state(survivor) == (None, 0, None)
    assert _state(loser) == (None, 0, None)


def test_merging_a_group_with_itself_changes_nothing() -> None:
    group = _LockGroup()
    group.acquire()
    assert group.merge(group) is group
    assert group.parent is None
    assert (group.depth, group.weight) == (1, 1)
    group.release()


def test_the_heavier_group_survives_and_a_tie_goes_to_self() -> None:
    light, heavy = _LockGroup(), _LockGroup()
    heavy.weight = 3
    assert light.merge(heavy) is heavy
    a, b = _LockGroup(), _LockGroup()
    assert a.merge(b) is a


@pytest.mark.parametrize("order", list(itertools.permutations(range(3))))
def test_chained_merges_keep_exclusion_while_the_first_group_is_held(
    order: tuple[int, ...],
) -> None:
    a, b, c = _LockGroup(), _LockGroup(), _LockGroup()
    b.weight, c.weight = 2, 4
    holds = [a, b, c]
    a.acquire()
    b.acquire()
    assert a.merge(b) is b
    c.acquire()
    assert b.merge(c) is c
    assert (a.forward, b.forward, c.forward) == (b, c, None)
    assert c.depth == 3
    assert a.root() is c
    assert b.root() is c

    for done, index in enumerate(order, start=1):
        holds[index].release()
        assert c.depth == 3 - done
        assert _free_elsewhere(c) == (done == 3)
    for group in (a, b, c):
        assert _state(group) == (None, 0, None)


# --- waiters on a merged-away group -------------------------------------------


def test_a_waiter_on_a_merged_away_group_retries_on_the_survivor() -> None:
    heavy = _heavy_tree()
    light = TrackedDict()
    survivor = heavy._tracking_tree_lock
    loser = light._tracking_tree_lock
    assert survivor.weight > loser.weight
    main = threading.get_ident()
    signal = _SignalLock(ignore=main)
    loser.lock = signal
    survivor_signal = _SignalLock(ignore=main)
    survivor.lock = survivor_signal
    overlap: list[bool] = []
    critical = [False]
    got: list[Any] = []
    done = threading.Event()

    def waiter() -> None:
        group = _acquire_node_lock(light)
        overlap.append(critical[0])
        got.append(group)
        group.release()
        done.set()

    loser.acquire()
    thread = threading.Thread(target=waiter, daemon=True)
    thread.start()
    assert signal.attempted.wait(timeout=WAIT)

    survivor.acquire()
    assert loser.merge(survivor) is survivor
    critical[0] = True
    assert not done.wait(timeout=0.05)
    critical[0] = False
    # Releasing the merged-away group lets the waiter in, only to back out of it.
    loser.release()
    assert survivor_signal.attempted.wait(timeout=WAIT)
    assert (survivor.owner, survivor.depth) == (main, 1)
    assert _state(loser) == (None, 0, None)
    assert not done.wait(timeout=0.05)
    survivor.release()
    assert done.wait(timeout=WAIT)
    thread.join(timeout=WAIT)

    assert overlap == [False]
    assert got == [survivor]
    assert light._tracking_tree_lock is survivor
    assert _state(survivor) == (None, 0, None)


# --- shape of the forest ------------------------------------------------------


def _depth(group: _LockGroup) -> int:
    steps = 0
    while group.parent is not None:
        group = group.parent
        steps += 1
    return steps


def test_merging_by_weight_keeps_every_chain_short() -> None:
    groups = [_LockGroup() for _ in range(1024)]
    while len(groups) > 1:
        groups = [left.merge(right) for left, right in zip(groups[::2], groups[1::2], strict=True)]
    assert groups[0].weight == 1024
    # Linking one group at a time keeps the root at depth one.
    root = _LockGroup()
    members = [_LockGroup() for _ in range(500)]
    for member in members:
        root = root.merge(member)
    assert max(_depth(member) for member in members) == 1


def _chain(length: int) -> list[_LockGroup]:
    groups = [_LockGroup() for _ in range(length)]
    for lower, upper in itertools.pairwise(groups):
        lower.parent = upper
    return groups


def test_root_shortens_the_path_it_walks() -> None:
    groups = _chain(1025)
    top = groups[-1]
    assert _depth(groups[0]) == 1024
    assert groups[0].root() is top
    first = _depth(groups[0])
    assert first <= 513
    assert groups[0].root() is top
    assert _depth(groups[0]) < first
    assert all(group.root() is top for group in groups)


def test_concurrent_finds_agree_on_the_root() -> None:
    groups = _chain(2000)
    top = groups[-1]
    barrier = threading.Barrier(8)
    bad: list[int] = []

    def worker(offset: int) -> Callable[[], None]:
        def run() -> None:
            barrier.wait(timeout=WAIT)
            for group in groups[offset::8]:
                if group.root() is not top:
                    bad.append(offset)
            for group in reversed(groups[offset::8]):
                if group.root() is not top:
                    bad.append(offset)

        return run

    threads = [threading.Thread(target=worker(i), daemon=True) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=WAIT)
    assert not any(thread.is_alive() for thread in threads)
    assert bad == []
    assert all(group.root() is top for group in groups)


def test_a_dead_group_is_dropped_once_the_node_reads_its_lock() -> None:
    root = _heavy_tree()
    other = TrackedDict()
    dead = other._tracking_group
    root["x"] = other
    assert dead.parent is not None
    survivor = root._tracking_tree_lock
    assert other._tracking_tree_lock is survivor
    assert other._tracking_group is survivor


def test_the_lock_property_is_missing_before_initialisation() -> None:
    bare = TrackedDict.__new__(TrackedDict)
    assert getattr(bare, "_tracking_tree_lock", None) is None


def test_the_lock_setter_replaces_the_lock_of_the_root_group() -> None:
    root = _heavy_tree()
    child = root["a"]
    lock = threading.RLock()
    child._tracking_tree_lock = lock
    assert root._tracking_tree_lock.lock is lock
    assert root._tracking_tree_lock is child._tracking_tree_lock


# --- unlinking never changes groups -------------------------------------------


def _count_merges(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    merges: list[int] = []
    original = _LockGroup.merge

    def _spy(self: _LockGroup, other: _LockGroup) -> _LockGroup:
        merges.append(1)
        return original(self, other)

    monkeypatch.setattr(_LockGroup, "merge", _spy)
    return merges


class _Declared(TrackedAttr):
    """TrackedAttr whose attribute is declared in ``tracking_fields``."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("data",)
    data: Any

    def __init__(self) -> None:
        self.data = {"g": {"h": 1}}
        super().__init__(tracking_auto_convert=True)


class _Added(TrackedAttr):
    """TrackedAttr whose attribute is added with ``tracking_add_attribute_to_monitor``."""

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)
        self.data: Any = {"g": {"h": 1}}
        self.tracking_add_attribute_to_monitor("data")


def _dict_with_child() -> tuple[TrackBase, TrackBase]:
    root = TrackedDict({"k": {"g": {"h": 1}}}, tracking_auto_convert=True)
    return root, root["k"]


def _list_with_child() -> tuple[TrackBase, TrackBase]:
    root = TrackedList([{"g": {"h": 1}}], tracking_auto_convert=True)
    return root, root[0]


def _declared_with_child() -> tuple[TrackBase, TrackBase]:
    root = _Declared()
    return root, root.data


def _added_with_child() -> tuple[TrackBase, TrackBase]:
    root = _Added()
    return root, root.data


_REMOVALS: list[tuple[str, Callable[[], tuple[TrackBase, TrackBase]], Callable[[Any], None]]] = [
    ("dict-pop", _dict_with_child, lambda r: r.pop("k")),
    ("dict-del", _dict_with_child, lambda r: r.__delitem__("k")),
    ("dict-overwrite", _dict_with_child, lambda r: r.__setitem__("k", 5)),
    ("dict-clear", _dict_with_child, lambda r: r.clear()),
    ("dict-popitem", _dict_with_child, lambda r: r.popitem()),
    ("list-pop", _list_with_child, lambda r: r.pop(0)),
    ("list-slice", _list_with_child, lambda r: r.__setitem__(slice(0, 1), [7])),
    ("list-clear", _list_with_child, lambda r: r.clear()),
    ("declared-reassign", _declared_with_child, lambda r: setattr(r, "data", 1)),
    ("declared-delete", _declared_with_child, lambda r: delattr(r, "data")),
    ("added-reassign", _added_with_child, lambda r: setattr(r, "data", 1)),
    ("added-delete", _added_with_child, lambda r: delattr(r, "data")),
]


@pytest.mark.parametrize(("make", "remove"), [pytest.param(m, r, id=i) for i, m, r in _REMOVALS])
def test_every_removal_path_keeps_the_lock(
    make: Callable[[], tuple[TrackBase, TrackBase]],
    remove: Callable[[Any], None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, child = make()
    group = root._tracking_tree_lock
    merges = _count_merges(monkeypatch)
    remove(root)
    assert child._tracking_uuid not in root._tracking_child_tracked_items
    assert child._tracking_tree_lock is group
    assert root._tracking_tree_lock is group
    assert merges == []


def test_relinking_a_removed_child_needs_no_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    root = TrackedDict({"k": {"g": 1}}, tracking_auto_convert=True)
    child = root["k"]
    root.pop("k")
    merges = _count_merges(monkeypatch)
    root["again"] = child
    assert merges == []
    assert child._tracking_uuid in root._tracking_child_tracked_items
    assert child._tracking_tree_lock is root._tracking_tree_lock


def test_a_removed_child_keeps_serialising_with_its_former_tree() -> None:
    root = TrackedDict({"k": {}}, tracking_auto_convert=True)
    child = root["k"]
    root.pop("k")
    with root._tracking_tree_lock:
        assert _free_elsewhere(child._tracking_tree_lock) is False


# --- an observer storing a node into another tree --------------------------------


def _store_in_dict(node: TrackBase) -> TrackBase:
    target = TrackedDict()
    target["x"] = node
    return target


def _observe_and_store(
    source: TrackBase, target: TrackBase, node: TrackBase, write: Callable[[Any, Any], None]
) -> None:
    """Make ``source`` call ``write(target, node)`` from its observer on a change at ``go``."""

    def _cross(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "go" and entry.tracked_item_uuid == source._tracking_uuid:
            write(target, node)

    source.tracking_add_observer(_cross)


_TARGETS: list[tuple[str, Callable[[], TrackBase], Callable[[Any, Any], None]]] = [
    ("dict", TrackedDict, lambda t, n: t.__setitem__("x", n)),
    ("list", TrackedList, lambda t, n: t.append(n)),
    ("declared", _Declared, lambda t, n: setattr(t, "data", n)),
    ("added", _Added, lambda t, n: setattr(t, "data", n)),
]


@pytest.mark.parametrize(("make", "write"), [pytest.param(m, w, id=i) for i, m, w in _TARGETS])
def test_an_observer_storing_a_node_into_another_tree_merges_both_locks(
    make: Callable[[], TrackBase], write: Callable[[Any, Any], None]
) -> None:
    source = TrackedDict({"n": {"deep": {}}}, tracking_auto_convert=True)
    node = source["n"]
    target = make()
    seen: list[tuple[bool, bool]] = []
    source_group = source._tracking_tree_lock
    target_group = target._tracking_tree_lock
    assert source_group is not target_group

    def _spy(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "go":
            seen.append((_lock_owned(source_group), _lock_owned(target_group)))

    source.tracking_add_observer(_spy)
    _observe_and_store(source, target, node, write)
    source["go"] = 1

    assert seen == [(True, False)]
    assert node._tracking_uuid in target._tracking_child_tracked_items
    assert target._tracking_tree_lock is source._tracking_tree_lock
    assert node["deep"]._tracking_tree_lock is target._tracking_tree_lock
    group = source._tracking_tree_lock
    assert _state(group) == (None, 0, None)
    assert _free_elsewhere(group)
    assert _state(source_group) == (None, 0, None)
    assert _state(target_group) == (None, 0, None)


# --- the lock step never walks the subtree ---------------------------------------


class _Counted(TrackedDict):
    """A TrackedDict that counts reads of the two things a subtree walk would need."""

    reads: ClassVar[dict[str, int]] = {"group": 0, "children": 0}
    watching: ClassVar[bool] = False

    def __getattribute__(self, name: str) -> Any:  # noqa: ANN401  # mirrors object.__getattribute__
        if _Counted.watching and self.__dict__.get("_watched"):
            if name == "_tracking_group":
                _Counted.reads["group"] += 1
            elif name == "_tracking_child_tracked_items":
                _Counted.reads["children"] += 1
        return super().__getattribute__(name)


def _watched_tree() -> tuple[TrackedDict, TrackedDict, list[TrackedDict]]:
    root = TrackedDict(tracking_auto_convert=True)
    root["s"] = {"a": {"b": {"c": 1}}, "d": {"e": 1}}
    sub = root["s"]
    descendants: list[TrackedDict] = []
    stack = [sub]
    while stack:
        node = stack.pop()
        for entry in node._tracking_child_tracked_items.values():
            child = entry["item"]
            assert isinstance(child, TrackedDict)
            # Swap the class so reads of the two attributes are counted.
            child.__class__ = _Counted
            descendants.append(child)
            stack.append(child)
    assert len(descendants) == 3
    return root, sub, descendants


def test_the_lock_merge_and_the_unlink_step_do_not_read_descendants() -> None:
    root, sub, descendants = _watched_tree()
    other = TrackedDict()
    for node in descendants:
        node.__dict__["_watched"] = True
    _Counted.reads.update(group=0, children=0)
    _Counted.watching = True
    try:
        held = root._tracking_acquire_for_link(other)
        for group in reversed(held):
            group.release()
        root._tracking_remove_child_tracked_item(sub)
    finally:
        _Counted.watching = False
    assert _Counted.reads == {"group": 0, "children": 0}
    assert other._tracking_tree_lock is root._tracking_tree_lock
    assert sub._tracking_tree_lock is root._tracking_tree_lock


# --- copies get their own group -----------------------------------------------


def _copy(node: Any) -> Any:  # noqa: ANN401  # any tracked container
    return copy.copy(node)


def _deepcopy(node: Any) -> Any:  # noqa: ANN401  # any tracked container
    return copy.deepcopy(node)


def _pickle(node: Any) -> Any:  # noqa: ANN401  # any tracked container
    return pickle.loads(pickle.dumps(node))  # round trip of a test object


@pytest.mark.parametrize(
    "duplicate", [_copy, _deepcopy, _pickle], ids=["copy", "deepcopy", "pickle"]
)
def test_a_copy_gets_its_own_group(duplicate: Callable[[Any], Any]) -> None:
    root = TrackedDict({"k": {"g": {}}}, tracking_auto_convert=True)
    clone = duplicate(root)
    assert clone._tracking_tree_lock is not root._tracking_tree_lock
    if duplicate is not _copy:
        # A shallow copy holds the original's child, which keeps the original's group.
        assert clone["k"]._tracking_tree_lock is clone._tracking_tree_lock
    clone["new"] = 1
    assert _state(root._tracking_tree_lock) == (None, 0, None)


@pytest.mark.parametrize(
    "duplicate", [_copy, _deepcopy, _pickle], ids=["copy", "deepcopy", "pickle"]
)
def test_a_copy_of_an_unlinked_child_gets_its_own_group(duplicate: Callable[[Any], Any]) -> None:
    root = TrackedDict({"k": {"g": {}}}, tracking_auto_convert=True)
    child = root["k"]
    root.pop("k")
    clone = duplicate(child)
    assert child._tracking_tree_lock is root._tracking_tree_lock
    assert clone._tracking_tree_lock is not child._tracking_tree_lock
    assert clone._tracking_tree_lock is not root._tracking_tree_lock
