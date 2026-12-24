"""Construction, copy and unpickle never call a subclass's own repr/str (#195)."""

import copy
import pickle
from collections.abc import Callable

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase

CALLS: list[str] = []


class ReprAttr(TrackedAttr):
    def __init__(self) -> None:
        super().__init__(tracking_record_init=True)
        self.label = "x"

    def __repr__(self) -> str:
        CALLS.append("repr")
        return f"ReprAttr({self.label})"


class StrAttr(TrackedAttr):
    def __init__(self) -> None:
        super().__init__(tracking_record_init=True)
        self.label = "x"

    def __str__(self) -> str:
        CALLS.append("str")
        return f"StrAttr({self.label})"


class ReprDict(TrackedDict):
    def __init__(self, data: dict[str, int] | None = None) -> None:
        super().__init__(data or {}, tracking_record_init=True)
        self.label = "x"

    def __repr__(self) -> str:
        CALLS.append("repr")
        return f"ReprDict({self.label})"


class StrDict(TrackedDict):
    def __init__(self, data: dict[str, int] | None = None) -> None:
        super().__init__(data or {}, tracking_record_init=True)
        self.label = "x"

    def __str__(self) -> str:
        CALLS.append("str")
        return f"StrDict({self.label})"


class ReprList(TrackedList):
    def __init__(self, data: list | None = None) -> None:
        super().__init__(data, tracking_record_init=True)
        self.label = "x"

    def __repr__(self) -> str:
        CALLS.append("repr")
        return f"ReprList({self.label})"


class StrList(TrackedList):
    def __init__(self, data: list | None = None) -> None:
        super().__init__(data, tracking_record_init=True)
        self.label = "x"

    def __str__(self) -> str:
        CALLS.append("str")
        return f"StrList({self.label})"


class Handle:
    def __repr__(self) -> str:
        raise ValueError("closed")


CASES: list[tuple[Callable[[], TrackBase], str]] = [
    (lambda: ReprAttr(), "ReprAttr"),
    (lambda: StrAttr(), "StrAttr"),
    (lambda: ReprDict({"a": 1}), "{'a': 1}"),
    (lambda: StrDict({"a": 1}), "{'a': 1}"),
    (lambda: ReprList([1, 2]), "[1, 2]"),
    (lambda: StrList([1, 2]), "[1, 2]"),
]
IDS = ["repr-attr", "str-attr", "repr-dict", "str-dict", "repr-list", "str-list"]


@pytest.fixture(autouse=True)
def _clear_calls() -> None:
    CALLS.clear()


def _init_data(obj: TrackBase) -> str:
    return str(obj.tracking_changes()[0].extra["init_data"])


@pytest.mark.parametrize(("factory", "expected"), CASES, ids=IDS)
def test_construction_records_base_text_without_calling_repr(
    factory: Callable[[], TrackBase], expected: str
) -> None:
    obj = factory()
    assert _init_data(obj) == expected
    assert CALLS == []


@pytest.mark.parametrize(("factory", "expected"), CASES, ids=IDS)
def test_copy_and_deepcopy_do_not_call_repr(
    factory: Callable[[], TrackBase], expected: str
) -> None:
    obj = factory()
    for clone in (copy.copy(obj), copy.deepcopy(obj)):
        assert type(clone) is type(obj)
        assert _init_data(clone) == expected
    assert CALLS == []


@pytest.mark.parametrize(("factory", "expected"), CASES, ids=IDS)
def test_pickle_round_trip_does_not_call_repr(
    factory: Callable[[], TrackBase], expected: str
) -> None:
    obj = factory()
    clone = pickle.loads(pickle.dumps(obj))
    assert type(clone) is type(obj)
    assert _init_data(clone) == expected
    assert CALLS == []


def test_plain_containers_init_data_equals_str() -> None:
    assert _init_data(TrackedDict({"a": 1})) == str(TrackedDict({"a": 1}))
    assert _init_data(TrackedList([1])) == str(TrackedList([1]))


def test_raising_element_repr_gives_placeholder() -> None:
    assert _init_data(TrackedDict({"a": Handle()})) == "<unrepresentable TrackedDict: ValueError>"
    assert _init_data(TrackedList([Handle()])) == "<unrepresentable TrackedList: ValueError>"
