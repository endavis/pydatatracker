"""Short paths for a write that has nothing to convert, link or deliver (#280).

Each test pins what the full path did, so a short path that skips too much fails here.
"""

import threading
from typing import Any, ClassVar

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList
from pydatatracker.types import _locks
from pydatatracker.types._trackbase import _calls


class Row(TrackedAttr):
    """Two declared fields, ``sent`` exempt from a whole-object lock."""

    tracking_fields: ClassVar[tuple[str, ...]] = ("a", "b", "sent")
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ("sent",)
    a: Any
    b: Any
    sent: Any


def actions(node: Any) -> list[str]:  # noqa: ANN401  # any container
    return [entry.extra["action"] for entry in node.tracking_changes()]


# --- first assignment of a declared field ---------------------------------------------------


def test_first_assignment_records_nothing_and_starts_monitoring() -> None:
    row = Row(tracking_record_init=False)
    row.b = 1
    row.a = "x"
    assert row.tracking_changes() == []
    assert (row.a, row.b) == ("x", 1)
    assert row._tracking_attributes_to_monitor == ["b", "a"]
    assert row._tracking_original_values == {"b": 1, "a": "x"}
    row.a = "y"
    assert actions(row) == ["update"]
    assert row._tracking_attributes_to_monitor == ["b", "a"]


def test_first_assignment_is_refused_by_a_whole_object_lock() -> None:
    row = Row()
    row.tracking_lock()
    with pytest.raises(RuntimeError, match=r"Row\.a is locked"):
        row.a = 1
    assert "a" not in row.__dict__
    assert row._tracking_attributes_to_monitor == []
    assert row._tracking_original_values == {}


def test_first_assignment_of_an_exempt_field_still_works_under_a_lock() -> None:
    row = Row()
    row.tracking_lock()
    row.sent = False
    assert row.sent is False
    row.sent = True
    assert actions(row)[-1] == "update"
    assert row.sent is True


def test_a_field_lock_does_not_refuse_the_first_assignment_of_another_field() -> None:
    row = Row()
    row.a = 1
    row.tracking_lock("a")
    with pytest.raises(RuntimeError, match=r"Row\.a is locked"):
        row.a = 2
    assert row.a == 1
    row.b = 5
    assert row.b == 5


def test_first_assignment_takes_the_tree_lock_once(monkeypatch: pytest.MonkeyPatch) -> None:
    taken: list[Any] = []
    real = _locks._acquire_node_lock

    def counting(node: Any) -> Any:  # noqa: ANN401  # any node
        taken.append(node)
        return real(node)

    row = Row()
    monkeypatch.setattr(_locks, "_acquire_node_lock", counting)
    row.a = 1
    assert len(taken) == 1


def test_first_assignment_of_a_container_links_it() -> None:
    row = Row(tracking_auto_convert=True)
    row.a = {"k": 1}
    assert isinstance(row.a, TrackedDict)
    assert row.a._tracking_parents
    child: TrackedList[int] = TrackedList()
    row.b = child
    assert child._tracking_parents
    assert row.tracking_changes() == []


def test_first_assignment_runs_an_overridden_conversion_hook() -> None:
    class Doubling(TrackedAttr):
        tracking_fields: ClassVar[tuple[str, ...]] = ("n",)
        n: Any

        def _tracking_convert_value(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            return value * 2

    obj = Doubling()
    obj.n = 2
    assert obj.n == 4
    obj.n = 3
    assert obj.n == 6
    assert obj.tracking_changes()[-1].extra["value"] == "6"


def test_a_property_backed_field_whose_setter_changes_another_field() -> None:
    class Backed(TrackedAttr):
        tracking_fields: ClassVar[tuple[str, ...]] = ("p", "other")
        _p: Any = 0

        def __init__(self) -> None:
            super().__init__(tracking_record_init=False)
            self.other = 0

        @property
        def p(self) -> Any:  # noqa: ANN401  # test double
            return self._p

        @p.setter
        def p(self, value: Any) -> None:  # noqa: ANN401  # test double
            self._p = value
            self.other = value

    obj = Backed()
    obj.p = 7
    assert obj.other == 7
    assert [e.extra["location"] for e in obj.tracking_changes()] == ["other", "p"]
    assert _calls.scopes == []


@pytest.mark.parametrize("first", [True, False])
def test_a_scalar_write_settles_deferred_links(
    monkeypatch: pytest.MonkeyPatch, first: bool
) -> None:
    settled: list[bool] = []
    row = Row()
    if not first:
        row.a = 0
    monkeypatch.setattr(_locks, "_deferred_total", 1)
    monkeypatch.setattr(_locks, "_settle_links", lambda: settled.append(True))
    row.a = 1
    assert settled == [True]


# --- a change of a monitored field ----------------------------------------------------------


def test_scalar_change_records_one_entry_with_both_values() -> None:
    row = Row()
    row.a = 1
    row.a = 2
    row.a = 2
    entries = row.tracking_changes()
    assert len(entries) == 1
    assert (entries[0].extra["old_value"], entries[0].extra["value"]) == ("1", "2")


def test_scalar_change_is_refused_by_locks_and_stores_nothing() -> None:
    row = Row()
    row.a = 1
    row.b = 1
    row.tracking_lock("a")
    with pytest.raises(RuntimeError, match=r"Row\.a is locked"):
        row.a = 2
    row.tracking_lock()
    with pytest.raises(RuntimeError, match=r"Row\.b is locked"):
        row.b = 2
    row.sent = 0
    row.sent = 1
    assert (row.a, row.b, row.sent) == (1, 1, 1)
    assert actions(row).count("update") == 1
    assert row.tracking_changes()[-1].extra["action"] == "update"


def test_scalar_change_runs_an_overridden_conversion_hook() -> None:
    class Doubling(TrackedAttr):
        tracking_fields: ClassVar[tuple[str, ...]] = ("n",)
        n: Any

        def _tracking_convert_value(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            return value * 2

    obj = Doubling()
    obj.n = 1
    obj.n = 5
    assert obj.n == 10


def test_replacing_a_child_with_a_scalar_unlinks_it() -> None:
    row = Row()
    child: TrackedDict[str, int] = TrackedDict()
    row.a = child
    assert child._tracking_parents
    row.a = 1
    assert not child._tracking_parents
    assert row.a == 1


# --- flat delivery --------------------------------------------------------------------------


def test_a_flat_change_records_exactly_one_entry() -> None:
    data: TrackedDict[str, int] = TrackedDict()
    data["a"] = 1
    data["a"] = 2
    items: TrackedList[int] = TrackedList()
    items.append(1)
    assert actions(data) == ["init", "add", "update"]
    assert actions(items) == ["init", "add"]


@pytest.mark.parametrize(("cap", "kept"), [(0, 0), (2, 2), (None, 5)])
def test_a_flat_change_honours_the_history_cap(cap: int | None, kept: int) -> None:
    items: TrackedList[int] = TrackedList(tracking_max_changes=cap, tracking_record_init=False)
    for i in range(5):
        items.append(i)
    assert len(items.tracking_changes()) == kept


def test_an_observer_added_by_a_hook_still_gets_the_entry() -> None:
    seen: list[ChangeLogEntry] = []

    class Hooked(TrackedDict[str, int]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            self.tracking_add_observer(seen.append)
            return value

    data = Hooked()
    data["a"] = 1
    assert [e.extra["action"] for e in seen] == ["add"]


def test_a_parent_added_by_a_hook_still_gets_the_entry() -> None:
    parent: TrackedList[Any] = TrackedList(tracking_record_init=False)

    class Hooked(TrackedDict[str, int]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            if self not in [c["item"] for c in parent._tracking_child_tracked_items.values()]:
                parent.append(self)
            return value

    data = Hooked()
    data["a"] = 1
    assert [e.path for e in parent.tracking_changes()] == [(0,), (0, "a")]


def test_a_change_made_by_a_hook_keeps_the_history_order() -> None:
    class Hooked(TrackedDict[str, int]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            if location == "outer":
                self["inner"] = 0
            return value

    data = Hooked(tracking_record_init=False)
    data["outer"] = 1
    assert [e.path for e in data.tracking_changes()] == [("inner",), ("outer",)]


def test_an_observer_writing_to_the_container_keeps_the_order() -> None:
    data: TrackedDict[str, int] = TrackedDict(tracking_record_init=False)
    calls: list[tuple[Any, ...]] = []

    def react(entry: ChangeLogEntry) -> None:
        calls.append(entry.path)
        if entry.path == ("a",):
            data["b"] = 2

    data.tracking_add_observer(react)
    data["a"] = 1
    assert [e.path for e in data.tracking_changes()] == [("a",), ("b",)]
    assert calls == [("a",), ("b",)]


def test_an_override_of_a_delivery_step_is_still_called_without_observers() -> None:
    received: list[str] = []

    class Spy(TrackedList[int]):
        def _tracking_receive_change(self, change_log_entry: ChangeLogEntry) -> Any:  # noqa: ANN401  # hook signature
            received.append(change_log_entry.extra["action"])
            return super()._tracking_receive_change(change_log_entry)

    assert Spy._tracking_plain_delivery is False
    assert TrackedList._tracking_plain_delivery is True
    spy = Spy(tracking_record_init=False)
    spy.append(1)
    assert received == ["add"]
    assert actions(spy) == ["add"]


def test_a_body_that_raises_after_a_nested_change_cleans_up() -> None:
    seen: list[Any] = []

    class Picky(TrackedList[Any]):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook signature
            if value == "bad":
                self.append("nested")
                raise ValueError("bad item")
            return value

    items = Picky(tracking_record_init=False)
    items.tracking_add_observer(lambda entry: seen.append(entry.extra["value"]))
    child: TrackedDict[str, int] = TrackedDict()
    with pytest.raises(ValueError, match="bad item"):
        items.extend([child, "bad"])
    assert seen == ["'nested'"]
    assert not child._tracking_parents
    assert _calls.scopes == []
    assert _calls.stack == []
    items.append(1)
    assert seen == ["'nested'", "1"]


# --- merging trees before a write -----------------------------------------------------------


def test_a_container_argument_still_merges_the_tree_locks() -> None:
    first: TrackedDict[str, Any] = TrackedDict()
    second: TrackedDict[str, Any] = TrackedDict()
    first["k"] = second
    assert first._tracking_tree_lock is second._tracking_tree_lock


def test_a_keyword_argument_still_merges_the_tree_locks() -> None:
    first: TrackedDict[str, Any] = TrackedDict()
    second: TrackedList[Any] = TrackedList()
    first.update(k=second)
    assert first._tracking_tree_lock is second._tracking_tree_lock


def test_scalar_writes_from_several_threads_lose_no_entry() -> None:
    items: TrackedList[int] = TrackedList(tracking_record_init=False)

    def work() -> None:
        for i in range(200):
            items.append(i)

    threads = [threading.Thread(target=work) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(items) == 800
    assert len(items.tracking_changes()) == 800
