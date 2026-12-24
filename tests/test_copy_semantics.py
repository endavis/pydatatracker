"""Tests for ``copy()``, ``copy.copy``, ``copy.deepcopy`` and pickle (#66)."""

import copy
import pickle
import threading
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import _TRACKING_RUNTIME_KEYS, TrackBase


def _pickle_round_trip(obj: Any) -> Any:  # noqa: ANN401  # round-trips any tracked object
    return pickle.loads(pickle.dumps(obj))


ALL = [copy.copy, copy.deepcopy, _pickle_round_trip]
DEEP = [copy.deepcopy, _pickle_round_trip]
IDS = ["copy", "deepcopy", "pickle"]


class RequiredArgDict(TrackedDict):
    """Required ctor arg and a keyword-only extra; ``__init__`` must not be called."""

    def __init__(self, required: str, *, extra: int = 0, **kwargs: Any) -> None:  # noqa: ANN401  # forwards arbitrary tracking kwargs
        super().__init__(**kwargs)
        self.required = required
        self.extra = extra


class RequiredArgAttr(TrackedAttr):
    """TrackedAttr with a required ctor arg."""

    def __init__(self, required: str) -> None:
        super().__init__()
        self.required = required
        self.a = 1
        self.tracking_add_attribute_to_monitor("a")


class FieldsAttr(TrackedAttr):
    """TrackedAttr declaring fields."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("a", "b")

    def __init__(self) -> None:
        super().__init__()
        self.a = 1
        self.b = 2


class PlainAttr(TrackedAttr):
    """TrackedAttr with one monitored attribute."""

    def __init__(self) -> None:
        super().__init__()
        self.a = 1
        self.b = 2
        self.items: list[int] = [1]
        self.tracking_add_attribute_to_monitor("a")


def _actions(obj: Any) -> list[str]:  # noqa: ANN401  # accepts any tracked object
    return [c.extra["action"] for c in obj.tracking_changes()]


# --- copy() is a read -------------------------------------------------------


def test_dict_copy_records_nothing_and_works_when_locked() -> None:
    d = TrackedDict({"a": {"x": [1]}}, tracking_auto_convert=True)
    d.tracking_lock()
    before = len(d.tracking_changes())
    plain = d.copy()
    shallow = d.copy(untracked=False)
    assert len(d.tracking_changes()) == before
    assert type(plain) is dict
    assert type(plain["a"]) is dict
    assert type(plain["a"]["x"]) is list
    assert type(shallow) is dict
    assert shallow["a"] is d["a"]


# --- round trips ------------------------------------------------------------


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_dict_round_trip(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedDict(
        {"a": 1},
        tracking_name="n",
        tracking_capture_snapshots=True,
        tracking_capture_stack=True,
        tracking_max_changes=5,
    )
    original["b"] = 2
    clone = duplicate(original)
    assert type(clone) is TrackedDict
    assert dict(clone) == {"a": 1, "b": 2}
    assert clone._tracking_uuid != original._tracking_uuid
    assert _actions(clone) == ["init"]
    assert clone._tracking_observers == {}
    assert clone._tracking_capture_snapshots is True
    assert clone._tracking_capture_stack is True
    assert clone._tracking_max_changes == 5
    assert getattr(clone._tracking_changes, "maxlen", None) == 5
    assert clone._tracking_name == "n"
    assert clone._tracking_delimiter == original._tracking_delimiter
    assert clone._tracking_tree_lock is not original._tracking_tree_lock


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_list_round_trip(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedList([1, 2], tracking_record_init=False)
    original.append(3)
    clone = duplicate(original)
    assert type(clone) is TrackedList
    assert list(clone) == [1, 2, 3]
    assert clone._tracking_uuid != original._tracking_uuid
    assert clone.tracking_changes() == []
    clone.append(4)
    assert list(original) == [1, 2, 3]
    assert _actions(clone) == ["add"]


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_attr_round_trip(duplicate: Callable[[Any], Any]) -> None:
    original = PlainAttr()
    original.a = 5
    clone = duplicate(original)
    assert type(clone) is PlainAttr
    assert clone.a == 5
    assert clone._tracking_uuid != original._tracking_uuid
    assert _actions(clone) == ["init"]
    clone.a = 6
    assert _actions(clone)[-1] == "update"
    assert original.a == 5


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_fields_class_round_trip(duplicate: Callable[[Any], Any]) -> None:
    original = FieldsAttr()
    clone = duplicate(original)
    assert clone.tracking_changes() == []
    clone.a = 9
    assert len(clone.tracking_changes()) == 1
    assert original.a == 1


def test_non_empty_dict_pickles() -> None:
    restored = _pickle_round_trip(TrackedDict({"a": 1, "b": [1]}))
    assert restored["a"] == 1


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_subclass_with_required_ctor_arg(duplicate: Callable[[Any], Any]) -> None:
    d = RequiredArgDict("req", extra=3)
    d["k"] = 1
    clone = duplicate(d)
    assert type(clone) is RequiredArgDict
    assert clone.required == "req"
    assert clone.extra == 3
    assert clone["k"] == 1
    a = RequiredArgAttr("r2")
    clone_attr = duplicate(a)
    assert clone_attr.required == "r2"
    clone_attr.a = 2
    assert _actions(clone_attr)[-1] == "update"


# --- children ---------------------------------------------------------------


@pytest.mark.parametrize("duplicate", DEEP, ids=IDS[1:])
def test_children_are_copied_and_relinked(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedDict({"c": {"x": 1}}, tracking_auto_convert=True)
    child = original["c"]
    clone = duplicate(original)
    new_child = clone["c"]
    assert new_child is not child
    assert new_child._tracking_uuid != child._tracking_uuid
    assert clone._tracking_child_tracked_items[new_child._tracking_uuid]["location"] == "c"
    assert new_child._tracking_tree_lock is clone._tracking_tree_lock
    before_original = len(original.tracking_changes())
    new_child["x"] = 2
    forwarded = clone.tracking_changes()[-1]
    assert forwarded.extra["location"] == "c:x"
    assert len(original.tracking_changes()) == before_original
    assert child["x"] == 1
    child["x"] = 3
    assert original.tracking_changes()[-1].extra["value"] == "3"
    assert clone.tracking_changes()[-1] is forwarded
    assert new_child["x"] == 2


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_observers_are_not_copied(duplicate: Callable[[Any], Any]) -> None:
    calls: list[Any] = []

    class Holder:
        def method(self, entry: Any) -> None:  # noqa: ANN401  # entry type is irrelevant to the test
            calls.append(entry)

    holder = Holder()
    original = TrackedDict({"a": 1})
    original.tracking_add_observer(calls.append)
    original.tracking_add_observer(holder.method, weak=True)
    clone = duplicate(original)
    assert clone._tracking_observers == {}
    clone["a"] = 2
    assert calls == []
    original["a"] = 3
    assert len(calls) == 2
    assert _actions(clone) == ["init", "update"]


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_locked_container_copy_stays_locked(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedDict({"c": {"x": 1}}, tracking_auto_convert=True)
    original.tracking_lock()
    clone = duplicate(original)
    with pytest.raises(RuntimeError):
        clone["a"] = 1
    changes = clone.tracking_changes()
    assert [c.extra["action"] for c in changes] == ["init"]
    assert changes[0].extra["locked"] == "True"
    if duplicate is not copy.copy:
        assert clone["c"]._tracking_locked is True


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_attr_locks_survive(duplicate: Callable[[Any], Any]) -> None:
    original = PlainAttr()
    original.tracking_add_attribute_to_monitor("b")
    original.tracking_lock("a")
    clone = duplicate(original)
    with pytest.raises(RuntimeError):
        clone.a = 5
    clone.b = 7
    assert clone.b == 7
    whole = PlainAttr()
    whole.tracking_lock()
    assert duplicate(whole)._tracking_locked is True


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_pending_monitor_still_starts(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedAttr()
    original.tracking_add_attribute_to_monitor("later")
    clone = duplicate(original)
    clone.later = 1
    assert "start monitoring" in str([c.extra for c in clone.tracking_changes()])


def test_shallow_copy_does_not_share_attr_bookkeeping() -> None:
    original = PlainAttr()
    clone = copy.copy(original)
    clone.tracking_add_attribute_to_monitor("b")
    assert "b" not in original._tracking_attributes_to_monitor


def test_shallow_copy_keeps_an_unmonitored_list_attribute_shared() -> None:
    original = PlainAttr()
    clone = copy.copy(original)
    assert clone.items is original.items


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_copy_init_entry_records_the_copy_contents(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedDict({"a": 1})
    original["b"] = 2
    clone = duplicate(original)
    entry = clone.tracking_changes()[0]
    assert entry.extra["action"] == "init"
    assert entry.extra["init_data"] == str(clone)


@pytest.mark.parametrize("duplicate", DEEP, ids=["deepcopy", "pickle"])
def test_restored_child_keeps_its_own_lock_state(duplicate: Callable[[Any], Any]) -> None:
    parent = TrackedDict()
    child = TrackedDict({"x": 0})
    parent["c"] = child
    child.tracking_lock()
    clone = duplicate(parent)
    restored = clone["c"]
    with pytest.raises(RuntimeError):
        restored["x"] = 1
    assert "unlock" not in _actions(restored)


# --- shallow copy with children --------------------------------------------


def test_shallow_copy_shares_children_without_linking() -> None:
    original = TrackedDict({"c": {"x": 1}}, tracking_auto_convert=True)
    child = original["c"]
    clone = copy.copy(original)
    assert clone["c"] is child
    assert child._tracking_uuid not in clone._tracking_child_tracked_items
    before_clone = len(clone.tracking_changes())
    before_original = len(original.tracking_changes())
    child["x"] = 2
    assert len(original.tracking_changes()) == before_original + 1
    assert len(clone.tracking_changes()) == before_clone
    del clone["c"]
    assert child._tracking_tree_lock is original._tracking_tree_lock


def test_remove_of_a_non_child_keeps_its_tree_lock() -> None:
    d1 = TrackedDict({"c": {"x": 1}}, tracking_auto_convert=True)
    c = d1["c"]
    d2 = TrackedDict()
    d2["k"] = c
    del d2["k"]
    assert c._tracking_tree_lock is d1._tracking_tree_lock


# --- identity, cycles, caps -------------------------------------------------


def test_deepcopy_keeps_shared_references() -> None:
    inner = TrackedList([1])
    original = TrackedDict({"a": inner, "b": inner})
    clone = copy.deepcopy(original)
    assert clone["a"] is clone["b"]
    assert clone["a"] is not inner


def test_deepcopy_of_self_referencing_list() -> None:
    lst = TrackedList()
    lst.append(lst)
    clone = copy.deepcopy(lst)
    assert clone[0] is clone
    assert clone is not lst


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
def test_capped_history_is_fresh(duplicate: Callable[[Any], Any]) -> None:
    original = TrackedDict(tracking_max_changes=2)
    for i in range(10):
        original[str(i)] = i
    clone = duplicate(original)
    assert len(clone.tracking_changes()) <= 1
    assert getattr(clone._tracking_changes, "maxlen", None) == 2


@pytest.mark.parametrize("cls", [TrackedDict, TrackedList, PlainAttr])
def test_runtime_keys_are_reset_and_not_in_state(cls: type) -> None:
    obj = cls()
    for key in _TRACKING_RUNTIME_KEYS:
        assert key in obj.__dict__
    assert not _TRACKING_RUNTIME_KEYS & set(obj.__getstate__()["attributes"])


@pytest.mark.parametrize("duplicate", ALL, ids=IDS)
@pytest.mark.parametrize("cls", [TrackedDict, TrackedList, TrackedAttr])
def test_tracking_name_survives_copy(cls: type[TrackBase], duplicate: Callable[[Any], Any]) -> None:
    original = cls(tracking_name="named")
    assert duplicate(original).tracking_name == "named"


# --- cycles through another container (#242) ---------------------------------


class CycleFieldAttr(TrackedAttr):
    """TrackedAttr whose fields are declared."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("ref", "ref2", "n")

    def __init__(self) -> None:
        super().__init__()
        self.ref: Any = None
        self.ref2: Any = None
        self.n = 0


class CycleMonitoredAttr(TrackedAttr):
    """TrackedAttr whose names are added with ``tracking_add_attribute_to_monitor``."""

    def __init__(self) -> None:
        super().__init__()
        self.ref: Any = None
        self.ref2: Any = None
        self.n = 0
        for name in ("ref", "ref2", "n"):
            self.tracking_add_attribute_to_monitor(name)


_KINDS: dict[str, Callable[[], Any]] = {
    "dict": TrackedDict,
    "list": TrackedList,
    "attrf": CycleFieldAttr,
    "attrm": CycleMonitoredAttr,
}


def _hold(parent: Any, child: Any, twice: bool) -> None:  # noqa: ANN401  # any node kind
    """Store ``child`` in ``parent``, once or twice."""
    if isinstance(parent, TrackedDict):
        parent["k"] = child
        if twice:
            parent["k2"] = child
    elif isinstance(parent, TrackedList):
        parent.append(child)
        if twice:
            parent.append(child)
    else:
        parent.ref = child
        if twice:
            parent.ref2 = child


def _ring(kinds: list[str], twice: bool = False) -> list[Any]:
    """Build nodes where each holds the next and the last holds the first (unlinked)."""
    nodes = [_KINDS[kind]() for kind in kinds]
    for pos, node in enumerate(nodes):
        _hold(node, nodes[(pos + 1) % len(nodes)], twice and pos == 0)
    return nodes


def _step(node: Any) -> Any:  # noqa: ANN401  # follows the first edge out of any node kind
    if isinstance(node, TrackedDict):
        return node["k"]
    if isinstance(node, TrackedList):
        return node[0]
    return node.ref


def _copy_ring(duplicate: Callable[[Any], Any], nodes: list[Any], start: int) -> list[Any]:
    """Copy from ``nodes[start]`` and return the copies in the original's order."""
    clone = duplicate(nodes[start])
    copies: list[Any] = [None] * len(nodes)
    node = clone
    for offset in range(len(nodes)):
        copies[(start + offset) % len(nodes)] = node
        node = _step(node)
    assert node is clone
    return copies


def _links(nodes: list[Any]) -> dict[tuple[int, int], int]:
    """Return ``(parent, child) -> occurrences`` for every link between ``nodes``."""
    found = {}
    for i, parent in enumerate(nodes):
        for j, child in enumerate(nodes):
            entry = parent._tracking_child_tracked_items.get(child._tracking_uuid)
            if entry is not None:
                assert entry["item"] is child
                found[(i, j)] = entry["count"]
    return found


def _lock_is_free(node: Any) -> bool:  # noqa: ANN401  # any node kind
    """Return True if another thread can take the node's tree lock (nothing holds it)."""
    taken: list[bool] = []

    def probe() -> None:
        got = node._tracking_tree_lock.acquire(timeout=1)
        taken.append(got)
        if got:
            node._tracking_tree_lock.release()

    worker = threading.Thread(target=probe)
    worker.start()
    worker.join()
    return taken == [True]


def _own_history(node: Any) -> list[str]:  # noqa: ANN401  # any node kind
    """Return the actions a restored node holds: its own ``init`` entry, if it records one."""
    return ["init"] if node._tracking_record_init else []


def _change(node: Any) -> None:  # noqa: ANN401  # any node kind
    if isinstance(node, TrackedDict):
        node["extra"] = 1
    elif isinstance(node, TrackedList):
        node.append(1)
    else:
        node.n += 1


def _drop_closing(node: Any) -> None:  # noqa: ANN401  # any node kind
    """Remove every stored value from ``node``."""
    if isinstance(node, TrackedDict | TrackedList):
        node.clear()
    else:
        node.ref = None


RINGS = {
    "dict-list": ["dict", "list"],
    "dict-dict": ["dict", "dict"],
    "list-list": ["list", "list"],
    "attr-field": ["attrf", "list"],
    "attr-monitored": ["attrm", "list"],
    "list-attr": ["list", "attrm"],
    "three-dict-list-dict": ["dict", "list", "dict"],
    "three-mixed": ["list", "dict", "attrf"],
    "three-attr-monitored": ["attrm", "dict", "list"],
}
CASES = [
    pytest.param(kinds, twice, start, id=f"{name}{'-twice' if twice else ''}-from{start}")
    for name, kinds in RINGS.items()
    for twice in (False, True)
    for start in range(len(kinds))
]


@pytest.mark.parametrize("duplicate", DEEP, ids=["deepcopy", "pickle"])
@pytest.mark.parametrize(("kinds", "twice", "start"), CASES)
def test_cycle_copies_with_the_same_links(
    duplicate: Callable[[Any], Any], kinds: list[str], twice: bool, start: int
) -> None:
    nodes = _ring(kinds, twice)
    copies = _copy_ring(duplicate, nodes, start)
    for original, clone in zip(nodes, copies, strict=True):
        assert clone is not original
        assert type(clone) is type(original)
    assert _links(copies) == _links(nodes)
    assert _links(copies)
    for clone in copies:
        assert clone._tracking_unlinked_counts.keys() <= {id(node) for node in copies}
        assert _actions(clone) == _own_history(clone)
        assert "_tracking_waiting_parents" not in clone.__dict__
        assert "_tracking_waiting_parents" not in clone.__getstate__()["attributes"]
    assert len({id(node._tracking_tree_lock) for node in copies}) == 1


@pytest.mark.parametrize("duplicate", DEEP, ids=["deepcopy", "pickle"])
@pytest.mark.parametrize(("kinds", "twice", "start"), CASES)
def test_cycle_copy_forwards_child_changes_and_is_independent(
    duplicate: Callable[[Any], Any], kinds: list[str], twice: bool, start: int
) -> None:
    nodes = _ring(kinds, twice)
    copies = _copy_ring(duplicate, nodes, start)
    lengths = [len(node.tracking_changes()) for node in nodes]
    for parent_idx, child_idx in _links(copies):
        parent, child = copies[parent_idx], copies[child_idx]
        before = len(parent.tracking_changes())
        _change(child)
        assert len(parent.tracking_changes()) > before
    assert [len(node.tracking_changes()) for node in nodes] == lengths
    assert nodes[0]._tracking_tree_lock is not copies[0]._tracking_tree_lock
    assert _lock_is_free(copies[0])


@pytest.mark.parametrize("duplicate", DEEP, ids=["deepcopy", "pickle"])
@pytest.mark.parametrize(("kinds", "twice", "start"), CASES)
def test_cycle_copy_leaves_no_count_after_removing_the_closing_value(
    duplicate: Callable[[Any], Any], kinds: list[str], twice: bool, start: int
) -> None:
    copies = _copy_ring(duplicate, _ring(kinds, twice), start)
    _drop_closing(copies[-1])
    for clone in copies:
        assert clone._tracking_unlinked_counts == {}


@pytest.mark.parametrize("duplicate", DEEP, ids=["deepcopy", "pickle"])
@pytest.mark.parametrize("start", [0, 1, 2])
def test_locked_cycle_copies_as_locked(duplicate: Callable[[Any], Any], start: int) -> None:
    nodes = _ring(["dict", "list", "attrf"])
    nodes[0].tracking_lock()
    copies = _copy_ring(duplicate, nodes, start)
    assert all(node._tracking_locked for node in nodes)
    assert [node._tracking_locked for node in copies] == [node._tracking_locked for node in nodes]
    assert _links(copies) == _links(nodes)
    for clone in copies:
        assert _actions(clone) == _own_history(clone)
        with pytest.raises(RuntimeError):
            _change(clone)
