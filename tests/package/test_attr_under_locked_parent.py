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
