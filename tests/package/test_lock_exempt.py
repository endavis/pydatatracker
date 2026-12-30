"""Fields a whole-object lock leaves writable: ``tracking_lock_exempt`` (#272)."""

import copy
import pickle
import threading
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._locks import _TreeLockHold

WAIT = 20.0


class Line(TrackedAttr):
    """``sent`` is exempt, ``text`` is not."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("text", "sent")
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("sent",)
    text: Any
    sent: Any

    def __init__(self, **kwargs: Any) -> None:  # noqa: ANN401  # forwarded
        super().__init__(**kwargs)
        self.text = "a"
        self.sent = False


class Box(TrackedAttr):
    """Two exempt fields (``log``, ``note``) and two that are not (``a``, ``b``)."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("a", "b", "log", "note")
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("log", "note")
    a: Any
    b: Any
    log: Any
    note: Any

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)


class Plain(TrackedAttr):
    """The same fields, with no exemption."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("text", "sent")
    text: Any
    sent: Any

    def __init__(self) -> None:
        super().__init__()
        self.text = "a"
        self.sent = False


class Base(TrackedAttr):
    tracking_fields: ClassVar[tuple[str, ...]] = ("x", "y")
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("x",)


class Child(Base):
    tracking_fields: ClassVar[tuple[str, ...]] = ("z",)
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("z",)


class Mixin:
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("y",)


class Multi(Mixin, Child):
    pass


class Quiet(Child):
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ()


class Setter(TrackedAttr):
    """``log`` is exempt and its setter raises on request."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("log",)
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("log",)
    fail = False

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)

    @property
    def log(self) -> Any:  # noqa: ANN401  # any stored value
        return self.__dict__.get("log")

    @log.setter
    def log(self, value: Any) -> None:  # noqa: ANN401  # any stored value
        if Setter.fail:
            raise ValueError("refused")
        self.__dict__["log"] = value


class Converting(TrackedAttr):
    """``log`` is exempt; its conversion hook can be made to raise."""

    log: Any
    tracking_fields: ClassVar[tuple[str, ...]] = ("log",)
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("log",)
    fail = False

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)

    def _tracking_convert_value(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any
        if Converting.fail:
            raise ValueError("no conversion")
        return super()._tracking_convert_value(value, location)


class Outer(TrackedAttr):
    """Holds a ``Box`` in a non-exempt field."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("box",)
    box: Any

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)


def actions(obj: Any) -> list[str]:  # noqa: ANN401  # any tracked object
    return [c.extra["action"] for c in obj.tracking_changes()]


def locks(obj: Any) -> int:  # noqa: ANN401  # any tracked object
    return sum(1 for a in actions(obj) if a in {"lock", "unlock"})


def box_with(**fields: Any) -> Box:  # noqa: ANN401  # any value
    box = Box()
    for name, value in fields.items():
        setattr(box, name, value)
    return box


def is_locked(obj: Any) -> bool:  # noqa: ANN401  # any tracked object
    return bool(obj._tracking_locked)


def writable(node: Any) -> bool:  # noqa: ANN401  # any container
    try:
        node["probe"] = 1
    except RuntimeError:
        return False
    return True


# --- declaration ------------------------------------------------------------------------------


def test_exempt_field_is_writable_and_the_other_is_refused() -> None:
    line = Line()
    line.tracking_lock()
    line.sent = True
    assert line.sent is True
    with pytest.raises(RuntimeError, match="text is locked"):
        line.text = "b"
    assert line.text == "a"


def test_list_lock_reaches_line_and_exempts_sent() -> None:
    items: TrackedList[Any] = TrackedList(tracking_auto_convert=True)
    line = Line()
    items.append(line)
    items.tracking_lock()
    line.sent = True
    with pytest.raises(RuntimeError):
        line.text = "b"


def test_line_attached_to_a_locked_parent_keeps_the_exemption() -> None:
    items: TrackedList[Any] = TrackedList()
    items.tracking_lock()
    line = Line()
    items._tracking_add_child_tracked_item("0", line)
    assert is_locked(line)
    line.sent = True
    with pytest.raises(RuntimeError):
        line.text = "b"


def test_exempt_change_is_recorded_and_reaches_the_parent() -> None:
    items: TrackedList[Any] = TrackedList(tracking_auto_convert=True)
    line = Line()
    items.append(line)
    seen: list[ChangeLogEntry] = []
    items.tracking_add_observer(seen.append)
    items.tracking_lock()
    seen.clear()
    line.sent = True
    assert line.tracking_changes()[-1].extra["action"] == "update"
    assert items.tracking_changes()[-1].extra["action"] == "update"
    assert seen
    assert seen[-1].path == (0, "sent")


def test_unknown_name_raises_at_class_definition() -> None:
    with pytest.raises(ValueError, match="'ghost'"):

        class _Bad(TrackedAttr):
            tracking_fields = ("a",)
            tracking_lock_exempt = ("ghost",)


def test_name_monitored_only_at_runtime_raises() -> None:
    with pytest.raises(ValueError, match="'extra'"):

        class _Bad(TrackedAttr):
            tracking_lock_exempt = ("extra",)


def test_inherited_field_can_be_exempted() -> None:
    class Sub(Base):
        tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("y",)

    assert Sub._tracking_lock_exempt_fields == {"x", "y"}


def test_exemptions_combine_over_base_subclass_and_mixin() -> None:
    assert Child._tracking_lock_exempt_fields == {"x", "z"}
    assert Multi._tracking_lock_exempt_fields == {"x", "y", "z"}
    assert Base._tracking_lock_exempt_fields == {"x"}


def test_subclass_with_empty_tuple_removes_nothing() -> None:
    assert Quiet._tracking_lock_exempt_fields == {"x", "z"}


def test_without_the_declaration_everything_is_refused_and_entries_are_unchanged() -> None:
    plain = Plain()
    child: TrackedDict[Any, Any] = TrackedDict({"k": 1})
    plain.sent = child
    plain.tracking_lock()
    with pytest.raises(RuntimeError):
        plain.sent = True
    with pytest.raises(RuntimeError):
        plain.text = "b"
    assert is_locked(child)
    assert actions(plain)[-1] == "lock"
    assert plain._tracking_lock_exempt_fields == frozenset()


# --- by-name locks ----------------------------------------------------------------------------


@pytest.mark.parametrize("before", [True, False])
def test_by_name_lock_refuses_the_exempt_field(before: bool) -> None:
    line = Line()
    if before:
        line.tracking_lock("sent")
    line.tracking_lock()
    if not before:
        line.tracking_lock("sent")
    with pytest.raises(RuntimeError, match="sent is locked"):
        line.sent = True


def test_unlock_by_name_frees_exempt_but_not_the_other() -> None:
    line = Line()
    line.tracking_lock()
    line.tracking_lock("sent")
    line.tracking_unlock("sent")
    line.sent = True
    line.tracking_unlock("text")
    with pytest.raises(RuntimeError):
        line.text = "b"


def test_whole_unlock_clears_a_by_name_lock_on_an_exempt_field() -> None:
    line = Line()
    line.tracking_lock("sent")
    line.tracking_lock()
    line.tracking_unlock()
    line.sent = True
    line.text = "b"


@pytest.mark.parametrize("by_name_first", [True, False])
def test_container_follows_by_name_lock_while_whole_locked(by_name_first: bool) -> None:
    box = Box()
    box.log = {"k": 1}
    if by_name_first:
        box.tracking_lock("log")
    box.tracking_lock()
    if not by_name_first:
        assert not is_locked(box.log)
        box.tracking_lock("log")
    assert is_locked(box.log)
    box.tracking_unlock("log")
    assert not is_locked(box.log)
    box.log["k"] = 2


# --- first assignment and delete --------------------------------------------------------------


def test_first_assignment_delete_and_reassignment_of_exempt_field() -> None:
    box = Box()
    box.tracking_lock()
    box.log = 1
    box.log = 2
    del box.log
    box.log = 3
    assert box.log == 3
    assert actions(box)[-3:] == ["update", "remove", "update"]


def test_non_exempt_equivalents_are_refused() -> None:
    box = Box()
    box.a = 1
    box.tracking_lock()
    with pytest.raises(RuntimeError):
        box.b = 1
    with pytest.raises(RuntimeError):
        box.a = 2
    with pytest.raises(RuntimeError):
        del box.a
    assert box.a == 1


# --- containers -------------------------------------------------------------------------------


def test_container_in_exempt_field_only_is_not_locked() -> None:
    box = box_with(log={"k": 1})
    box.tracking_lock()
    assert not is_locked(box.log)
    assert writable(box.log)
    box.log["more"] = 2
    box.log.tracking_unlock()  # allowed: no parent locks it


def test_direct_lock_on_a_container_in_an_exempt_field_is_kept_by_the_walk() -> None:
    box = box_with(log={"k": 1})
    box.log.tracking_lock()
    box.tracking_lock()
    assert is_locked(box.log)
    box.log.tracking_unlock()
    assert writable(box.log)


def test_parent_lock_through_a_list_leaves_the_exempt_container_unlocked() -> None:
    items: TrackedList[Any] = TrackedList(tracking_auto_convert=True)
    box = box_with(log={"k": 1})
    items.append(box)
    items.tracking_lock()
    assert is_locked(box)
    assert not is_locked(box.log)
    assert writable(box.log)


@pytest.mark.parametrize("name", ["log", "note"])
def test_new_container_assigned_to_exempt_field_is_never_locked(name: str) -> None:
    box = Box()
    box.tracking_lock()
    first = TrackedDict({"k": 1})
    setattr(box, name, first)
    assert not is_locked(first)
    assert "lock" not in actions(first)
    assert writable(first)
    second = TrackedList([1])
    setattr(box, name, second)
    assert not is_locked(second)
    assert "lock" not in actions(second)
    second.append(2)


def test_held_by_exempt_and_non_exempt_field_stays_locked() -> None:
    shared = TrackedDict({"k": 1})
    box = Box()
    box.a = shared
    box.log = shared
    box.tracking_lock()
    assert is_locked(shared)
    box.tracking_unlock()
    assert not is_locked(shared)
    box.tracking_lock()
    box.log = 5  # the exempt holder goes
    assert is_locked(shared)
    box.log = shared
    del box.log
    assert is_locked(shared)
    box.tracking_unlock()
    assert not is_locked(shared)


def test_container_held_by_non_exempt_field_then_assigned_to_exempt_stays_locked() -> None:
    shared = TrackedDict({"k": 1})
    box = Box()
    box.a = shared
    box.tracking_lock()
    assert is_locked(shared)
    box.log = shared
    assert is_locked(shared)


@pytest.mark.parametrize("location", ["", "log", "a"])
def test_attached_only_child_of_a_locked_object_is_locked(location: str) -> None:
    box = Box()
    box.tracking_lock()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=box, tracking_location=location)
    assert is_locked(child)


def test_attached_child_stored_in_exempt_field_is_unlocked() -> None:
    box = Box()
    box.tracking_lock()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=box, tracking_location="log")
    assert is_locked(child)
    box.log = child
    assert not is_locked(child)
    assert writable(child)


def test_add_attribute_to_monitor_locks_a_container_an_exempt_field_holds() -> None:
    box = Box()
    shared = TrackedDict({"k": 1})
    box.log = shared
    box.__dict__["extra"] = shared
    box.tracking_lock()
    assert not is_locked(shared)
    box.tracking_add_attribute_to_monitor("extra")
    assert is_locked(shared)


def test_container_the_user_locked_stays_locked_in_a_second_exempt_field() -> None:
    box = box_with(log={"k": 1})
    box.tracking_lock()
    box.log.tracking_lock()
    box.note = box.log
    assert is_locked(box.log)


def test_another_parent_that_locks_it_keeps_it_locked() -> None:
    other: TrackedList[Any] = TrackedList(tracking_auto_convert=True)
    shared = TrackedDict({"k": 1})
    other.append(shared)
    box = Box()
    box.tracking_lock()
    other.tracking_lock()
    box.log = shared
    assert is_locked(shared)
    box.tracking_unlock()
    assert is_locked(shared)
    other.tracking_unlock()
    assert not is_locked(shared)


def test_container_locked_on_its_own_is_unlocked_by_the_store() -> None:
    box = Box()
    box.tracking_lock()
    own = TrackedDict({"k": 1})
    own.tracking_lock()
    box.log = own
    assert not is_locked(own)
    assert writable(own)


def test_plain_dict_assigned_to_exempt_field_is_writable() -> None:
    box = Box()
    box.tracking_lock()
    box.log = {"k": 1}
    assert isinstance(box.log, TrackedDict)
    box.log["k"] = 2
    assert box.log["k"] == 2


def test_deferred_link_in_exempt_field_settles_unlocked() -> None:
    box = Box()
    box.tracking_lock()
    child: TrackedDict[Any, Any] = TrackedDict({"k": 1})
    held, let_go = threading.Event(), threading.Event()

    def hold() -> None:
        with _TreeLockHold(child):
            held.set()
            let_go.wait(WAIT)

    thread = threading.Thread(target=hold, daemon=True)
    thread.start()
    assert held.wait(WAIT)
    try:
        with _TreeLockHold(box):
            box.log = child
            assert child._tracking_uuid not in box._tracking_child_tracked_items
            let_go.set()
            thread.join(WAIT)
    finally:
        let_go.set()
    assert child._tracking_uuid in box._tracking_child_tracked_items
    assert not is_locked(child)
    assert writable(child)


def test_value_waiting_on_a_cycle_in_an_exempt_field_links_unlocked_once_broken() -> None:
    box = Box()
    waiting: TrackedDict[Any, Any] = TrackedDict(tracking_auto_convert=True)
    waiting["b"] = box  # waiting holds box, so box holding waiting would close a cycle
    box.tracking_lock()
    before = actions(waiting)  # box's own lock entry reaches its parent, ``waiting``
    box.log = waiting
    assert waiting._tracking_uuid not in box._tracking_child_tracked_items
    assert not is_locked(waiting)
    del waiting["b"]
    assert waiting._tracking_uuid in box._tracking_child_tracked_items
    assert not is_locked(waiting)
    assert actions(waiting) == [*before, "remove"]
    waiting["k"] = 1


# --- copies and rollback ----------------------------------------------------------------------


def _pickle_round_trip(obj: Any) -> Any:  # noqa: ANN401  # any tracked object
    # Safe: the test pickles its own objects.
    return pickle.loads(pickle.dumps(obj))


COPIES: list[Callable[[Any], Any]] = [copy.copy, copy.deepcopy, _pickle_round_trip]
COPY_IDS = ["copy", "deepcopy", "pickle"]


@pytest.mark.parametrize("duplicate", COPIES, ids=COPY_IDS)
def test_copies_keep_the_exemption(duplicate: Callable[[Any], Any]) -> None:
    line = Line()
    line.tracking_lock()
    clone = duplicate(line)
    clone.sent = True
    with pytest.raises(RuntimeError):
        clone.text = "b"


@pytest.mark.parametrize(
    "duplicate", [copy.deepcopy, _pickle_round_trip], ids=["deepcopy", "pickle"]
)
def test_copied_exempt_container_is_unlocked_and_reaches_the_copy(
    duplicate: Callable[[Any], Any],
) -> None:
    box = box_with(log={"k": 1})
    box.tracking_lock()
    clone = duplicate(box)
    assert not is_locked(clone.log)
    clone.log["k"] = 2
    assert clone.tracking_changes()[-1].path[0] == "log"


def test_failing_store_leaves_an_attached_container_locked_and_attached() -> None:
    setter = Setter()
    setter.tracking_lock()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=setter, tracking_location="log")
    assert is_locked(child)
    Setter.fail = True
    try:
        with pytest.raises(ValueError, match="refused"):
            setter.log = child
    finally:
        Setter.fail = False
    assert is_locked(child)
    assert child._tracking_uuid in setter._tracking_child_tracked_items
    assert setter._tracking_child_tracked_items[child._tracking_uuid]["count"] <= 0


def test_failing_store_leaves_a_new_container_unlinked_with_its_lock_state() -> None:
    setter = Setter()
    setter.tracking_lock()
    child: TrackedDict[Any, Any] = TrackedDict({"k": 1})
    child.tracking_lock()
    Setter.fail = True
    try:
        with pytest.raises(ValueError, match="refused"):
            setter.log = child
    finally:
        Setter.fail = False
    assert child._tracking_uuid not in setter._tracking_child_tracked_items
    assert is_locked(child)
    assert child._tracking_parents == {}


def test_raising_conversion_hook_changes_nothing() -> None:
    conv = Converting()
    old = TrackedDict({"k": 1})
    conv.log = old
    conv.tracking_lock()
    new = TrackedDict({"j": 1})
    new.tracking_lock()
    Converting.fail = True
    try:
        with pytest.raises(ValueError, match="no conversion"):
            conv.log = new
    finally:
        Converting.fail = False
    assert conv.log is old
    assert not is_locked(old)
    assert new._tracking_uuid not in conv._tracking_child_tracked_items
    assert is_locked(new)
    assert old._tracking_uuid in conv._tracking_child_tracked_items


def test_outer_lock_reaches_box_and_leaves_its_exempt_container() -> None:
    outer = Outer()
    box = box_with(log={"k": 1}, a={"j": 1})
    outer.box = box
    outer.tracking_lock()
    assert is_locked(box)
    assert is_locked(box.a)
    assert not is_locked(box.log)
    box.log["k"] = 2
