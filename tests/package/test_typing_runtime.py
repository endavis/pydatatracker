"""Run-time behavior of the generic ``TrackedList`` and ``TrackedDict``.

Making the classes generic (``TrackedList[T]``) must not change what they are at run time.
"""

import copy
import pickle
import types
import typing

import pytest

from pydatatracker import ChangeCollector, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase

GENERIC_CLASSES = [TrackedList, TrackedDict]


class PlainList(TrackedList):
    """A subclass given no type arguments."""


class Ints(TrackedList[int]):
    """A subclass of a parameterised class."""


class Counts(TrackedDict[str, int]):
    """A dict subclass of a parameterised class."""


class Box[T](TrackedList[T]):
    """A subclass that stays generic."""


def _mro_names(cls: type) -> list[str]:
    """The names in ``cls.__mro__`` without the private mixins ``TrackBase`` is built of."""
    private = {"_Members"} | {k.__name__ for k in TrackBase.__bases__}
    return [klass.__name__ for klass in cls.__mro__ if klass.__name__ not in private]


def _make(cls: type, alias: bool) -> TrackBase:
    """Build ``cls`` empty, through its subscripted form when ``alias`` is true."""
    if cls is TrackedList:
        return TrackedList[int]([1, 2]) if alias else TrackedList([1, 2])
    return TrackedDict[str, int](a=1) if alias else TrackedDict(a=1)


@pytest.mark.parametrize(
    ("cls", "builtin"), [(TrackedList, list), (TrackedDict, dict)], ids=["list", "dict"]
)
def test_mro_gains_only_generic(cls: type, builtin: type) -> None:
    names = _mro_names(cls)
    assert names == [cls.__name__, "TrackBase", builtin.__name__, "Generic", "object"]
    assert cls.__mro__.index(builtin) < cls.__mro__.index(typing.Generic)


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
def test_instances_are_builtin_instances(cls: type) -> None:
    instance = _make(cls, alias=False)
    assert type(instance) is cls
    builtin = list if cls is TrackedList else dict
    assert issubclass(type(instance), builtin)
    assert issubclass(type(instance), cls)
    assert isinstance(instance, TrackBase)


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
def test_class_getitem_is_the_builtin_one(cls: type) -> None:
    params = (int,) if cls is TrackedList else (str, int)
    alias = cls[params]  # type: ignore[index]
    assert type(alias) is types.GenericAlias
    assert alias.__origin__ is cls
    assert alias.__args__ == params


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
def test_subscripted_call_returns_the_plain_class(cls: type) -> None:
    instance = _make(cls, alias=True)
    assert type(instance) is cls
    assert instance == _make(cls, alias=False)


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
def test_orig_class_assignment_does_not_fail(cls: type) -> None:
    instance = _make(cls, alias=True)
    assert instance.__orig_class__.__origin__ is cls  # type: ignore[attr-defined]
    instance.__orig_class__ = "anything"  # type: ignore[attr-defined]
    assert instance.__orig_class__ == "anything"  # type: ignore[attr-defined]


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
def test_orig_class_is_not_recorded(cls: type) -> None:
    instance = _make(cls, alias=True)
    collector = ChangeCollector(include_init_events=True)
    instance.tracking_add_observer(collector)
    before = len(instance.tracking_changes())
    instance.__orig_class__ = "again"  # type: ignore[attr-defined]
    assert len(instance.tracking_changes()) == before
    assert len(collector) == 0


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
@pytest.mark.parametrize("how", ["copy", "deepcopy", "pickle"])
def test_orig_class_is_not_copied_or_pickled(cls: type, how: str) -> None:
    instance = _make(cls, alias=True)
    assert "__orig_class__" in instance.__dict__
    assert "__orig_class__" not in instance.__getstate__()["attributes"]
    if how == "copy":
        clone = copy.copy(instance)
    elif how == "deepcopy":
        clone = copy.deepcopy(instance)
    else:
        clone = pickle.loads(pickle.dumps(instance))
    assert type(clone) is cls
    assert clone == instance
    assert clone is not instance
    assert "__orig_class__" not in clone.__dict__


@pytest.mark.parametrize("cls", GENERIC_CLASSES)
@pytest.mark.parametrize("alias", [False, True])
def test_pickle_copy_deepcopy_round_trip(cls: type, alias: bool) -> None:
    instance = _make(cls, alias)
    for clone in (
        copy.copy(instance),
        copy.deepcopy(instance),
        pickle.loads(pickle.dumps(instance)),
    ):
        assert type(clone) is cls
        assert clone == instance
        assert clone.tracking_changes()[0].extra["action"] == "init"
        assert clone._tracking_uuid != instance._tracking_uuid


def test_untouched_state_keys_are_unchanged() -> None:
    plain = TrackedList([1])
    state_keys = set(plain.__getstate__()["attributes"])
    aliased = TrackedList[int]([1])
    assert set(aliased.__getstate__()["attributes"]) == state_keys


def test_subclass_without_parameters() -> None:
    instance = PlainList([1, 2])
    assert type(instance) is PlainList
    instance.append(3)
    assert list(instance) == [1, 2, 3]
    clone = pickle.loads(pickle.dumps(instance))
    assert type(clone) is PlainList
    assert clone == instance


def test_subclass_with_parameters() -> None:
    ints = Ints([1, 2])
    counts = Counts(a=1)
    assert _mro_names(Ints) == [
        "Ints",
        "TrackedList",
        "TrackBase",
        "list",
        "Generic",
        "object",
    ]
    ints.append(3)
    counts["b"] = 2
    assert list(ints) == [1, 2, 3]
    assert dict(counts) == {"a": 1, "b": 2}
    for original in (ints, counts):
        for clone in (
            copy.copy(original),
            copy.deepcopy(original),
            pickle.loads(pickle.dumps(original)),
        ):
            assert type(clone) is type(original)
            assert clone == original


def test_generic_subclass_keeps_its_own_parameters() -> None:
    box = Box[int]([1])
    assert type(box) is Box
    box.append(2)
    assert list(box) == [1, 2]
    assert type(copy.deepcopy(box)) is Box
    assert type(pickle.loads(pickle.dumps(box))) is Box


def test_runtime_does_not_check_the_declared_type() -> None:
    ints = TrackedList[int]([1])
    ints.append("text")  # type: ignore[arg-type]
    assert list(ints) == [1, "text"]


def test_auto_convert_still_stores_tracked_containers() -> None:
    nested = TrackedList[dict[str, int]]([{"a": 1}], tracking_auto_convert=True)
    assert type(nested[0]) is TrackedDict
    assert isinstance(nested[0], dict)
