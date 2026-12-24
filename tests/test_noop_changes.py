"""No-op operations on tracked containers record no change entry (#62)."""

from __future__ import annotations

from pydatatracker import TrackedDict, TrackedList


def _count(c: TrackedDict | TrackedList, op: str, *args: object) -> int:
    n = len(c.tracking_changes())
    getattr(c, op)(*args)
    return len(c.tracking_changes()) - n


def test_issue_repro_records_one_entry() -> None:
    d = TrackedDict({"a": 1})
    n = len(d.tracking_changes())
    d.pop("zz", 5)
    d.setdefault("a", 2)
    d.clear()
    d.clear()
    assert len(d.tracking_changes()) - n == 1


def test_dict_noops_record_nothing() -> None:
    d = TrackedDict({"a": 1})
    assert _count(d, "pop", "zz", 5) == 0
    assert _count(d, "setdefault", "a", 2) == 0
    assert d["a"] == 1
    assert _count(TrackedDict(), "clear") == 0


def test_dict_changes_still_record() -> None:
    d = TrackedDict({"a": 1, "b": 2})
    assert _count(d, "pop", "a") == 1
    assert _count(d, "setdefault", "c", 3) == 1
    assert d["c"] == 3
    assert _count(d, "clear") == 1


def test_list_noops_record_nothing() -> None:
    assert _count(TrackedList(), "clear") == 0
    assert _count(TrackedList(), "sort") == 0
    assert _count(TrackedList(), "reverse") == 0
    assert _count(TrackedList([1]), "reverse") == 0
    assert _count(TrackedList([1, 2, 3]), "sort") == 0
    assert _count(TrackedList([1, 1, 1]), "reverse") == 0


def test_list_changes_still_record() -> None:
    assert _count(TrackedList([1, 2]), "clear") == 1
    assert _count(TrackedList([3, 1, 2]), "sort") == 1
    assert _count(TrackedList([1, 2, 3]), "reverse") == 1


def test_empty_list_operations_record_nothing() -> None:
    assert _count(TrackedList([1, 2]), "extend", []) == 0
    assert _count(TrackedList(), "extend", iter(())) == 0
    assert _count(TrackedList([1]), "__imul__", 1) == 0
    assert _count(TrackedList(), "__imul__", 0) == 0
    assert _count(TrackedList(), "__imul__", 3) == 0
    assert _count(TrackedList(), "__imul__", -1) == 0


def test_list_operators_with_nothing_to_do_record_nothing() -> None:
    tracked = TrackedList([1, 2])
    before = len(tracked.tracking_changes())
    tracked += []
    tracked *= 1
    tracked[1:1] = []
    tracked[5:5] = []
    del tracked[1:1]
    del tracked[5:]
    assert len(tracked.tracking_changes()) == before
    assert tracked == [1, 2]


def test_list_operators_that_change_still_record() -> None:
    tracked = TrackedList([1, 2])
    before = len(tracked.tracking_changes())
    tracked += [3]
    tracked *= 2
    tracked[1:1] = [9]
    del tracked[0:1]
    tracked *= 0
    assert len(tracked.tracking_changes()) - before == 5
    assert tracked == []


def test_empty_dict_updates_record_nothing() -> None:
    tracked = TrackedDict({"a": 1})
    before = len(tracked.tracking_changes())
    tracked.update()
    tracked.update({})
    tracked.update([])
    tracked |= {}
    assert len(tracked.tracking_changes()) == before


def test_dict_update_with_a_new_key_still_records() -> None:
    tracked = TrackedDict({"a": 1})
    assert _count(tracked, "update", {"b": 2}) == 1


def test_setdefault_whose_hook_stored_the_key_records_nothing() -> None:
    class _Hooked(TrackedDict):
        def _tracking_convert_item(self, value: object, location: object = "") -> object:
            dict.__setitem__(self, location, "set by the hook")
            return value

    tracked = _Hooked()
    before = len(tracked.tracking_changes())
    assert tracked.setdefault("k", 1) == "set by the hook"
    assert len(tracked.tracking_changes()) == before
