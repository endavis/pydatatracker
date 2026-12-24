"""Tests for the tree-wide ``RLock`` that serialises mutation of a tracked tree."""

import copy
import pickle
import sys
import threading
from collections import Counter, deque
from collections.abc import Callable, Iterable, Iterator
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase, _lock_owned
from pydatatracker.utils.changelog import ChangeLogEntry

THREADS = 6
ROUNDS = 1500


@pytest.fixture(autouse=True)
def _fast_thread_switching() -> Iterator[None]:
    """Switch threads very often so unsynchronised code races reliably."""
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        yield
    finally:
        sys.setswitchinterval(old)


def _run_threads(targets: list[Callable[[], None]]) -> list[BaseException]:
    """Start every target behind a barrier and return the exceptions they raised."""
    barrier = threading.Barrier(len(targets))
    errors: list[BaseException] = []

    def _wrap(target: Callable[[], None]) -> Callable[[], None]:
        def _runner() -> None:
            try:
                barrier.wait(timeout=30)
                target()
            except BaseException as exc:
                errors.append(exc)

        return _runner

    threads = [threading.Thread(target=_wrap(t)) for t in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=120)
        assert not thread.is_alive()
    return errors


def _counts(tracked: TrackedDict | TrackedList) -> Counter[tuple[object, object]]:
    return Counter(
        (entry.extra.get("action"), entry.extra.get("method"))
        for entry in tracked.tracking_changes()
    )


def _lock_free_elsewhere(lock: threading.RLock) -> bool:
    """Return True if another thread can acquire ``lock`` without blocking."""
    result: list[bool] = []

    def _try() -> None:
        got = lock.acquire(blocking=False)
        result.append(got)
        if got:
            lock.release()

    thread = threading.Thread(target=_try)
    thread.start()
    thread.join()
    return result[0]


class Holder(TrackedAttr):
    """TrackedAttr with monitored attributes ``a`` and ``child``."""

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)
        self.a = 1
        self.child: Any = {"x": {"y": 1}}
        self.tracking_add_attribute_to_monitor("a")
        self.tracking_add_attribute_to_monitor("child")


# --- stress -----------------------------------------------------------------


def test_dict_concurrent_mutation_records_every_change_exactly() -> None:
    d = TrackedDict()

    def work(tid: int) -> Callable[[], None]:
        def _run() -> None:
            for i in range(ROUNDS):
                d[f"t{tid}"] = i
                d.pop(f"t{tid}")

        return _run

    errors = _run_threads([work(t) for t in range(THREADS)])

    assert errors == []
    assert dict(d) == {}
    assert len(d.tracking_changes()) == 1 + THREADS * ROUNDS * 2
    assert _counts(d) == {
        ("init", None): 1,
        ("add", "__setitem__"): THREADS * ROUNDS,
        ("update", "pop"): THREADS * ROUNDS,
    }


def test_list_concurrent_mutation_records_every_change_exactly() -> None:
    lst = TrackedList()

    def work(tid: int) -> Callable[[], None]:
        def _run() -> None:
            for i in range(ROUNDS):
                value = tid * ROUNDS + i
                lst.append(value)
                lst.remove(value)

        return _run

    errors = _run_threads([work(t) for t in range(THREADS)])

    assert errors == []
    assert list(lst) == []
    counts = _counts(lst)
    assert counts[("init", None)] == 1
    assert counts[("add", "append")] == THREADS * ROUNDS
    assert counts[("remove", "remove")] == THREADS * ROUNDS
    assert sum(counts.values()) == 1 + THREADS * ROUNDS * 2


def test_attr_concurrent_assignment_records_every_change_exactly() -> None:
    class Shared(TrackedAttr):
        def __init__(self) -> None:
            super().__init__(tracking_auto_convert=True)
            self.v: Any = 0
            self.tracking_add_attribute_to_monitor("v")

    obj = Shared()
    before = len(obj.tracking_changes())

    def work(tid: int) -> Callable[[], None]:
        def _run() -> None:
            for i in range(ROUNDS):
                # Alternating a converted dict and a scalar links and unlinks a child.
                # Values are unique per thread: two threads assigning an equal
                # value back to back is correctly not recorded as a change.
                obj.v = {"t": tid, "i": i} if i % 2 == 0 else tid * ROUNDS + i

        return _run

    errors = _run_threads([work(t) for t in range(THREADS)])

    assert errors == []
    after = obj.tracking_changes()[before:]
    own = [e for e in after if e.extra.get("location") == "v"]
    assert len(own) == THREADS * ROUNDS
    assert {e.extra["action"] for e in own} == {"update"}
    # Only the last assigned value may still be linked.
    assert len(obj._tracking_child_tracked_items) <= 1


def test_parent_child_forwarding_is_exact_under_concurrency() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = {}
    child = root["c"]
    assert isinstance(child, TrackedDict)
    root_before = len(root.tracking_changes())
    child_before = len(child.tracking_changes())
    per_group = THREADS // 2

    def child_work(tid: int) -> Callable[[], None]:
        def _run() -> None:
            for i in range(ROUNDS):
                child[f"k{tid}"] = i
                child.pop(f"k{tid}")

        return _run

    def root_work(tid: int) -> Callable[[], None]:
        def _run() -> None:
            for i in range(ROUNDS):
                root[f"r{tid}"] = i
                root.pop(f"r{tid}")

        return _run

    errors = _run_threads(
        [child_work(t) for t in range(per_group)] + [root_work(t) for t in range(per_group)]
    )

    assert errors == []
    child_changes = child.tracking_changes()[child_before:]
    assert len(child_changes) == per_group * ROUNDS * 2
    root_changes = root.tracking_changes()[root_before:]
    forwarded = [e for e in root_changes if e.extra["location"].startswith("c:")]
    own = [e for e in root_changes if not e.extra["location"].startswith("c:")]
    assert len(root_changes) == per_group * ROUNDS * 2 * 2
    assert len(own) == per_group * ROUNDS * 2
    assert Counter(e.extra["action"] for e in forwarded) == {
        "add": per_group * ROUNDS,
        "update": per_group * ROUNDS,
    }
    assert Counter(e.extra["action"] for e in own) == {
        "add": per_group * ROUNDS,
        "update": per_group * ROUNDS,
    }


# --- lock adoption ----------------------------------------------------------


def test_auto_converted_descendants_share_the_root_lock() -> None:
    root = TrackedDict({"a": {"b": {"c": 1}}, "l": [{"d": 1}]}, tracking_auto_convert=True)
    lock = root._tracking_tree_lock
    assert root["a"]._tracking_tree_lock is lock
    assert root["a"]["b"]._tracking_tree_lock is lock
    assert root["l"]._tracking_tree_lock is lock
    assert root["l"][0]._tracking_tree_lock is lock


def test_list_element_shares_the_list_lock() -> None:
    lst = TrackedList(tracking_auto_convert=True)
    lst.append({"k": 1})
    assert lst[0]._tracking_tree_lock is lst._tracking_tree_lock


def test_tracking_parent_child_adopts_lock_including_grandchild() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    child = TrackedDict(
        {"g": {"h": 1}},
        tracking_auto_convert=True,
        tracking_parent=root,
        tracking_location="child",
    )
    assert child._tracking_tree_lock is root._tracking_tree_lock
    assert child["g"]._tracking_tree_lock is root._tracking_tree_lock


def test_attr_monitored_dict_shares_owner_lock() -> None:
    holder = Holder()
    assert holder.child._tracking_tree_lock is holder._tracking_tree_lock
    assert holder.child["x"]._tracking_tree_lock is holder._tracking_tree_lock


def test_separate_trees_have_separate_locks() -> None:
    assert TrackedDict()._tracking_tree_lock is not TrackedDict()._tracking_tree_lock


# --- fresh lock on unlink ---------------------------------------------------


def _assert_detached(root: TrackedDict | TrackedList, child: TrackedDict) -> None:
    assert child._tracking_tree_lock is not root._tracking_tree_lock
    assert child["g"]._tracking_tree_lock is child._tracking_tree_lock


def _dict_root() -> tuple[TrackedDict, Any]:
    root = TrackedDict({"k": {"g": {"h": 1}}, "other": {"x": 1}}, tracking_auto_convert=True)
    child = root["k"]
    assert child["g"]._tracking_tree_lock is root._tracking_tree_lock
    return root, child


def test_dict_pop_unlinks_with_fresh_lock() -> None:
    root, child = _dict_root()
    root.pop("k")
    _assert_detached(root, child)


def test_dict_del_unlinks_with_fresh_lock() -> None:
    root, child = _dict_root()
    del root["k"]
    _assert_detached(root, child)


def test_dict_overwrite_unlinks_with_fresh_lock() -> None:
    root, child = _dict_root()
    root["k"] = 5
    _assert_detached(root, child)


def test_dict_clear_unlinks_with_fresh_lock() -> None:
    root, child = _dict_root()
    root.clear()
    _assert_detached(root, child)


def test_dict_popitem_unlinks_with_fresh_lock() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["k"] = {"g": {"h": 1}}
    child = root["k"]
    root.popitem()
    _assert_detached(root, child)


def _list_root() -> tuple[TrackedList, Any]:
    root = TrackedList([{"g": {"h": 1}}, 2], tracking_auto_convert=True)
    child = root[0]
    assert child["g"]._tracking_tree_lock is root._tracking_tree_lock
    return root, child


def test_list_pop_unlinks_with_fresh_lock() -> None:
    root, child = _list_root()
    root.pop(0)
    _assert_detached(root, child)


def test_list_remove_unlinks_with_fresh_lock() -> None:
    root, child = _list_root()
    root.remove(child)
    _assert_detached(root, child)


def test_list_slice_assignment_unlinks_with_fresh_lock() -> None:
    root, child = _list_root()
    root[0:1] = [7]
    _assert_detached(root, child)


def test_list_clear_unlinks_with_fresh_lock() -> None:
    root, child = _list_root()
    root.clear()
    _assert_detached(root, child)


def test_attr_reassignment_unlinks_with_fresh_lock() -> None:
    holder = Holder()
    child = holder.child
    holder.child = {"g": 1}
    assert child._tracking_tree_lock is not holder._tracking_tree_lock
    assert child["x"]._tracking_tree_lock is child._tracking_tree_lock


def test_attr_delete_unlinks_with_fresh_lock() -> None:
    holder = Holder()
    child = holder.child
    del holder.child
    assert child._tracking_tree_lock is not holder._tracking_tree_lock
    assert child["x"]._tracking_tree_lock is child._tracking_tree_lock


def test_child_still_held_under_another_key_keeps_the_root_lock() -> None:
    root = TrackedList(tracking_auto_convert=True)
    root.append({"g": 1})
    child = root[0]
    root.append(child)
    root.pop(0)
    assert child._tracking_tree_lock is root._tracking_tree_lock


def test_rolled_back_children_get_their_own_lock() -> None:
    created: list[Any] = []

    class Failing(TrackedDict):
        def _tracking_convert_item(self, value: object, location: object = "") -> object:
            if value == "boom":
                raise ValueError("boom")
            converted = super()._tracking_convert_item(value, location)
            created.append(converted)
            return converted

    root = Failing(tracking_auto_convert=True)
    with pytest.raises(ValueError, match="boom"):
        root.update({"a": {"x": {"y": 1}}, "b": "boom"})

    assert dict(root) == {}
    assert root._tracking_child_tracked_items == {}
    assert created
    assert created[0]._tracking_tree_lock is not root._tracking_tree_lock
    assert created[0]["x"]._tracking_tree_lock is created[0]._tracking_tree_lock


# --- lock release and observers ---------------------------------------------


def test_lock_released_after_locked_container_error() -> None:
    d = TrackedDict()
    d.lock()
    with pytest.raises(RuntimeError):
        d["a"] = 1
    assert _lock_free_elsewhere(d._tracking_tree_lock)


def test_lock_released_after_observer_error() -> None:
    d = TrackedDict()

    def boom(_entry: ChangeLogEntry) -> None:
        raise ValueError("boom")

    d.tracking_add_observer(boom)
    with pytest.raises(ValueError, match="boom"):
        d["a"] = 1
    assert _lock_free_elsewhere(d._tracking_tree_lock)


def test_lock_released_after_mutator_error() -> None:
    d = TrackedDict()
    with pytest.raises(TypeError):
        d[[]] = 1
    assert _lock_free_elsewhere(d._tracking_tree_lock)


def test_lock_released_after_attr_locked_error() -> None:
    holder = Holder()
    holder.lock("a")
    with pytest.raises(RuntimeError):
        holder.a = 2
    assert _lock_free_elsewhere(holder._tracking_tree_lock)


def test_observers_run_with_the_tree_lock_held() -> None:
    d = TrackedDict()
    held: list[bool] = []

    def observer(_entry: ChangeLogEntry) -> None:
        held.append(not _lock_free_elsewhere(d._tracking_tree_lock))

    d.tracking_add_observer(observer)
    d["a"] = 1
    assert held == [True]
    assert _lock_free_elsewhere(d._tracking_tree_lock)


# --- copy and pickle --------------------------------------------------------


class _PlainAttr(TrackedAttr):
    """Module-level so pickle can find it."""

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=False)
        self.a = 1
        self.tracking_add_attribute_to_monitor("a")


@pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy])
def test_copy_of_flat_dict_gets_its_own_working_lock(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedDict({"a": 1})
    clone = duplicate(original)
    assert clone._tracking_tree_lock is not original._tracking_tree_lock
    assert _lock_free_elsewhere(clone._tracking_tree_lock)
    clone["a"] = 9
    assert original["a"] == 1


@pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy])
def test_copy_of_flat_list_gets_its_own_working_lock(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedList([1, 2])
    clone = duplicate(original)
    assert clone._tracking_tree_lock is not original._tracking_tree_lock
    assert _lock_free_elsewhere(clone._tracking_tree_lock)
    clone[0] = 9
    assert original[0] == 1


@pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy])
def test_copy_of_attr_gets_its_own_working_lock(duplicate: Callable[[Any], Any]) -> None:
    original = _PlainAttr()
    clone = duplicate(original)
    assert clone._tracking_tree_lock is not original._tracking_tree_lock
    clone.a = 5
    assert clone.a == 5
    assert original.a == 1


def test_attr_pickle_round_trip_restores_a_working_lock() -> None:
    restored = pickle.loads(pickle.dumps(_PlainAttr()))
    assert _lock_free_elsewhere(restored._tracking_tree_lock)
    restored.a = 2
    assert restored.a == 2


# --- linking a pre-built container merges tree locks (#67) --------------------


def _run_daemon_threads(
    targets: list[Callable[[], None]], timeout: float = 30
) -> list[BaseException]:
    """Run targets in daemon threads; a thread still alive after ``timeout`` is a deadlock."""
    errors: list[BaseException] = []

    def _wrap(target: Callable[[], None]) -> Callable[[], None]:
        def _runner() -> None:
            try:
                target()
            except BaseException as exc:
                errors.append(exc)

        return _runner

    threads = [threading.Thread(target=_wrap(t), daemon=True) for t in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=timeout)
    stuck = [thread for thread in threads if thread.is_alive()]
    assert not stuck, f"{len(stuck)} thread(s) still running after {timeout}s: deadlock"
    return errors


def _nodes(root: TrackBase) -> list[TrackBase]:
    """Return ``root`` and every node under it."""
    found: dict[int, TrackBase] = {}
    stack = [root]
    while stack:
        node = stack.pop()
        if id(node) in found:
            continue
        found[id(node)] = node
        stack.extend(entry["item"] for entry in node._tracking_child_tracked_items.values())
    return list(found.values())


def test_rlock_has_is_owned() -> None:
    lock = threading.RLock()
    assert hasattr(lock, "_is_owned")
    assert lock._is_owned() is False
    with lock:
        assert lock._is_owned() is True


def test_linking_merges_both_trees_onto_one_lock() -> None:
    a = TrackedDict({"m": {"deep": {}}}, tracking_auto_convert=True)
    b = TrackedDict({"n": {"deep": {}}}, tracking_auto_convert=True)
    assert a._tracking_tree_lock is not b._tracking_tree_lock
    a["b"] = b
    nodes = _nodes(a)
    assert len(nodes) == 6
    assert all(node._tracking_tree_lock is a._tracking_tree_lock for node in nodes)


def test_unlinking_one_of_two_parents_keeps_the_lock() -> None:
    a, b, c = TrackedDict(), TrackedDict(), TrackedDict({"x": {}}, tracking_auto_convert=True)
    a["c"] = c
    b["c"] = c
    lock = a._tracking_tree_lock
    del a["c"]
    assert c._tracking_tree_lock is lock
    assert c["x"]._tracking_tree_lock is lock


def test_unlinking_last_parent_gives_fresh_lock_and_does_not_split_parents() -> None:
    a, b = TrackedDict(), TrackedDict()
    c = TrackedDict({"x": {}}, tracking_auto_convert=True)
    a["c"] = c
    b["k"] = a
    shared = a._tracking_tree_lock
    assert b._tracking_tree_lock is shared
    del a["c"]
    assert a._tracking_tree_lock is shared
    assert b._tracking_tree_lock is shared
    fresh = c._tracking_tree_lock
    assert fresh is not shared
    assert c["x"]._tracking_tree_lock is fresh


def test_unlinking_middle_node_keeps_lock_when_grandchild_is_still_held() -> None:
    root = TrackedDict()
    mid = TrackedDict()
    grand = TrackedDict({"v": 0})
    root["g"] = grand
    root["m"] = mid
    mid["g"] = grand
    lock = root._tracking_tree_lock
    del root["m"]
    assert mid._tracking_tree_lock is lock
    assert grand._tracking_tree_lock is lock


def _watch_owned(node: TrackBase, bad: list[str]) -> None:
    """Observe ``node`` and record any change delivered without the node's lock held."""

    def _observer(entry: ChangeLogEntry) -> None:
        if not _lock_owned(node._tracking_tree_lock):
            bad.append(str(entry.extra.get("location")))

    node.tracking_add_observer(_observer)


def test_shared_child_stress_is_exact_and_always_under_its_lock() -> None:
    a, b, c = TrackedDict(), TrackedDict(), TrackedDict()
    a["c"] = c
    b["c"] = c
    bad: list[str] = []
    for node in (a, b, c):
        _watch_owned(node, bad)
    before = {id(node): len(node.tracking_changes()) for node in (a, b, c)}
    rounds = 300

    def work(node: TrackedDict, prefix: str, tid: int) -> Callable[[], None]:
        def _run() -> None:
            for i in range(rounds):
                node[f"{prefix}{tid}"] = i
                node.pop(f"{prefix}{tid}")

        return _run

    targets = [
        work(node, name, tid) for tid in range(2) for node, name in ((a, "a"), (b, "b"), (c, "c"))
    ]
    assert _run_daemon_threads(targets, timeout=60) == []

    assert bad == []
    per_node = 2 * rounds * 2
    c_entries = c.tracking_changes()[before[id(c)] :]
    assert len(c_entries) == per_node
    for node in (a, b):
        entries = node.tracking_changes()[before[id(node)] :]
        forwarded = [e for e in entries if str(e.extra["location"]).startswith(("c:", "c|"))]
        assert len(forwarded) == per_node
        assert len(entries) == 2 * per_node


class _Keyed:
    """A mapping-like object: ``keys()`` and ``__getitem__`` only."""

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def keys(self) -> Iterable[str]:
        return self._data.keys()

    def __getitem__(self, key: str) -> object:
        return self._data[key]


def _gen_pairs(tracked: TrackBase) -> Iterator[tuple[str, TrackBase]]:
    yield ("x", tracked)


def _gen_items(tracked: TrackBase) -> Iterator[TrackBase]:
    yield tracked


# Each shape: the owner it mutates and how it passes ``tracked`` in. The tracked value is
# hashable (a TrackedAttr), so sets and dict views can hold it.
_DICT_SHAPES: dict[str, Callable[[TrackedDict, TrackBase], object]] = {
    "setitem": lambda o, t: o.__setitem__("x", t),
    "setdefault": lambda o, t: o.setdefault("x", t),
    "update_mapping": lambda o, t: o.update({"x": t}),
    "update_keys_object": lambda o, t: o.update(_Keyed({"x": t})),
    "update_pair_list": lambda o, t: o.update([("x", t)]),
    "update_pair_tuple": lambda o, t: o.update((("x", t),)),
    "update_generator": lambda o, t: o.update(_gen_pairs(t)),
    "update_items_view": lambda o, t: o.update({"x": t}.items()),
    "update_kwargs": lambda o, t: o.update(x=t),
    "ior_mapping": lambda o, t: o.__ior__({"x": t}),
    "ior_pair_list": lambda o, t: o.__ior__([("x", t)]),
    "ior_generator": lambda o, t: o.__ior__(_gen_pairs(t)),
}
_LIST_SHAPES: dict[str, Callable[[TrackedList, TrackBase], object]] = {
    "append": lambda o, t: o.append(t),
    "insert": lambda o, t: o.insert(0, t),
    "setitem": lambda o, t: o.__setitem__(0, t),
    "extend_list": lambda o, t: o.extend([t]),
    "extend_tuple": lambda o, t: o.extend((t,)),
    "extend_deque": lambda o, t: o.extend(deque([t])),
    "extend_set": lambda o, t: o.extend({t}),
    "extend_dict_values": lambda o, t: o.extend({"x": t}.values()),
    "extend_generator": lambda o, t: o.extend(_gen_items(t)),
    "iadd_list": lambda o, t: o.__iadd__([t]),
    "iadd_deque": lambda o, t: o.__iadd__(deque([t])),
    "iadd_set": lambda o, t: o.__iadd__({t}),
    "iadd_generator": lambda o, t: o.__iadd__(_gen_items(t)),
    "slice_list": lambda o, t: o.__setitem__(slice(0, 0), [t]),
    "slice_tuple": lambda o, t: o.__setitem__(slice(0, 0), (t,)),
    "slice_deque": lambda o, t: o.__setitem__(slice(0, 0), deque([t])),
    "slice_set": lambda o, t: o.__setitem__(slice(0, 0), {t}),
    "slice_dict_values": lambda o, t: o.__setitem__(slice(0, 0), {"x": t}.values()),
    "slice_generator": lambda o, t: o.__setitem__(slice(0, 0), _gen_items(t)),
}
_SHAPES: list[tuple[str, str]] = [("dict", n) for n in _DICT_SHAPES] + [
    ("list", n) for n in _LIST_SHAPES
]


def _owner_with_child(kind: str, child: TrackBase) -> TrackedDict | TrackedList:
    if kind == "dict":
        owned_dict = TrackedDict()
        owned_dict["c"] = child
        return owned_dict
    owned_list = TrackedList()
    owned_list.append(child)
    return owned_list


def _apply(kind: str, name: str, owner: TrackedDict | TrackedList, tracked: TrackBase) -> None:
    if isinstance(owner, TrackedDict):
        _DICT_SHAPES[name](owner, tracked)
    else:
        _LIST_SHAPES[name](owner, tracked)


@pytest.mark.parametrize(("kind", "name"), _SHAPES, ids=[f"{k}-{n}" for k, n in _SHAPES])
def test_cross_link_race_does_not_deadlock_and_merges_all(kind: str, name: str) -> None:
    attempts = 40
    for _ in range(attempts):
        ca, cb = TrackedAttr(), TrackedAttr()
        left = _owner_with_child(kind, ca)
        right = _owner_with_child(kind, cb)
        barrier = threading.Barrier(2, timeout=20)

        def one(
            left: TrackedDict | TrackedList = left,
            cb: TrackedAttr = cb,
            barrier: threading.Barrier = barrier,
        ) -> None:
            barrier.wait()
            _apply(kind, name, left, cb)

        def two(
            right: TrackedDict | TrackedList = right,
            ca: TrackedAttr = ca,
            barrier: threading.Barrier = barrier,
        ) -> None:
            barrier.wait()
            _apply(kind, name, right, ca)

        assert _run_daemon_threads([one, two], timeout=20) == []
        locks = {id(node._tracking_tree_lock) for node in (left, right, ca, cb)}
        assert len(locks) == 1


def test_cross_link_race_with_auto_converted_nested_values() -> None:
    for _ in range(40):
        left = TrackedDict({"a": {}}, tracking_auto_convert=True)
        right = TrackedDict({"b": {}}, tracking_auto_convert=True)
        barrier = threading.Barrier(2, timeout=20)

        def one(
            left: TrackedDict = left,
            right: TrackedDict = right,
            barrier: threading.Barrier = barrier,
        ) -> None:
            barrier.wait()
            left.update([("x", [right["b"]])])

        def two(
            left: TrackedDict = left,
            right: TrackedDict = right,
            barrier: threading.Barrier = barrier,
        ) -> None:
            barrier.wait()
            right.update({"y": {"z": left["a"]}})

        assert _run_daemon_threads([one, two], timeout=20) == []
        assert left._tracking_tree_lock is right._tracking_tree_lock


def _record_link_merges(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record every link that must merge two tree locks while the caller holds one."""
    violations: list[str] = []
    original = TrackBase._tracking_acquire_for_link

    def _spy(self: TrackBase, child: TrackBase) -> list[Any]:
        parent_lock, child_lock = self._tracking_tree_lock, child._tracking_tree_lock
        if parent_lock is not child_lock and (_lock_owned(parent_lock) or _lock_owned(child_lock)):
            violations.append(f"{type(self).__name__} waits for a second tree lock")
        return original(self, child)

    monkeypatch.setattr(TrackBase, "_tracking_acquire_for_link", _spy)
    return violations


@pytest.mark.parametrize(("kind", "name"), _SHAPES, ids=[f"{k}-{n}" for k, n in _SHAPES])
def test_no_second_tree_lock_is_waited_for_while_one_is_held(
    kind: str, name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    child = TrackedAttr()
    foreign = _owner_with_child(kind, child)
    owner = _owner_with_child(kind, TrackedAttr())
    violations = _record_link_merges(monkeypatch)
    _apply(kind, name, owner, child)
    assert violations == []
    assert owner._tracking_tree_lock is foreign._tracking_tree_lock


def test_a_value_made_by_a_conversion_hook_still_merges_inside_the_mutation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    other = TrackedDict()

    class Hooked(TrackedDict):
        def _tracking_convert_item(self, value: object, location: object = "") -> TrackedDict:
            return other

    owner = Hooked()
    violations = _record_link_merges(monkeypatch)
    owner["x"] = 1
    assert len(violations) == 1


@pytest.mark.parametrize(
    "call",
    [
        lambda d, g: d.update(g),
        lambda d, g: d.__ior__(g),
    ],
    ids=["update", "ior"],
)
def test_locked_dict_does_not_consume_the_iterable(call: Callable[[Any, Any], None]) -> None:
    d = TrackedDict()
    d.lock()
    consumed: list[int] = []

    def gen() -> Iterator[tuple[str, int]]:
        consumed.append(1)
        yield ("a", 1)

    with pytest.raises(RuntimeError, match="locked"):
        call(d, gen())
    assert consumed == []
    assert dict(d) == {}


@pytest.mark.parametrize(
    "call",
    [
        lambda li, g: li.extend(g),
        lambda li, g: li.__iadd__(g),
        lambda li, g: li.__setitem__(slice(0, 0), g),
    ],
    ids=["extend", "iadd", "slice"],
)
def test_locked_list_does_not_consume_the_iterable(call: Callable[[Any, Any], None]) -> None:
    li = TrackedList()
    li.lock()
    consumed: list[int] = []

    def gen() -> Iterator[int]:
        consumed.append(1)
        yield 1

    with pytest.raises(RuntimeError, match="locked"):
        call(li, gen())
    assert consumed == []
    assert list(li) == []


def test_an_iterable_is_read_exactly_once() -> None:
    reads: list[int] = []

    class Counted:
        def __iter__(self) -> Iterator[int]:
            reads.append(1)
            return iter([1, 2])

    li = TrackedList()
    li.extend(Counted())
    assert list(li) == [1, 2]
    assert len(reads) == 1


def test_builtin_errors_are_kept_for_malformed_arguments() -> None:
    d = TrackedDict()
    with pytest.raises(TypeError, match="not iterable"):
        d.update(5)
    with pytest.raises(ValueError, match="sequence element #0"):
        d.update(iter(["abc"]))
    with pytest.raises(TypeError, match="not iterable"):
        TrackedList().extend(5)
    with pytest.raises(TypeError, match="not iterable"):
        li = TrackedList()
        li += 5  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        TrackedList().__setitem__(slice(0, 0), 5)


def test_self_referential_arguments_still_work() -> None:
    li = TrackedList([1, 2])
    li.extend(li)
    assert list(li) == [1, 2, 1, 2]
    li[slice(0, 1)] = li
    assert list(li) == [1, 2, 1, 2, 2, 1, 2]
    d = TrackedDict({"a": 1})
    d.update(d)
    assert dict(d) == {"a": 1}
    li += li
    assert len(li) == 14


def test_materialised_shapes_store_the_same_data() -> None:
    d = TrackedDict()
    d.update(_Keyed({"a": 1}))
    d.update({"b": 2}.items())
    d.update(iter([("x", 3)]))
    assert dict(d) == {"a": 1, "b": 2, "x": 3}
    li = TrackedList()
    li.extend(deque([1, 2]))
    li.extend({"k": 3}.keys())
    li += {4}
    assert list(li) == [1, 2, "k", 4]


def test_waiters_recheck_their_lock_after_a_merge() -> None:
    a = TrackedDict()
    b = TrackedDict()
    bad: list[str] = []
    _watch_owned(a, bad)
    _watch_owned(b, bad)
    entered = threading.Event()
    release = threading.Event()
    first = [True]

    def _block(entry: ChangeLogEntry) -> None:
        if first[0] and entry.extra.get("location") == "w":
            first[0] = False
            entered.set()
            assert release.wait(timeout=20)

    b.tracking_add_observer(_block)
    results: list[BaseException] = []

    def recording(target: Callable[[], None]) -> Callable[[], None]:
        def _runner() -> None:
            try:
                target()
            except BaseException as exc:
                results.append(exc)

        return _runner

    def holder() -> None:
        b["w"] = 0

    def linker() -> None:
        a["c"] = b

    def writer() -> None:
        b["z"] = 1

    threads = [threading.Thread(target=recording(holder), daemon=True)]
    threads[0].start()
    assert entered.wait(timeout=20)
    for target in (linker, writer):
        thread = threading.Thread(target=recording(target), daemon=True)
        thread.start()
        threads.append(thread)
    release.set()
    for thread in threads:
        thread.join(timeout=30)
    assert not any(thread.is_alive() for thread in threads)
    assert results == []
    assert bad == []
    assert a._tracking_tree_lock is b._tracking_tree_lock
    assert dict(b) == {"w": 0, "z": 1}
    assert _counts(b) == {("init", None): 1, ("add", "__setitem__"): 2}


def test_observer_storing_a_node_across_trees_raises_and_changes_nothing() -> None:
    a = TrackedDict()
    b = TrackedDict({"n": {}}, tracking_auto_convert=True)
    node = b["n"]

    def _cross(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "go" and entry.tracked_item_uuid == b._tracking_uuid:
            a["x"] = node

    b.tracking_add_observer(_cross)
    with pytest.raises(RuntimeError, match="both"):
        b["go"] = 1
    assert "x" not in a
    assert node._tracking_uuid not in a._tracking_child_tracked_items
    assert a._tracking_tree_lock is not b._tracking_tree_lock


def test_cross_tree_observer_store_message_is_exact() -> None:
    a = TrackedDict()
    b = TrackedDict({"n": {}}, tracking_auto_convert=True)
    node = b["n"]

    def _cross(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "go" and entry.tracked_item_uuid == b._tracking_uuid:
            a["x"] = node

    b.tracking_add_observer(_cross)
    with pytest.raises(RuntimeError) as excinfo:
        b["go"] = 1
    assert str(excinfo.value) == (
        "Cannot link a tracked container while this thread is mutating both "
        "trees: an observer of one tree stored one of its nodes into the other."
    )


# ---- premerge and link-merge outcomes ----------------------------------------


class _RejectTrackedList(TrackedList):
    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        if isinstance(value, TrackBase):
            raise TypeError("tracked rejected")
        return super()._tracking_convert_item(value, location)


class _RejectTrackedDict(TrackedDict):
    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        if isinstance(value, TrackBase):
            raise TypeError("tracked rejected")
        return super()._tracking_convert_item(value, location)


def _assert_merged_not_child(parent: TrackBase, other: TrackBase) -> None:
    assert parent._tracking_tree_lock is other._tracking_tree_lock
    assert other._tracking_uuid not in parent._tracking_child_tracked_items


def test_rejected_list_extend_keeps_the_premerge() -> None:
    lst = _RejectTrackedList()
    other = TrackedDict()
    assert lst._tracking_tree_lock is not other._tracking_tree_lock
    with pytest.raises(TypeError, match="tracked rejected"):
        lst.extend([other])
    _assert_merged_not_child(lst, other)


def test_rejected_dict_update_mapping_keeps_the_premerge() -> None:
    d = _RejectTrackedDict()
    other = TrackedDict()
    with pytest.raises(TypeError, match="tracked rejected"):
        d.update({"k": other})
    _assert_merged_not_child(d, other)


def test_rejected_dict_update_kwargs_keeps_the_premerge() -> None:
    d = _RejectTrackedDict()
    other = TrackedDict()
    with pytest.raises(TypeError, match="tracked rejected"):
        d.update(k=other)
    _assert_merged_not_child(d, other)


def test_update_kwargs_list_merges_a_tracked_item_without_linking() -> None:
    d = TrackedDict()
    other = TrackedDict()
    d.update(k=[other])
    _assert_merged_not_child(d, other)


def test_update_mapping_list_without_auto_convert_does_not_merge() -> None:
    d = TrackedDict()
    other = TrackedDict()
    d.update({"k": [other]})
    assert d._tracking_tree_lock is not other._tracking_tree_lock


def test_extend_nested_list_without_auto_convert_does_not_merge() -> None:
    lst = TrackedList()
    other = TrackedDict()
    lst.extend([[other]])
    assert lst._tracking_tree_lock is not other._tracking_tree_lock


def test_nested_plain_mapping_with_auto_convert_merges_inner_tracked_item() -> None:
    d = TrackedDict(tracking_auto_convert=True)
    other = TrackedDict()
    d["k"] = {"deep": other}
    assert d._tracking_tree_lock is other._tracking_tree_lock


def test_cyclic_plain_data_is_stored_without_error() -> None:
    from collections import OrderedDict

    d = TrackedDict(tracking_auto_convert=True)
    od: OrderedDict[str, Any] = OrderedDict()
    od["self"] = od
    d["k"] = od
    assert "k" in d

    lst = TrackedList(tracking_auto_convert=True)
    inner: list[Any] = []
    t = (inner,)
    inner.append(t)
    lst.append(t)
    assert len(lst) == 1


def test_cyclic_plain_data_with_tracked_item_merges_once() -> None:
    d = TrackedDict(tracking_auto_convert=True)
    other = TrackedDict()
    inner: list[Any] = [other]
    t = (inner,)
    inner.append(t)
    d.update(k=t)
    assert d._tracking_tree_lock is other._tracking_tree_lock


# ---- lock-swap harness -------------------------------------------------------


class _SwapLock:
    """Wrap an ``RLock`` and run a one-shot callback right after a chosen acquire.

    ``when="first"`` fires after the first acquire; ``when="owned"`` fires after the first
    acquire made while the calling thread already holds the lock.
    """

    def __init__(self, callback: Callable[[], None], when: str = "first") -> None:
        self._lock = threading.RLock()
        self._callback: Callable[[], None] | None = callback
        self._when = when

    def acquire(self, *args: Any, **kwargs: Any) -> bool:  # noqa: ANN401  # stand-in for threading.Lock.acquire, which takes any args
        owned = bool(self._lock._is_owned())  # type: ignore[attr-defined]
        got = self._lock.acquire(*args, **kwargs)
        if self._callback is not None and (self._when == "first" or owned):
            callback, self._callback = self._callback, None
            callback()
        return got

    def release(self) -> None:
        self._lock.release()

    def _is_owned(self) -> bool:
        return bool(self._lock._is_owned())  # type: ignore[attr-defined]

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, *exc: object) -> None:
        self.release()


def _set_lock(node: TrackBase, lock: Any) -> None:  # noqa: ANN401  # any lock-like object
    node.__dict__["_tracking_tree_lock"] = lock


def _install_lock(root: TrackBase, lock: Any) -> None:  # noqa: ANN401  # any lock-like object
    for node in _nodes(root):
        _set_lock(node, lock)


def test_same_lock_link_retries_when_the_child_lock_moves() -> None:
    root = TrackedDict({"p": {}, "c": {}}, tracking_auto_convert=True)
    parent = root["p"]
    child = root["c"]
    swap = _SwapLock(lambda: _set_lock(child, threading.RLock()), when="owned")
    _install_lock(root, swap)
    parent["c"] = child
    assert parent._tracking_tree_lock is child._tracking_tree_lock
    assert child._tracking_uuid in parent._tracking_child_tracked_items


def test_same_lock_link_retries_when_the_parent_lock_moves() -> None:
    root = TrackedDict({"p": {}, "c": {}}, tracking_auto_convert=True)
    parent = root["p"]
    child = root["c"]
    swap = _SwapLock(lambda: _set_lock(parent, threading.RLock()), when="owned")
    _install_lock(root, swap)
    parent["c"] = child
    assert parent._tracking_tree_lock is child._tracking_tree_lock
    assert child._tracking_uuid in parent._tracking_child_tracked_items


def test_two_lock_link_retries_when_the_parent_lock_moves() -> None:
    parent = TrackedDict()
    fresh = threading.RLock()
    _set_lock(parent, _SwapLock(lambda: _set_lock(parent, fresh)))
    child = TrackedDict(tracking_parent=parent, tracking_location="k")
    assert parent._tracking_tree_lock is child._tracking_tree_lock
    assert child._tracking_uuid in parent._tracking_child_tracked_items


def test_two_lock_link_retries_when_the_child_lock_moves() -> None:
    parent = TrackedDict()
    child = TrackedDict()
    fresh = threading.RLock()
    _set_lock(child, _SwapLock(lambda: _set_lock(child, fresh)))
    parent["k"] = child
    assert parent._tracking_tree_lock is child._tracking_tree_lock
    assert child._tracking_uuid in parent._tracking_child_tracked_items


class _GuardedDict(TrackedDict):
    """Record whether a lock rewrite happens while the old and new locks are held."""

    def __setattr__(self, name: str, value: object) -> None:
        old = self.__dict__.get(name)
        rewrites = self.__dict__.get("_rewrites")
        if name == "_tracking_tree_lock" and rewrites is not None and old is not value:
            rewrites.append((_lock_owned(old), _lock_owned(value)))
        super().__setattr__(name, value)


def test_premerge_rewrites_locks_only_while_holding_both() -> None:
    d = TrackedDict()
    other = _GuardedDict()
    other.__dict__["_rewrites"] = []
    d["x"] = other
    assert other.__dict__["_rewrites"]
    assert all(rewrite == (True, True) for rewrite in other.__dict__["_rewrites"])
    assert d._tracking_tree_lock is other._tracking_tree_lock


def test_premerge_retries_when_a_foreign_lock_moves() -> None:
    d = TrackedDict()
    other = _GuardedDict()
    other.__dict__["_rewrites"] = []
    zlock = threading.RLock()
    _set_lock(other, _SwapLock(lambda: _set_lock(other, zlock)))
    d["x"] = other
    assert other.__dict__["_rewrites"]
    assert all(rewrite == (True, True) for rewrite in other.__dict__["_rewrites"])
    assert d._tracking_tree_lock is other._tracking_tree_lock
