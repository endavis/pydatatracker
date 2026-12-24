"""The structured change-entry format: typed attributes, real paths, JSON-safe output.

Covers what ``docs/usage/change-entries.md`` documents: ``action``, ``method``, ``value``,
``old_value`` and ``path`` on ``ChangeLogEntry``, the path each mutator records, matching on
a path with ``FilteredObserver``, a ``to_dict()`` that ``json.dumps`` always accepts, and
the bound on rendered values.
"""

from __future__ import annotations

import datetime
import decimal
import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pydatatracker import ChangeCollector, TrackedAttr, TrackedDict, TrackedList
from pydatatracker import observers as observers_module
from pydatatracker.exporters import HttpExporter, JsonLinesExporter, KafkaExporter, S3Exporter
from pydatatracker.observers import FilteredObserver, build_observer_from_config, json_file_observer
from pydatatracker.utils import changelog
from pydatatracker.utils.changelog import ChangeLogEntry, json_safe_key


class _RaisingRepr:
    def __repr__(self) -> str:
        raise RuntimeError("no repr")

    def __hash__(self) -> int:
        return 7


class _Plain:
    pass


class _Attrs(TrackedAttr):
    tracking_fields = ("declared",)

    def __init__(self) -> None:
        super().__init__()
        self.declared = 1


def _last(obj: TrackedDict | TrackedList | TrackedAttr) -> ChangeLogEntry:
    entry = obj.tracking_last_change()
    assert entry is not None
    return entry


def _record(make: Callable[[], Any], act: Callable[[Any], Any]) -> ChangeLogEntry:
    """Return the entry the call ``act(obj)`` recorded on ``obj = make()``."""
    obj = make()
    before = len(obj.tracking_changes())
    act(obj)
    changes: list[ChangeLogEntry] = obj.tracking_changes()
    assert len(changes) == before + 1, [c.extra for c in changes[before:]]
    return changes[-1]


# --- typed attributes -----------------------------------------------------------------


def test_typed_attributes_mirror_extra() -> None:
    tracked = TrackedDict()
    tracked["a"] = 1
    entry = _last(tracked)
    assert entry.action == "add" == entry.extra["action"]
    assert entry.method == "__setitem__" == entry.extra["method"]
    assert entry.value == "1" == entry.extra["value"]
    assert entry.old_value is None
    assert entry.path == ("a",)
    assert entry.extra["location"] == "a"


def test_typed_attributes_are_none_when_absent() -> None:
    entry = ChangeLogEntry("u", capture_stack=False)
    assert (entry.action, entry.method, entry.value, entry.old_value) == (None, None, None, None)
    assert entry.path == ()
    assert entry.truncated is False


def test_value_is_rendered_text_not_a_live_object() -> None:
    inner: list[int] = [1]
    tracked = TrackedDict()
    tracked["k"] = inner
    entry = _last(tracked)
    inner.append(2)
    assert isinstance(entry.value, str)
    assert entry.value == "[1]"


def test_init_and_start_monitoring_entries() -> None:
    assert TrackedDict(a=1).tracking_changes()[0].path == ()
    assert TrackedDict(a=1).tracking_changes()[0].action == "init"
    attrs = TrackedAttr()
    attrs.tracking_add_attribute_to_monitor("late")
    attrs.late = 1
    entry = next(e for e in attrs.tracking_changes() if e.action == "start monitoring")
    assert entry.method is None
    assert entry.path == ("late",)


# --- the path of each mutator ----------------------------------------------------------

_DICT = lambda: TrackedDict({"a": 1, "b": 2, 3: "x"})  # noqa: E731  # a table of factories reads best as lambdas
_LIST = lambda: TrackedList([5, 3, 4, 1])  # noqa: E731  # a table of factories reads best as lambdas

_DICT_CASES: list[tuple[str, Callable[[Any], Any], tuple[Any, ...]]] = [
    ("setitem add", lambda d: d.__setitem__("n", 1), ("n",)),
    ("setitem update", lambda d: d.__setitem__("a", 9), ("a",)),
    ("setitem int key", lambda d: d.__setitem__(7, 9), (7,)),
    ("setitem tuple key", lambda d: d.__setitem__((1, 2), 9), ((1, 2),)),
    ("delitem", lambda d: d.__delitem__("a"), ("a",)),
    ("pop", lambda d: d.pop(3), (3,)),
    ("popitem", lambda d: d.popitem(), (3,)),
    ("setdefault", lambda d: d.setdefault("z", 5), ("z",)),
    ("update one key", lambda d: d.update({"q": 1}), ()),
    ("update several keys", lambda d: d.update({"q": 1, "r": 2}), ()),
    ("update keywords", lambda d: d.update(q=1), ()),
    ("clear", lambda d: d.clear(), ()),
]

_LIST_CASES: list[tuple[str, Callable[[Any], Any], tuple[Any, ...]]] = [
    ("setitem", lambda x: x.__setitem__(1, 9), (1,)),
    ("setitem negative", lambda x: x.__setitem__(-1, 9), (3,)),
    ("setitem slice", lambda x: x.__setitem__(slice(0, 2), [8, 9]), ()),
    ("setitem extended slice", lambda x: x.__setitem__(slice(0, 4, 2), [8, 9]), ()),
    ("delitem", lambda x: x.__delitem__(2), (2,)),
    ("delitem negative", lambda x: x.__delitem__(-1), (3,)),
    ("delitem slice", lambda x: x.__delitem__(slice(0, 2)), ()),
    ("append", lambda x: x.append(0), (4,)),
    ("insert", lambda x: x.insert(1, 0), (1,)),
    ("insert clamped", lambda x: x.insert(99, 0), (4,)),
    ("extend", lambda x: x.extend([7, 8]), ()),
    ("extend one", lambda x: x.extend([7]), ()),
    ("iadd", lambda x: x.__iadd__([7, 8]), ()),
    ("imul", lambda x: x.__imul__(2), ()),
    ("imul zero", lambda x: x.__imul__(0), ()),
    ("pop", lambda x: x.pop(), (3,)),
    ("pop index", lambda x: x.pop(0), (0,)),
    ("remove", lambda x: x.remove(4), (2,)),
    ("clear", lambda x: x.clear(), ()),
    ("sort", lambda x: x.sort(), ()),
    ("reverse", lambda x: x.reverse(), ()),
]


@pytest.mark.parametrize(("name", "act", "path"), _DICT_CASES, ids=[c[0] for c in _DICT_CASES])
def test_dict_path(name: str, act: Callable[[Any], Any], path: tuple[Any, ...]) -> None:
    assert _record(_DICT, act).path == path


@pytest.mark.parametrize(("name", "act", "path"), _LIST_CASES, ids=[c[0] for c in _LIST_CASES])
def test_list_path(name: str, act: Callable[[Any], Any], path: tuple[Any, ...]) -> None:
    assert _record(_LIST, act).path == path


def test_list_index_in_path_is_an_int() -> None:
    entry = _record(_LIST, lambda x: x.__setitem__(1, 9))
    assert type(entry.path[0]) is int


@pytest.mark.parametrize("how", ["declared", "added"])
def test_attribute_paths(how: str) -> None:
    obj = _Attrs()
    if how == "declared":
        name = "declared"
    else:
        name = "extra_attr"
        obj.tracking_add_attribute_to_monitor(name)
        obj.extra_attr = 0
    obj.__setattr__(name, 5)
    assert _last(obj).path == (name,)
    obj.tracking_lock(name)
    assert _last(obj).action == "lock"
    assert _last(obj).path == (name,)
    obj.tracking_unlock(name)
    assert _last(obj).action == "unlock"
    assert _last(obj).path == (name,)
    delattr(obj, name)
    assert _last(obj).action == "remove"
    assert _last(obj).path == (name,)


def test_whole_object_lock_and_unlock_paths() -> None:
    for obj in (TrackedDict(a=1), TrackedList([1]), _Attrs()):
        obj.tracking_lock()
        assert _last(obj).action == "lock"
        assert _last(obj).path == ()
        obj.tracking_unlock()
        assert _last(obj).action == "unlock"
        assert _last(obj).path == ()


def test_lock_of_a_child_reaches_the_parent_with_the_child_key() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = {"d": 1}
    root["c"].tracking_lock()
    assert [e.path for e in root.tracking_changes() if e.action == "lock"] == [("c",)]


def test_lock_of_a_subtree_gives_the_parent_one_entry_with_no_child_key() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = {"d": {"e": 1}}
    root.tracking_lock()
    assert [e.path for e in root.tracking_changes() if e.action == "lock"] == [()]
    assert [e.path for e in root["c"].tracking_changes() if e.action == "lock"] == [()]
    assert [e.path for e in root["c"]["d"].tracking_changes() if e.action == "lock"] == [()]


# --- forwarded paths -------------------------------------------------------------------


def test_forwarded_path_keeps_real_keys() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = {}
    root["c"][1] = "int key"
    root["c"]["1"] = "str key"
    root["c"]["a:b"] = 1
    root["c:a"] = {}
    root["c:a"]["b"] = 2
    paths = [e.path for e in root.tracking_changes()[1:] if len(e.path) == 2]
    assert paths == [("c", 1), ("c", "1"), ("c", "a:b"), ("c:a", "b")]
    assert [type(p[1]) for p in paths[:2]] == [int, str]
    # the display location keeps the ambiguity the path removes
    assert root.tracking_changes()[2].extra["location"] == "c:1"
    assert root.tracking_changes()[3].extra["location"] == "c:1"


def test_forwarded_path_through_a_list_uses_the_index() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["items"] = [{"k": 0}, {"k": 1}]
    root["items"][1]["k"] = 5
    assert _last(root).path == ("items", 1, "k")
    assert _last(root).extra["location"] == "items|1:k"


def test_forwarded_path_of_a_whole_container_change() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["l"] = [3, 1, 2]
    root["l"].sort()
    assert _last(root).path == ("l",)
    root["l"].clear()
    assert _last(root).path == ("l",)


def test_forwarded_path_through_an_attribute() -> None:
    holder = _Attrs()
    holder.tracking_add_attribute_to_monitor("child")
    child = TrackedDict()
    holder.__setattr__("child", child)
    child["x"] = 1
    assert _last(holder).path == ("child", "x")


def test_a_child_with_two_parents_gives_each_its_own_path() -> None:
    child = TrackedDict()
    first = TrackedDict()
    second = TrackedDict()
    first["a"] = child
    second["b"] = child
    child["k"] = 1
    assert _last(first).path == ("a", "k")
    assert _last(second).path == ("b", "k")
    assert _last(child).path == ("k",)


def test_extra_content_is_unchanged_by_the_path() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = {}
    root["c"]["k"] = "v"
    entry = _last(root)
    assert "path" not in entry.extra
    assert entry.extra["location"] == "c:k"
    assert entry.extra["value"] == "'v'"
    assert entry.extra["action"] == "add"


def test_a_path_is_a_tuple_of_the_very_keys() -> None:
    key = frozenset({1, 2})
    tracked = TrackedDict()
    tracked[key] = 1
    assert _last(tracked).path[0] is key


# --- equality of paths -----------------------------------------------------------------


def test_path_equality_is_python_equality_like_a_dict() -> None:
    entries = []
    for key in (1, 1.0, True):
        tracked = TrackedDict()
        tracked[key] = 0
        entries.append(_last(tracked))
    assert entries[0].path == entries[1].path == entries[2].path
    # a dict holds one of the three, never two
    assert len(dict.fromkeys([1, 1.0, True])) == 1
    # the exported form keeps the type, so the three stay apart there
    exported = [json.dumps(e.to_dict()["path"]) for e in entries]
    assert exported == ["[1]", "[1.0]", "[true]"]


def test_filter_on_path_uses_dict_equality() -> None:
    seen: list[ChangeLogEntry] = []
    tracked = TrackedDict()
    tracked.tracking_add_observer(FilteredObserver(seen.append, paths=[[1]]))
    tracked[True] = 0
    tracked["1"] = 0
    assert [e.path for e in seen] == [(True,)]


# --- FilteredObserver ------------------------------------------------------------------


def _filtered(
    paths: list[Any] | None = None,
    actions: list[str] | None = None,
    locations: list[str] | None = None,
) -> tuple[TrackedDict, list[ChangeLogEntry]]:
    seen: list[ChangeLogEntry] = []
    root = TrackedDict(tracking_auto_convert=True)
    root.tracking_add_observer(
        FilteredObserver(seen.append, actions=actions, locations=locations, paths=paths)
    )
    return root, seen


def test_filter_on_exact_path_and_prefix() -> None:
    root, seen = _filtered(paths=[("c", 1)])
    root["c"] = []
    root["c"].append("x")
    root["c"].append("y")
    root["d"] = []
    assert [e.path for e in seen] == [("c", 1)]
    root, seen = _filtered(paths=[("c",)])
    root["c"] = {}
    root["c"]["k"] = 1
    root["d"] = 1
    assert [e.path for e in seen] == [("c",), ("c", "k")]


def test_filter_distinguishes_int_and_str_keys() -> None:
    root, seen = _filtered(paths=[["c", 1]])
    root["c"] = {}
    root["c"][1] = "int"
    root["c"]["1"] = "str"
    assert [e.path for e in seen] == [("c", 1)]


def test_filter_on_path_combines_with_actions_and_locations() -> None:
    root, seen = _filtered(paths=[["c"]], actions=["add"], locations=["c:k"])
    root["c"] = {}
    root["c"]["k"] = 1
    root["c"]["k"] = 2
    root["c"]["j"] = 2
    assert [e.path for e in seen] == [("c", "k")]


def test_filter_without_paths_is_unchanged() -> None:
    root, seen = _filtered(actions=["add"])
    root["a"] = 1
    root["a"] = 2
    assert len(seen) == 1


def test_filter_with_an_empty_path_matches_every_entry() -> None:
    root, seen = _filtered(paths=[[]])
    root["a"] = 1
    root["b"] = {}
    assert len(seen) == 2


def test_filter_path_from_a_json_config(tmp_path: Path) -> None:
    config = json.loads(
        '{"type": "filtered", "options": {"paths": [["c", 1]]},'
        ' "observer": {"type": "change_collector"}}'
    )
    observer = build_observer_from_config(config)
    assert isinstance(observer, FilteredObserver)
    collector = observer.observer
    assert isinstance(collector, ChangeCollector)
    root = TrackedDict(tracking_auto_convert=True)
    root.tracking_add_observer(observer)
    root["c"] = ["a", "b"]
    root["c"][1] = "z"
    assert [e.path for e in collector.as_list()] == [("c", 1)]


def test_filtered_observer_helper_accepts_paths() -> None:
    seen: list[ChangeLogEntry] = []
    observer = observers_module.filtered_observer(seen.append, paths=[["a"]])
    tracked = TrackedDict()
    tracked.tracking_add_observer(observer)
    tracked["a"] = 1
    tracked["b"] = 1
    assert [e.path for e in seen] == [("a",)]


# --- JSON-safe output ------------------------------------------------------------------

_ODD_KEYS: list[Any] = [
    b"raw",
    datetime.date(2026, 1, 1),
    frozenset({1}),
    (1, "a"),
    float("nan"),
    float("inf"),
    -float("inf"),
    decimal.Decimal("1.5"),
    _RaisingRepr(),
    _Plain(),
    None,
    "text",
    7,
    10**5000,  # more digits than Python converts to text by default
    2.5,
    True,
]


def _strict_dumps(value: object) -> str:
    return json.dumps(value, allow_nan=False)


@pytest.mark.parametrize("key", _ODD_KEYS, ids=lambda k: type(k).__name__)
def test_to_dict_is_json_serialisable_for_any_key(key: object) -> None:
    root = TrackedDict()
    root["c"] = TrackedDict()
    root["c"][key] = 1
    for holder in (root, root["c"]):
        for entry in holder.tracking_changes():
            data = entry.to_dict()
            assert json.loads(_strict_dumps(data)) is not None
    assert len(_last(root).to_dict()["path"]) == 2


@pytest.mark.parametrize("key", _ODD_KEYS, ids=lambda k: type(k).__name__)
def test_to_dict_for_a_list_holding_odd_values(key: object) -> None:
    tracked = TrackedList()
    tracked.append(key)
    _strict_dumps(_last(tracked).to_dict())


def test_to_dict_location_is_converted_like_a_path_element() -> None:
    tracked = TrackedDict()
    tracked[b"raw"] = 1
    data = _last(tracked).to_dict()
    assert data["extra"]["location"] == {"type": "bytes", "repr": "b'raw'"}
    assert data["path"] == [{"type": "bytes", "repr": "b'raw'"}]
    # the entry itself keeps the real key
    assert _last(tracked).extra["location"] == b"raw"
    assert _last(tracked).path == (b"raw",)


def test_to_dict_keeps_plain_keys_plain() -> None:
    tracked = TrackedDict()
    tracked["a"] = 1
    tracked[2] = 1
    assert tracked.tracking_changes()[1].to_dict()["extra"]["location"] == "a"
    assert tracked.tracking_changes()[1].to_dict()["path"] == ["a"]
    assert _last(tracked).to_dict()["path"] == [2]


def test_to_dict_a_raising_repr_gives_the_placeholder() -> None:
    tracked = TrackedDict()
    tracked[_RaisingRepr()] = 1
    assert _last(tracked).to_dict()["path"] == [
        {"type": "_RaisingRepr", "repr": "<unrepresentable _RaisingRepr: RuntimeError>"}
    ]


def test_to_dict_non_finite_floats_stay_apart() -> None:
    forms = [json_safe_key(k) for k in (float("nan"), float("inf"), -float("inf"), 1.0)]
    assert [_strict_dumps(f) for f in forms] == [
        '{"type": "float", "repr": "nan"}',
        '{"type": "float", "repr": "inf"}',
        '{"type": "float", "repr": "-inf"}',
        "1.0",
    ]


def test_to_dict_subclass_of_a_plain_type_is_tagged() -> None:
    class Name(str):
        pass

    assert json_safe_key(Name("x")) == {"type": "Name", "repr": "'x'"}


def test_to_dict_a_huge_key_repr_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 20)
    form = json_safe_key(b"x" * 100)
    assert len(form["repr"]) < 80
    assert "truncated" in form["repr"]


@pytest.mark.parametrize("key", [b"raw", datetime.date(2026, 1, 1), frozenset({1}), (1, 2)])
def test_every_exporter_handles_the_issue_keys(key: object, tmp_path: Path) -> None:
    posted: list[Any] = []
    stored: list[Any] = []
    sent: list[Any] = []

    class Client:
        def put_object(self, **kwargs: object) -> None:
            stored.append(kwargs["Body"])

    class Producer:
        def send(self, topic: str, payload: bytes) -> None:
            sent.append(payload)

    tracked = TrackedDict()
    tracked.tracking_add_observer(JsonLinesExporter(tmp_path / "a.jsonl"))
    tracked.tracking_add_observer(json_file_observer(tmp_path / "b.jsonl"))
    tracked.tracking_add_observer(HttpExporter(lambda url, json=None: posted.append(json), "u"))
    tracked.tracking_add_observer(S3Exporter(Client(), "bucket"))
    tracked.tracking_add_observer(KafkaExporter(Producer(), "topic"))
    tracked[key] = 1
    assert key in tracked
    for name in ("a.jsonl", "b.jsonl"):
        lines = (tmp_path / name).read_text().splitlines()
        assert len(lines) == 1
        assert json.loads(lines[-1])["path"] == json.loads(_strict_dumps([json_safe_key(key)]))
    assert len(stored) == 1 and len(sent) == 1
    json.dumps(posted[-1])


def test_queue_observer_gets_a_json_safe_dict() -> None:
    queue: list[Any] = []

    class Q:
        def put(self, item: object) -> None:
            queue.append(item)

    tracked = TrackedDict()
    tracked.tracking_add_observer(observers_module.async_queue_observer(Q()))
    tracked[b"k"] = 1
    json.dumps(queue[-1])


# --- the bound on rendered values --------------------------------------------------------


def test_default_limit_leaves_ordinary_values_alone() -> None:
    assert changelog.MAX_RENDERED_LENGTH == 100_000
    tracked = TrackedList()
    tracked.extend(range(10_000))
    entry = _last(tracked)
    assert entry.truncated is False
    assert entry.value is not None
    assert entry.value.endswith("9999]")
    assert "truncated" not in entry.value


def test_a_long_value_is_cut_and_marked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 50)
    tracked = TrackedDict()
    tracked["k"] = list(range(1000))
    entry = _last(tracked)
    assert entry.truncated is True
    assert entry.value is not None
    assert entry.value.startswith("[0, 1, 2, 3")
    assert entry.value.endswith(
        changelog.TRUNCATION_MARKER.format(n=len(repr(list(range(1000)))) - 50)
    )
    assert len(entry.value) == 50 + len(entry.value.rsplit("...<", 1)[1]) + 4
    assert len(entry.extra["value"]) < 100


def test_a_long_string_is_cut_too(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 12)
    tracked = TrackedDict()
    tracked["k"] = "x" * 25
    assert _last(tracked).value == "'" + "x" * 11 + "...<truncated 15 more characters>"


def test_a_value_at_the_limit_is_not_cut(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 12)
    tracked = TrackedDict()
    tracked["k"] = "x" * 10
    assert _last(tracked).value == repr("x" * 10)
    assert _last(tracked).truncated is False


def test_the_limit_can_be_turned_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", None)
    tracked = TrackedDict()
    tracked["k"] = "x" * 200_000
    assert len(_last(tracked).value or "") == 200_002


def test_a_cut_value_does_not_parse_as_a_literal(monkeypatch: pytest.MonkeyPatch) -> None:
    import ast

    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 12)
    tracked = TrackedDict()
    tracked["k"] = [1, 2, 3, 4, 5, 6, 7, 8]
    with pytest.raises((SyntaxError, ValueError)):
        ast.literal_eval(_last(tracked).value or "")


def test_a_forwarded_entry_keeps_the_mark(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 12)
    root = TrackedDict(tracking_auto_convert=True)
    root["c"] = {}
    root["c"]["k"] = "y" * 30
    entry = _last(root)
    assert entry.truncated is True
    assert entry.value == "'" + "y" * 11 + "...<truncated 20 more characters>"


def test_a_long_location_text_is_cut_but_the_path_keeps_the_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 20)
    tracked = TrackedList()
    tracked.extend(range(50))
    entry = _last(tracked)
    assert entry.truncated is True
    assert "truncated" in entry.extra["location"]
    assert entry.path == ()


def test_the_bound_helper() -> None:
    assert changelog.bound_text("abc", 5) == ("abc", False)
    assert changelog.bound_text("abcdef", 5) == ("abcde...<truncated 1 more characters>", True)


# --- two different key sequences never give equal paths -----------------------------------

_keys = st.one_of(
    st.integers(-5, 5),
    st.text(alphabet="ab:1 ", max_size=3),
    st.binary(max_size=2),
    st.booleans(),
    st.none(),
    st.floats(allow_nan=False),
    st.tuples(st.integers(0, 2), st.text(alphabet="a:", max_size=2)),
    st.frozensets(st.integers(0, 2), max_size=2),
)
_sequences = st.lists(_keys, min_size=1, max_size=4)


def _exact(sequence: list[Any]) -> list[tuple[type, Any]]:
    return [(type(k), k) for k in sequence]


def _path_of(sequence: list[Any]) -> ChangeLogEntry:
    """Nest one dict per key but the last, set the last key, return the root's entry."""
    root = TrackedDict()
    node = root
    for key in sequence[:-1]:
        child = TrackedDict()
        node[key] = child
        node = child
    node[sequence[-1]] = "v"
    return _last(root)


@given(_sequences, _sequences)
def test_different_key_sequences_never_give_equal_paths(
    first: list[Any], second: list[Any]
) -> None:
    one, two = _path_of(first), _path_of(second)
    assert one.path == tuple(first)
    assert (one.path == two.path) == (tuple(first) == tuple(second))
    # in the output, equal paths mean the same keys of the same types
    same_output = json.dumps(one.to_dict()["path"]) == json.dumps(two.to_dict()["path"])
    assert same_output == (_exact(first) == _exact(second))
    json.dumps(one.to_dict(), allow_nan=False)


@given(st.integers(0, 3), st.text("a:1", max_size=2), st.text("a:1", max_size=2))
def test_paths_through_lists_and_dicts_stay_distinct(index: int, outer: str, inner: str) -> None:
    root = TrackedDict()
    items = TrackedList([None] * 4)
    root[outer] = items
    leaf = TrackedDict()
    items[index] = leaf
    leaf[inner] = 1
    entry = _last(root)
    assert entry.path == (outer, index, inner)
    assert type(entry.path[1]) is int
    assert entry.to_dict()["path"] == [outer, index, inner]


def test_nan_key_path_uses_identity_like_a_dict() -> None:
    nan = float("nan")
    tracked = TrackedDict()
    tracked[nan] = 1
    assert _last(tracked).path[0] is nan
    assert math.isnan(_last(tracked).path[0])


# -- rendering of values, snapshots and copies --------------------------------------------


def _attribute_names(entry: ChangeLogEntry) -> set[str]:
    return {name for name in ChangeLogEntry.__slots__ if name[0] != "_" and hasattr(entry, name)}


def _entry(**kwargs: Any) -> ChangeLogEntry:  # noqa: ANN401  # any entry field
    return ChangeLogEntry("obj", capture_stack=False, actor="tester", **kwargs)


def test_a_string_given_to_create_change_is_quoted() -> None:
    tracked = TrackedDict()
    tracked.tracking_create_change(action="add", value="x", old_value=None)
    entry = _last(tracked)
    assert entry.value == "'x'"
    assert entry.old_value == "None"


def test_a_name_field_keeps_its_text() -> None:
    entry = _entry(action="add", note="plain", flag=True, location="loc")
    assert entry.extra["note"] == "plain"
    assert entry.extra["flag"] == "True"
    assert entry.extra["location"] == "loc"


def test_a_forwarded_string_is_quoted_once_through_two_ancestors() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["a"] = {"b": {}}
    root["a"]["b"]["k"] = "v"
    entry = _last(root)
    assert entry.path == ("a", "b", "k")
    assert entry.value == "'v'"


def test_a_rendered_text_is_kept_as_a_plain_str() -> None:
    entry = _entry(action="init", init_data=changelog.Rendered("{'a': 1}"))
    assert entry.extra["init_data"] == "{'a': 1}"
    assert type(entry.extra["init_data"]) is str


def test_a_rendered_text_is_still_cut(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 10)
    entry = _entry(action="init", init_data=changelog.Rendered("x" * 25))
    assert entry.extra["init_data"] == "x" * 10 + "...<truncated 15 more characters>"
    assert entry.truncated is True


def test_snapshots_and_init_data_are_rendered_once() -> None:
    tracked = TrackedDict({"s": "a"}, tracking_capture_snapshots=True)
    assert tracked.tracking_changes()[0].extra["init_data"] == "{'s': 'a'}"
    tracked["t"] = "b"
    entry = _last(tracked)
    assert entry.extra["data_pre_change"] == "{'s': 'a'}"
    assert entry.extra["data_post_change"] == "{'s': 'a', 't': 'b'}"
    plain = TrackedList(["a"], tracking_capture_snapshots=True)
    plain.append("b")
    assert _last(plain).extra["data_post_change"] == "['a', 'b']"


def test_an_overridden_init_data_is_not_rendered_again() -> None:
    class Custom(TrackedDict):
        def _tracking_init_data(self) -> str:
            return "custom text"

    assert Custom().tracking_changes()[0].extra["init_data"] == "custom text"


def test_attribute_snapshots_are_rendered_by_the_entry() -> None:
    class Holder(TrackedAttr):
        tracking_fields = ("name",)

    holder = Holder()
    holder.name = "a"
    holder.name = "b"
    entry = _last(holder)
    assert entry.extra["data_pre_change"] == "'a'"
    assert entry.extra["data_post_change"] == "'b'"


def test_a_cut_value_is_identical_in_a_forwarded_copy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 12)
    entry = _entry(action="add", value="y" * 30, path=("k",))
    copied = entry.copy("TrackedDict", "other")
    assert copied.extra["value"] == entry.extra["value"]
    assert copied.truncated is True


def test_a_copy_has_the_attributes_of_a_built_entry() -> None:
    entry = _entry(action="add", value=1, path=("k",)).replace(
        tree=[{"type": "TrackedDict", "uuid": "t"}]
    )
    copied = entry.copy("TrackedList", "other")
    built = _entry(action="add", value=1, path=("k",))
    assert _attribute_names(copied) == _attribute_names(built)
    assert copied.uuid != entry.uuid
    assert copied.tracked_item_uuid == "other"
    assert copied.extra["type"] == "TrackedList"
    assert (copied.path, copied.actor, copied.created_time) == (
        entry.path,
        entry.actor,
        entry.created_time,
    )
    assert copied.tree == entry.tree


def test_an_old_value_whose_repr_raises_makes_one_entry() -> None:
    tracked = TrackedDict({"k": _RaisingRepr()})
    tracked["k"] = 1
    entries = tracked.tracking_changes()
    assert len(entries) == 2
    assert entries[-1].old_value == "<unrepresentable _RaisingRepr: RuntimeError>"


def test_format_data_shows_none_and_empty_values() -> None:
    entry = _entry(action="add", value=None, old_value="")
    assert entry.format_data("value", 10) == ["Value             : None"]
    assert entry.format_data("old_value", 10) == ["Old Value         : ''"]
    assert _entry(action="add", value="s").format_data("value", 10) == ["Value             : 's'"]


def test_format_data_skips_a_missing_data_field() -> None:
    assert _entry(action="add").format_data("value", 10) == []
    assert _entry(action="add").format_data("location", 10) == []


def test_old_value_is_listed_after_value() -> None:
    lines = _entry(action="update", value=2, old_value=1).format_detailed()
    names = [line.split(":")[0].strip() for line in lines]
    assert names.index("Old Value") == names.index("Value") + 1


@pytest.mark.parametrize(
    ("location", "text"),
    [("0,1,2", "0,1,2"), ("", ""), (None, "None"), (3, "3"), ("k", "k")],
)
def test_format_data_shows_every_location(location: Any, text: str) -> None:  # noqa: ANN401  # any key
    assert _entry(action="add", location=location).format_data("location", 10) == [
        f"Location          : {text}"
    ]


def test_a_value_that_does_not_parse_respects_the_line_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 400)
    entry = _entry(action="add", value=list(range(1000)))
    assert entry.truncated is True
    lines = entry.format_data("value", 3)
    assert len(lines) == 4
    assert lines[0].startswith("Value             : [0, 1, 2")
    assert lines[-1] == "                  : ..."
    assert all(len(line) <= 17 + 3 + 80 for line in lines)
    assert _entry(action="add", value=list(range(1000))).format_data("value", 3)[-1].endswith("...")


def test_an_unparseable_multiline_text_is_shown_line_by_line() -> None:
    entry = _entry(action="init", init_data=changelog.Rendered("first\nsecond"))
    assert entry.format_data("init_data", 10) == [
        "Init Data         : first",
        "                  : second",
    ]
