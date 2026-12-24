"""A child attached with ``tracking_parent=`` is reported where it is stored (#262)."""

import threading
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._locks import _calls, _TreeLockHold

WAIT = 20.0


class Holder(TrackedAttr):
    """Two declared fields to store a child in."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("field", "other")


def _attached(parent: Any) -> TrackedDict[str, int]:  # noqa: ANN401  # any container
    return TrackedDict(tracking_parent=parent, tracking_location="attached")


def _reported(parent: Any, child: TrackedDict[str, int]) -> tuple[Any, ...]:  # noqa: ANN401  # any value
    """Return where ``parent`` says a change to ``child`` happened."""
    child["x"] = child.get("x", 0) + 1
    entry = parent.tracking_last_change()
    assert entry is not None
    path: tuple[Any, ...] = entry.path
    return path[:-1]


_STORES: list[tuple[Callable[[], Any], Callable[[Any, Any], object], object]] = [
    (TrackedDict, lambda d, c: d.__setitem__("k", c), "k"),
    (TrackedDict, lambda d, c: d.update(k=c), "k"),
    (TrackedDict, lambda d, c: d.setdefault("k", c), "k"),
    (lambda: TrackedDict(k=1), lambda d, c: d.__setitem__("k", c), "k"),
    (Holder, lambda a, c: setattr(a, "field", c), "field"),
    (lambda: TrackedList([0]), lambda x, c: x.append(c), 1),
]


@pytest.mark.parametrize(
    ("make", "store", "expected"),
    _STORES,
    ids=["setitem", "update", "setdefault", "overwrite", "attribute", "append"],
)
def test_a_stored_child_is_reported_where_it_is_held(
    make: Callable[[], Any], store: Callable[[Any, Any], object], expected: object
) -> None:
    parent = make()
    child = _attached(parent)
    assert _reported(parent, child) == ("attached",)
    store(parent, child)
    assert _reported(parent, child) == (expected,)


def test_a_second_store_does_not_move_the_child() -> None:
    parent: TrackedDict[str, Any] = TrackedDict()
    child = _attached(parent)
    parent["first"] = child
    parent["second"] = child
    assert _reported(parent, child) == ("first",)
    del parent["first"]
    assert _reported(parent, child) == ("second",)


def test_a_failed_store_gives_the_attached_location_back() -> None:
    class Failing(TrackedDict[str, Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value
            if value == "fail":
                raise ValueError("rejected")
            return value

    parent = Failing()
    child = _attached(parent)
    with pytest.raises(ValueError, match="rejected"):
        parent.update({"k": child, "bad": "fail"})
    assert _reported(parent, child) == ("attached",)


def test_a_late_attachment_does_not_move_a_child_stored_meanwhile() -> None:
    """The attachment waits for a busy tree; by the time it is made the child has a key."""
    parent: TrackedDict[str, Any] = TrackedDict()
    held, release = threading.Event(), threading.Event()

    def hold() -> None:
        with _TreeLockHold(parent):
            held.set()
            release.wait(WAIT)

    thread = threading.Thread(target=hold, daemon=True)
    made: list[TrackedDict[str, int]] = []

    class Maker(TrackedDict[str, Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # any value
            if value != "make":
                return value
            thread.start()
            assert held.wait(WAIT)
            made.append(_attached(parent))
            assert len(_calls.deferred) == 1
            release.set()
            thread.join(WAIT)
            parent["k"] = made[0]
            return 0

    Maker()["x"] = "make"
    assert _calls.deferred == []
    assert _reported(parent, made[0]) == ("k",)
