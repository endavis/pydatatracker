"""Each tracked call owns its context, and a former parent records nothing for a child it lost."""

import ast
import inspect
import textwrap
import threading
from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import _call_context, _calls, _lock_owned
from pydatatracker.utils.changelog import ChangeLogEntry


def _view(entry: ChangeLogEntry) -> dict[str, Any]:
    return {k: entry.extra.get(k) for k in ("action", "location", "value", "method")}


def test_context_is_not_an_instance_attribute() -> None:
    for node in (TrackedDict(), TrackedList(), TrackedAttr()):
        assert not hasattr(node, "_tracking_context")
        assert "_tracking_context" not in vars(node)


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        (TrackedList.append, ["self", "item"]),
        (TrackedList.__setitem__, ["self", "index", "item"]),
        (TrackedList.sort, ["self", "key", "reverse"]),
        (TrackedDict.__setitem__, ["self", "key", "value"]),
        (TrackedDict.pop, ["self", "key", "default"]),
        (TrackedDict.update, ["self", "args", "kwargs"]),
    ],
)
def test_public_signature_has_no_context(method: Callable[..., Any], expected: list[str]) -> None:
    assert list(inspect.signature(method).parameters) == expected
    # the source-level signature, which griffe and the API pages read, has no context either
    tree = ast.parse(textwrap.dedent(inspect.getsource(inspect.unwrap(method))))
    func = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef))
    written = [a.arg for a in func.args.args] + [
        a.arg for a in (func.args.vararg, func.args.kwarg) if a
    ]
    assert "ctx" not in written


def test_subclass_override_calling_super_still_works() -> None:
    class Audited(TrackedList):
        def append(self, item: int) -> None:
            super().append(item)
            super().append(item * 2)

    items = Audited()
    items.append(3)
    assert list(items) == [3, 6]
    assert [_view(e) for e in items.tracking_changes()[1:]] == [
        {"action": "add", "location": 0, "value": "3", "method": "append"},
        {"action": "add", "location": 1, "value": "6", "method": "append"},
    ]


def test_nested_mutator_on_same_object_keeps_each_context() -> None:
    class Nesting(TrackedDict):
        def _tracking_store_item(
            self,
            value: Any,  # noqa: ANN401  # mirrors the base signature
            location: Any = "",  # noqa: ANN401  # mirrors the base signature
        ) -> Any:  # noqa: ANN401  # mirrors the base signature
            if value == "outer":
                self["inner"] = "side"  # a tracked call inside the outer call's body
            return super()._tracking_store_item(value, location)

    d = Nesting()
    d["key"] = "outer"
    assert [_view(e) for e in d.tracking_changes()[1:]] == [
        {"action": "add", "location": "inner", "value": "'side'", "method": "__setitem__"},
        {"action": "add", "location": "key", "value": "'outer'", "method": "__setitem__"},
    ]


def test_observer_mutating_its_container_keeps_each_context() -> None:
    d = TrackedDict()

    def follow_up(entry: ChangeLogEntry) -> None:
        if entry.extra.get("location") == "a":
            d["b"] = 2

    d.tracking_add_observer(follow_up)
    d["a"] = 1
    d["c"] = 3
    assert [_view(e) for e in d.tracking_changes()[1:]] == [
        {"action": "add", "location": "a", "value": "1", "method": "__setitem__"},
        {"action": "add", "location": "b", "value": "2", "method": "__setitem__"},
        {"action": "add", "location": "c", "value": "3", "method": "__setitem__"},
    ]


def test_former_parent_records_no_stray_entry() -> None:
    root, child = TrackedDict(), TrackedDict()

    def drop_when_done(entry: ChangeLogEntry) -> None:
        if "c" in root:
            del root["c"]

    child.tracking_add_observer(drop_when_done)
    root["c"] = child
    before = len(root.tracking_changes())
    child["k"] = 1
    # only the observer's own deletion of "c" is recorded, nothing for the child's "k"
    assert [_view(e)["location"] for e in root.tracking_changes()[before:]] == ["c"]
    assert child._tracking_uuid not in root._tracking_child_tracked_items
    assert all(e.tracked_item_uuid == root._tracking_uuid for e in root.tracking_changes())


class _Declared(TrackedAttr):
    _tracking_fields = ("kid",)

    def __init__(self) -> None:
        super().__init__()
        self.kid: Any = None


class _Added(TrackedAttr):
    def __init__(self) -> None:
        super().__init__()
        self.kid: Any = None
        self.tracking_add_attribute_to_monitor("kid")


@pytest.mark.parametrize("make", [_Declared, _Added])
def test_trackedattr_former_parent_records_no_stray_entry(make: Callable[[], Any]) -> None:
    parent = make()
    child = TrackedDict()

    def drop_when_done(entry: ChangeLogEntry) -> None:
        if parent.kid is child:
            parent.kid = None

    child.tracking_add_observer(drop_when_done)
    parent.kid = child
    before = len(parent.tracking_changes())
    child["k"] = 1
    assert [e.extra.get("location") for e in parent.tracking_changes()[before:]] == [
        "kid"
    ]  # only the observer's own clearing of the attribute
    assert parent.kid is None


def test_still_linked_parent_forwards_child_entries() -> None:
    root = TrackedDict()
    root["c"] = TrackedDict()
    before = len(root.tracking_changes())
    root["c"]["k"] = 1
    assert [_view(e)["location"] for e in root.tracking_changes()[before:]] == ["c:k"]


class _WatchedLock:
    """Wrap an ``RLock`` and set an event when the thread named ``watch`` asks for it."""

    def __init__(self, watch: str, asked: threading.Event) -> None:
        self._lock = threading.RLock()
        self._watch = watch
        self._asked = asked

    def acquire(self, *args: Any, **kwargs: Any) -> bool:  # noqa: ANN401  # stand-in for RLock.acquire, which takes any args
        if threading.current_thread().name == self._watch:
            self._asked.set()
        return self._lock.acquire(*args, **kwargs)

    def release(self) -> None:
        self._lock.release()


def test_unlinking_in_an_observer_keeps_other_threads_out_of_the_unfinished_call() -> None:
    detached = threading.Event()
    t2_asked = threading.Event()
    problems: list[str] = []

    pending = TrackedList()
    done = TrackedList()
    task = TrackedDict({"status": "new", "sub": TrackedDict()})
    pending.append(task)
    for node in (pending, done, task):
        node._tracking_tree_lock = _WatchedLock("T2", t2_asked)  # type: ignore[assignment]

    def move_when_done(entry: ChangeLogEntry) -> None:
        if entry.extra.get("value") != "'done'":
            return
        pending.remove(task)
        done.append(task)
        detached.set()
        # T2 has asked for the lock while this call still owns it: it is blocked.
        if not t2_asked.wait(10):
            problems.append("T2 never asked for the tree lock")
            return
        if not _lock_owned(task._tracking_tree_lock):
            problems.append("T1 no longer owns the tree lock")
        if [_view(e)["location"] for e in task.tracking_changes()[1:]] != ["status"]:
            problems.append("T2 changed the task before T1's call finished")

    task.tracking_add_observer(move_when_done, priority=90)

    def t1() -> None:
        task["status"] = "done"

    def t2() -> None:
        detached.wait(10)
        task["sub"] = 5

    a = threading.Thread(target=t1, name="T1")
    b = threading.Thread(target=t2, name="T2")
    a.start()
    b.start()
    a.join(10)
    b.join(10)
    assert not a.is_alive()
    assert not b.is_alive()
    assert problems == []
    assert dict(task) == {"status": "done", "sub": 5}
    assert [_view(e) for e in task.tracking_changes()[1:]] == [
        {"action": "update", "location": "status", "value": "'done'", "method": "__setitem__"},
        {"action": "update", "location": "sub", "value": "5", "method": "__setitem__"},
    ]


def test_body_exception_leaves_the_stack_balanced() -> None:
    d = TrackedDict()
    with pytest.raises(TypeError):
        d[[]] = 1  # unhashable key raises inside the body
    assert _calls.stack == []
    d["a"] = 1
    assert _calls.stack == []
    assert [_view(e)["location"] for e in d.tracking_changes()[1:]] == ["a"]


def test_body_outside_its_call_has_no_context() -> None:
    d = TrackedDict()
    with pytest.raises(RuntimeError, match="outside its tracked call"):
        _call_context(d)
    other = TrackedDict()

    class Probe(TrackedDict):
        def _tracking_store_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # mirrors the base signature
            with pytest.raises(RuntimeError):
                _call_context(other)  # another object's call is not this one's
            return super()._tracking_store_item(value, location)

    Probe()["k"] = 1
