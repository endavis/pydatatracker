"""Performance benchmarks for tracked containers that hold trackable children."""

from typing import Any

import pytest

from pydatatracker import TrackedDict, TrackedList

SIZES = [100, 1_000]
DEPTHS = [4, 8]
ROUNDS = 20


def _child_list(size: int) -> TrackedList:
    return TrackedList([{"i": i} for i in range(size)], tracking_auto_convert=True)


def _child_dict(size: int) -> TrackedDict:
    return TrackedDict({str(i): {"i": i} for i in range(size)}, tracking_auto_convert=True)


def _nested_payload(depth: int) -> Any:
    """Return a plain nested payload alternating dict and list levels, `depth` deep."""
    node: Any = {"leaf": 0}
    for level in range(depth - 1):
        node = {"child": node} if level % 2 == 0 else [node]
    return node


def _build_chain(depth: int) -> Any:
    payload = _nested_payload(depth)
    container = TrackedDict if isinstance(payload, dict) else TrackedList
    return container(payload, tracking_auto_convert=True)


def _leaf(root: Any) -> Any:
    node = root
    while True:
        if isinstance(node, dict):
            if "leaf" in node:
                return node
            node = node["child"]
        else:
            node = node[0]


def test_builders_make_tracked_children() -> None:
    """The benchmarks measure nothing unless the nested values are tracked."""
    assert all(isinstance(child, TrackedDict) for child in _child_list(3))
    assert all(isinstance(child, TrackedDict) for child in _child_dict(3).values())
    root = _build_chain(8)
    before = len(root.tracking_changes())
    _leaf(root)["leaf"] = 1
    assert len(root.tracking_changes()) == before + 1


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_list_build(benchmark: Any, size: int) -> None:
    """Benchmark building a TrackedList holding `size` trackable children."""
    data = [{"i": i} for i in range(size)]
    benchmark(TrackedList, data, tracking_auto_convert=True)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_dict_build(benchmark: Any, size: int) -> None:
    """Benchmark building a TrackedDict holding `size` trackable children."""
    data = {str(i): {"i": i} for i in range(size)}
    benchmark(TrackedDict, data, tracking_auto_convert=True)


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
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_list_append_pop(benchmark: Any, size: int) -> None:
    """Benchmark appending and popping a scalar at the end of a list of `size` children."""
    items = _child_list(size)

    def append_pop() -> None:
        items.append(0)
        items.pop()

    benchmark.pedantic(append_pop, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_move_subtree(benchmark: Any, size: int) -> None:
    """Benchmark moving a subtree of `size` children to another key of its tree."""

    def setup() -> tuple[tuple[TrackedDict], dict[str, Any]]:
        return (TrackedDict({"a": _child_dict(size)}),), {}

    def move(root: TrackedDict) -> None:
        root["b"] = root.pop("a")

    benchmark.pedantic(move, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_lock_merge(benchmark: Any, size: int) -> None:
    """Benchmark merging the tree locks of two trees that each hold `size` children."""

    def setup() -> tuple[tuple[TrackedDict, TrackedDict], dict[str, Any]]:
        first, second = _child_dict(size), _child_dict(size)
        assert len(second._tracking_child_tracked_items) == size
        return (first, second), {}

    def merge(first: TrackedDict, second: TrackedDict) -> None:
        # Both trees stay referenced by the arguments, so no group is freed mid-measure.
        group, other = first._tracking_tree_lock, second._tracking_tree_lock
        group.acquire()
        other.acquire()
        group.merge(other)
        other.release()
        group.release()
        assert first._tracking_tree_lock is second._tracking_tree_lock

    benchmark.pedantic(merge, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_unlink_step(benchmark: Any, size: int) -> None:
    """Benchmark the unlink step alone for a subtree of `size` children."""

    def setup() -> tuple[tuple[TrackedDict, TrackedDict], dict[str, Any]]:
        root = TrackedDict({"a": _child_dict(size)})
        subtree = root["a"]
        assert len(subtree._tracking_child_tracked_items) == size
        return (root, subtree), {}

    def unlink(root: TrackedDict, subtree: TrackedDict) -> None:
        root._tracking_remove_child_tracked_item(subtree)
        assert subtree._tracking_tree_lock is root._tracking_tree_lock

    benchmark.pedantic(unlink, setup=setup, rounds=ROUNDS, iterations=1)


@pytest.mark.benchmark
@pytest.mark.parametrize("depth", DEPTHS)
def test_bench_children_depth_build(benchmark: Any, depth: int) -> None:
    """Benchmark building a nested tracked chain `depth` levels deep."""
    benchmark(_build_chain, depth)


@pytest.mark.benchmark
@pytest.mark.parametrize("depth", DEPTHS)
def test_bench_children_depth_mutate_leaf(benchmark: Any, depth: int) -> None:
    """Benchmark mutating the leaf of a nested tracked chain `depth` levels deep."""

    # Children hold their parents weakly, so the root must stay referenced.
    def setup() -> tuple[tuple[Any, Any], dict[str, Any]]:
        root = _build_chain(depth)
        return (_leaf(root), root), {}

    def mutate(leaf: Any, _root: Any) -> None:
        leaf["leaf"] = 1

    benchmark.pedantic(mutate, setup=setup, rounds=ROUNDS, iterations=1)


def _nested_dict_chain(depth: int) -> tuple[TrackedDict, TrackedDict]:
    """Return the root and the leaf of `depth` dicts under it, every level tracked."""
    root = TrackedDict(tracking_auto_convert=True)
    leaf = root
    for _ in range(depth):
        leaf["c"] = {}
        leaf = leaf["c"]
    return root, leaf


def test_nested_chain_forwards_to_every_level() -> None:
    """The nested-write benchmarks measure nothing unless each level records the write."""
    root, leaf = _nested_dict_chain(5)
    before = len(root.tracking_changes())
    leaf["k"] = 1
    assert len(root.tracking_changes()) == before + 1
    assert root.tracking_changes()[-1].path == ("c",) * 5 + ("k",)


@pytest.mark.benchmark
@pytest.mark.parametrize("depth", [0, 1, 5, 10])
def test_bench_nested_setitem(benchmark: Any, depth: int) -> None:
    """Benchmark one write at `depth` levels below the root, which forwards to each level."""
    root, leaf = _nested_dict_chain(depth)
    counter = iter(range(1_000_000_000))

    def write() -> None:
        leaf["k"] = next(counter)

    benchmark(write)
    assert root.tracking_changes()


@pytest.mark.benchmark
@pytest.mark.parametrize("size", SIZES)
def test_bench_children_dict_lock_unlock(benchmark: Any, size: int) -> None:
    """Benchmark lock() then unlock() of a dict holding `size` children."""
    root = _child_dict(size)

    def cycle() -> None:
        root.tracking_lock()
        root.tracking_unlock()

    benchmark(cycle)
