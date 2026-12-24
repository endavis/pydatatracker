"""Auto-convert, writes, locking and copying of input nested far deeper than ~140 levels.

Conversion fills child containers from an explicit stack, delivery, ``lock()`` and
``unlock()`` and the pre-merge scan are iterative too, so none of them runs out of Python
frames for deep input. A self-referencing plain input raises a clear ``RecursionError``.
"""

from __future__ import annotations

import sys
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase, _lock_owned
from pydatatracker.utils.changelog import ChangeLogEntry

Node = TrackedList | TrackedDict
Plain = list[Any] | dict[str, Any]

DEEP = 1000  # well past the ~140 levels the recursive conversion managed


class _Declared(TrackedAttr):
    """A ``TrackedAttr`` whose monitored attribute is declared in ``tracking_fields``."""

    tracking_fields = ("kid",)
    kid: Any = None


class _Added(TrackedAttr):
    """A ``TrackedAttr`` whose attribute is added with ``tracking_add_attribute_to_monitor``."""

    def __init__(self, *, tracking_auto_convert: bool = False, tracking_record_init: bool) -> None:
        super().__init__(
            tracking_auto_convert=tracking_auto_convert, tracking_record_init=tracking_record_init
        )
        self.kid: Any = None
        self.tracking_add_attribute_to_monitor("kid")


def deep_list(levels: int) -> list[Any]:
    """Return ``[[...[1]...]]`` with ``levels`` lists."""
    value: Any = 1
    for _ in range(levels):
        value = [value]
    return value  # type: ignore[no-any-return]


def deep_dict(levels: int) -> dict[str, Any]:
    """Return ``{"a": {"a": ... {"a": 1}}}`` with ``levels`` dicts."""
    value: Any = 1
    for _ in range(levels):
        value = {"a": value}
    return value  # type: ignore[no-any-return]


def deep_mixed(levels: int) -> Plain:
    """Return a list at the bottom wrapped alternately in dicts and lists."""
    value: Plain = [1]
    for level in range(levels):
        value = {"a": value} if level % 2 == 0 else [value]
    return value


def first_child(node: Node) -> object:
    """Return what a chain walk follows from ``node``: its ``"a"`` value or its item 0."""
    if isinstance(node, TrackedDict):
        return node.get("a")
    return node[0] if node else None


def deepest(root: Node) -> Node:
    """Walk down the first child of every level, without recursion; return the bottom node."""
    node = root
    while True:
        child = first_child(node)
        if not isinstance(child, TrackedList | TrackedDict):
            return node
        node = child


def is_locked(node: Node) -> bool:
    """Return the node's lock flag (a function, so a type checker does not narrow it)."""
    return node._tracking_locked


def deepest_list(root: Node) -> TrackedList:
    """Return the bottom node of a chain that ends in a list."""
    node = deepest(root)
    assert isinstance(node, TrackedList)
    return node


def assert_tracked_chain(root: Node, levels: int) -> None:
    """Assert ``levels`` tracked containers hang below ``root``, each linked to its parent."""
    node = root
    count = 0
    while True:
        child = first_child(node)
        if not isinstance(child, TrackedList | TrackedDict):
            break
        parents = [ref() for ref in child._tracking_parents.values()]
        assert parents == [node]
        assert id(child) in {id(e["item"]) for e in node._tracking_child_tracked_items.values()}
        node = child
        count += 1
    assert count == levels


@contextmanager
def tight_recursion(headroom: int) -> Iterator[None]:
    """Allow only ``headroom`` more frames than the caller is using now."""
    frame: Any = sys._getframe()
    used = 0
    while frame is not None:
        used += 1
        frame = frame.f_back
    previous = sys.getrecursionlimit()
    sys.setrecursionlimit(used + headroom)
    try:
        yield
    finally:
        sys.setrecursionlimit(previous)


def segment_path(root: Node, new_index: int) -> str:
    """Build the location of an append at the bottom of ``root``'s first-child chain.

    Each key follows the delimiter of the container that holds it: ``:`` in a dict, ``|``
    in a list; the first key has none.
    """
    text = ""
    node = root
    while True:
        child = first_child(node)
        key, delimiter = ("a", ":") if isinstance(node, TrackedDict) else ("0", "|")
        if not isinstance(child, TrackedList | TrackedDict):
            break
        text += (delimiter if text else "") + key
        node = child
    return f"{text}|{new_index}"


# --- conversion -------------------------------------------------------------------------


def test_deep_list_converts_with_tracked_children() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    assert_tracked_chain(root, DEEP)
    assert deepest(root) == [1]


def test_deep_dict_converts_with_tracked_children() -> None:
    root = TrackedDict(
        {"a": deep_dict(DEEP)}, tracking_auto_convert=True, tracking_record_init=False
    )
    assert_tracked_chain(root, DEEP)


def test_deep_mixed_converts_with_tracked_children() -> None:
    root = TrackedList([deep_mixed(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    assert_tracked_chain(root, DEEP + 1)  # the wrapped list at the bottom counts too


def test_a_deeper_conversion_with_the_init_entry_off_is_quick() -> None:
    root = TrackedList([deep_list(5000)], tracking_auto_convert=True, tracking_record_init=False)
    assert_tracked_chain(root, 5000)


def test_deep_conversion_with_the_init_entry_on_records_one_per_container() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True)
    node = root
    seen = 0
    while isinstance(node, TrackedList) and node:
        assert [c.extra["action"] for c in node.tracking_changes()[:1]] == ["init"]
        seen += 1
        node = node[0]
    assert seen == DEEP + 1


def test_conversion_needs_no_deep_python_stack() -> None:
    data = deep_list(200)
    with tight_recursion(120):
        root = TrackedList([data], tracking_auto_convert=True, tracking_record_init=False)
    assert_tracked_chain(root, 200)


@pytest.mark.parametrize("holder", [_Declared, _Added])
def test_attribute_holding_a_deep_list(holder: type[_Declared] | type[_Added]) -> None:
    obj = holder(tracking_auto_convert=True, tracking_record_init=False)
    obj.kid = deep_list(DEEP)
    assert_tracked_chain(obj.kid, DEEP - 1)
    deepest_list(obj.kid).append(5)
    entry = obj.tracking_changes()[-1]
    assert entry.extra["location"] == "kid" + "|0" * (DEEP - 1) + "|1"
    assert entry.extra["value"] == "5"


# --- writes ------------------------------------------------------------------------------


def test_write_at_the_deepest_list_node_reaches_the_root_with_the_full_path() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    deepest_list(root).append(5)
    entry = root.tracking_changes()[-1]
    assert entry.extra["location"] == "|".join(["0"] * DEEP + ["1"])
    assert entry.extra["action"] == "add"
    assert entry.extra["value"] == "5"


def test_write_at_the_deepest_dict_node_reaches_the_root_with_the_full_path() -> None:
    root = TrackedDict(
        {"a": deep_dict(DEEP)}, tracking_auto_convert=True, tracking_record_init=False
    )
    deepest(root)["z"] = 3
    entry = root.tracking_changes()[-1]
    assert entry.extra["location"] == ":".join(["a"] * DEEP + ["z"])
    assert entry.extra["value"] == "3"


def test_write_at_the_deepest_mixed_node_reaches_the_root_with_the_full_path() -> None:
    root = TrackedList([deep_mixed(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    expected = segment_path(root, 1)
    deepest_list(root).append(5)
    assert root.tracking_changes()[-1].extra["location"] == expected


def test_shallow_reference_for_the_path_format() -> None:
    root = TrackedList([deep_mixed(4)], tracking_auto_convert=True, tracking_record_init=False)
    expected = segment_path(root, 1)
    deepest_list(root).append(5)
    assert root.tracking_changes()[-1].extra["location"] == expected == "0|0:a|0:a|1"


def test_deepest_write_needs_no_deep_python_stack() -> None:
    root = TrackedList([deep_list(200)], tracking_auto_convert=True, tracking_record_init=False)
    node = deepest_list(root)
    with tight_recursion(120):
        node.append(5)
    assert len(root.tracking_changes()) == 1


def test_append_of_a_deep_plain_list() -> None:
    root = TrackedList(tracking_auto_convert=True, tracking_record_init=False)
    root.append(deep_list(DEEP))
    assert_tracked_chain(root, DEEP)
    root.extend([deep_list(DEEP)])
    assert_tracked_chain(root[1], DEEP - 1)


def test_update_with_a_deep_plain_value() -> None:
    root = TrackedDict(tracking_auto_convert=True, tracking_record_init=False)
    root.update({"k": deep_dict(DEEP)})
    root.setdefault("m", deep_mixed(DEEP))
    assert_tracked_chain(root["k"], DEEP - 1)
    assert_tracked_chain(root["m"], DEEP)


def test_the_pre_merge_scan_needs_no_deep_python_stack() -> None:
    root = TrackedList(tracking_auto_convert=True, tracking_record_init=False)
    other = TrackedList([1])
    data = [deep_list(150), other]
    with tight_recursion(120):
        root.append(data)
    assert root[0][1] is other


# --- lock and unlock ---------------------------------------------------------------------


def test_lock_and_unlock_reach_the_deepest_node() -> None:
    levels = 200  # lock() records one entry per node at every ancestor: quadratic by design
    root = TrackedList([deep_list(levels)], tracking_auto_convert=True, tracking_record_init=False)
    node = deepest_list(root)
    with tight_recursion(120):
        root.tracking_lock()
    assert is_locked(node)
    with pytest.raises(RuntimeError):
        node.append(1)
    with tight_recursion(120):
        root.tracking_unlock()
    assert not is_locked(node)
    node.append(1)


@pytest.mark.parametrize("holder", [_Declared, _Added])
def test_attribute_lock_and_unlock_reach_the_deepest_node(
    holder: type[_Declared] | type[_Added],
) -> None:
    obj = holder(tracking_auto_convert=True, tracking_record_init=False)
    obj.kid = deep_list(150)
    node = deepest(obj.kid)
    with tight_recursion(120):
        obj.tracking_lock()
    assert is_locked(node)
    with tight_recursion(120):
        obj.tracking_unlock()
    assert not is_locked(node)


def test_lock_of_one_attribute_reaches_the_deepest_node() -> None:
    obj = _Declared(tracking_auto_convert=True, tracking_record_init=False)
    obj.kid = deep_list(150)
    node = deepest(obj.kid)
    with tight_recursion(120):
        obj.tracking_lock("kid")
    assert is_locked(node)
    with tight_recursion(120):
        obj.tracking_unlock("kid")
    assert not is_locked(node)


# --- copy --------------------------------------------------------------------------------


def plain_levels(value: object, kind: type) -> int:
    """Count the nested plain ``kind`` containers, following ``"a"`` or item 0, iteratively."""
    levels = 0
    while type(value) is kind:
        levels += 1
        if isinstance(value, dict):
            value = value.get("a")
        elif isinstance(value, list) and value:
            value = value[0]
        else:
            break
    return levels


def test_copy_returns_plain_lists_all_the_way_down() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    plain = root.copy(untracked=True)
    assert plain_levels(plain, list) == DEEP + 1
    node: object = plain
    while isinstance(node, list) and isinstance(node[0], list):
        node = node[0]
    assert node == [1]


def test_copy_of_a_deep_dict_keeps_key_order_and_types() -> None:
    root = TrackedDict(
        {"b": 1, "a": deep_dict(DEEP), "c": [[3]]},
        tracking_auto_convert=True,
        tracking_record_init=False,
    )
    plain = root.copy(untracked=True)
    assert type(plain) is dict
    assert list(plain) == ["b", "a", "c"]
    assert plain_levels(plain["a"], dict) == DEEP
    assert plain["c"] == [[3]]
    assert type(plain["c"]) is list


def test_untracked_copy_converts_a_shared_child_once_per_occurrence() -> None:
    shared = TrackedList([1])
    root = TrackedList([shared, shared], tracking_auto_convert=True, tracking_record_init=False)
    plain = root.copy(untracked=True)
    assert plain == [[1], [1]]
    assert plain[0] is not plain[1]


def test_untracked_copy_of_a_cycle_raises_instead_of_looping() -> None:
    root = TrackedList()
    root.append(root)
    with pytest.raises(RecursionError, match="refers to itself"):
        root.copy(untracked=True)


# --- hooks -------------------------------------------------------------------------------


def _hook_sequence(
    monkeypatch: pytest.MonkeyPatch, classes: tuple[type[TrackBase], ...]
) -> list[tuple[str, object, str]]:
    seen: list[tuple[str, object, str]] = []
    for cls in classes:
        original = cls.tracking_convert_item

        def hook(
            self: Node,
            value: object,
            location: object = "",
            _original: Callable[..., object] = original,
        ) -> object:
            seen.append((type(self).__name__, location, type(value).__name__))
            return _original(self, value, location)

        monkeypatch.setattr(cls, "tracking_convert_item", hook)
    return seen


@pytest.mark.parametrize(
    "classes", [(TrackBase,), (TrackedList, TrackedDict)], ids=["default", "overridden"]
)
def test_hooks_run_once_per_value_in_depth_first_order(
    monkeypatch: pytest.MonkeyPatch, classes: tuple[type[TrackBase], ...]
) -> None:
    seen = _hook_sequence(monkeypatch, classes)
    TrackedList([1, {"a": [2, {"b": 3}], "c": 4}, [5, [6]], 7], tracking_auto_convert=True)
    TrackedDict({"x": [1, {"y": [2]}], "z": {"w": 1}}, tracking_auto_convert=True)
    assert seen == [
        ("TrackedList", 0, "int"),
        ("TrackedList", 1, "dict"),
        ("TrackedDict", "a", "list"),
        ("TrackedList", 0, "int"),
        ("TrackedList", 1, "dict"),
        ("TrackedDict", "b", "int"),
        ("TrackedDict", "c", "int"),
        ("TrackedList", 2, "list"),
        ("TrackedList", 0, "int"),
        ("TrackedList", 1, "list"),
        ("TrackedList", 0, "int"),
        ("TrackedList", 3, "int"),
        ("TrackedDict", "x", "list"),
        ("TrackedList", 0, "int"),
        ("TrackedList", 1, "dict"),
        ("TrackedDict", "y", "list"),
        ("TrackedList", 0, "int"),
        ("TrackedDict", "z", "dict"),
        ("TrackedDict", "w", "int"),
    ]


def test_a_hook_that_converts_a_value_itself_still_gets_it_linked() -> None:
    class Wrap(TrackedList):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            if isinstance(value, str):
                return TrackedDict({"text": [value]}, tracking_auto_convert=True)
            return super().tracking_convert_item(value, location)

    root = Wrap(["x", [1]], tracking_auto_convert=True)
    assert isinstance(root[0], TrackedDict)
    root[0]["text"].append(1)
    assert root.tracking_changes()[-1].extra["location"] == "0:text|1"
    root[1].append(2)
    assert root.tracking_changes()[-1].extra["location"] == "1|1"


class _HookedDict(TrackedDict):
    """Adds to, removes from and reads the child the default conversion returns."""

    def tracking_convert_item(self, value: object, location: object = "") -> object:
        child = super().tracking_convert_item(value, location)
        if isinstance(child, TrackedDict):
            assert isinstance(child["inner"], TrackedDict)
            child["inner"]["added"] = 1
            child["extra"] = {"n": {}}
            child.pop("dropped")
        return child


def test_a_hook_gets_a_fully_converted_child_and_can_change_it() -> None:
    dropped = TrackedDict({"z": 1})
    source = {"inner": {"c": 1}, "dropped": dropped}
    root = _HookedDict({"a": source}, tracking_auto_convert=True)
    # The hook changed the converted child, not the caller's own input.
    assert source == {"inner": {"c": 1}, "dropped": {"z": 1}}
    child = root["a"]
    assert child == {"inner": {"c": 1, "added": 1}, "extra": {"n": {}}}
    counts = {e["location"]: e["count"] for e in child._tracking_child_tracked_items.values()}
    assert counts == {"inner": 1, "extra": 1}
    assert child._tracking_unlinked_counts == {}
    assert dropped._tracking_parents == {}


def test_an_overridden_hook_does_not_limit_the_depth_below_it() -> None:
    class Passing(TrackedList):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            return super().tracking_convert_item(value, location)

    root = Passing([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    assert_tracked_chain(root, DEEP)


def _bad_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    # On the base class, so the containers still count as using the default conversion and
    # deep input is filled without a stack frame per level.
    original = TrackBase.tracking_convert_item

    def hook(self: TrackBase, value: object, location: object = "") -> object:
        if isinstance(value, bytes):
            raise TypeError("bytes rejected")
        return original(self, value, location)

    monkeypatch.setattr(TrackBase, "tracking_convert_item", hook)


def _bad_list(levels: int) -> list[Any]:
    value: Any = [b"bad"]
    for _ in range(levels):
        value = [1, value]
    return value  # type: ignore[no-any-return]


def _bad_dict(levels: int) -> dict[str, Any]:
    value: Any = {"bad": b"bad"}
    for _ in range(levels):
        value = {"n": 1, "a": value}
    return value  # type: ignore[no-any-return]


def _bad_mixed(levels: int) -> Plain:
    value: Plain = [b"bad"]
    for level in range(levels):
        value = {"n": 1, "a": value} if level % 2 == 0 else [1, value]
    return value


_BAD = [_bad_list, _bad_dict, _bad_mixed]


def assert_untouched(root: Node, changes: int, contents: object) -> None:
    """Assert a rejected call left the container, links, tally, lock and history as they were."""
    assert root == contents
    assert root._tracking_child_tracked_items == {}
    assert root._tracking_unlinked_counts == {}
    assert len(root.tracking_changes()) == changes
    assert not _lock_owned(root._tracking_tree_lock)
    freed: list[bool] = []

    def probe() -> None:
        group = root._tracking_tree_lock
        freed.append(group.lock.acquire(timeout=5))
        if freed[-1]:
            group.lock.release()

    thread = threading.Thread(target=probe)
    thread.start()
    thread.join()
    assert freed == [True]


@pytest.mark.parametrize("make", _BAD)
def test_hook_failure_deep_in_the_input_leaves_no_construction_behind(
    make: Callable[[int], Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    _bad_hook(monkeypatch)
    bad = make(300)
    with pytest.raises(TypeError, match="bytes rejected"):
        TrackedList([bad], tracking_auto_convert=True)
    with pytest.raises(TypeError, match="bytes rejected"):
        TrackedDict({"k": bad}, tracking_auto_convert=True)
    with tight_recursion(120), pytest.raises(TypeError, match="bytes rejected"):
        TrackedList([make(100)], tracking_auto_convert=True)


@pytest.mark.parametrize("make", _BAD)
def test_hook_failure_deep_in_a_list_call_argument(
    make: Callable[[int], Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    _bad_hook(monkeypatch)
    calls: list[Callable[[TrackedList], Any]] = [
        lambda r: r.append(make(300)),
        lambda r: r.insert(0, make(300)),
        lambda r: r.extend([1, make(300)]),
        lambda r: r.__setitem__(0, make(300)),
        lambda r: r.__setitem__(slice(0, 1), [make(300)]),
        lambda r: r.__iadd__([make(300)]),
    ]
    for call in calls:
        root = TrackedList([1], tracking_auto_convert=True)
        changes = len(root.tracking_changes())
        with pytest.raises(TypeError, match="bytes rejected"):
            call(root)
        assert_untouched(root, changes, [1])


@pytest.mark.parametrize("make", _BAD)
def test_hook_failure_deep_in_a_dict_call_argument(
    make: Callable[[int], Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    _bad_hook(monkeypatch)
    calls: list[Callable[[TrackedDict], Any]] = [
        lambda d: d.__setitem__("k", make(300)),
        lambda d: d.update({"k": make(300)}),
        lambda d: d.setdefault("k", make(300)),
        lambda d: d.__ior__({"k": make(300)}),
    ]
    for call in calls:
        root = TrackedDict({"x": 1}, tracking_auto_convert=True)
        changes = len(root.tracking_changes())
        with pytest.raises(TypeError, match="bytes rejected"):
            call(root)
        assert_untouched(root, changes, {"x": 1})


def test_hook_failure_after_a_good_sibling_leaves_the_tree_unlinked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _bad_hook(monkeypatch)
    root = TrackedList([[1]], tracking_auto_convert=True)
    before = dict(root._tracking_child_tracked_items)
    with pytest.raises(TypeError, match="bytes rejected"):
        root.extend([deep_list(50), _bad_list(50)])
    assert dict(root._tracking_child_tracked_items) == before
    assert root._tracking_unlinked_counts == {}


# --- self-referencing input --------------------------------------------------------------


def test_a_list_that_contains_itself_raises_a_clear_error() -> None:
    data: list[Any] = []
    data.append(data)
    with pytest.raises(RecursionError, match="refers to itself"):
        TrackedList(data, tracking_auto_convert=True)


def test_a_dict_that_contains_itself_raises_a_clear_error() -> None:
    data: dict[str, Any] = {}
    data["me"] = data
    with pytest.raises(RecursionError, match="refers to itself"):
        TrackedDict(data, tracking_auto_convert=True)


def test_a_cycle_through_several_containers_raises_a_clear_error() -> None:
    first: list[Any] = []
    second: dict[str, Any] = {"first": first}
    first.append(second)
    with pytest.raises(RecursionError, match="refers to itself"):
        TrackedList([first], tracking_auto_convert=True)


def test_a_self_referencing_value_is_refused_by_a_call_and_leaves_the_container_alone() -> None:
    data: list[Any] = [1]
    data.append(data)
    root = TrackedList([0], tracking_auto_convert=True)
    changes = len(root.tracking_changes())
    with pytest.raises(RecursionError, match="refers to itself"):
        root.append(data)
    assert_untouched(root, changes, [0])
    mapping = TrackedDict({"x": 0}, tracking_auto_convert=True)
    cyclic: dict[str, Any] = {}
    cyclic["me"] = cyclic
    with pytest.raises(RecursionError, match="refers to itself"):
        mapping["k"] = cyclic
    assert_untouched(mapping, 1, {"x": 0})


def test_a_shared_plain_object_met_twice_converts_twice() -> None:
    shared = [1, [2]]
    root = TrackedList([shared, {"k": shared}], tracking_auto_convert=True)
    assert root[0] == [1, [2]]
    assert root[1]["k"] == [1, [2]]
    assert root[0] is not root[1]["k"]
    for holder, child in ((root[0], root[0][1]), (root[1]["k"], root[1]["k"][1])):
        assert isinstance(child, TrackedList)
        assert [ref() for ref in child._tracking_parents.values()] == [holder]


# --- delivery ----------------------------------------------------------------------------


def test_observer_failures_of_ancestors_of_a_deep_node_nest_with_notes() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    top = root[0]
    own, below = ValueError("root"), ValueError("top")

    def fail_root(_entry: ChangeLogEntry) -> None:
        raise own

    def fail_top(_entry: ChangeLogEntry) -> None:
        raise below

    root.tracking_add_observer(fail_root)
    top.tracking_add_observer(fail_top)
    with pytest.raises(ExceptionGroup) as raised:
        deepest_list(root).append(5)
    assert "2 observers raised for change entry" in raised.value.message
    # The top node's failures: its own observer first, then the root's delivery.
    assert list(raised.value.exceptions) == [below, own]
    assert len(below.__notes__) == 1  # added by the top node
    assert len(own.__notes__) == 2  # added by the root, then by the top node
    assert len(root.tracking_changes()) == 1


def test_a_single_observer_failure_is_raised_as_is_with_a_note_per_level() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    mark = ValueError("one")

    def fail(_entry: ChangeLogEntry) -> None:
        raise mark

    root.tracking_add_observer(fail)
    with pytest.raises(ValueError, match="one") as raised:
        deepest_list(root).append(5)
    assert raised.value is mark
    assert len(mark.__notes__) == DEEP + 1  # each level the failure passes through adds one
    assert "already committed" in mark.__notes__[0]


def test_every_observer_still_runs_when_one_fails_deep_down() -> None:
    root = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    calls: list[str] = []

    def fail(_entry: ChangeLogEntry) -> None:
        calls.append("fail")
        raise ValueError("boom")

    def fine(_entry: ChangeLogEntry) -> None:
        calls.append("fine")

    node = deepest_list(root)
    node.tracking_add_observer(fail)
    node.tracking_add_observer(fine)
    root.tracking_add_observer(fine)
    with pytest.raises(ValueError, match="boom"):
        node.append(5)
    assert sorted(calls) == ["fail", "fine", "fine"]


def test_a_node_with_two_parents_delivers_to_both_deep_down() -> None:
    child = TrackedList([deep_list(DEEP)], tracking_auto_convert=True, tracking_record_init=False)
    first = TrackedList([child], tracking_auto_convert=True, tracking_record_init=False)
    second = TrackedList([child], tracking_auto_convert=True, tracking_record_init=False)
    got: list[str] = []
    first.tracking_add_observer(lambda e: got.append("first"))
    second.tracking_add_observer(lambda e: got.append("second"))
    deepest_list(child).append(5)
    assert got == ["first", "second"]
    for parent in (first, second):
        assert parent.tracking_changes()[-1].extra["value"] == "5"


def test_delivery_to_the_root_needs_no_deep_python_stack() -> None:
    root = TrackedList([deep_list(200)], tracking_auto_convert=True, tracking_record_init=False)
    got: list[Any] = []
    root.tracking_add_observer(got.append)
    node = deepest_list(root)
    with tight_recursion(120):
        node.append(5)
    assert len(got) == 1
