"""Short paths for creating an entry and a container (#283).

Each test pins what the full path did, so a short path that skips too much fails here.
"""

import contextlib
from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedDict, TrackedList
from pydatatracker.types._trackbase import TrackBase, _calls
from pydatatracker.utils.changelog import Rendered

# --- ChangeLogEntry(...) ----------------------------------------------------------------------


class SlotsEntry(ChangeLogEntry):
    __slots__ = ()


class PlainEntry(ChangeLogEntry):
    pass


def _entry(cls: type[ChangeLogEntry] = ChangeLogEntry, **kwargs: Any) -> ChangeLogEntry:  # noqa: ANN401  # any value
    return cls("u", capture_stack=False, action="add", **kwargs)


@pytest.mark.parametrize("cls", [ChangeLogEntry, SlotsEntry, PlainEntry])
def test_a_finished_entry_refuses_set_and_delete(cls: type[ChangeLogEntry]) -> None:
    entry = _entry(cls)
    with pytest.raises(AttributeError, match="immutable"):
        entry.actor = "x"
    with pytest.raises(AttributeError, match="immutable"):
        entry.brand_new = 1
    with pytest.raises(AttributeError, match="immutable"):
        del entry.actor
    assert entry.tracked_item_uuid == "u"
    assert entry.extra["action"] == "add"
    assert entry.path == ()


def test_a_subclass_overriding_setattr_still_gets_every_field() -> None:
    refused: list[str] = []

    class Loose(ChangeLogEntry):
        def __setattr__(self, name: str, value: Any) -> None:  # noqa: ANN401  # any value
            refused.append(name)
            object.__setattr__(self, name, value)

    entry = _entry(Loose, path=["a", 1])
    assert refused == []
    assert entry.tracked_item_uuid == "u"
    assert entry.path == ("a", 1)
    assert entry.truncated is False
    assert len(entry.uuid) == 32
    assert entry.created_time is not None
    assert entry.actor == ""
    assert list(entry.stack) == []


def test_a_subclass_overriding_init_still_gets_every_field() -> None:
    class Tagged(ChangeLogEntry):
        def __init__(self, item_uuid: str, **kwargs: Any) -> None:  # noqa: ANN401  # any value
            super().__init__(item_uuid, capture_stack=False, **kwargs)

    entry = Tagged("t", action="add", path=("k",))
    assert entry.tracked_item_uuid == "t"
    assert entry.path == ("k",)
    assert entry.extra["action"] == "add"


def test_overridden_stack_and_actor_hooks_are_both_used() -> None:
    class Hooked(ChangeLogEntry):
        def get_stack(self) -> list[str]:
            return ["frame"]

        def find_relevant_actor(self) -> str:
            return "me"

    entry = Hooked("u", capture_stack=True, action="add")
    assert list(entry.stack) == ["frame"]
    assert entry.actor == "me"


def test_a_store_from_an_overridden_hook_during_construction_is_refused() -> None:
    class Hooked(ChangeLogEntry):
        def get_stack(self) -> list[str]:
            self.actor = "sneaky"
            return []

    with pytest.raises(AttributeError, match="immutable"):
        Hooked("u", capture_stack=True, action="add")


def test_the_hooks_see_the_fields_unset_as_before() -> None:
    seen: list[bool] = []

    class Hooked(ChangeLogEntry):
        def get_stack(self) -> list[str]:
            seen.append(hasattr(self, "uuid"))
            return []

    Hooked("u", capture_stack=True, action="add")
    assert seen == [False]


def test_rendered_text_is_stored_as_a_plain_str() -> None:
    entry = _entry(value=Rendered("shown"), note="plain")
    assert entry.extra["value"] == "shown"
    assert type(entry.extra["value"]) is str
    assert type(entry.extra["note"]) is str


def test_a_str_subclass_a_cut_value_and_a_non_tuple_path_behave_as_before(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Text(str):
        __slots__ = ()

    monkeypatch.setattr("pydatatracker.utils.changelog.MAX_RENDERED_LENGTH", 10)
    entry = _entry(note=Text("short"), long="x" * 50, path=["a", "b"])
    assert entry.extra["note"] == "short"
    assert len(entry.extra["long"]) < 50
    assert entry.truncated is True
    assert entry.path == ("a", "b")
    assert type(entry.path) is tuple


# --- tracking_create_change -------------------------------------------------------------------


def _node(**kwargs: Any) -> TrackedDict[str, Any]:  # noqa: ANN401  # any value
    return TrackedDict(tracking_record_init=False, tracking_capture_stack=False, **kwargs)


def test_create_change_without_observer_or_parent_records_one_entry() -> None:
    node = _node()
    node.tracking_create_change(action="Invoked", flag="Info")
    (entry,) = node.tracking_changes()
    assert entry.extra["action"] == "Invoked"
    assert entry.extra["flag"] == "Info"
    assert entry.extra["type"] == "TrackedDict"
    assert _calls.scopes == []


def test_a_value_whose_repr_adds_an_observer_still_reaches_it() -> None:
    node = _node()
    seen: list[ChangeLogEntry] = []

    class Sneaky:
        def __repr__(self) -> str:
            node.tracking_add_observer(seen.append)
            return "sneaky"

    node.tracking_create_change(action="Invoked", value=Sneaky())
    assert [e.extra["value"] for e in seen] == ["sneaky"]
    assert len(node.tracking_changes()) == 1
    assert _calls.scopes == []


def test_a_value_whose_repr_attaches_a_parent_still_reaches_it() -> None:
    node = _node()
    parent: TrackedList[Any] = TrackedList(tracking_record_init=False)

    class Sneaky:
        def __repr__(self) -> str:
            if not node._tracking_parents:
                parent.append(node)
            return "sneaky"

    node.tracking_create_change(action="Invoked", value=Sneaky())
    assert [e.extra["action"] for e in parent.tracking_changes()] == ["add", "Invoked"]
    assert _calls.scopes == []


def test_a_value_whose_repr_changes_the_node_keeps_the_order_and_raises_observer_failures() -> None:
    node = _node()
    order: list[Any] = []
    node.tracking_add_observer(lambda entry: order.append(entry.extra["action"]))

    class Writer:
        def __repr__(self) -> str:
            node["k"] = 1
            return "writer"

    node.tracking_create_change(action="Invoked", value=Writer())
    assert [e.extra["action"] for e in node.tracking_changes()] == ["add", "Invoked"]
    assert order == ["add", "Invoked"]

    failing = _node()

    def boom(_entry: ChangeLogEntry) -> None:
        raise ValueError("observer failed")

    failing.tracking_add_observer(boom)

    class Writer2:
        def __repr__(self) -> str:
            failing["k"] = 1
            return "writer"

    with pytest.raises(ExceptionGroup) as raised:
        failing.tracking_create_change(action="Invoked", value=Writer2())
    assert len(raised.value.exceptions) == 2
    assert all(isinstance(exc, ValueError) for exc in raised.value.exceptions)
    assert [e.extra["action"] for e in failing.tracking_changes()] == ["add", "Invoked"]
    assert _calls.scopes == []


def test_called_inside_an_observer_it_joins_the_open_scope_in_order() -> None:
    node = _node()
    order: list[str] = []

    def react(entry: ChangeLogEntry) -> None:
        order.append(entry.extra["action"])
        if entry.extra["action"] == "add":
            node.tracking_create_change(action="Invoked")

    node.tracking_add_observer(react)
    node["a"] = 1
    assert order == ["add", "Invoked"]
    assert [e.extra["action"] for e in node.tracking_changes()] == ["add", "Invoked"]
    assert _calls.scopes == []


def test_a_build_that_raises_leaves_no_open_scope() -> None:
    class Broken(TrackedDict[str, Any]):
        fail = True

        def _tracking_build_change(self, **kwargs: Any) -> ChangeLogEntry:  # noqa: ANN401  # hook signature
            if self.fail:
                raise ValueError("no entry")
            return super()._tracking_build_change(**kwargs)

    node = Broken(tracking_record_init=False)
    with pytest.raises(ValueError, match="no entry"):
        node.tracking_create_change(action="Invoked")
    assert _calls.scopes == []
    node.fail = False
    node.tracking_create_change(action="Invoked")
    node["a"] = 1
    assert len(node.tracking_changes()) == 2


def test_an_override_of_a_delivery_step_and_of_build_change_are_used() -> None:
    received: list[str] = []
    built: list[dict[str, Any]] = []

    class Spy(TrackedDict[str, Any]):
        def _tracking_receive_change(self, change_log_entry: ChangeLogEntry) -> Any:  # noqa: ANN401  # hook signature
            received.append(change_log_entry.extra["action"])
            return super()._tracking_receive_change(change_log_entry)

        def _tracking_build_change(self, **kwargs: Any) -> ChangeLogEntry:  # noqa: ANN401  # hook signature
            built.append(dict(kwargs))
            return super()._tracking_build_change(**kwargs)

    spy = Spy(tracking_record_init=False)
    spy.tracking_create_change(action="Invoked")
    assert received == ["Invoked"]
    assert built == [{"action": "Invoked"}]


@pytest.mark.parametrize(("cap", "kept"), [(0, 0), (1, 1), (None, 3)])
def test_create_change_honours_the_history_cap(cap: int | None, kept: int) -> None:
    node = _node(tracking_max_changes=cap)
    for _ in range(3):
        node.tracking_create_change(action="Invoked")
    assert len(node.tracking_changes()) == kept


# --- filling a container ----------------------------------------------------------------------

HOOKS = [
    "tracking_convert_item",
    "_tracking_convert_item",
    "_tracking_convert_value",
    "_tracking_convert_to_trackable",
    "_tracking_store_item",
    "_tracking_link_stored_value",
]


def _counting_subclass(base: type[Any], hook: str, calls: list[Any]) -> type[Any]:
    original = getattr(base, hook)

    def override(self: Any, value: Any, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401  # hook signature
        calls.append(value)
        return original(self, value, *args, **kwargs)

    return type("Hooked", (base,), {hook: override})


@pytest.mark.parametrize("hook", HOOKS)
@pytest.mark.parametrize("base", [TrackedDict, TrackedList])
def test_each_overridden_hook_is_called_once_per_plain_value(base: type[Any], hook: str) -> None:
    calls: list[Any] = []
    with (
        pytest.warns(DeprecationWarning)
        if hook == "_tracking_convert_item"
        else contextlib.nullcontext()
    ):
        cls = _counting_subclass(base, hook, calls)
    if base is TrackedDict:
        node = cls({"a": 1, "b": "x", "c": None}, tracking_auto_convert=True)
    else:
        node = cls([1, "x", None], tracking_auto_convert=True)
    assert calls == [1, "x", None]
    assert len(node) == 3


@pytest.mark.parametrize("base", [TrackedDict, TrackedList])
def test_a_hook_patched_on_trackbase_after_class_creation_is_called(
    base: type[Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[Any] = []
    original = TrackBase.tracking_convert_item

    def hook(self: TrackBase, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
        seen.append(value)
        return original(self, value, location)

    monkeypatch.setattr(TrackBase, "tracking_convert_item", hook)
    base({"a": 1, "b": 2}) if base is TrackedDict else base([1, 2])
    assert seen == [1, 2]


@pytest.mark.parametrize("base", [TrackedDict, TrackedList])
def test_an_overridden_convert_steps_runs_even_when_every_value_is_plain(base: type[Any]) -> None:
    ran: list[bool] = []

    class Steps(base):  # type: ignore[misc]
        def _tracking_convert_steps(self) -> Any:  # noqa: ANN401  # hook signature
            ran.append(True)
            return super()._tracking_convert_steps()

    Steps({"a": 1}) if base is TrackedDict else Steps([1])
    assert ran == [True]


def test_mixed_input_converts_and_links_nested_children_in_order() -> None:
    node: TrackedDict[str, Any] = TrackedDict(
        {"a": 1, "d": {"x": 1, "l": [1, {"y": 2}]}, "b": "s", "l": [1, 2]},
        tracking_auto_convert=True,
    )
    assert list(node) == ["a", "d", "b", "l"]
    assert (node["a"], node["b"]) == (1, "s")
    assert type(node["d"]) is TrackedDict
    assert type(node["d"]["l"]) is TrackedList
    assert type(node["d"]["l"][1]) is TrackedDict
    assert type(node["l"]) is TrackedList
    locations = sorted(
        str(entry["location"]) for entry in node._tracking_child_tracked_items.values()
    )
    assert locations == ["d", "l"]
    assert node["d"]._tracking_parents
    node["d"]["l"][1]["y"] = 3
    assert node.tracking_changes()[-1].path == ("d", "l", 1, "y")

    items: TrackedList[Any] = TrackedList([1, {"a": 1}, "s", [2]], tracking_auto_convert=True)
    assert type(items[1]) is TrackedDict
    assert type(items[3]) is TrackedList
    assert sorted(e["location"] for e in items._tracking_child_tracked_items.values()) == [1, 3]


@pytest.mark.parametrize("twice", [False, True])
def test_a_pre_tracked_child_among_scalars_is_linked_and_counted(twice: bool) -> None:
    child: TrackedDict[str, int] = TrackedDict({"z": 1})
    node: TrackedDict[str, Any] = TrackedDict(
        {"a": 1, "c": child, "b": 2, **({"c2": child} if twice else {})}
    )
    (entry,) = node._tracking_child_tracked_items.values()
    assert entry["item"] is child
    assert entry["count"] == (2 if twice else 1)
    assert entry["location"] == "c"
    items: TrackedList[Any] = TrackedList([1, child, 2, *([child] if twice else [])])
    (list_entry,) = items._tracking_child_tracked_items.values()
    assert list_entry["count"] == (2 if twice else 1)
    assert list_entry["location"] == 1


def test_an_int_or_str_subclass_takes_the_full_path() -> None:
    class Num(int):
        __slots__ = ()

    class Text(str):
        __slots__ = ()

    seen: list[Any] = []

    class Hooked(TrackedList[Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            seen.append(type(value))
            return super().tracking_convert_item(value, location)

    Hooked([Num(1), Text("a"), 3])
    assert seen == [Num, Text, int]

    node: TrackedDict[str, Any] = TrackedDict({"n": Num(1), "t": Text("a")})
    assert type(node["n"]) is Num
    assert type(node["t"]) is Text

    # With the default hooks, the same input is stored as given.
    class Counting(TrackedList[Any]):
        pass

    assert [type(v) for v in Counting([Num(1), 2])] == [Num, int]


def test_a_tracking_keyword_that_is_not_an_option_still_raises() -> None:
    with pytest.raises(TypeError, match="tracking_x"):
        TrackedDict(tracking_x=1)
    with pytest.raises(TypeError, match="tracking_x"):
        TrackedDict({"a": 1}, tracking_x=1)
    assert dict(TrackedDict(a=1, b=2)) == {"a": 1, "b": 2}
