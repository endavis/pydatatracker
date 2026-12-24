"""Behavior tests for observer helpers and ChangeLogEntry ordering helpers."""

from __future__ import annotations

import json
import logging
import sys
import types
from pathlib import Path

import pytest

from pydatatracker import ChangeCollector
from pydatatracker.exporters import HttpExporter, JsonLinesExporter, S3Exporter
from pydatatracker.observers import (
    FilteredObserver,
    _resolve_callable,
    build_observer_from_config,
    filtered_observer,
    json_file_observer,
    logging_observer,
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
    assert [*collector] == [first, second, third]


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


# --- logging_observer / json_file_observer ---


def test_logging_observer_default_logger_and_message(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    logging_observer()(_entry("add", "loc"))
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.name == "pydatatracker"
    assert record.levelno == logging.INFO
    assert record.getMessage() == "change uuid-1 action=add location=loc"


def test_logging_observer_uses_given_logger(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    logging_observer(logging.getLogger("custom.obs"))(_entry("add"))
    assert [r.name for r in caplog.records] == ["custom.obs"]


def test_json_file_observer_creates_parents_and_appends(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / "log.jsonl"
    observer = json_file_observer(target)
    first, second = _entry("add"), _entry("remove")
    observer(first)
    observer(second)
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert [json.loads(line) for line in lines] == [first.to_dict(), second.to_dict()]


# --- build_observer_from_config ---


class _FakeClient:
    pass


class _FakeProducer:
    pass


@pytest.fixture
def fake_module(monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    module = types.ModuleType("_observer_config_fake")
    calls: list[tuple[str, dict[str, object]]] = []

    def post(url: str, json: object = None, **kwargs: object) -> None:
        calls.append((url, {"json": json, **kwargs}))

    module.post = post  # type: ignore[attr-defined]
    module.calls = calls  # type: ignore[attr-defined]
    module.make_client = _FakeClient  # type: ignore[attr-defined]
    module.make_producer = _FakeProducer  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "_observer_config_fake", module)
    return module


def test_build_change_collector_without_options() -> None:
    observer = build_observer_from_config({"type": "change_collector"})
    assert isinstance(observer, ChangeCollector)
    assert observer.capacity is None


def test_build_filtered_observer_options() -> None:
    observer = build_observer_from_config(
        {
            "type": "filtered",
            "observer": {"type": "change_collector"},
            "options": {"actions": ["add"], "locations": ["x"]},
        }
    )
    assert isinstance(observer, FilteredObserver)
    assert observer.actions == {"add"}
    assert observer.locations == {"x"}
    assert isinstance(observer.observer, ChangeCollector)


def test_build_logging_observer_default_logger(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    build_observer_from_config({"type": "logging"})(_entry("add"))
    assert [r.name for r in caplog.records] == ["pydatatracker"]


def test_build_logging_observer_named_logger(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    observer = build_observer_from_config({"type": "logging", "options": {"logger": "custom.cfg"}})
    observer(_entry("add"))
    assert [r.name for r in caplog.records] == ["custom.cfg"]


def test_build_json_lines_exporter(tmp_path: Path) -> None:
    observer = build_observer_from_config(
        {"type": "json_lines_exporter", "options": {"path": str(tmp_path / "x.jsonl")}}
    )
    assert isinstance(observer, JsonLinesExporter)
    assert observer.path == tmp_path / "x.jsonl"


def test_build_http_exporter_with_params(fake_module: types.ModuleType) -> None:
    observer = build_observer_from_config(
        {
            "type": "http_exporter",
            "options": {
                "post_callable": "_observer_config_fake.post",
                "url": "https://x.example/",
                "params": {"timeout": 5},
            },
        }
    )
    assert isinstance(observer, HttpExporter)
    assert observer.post is fake_module.post
    assert observer.url == "https://x.example/"
    assert observer.kwargs == {"timeout": 5}
    entry = _entry("add")
    observer(entry)
    assert fake_module.calls == [("https://x.example/", {"json": entry.to_dict(), "timeout": 5})]


def test_build_http_exporter_without_params(fake_module: types.ModuleType) -> None:
    observer = build_observer_from_config(
        {
            "type": "http_exporter",
            "options": {"post_callable": "_observer_config_fake.post", "url": "https://x.example/"},
        }
    )
    assert isinstance(observer, HttpExporter)
    assert observer.kwargs == {}


def test_build_s3_exporter_with_prefix(fake_module: types.ModuleType) -> None:
    observer = build_observer_from_config(
        {
            "type": "s3_exporter",
            "options": {
                "client_callable": "_observer_config_fake.make_client",
                "bucket": "bkt",
                "prefix": "logs",
            },
        }
    )
    assert isinstance(observer, S3Exporter)
    assert isinstance(observer.client, _FakeClient)
    assert observer.bucket == "bkt"
    assert observer.prefix == "logs/"


def test_build_s3_exporter_default_prefix(fake_module: types.ModuleType) -> None:
    observer = build_observer_from_config(
        {
            "type": "s3_exporter",
            "options": {"client_callable": "_observer_config_fake.make_client", "bucket": "bkt"},
        }
    )
    assert isinstance(observer, S3Exporter)
    assert observer.bucket == "bkt"
    assert observer.prefix == "changes/"


def test_build_kafka_exporter(fake_module: types.ModuleType) -> None:
    observer = build_observer_from_config(
        {
            "type": "kafka_exporter",
            "options": {"producer_callable": "_observer_config_fake.make_producer", "topic": "t"},
        }
    )
    assert getattr(observer, "topic", None) == "t"
    assert isinstance(getattr(observer, "producer", None), _FakeProducer)


def test_build_unknown_observer_type_message() -> None:
    with pytest.raises(ValueError, match=r"^unknown observer type: bogus$"):
        build_observer_from_config({"type": "bogus"})


# --- config error messages ---


def test_config_without_type_names_the_problem() -> None:
    with pytest.raises(KeyError, match=r"^'?observer config has no 'type' key'?$"):
        build_observer_from_config({"options": {}})


def test_config_missing_option_names_type_and_key() -> None:
    with pytest.raises(KeyError, match=r"observer type 'json_file': missing required key 'path'"):
        build_observer_from_config({"type": "json_file"})


def test_config_missing_nested_observer_is_named() -> None:
    with pytest.raises(
        KeyError, match=r"observer type 'filtered': missing required key 'observer'"
    ):
        build_observer_from_config({"type": "filtered"})


def test_config_callable_path_without_dot_is_a_value_error() -> None:
    with pytest.raises(
        ValueError, match=r"callable path must look like 'module.attr', got 'nodots'"
    ):
        build_observer_from_config(
            {"type": "http_exporter", "options": {"post_callable": "nodots", "url": "u"}}
        )


def test_resolve_callable_errors_name_the_path() -> None:
    with pytest.raises(
        ModuleNotFoundError, match=r"cannot import 'no_such_module_xyz'.*'no_such_module_xyz.attr'"
    ):
        _resolve_callable("no_such_module_xyz.attr")
    with pytest.raises(
        AttributeError, match=r"module 'os.path' has no attribute 'no_such_attr_xyz'"
    ):
        _resolve_callable("os.path.no_such_attr_xyz")
