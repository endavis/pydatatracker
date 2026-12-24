"""Measure what tracking costs, and print the tables of ``docs/usage/performance.md``.

Run it with one command per Python version; it takes about a minute::

    uv run python scripts/benchmark.py            # the project interpreter
    uv run python scripts/benchmark.py --quick    # one tiny repeat per case, to check it runs

Every figure is the minimum over several repeats of the time one operation takes, so other
load on the machine can only add to a repeat, never lower it. Loops that run an operation
many times have the cost of the empty loop taken off, except the iteration rows, which are
per item with the loop included. A write case builds a fresh container for each repeat, so
the history is as long in every repeat as the case says. The tables print in the form the
page uses; paste them over its tables. ``tests/benchmarks/`` holds the pytest-benchmark
suite that CI watches for regressions; this script is the one the page's figures come from.
"""

from __future__ import annotations

import argparse
import gc
import platform
import sys
import time
import tracemalloc
from collections.abc import Callable, Sequence
from typing import Any

from pydatatracker import TrackedAttr, TrackedDict, TrackedList, tracking_actor

# Set from the command line: a quick run divides every count by this and makes one repeat.
QUICK = False
REPEATS = 9

Setup = Callable[[], Any]
Body = Callable[[Any, int], None]


def _empty_loop(_obj: Any, n: int) -> None:
    for _ in range(n):
        pass


def best(
    setup: Setup, body: Body, n: int, repeat: int | None = None, *, loop: bool = True
) -> float:
    """Return the least seconds one operation took over the repeats.

    *setup* builds a fresh subject for each repeat and is not timed. *body* runs *n*
    operations on it. With *loop* the time of an empty ``range(n)`` loop is taken off.
    """
    repeat = repeat or REPEATS
    if QUICK:
        n, repeat = max(n // 20, 2), 1
    gc.collect()
    gc.disable()
    try:
        times = []
        for _ in range(repeat):
            subject = setup()
            start = time.perf_counter()
            body(subject, n)
            times.append(time.perf_counter() - start)
    finally:
        gc.enable()
    per_op = min(times) / n
    if loop:
        per_op -= _loop_cost(n)
    return max(per_op, 0.0)


_loop_costs: dict[int, float] = {}


def _loop_cost(n: int) -> float:
    if n not in _loop_costs:
        gc.disable()
        try:
            times = []
            for _ in range(9):
                start = time.perf_counter()
                _empty_loop(None, n)
                times.append(time.perf_counter() - start)
        finally:
            gc.enable()
        _loop_costs[n] = min(times) / n
    return _loop_costs[n]


# --------------------------------------------------------------------------- formatting


def ns(seconds: float) -> str:
    value = seconds * 1e9
    return f"{value:,.1f}" if value < 100 else f"{value:,.0f}"


def us(seconds: float) -> str:
    value = seconds * 1e6
    if value < 1:
        return f"{value:.2f}"
    return f"{value:,.1f}" if value < 100 else f"{value:,.0f}"


def ratio(a: float, b: float) -> str:
    """Return a / b to two significant figures from 100 up, so a ratio never claims more."""
    if b <= 0:
        return "n/a"
    value = a / b
    if value < 10:
        return f"{value:.2f}"
    if value < 100:
        return f"{value:.1f}"
    digits = len(str(int(value))) - 2
    return f"{round(value, -digits):,.0f}"


def table(title: str, header: Sequence[str], rows: Sequence[Sequence[str]], note: str = "") -> None:
    print(f"\n#### {title}\n")
    print("| " + " | ".join(header) + " |")
    print("| :-- " + "| --: " * (len(header) - 1) + "|")
    for row in rows:
        print("| " + " | ".join(row) + " |")
    if note:
        print(f"\n{note}")
    sys.stdout.flush()


# --------------------------------------------------------------------------- subjects


class _PlainAttr:
    def __init__(self) -> None:
        self.a = 1


class _Monitored(TrackedAttr):
    def __init__(self) -> None:
        super().__init__()
        self.a = 1
        self.tracking_add_attribute_to_monitor("a")


def _unmonitored() -> TrackedAttr:
    obj = TrackedAttr()
    obj.a = 1
    return obj


def chain(depth: int, **options: Any) -> TrackedDict:
    """A tracked tree ``depth`` levels deep, converted from plain input; the root is returned.

    The leaf is reached by ``leaf(root)``. Children hold their parent weakly, so the caller
    must keep the root for as long as it measures.
    """
    node: Any = {"leaf": 0}
    for _ in range(depth - 1):
        node = {"child": node}
    root = TrackedDict(node, tracking_auto_convert=True, **options)
    assert type(leaf(root)) is TrackedDict, "the children must be tracked"
    return root


def leaf(root: Any) -> Any:
    node = root
    while "leaf" not in node:
        node = node["child"]
    return node


def wide_tree(count: int) -> TrackedList:
    root = TrackedList([{"i": i} for i in range(count)], tracking_auto_convert=True)
    assert type(root[count - 1]) is TrackedDict, "the children must be tracked"
    return root


def _noop(_entry: Any) -> None:
    pass


# --------------------------------------------------------------------------- sections


def reads() -> None:
    size = 1_000
    n = 20_000
    plain_d = {i: i for i in range(size)}
    plain_l = list(range(size))
    tracked_d = TrackedDict(plain_d)
    tracked_l = TrackedList(plain_l)
    plain_a, monitored, unmonitored = _PlainAttr(), _Monitored(), _unmonitored()

    def getitem(o: Any, k: int) -> None:
        for i in range(k):
            o[i & 511]

    def get(o: Any, k: int) -> None:
        for i in range(k):
            o.get(i & 511)

    def contains(o: Any, k: int) -> None:
        for i in range(k):
            i & 511 in o  # noqa: B015

    def length(o: Any, k: int) -> None:
        for _ in range(k):
            len(o)

    def attr(o: Any, k: int) -> None:
        for _ in range(k):
            o.a

    def iterate(o: Any, k: int) -> None:
        for _ in range(k // size):
            for _item in o:
                pass

    def pair(plain: Any, tracked: Any, body: Body, *, loop: bool = True) -> tuple[float, float]:
        return (
            best(lambda: plain, body, n, loop=loop),
            best(lambda: tracked, body, n, loop=loop),
        )

    cases: list[tuple[str, tuple[float, float]]] = [
        ("dict `d[k]`", pair(plain_d, tracked_d, getitem)),
        ("dict `d.get(k)`", pair(plain_d, tracked_d, get)),
        ("dict `k in d`", pair(plain_d, tracked_d, contains)),
        ("dict `len(d)`", pair(plain_d, tracked_d, length)),
        ("dict iteration, per key", pair(plain_d, tracked_d, iterate, loop=False)),
        ("list `l[i]`", pair(plain_l, tracked_l, getitem)),
        ("list `len(l)`", pair(plain_l, tracked_l, length)),
        ("list iteration, per item", pair(plain_l, tracked_l, iterate, loop=False)),
        ("attribute `obj.a`, monitored", pair(plain_a, monitored, attr)),
        ("attribute `obj.a`, not monitored", pair(plain_a, unmonitored, attr)),
    ]
    table(
        "Reads",
        ["Operation", "Plain (ns)", "Tracked (ns)", "Tracked / plain"],
        [[name, ns(p), ns(t), ratio(t, p)] for name, (p, t) in cases],
        "A container of 1,000 items; one read per step, the empty loop's cost taken off "
        "except for the iteration rows.",
    )


def flat_writes() -> None:
    n = 1_000
    size = 1_000
    big_d = {i: i for i in range(size)}
    big_l = list(range(size))
    chunk_d = [{f"c{c}-{i}": i for i in range(100)} for c in range(20)]
    chunk_l = list(range(100))

    def set_new(o: Any, k: int) -> None:
        for i in range(k):
            o[i] = i

    def set_existing(o: Any, k: int) -> None:
        for i in range(k):
            o[i] = -i - 1

    def pop_d(o: Any, k: int) -> None:
        for i in range(k):
            o.pop(i)

    def update(o: Any, k: int) -> None:
        for i in range(k):
            o.update(chunk_d[i])

    def append(o: Any, k: int) -> None:
        for i in range(k):
            o.append(i)

    def pop_end(o: Any, k: int) -> None:
        for _ in range(k):
            o.pop()

    def extend(o: Any, k: int) -> None:
        for _ in range(k):
            o.extend(chunk_l)

    def attr_write(o: Any, k: int) -> None:
        for i in range(k):
            o.a = i

    rows: list[tuple[str, float, float]] = []

    def case(name: str, plain: Setup, tracked: Setup, body: Body, count: int = n) -> None:
        rows.append((name, best(plain, body, count), best(tracked, body, count)))

    case("dict set new key", dict, TrackedDict, set_new)
    case("dict set existing key", lambda: dict(big_d), lambda: TrackedDict(big_d), set_existing)
    case("dict `pop`", lambda: dict(big_d), lambda: TrackedDict(big_d), pop_d)
    case("dict `update` of 100 keys", dict, TrackedDict, update, 20)
    case("list `append`", list, TrackedList, append)
    case("list `pop()` from the end", lambda: list(big_l), lambda: TrackedList(big_l), pop_end)
    case("list `extend` of 100 items", list, TrackedList, extend, 20)
    case("attribute write, monitored", _PlainAttr, _Monitored, attr_write)
    case("attribute write, not monitored", _PlainAttr, _unmonitored, attr_write)
    table(
        "Flat writes",
        ["Operation", "Plain (ns)", "Tracked (ns)", "Tracked / plain"],
        [[name, ns(p), ns(t), ratio(t, p)] for name, p, t in rows],
        "Default options. Each repeat starts from a fresh container (1,000 items for the "
        "existing-key, `pop` and `pop()` rows).",
    )


def size_and_depth() -> None:
    def set_existing(o: Any, k: int) -> None:
        for i in range(k):
            o[i & 7] = -i - 1

    sizes = [10, 1_000, 100_000]
    size_rows = []
    for size in sizes:
        data = {i: i for i in range(size)}
        plain = best(lambda data=data: dict(data), set_existing, 1_000)
        tracked = best(lambda data=data: TrackedDict(data), set_existing, 1_000, 5)
        size_rows.append([f"{size:,}", ns(plain), ns(tracked), ratio(tracked, plain)])
    table(
        "A write against the size of the container",
        ["Items in the dict", "Plain (ns)", "Tracked (ns)", "Tracked / plain"],
        size_rows,
        "Setting an existing key to a new value. The cost does not grow with the size.",
    )

    def write_leaf(root: Any, k: int) -> None:
        node = leaf(root)
        for i in range(k):
            node["leaf"] = -i - 1

    depth_rows = []
    base = 0.0
    for depth in (1, 2, 4, 8, 16, 32):
        t = best(lambda depth=depth: chain(depth), write_leaf, 1_000)
        base = base or t
        depth_rows.append([str(depth), ns(t), ratio(t, base)])
    table(
        "A write against its depth",
        ["Depth of the written dict", "Tracked write (ns)", "Compared with depth 1"],
        depth_rows,
        "The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with "
        "the number of ancestors.",
    )


def storing_children() -> None:
    n = 200

    def store(o: Any, k: int) -> None:
        values, root = o
        for i in range(k):
            root[i] = values[i]

    rows = []
    for m in (10, 100, 1_000):
        flat = {i: i for i in range(m)}

        def plain_setup(flat: dict[int, int] = flat) -> Any:
            return [dict(flat) for _ in range(n)], {}

        def raw_setup(flat: dict[int, int] = flat) -> Any:
            return [dict(flat) for _ in range(n)], TrackedDict()

        def convert_setup(flat: dict[int, int] = flat) -> Any:
            return [dict(flat) for _ in range(n)], TrackedDict(tracking_auto_convert=True)

        def tracked_setup(flat: dict[int, int] = flat) -> Any:
            return [TrackedDict(flat) for _ in range(n)], TrackedDict()

        plain = best(plain_setup, store, n)
        raw = best(raw_setup, store, n)
        conv = best(convert_setup, store, n)
        child = best(tracked_setup, store, n)
        rows.append([f"{m:,}", ns(plain), us(raw), us(conv), us(child)])
    table(
        "Storing a dict of m items as a child",
        [
            "Items in the child",
            "Plain (ns)",
            "Tracked, plain dict stored (µs)",
            "Tracked, auto-convert (µs)",
            "Tracked, tracked child stored (µs)",
        ],
        rows,
        "The recorded entry holds the child's `repr`, so every row grows with the child; "
        "auto-convert also builds a tracked dict and an `init` entry for it.",
    )

    depth_rows = []
    base = 0.0
    for depth in (1, 4, 16, 64):

        def setup(depth: int = depth) -> Any:
            root = chain(depth)
            return ([TrackedDict({"x": 1}) for _ in range(n)], leaf(root)), root

        def wrapped(o: Any, k: int) -> None:
            (values, parent), _root = o
            for i in range(k):
                parent[i] = values[i]

        t = best(setup, wrapped, n)
        base = base or t
        depth_rows.append([str(depth), us(t), ratio(t, base)])
    table(
        "Storing a one-item tracked child below the root",
        ["Depth of the receiving dict", "Tracked store (µs)", "Compared with depth 1"],
        depth_rows,
        "Every ancestor of the receiving dict records a view of the entry, "
        "as for any write at that depth.",
    )


def overwriting_large_values() -> None:
    rows = []
    for m in (10, 1_000, 100_000):
        a = list(range(m))
        b = list(range(1, m + 1))

        def flip(o: Any, k: int, a: list[int] = a, b: list[int] = b) -> None:
            for _ in range(k // 2):
                o[0] = a
                o[0] = b

        count = 20 if m >= 100_000 else 200
        plain = best(lambda: {0: b}, flip, count)
        tracked = best(lambda: TrackedDict({0: b}), flip, count, 5)
        rows.append([f"{m:,}", ns(plain), us(tracked), ratio(tracked, plain)])
    table(
        "Overwriting a large value",
        ["Items in the list value", "Plain (ns)", "Tracked (µs)", "Tracked / plain"],
        rows,
        "`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new "
        "value into the entry. A rendered text is cut at 100,000 characters, after it is built.",
    )


def deleting_at_the_front() -> None:
    rows = []
    for size in (100, 1_000, 10_000, 100_000):
        count = 100 if size < 100_000 else 20
        data = list(range(size))

        def pop_front(o: Any, k: int) -> None:
            for _ in range(k):
                o.pop(0)

        def pop_end(o: Any, k: int) -> None:
            for _ in range(k):
                o.pop()

        plain = best(lambda data=data: list(data), pop_front, count)
        tracked = best(lambda data=data: TrackedList(data), pop_front, count, 5)
        tracked_end = best(lambda data=data: TrackedList(data), pop_end, count, 5)
        rows.append([f"{size:,}", us(plain), us(tracked), ratio(tracked, plain), us(tracked_end)])
    table(
        "Deleting at the front of a long list",
        [
            "Length",
            "Plain `pop(0)` (µs)",
            "Tracked `pop(0)` (µs)",
            "Tracked / plain",
            "Tracked `pop()` (µs)",
        ],
        rows,
    )


def locking_a_tree() -> None:
    rows = []
    for count in (10, 100, 1_000, 10_000):
        reps = 20 if count <= 1_000 else 5

        t = best(lambda count=count: wide_tree(count), _lock_cycle, reps, 5)
        rows.append([f"{count + 1:,}", us(t), us(t / (count + 1))])
    depth = 100
    t = best(lambda: chain(depth), _lock_cycle, 10, 5)
    rows.append([f"{depth:,} (a chain)", us(t), us(t / depth)])
    table(
        "Locking and unlocking a tree",
        [
            "Containers in the tree",
            "`tracking_lock()` + `tracking_unlock()` (µs)",
            "Per container (µs)",
        ],
        rows,
        "A list holding that many tracked dicts, then a chain. Both calls are made on the root.",
    )


def _lock_cycle(o: Any, k: int) -> None:
    for _ in range(k):
        o.tracking_lock()
        o.tracking_unlock()


def constructing() -> None:
    size = 1_000
    flat_d = {i: i for i in range(size)}
    flat_l = list(range(size))
    nested = {i: {"i": i} for i in range(size)}

    def build(factory: Callable[..., Any], data: Any, **options: Any) -> Body:
        def run(_o: Any, k: int) -> None:
            for _ in range(k):
                factory(data, **options)

        return run

    def run_case(factory: Callable[..., Any], data: Any, **options: Any) -> float:
        return best(lambda: None, build(factory, data, **options), 30, 5)

    rows: list[list[str]] = []
    plain_d = run_case(dict, flat_d)
    plain_l = run_case(list, flat_l)
    plain_n = run_case(dict, nested)

    def add(name: str, value: float, plain: float) -> None:
        rows.append([name, us(value), ratio(value, plain), ns(value / size)])

    rows.append(["dict of 1,000 ints: plain `dict`", us(plain_d), "1.00", ns(plain_d / size)])
    add("TrackedDict, defaults", run_case(TrackedDict, flat_d), plain_d)
    add(
        "TrackedDict, `tracking_record_init=False`",
        run_case(TrackedDict, flat_d, tracking_record_init=False),
        plain_d,
    )
    add(
        "TrackedDict, `tracking_auto_convert=True`",
        run_case(TrackedDict, flat_d, tracking_auto_convert=True),
        plain_d,
    )
    rows.append(["list of 1,000 ints: plain `list`", us(plain_l), "1.00", ns(plain_l / size)])
    add("TrackedList, defaults", run_case(TrackedList, flat_l), plain_l)
    add(
        "TrackedList, `tracking_record_init=False`",
        run_case(TrackedList, flat_l, tracking_record_init=False),
        plain_l,
    )
    add(
        "TrackedList, `tracking_auto_convert=True`",
        run_case(TrackedList, flat_l, tracking_auto_convert=True),
        plain_l,
    )
    rows.append(
        ["dict of 1,000 small dicts: plain `dict`", us(plain_n), "1.00", ns(plain_n / size)]
    )
    add("TrackedDict, defaults (children stay plain)", run_case(TrackedDict, nested), plain_n)
    add(
        "TrackedDict, `tracking_auto_convert=True`",
        run_case(TrackedDict, nested, tracking_auto_convert=True),
        plain_n,
    )
    add(
        "TrackedDict, auto-convert, no `init` entry",
        run_case(TrackedDict, nested, tracking_auto_convert=True, tracking_record_init=False),
        plain_n,
    )
    table(
        "Constructing a container from 1,000 items",
        ["Construction", "Time (µs)", "Compared with plain", "Per item (ns)"],
        rows,
        "The `init` entry holds the `repr` of the input; auto-convert builds a tracked "
        "container, with its own `init` entry, for every dict or list inside.",
    )


def history_memory() -> None:
    writes = 5_000

    def per_entry(
        factory: Callable[[], Any], write: Callable[[Any, int], None]
    ) -> tuple[float, int]:
        subject = factory()
        gc.collect()
        tracemalloc.start()
        before = tracemalloc.get_traced_memory()[0]
        for i in range(writes):
            write(subject, i)
        after = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        kept = len(subject.tracking_changes())
        return (after - before) / writes, kept

    def flat(o: Any, i: int) -> None:
        o[i & 255] = 1_000_000 + i

    def deep(o: Any, i: int) -> None:
        node = leaf(o)
        node["leaf"] = 1_000_000 + i

    cases: list[tuple[str, Callable[[], Any], Callable[[Any, int], None]]] = [
        ("flat dict, defaults", TrackedDict, flat),
        (
            "flat dict, `tracking_max_changes=100`",
            lambda: TrackedDict(tracking_max_changes=100),
            flat,
        ),
        ("write 8 levels down, defaults", lambda: chain(8), deep),
        (
            "write 8 levels down, `tracking_max_changes=100`",
            lambda: chain(8, tracking_max_changes=100),
            deep,
        ),
        (
            "flat dict, `tracking_capture_snapshots=True`",
            lambda: TrackedDict({i: i for i in range(50)}, tracking_capture_snapshots=True),
            flat,
        ),
        (
            "flat dict, `tracking_capture_stack=True`",
            lambda: TrackedDict(tracking_capture_stack=True),
            flat,
        ),
    ]
    rows = []
    for name, factory, write in cases:
        size, kept = per_entry(factory, write)
        rows.append([name, f"{size:,.0f}", f"{kept:,}"])
    table(
        "History memory",
        ["Case", f"Bytes per write ({writes:,} writes)", "Entries kept at the root"],
        rows,
        "Measured with `tracemalloc` over the writes, so it includes everything a write keeps. "
        "With a cap the figure is the growth until the cap and then zero, averaged over the run.",
    )


def observers() -> None:
    def set_existing(o: Any, k: int) -> None:
        for i in range(k):
            o[i & 7] = -i - 1

    rows = []
    base = 0.0
    for count in (0, 1, 10):

        def setup(count: int = count) -> Any:
            d = TrackedDict({i: i for i in range(8)})
            for _ in range(count):
                d.tracking_add_observer(_noop)
            return d

        t = best(setup, set_existing, 1_000)
        base = base or t
        rows.append([f"{count} no-op observers on the dict", ns(t), ratio(t, base)])

    def write_leaf(o: Any, k: int) -> None:
        node = leaf(o[0] if isinstance(o, tuple) else o)
        for i in range(k):
            node["leaf"] = -i - 1

    def at_root() -> Any:
        root = chain(4)
        root.tracking_add_observer(_noop)
        return root

    def at_leaf() -> Any:
        root = chain(4)
        leaf(root).tracking_add_observer(_noop)
        return root

    plain_root = best(lambda: chain(4), write_leaf, 1_000)
    rows.append(["write 4 levels down, no observer", ns(plain_root), "1.00"])
    for name, setup in (
        ("write 4 levels down, observer on the root", at_root),
        ("write 4 levels down, observer on the written dict", at_leaf),
    ):
        t = best(setup, write_leaf, 1_000)
        rows.append([name, ns(t), ratio(t, plain_root)])
    table(
        "Observers",
        ["Case", "Tracked write (ns)", "Compared with no observer"],
        rows,
        "The two groups are compared with the first row of their own group.",
    )


def diagnostics() -> None:
    def setting(o: Any, k: int) -> None:
        for i in range(k):
            o[i & 7] = -i - 1

    def under_actor(o: Any, k: int) -> None:
        with tracking_actor("bench"):
            setting(o, k)

    modes: list[tuple[str, dict[str, Any], Body]] = [
        ("defaults", {}, setting),
        ("`tracking_actor(...)` around the writes", {}, under_actor),
        ("`tracking_capture_stack=True`", {"tracking_capture_stack": True}, setting),
        ("`tracking_capture_snapshots=True`", {"tracking_capture_snapshots": True}, setting),
        (
            "snapshots and stack",
            {"tracking_capture_snapshots": True, "tracking_capture_stack": True},
            setting,
        ),
    ]
    sizes = (10, 1_000, 10_000)
    results: dict[str, list[float]] = {name: [] for name, _o, _b in modes}
    for size in sizes:
        data = {i: i for i in range(size)}
        count = 500 if size <= 1_000 else 50
        for name, options, body in modes:
            results[name].append(
                best(lambda d=data, o=options: TrackedDict(d, **o), body, count, 5)
            )
    rows = [
        [name, *(us(t) for t in times), ratio(times[-1], results["defaults"][-1])]
        for name, times in results.items()
    ]
    table(
        "Snapshots, stack capture and actors",
        [
            "Writing with",
            *(f"{s:,} items (µs)" for s in sizes),
            f"Compared with defaults at {sizes[-1]:,}",
        ],
        rows,
        "One write, setting an existing key, on a dict of that many items.",
    )


SECTIONS: dict[str, Callable[[], None]] = {
    "reads": reads,
    "writes": flat_writes,
    "growth": size_and_depth,
    "children": storing_children,
    "overwrite": overwriting_large_values,
    "front": deleting_at_the_front,
    "lock": locking_a_tree,
    "construct": constructing,
    "memory": history_memory,
    "observers": observers,
    "diagnostics": diagnostics,
}


def environment() -> str:
    cpu = platform.processor()
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return (
        f"Python {platform.python_version()} ({platform.python_implementation()}), "
        f"{platform.system()}, {cpu or 'unknown CPU'}; "
        f"minimum of {1 if QUICK else REPEATS} repeats per case"
        f"{' (quick run: counts divided by 20, figures are not meaningful)' if QUICK else ''}"
    )


def main(argv: Sequence[str] | None = None) -> None:
    global QUICK
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--quick", action="store_true", help="tiny counts, one repeat: a smoke run")
    parser.add_argument(
        "--only", nargs="+", choices=sorted(SECTIONS), help="run only these sections"
    )
    args = parser.parse_args(argv)
    QUICK = args.quick
    started = time.perf_counter()
    print(f"Environment: {environment()}")
    for name in args.only or SECTIONS:
        SECTIONS[name]()
    print(f"\nFinished in {time.perf_counter() - started:.0f} s.")


if __name__ == "__main__":
    main()
