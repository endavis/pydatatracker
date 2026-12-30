"""A whole-object lock or unlock reaches a child that no field holds (#275)."""

from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList


class Line(TrackedAttr):
    """``sent`` is exempt, ``text`` is not."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("text", "sent")
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("sent",)
    text: Any
    sent: Any


class Plain(TrackedAttr):
    tracking_fields: ClassVar[tuple[str, ...]] = ("text",)
    text: Any


PARENTS: list[Callable[[], Any]] = [Plain, Line, lambda: TrackedDict({}), lambda: TrackedList([])]
IDS = ["attr", "attr-exempt", "dict", "list"]


def locked(child: Any) -> bool:  # noqa: ANN401  # any tracked object
    try:
        child["k"] = 1
    except RuntimeError:
        return True
    return False


def lock_entries(obj: Any) -> int:  # noqa: ANN401  # any tracked object
    return sum(1 for c in obj.tracking_changes() if c.extra["action"] in {"lock", "unlock"})


@pytest.mark.parametrize("make", PARENTS, ids=IDS)
def test_child_attached_before_the_lock_is_locked(make: Callable[[], Any]) -> None:
    parent = make()
    child: TrackedDict[str, Any] = TrackedDict({}, tracking_parent=parent)
    parent.tracking_lock()
    assert locked(child)
    assert lock_entries(child) == 1
    parent.tracking_unlock()
    assert not locked(child)
    assert lock_entries(child) == 2


@pytest.mark.parametrize("make", PARENTS, ids=IDS)
def test_child_attached_after_the_lock_is_unlocked_with_the_parent(
    make: Callable[[], Any],
) -> None:
    parent = make()
    parent.tracking_lock()
    child: TrackedDict[str, Any] = TrackedDict({}, tracking_parent=parent)
    assert locked(child)
    parent.tracking_unlock()
    assert not locked(child)


@pytest.mark.parametrize("make", PARENTS, ids=IDS)
def test_child_another_parent_locks_stays_locked(make: Callable[[], Any]) -> None:
    parent = make()
    other: TrackedDict[str, Any] = TrackedDict({})
    child: TrackedDict[str, Any] = TrackedDict({}, tracking_parent=parent)
    other["c"] = child
    parent.tracking_lock()
    other.tracking_lock()
    parent.tracking_unlock()
    assert locked(child)
    other.tracking_unlock()
    assert not locked(child)


def test_child_held_only_by_an_exempt_field_stays_unlocked() -> None:
    line = Line(tracking_auto_convert=True)
    line.sent = {}
    line.tracking_lock()
    assert not locked(line.sent)
    line.tracking_unlock()
    assert not locked(line.sent)


def test_child_held_by_a_field_and_attached_gets_one_entry() -> None:
    plain = Plain(tracking_auto_convert=True)
    plain.text = {}
    plain.tracking_lock()
    assert lock_entries(plain.text) == 1
    plain.tracking_unlock()
    assert lock_entries(plain.text) == 2


def test_attached_child_of_an_object_with_exempt_fields_is_locked() -> None:
    line = Line(tracking_auto_convert=True)
    line.sent = {}
    child: TrackedDict[str, Any] = TrackedDict({}, tracking_parent=line)
    line.tracking_lock()
    assert locked(child)
    assert not locked(line.sent)
    line.tracking_unlock()
    assert not locked(child)
