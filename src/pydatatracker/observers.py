"""Observer utilities for collecting change log entries."""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
import threading
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from importlib import import_module
from pathlib import Path
from typing import Any

from .exporters import HttpExporter, JsonLinesExporter, KafkaExporter, S3Exporter
from .utils.changelog import ChangeLogEntry, _snapshot

__all__ = [
    "ChangeCollector",
    "ConfigKeyError",
    "FilteredObserver",
    "MetricsObserver",
    "async_queue_observer",
    "build_observer_from_config",
    "filtered_observer",
    "json_file_observer",
    "logging_observer",
    "telemetry_observer",
]

_background_tasks: set[asyncio.Task[None]] = set()


class ChangeCollector:
    """Callable observer that stores incoming change log entries in memory."""

    def __init__(
        self,
        *,
        capacity: int | None = None,
        include_init_events: bool = False,
    ) -> None:
        """Initialize the collector.

        Args:
            capacity: Optional maximum number of entries to keep (FIFO).
            include_init_events: Whether to store container `init` events.
        """

        self.capacity = capacity
        self.include_init_events = include_init_events
        self._changes: deque[ChangeLogEntry] = deque(maxlen=self.capacity)

    def __call__(self, change: ChangeLogEntry) -> None:
        if not self.include_init_events and change.extra.get("action") == "init":
            return
        self._changes.append(change)

    def __len__(self) -> int:
        return len(self._changes)

    def __bool__(self) -> bool:
        return bool(self._changes)

    def clear(self) -> None:
        """Remove all collected change log entries."""

        self._changes.clear()

    def as_list(self) -> list[ChangeLogEntry]:
        """Return collected changes as a list (in arrival order)."""

        return _snapshot(self._changes)

    def last(self) -> ChangeLogEntry | None:
        """Return the most recent collected change."""

        try:
            return self._changes[-1]
        except IndexError:
            return None

    def filtered(self, action: str) -> list[ChangeLogEntry]:
        """Return collected changes matching a specific action."""

        return [entry for entry in _snapshot(self._changes) if entry.extra.get("action") == action]

    def __iter__(self) -> Iterator[ChangeLogEntry]:
        return iter(_snapshot(self._changes))


class FilteredObserver:
    """Wraps another observer, only forwarding matching changes.

    ``actions`` and ``locations`` match as before. ``paths`` is a list of paths, each a
    sequence of real keys and indexes (a list, when it comes from a JSON config); an entry
    matches when its ``path`` starts with one of them, so ``["config"]`` matches every
    change under that key, ``["config", 1]`` the change to index 1 of it and ``[]`` any
    entry. Keys are compared with ``==``, as a dict compares them, so ``1``, ``1.0`` and
    ``True`` are the same key. When several filters are given, an entry must match all.
    """

    def __init__(
        self,
        observer: Callable[[ChangeLogEntry], Any],
        *,
        actions: Iterable[str] | None = None,
        locations: Iterable[str] | None = None,
        paths: Iterable[Sequence[Any]] | None = None,
    ) -> None:
        self.observer = observer
        self.actions = set(actions or [])
        self.locations = set(locations or [])
        self.paths: list[tuple[Any, ...]] = [tuple(path) for path in paths or []]

    def __call__(self, change: ChangeLogEntry) -> Any:
        if self.actions and change.extra.get("action") not in self.actions:
            return
        location = change.extra.get("location")
        if self.locations and location not in self.locations:
            return
        if self.paths:
            entry_path = change.path
            if not any(entry_path[: len(wanted)] == wanted for wanted in self.paths):
                return
        return self.observer(change)


def filtered_observer(
    observer: Callable[[ChangeLogEntry], Any],
    *,
    actions: Iterable[str] | None = None,
    locations: Iterable[str] | None = None,
    paths: Iterable[Sequence[Any]] | None = None,
) -> FilteredObserver:
    """Create a FilteredObserver wrapping ``observer``."""

    return FilteredObserver(observer, actions=actions, locations=locations, paths=paths)


def logging_observer(logger: logging.Logger | None = None) -> Callable[[ChangeLogEntry], None]:
    """Create an observer that logs changes via the provided logger."""

    logger = logger or logging.getLogger("pydatatracker")

    def _observer(change: ChangeLogEntry) -> None:
        logger.info(
            "change %s action=%s location=%s",
            change.tracked_item_uuid,
            change.extra.get("action"),
            change.extra.get("location"),
        )

    return _observer


def json_file_observer(path: str | Path) -> Callable[[ChangeLogEntry], None]:
    """Return an observer that appends serialized changes to a .jsonl file."""

    file_path = Path(path)

    def _observer(change: ChangeLogEntry) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(change.to_dict()) + "\n")

    return _observer


def async_queue_observer(queue: Any) -> Callable[[ChangeLogEntry], None]:
    """Create an observer that pushes serialized changes onto a (async) queue."""

    async def _async_enqueue(change: ChangeLogEntry) -> None:
        await queue.put(change.to_dict())

    def _observer(change: ChangeLogEntry) -> None:
        if inspect.iscoroutinefunction(queue.put):
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError as exc:
                raise RuntimeError(
                    "async_queue_observer needs a running event loop to enqueue onto an "
                    "async queue; mutate the tracked object from inside the loop"
                ) from exc
            task = loop.create_task(_async_enqueue(change))
            _background_tasks.add(task)
            task.add_done_callback(_background_tasks.discard)
        else:
            queue.put(change.to_dict())

    return _observer


class ConfigKeyError(KeyError):
    """A ``KeyError`` for a missing config key whose ``str`` is the plain message."""

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else ""


def build_observer_from_config(config: Mapping[str, Any]) -> Callable[[ChangeLogEntry], None]:
    """Instantiate an observer from a config dictionary.

    Raises:
        ConfigKeyError: A ``KeyError`` subclass, for a missing ``type`` or a missing
            option. The message names the observer type and the missing key.
        ValueError: For an unknown ``type`` or a callable path without a dot.
        ImportError: When a callable path names a module that cannot be imported.
        AttributeError: When a callable path names a missing attribute.

    """

    config = dict(config)
    options = config.get("options", {})
    if "type" not in config:
        raise ConfigKeyError("observer config has no 'type' key")
    kind = config["type"]

    try:
        return _build_kind(kind, config, options)
    except KeyError as exc:
        if isinstance(exc, ConfigKeyError):
            raise
        raise ConfigKeyError(
            f"observer type {kind!r}: missing required key {exc.args[0]!r}"
        ) from exc


def _build_kind(
    kind: Any, config: dict[str, Any], options: dict[str, Any]
) -> Callable[[ChangeLogEntry], None]:
    if kind == "change_collector":
        return ChangeCollector(**options)
    if kind == "filtered":
        base = build_observer_from_config(config["observer"])
        return FilteredObserver(base, **options)
    if kind == "logging":
        logger_name = options.get("logger")
        logger = logging.getLogger(logger_name) if logger_name else None
        return logging_observer(logger)
    if kind == "json_file":
        return json_file_observer(options["path"])
    if kind == "json_lines_exporter":
        return JsonLinesExporter(**options)
    if kind == "http_exporter":
        post_callable = _resolve_callable(options["post_callable"])
        return HttpExporter(post_callable, options["url"], **options.get("params", {}))
    if kind == "s3_exporter":
        client = _resolve_callable(options["client_callable"])()
        return S3Exporter(
            client,
            bucket=options["bucket"],
            prefix=options.get("prefix", "changes/"),
        )
    if kind == "kafka_exporter":
        producer = _resolve_callable(options["producer_callable"])()
        return KafkaExporter(producer, topic=options["topic"])
    raise ValueError(f"unknown observer type: {kind}")


def _resolve_callable(path: str) -> Callable[..., Any]:
    if "." not in path:
        raise ValueError(f"callable path must look like 'module.attr', got {path!r}")
    module, attr = path.rsplit(".", 1)
    try:
        mod = import_module(module)
    except ImportError as exc:
        raise type(exc)(f"cannot import {module!r} for callable {path!r}: {exc}") from exc
    try:
        resolved: Callable[..., Any] = getattr(mod, attr)
    except AttributeError as exc:
        raise AttributeError(f"module {module!r} has no attribute {attr!r}") from exc
    return resolved


class MetricsObserver:
    """Simple metrics observer wrapping a Counter-like interface."""

    def __init__(self, counter: Any) -> None:
        self.counter = counter

    def __call__(self, change: ChangeLogEntry) -> None:
        action = change.extra.get("action", "unknown")
        self.counter.labels(action=action).inc()


_default_counter: Any | None = None
_default_counter_lock = threading.Lock()


def telemetry_observer(counter: Any | None = None) -> MetricsObserver:
    """Return an observer that increments a Counter per action.

    With no ``counter``, every call shares one ``pydatatracker_changes`` counter created
    on first use, so calling this twice does not register the metric twice. That needs the
    third-party ``prometheus_client`` package, which this package does not install or
    declare; install it yourself (``pip install prometheus-client``) or pass a counter.
    """

    global _default_counter
    if counter is None:
        with _default_counter_lock:
            if _default_counter is None:
                try:
                    from prometheus_client import Counter  # type: ignore
                except ImportError as exc:
                    raise RuntimeError(
                        "prometheus_client is not installed (pydatatracker does not install it): "
                        "run 'pip install prometheus-client' or pass an existing counter"
                    ) from exc
                _default_counter = Counter("pydatatracker_changes", "Total changes", ["action"])
            counter = _default_counter
    return MetricsObserver(counter)
