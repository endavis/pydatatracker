"""A tracked object created under a locked parent is created and locked (#274)."""

from typing import Any, ClassVar

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList


class Plain(TrackedAttr):
    """No declared fields."""


class Fielded(TrackedAttr):
    """Declared fields, one exempt from the whole-object lock."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("a", "b")
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("b",)
    a: Any
    b: Any


def _locked_parent() -> TrackedList:
    parent: TrackedList = TrackedList([])
    parent.tracking_lock()
    return parent


@pytest.mark.parametrize("kind", [Plain, Fielded, TrackedDict, TrackedList])
def test_created_under_locked_parent_is_locked(kind: Any) -> None:  # noqa: ANN401  # any tracked class
    parent = _locked_parent()
    child = kind(tracking_parent=parent)
    assert child._tracking_locked is True
    assert len(parent._tracking_child_tracked_items) == 1


def _boom(entry: ChangeLogEntry) -> None:
    raise ValueError("observer")


@pytest.mark.parametrize("kind", [Plain, Fielded, TrackedDict, TrackedList])
def test_failed_constructor_leaves_no_link(kind: Any) -> None:  # noqa: ANN401  # any tracked class
    parent = _locked_parent()
    parent.tracking_add_observer(_boom)
    with pytest.raises(ValueError, match="observer"):
        kind(tracking_parent=parent)
    assert len(parent._tracking_child_tracked_items) == 0


class _Defaulted(TrackedAttr):
    """A declared field whose class-level default is a list this class converts."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("a",)
    a: Any = [1]  # noqa: RUF012  # a deliberate class-level default


class _FailingDefault(_Defaulted):
    """The conversion of the default raises inside the declared-field loop."""

    def _tracking_convert_to_trackable(self, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401  # mirrors the base
        raise ValueError("convert")


@pytest.mark.parametrize("locked", [False, True])
def test_failing_declared_field_leaves_no_link(locked: bool) -> None:
    parent: TrackedList = TrackedList([])
    if locked:
        parent.tracking_lock()
    with pytest.raises(ValueError, match="convert"):
        _FailingDefault(tracking_parent=parent, tracking_auto_convert=True)
    assert len(parent._tracking_child_tracked_items) == 0


def test_class_default_under_locked_parent_is_locked_and_kept() -> None:
    parent = _locked_parent()
    child = _Defaulted(tracking_parent=parent)
    assert child._tracking_locked is True
    assert child.a == [1]
    assert len(parent._tracking_child_tracked_items) == 1
