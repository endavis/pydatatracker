"""TrackedList accepts the indexes ``list`` accepts and rejects the rest the way ``list`` does."""

import operator
from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import TrackedDict, TrackedList


class Index:
    """Stands in for ``numpy.int64``: only ``__index__``."""

    def __init__(self, value: int) -> None:
        self.value = value

    def __index__(self) -> int:
        return self.value


def _ops() -> dict[str, Callable[[Any, Any], Any]]:
    return {
        "setitem": lambda c, i: operator.setitem(c, i, TrackedDict()),
        "delitem": operator.delitem,
        "insert": lambda c, i: c.insert(i, TrackedDict()),
        "pop": lambda c, i: c.pop(i),
    }


@pytest.mark.parametrize("name", ["setitem", "delitem", "insert", "pop"])
@pytest.mark.parametrize("value", [0, -1, 1])
def test_index_objects_match_list(name: str, value: int) -> None:
    plain, tracked = [1, 2, 3], TrackedList([1, 2, 3])
    op = _ops()[name]
    assert op(tracked, Index(value)) == op(plain, Index(value))
    assert tracked == plain
    location = tracked.tracking_changes()[-1].extra["location"]
    assert type(location) is int


@pytest.mark.parametrize("name", ["setitem", "delitem", "insert", "pop"])
def test_bool_index_records_plain_int(name: str) -> None:
    plain, tracked = [1, 2, 3], TrackedList([1, 2, 3])
    _ops()[name](plain, True)
    _ops()[name](tracked, True)
    assert tracked == plain
    assert type(tracked.tracking_changes()[-1].extra["location"]) is int


@pytest.mark.parametrize("name", ["setitem", "delitem", "insert", "pop"])
@pytest.mark.parametrize("bad", [1.5, "a", None])
def test_bad_index_raises_like_list_and_changes_nothing(name: str, bad: object) -> None:
    tracked = TrackedList([1, 2, 3])
    expected: Exception | None = None
    try:
        _ops()[name]([1, 2, 3], bad)
    except Exception as exc:
        expected = exc
    assert expected is not None
    with pytest.raises(type(expected)) as info:
        _ops()[name](tracked, bad)
    assert str(info.value) == str(expected)
    assert tracked == [1, 2, 3]
    assert len(tracked.tracking_changes()) == 1
    assert not tracked._tracking_child_tracked_items


def test_insert_float_links_no_child() -> None:
    tracked = TrackedList([1, 2, 3], tracking_auto_convert=True)
    with pytest.raises(TypeError):
        tracked.insert(1.5, {"a": 1})
    assert tracked == [1, 2, 3]
    assert not tracked._tracking_child_tracked_items


def test_raising_index_leaves_no_trace() -> None:
    class Boom:
        def __index__(self) -> int:
            raise ZeroDivisionError

    tracked = TrackedList([1, 2, 3], tracking_auto_convert=True)
    for call in (
        lambda: operator.setitem(tracked, Boom(), {"a": 1}),  # type: ignore[call-overload]
        lambda: operator.delitem(tracked, Boom()),  # type: ignore[call-overload]
        lambda: tracked.insert(Boom(), {"a": 1}),
        lambda: tracked.pop(Boom()),
    ):
        with pytest.raises(ZeroDivisionError):
            call()
    assert tracked == [1, 2, 3]
    assert len(tracked.tracking_changes()) == 1
    assert not tracked._tracking_child_tracked_items


def test_index_that_mutates_the_list_behaves_like_list() -> None:
    def build(target: Any) -> Any:  # noqa: ANN401  # list or TrackedList
        class Mutating:
            def __index__(self) -> int:
                target.append(99)
                return 0

        return Mutating()

    plain, tracked = [1, 2, 3], TrackedList([1, 2, 3])
    plain[build(plain)] = 7
    tracked[build(tracked)] = 7
    assert tracked == plain == [7, 2, 3, 99]


def test_out_of_range_messages_match_list() -> None:
    for name in ("setitem", "delitem", "insert", "pop"):
        if name == "insert":
            continue
        with pytest.raises(IndexError) as want:
            _ops()[name]([1], 99)
        with pytest.raises(IndexError) as got:
            _ops()[name](TrackedList([1]), 99)
        assert str(got.value) == str(want.value)


def test_slices_with_index_objects_and_bools() -> None:
    plain, tracked = [1, 2, 3, 4, 5], TrackedList([1, 2, 3, 4, 5])
    window = slice(Index(1), Index(4), Index(2))
    plain[window] = [0, 0]
    tracked[window] = [0, 0]
    assert tracked == plain
    del plain[Index(0) : True]
    del tracked[Index(0) : True]
    assert tracked == plain
