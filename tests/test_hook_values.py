"""Tests for values made by a conversion hook: no thread waits for a second tree lock.

A hook runs inside the mutation, so the tree it returns is known only after this
thread holds its own lock. Linking it must never wait for the second lock then: the link
is tried, and when the other tree is busy it is deferred and made once this thread holds
no tree lock. The hook runs once per stored value either way.
"""

import threading
from collections.abc import Callable, Iterator
from typing import Any, ClassVar

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types import _trackbase
from pydatatracker.types._trackbase import TrackBase, _lock_owned, _LockGroup

WAIT = 20.0
"""Upper bound for every wait; a test that reaches it has found a hang, not a slow run."""

SENTINEL = "hook"
"""The value the hooks below replace with their target."""


class HookDict(TrackedDict):
    """Dict whose hook turns ``SENTINEL`` into ``target``, counting and gating each call."""

    def __init__(
        self,
        *args: Any,  # noqa: ANN401  # forwarded to the container's constructor
        target: TrackBase | None = None,
        **kwargs: Any,  # noqa: ANN401  # forwarded to the container's constructor
    ) -> None:
        self.target = target
        self.calls: list[object] = []
        self.gate: Callable[[], object] | None = None
        self.fail_on: object = None
        super().__init__(*args, **kwargs)

    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        self.calls.append(value)
        if self.gate is not None and value == SENTINEL:
            self.gate()
        if value == self.fail_on:
            raise ValueError("rejected")
        return self.target if value == SENTINEL else value


class HookList(TrackedList):
    """List whose hook turns ``SENTINEL`` into ``target``, counting and gating each call."""

    def __init__(
        self,
        *args: Any,  # noqa: ANN401  # forwarded to the container's constructor
        target: TrackBase | None = None,
        **kwargs: Any,  # noqa: ANN401  # forwarded to the container's constructor
    ) -> None:
        self.target = target
        self.calls: list[object] = []
        self.gate: Callable[[], object] | None = None
        self.fail_on: object = None
        super().__init__(*args, **kwargs)

    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        self.calls.append(value)
        if self.gate is not None and value == SENTINEL:
            self.gate()
        if value == self.fail_on:
            raise ValueError("rejected")
        return self.target if value == SENTINEL else value


class HookAttr(TrackedAttr):
    """Attribute holder whose conversion turns ``SENTINEL`` into ``target``."""

    _tracking_fields: ClassVar[tuple[str, ...]] = ("field",)

    def __init__(self, *, target: TrackBase | None = None) -> None:
        self.target = target
        self.calls: list[object] = []
        self.gate: Callable[[], object] | None = None
        super().__init__()

    def _tracking_convert_value(self, value: object, location: object = "") -> object:
        self.calls.append(value)
        if self.gate is not None and value == SENTINEL:
            self.gate()
        return self.target if value == SENTINEL else value


def _gen(value: object) -> Iterator[object]:
    yield value


def _gen_pairs(value: object) -> Iterator[tuple[str, object]]:
    yield ("x", value)


_DICT_SHAPES: dict[str, Callable[[Any], object]] = {
    "setitem": lambda o: o.__setitem__("x", SENTINEL),
    "setdefault": lambda o: o.setdefault("x", SENTINEL),
    "update_mapping": lambda o: o.update({"x": SENTINEL}),
    "update_pair_list": lambda o: o.update([("x", SENTINEL)]),
    "update_generator": lambda o: o.update(_gen_pairs(SENTINEL)),
    "update_kwargs": lambda o: o.update(x=SENTINEL),
    "ior": lambda o: o.__ior__({"x": SENTINEL}),
}
_LIST_SHAPES: dict[str, Callable[[Any], object]] = {
    "append": lambda o: o.append(SENTINEL),
    "insert": lambda o: o.insert(0, SENTINEL),
    "setitem": lambda o: o.__setitem__(0, SENTINEL),
    "setitem_slice": lambda o: o.__setitem__(slice(0, 0), [SENTINEL]),
    "extend": lambda o: o.extend([SENTINEL]),
    "extend_generator": lambda o: o.extend(_gen(SENTINEL)),
    "iadd": lambda o: o.__iadd__([SENTINEL]),
}


def _attr_declared(owner: HookAttr) -> None:
    owner.field = SENTINEL


def _attr_added_after(owner: HookAttr) -> None:
    owner.tracking_add_attribute_to_monitor("extra")
    owner.extra = SENTINEL


def _attr_added_before(owner: HookAttr) -> None:
    owner.extra = SENTINEL
    owner.tracking_add_attribute_to_monitor("extra")


_ATTR_SHAPES: dict[str, Callable[[HookAttr], object]] = {
    "declared": _attr_declared,
    "added_then_assigned": _attr_added_after,
    "assigned_then_added": _attr_added_before,
}

_SHAPES: list[tuple[str, str]] = (
    [("dict", name) for name in _DICT_SHAPES]
    + [("list", name) for name in _LIST_SHAPES]
    + [("attr", name) for name in _ATTR_SHAPES]
)
_IDS = [f"{kind}-{name}" for kind, name in _SHAPES]


def _make_owner(kind: str, target: TrackBase | None) -> Any:  # noqa: ANN401  # one of three types
    """Return a hooked container of ``kind`` whose hook makes ``target``."""
    if kind == "dict":
        return HookDict(target=target)
    if kind == "list":
        return HookList([0], target=target)
    return HookAttr(target=target)


def _shape(kind: str, name: str) -> Callable[[Any], object]:
    shapes: dict[str, Callable[[Any], object]] = {
        "dict": _DICT_SHAPES,
        "list": _LIST_SHAPES,
        "attr": _ATTR_SHAPES,
    }[kind]
    return shapes[name]


def _calls_of(owner: Any) -> int:  # noqa: ANN401  # one of three types
    return sum(1 for call in owner.calls if call == SENTINEL)


def _tree_with(node_name: str = "n") -> tuple[TrackedDict, TrackedDict]:
    """Return a root and a node below it: a tree of its own to be linked from elsewhere."""
    root = TrackedDict()
    node = TrackedDict()
    root[node_name] = node
    return root, node


class _Holder:
    """A thread that holds a lock group until released: a busy tree."""

    def __init__(self, group: _LockGroup) -> None:
        self.group = group
        self.held = threading.Event()
        self.release = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        assert self.held.wait(WAIT)

    def _run(self) -> None:
        with self.group:
            self.held.set()
            self.release.wait(WAIT)

    def stop(self) -> None:
        self.release.set()
        self.thread.join(WAIT)
        assert not self.thread.is_alive()


def _run_in_thread(target: Callable[[], object]) -> tuple[threading.Thread, list[BaseException]]:
    errors: list[BaseException] = []

    def _runner() -> None:
        try:
            target()
        except BaseException as exc:  # reported to the test, not lost in the thread
            errors.append(exc)

    thread = threading.Thread(target=_runner, daemon=True)
    thread.start()
    return thread, errors


@pytest.fixture
def lock_watch(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record every wait for a tree lock made while the thread holds another one.

    A group that is free is no wait (a container this thread is still building owns
    one nobody else can reach). A batch from ``_acquire_in_order`` may wait for its
    second group, but only when the thread held no tree lock when it began.
    """
    violations: list[str] = []
    groups: list[_LockGroup] = []
    in_batch = threading.local()
    original_init = _LockGroup.__init__
    original_acquire = _LockGroup.acquire
    original_node = _trackbase._acquire_node_lock
    original_batch = _trackbase._acquire_in_order

    def holds_other(target: _LockGroup | None) -> bool:
        me = threading.get_ident()
        return any(g.owner == me and g is not target for g in list(groups))

    def init(self: _LockGroup) -> None:
        original_init(self)
        groups.append(self)

    def acquire(self: _LockGroup, blocking: bool = True, timeout: float = -1) -> bool:
        if (
            blocking
            and self.owner not in (None, threading.get_ident())
            and not getattr(in_batch, "on", False)
            and holds_other(self)
        ):
            violations.append("waits for a tree lock while holding another")
        return original_acquire(self, blocking, timeout)

    def acquire_node(node: Any) -> Any:  # noqa: ANN401  # any tracked container
        group = node._tracking_tree_lock
        if group.owner not in (None, threading.get_ident()) and holds_other(group):
            violations.append("waits for a node's tree lock while holding another")
        return original_node(node)

    def batch(order: list[_LockGroup]) -> None:
        if holds_other(None):
            violations.append("starts an ordered wait while holding a tree lock")
        in_batch.on = True
        try:
            original_batch(order)
        finally:
            in_batch.on = False

    monkeypatch.setattr(_LockGroup, "__init__", init)
    monkeypatch.setattr(_LockGroup, "acquire", acquire)
    monkeypatch.setattr(_trackbase, "_acquire_node_lock", acquire_node)
    monkeypatch.setattr(_trackbase, "_acquire_in_order", batch)
    return violations


def _watch_settle(
    monkeypatch: pytest.MonkeyPatch,
    owner: Any,  # noqa: ANN401  # any hooked container
) -> tuple[threading.Event, dict[str, Any]]:
    """Make the first settle signal, and record what the thread holds when it starts."""
    settling = threading.Event()
    seen: dict[str, Any] = {}
    original = TrackBase._tracking_settle_link

    def settle(self: TrackBase, record: Any) -> None:  # noqa: ANN401  # a _DeferredLink
        seen.setdefault("owned", _lock_owned(owner._tracking_tree_lock))
        settling.set()
        original(self, record)

    monkeypatch.setattr(TrackBase, "_tracking_settle_link", settle)
    return settling, seen


def _linked(parent: TrackBase, child: TrackBase) -> bool:
    return (
        child._tracking_uuid in parent._tracking_child_tracked_items
        and parent._tracking_uuid in child._tracking_parents
    )


# --- a busy tree: the mutation finishes, the link waits for a free thread -----------------


@pytest.mark.parametrize(("kind", "name"), _SHAPES, ids=_IDS)
def test_a_busy_tree_defers_the_link_until_the_thread_holds_no_lock(
    kind: str, name: str, monkeypatch: pytest.MonkeyPatch, lock_watch: list[str]
) -> None:
    foreign_root, foreign = _tree_with()
    owner = _make_owner(kind, foreign)
    settling, seen = _watch_settle(monkeypatch, owner)
    holder = _Holder(foreign._tracking_tree_lock)
    try:
        thread, errors = _run_in_thread(lambda: _shape(kind, name)(owner))
        # The mutation did not wait for the busy tree: it reached the settle step.
        assert settling.wait(WAIT)
        assert seen["owned"] is False
        assert owner._tracking_tree_lock is not foreign._tracking_tree_lock
        assert not _linked(owner, foreign)
        assert _calls_of(owner) == 1
    finally:
        holder.stop()
    thread.join(WAIT)
    assert not thread.is_alive()
    assert errors == []
    assert _linked(owner, foreign)
    assert (
        owner._tracking_tree_lock is foreign._tracking_tree_lock is foreign_root._tracking_tree_lock
    )
    assert owner._tracking_unlinked_counts == {}
    assert _calls_of(owner) == 1
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


@pytest.mark.parametrize(("kind", "name"), _SHAPES, ids=_IDS)
def test_a_free_tree_is_linked_inside_the_mutation_without_deferring(
    kind: str, name: str, monkeypatch: pytest.MonkeyPatch, lock_watch: list[str]
) -> None:
    _foreign_root, foreign = _tree_with()
    owner = _make_owner(kind, foreign)

    def never(self: TrackBase, record: Any) -> None:  # noqa: ANN401  # a _DeferredLink
        raise AssertionError("a free tree must not be deferred")

    monkeypatch.setattr(TrackBase, "_tracking_settle_link", never)
    _shape(kind, name)(owner)
    assert _linked(owner, foreign)
    assert owner._tracking_tree_lock is foreign._tracking_tree_lock
    assert _calls_of(owner) == 1
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


# --- two threads linking each other's trees through hooks ---------------------------------


def _cross_link(
    kind_left: str, name_left: str, kind_right: str, name_right: str
) -> tuple[Any, Any, TrackBase, TrackBase]:
    """Run two threads whose hooks meet at a barrier, each then linking the other's tree."""
    left_root, left_node = _tree_with()
    right_root, right_node = _tree_with()
    left = _make_owner(kind_left, right_node)
    right = _make_owner(kind_right, left_node)
    barrier = threading.Barrier(2, timeout=WAIT)
    left.gate = right.gate = barrier.wait
    # Each owner joins its own tree, so the hook runs under that tree's lock.
    left_root["owner"] = left
    right_root["owner"] = right
    runs = [
        _run_in_thread(lambda: _shape(kind_left, name_left)(left)),
        _run_in_thread(lambda: _shape(kind_right, name_right)(right)),
    ]
    for thread, _errors in runs:
        thread.join(WAIT * 2)
    assert not any(thread.is_alive() for thread, _errors in runs), "deadlock"
    assert all(errors == [] for _thread, errors in runs)
    return left, right, left_node, right_node


@pytest.mark.parametrize(("kind", "name"), _SHAPES, ids=_IDS)
def test_hooks_that_link_each_others_trees_do_not_deadlock(
    kind: str, name: str, lock_watch: list[str]
) -> None:
    left, right, left_node, right_node = _cross_link(kind, name, kind, name)
    assert _linked(left, right_node)
    assert _linked(right, left_node)
    assert left._tracking_tree_lock is right._tracking_tree_lock
    assert _calls_of(left) == 1
    assert _calls_of(right) == 1
    assert left._tracking_unlinked_counts == {}
    assert right._tracking_unlinked_counts == {}
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (("dict", "update_pair_list"), ("list", "extend")),
        (("list", "insert"), ("attr", "declared")),
        (("attr", "added_then_assigned"), ("dict", "setdefault")),
    ],
    ids=["dict-list", "list-attr", "attr-dict"],
)
def test_hooks_of_different_container_types_do_not_deadlock(
    first: tuple[str, str], second: tuple[str, str], lock_watch: list[str]
) -> None:
    left, right, left_node, right_node = _cross_link(*first, *second)
    assert _linked(left, right_node)
    assert _linked(right, left_node)
    assert left._tracking_tree_lock is right._tracking_tree_lock
    assert lock_watch == []


def test_repeated_cross_link_races_with_hooks_complete(lock_watch: list[str]) -> None:
    for _ in range(25):
        left_root, left_node = _tree_with()
        right_root, right_node = _tree_with()
        left = HookList(target=right_node)
        right = HookDict(target=left_node)
        left_root["o"] = left
        right_root["o"] = right
        barrier = threading.Barrier(2, timeout=WAIT)

        def one(left: HookList = left, barrier: threading.Barrier = barrier) -> None:
            barrier.wait()
            left.extend([SENTINEL, 1])

        def two(right: HookDict = right, barrier: threading.Barrier = barrier) -> None:
            barrier.wait()
            right.update({"a": SENTINEL, "b": 2})

        pairs = [_run_in_thread(one), _run_in_thread(two)]
        for thread, errors in pairs:
            thread.join(WAIT)
            assert not thread.is_alive()
            assert errors == []
        assert _linked(left, right_node)
        assert _linked(right, left_node)
        assert left._tracking_tree_lock is right._tracking_tree_lock
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


# --- a hook that mutates the container or links children ----------------------------------


class NestedList(HookList):
    """List whose hook appends a value of the other tree to itself, once."""

    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        if value == "outer" and not getattr(self, "busy", False):
            self.busy = True
            TrackedList.append(self, SENTINEL)
        return super()._tracking_convert_item(value, location)


class NestedDict(HookDict):
    """Dict whose hook stores a value of the other tree under another key, once."""

    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        if value == "outer" and not getattr(self, "busy", False):
            self.busy = True
            TrackedDict.__setitem__(self, "inner", SENTINEL)
        return super()._tracking_convert_item(value, location)


class WrappingList(HookList):
    """List whose hook returns a new container that holds a value of the other tree."""

    def _tracking_convert_item(self, value: object, location: object = "") -> object:
        super()._tracking_convert_item(value, location)
        return TrackedDict(child=self.target) if value == "wrap" else value


@pytest.mark.parametrize(
    ("make", "call"),
    [
        (lambda t: NestedList(target=t), lambda o: o.append("outer")),
        (lambda t: NestedDict(target=t), lambda o: o.__setitem__("k", "outer")),
        (lambda t: NestedList([1], target=t), lambda o: o.__setitem__(0, "outer")),
        (lambda t: NestedDict(target=t), lambda o: o.update({"k": "outer"})),
    ],
    ids=["list-append", "dict-setitem", "list-setitem", "dict-update"],
)
def test_a_hook_that_mutates_its_own_container_defers_a_busy_tree(
    make: Callable[[TrackBase], Any],
    call: Callable[[Any], object],
    monkeypatch: pytest.MonkeyPatch,
    lock_watch: list[str],
) -> None:
    foreign_root, foreign = _tree_with()
    owner = make(foreign)
    settling, seen = _watch_settle(monkeypatch, owner)
    holder = _Holder(foreign._tracking_tree_lock)
    try:
        thread, errors = _run_in_thread(lambda: call(owner))
        assert settling.wait(WAIT)
        assert seen["owned"] is False
        assert not _linked(owner, foreign)
    finally:
        holder.stop()
    thread.join(WAIT)
    assert not thread.is_alive()
    assert errors == []
    assert _linked(owner, foreign)
    assert owner._tracking_tree_lock is foreign_root._tracking_tree_lock
    assert _calls_of(owner) == 1
    assert owner._tracking_unlinked_counts == {}
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


def test_a_hook_that_builds_a_container_around_a_busy_tree_defers_the_link(
    monkeypatch: pytest.MonkeyPatch, lock_watch: list[str]
) -> None:
    foreign_root, foreign = _tree_with()
    owner = WrappingList(target=foreign)
    settling, seen = _watch_settle(monkeypatch, owner)
    holder = _Holder(foreign._tracking_tree_lock)
    try:
        thread, errors = _run_in_thread(lambda: owner.append("wrap"))
        assert settling.wait(WAIT)
        assert seen["owned"] is False
    finally:
        holder.stop()
    thread.join(WAIT)
    assert not thread.is_alive()
    assert errors == []
    wrapper = owner[0]
    assert _linked(wrapper, foreign)
    assert _linked(owner, wrapper)
    assert owner._tracking_tree_lock is foreign_root._tracking_tree_lock
    assert wrapper._tracking_unlinked_counts == {}
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


# --- construction -------------------------------------------------------------------------


def test_construction_with_a_hook_value_and_a_parent_waits_for_no_second_lock(
    lock_watch: list[str],
) -> None:
    foreign_root, foreign = _tree_with()
    parent_root, parent = _tree_with("p")
    made = HookDict({"k": SENTINEL}, target=foreign, tracking_parent=parent)
    assert _linked(made, foreign)
    assert _linked(parent, made)
    assert parent_root._tracking_tree_lock is foreign_root._tracking_tree_lock
    assert _calls_of(made) == 1
    assert lock_watch == []


def test_a_declared_field_set_before_construction_links_without_a_second_wait(
    lock_watch: list[str],
) -> None:
    _foreign_root, foreign = _tree_with()
    _parent_root, parent = _tree_with("p")

    class Early(TrackedAttr):
        _tracking_fields = ("field",)

        def __init__(self, **kwargs: Any) -> None:  # noqa: ANN401  # forwarded
            self.field = foreign
            super().__init__(**kwargs)

    made = Early(tracking_parent=parent)
    assert _linked(made, foreign)
    assert _linked(parent, made)
    assert lock_watch == []


# --- the hook runs once per stored value --------------------------------------------------


@pytest.mark.parametrize("busy", [False, True], ids=["free", "busy"])
def test_the_hook_is_called_once_per_stored_value(busy: bool) -> None:
    foreign_root, foreign = _tree_with()
    other_root, other = _tree_with("m")
    owner = HookList(target=foreign)
    holder = _Holder(foreign._tracking_tree_lock) if busy else None
    thread, errors = _run_in_thread(lambda: owner.extend([SENTINEL, other, SENTINEL, 5]))
    if holder is not None:
        holder.stop()
    thread.join(WAIT)
    assert not thread.is_alive()
    assert errors == []
    assert owner.calls == [SENTINEL, other, SENTINEL, 5]
    assert owner._tracking_child_tracked_items[foreign._tracking_uuid]["count"] == 2
    assert owner._tracking_child_tracked_items[other._tracking_uuid]["count"] == 1
    assert owner._tracking_tree_lock is foreign_root._tracking_tree_lock
    assert owner._tracking_tree_lock is other_root._tracking_tree_lock


# --- a failed call leaves nothing behind ---------------------------------------------------


@pytest.mark.parametrize(
    "call",
    [
        lambda o: o.extend([SENTINEL, "boom"]),
        lambda o: o.__iadd__([SENTINEL, "boom"]),
        lambda o: o.__setitem__(slice(0, 1), [SENTINEL, "boom"]),
    ],
    ids=["extend", "iadd", "slice"],
)
def test_a_list_call_that_fails_after_a_deferred_link_leaves_nothing(
    call: Callable[[HookList], object],
) -> None:
    foreign_root, foreign = _tree_with()
    owner = HookList([1], target=foreign)
    owner.fail_on = "boom"
    changes = len(owner.tracking_changes())
    foreign_changes = len(foreign.tracking_changes())
    holder = _Holder(foreign._tracking_tree_lock)
    try:
        # The failed call needs no link, so it must finish while the tree is still busy.
        thread, errors = _run_in_thread(lambda: call(owner))
        thread.join(WAIT)
        assert not thread.is_alive()
    finally:
        holder.stop()
    assert len(errors) == 1
    assert isinstance(errors[0], ValueError)
    assert list(owner) == [1]
    assert not _linked(owner, foreign)
    assert owner._tracking_uuid not in foreign._tracking_parents
    assert owner._tracking_unlinked_counts == {}
    assert list(owner._tracking_child_tracked_items) == []
    assert owner._tracking_tree_lock is not foreign_root._tracking_tree_lock
    assert len(owner.tracking_changes()) == changes
    assert len(foreign.tracking_changes()) == foreign_changes
    assert foreign._tracking_locked is False
    assert _trackbase._deferred_total == 0


@pytest.mark.parametrize(
    "call",
    [
        lambda o: o.update([("a", SENTINEL), ("b", "boom")]),
        lambda o: o.update({"a": SENTINEL, "b": "boom"}),
        lambda o: o.__ior__({"a": SENTINEL, "b": "boom"}),
    ],
    ids=["update-pairs", "update-mapping", "ior"],
)
def test_a_dict_call_that_fails_after_a_deferred_link_leaves_nothing(
    call: Callable[[HookDict], object],
) -> None:
    foreign_root, foreign = _tree_with()
    owner = HookDict(target=foreign)
    owner.fail_on = "boom"
    changes = len(owner.tracking_changes())
    holder = _Holder(foreign._tracking_tree_lock)
    try:
        thread, errors = _run_in_thread(lambda: call(owner))
        thread.join(WAIT)
        assert not thread.is_alive()
    finally:
        holder.stop()
    assert len(errors) == 1
    assert isinstance(errors[0], ValueError)
    assert dict(owner) == {}
    assert not _linked(owner, foreign)
    assert owner._tracking_uuid not in foreign._tracking_parents
    assert owner._tracking_unlinked_counts == {}
    assert owner._tracking_tree_lock is not foreign_root._tracking_tree_lock
    assert len(owner.tracking_changes()) == changes
    assert _trackbase._deferred_total == 0


def test_a_locked_container_refuses_before_the_hook_runs() -> None:
    _foreign_root, foreign = _tree_with()
    owner = HookList(target=foreign)
    owner.lock()
    with pytest.raises(RuntimeError, match="locked"):
        owner.append(SENTINEL)
    assert owner.calls == []
    assert not _linked(owner, foreign)
    assert _trackbase._deferred_total == 0


def test_a_value_removed_before_the_link_is_settled_is_never_linked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    foreign_root, foreign = _tree_with()
    owner = HookList(target=foreign)
    original = TrackBase._tracking_settle_link
    removed = threading.Event()

    def settle(self: TrackBase, record: Any) -> None:  # noqa: ANN401  # a _DeferredLink
        # Another call took the value out again before the thread was free to link it.
        owner.pop()
        removed.set()
        original(self, record)

    monkeypatch.setattr(TrackBase, "_tracking_settle_link", settle)
    holder = _Holder(foreign._tracking_tree_lock)
    try:
        thread, errors = _run_in_thread(lambda: owner.append(SENTINEL))
        thread.join(WAIT)
        # Nothing was left to link, so the busy tree was never waited for.
        assert not thread.is_alive()
    finally:
        holder.stop()
    assert errors == []
    assert removed.is_set()
    assert list(owner) == []
    assert not _linked(owner, foreign)
    assert owner._tracking_unlinked_counts == {}
    assert owner._tracking_tree_lock is not foreign_root._tracking_tree_lock
    assert _trackbase._deferred_total == 0


def test_a_store_made_inside_a_lock_hold_is_linked_when_the_hold_ends(
    lock_watch: list[str],
) -> None:
    _foreign_root, foreign = _tree_with()
    owner = HookDict(target=foreign)
    stored = threading.Event()

    def work() -> None:
        with _trackbase._TreeLockHold(owner):
            owner["k"] = SENTINEL
            # The store returned although the other tree is busy and this lock is held.
            assert not _linked(owner, foreign)
            stored.set()

    holder = _Holder(foreign._tracking_tree_lock)
    try:
        thread, errors = _run_in_thread(work)
        assert stored.wait(WAIT)
    finally:
        holder.stop()
    thread.join(WAIT)
    assert not thread.is_alive()
    assert errors == []
    assert _linked(owner, foreign)
    assert _trackbase._deferred_total == 0
    assert lock_watch == []


def test_a_link_that_fails_to_settle_does_not_hold_back_the_next(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _first_root, first = _tree_with()
    _second_root, second = _tree_with()
    targets = {"first": first, "second": second}

    class TwoTargets(TrackedList):
        def _tracking_convert_item(self, value: Any, location: object = "") -> object:  # noqa: ANN401  # any stored value
            return targets[value]

    owner = TwoTargets()
    original = TrackBase._tracking_settle_link
    settling = threading.Event()

    def settle(self: TrackBase, record: Any) -> None:  # noqa: ANN401  # a _DeferredLink
        settling.set()
        if record.child is first:
            raise ValueError("cannot link")
        original(self, record)

    monkeypatch.setattr(TrackBase, "_tracking_settle_link", settle)
    settled: list[int] = []
    holders = [_Holder(node._tracking_tree_lock) for node in (first, second)]

    def work() -> None:
        try:
            owner.extend(["first", "second"])
        finally:
            settled.append(len(_trackbase._calls.deferred))

    try:
        thread, errors = _run_in_thread(work)
        # Free the trees only after both links were deferred.
        assert settling.wait(WAIT)
    finally:
        for holder in holders:
            holder.stop()
    thread.join(WAIT)
    assert not thread.is_alive()
    assert [str(error) for error in errors] == ["cannot link"]
    assert settled == [0]
    assert _linked(owner, second)
    assert _trackbase._deferred_total == 0


def test_deferred_links_are_not_left_behind_by_the_suite() -> None:
    assert _trackbase._deferred_total == 0
