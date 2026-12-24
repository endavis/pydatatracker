"""Oracle property tests: the tracked containers against the builtins.

Two Hypothesis state machines drive a ``TrackedList`` next to a ``list`` and a
``TrackedDict`` next to a ``dict`` through the same random operations. After every
step the tracked container must hold the same contents, and each call must return the
same value or raise the same exception type. The change log and the tree are checked
through behavior: a call that raised records no entry, a call that changed the
contents records one, a held child forwards its changes to the parent with its
location, a removed child no longer does, and a locked tree refuses every mutation.

Operations the audit found to diverge are left out, each naming the issue that will
fix it:

* no-op calls record nothing, but a change the contents comparison cannot see (``1``
  replaced by ``True``) records one, so a step asserts only that it records at most one
  entry
* a partly applied ``update`` or ``extend`` on malformed input, and ``sort`` after a
  failed comparison (#228)

The one check that needs private bookkeeping, that every held child is linked at a
location that holds it, is isolated in ``_linked_children``.
"""

from __future__ import annotations

import operator
from collections.abc import Callable
from typing import Any

import pytest
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine,
    initialize,
    invariant,
    precondition,
    rule,
)

from pydatatracker import TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase

pytestmark = pytest.mark.property

POOL_SIZE = 4
STEPS = 20

Spec = tuple[str, Any]

_SCALARS = st.one_of(st.integers(-3, 3), st.sampled_from(["a", "b"]), st.none())
_VALUES: st.SearchStrategy[Spec] = st.one_of(
    _SCALARS.map(lambda value: ("s", value)),
    st.integers(0, POOL_SIZE - 1).map(lambda index: ("child", index)),
    st.integers(0, 3).map(lambda number: ("plain_list", number)),
    st.integers(0, 3).map(lambda number: ("plain_dict", number)),
)
_VALUE_LISTS = st.lists(_VALUES, max_size=3)


class _IndexObject:
    """Stands in for ``numpy.int64`` and friends: only ``__index__``."""

    def __init__(self, value: int) -> None:
        self.value = value

    def __index__(self) -> int:
        return self.value

    def __repr__(self) -> str:
        return f"_IndexObject({self.value})"


_INDEXES = st.one_of(
    st.integers(-5, 5),
    st.booleans(),
    st.integers(-5, 5).map(_IndexObject),
    st.sampled_from([-1.0, 0.5, 1.5, 2.0]),
)
_OPTIONAL_INDEXES = st.one_of(st.none(), _INDEXES)
_SLICES = st.builds(
    slice, _OPTIONAL_INDEXES, _OPTIONAL_INDEXES, st.one_of(st.none(), st.integers(-2, 2))
)
_KEYS = st.one_of(
    st.integers(-2, 2).map(lambda value: ("h", value)),
    st.sampled_from(["a", "b", "c"]).map(lambda value: ("h", value)),
    st.just(("u", 0)),
)
_HASHABLE_KEYS = _KEYS.filter(lambda key: key[0] == "h")


def _machine_settings(machine: type[RuleBasedStateMachine]) -> settings:
    """Keep the profile's example count and the machine's own deadline and checks."""
    return settings(
        machine.TestCase.settings,
        max_examples=settings().max_examples,
        stateful_step_count=STEPS,
    )


def _outcome(call: Callable[[Any], Any], target: Any) -> tuple[str, Any]:  # noqa: ANN401  # any container
    """Run ``call(target)`` and return its result, or the type of the exception."""
    try:
        return ("ok", call(target))
    except Exception as exc:
        return ("raised", type(exc))


def _linked_children(container: Any) -> dict[int, tuple[Any, int]]:  # noqa: ANN401  # any tracked container
    """Return ``{id(child): (location, occurrence count)}`` for every linked child.

    The only place the oracle tests read private bookkeeping.
    """
    return {
        id(link["item"]): (container._tracking_child_location(link), link["count"])
        for link in container._tracking_child_tracked_items.values()
    }


class _OracleMachine(RuleBasedStateMachine):
    """Shared plumbing: values, children, locking and the invariants."""

    auto_convert = False
    delimiter = ""

    def __init__(self) -> None:
        super().__init__()
        self.pool: list[Any] = [
            TrackedDict() if index % 2 else TrackedList() for index in range(POOL_SIZE)
        ]
        self.locked = False
        self.counter = 0
        self.tracked: Any = None
        self.oracle: Any = None

    # -- to be provided by the list and dict machines
    def held_values(self) -> list[Any]:
        raise NotImplementedError

    def snapshot(self) -> Any:  # noqa: ANN401  # a copy of whichever builtin
        raise NotImplementedError

    def positions(self) -> list[Any]:
        raise NotImplementedError

    def at(self, container: Any, position: Any) -> Any:  # noqa: ANN401  # any container and position
        raise NotImplementedError

    # -- values
    def build(self, spec: Spec) -> Any:  # noqa: ANN401  # any value
        kind, arg = spec
        if kind == "s":
            return arg
        if kind == "child":
            return self.pool[arg]
        if kind == "plain_list":
            return [arg, arg + 1]
        return {"k": arg}

    # -- one operation on both sides
    def step(self, call: Callable[[Any], Any]) -> None:
        changes = len(self.tracked.tracking_changes())
        before = self.snapshot()
        if self.locked:
            with pytest.raises(RuntimeError):
                call(self.tracked)
            assert self.snapshot() == before
            assert len(self.tracked.tracking_changes()) == changes
            return
        expected = _outcome(call, self.oracle)
        got = _outcome(call, self.tracked)
        assert got == expected
        recorded = len(self.tracked.tracking_changes()) - changes
        assert recorded <= 1
        if got[0] == "raised":
            assert recorded == 0
        elif self.snapshot() != before:
            assert recorded >= 1

    # -- children and forwarding
    def poke(self, child: Any, number: int) -> None:  # noqa: ANN401  # either container
        if isinstance(child, list):
            child.append(number)
        else:
            child["p"] = number

    def check_forwarding(self, child: Any, position: Any, twin: Any = None) -> None:  # noqa: ANN401  # either container
        """Change ``child`` and check what the parent saw."""
        held = position is not None
        changes = len(self.tracked.tracking_changes())
        self.counter += 1
        if held and self.locked:
            with pytest.raises(RuntimeError):
                self.poke(child, self.counter)
            assert len(self.tracked.tracking_changes()) == changes
            return
        self.poke(child, self.counter)
        if twin is not None and twin is not child:
            self.poke(twin, self.counter)
        entries = self.tracked.tracking_changes()
        if not held:
            assert len(entries) == changes
            return
        assert len(entries) > changes
        reported = str(entries[-1].extra["location"])
        assert any(reported.startswith(str(candidate)) for candidate in self.acceptable(position))

    def acceptable(self, position: Any) -> list[Any]:  # noqa: ANN401  # index or key
        """Return the positions a held child's forwarded location may start with."""
        return [position]

    @rule(index=st.integers(0, POOL_SIZE - 1))
    def poke_pool_child(self, index: int) -> None:
        child = self.pool[index]
        position = None
        for candidate in self.positions():
            if self.at(self.tracked, candidate) is child:
                position = candidate
                break
        self.check_forwarding(child, position)

    @precondition(lambda self: any(isinstance(v, TrackBase) for v in self.held_values()))
    @rule(pick=st.integers(0, 50))
    def poke_held_child(self, pick: int) -> None:
        held = [
            position
            for position in self.positions()
            if isinstance(self.at(self.tracked, position), TrackBase)
        ]
        position = held[pick % len(held)]
        position = self.first_holder(position)
        self.check_forwarding(
            self.at(self.tracked, position), position, self.at(self.oracle, position)
        )

    # -- locking
    @precondition(lambda self: not self.locked)
    @rule()
    def lock(self) -> None:
        self.tracked.tracking_lock()
        self.locked = True

    @precondition(lambda self: self.locked)
    @rule()
    def unlock(self) -> None:
        self.tracked.tracking_unlock()
        self.locked = False

    # -- invariants
    @invariant()
    def same_contents(self) -> None:
        assert self.tracked == self.oracle
        assert len(self.tracked) == len(self.oracle)
        assert type(self.tracked) in (TrackedList, TrackedDict)
        pool = {id(child) for child in self.pool}
        for held, expected in zip(self.held_values(), self._oracle_values(), strict=True):
            if id(expected) in pool:
                assert held is expected

    def _oracle_values(self) -> list[Any]:
        return [self.at(self.oracle, position) for position in self.positions()]

    @invariant()
    def held_children_are_linked(self) -> None:
        linked = _linked_children(self.tracked)
        held: dict[int, Any] = {}
        occurrences: dict[int, int] = {}
        for position in self.positions():
            value = self.at(self.tracked, position)
            if isinstance(value, TrackBase):
                held.setdefault(id(value), position)
                occurrences[id(value)] = occurrences.get(id(value), 0) + 1
        assert set(linked) == set(held)
        for child, (location, count) in linked.items():
            assert count == occurrences[child]
            assert self.at(self.tracked, location) is self.at(self.tracked, held[child])
            self.check_first_position(location, held[child])

    def check_first_position(self, location: Any, first: Any) -> None:  # noqa: ANN401  # index or key
        """Check the location a child reports against its first holder."""
        raise NotImplementedError

    def first_holder(self, position: Any) -> Any:  # noqa: ANN401  # index or key
        """Return the position a child held at ``position`` is expected to forward as."""
        return position


class _ListMachine(_OracleMachine):
    def check_first_position(self, location: Any, first: Any) -> None:  # noqa: ANN401  # an index
        assert location == first

    def first_holder(self, position: Any) -> Any:  # noqa: ANN401  # an index
        child = self.at(self.tracked, position)
        return next(
            candidate for candidate in self.positions() if self.at(self.tracked, candidate) is child
        )

    @initialize(values=_VALUE_LISTS)
    def start(self, values: list[Spec]) -> None:
        self.tracked = TrackedList(
            [self.build(s) for s in values], tracking_auto_convert=self.auto_convert
        )
        self.oracle = [self.build(s) for s in values]

    def held_values(self) -> list[Any]:
        return list(list.__iter__(self.tracked))

    def snapshot(self) -> list[Any]:
        return list(self.oracle)

    def positions(self) -> list[Any]:
        return list(range(len(self.oracle)))

    def at(self, container: Any, position: Any) -> Any:  # noqa: ANN401  # any container and position
        return list.__getitem__(container, position)

    def only_ints(self) -> bool:
        return all(type(value) is int for value in self.oracle)

    @rule(spec=_VALUES)
    def append(self, spec: Spec) -> None:
        self.step(lambda c: c.append(self.build(spec)))

    @rule(specs=_VALUE_LISTS)
    def extend(self, specs: list[Spec]) -> None:
        self.step(lambda c: c.extend([self.build(s) for s in specs]))

    @rule(specs=_VALUE_LISTS)
    def iadd(self, specs: list[Spec]) -> None:
        self.step(lambda c: operator.iadd(c, [self.build(s) for s in specs]))

    @precondition(lambda self: len(self.oracle) <= 8)
    @rule(times=st.integers(-1, 3))
    def imul(self, times: int) -> None:
        self.step(lambda c: operator.imul(c, times))

    @rule(index=_INDEXES, spec=_VALUES)
    def insert(self, index: object, spec: Spec) -> None:
        self.step(lambda c: c.insert(index, self.build(spec)))

    @rule(spec=_VALUES)
    def remove(self, spec: Spec) -> None:
        self.step(lambda c: c.remove(self.build(spec)))

    @rule(index=_OPTIONAL_INDEXES)
    def pop(self, index: object) -> None:
        self.step(lambda c: c.pop() if index is None else c.pop(index))

    @rule()
    def clear(self) -> None:
        self.step(lambda c: c.clear())

    @rule()
    def reverse(self) -> None:
        self.step(lambda c: c.reverse())

    @precondition(lambda self: self.only_ints())
    @rule(descending=st.booleans(), keyed=st.booleans())
    def sort(self, descending: bool, keyed: bool) -> None:
        key = (lambda value: -value) if keyed else None
        self.step(lambda c: c.sort(key=key, reverse=descending))

    @rule(index=_INDEXES, spec=_VALUES)
    def setitem(self, index: object, spec: Spec) -> None:
        self.step(lambda c: operator.setitem(c, index, self.build(spec)))

    @rule(window=_SLICES, specs=_VALUE_LISTS)
    def setslice(self, window: slice, specs: list[Spec]) -> None:
        self.step(lambda c: operator.setitem(c, window, [self.build(s) for s in specs]))

    @rule(index=st.one_of(_INDEXES, _SLICES))
    def delitem(self, index: object) -> None:
        self.step(lambda c: operator.delitem(c, index))

    @rule()
    def copy(self) -> None:
        assert self.tracked.copy() == self.oracle
        assert type(self.tracked.copy()) is list

    @rule(index=st.one_of(_INDEXES, _SLICES))
    def getitem(self, index: object) -> None:
        assert _outcome(lambda c: c[index], self.tracked) == _outcome(
            lambda c: c[index], self.oracle
        )

    @rule(spec=_VALUES)
    def read_only(self, spec: Spec) -> None:
        value = self.build(spec)
        for call in (
            lambda c: value in c,
            lambda c: c.count(value),
            lambda c: c.index(value),
        ):
            assert _outcome(call, self.tracked) == _outcome(call, self.oracle)


class _DictMachine(_OracleMachine):
    def check_first_position(self, location: Any, first: Any) -> None:  # noqa: ANN401  # a key
        """A dict child reports a key that holds it, not necessarily the first."""

    def acceptable(self, position: Any) -> list[Any]:  # noqa: ANN401  # a key
        child = self.at(self.tracked, position)
        return [key for key in self.positions() if self.at(self.tracked, key) is child]

    @initialize(pairs=st.lists(st.tuples(_HASHABLE_KEYS, _VALUES), max_size=3))
    def start(self, pairs: list[tuple[Spec, Spec]]) -> None:
        values = [value for _, value in pairs]
        built = [(key[1], value) for (key, _), value in zip(pairs, values, strict=True)]
        self.tracked = TrackedDict(
            {k: self.build(v) for k, v in built}, tracking_auto_convert=self.auto_convert
        )
        self.oracle = {k: self.build(v) for k, v in built}

    def held_values(self) -> list[Any]:
        return list(dict.values(self.tracked))

    def snapshot(self) -> dict[Any, Any]:
        return dict(self.oracle)

    def positions(self) -> list[Any]:
        return list(self.oracle)

    def at(self, container: Any, position: Any) -> Any:  # noqa: ANN401  # any container and position
        return dict.__getitem__(container, position)

    @staticmethod
    def key(spec: Spec) -> Any:  # noqa: ANN401  # hashable or not
        return spec[1] if spec[0] == "h" else []

    def merged(self, pairs: list[tuple[Spec, Spec]]) -> list[tuple[Any, Spec]]:
        values = [value for _, value in pairs]
        return [(self.key(key), value) for (key, _), value in zip(pairs, values, strict=True)]

    @rule(key=_KEYS, spec=_VALUES)
    def setitem(self, key: Spec, spec: Spec) -> None:
        self.step(lambda c: operator.setitem(c, self.key(key), self.build(spec)))

    @rule(key=_KEYS)
    def delitem(self, key: Spec) -> None:
        self.step(lambda c: operator.delitem(c, self.key(key)))

    @rule(key=_KEYS, default=st.one_of(st.none(), _VALUES))
    def pop(self, key: Spec, default: Spec | None) -> None:
        if default is None:
            self.step(lambda c: c.pop(self.key(key)))
        else:
            self.step(lambda c: c.pop(self.key(key), self.build(default)))

    @rule()
    def popitem(self) -> None:
        self.step(lambda c: c.popitem())

    @rule(
        pairs=st.lists(st.tuples(_HASHABLE_KEYS, _VALUES), max_size=3),
        form=st.sampled_from(["mapping", "pairs", "keywords", "both"]),
    )
    def update(self, pairs: list[tuple[Spec, Spec]], form: str) -> None:
        items = self.merged(pairs)
        if form == "mapping":
            self.step(lambda c: c.update({k: self.build(v) for k, v in items}))
        elif form == "pairs":
            self.step(lambda c: c.update([(k, self.build(v)) for k, v in items]))
        elif form == "keywords":
            self.step(lambda c: c.update(**{str(k): self.build(v) for k, v in items}))
        else:
            self.step(lambda c: c.update({k: self.build(v) for k, v in items}, z=1))

    @rule(
        pairs=st.lists(st.tuples(_HASHABLE_KEYS, _VALUES), max_size=3),
        as_pairs=st.booleans(),
    )
    def ior(self, pairs: list[tuple[Spec, Spec]], as_pairs: bool) -> None:
        items = self.merged(pairs)
        if as_pairs:
            self.step(lambda c: operator.ior(c, [(k, self.build(v)) for k, v in items]))
        else:
            self.step(lambda c: operator.ior(c, {k: self.build(v) for k, v in items}))

    @rule(key=_KEYS, default=st.one_of(st.none(), _VALUES))
    def setdefault(self, key: Spec, default: Spec | None) -> None:
        if default is None:
            self.step(lambda c: c.setdefault(self.key(key)))
        else:
            self.step(lambda c: c.setdefault(self.key(key), self.build(default)))

    @rule()
    def clear(self) -> None:
        self.step(lambda c: c.clear())

    @rule()
    def copy(self) -> None:
        assert self.tracked.copy() == self.oracle
        assert type(self.tracked.copy()) is dict

    @rule(key=_KEYS)
    def read_only(self, key: Spec) -> None:
        for call in (
            lambda c: c[self.key(key)],
            lambda c: c.get(self.key(key)),
            lambda c: self.key(key) in c,
        ):
            assert _outcome(call, self.tracked) == _outcome(call, self.oracle)
        assert list(self.tracked) == list(self.oracle)


class _ListConvertMachine(_ListMachine):
    auto_convert = True


class _DictConvertMachine(_DictMachine):
    auto_convert = True


TestTrackedListAgainstList = _ListMachine.TestCase
TestTrackedListAgainstList.settings = _machine_settings(_ListMachine)
TestTrackedListAutoConvertAgainstList = _ListConvertMachine.TestCase
TestTrackedListAutoConvertAgainstList.settings = _machine_settings(_ListConvertMachine)
TestTrackedDictAgainstDict = _DictMachine.TestCase
TestTrackedDictAgainstDict.settings = _machine_settings(_DictMachine)
TestTrackedDictAutoConvertAgainstDict = _DictConvertMachine.TestCase
TestTrackedDictAutoConvertAgainstDict.settings = _machine_settings(_DictConvertMachine)


# --- the override guard -------------------------------------------------------------

_LIST_MUTATORS = frozenset(
    {
        "__init__",
        "__setitem__",
        "__delitem__",
        "__iadd__",
        "__imul__",
        "append",
        "clear",
        "extend",
        "insert",
        "pop",
        "remove",
        "reverse",
        "sort",
    }
)
_LIST_READ_ONLY = frozenset(
    {
        "__add__",
        "__class_getitem__",
        "__contains__",
        "__doc__",
        "__eq__",
        "__ge__",
        "__getitem__",
        "__getattribute__",
        "__gt__",
        "__hash__",
        "__iter__",
        "__le__",
        "__len__",
        "__lt__",
        "__mul__",
        "__ne__",
        "__new__",
        "__repr__",
        "__reversed__",
        "__rmul__",
        "__sizeof__",
        "copy",
        "count",
        "index",
    }
)
_DICT_MUTATORS = frozenset(
    {
        "__init__",
        "__setitem__",
        "__delitem__",
        "__ior__",
        "clear",
        "pop",
        "popitem",
        "setdefault",
        "update",
    }
)
_DICT_READ_ONLY = frozenset(
    {
        "__class_getitem__",
        "__contains__",
        "__doc__",
        "__eq__",
        "__ge__",
        "__getattribute__",
        "__getitem__",
        "__gt__",
        "__hash__",
        "__iter__",
        "__le__",
        "__len__",
        "__lt__",
        "__ne__",
        "__new__",
        "__or__",
        "__repr__",
        "__reversed__",
        "__ror__",
        "__sizeof__",
        "copy",
        "fromkeys",
        "get",
        "items",
        "keys",
        "values",
    }
)


@pytest.mark.parametrize(
    ("builtin", "tracked", "mutators", "read_only"),
    [
        (list, TrackedList, _LIST_MUTATORS, _LIST_READ_ONLY),
        (dict, TrackedDict, _DICT_MUTATORS, _DICT_READ_ONLY),
    ],
    ids=["list", "dict"],
)
def test_every_mutating_builtin_method_is_overridden(
    builtin: type, tracked: type, mutators: frozenset[str], read_only: frozenset[str]
) -> None:
    """A mutator the tracked class inherits would change the contents unrecorded."""
    own = set(vars(builtin))
    unknown = own - mutators - read_only
    assert not unknown, (
        f"{builtin.__name__} on this interpreter has methods nobody classified as "
        f"mutating or read-only: {sorted(unknown)}"
    )
    missing = sorted(name for name in mutators & own if name not in vars(tracked))
    assert not missing, f"{tracked.__name__} does not override {missing}"
