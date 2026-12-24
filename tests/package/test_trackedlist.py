"""Tests for `TrackedList` steady-state behavior."""

from __future__ import annotations

import ast
import operator
from collections.abc import Iterable

import pytest

from pydatatracker import TrackedDict, TrackedList
from pydatatracker.utils.changelog import ChangeLogEntry


def _latest_change(tracked: TrackedList) -> ChangeLogEntry:
    return tracked.tracking_changes()[-1]


def test_tracked_list_append_records_index() -> None:
    """Appending should log the index where the new item landed."""
    tracked = TrackedList([1, 2])

    tracked.append(3)

    change = _latest_change(tracked)
    assert change.extra["action"] == "add"
    assert change.extra["location"] == 2
    assert "3" in change.extra["value"]


def test_tracked_list_pop_stores_passed_and_actual_index() -> None:
    """Popping should retain both logical and actual index information."""
    tracked = TrackedList(["a", "b"])

    removed = tracked.pop(-1)

    change = _latest_change(tracked)
    assert removed == "b"
    assert change.extra["action"] == "remove"
    assert change.extra["location"] == 1  # actual index after normalization
    assert change.extra["passed_index"] == "-1"
    assert "b" in change.extra["removed_items"]


def test_tracked_list_extend_logs_location_range() -> None:
    """Extending logs comma-separated locations for appended items."""
    tracked = TrackedList([1, 2])

    tracked.extend([3, 4])

    change = _latest_change(tracked)
    assert change.extra["action"] == "add"
    assert change.extra["location"] == "2,3"
    assert "[3, 4]" in change.extra["value"]


def test_tracked_list_extend_generator_logs_stored_values() -> None:
    """Extending from a generator logs the stored values, not the exhausted generator."""
    tracked = TrackedList([9])

    tracked.extend(i for i in range(3))

    change = _latest_change(tracked)
    assert list(tracked) == [9, 0, 1, 2]
    assert change.extra["location"] == "1,2,3"
    assert "[0, 1, 2]" in str(change.extra["value"])


def test_tracked_list_extend_logs_converted_values() -> None:
    """With auto-convert on, the logged values are the converted stored items."""
    tracked = TrackedList(tracking_auto_convert=True)

    tracked.extend(x for x in [{"a": 1}])

    change = _latest_change(tracked)
    assert isinstance(tracked[0], TrackedDict)
    assert change.extra["value"] == "[{'a': 1}]"


def test_locked_tracked_list_extend_generator_raises_without_mutation() -> None:
    """A locked list rejects a generator extend and stays unchanged."""
    tracked = TrackedList([1])
    tracked.tracking_lock()

    with pytest.raises(RuntimeError):
        tracked.extend(i for i in range(2))

    assert list(tracked) == [1]


def test_tracked_list_remove_reports_removed_items() -> None:
    """Removing an item should capture location and removed payload."""
    tracked = TrackedList(["a", "b", "c"])

    tracked.remove("b")

    change = _latest_change(tracked)
    assert change.extra["action"] == "remove"
    assert change.extra["location"] == 1
    assert "['b']" in change.extra["removed_items"]


def test_tracked_list_clear_records_all_removed_items() -> None:
    """Clearing the list records all removed values."""
    tracked = TrackedList([1, 2])

    tracked.clear()

    change = _latest_change(tracked)
    assert change.extra["action"] == "remove"
    assert "[1, 2]" in change.extra["removed_items"]


def test_tracked_list_snapshot_opt_in_records_repr() -> None:
    """`tracking_capture_snapshots` controls repr logging for lists."""
    tracked = TrackedList(tracking_capture_snapshots=True)
    tracked.append(1)
    change = tracked.tracking_changes()[-1]
    assert change.extra["data_pre_change"] == "[]"
    assert change.extra["data_post_change"] == "[1]"

    plain = TrackedList()
    plain.append(1)
    plain_change = plain.tracking_changes()[-1]
    assert "data_pre_change" not in plain_change.extra
    assert "data_post_change" not in plain_change.extra


def test_tracked_list_record_init_false_has_no_entries() -> None:
    assert TrackedList(tracking_record_init=False).tracking_changes() == []


def test_tracked_list_default_records_init() -> None:
    changes = TrackedList().tracking_changes()
    assert [c.extra["action"] for c in changes] == ["init"]


def _forwarded(parent: TrackedList, child: TrackedList | TrackedDict, value: int) -> int:
    before = len(parent.tracking_changes())
    child.append(value) if isinstance(child, TrackedList) else child.update(k=value)
    return len(parent.tracking_changes()) - before


def test_tracked_list_empty_parent_links_children() -> None:
    """append, insert and extend on an empty parent link the child."""
    appended = TrackedList(tracking_auto_convert=True)
    appended.append([1])
    assert _forwarded(appended, appended[0], 2) == 1

    inserted = TrackedList(tracking_auto_convert=True)
    inserted.insert(0, [1])
    assert _forwarded(inserted, inserted[0], 2) == 1

    extended = TrackedList(tracking_auto_convert=True)
    extended.extend([[1]])
    assert _forwarded(extended, extended[0], 2) == 1


def test_tracked_list_setitem_unlinks_old_child_including_empty() -> None:
    """Overwriting a child, even an empty one, unlinks it."""
    parent = TrackedList(tracking_auto_convert=True)
    parent.append([1])
    parent.append([])
    full, empty = parent[0], parent[1]
    parent[0] = 5
    parent[1] = 5
    assert _forwarded(parent, full, 2) == 0
    assert _forwarded(parent, empty, 2) == 0


def test_tracked_list_remove_unlinks_stored_child() -> None:
    """remove unlinks the stored child at index 0 and when found by equality."""
    parent = TrackedList(tracking_auto_convert=True)
    parent.append([1])
    parent.append([2])
    first, second = parent[0], parent[1]
    parent.remove(first)
    assert _forwarded(parent, first, 9) == 0
    parent.remove([2])
    assert _forwarded(parent, second, 9) == 0


def test_tracked_list_reassigning_same_child_keeps_link() -> None:
    """l[i] = l[i] leaves the child linked."""
    parent = TrackedList(tracking_auto_convert=True)
    parent.append(1)
    parent.append([1])
    child = parent[1]
    parent[1] = parent[1]
    assert _forwarded(parent, child, 2) == 1


def test_list_auto_convert_construction_records_only_init() -> None:
    tracked = TrackedList([1, {"s": 1}], tracking_auto_convert=True)

    assert [e.extra["action"] for e in tracked.tracking_changes()] == ["init"]
    child = tracked[1]
    assert isinstance(child, TrackedDict)
    assert [e.extra["action"] for e in child.tracking_changes()] == ["init"]
    assert child._tracking_uuid in tracked._tracking_child_tracked_items


def test_list_nested_construction_still_forwards_later_mutations() -> None:
    tracked = TrackedList([[1], {"s": 1}], tracking_auto_convert=True)

    tracked[1]["z"] = 2

    entries = tracked.tracking_changes()[1:]
    assert [(e.extra["action"], e.extra["location"]) for e in entries] == [("add", "1:z")]


def test_list_assigning_non_empty_container_adds_one_parent_entry() -> None:
    tracked = TrackedList([0], tracking_auto_convert=True)

    tracked[0] = {"s": 1}

    assert [e.extra["action"] for e in tracked.tracking_changes()] == ["init", "update"]
    assert [e.extra["action"] for e in tracked[0].tracking_changes()] == ["init"]


def _count(tracked: TrackedList | TrackedDict) -> int:
    return len(tracked.tracking_changes())


@pytest.mark.parametrize(
    ("initial", "added", "expected"),
    [
        ([1, 2, 3], [4], "3"),
        ([1, 2, 3], [4, 5, 6], "3,4,5"),
        ([], [7], "0"),
    ],
)
def test_tracked_list_extend_location_matches_new_indexes(
    initial: list[int], added: list[int], expected: str
) -> None:
    tracked = TrackedList(initial)

    tracked.extend(added)

    assert _latest_change(tracked).extra["location"] == expected


def test_iadd_single_item_records_its_index() -> None:
    tracked = TrackedList([1, 2, 3])

    tracked += [4]

    assert _latest_change(tracked).extra["location"] == "3"


def test_iadd_records_one_extend_and_returns_self() -> None:
    tracked = TrackedList([1, 2])
    same = tracked
    before = _count(tracked)

    tracked += [3, 4]

    assert tracked is same
    assert list(tracked) == [1, 2, 3, 4]
    assert _count(tracked) == before + 1
    change = _latest_change(tracked)
    assert change.extra["action"] == "add"
    assert change.extra["location"] == "2,3"


def test_iadd_self_and_generator_are_safe() -> None:
    tracked = TrackedList([1, 2])
    tracked += tracked
    assert list(tracked) == [1, 2, 1, 2]
    tracked += (i for i in (7, 8))
    assert list(tracked) == [1, 2, 1, 2, 7, 8]


def test_iadd_converts_and_links_children() -> None:
    tracked = TrackedList(tracking_auto_convert=True)

    tracked += [{"s": 1}]

    assert isinstance(tracked[0], TrackedDict)
    assert _forwarded(tracked, tracked[0], 2) == 1


def test_imul_records_add_with_new_indexes() -> None:
    tracked = TrackedList([2, 3])
    same = tracked
    before = _count(tracked)

    tracked *= 2

    assert tracked is same
    assert list(tracked) == [2, 3, 2, 3]
    assert _count(tracked) == before + 1
    change = _latest_change(tracked)
    assert change.extra["action"] == "add"
    assert change.extra["location"] == "2,3"


def test_imul_non_positive_empties_and_unlinks() -> None:
    for factor in (0, -1):
        tracked = TrackedList([[1]], tracking_auto_convert=True)
        child = tracked[0]

        tracked *= factor

        assert list(tracked) == []
        assert _latest_change(tracked).extra["action"] == "remove"
        assert _forwarded(tracked, child, 2) == 0


def test_imul_bad_operand_does_not_mutate() -> None:
    tracked = TrackedList([1])
    before = _count(tracked)

    with pytest.raises(TypeError):
        tracked *= "x"

    assert list(tracked) == [1]
    assert _count(tracked) == before


def test_imul_with_child_keeps_single_child_entry() -> None:
    tracked = TrackedList([[1]], tracking_auto_convert=True)
    child = tracked[0]

    tracked *= 2

    assert len(tracked) == 2
    assert _forwarded(tracked, child, 2) == 1


def test_locked_inplace_and_slice_ops_raise_without_mutation() -> None:
    tracked = TrackedList([1, 2, 3])
    tracked.tracking_lock()
    before = _count(tracked)

    with pytest.raises(RuntimeError):
        tracked += [4]
    with pytest.raises(RuntimeError):
        tracked *= 2
    with pytest.raises(RuntimeError):
        tracked[0:2] = [9]
    with pytest.raises(RuntimeError):
        del tracked[0:2]

    assert list(tracked) == [1, 2, 3]
    assert _count(tracked) == before


def test_slice_set_records_update_with_repr_location() -> None:
    tracked = TrackedList([1, 2, 3])
    before = _count(tracked)

    tracked[0:2] = [9, 9]

    assert list(tracked) == [9, 9, 3]
    assert _count(tracked) == before + 1
    change = _latest_change(tracked)
    assert change.extra["action"] == "update"
    assert change.extra["location"] == "slice(0, 2, None)"


@pytest.mark.parametrize(
    ("sl", "values"),
    [
        (slice(0, 2), [7, 8, 9]),
        (slice(1, 3), [5]),
        (slice(1, 1), [5, 6]),
        (slice(None, None, 2), [0, 0, 0]),
        (slice(None, None, -1), [4, 3, 2, 1, 0]),
        (slice(-2, None), []),
        (slice(10, 20), [1]),
    ],
)
def test_slice_set_matches_plain_list(sl: slice, values: list[int]) -> None:
    plain = [0, 1, 2, 3, 4]
    tracked = TrackedList(plain)

    plain[sl] = values
    tracked[sl] = values

    assert list(tracked) == plain


def test_extended_slice_wrong_size_raises_without_side_effects() -> None:
    tracked = TrackedList([1, 2, 3, 4], tracking_auto_convert=True)
    before = _count(tracked)

    with pytest.raises(ValueError, match="extended slice"):
        tracked[::2] = [{"a": 1}]

    assert list(tracked) == [1, 2, 3, 4]
    assert _count(tracked) == before


def test_slice_set_converts_links_and_unlinks() -> None:
    tracked = TrackedList([[1], [2]], tracking_auto_convert=True)
    old, kept = tracked[0], tracked[1]

    tracked[0:2] = [{"n": 1}, kept]

    assert isinstance(tracked[0], TrackedDict)
    assert _forwarded(tracked, tracked[0], 5) == 1
    assert _forwarded(tracked, kept, 5) == 1
    assert _forwarded(tracked, old, 5) == 0


def test_slice_delete_matches_plain_list_and_unlinks() -> None:
    plain = [0, 1, 2, 3, 4]
    tracked = TrackedList(plain)
    del plain[0:2]
    del tracked[0:2]
    assert list(tracked) == plain
    assert "removed_items" in _latest_change(tracked).extra

    plain = [0, 1, 2, 3, 4]
    tracked = TrackedList(plain)
    del plain[::2]
    del tracked[::2]
    assert list(tracked) == plain
    assert _latest_change(tracked).extra["location"] == "slice(None, None, 2)"

    nested = TrackedList([[1], [2]], tracking_auto_convert=True)
    child = nested[0]
    del nested[0:1]
    assert _latest_change(nested).extra["action"] == "remove"
    assert _forwarded(nested, child, 3) == 0


def test_non_int_non_slice_index_raises_type_error() -> None:
    tracked = TrackedList([1])
    with pytest.raises(TypeError):
        tracked["a"] = 1
    with pytest.raises(TypeError):
        del tracked["a"]


def test_slice_location_under_dict_parent() -> None:
    parent = TrackedDict({"b": [1, 2]}, tracking_auto_convert=True)

    parent["b"][0:1] = [9]

    assert parent.tracking_changes()[-1].extra["location"] == "b|slice(0, 1, None)"


def _two_children() -> TrackedList:
    return TrackedList([{"a": 1}, {"b": 2}], tracking_auto_convert=True)


def _assert_child_location(tracked: TrackedList, index: int, key: str, value: int = 99) -> None:
    tracked[index][key] = value
    change = _latest_change(tracked)
    assert change.extra["action"] == "update"
    assert change.extra["location"] == f"{index}:{key}"


def test_insert_shifts_child_locations() -> None:
    tracked = _two_children()
    tracked.insert(0, 5)
    _assert_child_location(tracked, 2, "b")
    _assert_child_location(tracked, 1, "a")


def test_insert_negative_index_shifts_child_locations() -> None:
    tracked = _two_children()
    tracked.insert(-1, 5)
    _assert_child_location(tracked, 2, "b")
    _assert_child_location(tracked, 0, "a")


def test_pop_shifts_child_locations() -> None:
    tracked = TrackedList([1, {"a": 1}, {"b": 2}], tracking_auto_convert=True)
    tracked.pop(0)
    _assert_child_location(tracked, 0, "a")
    _assert_child_location(tracked, 1, "b")


def test_remove_shifts_child_locations() -> None:
    tracked = TrackedList([1, {"a": 1}, {"b": 2}], tracking_auto_convert=True)
    tracked.remove(1)
    _assert_child_location(tracked, 0, "a")
    _assert_child_location(tracked, 1, "b")


def test_del_int_shifts_child_locations() -> None:
    tracked = TrackedList([1, {"a": 1}, {"b": 2}], tracking_auto_convert=True)
    del tracked[0]
    _assert_child_location(tracked, 0, "a")
    _assert_child_location(tracked, 1, "b")


def test_del_slice_shifts_child_locations() -> None:
    tracked = TrackedList([1, 2, {"a": 1}, {"b": 2}], tracking_auto_convert=True)
    removed = tracked[0]
    del tracked[0:2]
    _assert_child_location(tracked, 0, "a")
    _assert_child_location(tracked, 1, "b")
    assert removed == 1


def test_slice_assignment_changing_length_shifts_child_locations() -> None:
    tracked = TrackedList([1, 2, {"a": 1}, {"b": 2}], tracking_auto_convert=True)
    tracked[0:2] = [7, 8, 9, 10, 11]
    _assert_child_location(tracked, 5, "a")
    _assert_child_location(tracked, 6, "b")
    tracked[0:5] = [0]
    _assert_child_location(tracked, 1, "a", 100)  # 99 again would be no change
    _assert_child_location(tracked, 2, "b", 100)


def test_reindex_does_not_resurrect_removed_child() -> None:
    tracked = _two_children()
    removed = tracked.pop(0)
    assert removed._tracking_uuid not in tracked._tracking_child_tracked_items
    assert len(tracked._tracking_child_tracked_items) == 1


def _stored_location(tracked: TrackedList, child: TrackedDict) -> object:
    """Return where the list says ``child`` sits, as forwarding would report it."""
    entry = tracked._tracking_child_tracked_items[child._tracking_uuid]
    return tracked._tracking_child_location(entry)


def _child_locations(tracked: TrackedList) -> list[object]:
    """Return each child's location in list order, matched by identity."""
    return [_stored_location(tracked, child) for child in tracked]


def test_tracked_list_sort_with_tracked_children_updates_locations() -> None:
    """Sorting a list of tracked children must not raise and must refresh locations."""
    tracked = TrackedList([{"k": 2}, {"k": 1}], tracking_auto_convert=True)
    before = len(tracked.tracking_changes())

    tracked.sort(key=lambda child: child["k"])

    assert [child["k"] for child in tracked] == [1, 2]
    changes = tracked.tracking_changes()
    assert len(changes) == before + 1
    assert changes[-1].extra["action"] == "reorder"
    assert _child_locations(tracked) == [0, 1]


def test_tracked_list_reverse_with_tracked_children_updates_locations() -> None:
    """Reversing must refresh locations by identity, even for equal children."""
    tracked = TrackedList([{"a": 1}, {"a": 1}, {"a": 2}], tracking_auto_convert=True)
    first, second, third = tracked[0], tracked[1], tracked[2]
    before = len(tracked.tracking_changes())

    tracked.reverse()

    assert tracked[0] is third
    assert tracked[1] is second
    assert tracked[2] is first
    changes = tracked.tracking_changes()
    assert len(changes) == before + 1
    assert changes[-1].extra["action"] == "reorder"
    assert _child_locations(tracked) == [0, 1, 2]
    assert _stored_location(tracked, first) == 2
    assert _stored_location(tracked, second) == 1


def test_tracked_list_child_change_after_reverse_reports_new_location() -> None:
    """A later child change should log the child's post-reverse location."""
    tracked = TrackedList([{"a": 1}, {"a": 2}], tracking_auto_convert=True)
    first = tracked[0]

    tracked.reverse()
    first["a"] = 9

    assert _latest_change(tracked).extra["location"] == "1:a"


def _duplicated() -> tuple[TrackedList, TrackedDict]:
    parent = TrackedList([{"state": 0}], tracking_auto_convert=True)
    child = parent[0]
    parent.extend(["x", child])
    return parent, child


def _remove_first_copy(parent: TrackedList, how: str) -> None:
    if how == "pop":
        parent.pop(0)
    elif how == "remove":
        parent.remove(parent[0])
    elif how == "del_int":
        del parent[0]
    elif how == "del_slice":
        del parent[0:1]
    elif how == "slice_set":
        parent[0:1] = ["y"]
    else:
        parent[0] = "y"


@pytest.mark.parametrize("how", ["pop", "remove", "del_int", "del_slice", "slice_set", "set_int"])
def test_removing_one_duplicate_keeps_child_linked(how: str) -> None:
    """Removing one copy of a duplicated child leaves the other copy linked."""
    parent, child = _duplicated()
    _remove_first_copy(parent, how)
    expected = 2 if how in ("set_int", "slice_set") else 1
    assert _stored_location(parent, child) == expected
    assert _forwarded(parent, child, 5) == 1
    assert _latest_change(parent).extra["location"].startswith(str(expected))


def test_extend_with_own_child_then_pop_keeps_link() -> None:
    """The issue's repro: extend([tl[0]]) then pop(0)."""
    parent = TrackedList([{"state": 0}], tracking_auto_convert=True)
    child = parent[0]
    parent.extend([parent[0]])
    parent.pop(0)
    assert _forwarded(parent, child, 5) == 1
    _assert_child_location(parent, 0, "state")


def test_imul_then_pop_keeps_child_linked() -> None:
    parent = TrackedList([{"state": 0}], tracking_auto_convert=True)
    child = parent[0]
    parent *= 2
    parent.pop(0)
    assert _forwarded(parent, child, 5) == 1


def test_removing_both_duplicates_unlinks_after_second() -> None:
    parent, child = _duplicated()
    parent.pop(0)
    assert _forwarded(parent, child, 5) == 1
    parent.pop(1)
    assert _forwarded(parent, child, 6) == 0


def test_clear_and_imul_zero_unlink_duplicated_child() -> None:
    cleared, child = _duplicated()
    cleared.clear()
    assert _forwarded(cleared, child, 5) == 0

    multiplied, other = _duplicated()
    multiplied *= 0
    assert _forwarded(multiplied, other, 5) == 0


@pytest.mark.parametrize("index", [5, -5])
def test_tracked_list_setitem_out_of_range_leaves_no_child(index: int) -> None:
    """An out-of-range int assignment raises before converting or linking."""
    tracked = TrackedList([1], tracking_auto_convert=True)
    children_before = dict(tracked._tracking_child_tracked_items)
    changes_before = len(tracked.tracking_changes())

    with pytest.raises(IndexError, match="list assignment index out of range"):
        tracked[index] = {"x": 1}

    assert list(tracked) == [1]
    assert tracked._tracking_child_tracked_items == children_before
    assert len(tracked.tracking_changes()) == changes_before


def test_tracked_list_setitem_over_none_still_works() -> None:
    """Assigning over an existing None value is an in-range update."""
    tracked = TrackedList([None], tracking_auto_convert=True)

    tracked[0] = {"x": 1}

    assert isinstance(tracked[0], TrackedDict)
    assert len(tracked._tracking_child_tracked_items) == 1


def test_tracked_list_front_mutations_do_not_scan_without_children(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A list with no linked children does not search its items for locations."""
    tracked = TrackedList([1, 2, 3])
    calls: list[int] = []
    real = operator.indexOf

    def spy(items: Iterable[object], value: object) -> int:
        calls.append(1)
        return real(items, value)

    monkeypatch.setattr(operator, "indexOf", spy)

    tracked.insert(0, 0)
    tracked.pop(0)

    assert calls == []
    assert list(tracked) == [1, 2, 3]


def test_tracked_list_insert_front_moves_child_locations() -> None:
    """Linked children report their shifted index after insert(0)."""
    tracked = TrackedList([{"a": 1}, {"b": 2}], tracking_auto_convert=True)

    tracked.insert(0, 5)

    children = [item for item in tracked if isinstance(item, TrackedDict)]
    assert [_stored_location(tracked, child) for child in children] == [1, 2]


def _stored_locations(tracked: TrackedList) -> list[object]:
    return sorted(c["location"] for c in tracked._tracking_child_tracked_items.values())


def test_setitem_negative_index_stores_non_negative_child_location() -> None:
    """l[-1] = {...} links the child at its real index and forwards that location."""
    tracked = TrackedList([{"a": 1}, {"b": 2}, {"c": 3}], tracking_auto_convert=True)

    tracked[-1] = {"z": 1}
    assert _latest_change(tracked).extra["location"] == 2
    assert 2 in _stored_locations(tracked)
    assert -1 not in _stored_locations(tracked)

    tracked[2]["z"] = 2
    assert _latest_change(tracked).extra["location"] == "2:z"


def test_setitem_negative_index_issue_repro() -> None:
    """The issue's repro: a two-item list assigned at -1 forwards '1:z'."""
    tracked = TrackedList([{"a": 1}, {"b": 2}], tracking_auto_convert=True)

    tracked[-1] = {"z": 1}
    tracked[1]["z"] = 2

    assert _latest_change(tracked).extra["location"] == "1:z"
    assert list(tracked)[1] == {"z": 2}


def test_delitem_negative_index_logs_non_negative_location() -> None:
    tracked = TrackedList([1, 2, 3])

    del tracked[-2]

    assert list(tracked) == [1, 3]
    assert _latest_change(tracked).extra["location"] == 1


def test_pop_negative_index_logs_actual_location() -> None:
    tracked = TrackedList(["a", "b", "c"])

    assert tracked.pop(-2) == "b"

    change = _latest_change(tracked)
    assert change.extra["location"] == 1
    assert change.extra["passed_index"] == "-2"


def test_pop_negative_index_reaching_front_logs_zero() -> None:
    tracked = TrackedList(["a", "b", "c"])

    assert tracked.pop(-3) == "a"

    assert _latest_change(tracked).extra["location"] == 0


def test_pop_default_and_last_unchanged() -> None:
    tracked = TrackedList(["a", "b", "c"])

    assert tracked.pop() == "c"
    assert _latest_change(tracked).extra["location"] == 2
    assert tracked.pop(-1) == "b"
    change = _latest_change(tracked)
    assert change.extra["location"] == 1
    assert change.extra["passed_index"] == "-1"


@pytest.mark.parametrize(
    ("index", "expected_location", "expected"),
    [
        (-1, 2, [1, 2, 9, 3]),
        (-100, 0, [9, 1, 2, 3]),
        (99, 3, [1, 2, 3, 9]),
        (3, 3, [1, 2, 3, 9]),
        (0, 0, [9, 1, 2, 3]),
    ],
)
def test_insert_logs_clamped_location(
    index: int, expected_location: int, expected: list[int]
) -> None:
    tracked = TrackedList([1, 2, 3])
    reference = [1, 2, 3]

    tracked.insert(index, 9)
    reference.insert(index, 9)

    assert list(tracked) == reference == expected
    assert _latest_change(tracked).extra["location"] == expected_location
    assert tracked[expected_location] == 9


@pytest.mark.parametrize(("index", "expected_location"), [(-1, 1), (-100, 0), (99, 2)])
def test_insert_child_location_matches_resulting_index(index: int, expected_location: int) -> None:
    tracked = TrackedList([1, 2], tracking_auto_convert=True)

    tracked.insert(index, {"k": 1})

    assert _stored_locations(tracked) == [expected_location]
    tracked[expected_location]["k"] = 2
    assert _latest_change(tracked).extra["location"] == f"{expected_location}:k"


@pytest.mark.parametrize("index", [-4, 3, 99, -100])
def test_negative_and_large_index_out_of_range_still_raises(index: int) -> None:
    tracked = TrackedList([1, 2, 3])

    with pytest.raises(IndexError):
        tracked[index] = 0
    with pytest.raises(IndexError):
        del tracked[index]
    with pytest.raises(IndexError):
        tracked.pop(index)
    assert list(tracked) == [1, 2, 3]


def test_tracked_list_copy_records_no_change() -> None:
    """`copy()` is a read: it adds no change entry."""
    tracked = TrackedList([1, 2])
    before = len(tracked.tracking_changes())

    assert tracked.copy() == [1, 2]

    assert len(tracked.tracking_changes()) == before


def test_tracked_list_copy_works_when_locked() -> None:
    """`copy()` does not raise on a locked list."""
    tracked = TrackedList([1, 2])
    tracked.tracking_lock()
    before = len(tracked.tracking_changes())

    assert tracked.copy() == [1, 2]
    assert tracked.copy(untracked=False) == [1, 2]

    assert len(tracked.tracking_changes()) == before


def test_tracked_list_copy_is_deep_and_plain() -> None:
    """The default copy converts nested tracked values to plain containers."""
    tracked = TrackedList([{"a": [1]}], tracking_auto_convert=True)

    clone = tracked.copy()
    shallow = tracked.copy(untracked=False)

    assert type(clone) is list
    assert type(clone[0]) is dict
    assert type(clone[0]["a"]) is list
    assert type(shallow) is list
    assert shallow[0] is tracked[0]


def _perm(tracked: TrackedList) -> tuple[list[int], object]:
    """Return the latest entry's permutation (stored as its repr) and location."""
    extra = _latest_change(tracked).extra
    return ast.literal_eval(extra["value"]), extra["location"]


def test_tracked_list_sort_records_permutation() -> None:
    """A sort records the old indexes in their new order."""
    tracked = TrackedList(["c", "a", "b"])
    tracked.sort()
    assert list(tracked) == ["a", "b", "c"]
    assert _perm(tracked) == ([1, 2, 0], "0,1,2")
    assert _latest_change(tracked).extra["action"] == "reorder"


def test_tracked_list_sort_reverse_and_key_record_permutation() -> None:
    """reverse=True and key= both record a permutation."""
    tracked = TrackedList([2, 3, 1])
    tracked.sort(reverse=True)
    assert list(tracked) == [3, 2, 1]
    assert _perm(tracked) == ([1, 0, 2], "0,1,2")

    keyed = TrackedList(["bb", "a", "ccc"])
    keyed.sort(key=len)
    assert list(keyed) == ["a", "bb", "ccc"]
    assert _perm(keyed) == ([1, 0, 2], "0,1,2")


def test_tracked_list_reverse_records_permutation() -> None:
    """Reverse records the reversed index order."""
    tracked = TrackedList([1, 2, 3])
    tracked.reverse()
    assert list(tracked) == [3, 2, 1]
    assert _perm(tracked) == ([2, 1, 0], "0,1,2")


def test_tracked_list_sort_equal_items_are_stable() -> None:
    """Equal keys keep their original relative order, also with reverse=True."""
    tracked = TrackedList(["b1", "a1", "b2", "a2"])
    tracked.sort(key=lambda s: s[0])
    assert list(tracked) == ["a1", "a2", "b1", "b2"]
    assert _perm(tracked)[0] == [1, 3, 0, 2]

    rev = TrackedList(["b1", "a1", "b2", "a2"])
    rev.sort(key=lambda s: s[0], reverse=True)
    assert list(rev) == ["b1", "b2", "a1", "a2"]
    assert _perm(rev)[0] == [0, 2, 1, 3]


def test_tracked_list_noop_sort_and_reverse_record_nothing() -> None:
    """A sort or reverse that changes nothing records no entry."""
    tracked = TrackedList([1, 2, 3])
    before = len(tracked.tracking_changes())
    tracked.sort()
    same = TrackedList([5, 5])
    n = len(same.tracking_changes())
    same.reverse()
    assert len(tracked.tracking_changes()) == before
    assert len(same.tracking_changes()) == n


def test_tracked_list_sort_key_error_leaves_list_unchanged() -> None:
    """An exception from the key leaves the list and history untouched."""
    tracked = TrackedList([3, 1, 2])
    before = len(tracked.tracking_changes())

    def boom(_: int) -> int:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        tracked.sort(key=boom)
    assert list(tracked) == [3, 1, 2]
    assert len(tracked.tracking_changes()) == before


def test_tracked_list_shared_child_relocates_to_first_remaining_index() -> None:
    child = TrackedDict({"s": 1})
    tracked = TrackedList([child, child, child])

    tracked[0] = 5

    assert _stored_location(tracked, child) == 1
    child["s"] = 2
    assert _latest_change(tracked).extra["location"] == "1:s"


def test_tracked_list_slice_assignment_records_new_values() -> None:
    tracked = TrackedList([1, 2, 3])

    tracked[0:2] = [7, 8, 9]

    assert _latest_change(tracked).extra == {
        "removed_items": "[1, 2]",
        "action": "update",
        "old_value": "[1, 2]",
        "value": "[7, 8, 9]",
        "location": "slice(0, 2, None)",
        "method": "__setitem__",
        "locked": "False",
        "type": "TrackedList",
    }


def test_tracked_list_sort_key_and_reverse_are_keyword_only() -> None:
    tracked = TrackedList([3, 1, 2])
    with pytest.raises(TypeError):
        tracked.sort(len)
    with pytest.raises(TypeError):
        tracked.sort(None, True)
    assert list(tracked) == [3, 1, 2]


def test_tracked_list_sort_failed_comparison_leaves_list_unchanged() -> None:
    """The builtin may leave the list partly sorted; the tracked list stays as it was."""
    tracked = TrackedList([3, "a", 1])
    before = len(tracked.tracking_changes())
    with pytest.raises(TypeError):
        tracked.sort()
    assert list(tracked) == [3, "a", 1]
    assert len(tracked.tracking_changes()) == before


def test_tracked_list_imul_non_int_message_matches_list() -> None:
    plain = [1]
    tracked = TrackedList([1])
    with pytest.raises(TypeError) as expected:
        plain *= 1.5  # type: ignore[arg-type]
    with pytest.raises(TypeError) as actual:
        tracked *= 1.5
    assert str(actual.value) == str(expected.value)
    assert list(tracked) == [1]
