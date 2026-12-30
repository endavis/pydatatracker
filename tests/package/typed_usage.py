"""Typed usage of the public API, checked by mypy as part of ``doit code_type_check``.

This file is the caller's side of the ``py.typed`` contract: what a type checker infers
for ordinary use. ``assert_type`` pins an inferred type and a ``# type: ignore[code]``
pins an error (``warn_unused_ignores`` fails the check when the error disappears).
It is only type-checked, never run: the lines that pin an error would also be wrong at
run time. ``tests/package/test_typing_runtime.py`` covers the run-time side of the same classes.
"""

from collections.abc import Iterator
from typing import Any, assert_type

from pydatatracker import (
    ChangeCollector,
    ChangeLogEntry,
    TrackedAttr,
    TrackedDict,
    TrackedList,
)
from pydatatracker.exporters import JsonLinesExporter
from pydatatracker.observers import filtered_observer, logging_observer


def tracked_list_reads_and_writes() -> None:
    ints: TrackedList[int] = TrackedList([1, 2])
    assert_type(ints[0], int)
    assert_type(ints[0:1], list[int])
    assert_type(ints.pop(), int)
    assert_type(ints.copy(), list[int])
    for item in ints:
        assert_type(item, int)
    ints.append(3)
    ints.extend((4, 5))
    ints.extend(range(3))
    ints.insert(0, 9)
    ints.remove(9)
    ints[0] = 7
    ints[0:2] = [1, 2]
    ints[0:2] = (1, 2)
    ints += [1]
    ints.sort()
    ints.sort(key=lambda value: -value, reverse=True)
    ints.append("text")  # type: ignore[arg-type]
    ints[0] = "text"  # type: ignore[call-overload]
    ints[0:1] = [None]  # type: ignore[list-item]
    ints.extend(["a"])  # type: ignore[list-item]


def tracked_list_construction() -> None:
    assert_type(TrackedList([1, 2]), TrackedList[int])
    assert_type(TrackedList(range(3)), TrackedList[int])
    assert_type(TrackedList((1, 2)), TrackedList[int])
    assert_type(TrackedList(value for value in "ab"), TrackedList[str])
    empty: TrackedList[str] = TrackedList()
    assert_type(empty, TrackedList[str])
    named = TrackedList([1], tracking_name="n", tracking_auto_convert=True)
    assert_type(named, TrackedList[int])
    assert_type(TrackedList[int](), TrackedList[int])
    TrackedList([1], tracking_name=3)  # type: ignore[arg-type]


def tracked_list_is_a_list() -> None:
    values: list[int] = TrackedList([1, 2])
    assert_type(values, list[int])
    nested: TrackedList[dict[str, int]] = TrackedList([{"a": 1}], tracking_auto_convert=True)
    # Stored dicts become ``TrackedDict`` at runtime; the checker sees the declared type.
    assert_type(nested[0], dict[str, int])
    mixed: TrackedList[int | str] = TrackedList([1, "a"])
    assert_type(mixed[0], int | str)


def tracked_dict_reads_and_writes() -> None:
    counts: TrackedDict[str, int] = TrackedDict({"a": 1})
    assert_type(counts["a"], int)
    assert_type(counts.get("a"), int | None)
    assert_type(counts.get("a", 0), int)
    assert_type(counts.pop("a"), int)
    assert_type(counts.pop("a", 0), int)
    assert_type(counts.pop("a", None), int | None)
    assert_type(counts.popitem(), tuple[str, int])
    assert_type(counts.setdefault("b", 2), int)
    assert_type(counts.copy(), dict[str, int])
    for key in counts:
        assert_type(key, str)
    for pair_key, pair_value in counts.items():
        assert_type(pair_key, str)
        assert_type(pair_value, int)
    counts["b"] = 2
    counts.update({"c": 3})
    counts.update([("d", 4)])
    counts.update(e=5)
    counts |= {"f": 6}
    del counts["b"]
    counts["x"] = "text"  # type: ignore[assignment]
    counts[1] = 2  # type: ignore[index]
    counts.update({"c": "text"})  # type: ignore[dict-item]
    counts.pop(1)  # type: ignore[call-overload]


def tracked_dict_construction() -> None:
    assert_type(TrackedDict({"a": 1}), TrackedDict[str, int])
    assert_type(TrackedDict(a=1), TrackedDict[str, int])
    assert_type(TrackedDict([("a", 1)]), TrackedDict[str, int])
    assert_type(TrackedDict({"a": 1}, b=2), TrackedDict[str, int])
    assert_type(TrackedDict({"a": 1}, tracking_name="n"), TrackedDict[str, int])
    empty: TrackedDict[int, list[str]] = TrackedDict()
    assert_type(empty, TrackedDict[int, list[str]])
    assert_type(TrackedDict[str, int](), TrackedDict[str, int])
    plain: dict[str, int] = TrackedDict({"a": 1})
    assert_type(plain, dict[str, int])
    TrackedDict({"a": 1}, tracking_name=3)  # type: ignore[call-overload]


def tracked_attr_use() -> None:
    class Settings(TrackedAttr):
        tracking_fields = ("level",)
        tracking_lock_exempt = ("level",)

        def __init__(self) -> None:
            super().__init__(tracking_name="settings")
            self.level = 1

    settings = Settings()
    settings.tracking_add_attribute_to_monitor("extra")
    settings.level = 2
    settings.tracking_lock("level")
    settings.tracking_unlock("level")
    assert_type(settings.tracking_name, str | None)
    assert_type(settings.tracking_uuid, str)
    assert_type(settings.tracking_last_change(), ChangeLogEntry | None)
    assert_type(settings.tracking_changes(), list[ChangeLogEntry])
    assert_type(settings.tracking_get_original_value("level"), Any)
    settings.tracking_add_observer(logging_observer())
    settings.tracking_lock(3)  # type: ignore[arg-type]


def takes_two(first: int, second: int) -> None: ...


def observers_and_collector() -> None:
    collector = ChangeCollector(capacity=10)
    tracked: TrackedDict[str, int] = TrackedDict()
    tracked.tracking_add_observer(collector)
    tracked.tracking_add_observer(collector, priority=10, weak=True)
    tracked.tracking_add_observer(filtered_observer(collector, actions=["add"]))
    tracked.tracking_add_observer(lambda change: None)
    tracked.tracking_add_observer(print)
    tracked["a"] = 1
    tracked.tracking_remove_observer(collector)
    assert_type(iter(collector), Iterator[ChangeLogEntry])
    for entry in collector:
        assert_type(entry, ChangeLogEntry)
    assert_type(list(collector), list[ChangeLogEntry])
    assert_type(collector.as_list(), list[ChangeLogEntry])
    assert_type(collector.last(), ChangeLogEntry | None)
    assert_type(collector.filtered("add"), list[ChangeLogEntry])
    assert_type(len(collector), int)
    tracked.tracking_add_observer(takes_two)  # type: ignore[arg-type]
    tracked.tracking_add_observer("not callable")  # type: ignore[arg-type]


def exporters_are_observers() -> None:
    tracked: TrackedList[int] = TrackedList()
    tracked.tracking_add_observer(JsonLinesExporter("changes.jsonl"))
    tracked.tracking_add_observer(logging_observer())
