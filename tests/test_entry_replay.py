"""Change entries describe a change completely: replay them, and read every value back.

The entry format (docs/usage/change-entries.md) makes three promises these tests hold the
package to:

* every mutator records the action its effect calls for (``add``, ``update``, ``remove`` or
  ``reorder``), with the real keys in ``path`` and the values as ``repr`` text;
* replaying the entries of a container, and nothing else, rebuilds its contents;
* ``ast.literal_eval`` of a recorded literal gives back an equal value of the same type.

``replay`` below is the reference reader: it uses only ``entry.action``, ``entry.method``,
``entry.path``, ``entry.extra["location"]`` (for a slice) and ``ast.literal_eval`` of the
values.
"""

from __future__ import annotations

import ast
import contextlib
import re
from collections.abc import Callable, Sequence
from typing import Any, ClassVar

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList

pytestmark = pytest.mark.property

_SLICE_TEXT = re.compile(r"slice\((.*), (.*), (.*)\)")


def _literal(text: str | None) -> Any:  # noqa: ANN401  # any literal
    assert text is not None
    return ast.literal_eval(text)


def _parse_slice(location: str) -> slice:
    """Turn the ``location`` text ``slice(a, b, c)`` of a slice entry into a slice."""
    match = _SLICE_TEXT.fullmatch(location)
    assert match is not None, location
    return slice(*(ast.literal_eval(part) for part in match.groups()))


def _same(left: Any, right: Any) -> bool:  # noqa: ANN401  # any value
    """Equal, and of the same type all the way down (``True`` is not ``1``)."""
    if type(left) is not type(right):
        return False
    if isinstance(left, list | tuple):
        return len(left) == len(right) and all(
            _same(a, b) for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, dict):
        return list(left) == list(right) and all(_same(left[k], right[k]) for k in left)
    return bool(left == right)


def _same_top(left: Any, right: Any) -> bool:  # noqa: ANN401  # any value
    """Equal, with the same type for the container and for each item held directly.

    A write of an equal value of the same type records nothing (``[1]`` over ``[True]`` is
    one), so a replay can differ from the container below the first level.
    """
    if type(left) is not type(right):
        return False
    if isinstance(left, list):
        return len(left) == len(right) and all(
            type(a) is type(b) and a == b for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, dict):
        return list(left) == list(right) and all(
            type(left[k]) is type(right[k]) and left[k] == right[k] for k in left
        )
    return bool(left == right)


# -- the reference reader ------------------------------------------------------------------


def replay_dict(entries: Sequence[ChangeLogEntry]) -> dict[Any, Any]:
    """Rebuild the contents of a ``TrackedDict`` from its entries alone."""
    contents: dict[Any, Any] = {}
    for entry in entries:
        action, extra = entry.action, entry.extra
        if action == "init":
            contents = _literal(extra["init_data"])
        elif action == "remove" and entry.path == ():  # clear
            contents.clear()
        elif action == "remove":  # __delitem__, pop, popitem
            del contents[entry.path[0]]
        elif entry.path == ():  # update(...), |=: every key written is in value
            contents.update(_literal(entry.value))
        else:  # add or update of one key: __setitem__, setdefault
            contents[entry.path[0]] = _literal(entry.value)
    return contents


def replay_list(entries: Sequence[ChangeLogEntry]) -> list[Any]:
    """Rebuild the contents of a ``TrackedList`` from its entries alone."""
    contents: list[Any] = []
    for entry in entries:
        action, extra = entry.action, entry.extra
        if action == "init":
            contents = _literal(extra["init_data"])
        elif action == "reorder":  # sort, reverse: new = [old[i] for i in value]
            contents = [contents[i] for i in _literal(entry.value)]
        elif action == "add" and entry.path == ():  # extend, +=, *= n
            contents.extend(_literal(entry.value))
        elif action == "add":  # append, insert
            contents.insert(entry.path[0], _literal(entry.value))
        elif action == "update" and entry.path == ():  # slice assignment
            contents[_parse_slice(extra["location"])] = _literal(entry.value)
        elif action == "update":
            contents[entry.path[0]] = _literal(entry.value)
        elif entry.path:  # remove one index: del, pop, remove
            del contents[entry.path[0]]
        elif "location" in extra:  # del of a slice
            del contents[_parse_slice(extra["location"])]
        else:  # clear, *= 0
            contents.clear()
    return contents


def replay_attributes(
    entries: Sequence[ChangeLogEntry], declared: dict[str, Any]
) -> dict[str, Any]:
    """Rebuild a ``TrackedAttr``'s monitored attributes from its entries.

    A declared field has no entry for its first assignment, so ``declared`` seeds it with
    the original value; an attribute added later starts from nothing, and its
    ``start monitoring`` entry sets it.
    """
    contents: dict[str, Any] = dict(declared)
    for entry in entries:
        if entry.action == "remove":
            del contents[entry.path[0]]
        elif entry.action in ("update", "start monitoring"):
            contents[entry.path[0]] = _literal(entry.value)
    return contents


# -- values and operations -----------------------------------------------------------------

_KEY_TEXT = st.sampled_from(["a", "b", "1", "None", ""])
_SCALARS = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(-3, 3),
    st.floats(allow_nan=False, allow_infinity=False, width=16),
    st.sampled_from(["", "a", "1", "None", "[1, 2]", "it's", 'say "hi"', "line\nbreak"]),
)
_LITERALS = st.recursive(
    _SCALARS,
    lambda inner: st.one_of(
        st.lists(inner, max_size=3),
        st.dictionaries(_KEY_TEXT, inner, max_size=3),
        st.tuples(inner, inner),
    ),
    max_leaves=6,
)
_DICT_KEYS = st.one_of(st.integers(-2, 2), _KEY_TEXT, st.none(), st.booleans())
_DICTS = st.dictionaries(_DICT_KEYS, _LITERALS, max_size=3)
_INDEXES = st.integers(-4, 4)
_OPTIONAL = st.one_of(st.none(), _INDEXES)
_SLICES = st.builds(slice, _OPTIONAL, _OPTIONAL, st.one_of(st.none(), st.integers(-2, 2)))
_LISTS = st.lists(_LITERALS, max_size=4)

_DICT_OPS = st.one_of(
    st.tuples(st.just("setitem"), _DICT_KEYS, _LITERALS),
    st.tuples(st.just("delitem"), _DICT_KEYS),
    st.tuples(st.just("pop"), _DICT_KEYS),
    st.tuples(st.just("pop_default"), _DICT_KEYS, _LITERALS),
    st.tuples(st.just("popitem")),
    st.tuples(st.just("setdefault"), _DICT_KEYS, _LITERALS),
    st.tuples(st.just("update"), _DICTS),
    st.tuples(st.just("ior"), _DICTS),
    st.tuples(st.just("clear")),
)
_LIST_OPS = st.one_of(
    st.tuples(st.just("setitem"), _INDEXES, _LITERALS),
    st.tuples(st.just("setslice"), _SLICES, _LISTS),
    st.tuples(st.just("delitem"), _INDEXES),
    st.tuples(st.just("delslice"), _SLICES),
    st.tuples(st.just("append"), _LITERALS),
    st.tuples(st.just("insert"), _INDEXES, _LITERALS),
    st.tuples(st.just("extend"), _LISTS),
    st.tuples(st.just("iadd"), _LISTS),
    st.tuples(st.just("imul"), st.integers(-1, 3)),
    st.tuples(st.just("pop"), _INDEXES),
    st.tuples(st.just("remove"), _LITERALS),
    st.tuples(st.just("clear")),
    st.tuples(st.just("sort"), st.booleans()),
    st.tuples(st.just("reverse")),
)


def _apply_dict(tracked: TrackedDict, operation: tuple[Any, ...]) -> None:
    name, *args = operation
    try:
        if name == "setitem":
            tracked[args[0]] = args[1]
        elif name == "delitem":
            del tracked[args[0]]
        elif name == "pop":
            tracked.pop(args[0])
        elif name == "pop_default":
            tracked.pop(args[0], args[1])
        elif name == "popitem":
            tracked.popitem()
        elif name == "setdefault":
            tracked.setdefault(args[0], args[1])
        elif name == "update":
            tracked.update(args[0])
        elif name == "ior":
            tracked |= args[0]
        else:
            tracked.clear()
    except KeyError:
        pass  # the plain dict raises it too, and nothing is recorded


def _apply_list(tracked: TrackedList, operation: tuple[Any, ...]) -> None:
    name, *args = operation
    try:
        if name == "setitem" or name == "setslice":
            tracked[args[0]] = args[1]
        elif name == "delitem" or name == "delslice":
            del tracked[args[0]]
        elif name == "append":
            tracked.append(args[0])
        elif name == "insert":
            tracked.insert(args[0], args[1])
        elif name == "extend":
            tracked.extend(args[0])
        elif name == "iadd":
            tracked += args[0]
        elif name == "imul":
            tracked *= args[0]
        elif name == "pop":
            tracked.pop(args[0])
        elif name == "remove":
            tracked.remove(args[0])
        elif name == "clear":
            tracked.clear()
        elif name == "sort":
            tracked.sort(key=repr, reverse=args[0])
        else:
            tracked.reverse()
    except (IndexError, ValueError):
        pass  # the plain list raises it too, and nothing is recorded


@given(initial=_DICTS, operations=st.lists(_DICT_OPS, max_size=12))
def test_replaying_dict_entries_rebuilds_the_contents(
    initial: dict[Any, Any], operations: list[tuple[Any, ...]]
) -> None:
    tracked = TrackedDict(initial)
    for operation in operations:
        _apply_dict(tracked, operation)
    replayed = replay_dict(tracked.tracking_changes())
    assert _same_top(replayed, dict(tracked))


@given(initial=_LISTS, operations=st.lists(_LIST_OPS, max_size=12))
def test_replaying_list_entries_rebuilds_the_contents(
    initial: list[Any], operations: list[tuple[Any, ...]]
) -> None:
    tracked = TrackedList(initial)
    for operation in operations:
        _apply_list(tracked, operation)
    replayed = replay_list(tracked.tracking_changes())
    assert _same_top(replayed, list(tracked))


class _Declared(TrackedAttr):
    """A ``TrackedAttr`` whose monitored attributes ``a`` and ``b`` are declared fields."""

    _tracking_fields: ClassVar[tuple[str, ...]] = ("a", "b")

    def __init__(self) -> None:
        super().__init__()
        self.a: Any = 0


_ATTR_NAMES = ["a", "b", "x", "y"]
_ATTR_OPS = st.one_of(
    st.tuples(st.just("set"), st.sampled_from(_ATTR_NAMES), _LITERALS),
    st.tuples(st.just("del"), st.sampled_from(_ATTR_NAMES)),
    st.tuples(st.just("monitor"), st.sampled_from(["x", "y"])),
)


@given(operations=st.lists(_ATTR_OPS, max_size=14))
@example(
    operations=[
        ("set", "a", "s"),
        ("set", "a", "t"),
        ("set", "b", "first"),
        ("set", "b", None),
        ("del", "a"),
        ("set", "a", None),
        ("monitor", "x"),
        ("set", "x", "q"),
        ("set", "x", [1, "z"]),
        ("del", "x"),
        ("set", "x", ""),
        ("monitor", "y"),
        ("set", "y", True),
    ]
)
def test_replaying_attribute_entries_rebuilds_the_attributes(
    operations: list[tuple[Any, ...]],
) -> None:
    obj = _Declared()
    monitored = {"a", "b"}  # ``x`` and ``y`` join with ``tracking_add_attribute_to_monitor``
    for name, *args in operations:
        if name == "monitor":
            obj.tracking_add_attribute_to_monitor(args[0])
            monitored.add(args[0])
        elif args[0] not in monitored:
            continue
        elif name == "set":
            setattr(obj, args[0], args[1])
        else:
            with contextlib.suppress(AttributeError):  # nothing to delete, nothing is recorded
                delattr(obj, args[0])
    declared = {}
    for field in ("a", "b"):
        with contextlib.suppress(KeyError):  # never assigned
            declared[field] = obj.tracking_get_original_value(field)
    replayed = replay_attributes(obj.tracking_changes(), declared)
    actual = {name: getattr(obj, name) for name in sorted(monitored) if hasattr(obj, name)}
    assert replayed.keys() == actual.keys()
    for name, value in actual.items():
        assert type(replayed[name]) is type(value)
        assert replayed[name] == value


# -- the replay on the case the issue reports ----------------------------------------------


def test_replay_of_the_issue_script_for_a_dict() -> None:
    tracked = TrackedDict({"a": 1, "b": 2, "c": 3, "d": 4})
    tracked["a"] = 1
    del tracked["a"]
    tracked.pop("b")
    tracked.popitem()
    tracked.setdefault("z", 5)
    tracked.update({"z": 6, "n": None})
    tracked.clear()
    assert replay_dict(tracked.tracking_changes()) == {}
    assert [e.action for e in tracked.tracking_changes()] == [
        "init",
        "remove",
        "remove",
        "remove",
        "add",
        "update",
        "remove",
    ]


def test_replay_of_the_issue_script_for_a_list() -> None:
    tracked = TrackedList([1, 2, 3, 4, 5])
    del tracked[0]
    tracked.pop()
    tracked.remove(3)
    del tracked[0:1]
    assert replay_list(tracked.tracking_changes()) == [4]
    tracked.clear()
    assert replay_list(tracked.tracking_changes()) == []


# -- one action per mutator ----------------------------------------------------------------


def _dict() -> TrackedDict:
    return TrackedDict({"a": 1, "b": 2})


def _list() -> TrackedList:
    return TrackedList([3, 1, 2])


def _delete_key(tracked: TrackedDict) -> None:
    del tracked["a"]


def _delete_index(tracked: TrackedList) -> None:
    del tracked[0]


def _delete_slice(tracked: TrackedList) -> None:
    del tracked[0:2]


def _list_set(tracked: TrackedList) -> None:
    tracked[0] = 9


def _set_slice(tracked: TrackedList) -> None:
    tracked[0:2] = [7, 8, 9]


def _ior(tracked: TrackedDict) -> None:
    tracked |= {"c": 3}


def _imul_zero(tracked: TrackedList) -> None:
    tracked *= 0


def _imul_two(tracked: TrackedList) -> None:
    tracked *= 2


def _iadd(tracked: TrackedList) -> None:
    tracked += [4]


# (id, factory, call, action, path, value, old_value)
_TABLE: list[
    tuple[str, Callable[[], Any], Callable[[Any], Any], str, tuple[Any, ...], str, Any]
] = [
    ("dict add", _dict, lambda t: t.__setitem__("c", 3), "add", ("c",), "3", None),
    ("dict update", _dict, lambda t: t.__setitem__("a", 5), "update", ("a",), "5", "1"),
    ("dict del", _dict, _delete_key, "remove", ("a",), "1", None),
    ("dict pop", _dict, lambda t: t.pop("a"), "remove", ("a",), "1", None),
    ("dict pop default", _dict, lambda t: t.pop("a", 0), "remove", ("a",), "1", None),
    ("dict popitem", _dict, lambda t: t.popitem(), "remove", ("b",), "2", None),
    ("dict setdefault", _dict, lambda t: t.setdefault("c", 3), "add", ("c",), "3", None),
    ("dict clear", _dict, lambda t: t.clear(), "remove", (), "{'a': 1, 'b': 2}", None),
    ("dict update new", _dict, lambda t: t.update({"c": 3}), "add", (), "{'c': 3}", None),
    (
        "dict update mixed",
        _dict,
        lambda t: t.update({"a": 5, "c": 3}),
        "update",
        (),
        "{'a': 5, 'c': 3}",
        "{'a': 1}",
    ),
    ("dict |= new", _dict, _ior, "add", (), "{'c': 3}", None),
    ("list set", _list, _list_set, "update", (0,), "9", "3"),
    ("list set slice", _list, _set_slice, "update", (), "[7, 8, 9]", "[3, 1]"),
    ("list del", _list, _delete_index, "remove", (0,), "3", None),
    ("list del slice", _list, _delete_slice, "remove", (), "[3, 1]", None),
    ("list pop", _list, lambda t: t.pop(), "remove", (2,), "2", None),
    ("list remove", _list, lambda t: t.remove(1), "remove", (1,), "1", None),
    ("list clear", _list, lambda t: t.clear(), "remove", (), "[3, 1, 2]", None),
    ("list *= 0", _list, _imul_zero, "remove", (), "[3, 1, 2]", None),
    ("list *= 2", _list, _imul_two, "add", (), "[3, 1, 2]", None),
    ("list append", _list, lambda t: t.append(4), "add", (3,), "4", None),
    ("list insert", _list, lambda t: t.insert(1, 4), "add", (1,), "4", None),
    ("list extend", _list, lambda t: t.extend([4, 5]), "add", (), "[4, 5]", None),
    ("list +=", _list, _iadd, "add", (), "[4]", None),
    ("list sort", _list, lambda t: t.sort(), "reorder", (), "[1, 2, 0]", None),
    ("list reverse", _list, lambda t: t.reverse(), "reorder", (), "[2, 1, 0]", None),
]


@pytest.mark.parametrize(
    ("make", "call", "action", "path", "value", "old_value"),
    [row[1:] for row in _TABLE],
    ids=[row[0] for row in _TABLE],
)
def test_each_mutator_records_its_action(
    make: Callable[[], Any],
    call: Callable[[Any], Any],
    action: str,
    path: tuple[Any, ...],
    value: str,
    old_value: str | None,
) -> None:
    tracked = make()
    before = len(tracked.tracking_changes())

    call(tracked)

    entries = tracked.tracking_changes()[before:]
    assert len(entries) == 1
    entry = entries[0]
    assert entry.action == action
    assert entry.path == path
    assert entry.value == value
    assert entry.old_value == old_value
    assert ("old_value" in entry.extra) == (old_value is not None)


def test_attribute_mutators_record_their_action() -> None:
    obj = _Declared()
    obj.a = 5
    obj.a = "five"
    update = obj.tracking_changes()[-1]
    assert (update.action, update.path, update.value, update.old_value) == (
        "update",
        ("a",),
        "'five'",
        "5",
    )
    del obj.a
    removal = obj.tracking_changes()[-1]
    assert (removal.action, removal.path, removal.value) == ("remove", ("a",), "'five'")
    assert removal.old_value is None
    obj.a = None
    again = obj.tracking_changes()[-1]
    assert (again.action, again.value, again.old_value) == ("update", "None", None)
    assert "old_value" not in again.extra

    obj.tracking_add_attribute_to_monitor("extra")
    obj.extra = 1
    obj.extra = 2
    added = obj.tracking_changes()[-2]
    changed = obj.tracking_changes()[-1]
    assert (added.action, added.value) == ("start monitoring", "1")
    assert (changed.action, changed.path, changed.value, changed.old_value) == (
        "update",
        ("extra",),
        "2",
        "1",
    )


def test_a_replaced_none_is_recorded_as_the_old_value() -> None:
    tracked = TrackedDict({"k": None})
    tracked["k"] = 1
    assert tracked.tracking_changes()[-1].old_value == "None"
    listing = TrackedList([None])
    listing[0] = 1
    assert listing.tracking_changes()[-1].old_value == "None"


# -- values read back ----------------------------------------------------------------------


def _recorded(value: Any) -> list[ChangeLogEntry]:  # noqa: ANN401  # any literal
    tracked_dict = TrackedDict({"k": "sentinel"})
    tracked_dict["k"] = value
    tracked_list = TrackedList(["sentinel"])
    tracked_list[0] = value
    obj = _Declared()
    obj.a = "sentinel"
    obj.a = value
    return [
        tracked_dict.tracking_changes()[-1],
        tracked_list.tracking_changes()[-1],
        obj.tracking_changes()[-1],
    ]


@given(value=_LITERALS)
def test_a_recorded_literal_reads_back_equal_and_of_the_same_type(
    value: Any,  # noqa: ANN401  # any literal
) -> None:
    for entry in _recorded(value):
        assert _same(_literal(entry.value), value)
        assert _same(_literal(entry.old_value), "sentinel")


@pytest.mark.parametrize(
    "value",
    [1, True, 1.0, "1", None, "None", "", [1, 2], "[1, 2]", (1,), {"a": 1}, "it's", 'a"b', "\n"],
)
def test_similar_values_record_different_text(value: Any) -> None:  # noqa: ANN401  # any literal
    seen: dict[str, Any] = {}
    for candidate in (1, True, 1.0, "1", None, "None", "", [1, 2], "[1, 2]", (1,), {"a": 1}):
        tracked = TrackedDict({"k": "sentinel"})
        tracked["k"] = candidate
        text = tracked.tracking_changes()[-1].value
        assert text is not None
        assert text not in seen or _same(seen[text], candidate)
        seen[text] = candidate
    tracked = TrackedDict({"k": "sentinel"})
    tracked["k"] = value
    assert _same(_literal(tracked.tracking_changes()[-1].value), value)


def test_the_issue_script_for_values_records_distinct_texts() -> None:
    tracked = TrackedDict()
    tracked["a"] = 1
    tracked["a"] = "1"
    tracked["b"] = None
    tracked["b"] = "None"
    tracked["c"] = [1, 2]
    tracked["c"] = "[1, 2]"
    assert [(e.extra["location"], e.value) for e in tracked.tracking_changes()[1:]] == [
        ("a", "1"),
        ("a", "'1'"),
        ("b", "None"),
        ("b", "'None'"),
        ("c", "[1, 2]"),
        ("c", "'[1, 2]'"),
    ]
    lines = [
        line
        for line in tracked.tracking_get_formatted_updates()
        if line.startswith(("Location", "Value"))
    ]
    assert lines.count("Value             : None") == 1
    assert "Value             : 'None'" in lines
    assert "Value             : '1'" in lines
