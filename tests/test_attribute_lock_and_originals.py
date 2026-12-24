"""``TrackedAttr.tracking_lock(name)`` validation and original values of monitored attributes."""

import copy
import pickle
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from pydatatracker import TrackedAttr, TrackedDict


class Declared(TrackedAttr):
    """Declares ``hp`` and ``mp``; only ``hp`` is assigned."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("hp", "mp")

    def __init__(self) -> None:
        super().__init__()
        self.hp = 10


class Added(TrackedAttr):
    """Adds ``hp`` after setting it, and ``late`` before setting it."""

    def __init__(self) -> None:
        super().__init__()
        self.hp = 10
        self.mp = 3
        self.tracking_add_attribute_to_monitor("hp")
        self.tracking_add_attribute_to_monitor("late")


def _pickle_round_trip(obj: Any) -> Any:  # noqa: ANN401  # any tracked object
    return pickle.loads(pickle.dumps(obj))


COPIES: list[Callable[[Any], Any]] = [copy.copy, copy.deepcopy, _pickle_round_trip]
COPY_IDS = ["copy", "deepcopy", "pickle"]


def _actions(obj: Any) -> list[str]:  # noqa: ANN401  # any tracked object
    return [c.extra["action"] for c in obj.tracking_changes()]


@pytest.mark.parametrize("name", ["mp", "ghost"])
def test_lock_unmonitored_name_raises_and_changes_nothing(name: str) -> None:
    obj: Any = Added()
    before = len(obj.tracking_changes())
    with pytest.raises(ValueError, match="not a monitored attribute"):
        obj.tracking_lock(name)
    assert len(obj.tracking_changes()) == before
    assert not obj._tracking_locked_attributes
    obj.mp = 99
    assert obj.mp == 99


def test_lock_name_that_does_not_exist_raises() -> None:
    obj: Any = Added()
    with pytest.raises(ValueError, match="'ghost'"):
        obj.tracking_lock("ghost")


@pytest.mark.parametrize("cls", [Declared, Added])
def test_unlock_unmonitored_name_raises(cls: type[TrackedAttr]) -> None:
    obj: Any = cls()
    with pytest.raises(ValueError, match="not a monitored attribute"):
        obj.tracking_unlock("ghost")


def test_unlock_monitored_name_that_is_not_locked_is_a_no_op() -> None:
    obj: Any = Added()
    before = len(obj.tracking_changes())
    obj.tracking_unlock("hp")
    assert len(obj.tracking_changes()) == before


def test_lock_declared_unset_field_refuses_first_assignment() -> None:
    obj: Any = Declared()
    obj.tracking_lock("mp")
    assert obj.tracking_last_change().extra["action"] == "lock"
    with pytest.raises(RuntimeError):
        obj.mp = 1
    assert not hasattr(obj, "mp")
    obj.tracking_unlock("mp")
    obj.mp = 1
    assert obj.mp == 1


def test_lock_added_unset_name_refuses_first_assignment() -> None:
    obj: Any = Added()
    obj.tracking_lock("late")
    with pytest.raises(RuntimeError):
        obj.late = 1
    obj.tracking_unlock("late")
    obj.late = 1
    assert "start monitoring" in _actions(obj)


@pytest.mark.parametrize("cls", [Declared, Added])
def test_lock_deleted_name_refuses_reassignment(cls: type[TrackedAttr]) -> None:
    obj: Any = cls()
    del obj.hp
    obj.tracking_lock("hp")
    with pytest.raises(RuntimeError):
        obj.hp = 1


def test_unlock_all_clears_the_lock_on_an_unset_declared_field() -> None:
    obj: Any = Declared()
    obj.tracking_lock("mp")
    obj.tracking_unlock()
    obj.mp = 1
    assert obj.mp == 1


def test_lock_all_leaves_unset_names_to_the_whole_object_lock() -> None:
    obj: Any = Declared()
    obj.tracking_lock()
    with pytest.raises(RuntimeError):
        obj.mp = 1
    obj.tracking_unlock()
    obj.mp = 1


# --- original values -----------------------------------------------------------


def test_original_value_of_added_attribute_set_before_the_call() -> None:
    obj: Any = Added()
    obj.hp = 5
    assert obj.tracking_get_original_value("hp") == 10


def test_original_value_of_added_attribute_set_after_the_call() -> None:
    obj: Any = Added()
    obj.late = 7
    obj.late = 8
    assert obj.tracking_get_original_value("late") == 7


def test_original_value_of_declared_field() -> None:
    obj: Any = Declared()
    obj.hp = 5
    assert obj.tracking_get_original_value("hp") == 10


@pytest.mark.parametrize("name", ["hp", "late"])
def test_original_value_survives_delete_and_reassignment(name: str) -> None:
    obj: Any = Added()
    obj.late = 7
    original = obj.tracking_get_original_value(name)
    delattr(obj, name)
    assert obj.tracking_get_original_value(name) == original
    setattr(obj, name, 99)
    assert obj.tracking_get_original_value(name) == original


def test_original_value_unmonitored_name_raises_key_error() -> None:
    obj: Any = Added()
    with pytest.raises(KeyError, match="not a monitored attribute"):
        obj.tracking_get_original_value("mp")


def test_original_value_of_monitored_name_never_set_raises_distinct_key_error() -> None:
    obj: Any = Added()
    with pytest.raises(KeyError, match="never held a value"):
        obj.tracking_get_original_value("late")
    declared: Any = Declared()
    with pytest.raises(KeyError, match="never held a value"):
        declared.tracking_get_original_value("mp")


def test_original_value_is_the_converted_value_with_auto_convert() -> None:
    obj: Any = TrackedAttr(tracking_auto_convert=True)
    obj.d = {"k": 1}
    obj.tracking_add_attribute_to_monitor("d")
    assert isinstance(obj.tracking_get_original_value("d"), TrackedDict)


@pytest.mark.parametrize("duplicate", COPIES, ids=COPY_IDS)
def test_copy_carries_originals_deleted_names_and_locks(duplicate: Callable[[Any], Any]) -> None:
    obj: Any = Added()
    obj.hp = 5
    obj.late = 7
    del obj.late
    obj.tracking_lock("hp")
    clone = duplicate(obj)
    assert clone.tracking_get_original_value("hp") == 10
    assert clone.tracking_get_original_value("late") == 7
    assert clone._tracking_deleted_attributes == {"late"}
    assert clone._tracking_is_locked_attribute("hp")
    clone.tracking_unlock("hp")
    clone.late = 9
    assert clone.tracking_get_original_value("late") == 7
    assert clone._tracking_deleted_attributes == set()
    assert obj._tracking_deleted_attributes == {"late"}
