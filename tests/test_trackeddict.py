"""Tests for `TrackedDict` steady-state behavior."""

from __future__ import annotations

from collections import Counter, OrderedDict, defaultdict, deque
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict, TrackedList
from pydatatracker.utils.changelog import ChangeLogEntry


def _latest_change(tracked: TrackedDict) -> ChangeLogEntry:
    return tracked.tracking_changes()[-1]


def test_tracked_dict_pop_logs_removed_items() -> None:
    """Popping keys should record removal metadata."""
    tracked = TrackedDict({"status": "pending"})

    result = tracked.pop("status")

    change = _latest_change(tracked)
    assert result == "pending"
    assert change.extra["action"] == "update"
    assert change.extra["location"] == "status"
    assert "pending" in change.extra["removed_items"]


def test_tracked_dict_setitem_child_updates_forward_to_parent() -> None:
    """A child assigned via __setitem__ into an empty parent forwards its changes."""
    parent = TrackedDict(tracking_auto_convert=True)
    parent["child"] = {"state": "draft"}
    before = len(parent.tracking_changes())

    parent["child"]["state"] = "final"

    change = _latest_change(parent)
    assert change.extra["location"] == "child:state"
    assert change.extra["value"] == "final"
    assert len(parent.tracking_changes()) == before + 1


def test_tracked_dict_child_tracks_its_own_updates() -> None:
    """Child tracked dicts still emit their own change log entries."""
    parent = TrackedDict(tracking_auto_convert=True)
    parent["child"] = {"state": "draft"}
    child = parent["child"]

    child["state"] = "final"

    change = _latest_change(child)
    assert change.extra["action"] == "update"
    assert change.extra["location"] == "state"
    assert change.extra["value"] == "final"


def test_tracked_dict_setdefault_records_default_and_return() -> None:
    """`setdefault` tracks the provided default and the return value."""
    tracked = TrackedDict({"a": 1})

    returned = tracked.setdefault("b", 2)

    change = _latest_change(tracked)
    assert returned == 2
    assert change.extra["action"] == "update"
    assert change.extra["location"] == "b"
    assert change.extra["default"] == "2"
    assert change.extra["return_value"] == "2"


def test_tracked_dict_update_logs_replacements() -> None:
    """`update` notes removed values when keys are overwritten."""
    tracked = TrackedDict({"a": 1})

    tracked.update({"a": 3, "b": 2})

    change = _latest_change(tracked)
    assert change.extra["action"] == "update"
    assert "1" in change.extra["removed_items"]
    assert "{'a': 3" in change.extra["value"]
    assert "'b': 2" in change.extra["value"]


def test_tracked_dict_clear_records_removed_items() -> None:
    """`clear` stores all removed values."""
    tracked = TrackedDict({"a": 1, "b": 2})

    tracked.clear()

    change = _latest_change(tracked)
    assert change.extra["action"] == "remove"
    assert "[1, 2]" in change.extra["removed_items"]


def test_tracked_dict_copy_untracked_returns_plain_dict() -> None:
    """`copy(untracked=True)` returns regular dictionaries."""
    tracked = TrackedDict({"a": {"nested": 1}}, tracking_auto_convert=True)

    before = len(tracked.tracking_changes())

    clone = tracked.copy(untracked=True)

    assert isinstance(clone, dict)
    assert isinstance(clone["a"], dict)
    assert len(tracked.tracking_changes()) == before


def test_tracked_dict_snapshot_opt_in_records_repr() -> None:
    """`tracking_capture_snapshots` controls repr logging."""
    tracked = TrackedDict(tracking_capture_snapshots=True)

    tracked["a"] = 1
    change = tracked.tracking_changes()[-1]
    assert "data_pre_change" in change.extra
    assert change.extra["data_post_change"].endswith("1}")

    tracked2 = TrackedDict()
    tracked2["a"] = 1
    change2 = tracked2.tracking_changes()[-1]
    assert "data_pre_change" not in change2.extra


def test_snapshot_pre_change_is_the_repr_before_the_mutation() -> None:
    tracked = TrackedDict(tracking_capture_snapshots=True)
    before = repr(tracked)
    tracked["a"] = 1
    assert tracked.tracking_changes()[-1].extra["data_pre_change"] == before


def test_snapshots_off_never_take_a_repr() -> None:
    class _Probe:
        reprs = 0

        def __repr__(self) -> str:
            type(self).reprs += 1
            return "probe"

    tracked = TrackedDict({"p": _Probe()}, tracking_record_init=False)
    tracked["x"] = 1
    assert _Probe.reprs == 0


def test_forwarded_child_change_is_recorded_once_on_parent() -> None:
    """A change forwarded from a nested child appears exactly once in the parent log."""
    parent = TrackedDict({"child": {"state": "draft"}}, tracking_auto_convert=True)
    before = len(parent.tracking_changes())

    parent["child"]["state"] = "final"

    changes = parent.tracking_changes()
    assert len(changes) == before + 1
    assert changes[-1].extra["location"] == "child:state"
    uuids = [entry.uuid for entry in changes]
    assert len(uuids) == len(set(uuids))
    assert parent._tracking_change_uuids == set(uuids)


def test_same_entry_is_recorded_once() -> None:
    """Passing the same entry to the parent twice records it only once."""
    tracked = TrackedDict({"a": 1})
    tracked["a"] = 2
    entry = tracked.tracking_changes()[-1]
    count = len(tracked.tracking_changes())

    assert tracked._tracking_record_change(entry) is False
    tracked._tracking_notify_observers(entry)

    assert len(tracked.tracking_changes()) == count
    new_entry = ChangeLogEntry(tracked._tracking_uuid, action="x")
    assert tracked._tracking_record_change(new_entry) is True
    assert tracked.tracking_changes()[-1] is new_entry


def test_tracked_dict_record_init_false_has_no_entries() -> None:
    assert TrackedDict(tracking_record_init=False).tracking_changes() == []


def test_tracked_dict_default_records_init() -> None:
    changes = TrackedDict().tracking_changes()
    assert [c.extra["action"] for c in changes] == ["init"]


def _forwarded(parent: TrackedDict, child: TrackedDict, value: str) -> int:
    before = len(parent.tracking_changes())
    child["state"] = value
    return len(parent.tracking_changes()) - before


def test_tracked_dict_update_and_setdefault_link_child_in_empty_parent() -> None:
    """update and setdefault on an empty parent link the new child."""
    via_update = TrackedDict(tracking_auto_convert=True)
    via_update.update({"c": {"state": "a"}})
    assert _forwarded(via_update, via_update["c"], "b") == 1

    via_default = TrackedDict(tracking_auto_convert=True)
    via_default.setdefault("c", {"state": "a"})
    assert _forwarded(via_default, via_default["c"], "b") == 1


def test_tracked_dict_child_inherits_parent_settings_when_parent_empty() -> None:
    """Children linked into an empty parent inherit its tracking settings."""
    parent = TrackedDict(
        tracking_auto_convert=True,
        tracking_capture_snapshots=True,
        tracking_record_init=False,
    )
    parent["c"] = {"state": "a"}
    child = parent["c"]
    assert child._tracking_capture_snapshots is True
    assert child._tracking_record_init is False


def test_tracked_dict_child_inherits_max_changes() -> None:
    """A nested child inherits the parent's cap unless it passes its own."""
    parent = TrackedDict(tracking_auto_convert=True, tracking_max_changes=5)
    parent["c"] = {"state": "a"}
    child = parent["c"]
    assert child._tracking_max_changes == 5
    assert isinstance(child._tracking_changes, deque)
    assert child._tracking_changes.maxlen == 5

    own = TrackedDict(tracking_parent=parent, tracking_max_changes=2)
    assert own._tracking_max_changes == 2
    assert isinstance(own._tracking_changes, deque)
    assert own._tracking_changes.maxlen == 2


def test_tracked_dict_uncapped_parent_gives_uncapped_child() -> None:
    """Without a cap on the parent the child history stays a plain list."""
    parent = TrackedDict(tracking_auto_convert=True)
    parent["c"] = {"state": "a"}
    child = parent["c"]
    assert child._tracking_max_changes is None
    assert isinstance(child._tracking_changes, list)


def test_tracked_dict_child_init_recorded_into_capped_container() -> None:
    """A child's ``init`` entry lands in the capped child history."""
    parent = TrackedDict(tracking_auto_convert=True, tracking_max_changes=10)
    child = TrackedDict({"a": 1}, tracking_parent=parent)
    assert [c.extra["action"] for c in child.tracking_changes()][:1] == ["init"]
    assert isinstance(child._tracking_changes, deque)
    assert child._tracking_changes.maxlen == 10


def test_tracked_dict_overwrite_and_delete_unlink_child() -> None:
    """Overwriting or deleting a child (even an empty one) stops forwarding."""
    parent = TrackedDict(tracking_auto_convert=True)
    parent["c"] = {"state": "a"}
    old = parent["c"]
    parent["c"] = 1
    assert _forwarded(parent, old, "b") == 0

    parent["e"] = {}
    empty = parent["e"]
    del parent["e"]
    assert _forwarded(parent, empty, "b") == 0


def test_tracked_dict_reassigning_same_child_keeps_link() -> None:
    """Re-assigning the same child object leaves it linked."""
    parent = TrackedDict(tracking_auto_convert=True)
    parent["c"] = {"state": "a"}
    child = parent["c"]
    parent["c"] = child
    assert _forwarded(parent, child, "b") == 1
    parent.update({"c": child})
    assert _forwarded(parent, child, "c") == 1


def test_tracked_dict_pop_popitem_clear_unlink_children() -> None:
    """pop, popitem and clear still unlink children."""
    parent = TrackedDict(tracking_auto_convert=True)
    parent["a"] = {"state": "x"}
    parent["b"] = {"state": "x"}
    parent["c"] = {"state": "x"}
    a, b, c = parent["a"], parent["b"], parent["c"]
    parent.pop("a")
    assert _forwarded(parent, a, "y") == 0
    parent.popitem()
    assert _forwarded(parent, c, "y") == 0
    parent.clear()
    assert _forwarded(parent, b, "y") == 0


def _actions(tracked: TrackedDict | TrackedList) -> list[str]:
    return [e.extra["action"] for e in tracked.tracking_changes()]


def test_dict_auto_convert_construction_records_only_init() -> None:
    tracked = TrackedDict({"a": 1, "b": [1]}, tracking_auto_convert=True)

    assert _actions(tracked) == ["init"]
    child = tracked["b"]
    assert isinstance(child, TrackedList)
    assert _actions(child) == ["init"]
    assert child._tracking_uuid in tracked._tracking_child_tracked_items


def test_dict_construction_without_auto_convert_records_only_init() -> None:
    assert _actions(TrackedDict({"a": 1, "b": [1]})) == ["init"]


def test_dict_construction_with_record_init_false_records_nothing() -> None:
    assert TrackedDict({"a": 1}, tracking_record_init=False).tracking_changes() == []


def test_dict_nested_construction_still_forwards_later_mutations() -> None:
    tracked = TrackedDict({"b": [1, {"s": 1}]}, tracking_auto_convert=True)

    tracked["b"][1]["z"] = 2
    tracked["b"].append(5)

    entries = tracked.tracking_changes()[1:]
    assert [(e.extra["action"], e.extra["location"]) for e in entries] == [
        ("add", "b|1:z"),
        ("add", "b|2"),
    ]


def test_dict_assigning_non_empty_container_adds_one_parent_entry() -> None:
    tracked = TrackedDict(tracking_auto_convert=True)

    tracked["c"] = {"s": 1}

    assert _actions(tracked) == ["init", "add"]
    assert _actions(tracked["c"]) == ["init"]


def test_dict_child_under_locked_parent_is_locked() -> None:
    tracked = TrackedDict({"b": {"s": [1]}}, tracking_auto_convert=True)
    tracked.lock()

    assert tracked["b"]._tracking_locked
    assert tracked["b"]["s"]._tracking_locked


def test_dict_ior_records_one_update_and_returns_self() -> None:
    tracked = TrackedDict({"a": 1})
    same = tracked
    before = len(tracked.tracking_changes())

    tracked |= {"b": 2}

    assert tracked is same
    assert dict(tracked) == {"a": 1, "b": 2}
    assert len(tracked.tracking_changes()) == before + 1
    assert _latest_change(tracked).extra["action"] == "update"


def test_dict_ior_accepts_pairs_and_links_children() -> None:
    tracked = TrackedDict(tracking_auto_convert=True)

    tracked |= [("c", {"s": 1})]

    assert isinstance(tracked["c"], TrackedDict)
    assert _forwarded(tracked, tracked["c"], "b") == 1


def test_dict_ior_unlinks_replaced_child() -> None:
    tracked = TrackedDict({"c": {"s": 1}}, tracking_auto_convert=True)
    old = tracked["c"]

    tracked |= {"c": 5}

    assert _forwarded(tracked, old, "b") == 0


def test_dict_ior_locked_raises_without_mutation() -> None:
    tracked = TrackedDict({"a": 1})
    tracked.lock()
    before = len(tracked.tracking_changes())

    with pytest.raises(RuntimeError):
        tracked |= {"b": 2}

    assert dict(tracked) == {"a": 1}
    assert len(tracked.tracking_changes()) == before


def _duplicated() -> tuple[TrackedDict, TrackedDict]:
    parent = TrackedDict({"a": {"state": "x"}}, tracking_auto_convert=True)
    child = parent["a"]
    dict.__setitem__(parent, "b", child)
    return parent, child


@pytest.mark.parametrize("how", ["del", "pop", "setitem", "update"])
def test_dict_removing_one_duplicate_keeps_child_linked(how: str) -> None:
    """Removing one key of a duplicated child leaves the other key linked."""
    parent, child = _duplicated()
    if how == "del":
        del parent["a"]
    elif how == "pop":
        parent.pop("a")
    elif how == "setitem":
        parent["a"] = 1
    else:
        parent.update({"a": 1})
    assert parent._tracking_child_tracked_items[child._tracking_uuid]["location"] == "b"
    assert _forwarded(parent, child, "y") == 1
    assert _latest_change(parent).extra["location"].startswith("b")


def test_dict_popitem_keeps_duplicated_child_linked() -> None:
    parent, child = _duplicated()
    parent.popitem()
    assert parent._tracking_child_tracked_items[child._tracking_uuid]["location"] == "a"
    assert _forwarded(parent, child, "y") == 1


def test_dict_clear_unlinks_duplicated_child() -> None:
    parent, child = _duplicated()
    parent.clear()
    assert _forwarded(parent, child, "y") == 0


def test_tracked_dict_pop_missing_key_raises_without_change_entry() -> None:
    """pop(missing) raises KeyError like dict.pop and records nothing."""
    tracked = TrackedDict({"a": 1})
    before = len(tracked.tracking_changes())

    with pytest.raises(KeyError):
        tracked.pop("missing")

    assert len(tracked.tracking_changes()) == before
    assert dict(tracked) == {"a": 1}


def test_tracked_dict_pop_missing_key_with_default_returns_default() -> None:
    """pop(missing, default) returns the default, including an explicit None."""
    tracked = TrackedDict({"a": 1})

    assert tracked.pop("missing", "fallback") == "fallback"
    assert tracked.pop("missing", None) is None
    assert dict(tracked) == {"a": 1}


def test_tracked_dict_pop_present_key_with_default_removes_and_logs() -> None:
    """pop(present, default) removes the key and logs the removal."""
    tracked = TrackedDict({"a": 1})

    assert tracked.pop("a", 99) == 1

    change = _latest_change(tracked)
    assert change.extra["action"] == "update"
    assert change.extra["location"] == "a"
    assert change.extra["removed_items"] == "[1]"
    assert "a" not in tracked


class _UserDict(dict[str, int]):
    """User dict subclass."""


class _UserList(list[int]):
    """User list subclass."""


def _subclass_values() -> list[Any]:
    return [
        defaultdict(list),
        OrderedDict(a=1),
        Counter("aab"),
        _UserDict(a=1),
        _UserList([1]),
    ]


def test_auto_convert_defaultdict_missing_key_repro() -> None:
    """The #60 repro: a defaultdict value keeps its factory."""
    d = TrackedDict({"x": defaultdict(list)}, tracking_auto_convert=True)
    d["x"]["missing"].append(1)
    assert d["x"] == {"missing": [1]}
    assert type(d["x"]) is defaultdict


@pytest.mark.parametrize("value", _subclass_values())
def test_auto_convert_keeps_subclass_in_dict(value: object) -> None:
    tracked = TrackedDict({"k": value}, tracking_auto_convert=True)
    assert tracked["k"] is value
    tracked["j"] = value
    assert tracked["j"] is value


@pytest.mark.parametrize("value", _subclass_values())
def test_auto_convert_keeps_subclass_in_list(value: object) -> None:
    tracked = TrackedList([value], tracking_auto_convert=True)
    tracked.append(value)
    assert tracked[0] is value
    assert tracked[1] is value


@pytest.mark.parametrize("value", _subclass_values())
def test_auto_convert_keeps_subclass_in_attr(value: object) -> None:
    class Holder(TrackedAttr):
        def __init__(self) -> None:
            super().__init__(tracking_auto_convert=True)
            self.item: Any = None
            self.tracking_add_attribute_to_monitor("item")

    holder = Holder()
    holder.item = value
    assert holder.item is value


def test_auto_convert_still_converts_plain_dict_and_list() -> None:
    tracked = TrackedDict({"d": {"n": {"m": 1}}, "l": [1, {"a": 1}]}, tracking_auto_convert=True)
    assert type(tracked["d"]) is TrackedDict
    assert type(tracked["d"]["n"]) is TrackedDict
    assert type(tracked["l"]) is TrackedList
    assert type(tracked["l"][1]) is TrackedDict
    lst = TrackedList([{"a": 1}, [1]], tracking_auto_convert=True)
    assert type(lst[0]) is TrackedDict
    assert type(lst[1]) is TrackedList


def test_auto_convert_keeps_tracked_containers_unwrapped() -> None:
    child = TrackedDict({"a": 1})
    tracked = TrackedDict({"c": child}, tracking_auto_convert=True)
    assert tracked["c"] is child


def test_replacing_subclass_value_is_recorded() -> None:
    tracked = TrackedDict({"k": defaultdict(list)}, tracking_auto_convert=True)
    before = len(tracked.tracking_changes())
    tracked["k"] = OrderedDict(a=1)
    assert len(tracked.tracking_changes()) == before + 1
    assert type(tracked["k"]) is OrderedDict


def test_tracked_dict_shared_child_relocates_to_first_remaining_key() -> None:
    child = TrackedDict({"s": 1})
    tracked = TrackedDict({"a": child, "b": child, "c": child})

    tracked["a"] = 5

    assert tracked._tracking_child_tracked_items[child._tracking_uuid]["location"] == "b"
    child["s"] = 2
    assert _latest_change(tracked).extra["location"] == "b:s"


def test_tracked_dict_pop_unhashable_on_empty_dict_matches_dict() -> None:
    assert TrackedDict().pop([1], 7) == 7
    with pytest.raises(KeyError):
        TrackedDict().pop([1])
    with pytest.raises(TypeError):
        TrackedDict({"a": 1}).pop([1], 7)


def test_tracked_dict_update_two_positionals_message_matches_dict() -> None:
    with pytest.raises(TypeError) as expected:
        {}.update({}, {})  # type: ignore[call-overload]
    tracked = TrackedDict()
    before = len(tracked.tracking_changes())
    with pytest.raises(TypeError) as actual:
        tracked.update({}, {})
    assert str(actual.value) == str(expected.value)
    assert len(tracked.tracking_changes()) == before
