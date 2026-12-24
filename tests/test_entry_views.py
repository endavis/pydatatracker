"""Tests: a change is stored once, ancestors hold views of it, and entries cannot be changed."""

import copy
import gc
import json
import pickle
import threading
import weakref
from collections.abc import Callable
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.utils.changelog import ChangeLogEntry, FrozenList, ReadOnlyDict


class _Account(TrackedAttr):
    tracking_fields = ("declared",)
    added: Any

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)
        self.declared = 1


def _chain(
    depth: int = 2, *, capture_stack: bool = False, capture_snapshots: bool = False
) -> tuple[TrackedDict, list[TrackedDict]]:
    """Return a root and the nodes below it, root first, each holding the next under ``"c"``."""
    root = TrackedDict(
        tracking_auto_convert=True,
        tracking_capture_stack=capture_stack,
        tracking_capture_snapshots=capture_snapshots,
    )
    nodes = [root]
    for _ in range(depth):
        nodes[-1]["c"] = {}
        nodes.append(nodes[-1]["c"])
    return root, nodes


def _last(node: TrackedDict | TrackedList | TrackedAttr) -> ChangeLogEntry:
    entry = node.tracking_last_change()
    assert entry is not None
    return entry


def _content(entry: ChangeLogEntry) -> dict[str, Any]:
    """Everything a reader can get from an entry except its identity."""
    data = entry.to_dict()
    for name in ("uuid", "tracked_item_uuid", "created_time"):
        del data[name]
    data["tree"] = [{k: v for k, v in item.items() if k != "uuid"} for item in data["tree"]]
    data["detailed"] = entry.format_detailed(show_stack=True)[2:]
    return data


# --- one entry, many views -----------------------------------------------------------


def test_ancestors_hold_views_that_share_the_entry_data() -> None:
    _root, nodes = _chain(capture_stack=True)
    nodes[-1]["k"] = "value"
    seen = [_last(node) for node in reversed(nodes)]
    assert len({e.uuid for e in seen}) == 3
    assert [e.tracked_item_uuid for e in seen] == [n._tracking_uuid for n in reversed(nodes)]
    first = seen[0]
    for view in seen[1:]:
        assert view.created_time is first.created_time
        assert view.actor is first.actor
        assert view.stack is first.stack
        assert view.extra["value"] is first.extra["value"]
        assert view.truncated is first.truncated
        assert (view.action, view.method, view.value) == ("add", "__setitem__", "'value'")
    assert [e.path for e in seen] == [("k",), ("c", "k"), ("c", "c", "k")]
    assert [e.extra["location"] for e in seen] == ["k", "c:k", "c:c:k"]
    assert [len(e.tree) for e in seen] == [1, 2, 3]
    assert [item["type"] for item in seen[-1].tree] == ["TrackedDict"] * 3
    assert [item["uuid"] for item in seen[-1].tree] == [n._tracking_uuid for n in nodes]


def test_a_view_reads_the_same_as_the_copy_made_for_an_ancestor_before() -> None:
    _root, nodes = _chain(3, capture_snapshots=True)
    nodes[-1]["k"] = 1
    nodes[-1]["k"] = 2
    for view in (_last(nodes[0]), _last(nodes[1])):
        standalone = pickle.loads(pickle.dumps(view))
        assert _content(standalone) == _content(view)
        assert standalone == view
        assert standalone.extra == view.extra


def test_the_tree_of_a_view_lists_every_node_from_the_root() -> None:
    root, nodes = _chain(2)
    nodes[-1]["k"] = 1
    tree = _last(root).tree
    assert [item["uuid"] for item in tree] == [n._tracking_uuid for n in nodes]
    assert [item.get("location") for item in tree] == ["['c']", "['c']", "['k']"]


def test_a_child_with_two_paths_to_the_root_yields_two_views() -> None:
    shared = TrackedDict({"s": 1})
    left = TrackedDict({"one": shared})
    right = TrackedList([shared])
    top = TrackedDict({"l": left, "r": right})
    before = len(top.tracking_changes())
    shared["s"] = 2
    views = top.tracking_changes()[before:]
    assert len(views) == 2
    assert views[0].uuid != views[1].uuid
    assert sorted(e.path for e in views) == [("l", "one", "s"), ("r", 0, "s")]
    assert views[0].created_time is views[1].created_time
    assert sorted(e.extra["location"] for e in views) == ["l:one:s", "r|0:s"]


# --- immutable -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    [
        *("uuid", "tracked_item_uuid", "created_time", "actor", "stack", "extra", "path", "tree"),
        *("truncated", "header_column_width", "anything"),
    ],
)
@pytest.mark.parametrize("which", ["made", "view", "built"])
def test_assigning_to_an_entry_raises(name: str, which: str) -> None:
    root, nodes = _chain(1)
    nodes[-1]["k"] = 1
    entry = {
        "made": _last(nodes[-1]),
        "view": _last(root),
        "built": ChangeLogEntry("u", action="add"),
    }[which]
    with pytest.raises(AttributeError):
        setattr(entry, name, 1)
    with pytest.raises(AttributeError):
        delattr(entry, name)


@pytest.mark.parametrize("which", ["made", "view"])
def test_extra_tree_and_stack_cannot_be_changed(which: str) -> None:
    root, nodes = _chain(1, capture_stack=True)
    nodes[-1]["k"] = 1
    entry = _last(nodes[-1] if which == "made" else root)
    snapshot = _content(entry)
    for call in (
        lambda: entry.extra.__setitem__("a", 1),
        lambda: entry.extra.__delitem__("action"),
        lambda: entry.extra.update(a=1),
        lambda: entry.extra.pop("action"),
        lambda: entry.extra.popitem(),
        lambda: entry.extra.setdefault("a", 1),
        lambda: entry.extra.clear(),
        lambda: entry.extra.__ior__({"a": 1}),
        lambda: entry.tree[0].__setitem__("uuid", "x"),
        lambda: entry.tree[0].update(uuid="x"),
    ):
        with pytest.raises(TypeError):
            call()
    for call in (
        lambda: entry.tree.append({}),  # type: ignore[attr-defined]
        lambda: entry.stack.append("x"),  # type: ignore[attr-defined]
        lambda: entry.tree.__setitem__(0, {}),  # type: ignore[index]
        lambda: entry.stack.__setitem__(0, "x"),  # type: ignore[index]
    ):
        with pytest.raises((AttributeError, TypeError)):
            call()
    assert _content(entry) == snapshot


def test_extra_is_a_dict_that_compares_serialises_and_copies_like_one() -> None:
    entry = ChangeLogEntry("u", action="add", value=1, capture_stack=False)
    assert isinstance(entry.extra, dict)
    assert entry.extra == {"action": "add", "value": "1"}
    assert json.loads(json.dumps(entry.extra)) == {"action": "add", "value": "1"}
    assert {**entry.extra} == {"action": "add", "value": "1"}
    changeable = entry.extra.copy()
    changeable["more"] = 1
    assert type(changeable) is dict
    assert "more" not in entry.extra


def test_to_dict_returns_copies_the_caller_can_change() -> None:
    root, nodes = _chain(1, capture_stack=True)
    nodes[-1]["k"] = 1
    for entry in (_last(nodes[-1]), _last(root)):
        before = _content(entry)
        data = entry.to_dict()
        data["extra"]["action"] = "x"
        data["extra"]["new"] = 1
        data["tree"].append({})
        data["tree"][0]["uuid"] = "x"
        data["stack"].append("x")
        data["path"].append("x")
        assert _content(entry) == before
        again = entry.to_dict()
        assert again is not entry.to_dict()
        assert again["extra"] is not entry.to_dict()["extra"]
        json.dumps(again, allow_nan=False)


def test_a_cut_text_is_shared_and_marked_in_every_view(monkeypatch: pytest.MonkeyPatch) -> None:
    from pydatatracker.utils import changelog

    monkeypatch.setattr(changelog, "MAX_RENDERED_LENGTH", 12)
    root, nodes = _chain(1)
    nodes[-1]["k"] = "y" * 50
    assert _last(nodes[-1]).truncated
    assert _last(root).truncated
    assert _last(root).value == _last(nodes[-1]).value


# --- pickle, copy and deepcopy -------------------------------------------------------


@pytest.mark.parametrize("which", ["made", "view", "built"])
@pytest.mark.parametrize(
    "clone",
    [
        lambda e: pickle.loads(pickle.dumps(e, protocol=pickle.HIGHEST_PROTOCOL)),
        lambda e: pickle.loads(pickle.dumps(e, protocol=2)),
        lambda e: copy.copy(e),  # typed as the entry
        lambda e: copy.deepcopy(e),  # typed as the entry
    ],
    ids=["pickle", "pickle2", "copy", "deepcopy"],
)
def test_entries_pickle_and_copy_with_the_same_content(
    which: str, clone: Callable[[ChangeLogEntry], ChangeLogEntry]
) -> None:
    root, nodes = _chain(2, capture_stack=True)
    nodes[-1][("a", 1)] = {"x": [1]}
    entry = {
        "made": _last(nodes[-1]),
        "view": _last(root),
        "built": ChangeLogEntry("u", action="add", location=3, path=(3,)),
    }[which]
    other = clone(entry)
    assert other is not entry
    assert other == entry
    assert hash(other) == hash(entry)
    assert (other.uuid, other.tracked_item_uuid) == (entry.uuid, entry.tracked_item_uuid)
    assert other.created_time == entry.created_time
    assert other.path == entry.path
    assert other.tree == entry.tree
    assert other.stack == entry.stack
    assert other.extra == entry.extra
    assert _content(other) == _content(entry)
    with pytest.raises(AttributeError):
        other.path = ()
    with pytest.raises(TypeError):
        other.extra["a"] = 1


def test_a_pickled_view_does_not_carry_the_entries_below_it() -> None:
    root, nodes = _chain(30)
    nodes[-1]["k"] = "x" * 1000
    view = _last(root)
    own = _last(nodes[-1])
    assert len(pickle.dumps(view)) < 2 * len(pickle.dumps(own)) + 4000


def test_a_very_deep_view_reads_and_pickles_without_recursion() -> None:
    entry = ChangeLogEntry("u0", action="add", location="k", path=("k",), capture_stack=False)
    site = ("TrackedDict", True, ":")
    depth = 20_000
    for level in range(depth):
        entry = entry._view(f"u{level + 1}", "c", ":", site)
    assert len(entry.path) == depth + 1
    assert entry.extra["location"].count(":") == depth
    assert len(entry.tree) == depth
    clone = pickle.loads(pickle.dumps(entry))
    assert clone.path == entry.path
    assert clone.extra == entry.extra
    copy.deepcopy(entry)


# --- fixed at the time of the change -------------------------------------------------


def test_a_move_a_rename_or_an_unlink_does_not_change_an_old_entry() -> None:
    root = TrackedList(tracking_auto_convert=True)
    root.append({})
    root[0]["k"] = 1
    old = _last(root)  # never read until after the moves
    root.insert(0, {"other": 1})  # moves the child from index 0 to 1
    root.sort(key=lambda item: len(item))
    root.pop(0)
    root.pop(0)
    assert old.path == (0, "k")
    assert old.extra["location"] == "0:k"
    assert [item.get("location") for item in old.tree] == ["[0]", "['k']"]
    fresh = TrackedList(tracking_auto_convert=True)
    fresh.append({})
    fresh[0]["k"] = 1
    assert _content(old)["path"] == _content(_last(fresh))["path"]


def test_a_key_that_moves_between_parents_keeps_the_path_of_the_change() -> None:
    first = TrackedDict(tracking_auto_convert=True)
    first["a"] = {}
    child = first["a"]
    child["x"] = 1
    old = _last(first)
    second = TrackedDict()
    second["b"] = child
    del first["a"]
    child["x"] = 2
    assert old.path == ("a", "x")
    assert old.extra["location"] == "a:x"
    assert _last(second).path == ("b", "x")


# --- what an entry keeps alive -------------------------------------------------------


def test_a_history_keeps_keys_alive_but_not_values() -> None:
    class Key:
        def __repr__(self) -> str:
            return "Key()"

    key = Key()
    key_ref = weakref.ref(key)
    root = TrackedDict(tracking_auto_convert=True)
    root[key] = {}
    value = root[key]
    value_ref = weakref.ref(value)
    value["k"] = [1, 2]
    del root[key]
    entries = root.tracking_changes()
    del value, key
    gc.collect()
    assert value_ref() is None
    assert key_ref() is not None
    assert any(e.path[:1] == (key_ref(),) for e in entries)
    del entries
    root.tracking_changes()  # the history itself still holds the key
    assert key_ref() is not None


# --- bounded histories ---------------------------------------------------------------


def test_a_bounded_ancestor_and_an_unbounded_origin_drop_entries_independently() -> None:
    child = TrackedDict()
    root = TrackedDict(tracking_max_changes=3)
    root["c"] = child
    before = len(child.tracking_changes())
    for i in range(6):
        child["k"] = i
    assert len(child.tracking_changes()) == before + 6
    kept = root.tracking_changes()
    assert [e.value for e in kept] == ["3", "4", "5"]
    assert [e.path for e in kept] == [("c", "k")] * 3
    # An entry the ancestor dropped is still whole at the origin.
    first = child.tracking_changes()[before]
    assert (first.value, first.path, first.extra["location"]) == ("0", ("k",), "k")


def test_a_bounded_origin_keeps_its_views_at_an_unbounded_ancestor() -> None:
    child = TrackedDict(tracking_max_changes=2)
    root = TrackedDict()
    root["c"] = child
    for i in range(5):
        child["k"] = i
    assert [e.value for e in child.tracking_changes()] == ["3", "4"]
    views = [e for e in root.tracking_changes() if e.path[:1] == ("c",) and len(e.path) == 2]
    assert [e.value for e in views] == ["0", "1", "2", "3", "4"]
    assert views[0].extra["location"] == "c:k"
    assert [item["location"] for item in views[0].tree] == ["['c']", "['k']"]


def test_a_history_that_keeps_nothing_still_forwards() -> None:
    root = TrackedDict(tracking_auto_convert=True, tracking_max_changes=0)
    seen: list[ChangeLogEntry] = []
    root.tracking_add_observer(seen.append)
    root["c"] = {}
    root["c"]["k"] = 1
    assert root.tracking_changes() == []
    assert [e.path for e in seen] == [("c",), ("c", "k")]


# --- observers see views -------------------------------------------------------------


def test_observers_of_an_ancestor_receive_the_view_it_records() -> None:
    root, nodes = _chain(2)
    seen: list[ChangeLogEntry] = []
    root.tracking_add_observer(seen.append)
    nodes[-1]["k"] = 1
    assert len(seen) == 1
    assert seen[0] is _last(root)
    assert seen[0].tracked_item_uuid == root._tracking_uuid
    assert seen[0].path == ("c", "c", "k")


# --- attributes of both kinds ---------------------------------------------------------


@pytest.mark.parametrize("name", ["declared", "added"])
def test_paths_through_a_tracked_attr_for_declared_and_added_attributes(name: str) -> None:
    account = _Account()
    account.tracking_add_attribute_to_monitor("added")
    account.added = 1
    root = TrackedDict()
    root["acct"] = account
    setattr(account, name, 5)
    setattr(account, name, 6)
    view = _last(root)
    assert view.path == ("acct", name)
    assert view.extra["location"] == f"acct.{name}"
    assert view.old_value == "5"
    assert view.value == "6"


# --- lock() and unlock() of a subtree -------------------------------------------------


def _actions(node: TrackedDict | TrackedList | TrackedAttr, action: str) -> list[ChangeLogEntry]:
    return [e for e in node.tracking_changes() if e.action == action]


def test_lock_of_a_subtree_gives_each_history_one_entry() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    for i in range(50):
        root[i] = {"leaf": {}}
    sizes = {id(n): len(n.tracking_changes()) for n in [root, *root.values()]}
    heard: list[ChangeLogEntry] = []
    root.tracking_add_observer(heard.append)
    root.tracking_lock()
    root.tracking_unlock()
    assert len(root.tracking_changes()) == sizes[id(root)] + 2
    assert [e.action for e in heard] == ["lock", "unlock"]
    assert [e.path for e in heard] == [(), ()]
    for child in root.values():
        assert len(_actions(child, "lock")) == 1
        assert len(_actions(child, "unlock")) == 1
        assert len(_actions(child["leaf"], "lock")) == 1
        assert _actions(child, "lock")[0].path == ()


def test_lock_of_a_child_reaches_every_ancestor_once() -> None:
    root, nodes = _chain(3)
    nodes[-1]["leaf"] = {}
    nodes[-2].tracking_lock()
    assert [e.path for e in _actions(nodes[-1], "lock")] == [()]
    assert [e.path for e in _actions(nodes[-2], "lock")] == [()]
    assert [e.path for e in _actions(nodes[-3], "lock")] == [("c",)]
    assert [e.path for e in _actions(root, "lock")] == [("c", "c")]
    assert _actions(root, "lock")[0].extra["location"] == "c:c"
    nodes[-2].tracking_unlock()
    assert [e.path for e in _actions(root, "unlock")] == [("c", "c")]


def test_a_node_another_parent_does_not_lock_reaches_that_parent() -> None:
    shared = TrackedDict({"s": 1})
    locked = TrackedDict({"one": shared})
    other = TrackedDict({"two": shared})
    locked.tracking_lock()
    assert [e.path for e in _actions(shared, "lock")] == [()]
    assert [e.path for e in _actions(locked, "lock")] == [()]
    assert [e.path for e in _actions(other, "lock")] == [("two",)]
    locked.tracking_unlock()  # other does not lock shared, so shared is unlocked
    assert [e.path for e in _actions(other, "unlock")] == [("two",)]


def test_lock_summary_for_a_tracked_attr_reaches_the_parent_once() -> None:
    account = _Account()
    account.tracking_add_attribute_to_monitor("added")
    account.added = {"x": 1}
    root = TrackedDict()
    root["acct"] = account
    account.tracking_lock()
    assert [e.path for e in _actions(root, "lock")] == [("acct",)]
    own = [e.path for e in _actions(account, "lock")]
    assert sorted(own, key=repr) == sorted([("declared",), ("added",), ()], key=repr)
    assert [e.path for e in _actions(account.added, "lock")] == [()]
    account.tracking_unlock()
    assert [e.path for e in _actions(root, "unlock")] == [("acct",)]
    root.tracking_changes().clear()
    account.tracking_lock("declared")
    assert [e.path for e in _actions(root, "lock")][-1] == ("acct", "declared")
    account.tracking_unlock("declared")
    assert [e.path for e in _actions(root, "unlock")][-1] == ("acct", "declared")


def test_lock_of_one_attribute_does_not_forward_the_value_entries() -> None:
    account = _Account()
    account.tracking_add_attribute_to_monitor("added")
    account.added = {"x": {}}
    root = TrackedDict()
    root["acct"] = account
    before = len(root.tracking_changes())
    account.tracking_lock("added")
    assert len(root.tracking_changes()) == before + 1
    assert _last(root).path == ("acct", "added")
    assert [e.path for e in _actions(account.added, "lock")] == [()]
    assert [e.path for e in _actions(account.added["x"], "lock")] == [()]


# --- other threads -------------------------------------------------------------------


def test_a_reader_in_another_thread_never_sees_a_half_built_entry() -> None:
    root, nodes = _chain(3)
    leaf = nodes[-1]
    done = threading.Event()
    errors: list[BaseException] = []

    def writer() -> None:
        try:
            for i in range(1500):
                leaf["k"] = i
        except BaseException as exc:
            errors.append(exc)
        finally:
            done.set()

    def reader() -> None:
        try:
            while not done.is_set():
                for entry in root.tracking_changes()[-20:]:
                    path, tree, extra = entry.path, entry.tree, entry.extra
                    if path:
                        assert len(tree) == len(path)
                        assert extra["location"] == ":".join(str(key) for key in path)
                    assert entry.to_dict()["path"] == list(path)
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=reader) for _ in range(3)]
    threads.append(threading.Thread(target=writer))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []


# --- replace, FrozenList, ReadOnlyDict, header width -----------------------------------


def test_replace_returns_a_new_entry_and_checks_names() -> None:
    entry = ChangeLogEntry("u", capture_stack=False, action="add")
    other = entry.replace(uuid="x" * 32, stack=["frame"], tree=[{"type": "T", "uuid": "t"}])
    assert other.uuid == "x" * 32
    assert other.stack == ["frame"]
    assert other.tree == [{"type": "T", "uuid": "t"}]
    assert entry.stack == [] and entry.tree == []
    assert other.action == "add"
    with pytest.raises(TypeError, match="unexpected"):
        entry.replace(nothing=1)


def test_frozen_list_compares_with_lists_and_tuples() -> None:
    frozen = FrozenList(["a", "b"])
    assert frozen == ["a", "b"]
    assert frozen == ["a", "b"]
    assert frozen == ("a", "b")
    assert frozen != ["a"]
    assert frozen != "ab"
    assert repr(frozen) == "['a', 'b']"
    assert hash(frozen) == hash(("a", "b"))
    assert pickle.loads(pickle.dumps(frozen)) == frozen
    assert FrozenList() == []


def test_read_only_dict_refuses_every_write_and_copies() -> None:
    data = ReadOnlyDict({"a": 1})
    assert data == {"a": 1}
    assert pickle.loads(pickle.dumps(data)) == data
    assert type(pickle.loads(pickle.dumps(data))) is ReadOnlyDict
    assert copy.deepcopy(data) == data
    assert type(data.copy()) is dict
    assert data | {"b": 2} == {"a": 1, "b": 2}
    with pytest.raises(TypeError, match="read-only"):
        data["b"] = 2


def test_the_header_width_is_an_argument() -> None:
    entry = ChangeLogEntry("u", capture_stack=False, actor="me", action="add")
    assert entry.header_column_width == 17
    narrow = entry.format_detailed(header_column_width=6)
    assert narrow == [line for line in narrow if line]  # no blank lines
    assert narrow[0].startswith("Change UUID : ")
    assert entry.format_data("actor", 5, 6) == ["Actor  : me"]
    assert entry.format_data("actor", 5) == ["Actor             : me"]


def test_a_subclass_with_slots_stays_an_immutable_entry() -> None:
    class Tagged(ChangeLogEntry):
        __slots__ = ()

    entry = Tagged("u", capture_stack=False, action="add")
    assert type(entry) is Tagged
    assert entry.action == "add"
    with pytest.raises(AttributeError):
        entry.path = ()


def test_a_plain_subclass_works_and_can_override_the_actor_lookup() -> None:
    class Loose(ChangeLogEntry):
        def find_relevant_actor(self) -> str:
            return "from the subclass"

    entry = Loose("u", action="add", value="x", path=("k",))
    assert type(entry) is Loose
    assert (entry.actor, entry.action, entry.value) == ("from the subclass", "add", "'x'")
    assert entry.path == ("k",)
    assert len(entry.tree) == 0
    with pytest.raises(AttributeError, match="ChangeLogEntry is immutable"):
        entry.actor = "other"


def test_the_error_of_a_view_names_the_public_class() -> None:
    root = TrackedDict(tracking_auto_convert=True)
    root["a"] = {}
    root["a"]["k"] = 1
    with pytest.raises(AttributeError, match=r"^ChangeLogEntry is immutable: cannot set 'actor'"):
        root.tracking_changes()[-1].actor = "x"
