"""What a ``TrackedAttr`` records, field by field, for changes, locks and unlocks (#261)."""

from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList

RAISED = "observer failed"


class Fields(TrackedAttr):
    tracking_fields = ("f", "g")
    f: Any
    g: Any


def failing(_entry: ChangeLogEntry) -> None:
    raise ValueError(RAISED)


def details(entry: ChangeLogEntry | None) -> dict[str, Any]:
    """Return everything the entry says about the change; values are kept as text."""
    assert entry is not None
    return {name: value for name, value in entry.extra.items() if name != "type"}


def actions(node: Any) -> list[tuple[str, tuple[Any, ...]]]:  # noqa: ANN401  # any container
    return [
        (entry.action, entry.path) for entry in node.tracking_changes() if entry.action != "init"
    ]


# --- assignments and deletes ----------------------------------------------------------------


def test_an_assignment_records_the_value_before_and_after() -> None:
    obj = Fields()
    obj.f = 1
    obj.f = 2
    assert details(obj.tracking_last_change()) == {
        "action": "update",
        "method": "__setattr__",
        "location": "f",
        "value": "2",
        "old_value": "1",
        "attribute_locked": "False",
        "data_pre_change": "1",
        "data_post_change": "2",
        "locked": "False",
    }


def test_a_delete_records_the_value_that_was_held() -> None:
    obj = Fields()
    obj.f = 2
    del obj.f
    assert details(obj.tracking_last_change()) == {
        "action": "remove",
        "method": "__delattr__",
        "location": "f",
        "value": "2",
        "attribute_locked": "False",
        "data_pre_change": "2",
        "locked": "False",
    }


def test_an_assignment_after_a_delete_records_that_nothing_was_held() -> None:
    obj = Fields()
    obj.f = 2
    del obj.f
    obj.f = 3
    assert details(obj.tracking_last_change()) == {
        "action": "update",
        "method": "__setattr__",
        "location": "f",
        "value": "3",
        "attribute_locked": "False",
        "data_pre_change": "None",
        "data_post_change": "3",
        "locked": "False",
    }
    obj.f = 4
    assert details(obj.tracking_last_change())["old_value"] == "3"


def test_a_mixin_can_declare_the_fields() -> None:
    class Mixin:
        tracking_fields = ("x",)

    class Mixed(Mixin, TrackedAttr):  # type: ignore[misc]  # the mixin's plain tuple wins
        x: int

    obj = Mixed()
    obj.x = 1
    assert actions(obj) == []
    obj.x = 2
    assert actions(obj) == [("update", ("x",))]


# --- counts of a value held under several attributes ----------------------------------------


def test_a_value_the_hook_stores_as_well_is_counted_twice() -> None:
    class Both(TrackedAttr):
        tracking_fields = ("other",)
        other: Any
        late: Any

        def _tracking_convert_value(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            if location == "late":
                self.other = value
            return value

    obj = Both()
    child: TrackedDict[str, Any] = TrackedDict()
    obj.tracking_add_attribute_to_monitor("late")
    obj.late = child
    assert obj.other is child
    assert obj._tracking_child_tracked_items[child._tracking_uuid]["count"] == 2
    del obj.late
    child["x"] = 1
    entry = obj.tracking_last_change()
    assert entry is not None
    assert entry.path == ("other", "x")


def test_a_value_under_two_attributes_gives_one_entry_per_change() -> None:
    obj = Fields()
    child: TrackedDict[str, Any] = TrackedDict()
    obj.f = child
    obj.g = child
    child["x"] = 1
    assert actions(obj) == [("add", ("f", "x"))]


def test_a_value_put_in_behind_the_objects_back_can_be_replaced() -> None:
    obj = Fields()
    obj.f = 0
    child: TrackedDict[str, Any] = TrackedDict()
    obj.__dict__["f"] = child
    obj.f = 1
    assert obj._tracking_unlinked_counts == {}
    obj.__dict__["f"] = child
    del obj.f
    assert obj._tracking_unlinked_counts == {}


def test_a_value_also_put_in_behind_the_objects_back_is_counted_there_too() -> None:
    obj = Fields()
    child: TrackedDict[str, Any] = TrackedDict()
    obj.f = 0
    obj.__dict__["f"] = child
    obj.tracking_add_attribute_to_monitor("late")
    obj.late = child
    assert obj._tracking_child_tracked_items[child._tracking_uuid]["count"] == 2


def test_a_field_is_converted_with_its_name() -> None:
    places: list[Any] = []

    class Recording(Fields):
        def _tracking_convert_value(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            places.append(location)
            return value

    obj = Recording()
    obj.f = 1
    obj.g = 1
    obj.f = 2  # monitored by now
    assert places == ["f", "g", "f"]


def test_plain_values_are_never_counted_as_waiting() -> None:
    obj = Fields()
    obj.f = [1]
    obj.g = object()
    obj.f = {"a": 1}
    assert obj._tracking_unlinked_counts == {}


# --- locks ----------------------------------------------------------------------------------


def test_locking_one_attribute_records_one_entry_for_the_object_and_its_parent() -> None:
    obj = Fields()
    child: TrackedDict[str, Any] = TrackedDict()
    obj.f = child
    parent: TrackedDict[str, Any] = TrackedDict(obj=obj)
    before = len(parent.tracking_changes())

    obj.tracking_lock("f")
    assert actions(obj) == [("lock", ("f",))]
    assert details(obj.tracking_last_change()) == {
        "action": "lock",
        "method": "_tracking_lock_attribute",
        "attribute_name": "f",
        "attribute_locked": "True",
        "locked": "False",
    }
    assert actions(child) == [("lock", ())]

    obj.tracking_unlock("f")
    assert actions(obj) == [("lock", ("f",)), ("unlock", ("f",))]
    assert details(obj.tracking_last_change()) == {
        "action": "unlock",
        "attribute_name": "f",
        "attribute_locked": "False",
        "locked": "False",
    }
    assert actions(child) == [("lock", ()), ("unlock", ())]
    new = parent.tracking_changes()[before:]
    assert [(e.action, e.path) for e in new] == [("lock", ("obj", "f")), ("unlock", ("obj", "f"))]


def test_locking_the_object_gives_its_parent_one_entry() -> None:
    obj = Fields()
    child: TrackedDict[str, Any] = TrackedDict()
    obj.f = child
    obj.g = 1
    parent: TrackedDict[str, Any] = TrackedDict(obj=obj)
    before = len(parent.tracking_changes())

    obj.tracking_lock()
    assert actions(obj) == [("lock", ("f",)), ("lock", ("g",)), ("lock", ())]
    assert details(obj.tracking_last_change()) == {
        "action": "lock",
        "method": "lock",
        "locked": "True",
    }
    obj.tracking_unlock()
    assert actions(obj)[3:] == [("unlock", ("f",)), ("unlock", ("g",)), ("unlock", ())]
    assert details(obj.tracking_last_change()) == {"action": "unlock", "locked": "False"}
    assert actions(child) == [("lock", ()), ("unlock", ())]
    new = parent.tracking_changes()[before:]
    assert [(e.action, e.path) for e in new] == [("lock", ("obj",)), ("unlock", ("obj",))]


def test_locking_a_parent_of_the_object_gives_the_parent_one_entry() -> None:
    obj = Fields()
    obj.f = 1
    parent: TrackedDict[str, Any] = TrackedDict(obj=obj)
    parent.tracking_lock()
    parent.tracking_unlock()
    assert actions(parent) == [("lock", ()), ("unlock", ())]


def test_locking_an_attribute_whose_value_is_also_below_another_one() -> None:
    """The value's entry must not come back to the object through the other attribute."""
    obj = Fields()
    shared: TrackedDict[str, Any] = TrackedDict()
    obj.f = shared
    obj.g = TrackedDict(s=shared)
    obj.tracking_lock("f")
    assert actions(obj) == [("lock", ("f",))]
    assert actions(obj.g) == [("lock", ("s",))]


@pytest.mark.parametrize("make", [Fields, TrackedDict])
def test_an_item_unlocked_through_one_path_is_not_unlocked_again(make: type[Any]) -> None:
    shared = make()
    top: TrackedDict[str, Any] = TrackedDict(below=TrackedDict(s=shared), direct=shared)
    top.tracking_lock()
    top.tracking_unlock()
    assert actions(shared) == [("lock", ()), ("unlock", ())]


def test_a_value_reached_twice_gets_one_entry_per_lock_and_unlock() -> None:
    shared: TrackedDict[str, Any] = TrackedDict()
    left, right, top = Fields(), Fields(), Fields()
    left.f = shared
    right.f = shared
    top.f = left
    top.g = right
    top.tracking_lock()
    top.tracking_unlock()
    assert actions(shared) == [("lock", ()), ("unlock", ())]
    whole = [("lock", ("f",)), ("lock", ()), ("unlock", ("f",)), ("unlock", ())]
    assert actions(left) == whole
    assert actions(right) == whole


def test_a_shared_dict_child_gets_one_entry_per_lock_and_unlock() -> None:
    shared: TrackedDict[str, Any] = TrackedDict()
    left: TrackedList[Any] = TrackedList([shared])
    right: TrackedList[Any] = TrackedList([shared])
    top: TrackedDict[str, Any] = TrackedDict(left=left, right=right)
    top.tracking_lock()
    top.tracking_unlock()
    for node in (shared, left, right, top):
        assert actions(node) == [("lock", ()), ("unlock", ())]


def test_a_name_that_is_not_monitored_cannot_be_locked_or_unlocked() -> None:
    obj = Fields()
    rest = r" 'nope': it is not a monitored attribute of Fields\.$"
    with pytest.raises(ValueError, match="^Cannot lock" + rest):
        obj.tracking_lock("nope")
    with pytest.raises(ValueError, match="^Cannot unlock" + rest):
        obj.tracking_unlock("nope")


@pytest.mark.parametrize("name", ["f", ""], ids=["attribute", "object"])
def test_failures_while_locking_say_how_many_and_what_ran(name: str) -> None:
    obj = Fields()
    child: TrackedDict[str, Any] = TrackedDict()
    obj.f = child
    obj.tracking_add_observer(failing)
    child.tracking_add_observer(failing)
    count = 2 if name else 3
    with pytest.raises(ExceptionGroup, match=rf"^{count} observers raised during lock\(\)") as info:
        obj.tracking_lock(name)
    assert [str(e) for e in info.value.exceptions] == [RAISED] * count
    with pytest.raises(ExceptionGroup, match=rf"^{count} observers raised during unlock\(\)"):
        obj.tracking_unlock(name)


def test_failures_while_locking_a_dict_say_how_many_and_what_ran() -> None:
    child: TrackedDict[str, Any] = TrackedDict()
    parent: TrackedDict[str, Any] = TrackedDict(c=child)
    child.tracking_add_observer(failing)
    parent.tracking_add_observer(failing)
    with pytest.raises(ExceptionGroup, match=r"^2 observers raised during lock\(\)"):
        parent.tracking_lock()
    with pytest.raises(ExceptionGroup, match=r"^2 observers raised during unlock\(\)"):
        parent.tracking_unlock()


@pytest.mark.parametrize("make", [Fields, TrackedDict, TrackedList])
def test_an_item_a_parent_locks_says_so(make: type[Any]) -> None:
    child = make()
    parent: TrackedDict[str, Any] = TrackedDict(c=child)
    parent.tracking_lock()
    with pytest.raises(
        RuntimeError,
        match=rf"^{make.__name__} is locked by a parent and cannot be unlocked on its own; "
        r"unlock the parent instead\.$",
    ):
        child.tracking_unlock()


@pytest.mark.parametrize("whole", [True, False], ids=["object", "attribute"])
def test_a_locked_attribute_can_be_neither_set_nor_deleted(whole: bool) -> None:
    obj = Fields()
    obj.f = 1
    obj.tracking_lock("" if whole else "f")
    message = r"^Fields\.f is locked and cannot be modified\.$"
    with pytest.raises(RuntimeError, match=message):
        obj.f = 2
    with pytest.raises(RuntimeError, match=message):
        del obj.f
    assert obj.f == 1
