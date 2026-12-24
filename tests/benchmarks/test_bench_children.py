"""Performance benchmarks for tracked containers that hold trackable children."""

from typing import Any

import pytest

from pydatatracker import TrackedDict, TrackedList

SIZES = [100, 1_000]
DEPTHS = [4, 8]
ROUNDS = 20


def _child_list(size: int) -> TrackedList:
    return TrackedList([{"i": i} for i in range(size)])


def _child_dict(size: int) -> TrackedDict:
    return TrackedDict({str(i): {"i": i} for i in range(size)})


def _nested_payload(depth: int) -> Any:
    """Return a plain nested payload alternating dict and list levels, `depth` deep."""
    node: Any = {"leaf": 0}
    for level in range(depth - 1):
        node = {"child": node} if level % 2 == 0 else [node]
    return node


def _build_chain(depth: int) -> Any:
    payload = _nested_payload(depth)
    return TrackedDict(payload) if isinstance(payload, dict) else TrackedList(payload)


def _leaf(root: Any) -> Any:
    node = root
    while True:
        if isinstance(node, dict):
            if "leaf" in node:
                return node
            node = node["child"]
        else:
            node = node[0]


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_list_build(benchmark: Any, size: int) -> None:
    """Benchmark building a TrackedList holding `size` trackable children."""
    data = [{"i": i} for i in range(size)]
    benchmark(TrackedList, data)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_dict_build(benchmark: Any, size: int) -> None:
    """Benchmark building a TrackedDict holding `size` trackable children."""
    data = {str(i): {"i": i} for i in range(size)}
    benchmark(TrackedDict, data)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_list_replace_child(benchmark: Any, size: int) -> None:
    """Benchmark replacing one child in a TrackedList of `size` children."""

    def setup() -> tuple[tuple[TrackedList], dict[str, Any]]:
        return (_child_list(size),), {}

    def replace(items: TrackedList) -> None:
        items[size // 2] = {"new": True}

    benchmark.pedantic(replace, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_dict_replace_child(benchmark: Any, size: int) -> None:
    """Benchmark replacing one child in a TrackedDict of `size` children."""

    def setup() -> tuple[tuple[TrackedDict], dict[str, Any]]:
        return (_child_dict(size),), {}

    def replace(items: TrackedDict) -> None:
        items[str(size // 2)] = {"new": True}

    benchmark.pedantic(replace, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_dict_update_with_children(benchmark: Any, size: int) -> None:
    """Benchmark TrackedDict.update with one new key on a dict of `size` children."""

    def setup() -> tuple[tuple[TrackedDict], dict[str, Any]]:
        return (_child_dict(size),), {}

    def update(items: TrackedDict) -> None:
        items.update({"extra": {"new": True}})

    benchmark.pedantic(update, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_list_extend_with_children(benchmark: Any, size: int) -> None:
    """Benchmark TrackedList.extend with one new item on a list of `size` children."""

    def setup() -> tuple[tuple[TrackedList], dict[str, Any]]:
        return (_child_list(size),), {}

    def extend(items: TrackedList) -> None:
        items.extend([{"new": True}])

    benchmark.pedantic(extend, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_list_slice_assign_all(benchmark: Any, size: int) -> None:
    """Benchmark `items[:] = new_items` on a TrackedList of `size` children."""
    new_items = [{"j": i} for i in range(size)]

    def setup() -> tuple[tuple[TrackedList], dict[str, Any]]:
        return (_child_list(size),), {}

    def assign(items: TrackedList) -> None:
        items[:] = new_items

    benchmark.pedantic(assign, setup=setup, rounds=5, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("depth", DEPTHS)
def test_bench_children_depth_build(benchmark: Any, depth: int) -> None:
    """Benchmark building a nested tracked chain `depth` levels deep."""
    benchmark(_build_chain, depth)


@pytest.mark.benchmark
@pytest.mark.parametrize("depth", DEPTHS)
def test_bench_children_depth_mutate_leaf(benchmark: Any, depth: int) -> None:
    """Benchmark mutating the leaf of a nested tracked chain `depth` levels deep."""

    def setup() -> tuple[tuple[Any], dict[str, Any]]:
        return (_leaf(_build_chain(depth)),), {}

    def mutate(leaf: Any) -> None:
        leaf["leaf"] = 1

    benchmark.pedantic(mutate, setup=setup, rounds=ROUNDS, iterations=1)
