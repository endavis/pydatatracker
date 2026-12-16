"""Behavior tests for observer helpers and ChangeLogEntry ordering helpers."""

from __future__ import annotations

import pytest

from pydatatracker import ChangeCollector
from pydatatracker.observers import (
    FilteredObserver,
    _resolve_callable,
    build_observer_from_config,
    filtered_observer,
)
from pydatatracker.utils import changelog
from pydatatracker.utils.changelog import ChangeLogEntry


def _entry(action: str, location: str = "loc") -> ChangeLogEntry:
    return ChangeLogEntry("uuid-1", action=action, location=location)


def test_collector_defaults() -> None:
    collector = ChangeCollector()
    assert collector.capacity is None
    assert collector.include_init_events is False
    assert len(collector) == 0
    assert not collector
    assert collector.last() is None
    assert collector.as_list() == []
    assert collector.as_list() == []


def test_collector_stores_options() -> None:
    collector = ChangeCollector(capacity=3, include_init_events=True)
    assert collector.capacity == 3
    assert collector.include_init_events is True


def test_collector_skips_init_events_by_default() -> None:
    collector = ChangeCollector()
    collector(_entry("init"))
    assert len(collector) == 0
    assert not collector
    collector(_entry("update"))
    assert len(collector) == 1


def test_collector_keeps_init_events_when_enabled() -> None:
    collector = ChangeCollector(include_init_events=True)
    init = _entry("init")
    collector(init)
    assert collector.as_list() == [init]


def test_collector_call_appends_in_order_and_last() -> None:
    collector = ChangeCollector()
    # Three entries, so last() taking index 1 instead of -1 is caught.
    first, second, third = _entry("add"), _entry("update"), _entry("remove")
    for entry in (first, second, third):
        collector(entry)
    assert collector.as_list() == [first, second, third]
    assert collector.last() is third
    assert len(collector) == 3
    assert collector
    assert [*collector] == [first, second, third]  # type: ignore[misc]


def test_collector_capacity_is_fifo() -> None:
    collector = ChangeCollector(capacity=2)
    entries = [_entry("add", str(i)) for i in range(3)]
    for entry in entries:
        collector(entry)
    assert collector.as_list() == entries[1:]
    assert collector.last() is entries[2]


def test_collector_filtered_and_clear() -> None:
    collector = ChangeCollector()
    add, update, update2 = _entry("add"), _entry("update"), _entry("update")
    for entry in (add, update, update2):
        collector(entry)
    assert collector.filtered("update") == [update, update2]
    assert collector.filtered("add") == [add]
    assert collector.filtered("missing") == []
    collector.clear()
    assert len(collector) == 0
    assert collector.last() is None


def test_filtered_observer_defaults_forward_everything() -> None:
    seen: list[ChangeLogEntry] = []
    observer = FilteredObserver(seen.append)
    assert observer.actions == set()
    assert observer.locations == set()
    entry = _entry("add")
    observer(entry)
    assert seen == [entry]


def test_filtered_observer_factory_passes_arguments() -> None:
    seen: list[ChangeLogEntry] = []
    observer = filtered_observer(seen.append, actions=["update"], locations=["a"])
    assert isinstance(observer, FilteredObserver)
    assert observer.observer == seen.append
    assert observer.actions == {"update"}
    assert observer.locations == {"a"}
    observer(_entry("add", "a"))
    observer(_entry("update", "b"))
    matching = _entry("update", "a")
    observer(matching)
    assert seen == [matching]


def test_filtered_observer_factory_defaults() -> None:
    observer = filtered_observer(lambda change: None)
    assert observer.actions == set()
    assert observer.locations == set()


def test_filtered_observer_actions_only_and_locations_only() -> None:
    seen: list[ChangeLogEntry] = []
    by_action = filtered_observer(seen.append, actions=["add"])
    by_location = filtered_observer(seen.append, locations=["x"])
    add_y, update_x = _entry("add", "y"), _entry("update", "x")
    by_action(add_y)
    by_action(update_x)
    by_location(add_y)
    by_location(update_x)
    assert seen == [add_y, update_x]


def test_resolve_callable_dotted_path() -> None:
    import os.path

    assert _resolve_callable("os.path.join") is os.path.join
    assert _resolve_callable("pydatatracker.observers.filtered_observer") is filtered_observer


def test_resolve_callable_errors() -> None:
    with pytest.raises(ValueError):
        _resolve_callable("nodots")
    with pytest.raises(ModuleNotFoundError):
        _resolve_callable("no_such_module_xyz.attr")
    with pytest.raises(AttributeError):
        _resolve_callable("os.path.no_such_attr_xyz")


def test_build_observer_from_config_resolves_callables() -> None:

    class Producer:
        pass

    def make_producer() -> Producer:
        return Producer()

    import sys
    import types

    module = types.ModuleType("_observer_helpers_fake")
    module.make_producer = make_producer  # type: ignore[attr-defined]
    sys.modules["_observer_helpers_fake"] = module
    try:
        observer = build_observer_from_config(
            {
                "type": "kafka_exporter",
                "options": {
                    "producer_callable": "_observer_helpers_fake.make_producer",
                    "topic": "t",
                },
            }
        )
    finally:
        del sys.modules["_observer_helpers_fake"]
    assert isinstance(getattr(observer, "producer", None), Producer)


def test_change_log_entry_lt_orders_by_created_time() -> None:
    earlier = _entry("add")
    later = _entry("add")
    assert earlier < later
    assert not later < earlier
    assert not earlier < earlier
    assert sorted([later, earlier]) == [earlier, later]


def test_change_log_entry_lt_non_entry_is_false() -> None:
    entry = _entry("add")
    assert entry.__lt__(object()) is False
    assert entry.__lt__(5) is False


def test_add_to_ignore_in_stack_extends_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(changelog, "_IGNORE_IN_STACK", ["existing"])
    changelog.add_to_ignore_in_stack(["a", "b"])
    changelog.add_to_ignore_in_stack(["c"])
    assert changelog._IGNORE_IN_STACK == ["existing", "a", "b", "c"]
    changelog.add_to_ignore_in_stack([])
    assert changelog._IGNORE_IN_STACK == ["existing", "a", "b", "c"]


def test_add_to_ignore_in_stack_filters_actor(monkeypatch: pytest.MonkeyPatch) -> None:
    # Under mutmut, a trampoline frame from mutmut's own package sits between this
    # test and changelog.py; ignore it too so the first caller frame is this file.
    monkeypatch.setattr(changelog, "_IGNORE_IN_STACK", ["changelog.py", "mutmut"])
    baseline = ChangeLogEntry("u", capture_stack=True, action="add").actor
    assert "test_observer_helpers.py" in baseline
    changelog.add_to_ignore_in_stack(["test_observer_helpers.py"])
    filtered = ChangeLogEntry("u", capture_stack=True, action="add").actor
    assert "test_observer_helpers.py" not in filtered
