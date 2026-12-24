"""A value linked once its cycle breaks is reported where it is held by then (#264)."""

from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList


class Holder(TrackedAttr):
    tracking_fields = ("a", "b", "c")
    a: Any
    b: Any
    c: Any


def _put(parent: Any, key: Any, value: Any) -> None:  # noqa: ANN401  # any container
    if isinstance(parent, TrackedAttr):
        setattr(parent, key, value)
    else:
        parent[key] = value


def _take(parent: Any, key: Any) -> None:  # noqa: ANN401  # any container
    if isinstance(parent, TrackedAttr):
        delattr(parent, key)
    else:
        del parent[key]


def _reported(parent: Any, value: TrackedDict[str, Any]) -> tuple[Any, ...]:  # noqa: ANN401  # any container
    """Break the cycle, change ``value`` and return where ``parent`` says it happened."""
    del value["up"]
    value["x"] = 1
    entry = parent.tracking_last_change()
    assert entry is not None
    assert entry.extra["value"] == "1"
    path: tuple[Any, ...] = entry.path
    return path


@pytest.mark.parametrize("make", [TrackedDict, Holder])
def test_the_last_place_was_emptied_while_the_value_waited(make: Callable[[], Any]) -> None:
    parent = make()
    value: TrackedDict[str, Any] = TrackedDict(up=parent)
    _put(parent, "b", value)
    _put(parent, "c", value)
    _take(parent, "c")
    assert _reported(parent, value) == ("b", "x")


@pytest.mark.parametrize("make", [TrackedDict, Holder])
def test_the_last_place_was_overwritten_while_the_value_waited(make: Callable[[], Any]) -> None:
    parent = make()
    value: TrackedDict[str, Any] = TrackedDict(up=parent)
    _put(parent, "a", value)
    _put(parent, "c", value)
    _put(parent, "c", 0)
    assert _reported(parent, value) == ("a", "x")


def test_a_list_moved_while_the_value_waited() -> None:
    parent: TrackedList[Any] = TrackedList()
    value: TrackedDict[str, Any] = TrackedDict(up=parent)
    parent.extend([0, value, value])
    del parent[2]
    del parent[0]
    assert _reported(parent, value) == (0, "x")


@pytest.mark.parametrize("make", [TrackedDict, Holder])
def test_the_place_is_kept_up_to_date_after_the_late_link(make: Callable[[], Any]) -> None:
    parent = make()
    value: TrackedDict[str, Any] = TrackedDict(up=parent)
    _put(parent, "b", value)
    _put(parent, "c", value)
    assert _reported(parent, value) == ("b", "x")
    _take(parent, "b")
    value["x"] = 2
    entry = parent.tracking_last_change()
    assert entry is not None
    assert entry.path == ("c", "x")


def test_a_cycle_broken_while_the_value_is_being_stored() -> None:
    """The key is not written yet when the value is linked: it is where it is about to be."""

    class Hooked(TrackedDict[str, Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            if location == "last":
                child.pop("up")
            return value

    parent = Hooked()
    child: TrackedDict[str, Any] = TrackedDict(up=parent)
    parent.update({"new": child, "last": 0})
    child["x"] = 1
    entry = parent.tracking_last_change()
    assert entry is not None
    assert entry.path == ("new", "x")
