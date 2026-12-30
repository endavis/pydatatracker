"""Performance benchmarks for tracked containers."""

from typing import Any

import pytest

from pydatatracker import TrackedDict, TrackedList, tracking_actor
from pydatatracker.utils.changelog import ChangeLogEntry

MUTATIONS = 200


def _fill_dict(**kwargs: Any) -> TrackedDict:
    payload = TrackedDict(**kwargs)
    for i in range(MUTATIONS):
        payload[str(i)] = i
    return payload


@pytest.mark.benchmark
def test_bench_trackeddict_default(benchmark: Any) -> None:
    """Benchmark TrackedDict assignments with default (lightweight) tracking."""
    benchmark(_fill_dict)


def _overwrite_dict(payload: TrackedDict) -> None:
    """Overwrite one existing key with a different value each time."""
    for i in range(MUTATIONS):
        payload["a"] = i + 1


@pytest.mark.benchmark
def test_bench_trackeddict_existing_key(benchmark: Any) -> None:
    """Benchmark TrackedDict assignments to a key that already exists."""
    benchmark.pedantic(
        _overwrite_dict,
        setup=lambda: ((TrackedDict({"a": 0}),), {}),
        rounds=50,
        iterations=1,
    )


def test_overwrite_benchmark_records_every_write() -> None:
    """Guard: the benchmark overwrites an existing key and records each write."""
    payload = TrackedDict({"a": 0})
    before = len(payload.tracking_changes())
    _overwrite_dict(payload)
    assert len(payload.tracking_changes()) == before + MUTATIONS
    assert len(payload) == 1


@pytest.mark.benchmark
def test_bench_trackeddict_snapshots(benchmark: Any) -> None:
    """Benchmark TrackedDict assignments with before/after snapshots enabled."""
    benchmark(_fill_dict, tracking_capture_snapshots=True)


@pytest.mark.benchmark
def test_bench_trackeddict_actor(benchmark: Any) -> None:
    """Benchmark TrackedDict assignments inside a tracking_actor context."""

    def run() -> TrackedDict:
        with tracking_actor("bench"):
            return _fill_dict()

    benchmark(run)


@pytest.mark.benchmark
def test_bench_trackedlist_append(benchmark: Any) -> None:
    """Benchmark TrackedList appends."""

    def run() -> TrackedList:
        items = TrackedList()
        for i in range(MUTATIONS):
            items.append(i)
        return items

    benchmark(run)


@pytest.mark.benchmark
def test_bench_trackedlist_append_capped(benchmark: Any) -> None:
    """Benchmark TrackedList appends with a capped change history."""

    def run() -> TrackedList:
        items = TrackedList(tracking_max_changes=100)
        for i in range(MUTATIONS):
            items.append(i)
        return items

    benchmark(run)


@pytest.mark.benchmark
@pytest.mark.parametrize("history", [100, 1_000, 10_000])
def test_bench_trackedlist_append_with_history(benchmark: Any, history: int) -> None:
    """Benchmark one TrackedList append after `history` changes are already recorded.

    Each round gets a fresh list so the history stays at `history` instead of growing.
    """

    def setup() -> tuple[tuple[TrackedList], dict[str, Any]]:
        items = TrackedList()
        for i in range(history):
            items.append(i)
        return (items,), {}

    def append_one(items: TrackedList) -> None:
        items.append(0)

    benchmark.pedantic(append_one, setup=setup, rounds=30, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", [1_000, 10_000, 20_000])
def test_bench_trackedlist_insert_front_no_children(benchmark: Any, size: int) -> None:
    """Benchmark inserting at index 0 of a childless TrackedList of `size` items."""

    def setup() -> tuple[tuple[TrackedList], dict[str, Any]]:
        return (TrackedList(list(range(size))),), {}

    def insert_front(items: TrackedList) -> None:
        items.insert(0, -1)

    benchmark.pedantic(insert_front, setup=setup, rounds=30, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", [1_000, 10_000, 20_000])
def test_bench_trackedlist_pop_front_no_children(benchmark: Any, size: int) -> None:
    """Benchmark popping index 0 of a childless TrackedList of `size` items."""

    def setup() -> tuple[tuple[TrackedList], dict[str, Any]]:
        return (TrackedList(list(range(size))),), {}

    def pop_front(items: TrackedList) -> None:
        items.pop(0)

    benchmark.pedantic(pop_front, setup=setup, rounds=30, iterations=1)


def _create_entry() -> ChangeLogEntry:
    return ChangeLogEntry("u", capture_stack=False, action="Invoked", flag="Info", type="T")


@pytest.mark.benchmark
def test_bench_changelogentry_create(benchmark: Any) -> None:
    """Benchmark ChangeLogEntry(...) on its own."""
    benchmark(_create_entry)


@pytest.mark.benchmark
def test_bench_tracking_create_change(benchmark: Any) -> None:
    """Benchmark tracking_create_change on a capped node nobody observes."""
    node = TrackedDict(tracking_capture_stack=False, tracking_max_changes=1000)
    benchmark(node.tracking_create_change, action="Invoked", flag="Info")


_PLAIN_ITEMS = {str(i): i for i in range(20)}


@pytest.mark.benchmark
@pytest.mark.parametrize("size", [0, 2, 20])
def test_bench_trackeddict_create_plain(benchmark: Any, size: int) -> None:
    """Benchmark creating a TrackedDict of plain items without an init entry."""
    data = dict(list(_PLAIN_ITEMS.items())[:size])
    benchmark(
        TrackedDict,
        data,
        tracking_capture_stack=False,
        tracking_record_init=False,
    )


@pytest.mark.benchmark
def test_bench_trackeddict_create_with_init(benchmark: Any) -> None:
    """Benchmark creating a TrackedDict of two items with its default init entry."""
    benchmark(TrackedDict, {"line": "hello", "flag": True}, tracking_capture_stack=False)


@pytest.mark.benchmark
def test_bench_trackedlist_create_plain(benchmark: Any) -> None:
    """Benchmark creating a TrackedList of 20 plain items without an init entry."""
    data = list(range(20))
    benchmark(
        TrackedList,
        data,
        tracking_capture_stack=False,
        tracking_record_init=False,
    )


def test_create_benchmarks_do_what_they_time() -> None:
    """Guard: the benchmarked calls build what their names say."""
    entry = _create_entry()
    assert entry.extra["action"] == "Invoked"
    assert entry.extra["flag"] == "Info"

    node = TrackedDict(tracking_capture_stack=False, tracking_max_changes=1000)
    before = len(node.tracking_changes())
    node.tracking_create_change(action="Invoked", flag="Info")
    assert len(node.tracking_changes()) == before + 1

    for size in (0, 2, 20):
        data = dict(list(_PLAIN_ITEMS.items())[:size])
        built = TrackedDict(data, tracking_capture_stack=False, tracking_record_init=False)
        assert dict(built) == data
        assert built.tracking_changes() == []
    with_init = TrackedDict({"line": "hello", "flag": True}, tracking_capture_stack=False)
    assert len(with_init.tracking_changes()) == 1
    plain_list = TrackedList(
        list(range(20)), tracking_capture_stack=False, tracking_record_init=False
    )
    assert list(plain_list) == list(range(20))
    assert plain_list.tracking_changes() == []
