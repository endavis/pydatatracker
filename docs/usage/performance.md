---
title: Performance
description: Measured overhead of TrackedDict, TrackedList and TrackedAttr against the standard library, and how to reproduce it
audience:
  - users
  - contributors
tags:
  - usage
  - performance
  - benchmarks
---

# Performance

Tracked containers behave like `dict`, `list` and plain objects and record a change-log entry
for every mutation. This page says what that costs, on Python 3.12 (the oldest supported
version) and 3.14, and which costs grow with the size or the depth of what you track. Every
figure comes from one script, `scripts/benchmark.py`, so you can measure your own machine.

## Summary

The numbers below are rounded from the tables further down. Ratios are tracked time divided by
plain time; they depend on the machine, so read them as orders of magnitude.

- **Reads of a container's own items are close to plain, not equal to it.** `len()` and
  iteration cost the same as for a plain `dict` or `list`. `d[k]`, `d.get(k)` and `k in d` take
  about 1.4 times as long on 3.12 and about 1.25 times as long on 3.14; `l[i]` takes about 1.7
  times (3.12) and 1.4 times (3.14). In absolute terms that is 4 to 9 ns more per read. A
  monitored or unmonitored `TrackedAttr` attribute read costs about 5 times a plain one (6 to
  8 ns more) on both versions. The likely cause for the container reads is that the
  interpreter's fast paths apply to exact `dict` and `list` only; this was not measured
  separately.
- **A write costs 6 to 8 microseconds**, several hundred to a few thousand times a plain write, because it
  builds and stores a change-log entry. The cost does not depend on how many items the
  container holds.
- **A write costs more the deeper it is.** Each ancestor records a view of the entry, so a write 8
  levels down costs about 2.7 times a write at the root and one 32 levels down about 9 times.
- **Some costs grow with the size of what is written**: storing a child, overwriting a large
  value and taking a snapshot all render the value into text, so they grow in proportion to its
  size. A tree is locked at 12 to 15 microseconds per container.
- **History grows without bound by default**: about 0.8 kB per write to a flat dict.
  `tracking_max_changes` caps it.

## How the figures were taken

- `scripts/benchmark.py` times each case with `time.perf_counter` and reports the **minimum of
  9 repeats**, with the garbage collector off. Other load on the machine can add to a
  repeat but not take from it, so the minimum is the figure least affected by it. The machine
  was shared with another job while these were taken, so the tracked figures may be a few
  percent high; the ratios between rows of one table are steadier than the absolute numbers.
- Loops that repeat one operation have the time of the empty loop taken off. The iteration
  rows are per item with the loop included.
- Write cases build a fresh container for each repeat, so the history is as long in every
  repeat as the case says. Tracked containers use the default options unless the row says
  otherwise. Trees are built with `tracking_auto_convert=True` and checked to hold tracked
  children before anything is timed.
- Memory is measured with `tracemalloc` over the writes.
- Each Python version takes under a minute.

## How to reproduce

```bash
# the project interpreter (3.12 in the repository's .python-version)
uv run python scripts/benchmark.py

# another interpreter, in an environment of its own so the project's .venv is left alone
UV_PROJECT_ENVIRONMENT=/tmp/pydatatracker-py314 uv run --no-dev --python 3.14 python scripts/benchmark.py

# a smoke run that only checks the script works (the figures are meaningless)
uv run python scripts/benchmark.py --quick

# only some sections: reads writes growth children overwrite front lock construct memory observers diagnostics
uv run python scripts/benchmark.py --only reads writes
```

The script prints the tables below, in this form, with the environment line above them. Run it
on a quiet machine. `tests/test_benchmark_script.py` runs it with `--quick` and checks that
every table it prints has a section on this page.

The pytest-benchmark suite in `tests/benchmarks/` (`uv run doit benchmark_run`) is a separate
tool: it tracks regressions of the tracked containers in CI and, in `test_bench_vs_stdlib.py`,
times them against the standard library. Its figures are not on this page, and the comparison
file is not run in CI because its microsecond-scale series would trip the workflow's
regression alert on shared runners.

## What grows with size and depth

Read these with the tables for your Python version below.

| What you do | What the cost depends on | Measured |
| :-- | :-- | :-- |
| Write to a flat container | nothing: not the size of the container | 10 to 100,000 items: the same, within 10% |
| Write at depth n | n: each ancestor records a view of the entry | about 2 microseconds more per level; depth 32 is about 9 times depth 1 |
| Store a tracked child | the depth of the receiving container (each ancestor records a view) and the size of the child (its `repr` is recorded) | a 1-item child 64 levels down is about 8 times the cost at depth 1; a 1,000-item child costs about 50 to 75 microseconds |
| Store a plain dict with `tracking_auto_convert=True` | the size of the dict: every inner dict or list becomes a tracked container | 1,000 items: about 0.6 ms |
| Overwrite a large value | the size of the old and the new value: both are rendered | a 1,000-item list about 70 to 110 microseconds; 100,000 items about 7 to 11 ms |
| `pop(0)` on a list | the length of the list, as for a plain list, on top of a fixed cost | the fixed cost is about 6 microseconds; at 100,000 items the tracked `pop(0)` is about twice a plain one |
| `tracking_lock()` and `tracking_unlock()` | the number of containers in the tree | 12 to 15 microseconds per container: 10,000 containers take about 0.15 s |
| Construct from existing items | the number of items, and with auto-convert the number of nested containers | 1,000 ints: about 0.36 to 0.53 ms; 1,000 small dicts with auto-convert: about 22 ms |
| Keep the history | the number of writes, times the number of containers a write reaches | about 0.8 kB per flat write, about 3.3 kB per write 8 levels down; a cap of 100 keeps it near 22 bytes per write over 5,000 writes |
| Observers | the number of observers, slightly | 10 no-op observers add about 10% |
| `tracking_capture_snapshots=True` | the size of the container: before and after are rendered | 10,000 items: about 1 ms per write, 100 times the default |
| `tracking_capture_stack=True` | nothing that grows | about 2.2 times the default write |
| `tracking_actor(...)` | nothing | no measurable cost |

Three things behind those rows are worth knowing.

- **Each container on the path has the change in its history.** The container that was written
  stores the entry, and every ancestor stores a light view of it with its own path, not a copy.
  Memory and write time still grow with depth, but by a view per level.
- **Storing a value renders it.** The entry's `value` is the `repr` of what was stored, cut at
  `pydatatracker.utils.changelog.MAX_RENDERED_LENGTH` (100,000 characters). Building the text
  takes time in proportion to the value even when the text is then cut.
- **A capped history is cheaper in memory, not in time.** Writes cost the same with
  `tracking_max_changes` set; the cap only bounds the history.

## Python 3.12 figures

Python 3.12.12 (CPython), Linux, 12th Gen Intel(R) Core(TM) i7-12650H; minimum of 9 repeats per case.

#### Reads

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict `d[k]` | 15.7 | 22.1 | 1.40 |
| dict `d.get(k)` | 20.3 | 29.7 | 1.47 |
| dict `k in d` | 17.5 | 23.9 | 1.36 |
| dict `len(d)` | 11.8 | 12.2 | 1.03 |
| dict iteration, per key | 4.8 | 4.8 | 1.00 |
| list `l[i]` | 10.6 | 18.6 | 1.75 |
| list `len(l)` | 11.5 | 11.7 | 1.01 |
| list iteration, per item | 3.1 | 3.1 | 1.00 |
| attribute `obj.a`, monitored | 1.8 | 9.5 | 5.17 |
| attribute `obj.a`, not monitored | 1.8 | 9.6 | 5.27 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 8.6 | 6,567 | 770 |
| dict set existing key | 24.9 | 7,362 | 300 |
| dict `pop` | 19.0 | 5,808 | 310 |
| dict `update` of 100 keys | 1,500 | 47,725 | 31.8 |
| list `append` | 3.3 | 6,000 | 1,800 |
| list `pop()` from the end | 7.4 | 5,949 | 800 |
| list `extend` of 100 items | 60.4 | 35,364 | 590 |
| attribute write, monitored | 2.7 | 7,923 | 2,900 |
| attribute write, not monitored | 5.3 | 159 | 30.0 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 28.0 | 8,249 | 290 |
| 1,000 | 33.5 | 8,823 | 260 |
| 100,000 | 29.1 | 8,824 | 300 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 8,487 | 1.00 |
| 2 | 11,303 | 1.33 |
| 4 | 16,202 | 1.91 |
| 8 | 22,166 | 2.61 |
| 16 | 36,855 | 4.34 |
| 32 | 77,199 | 9.10 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 14.9 | 8.8 | 44.3 | 19.5 |
| 100 | 23.0 | 16.2 | 101 | 21.6 |
| 1,000 | 19.5 | 74.4 | 641 | 70.2 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 19.3 | 1.00 |
| 4 | 28.8 | 1.50 |
| 16 | 54.9 | 2.85 |
| 64 | 153 | 7.95 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 6.3 | 9.9 | 1,600 |
| 1,000 | 6.8 | 112 | 17,000 |
| 100,000 | 9.8 | 10,784 | 1,100,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 6.7 | 380 | 6.5 |
| 1,000 | 0.07 | 6.7 | 93.3 | 6.7 |
| 10,000 | 1.3 | 9.0 | 6.97 | 7.2 |
| 100,000 | 12.6 | 26.7 | 2.12 | 10.6 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 161 | 14.6 |
| 101 | 1,404 | 13.9 |
| 1,001 | 14,831 | 14.8 |
| 10,001 | 155,369 | 15.5 |
| 100 (a chain) | 1,456 | 14.6 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.6 | 1.00 | 2.6 |
| TrackedDict, defaults | 526 | 200 | 526 |
| TrackedDict, `tracking_record_init=False` | 453 | 170 | 453 |
| TrackedDict, `tracking_auto_convert=True` | 616 | 240 | 616 |
| list of 1,000 ints: plain `list` | 1.2 | 1.00 | 1.2 |
| TrackedList, defaults | 416 | 340 | 416 |
| TrackedList, `tracking_record_init=False` | 374 | 300 | 374 |
| TrackedList, `tracking_auto_convert=True` | 507 | 410 | 507 |
| dict of 1,000 small dicts: plain `dict` | 4.0 | 1.00 | 4.0 |
| TrackedDict, defaults (children stay plain) | 746 | 190 | 746 |
| TrackedDict, `tracking_auto_convert=True` | 22,708 | 5,600 | 22,708 |
| TrackedDict, auto-convert, no `init` entry | 11,257 | 2,800 | 11,257 |

The `init` entry holds the `repr` of the input; auto-convert builds a tracked container, with its own `init` entry, for every dict or list inside.

#### History memory

| Case | Bytes per write (5,000 writes) | Entries kept at the root |
| :-- | --: | --: |
| flat dict, defaults | 829 | 5,001 |
| flat dict, `tracking_max_changes=100` | 22 | 100 |
| write 8 levels down, defaults | 3,253 | 5,001 |
| write 8 levels down, `tracking_max_changes=100` | 63 | 100 |
| flat dict, `tracking_capture_snapshots=True` | 7,680 | 5,001 |
| flat dict, `tracking_capture_stack=True` | 1,986 | 5,001 |

Measured with `tracemalloc` over the writes, so it includes everything a write keeps. With a cap the figure is the growth until the cap and then zero, averaged over the run.

#### Observers

| Case | Tracked write (ns) | Compared with no observer |
| :-- | --: | --: |
| 0 no-op observers on the dict | 7,691 | 1.00 |
| 1 no-op observers on the dict | 8,452 | 1.10 |
| 10 no-op observers on the dict | 8,512 | 1.11 |
| write 4 levels down, no observer | 15,162 | 1.00 |
| write 4 levels down, observer on the root | 15,759 | 1.04 |
| write 4 levels down, observer on the written dict | 15,852 | 1.05 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 7.8 | 8.3 | 9.5 | 1.00 |
| `tracking_actor(...)` around the writes | 7.9 | 8.1 | 9.5 | 1.00 |
| `tracking_capture_stack=True` | 18.6 | 18.3 | 21.2 | 2.23 |
| `tracking_capture_snapshots=True` | 10.6 | 137 | 1,101 | 120 |
| snapshots and stack | 10.4 | 137 | 1,100 | 120 |

One write, setting an existing key, on a dict of that many items.

## Python 3.14 figures

Python 3.14.10 (CPython), Linux, 12th Gen Intel(R) Core(TM) i7-12650H; minimum of 9 repeats per case.

#### Reads

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict `d[k]` | 15.1 | 19.0 | 1.26 |
| dict `d.get(k)` | 28.1 | 34.8 | 1.24 |
| dict `k in d` | 20.3 | 25.4 | 1.25 |
| dict `len(d)` | 8.4 | 8.8 | 1.04 |
| dict iteration, per key | 6.3 | 5.8 | 0.93 |
| list `l[i]` | 9.6 | 13.5 | 1.41 |
| list `len(l)` | 8.6 | 8.7 | 1.01 |
| list iteration, per item | 3.8 | 3.6 | 0.95 |
| attribute `obj.a`, monitored | 1.7 | 7.4 | 4.50 |
| attribute `obj.a`, not monitored | 1.7 | 8.8 | 5.06 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 13.0 | 6,925 | 530 |
| dict set existing key | 24.6 | 7,867 | 320 |
| dict `pop` | 24.2 | 6,348 | 260 |
| dict `update` of 100 keys | 1,730 | 49,479 | 28.6 |
| list `append` | 5.7 | 6,509 | 1,100 |
| list `pop()` from the end | 9.1 | 6,282 | 690 |
| list `extend` of 100 items | 80.5 | 33,548 | 420 |
| attribute write, monitored | 3.4 | 8,706 | 2,500 |
| attribute write, not monitored | 3.3 | 129 | 38.7 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 24.2 | 7,842 | 320 |
| 1,000 | 25.3 | 7,771 | 310 |
| 100,000 | 24.1 | 8,304 | 350 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 8,070 | 1.00 |
| 2 | 10,156 | 1.26 |
| 4 | 14,630 | 1.81 |
| 8 | 22,478 | 2.79 |
| 16 | 38,987 | 4.83 |
| 32 | 69,841 | 8.65 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 16.3 | 8.5 | 44.7 | 19.9 |
| 100 | 21.0 | 14.7 | 93.1 | 22.5 |
| 1,000 | 28.8 | 60.3 | 614 | 53.4 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 20.0 | 1.00 |
| 4 | 30.3 | 1.51 |
| 16 | 52.9 | 2.64 |
| 64 | 142 | 7.08 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 6.1 | 9.6 | 1,600 |
| 1,000 | 6.3 | 67.8 | 11,000 |
| 100,000 | 6.6 | 6,862 | 1,000,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 6.4 | 370 | 6.2 |
| 1,000 | 0.07 | 6.4 | 96.9 | 6.5 |
| 10,000 | 1.3 | 8.3 | 6.63 | 7.0 |
| 100,000 | 14.0 | 28.1 | 2.00 | 9.2 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 154 | 14.0 |
| 101 | 1,262 | 12.5 |
| 1,001 | 11,643 | 11.6 |
| 10,001 | 139,449 | 13.9 |
| 100 (a chain) | 1,341 | 13.4 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.8 | 1.00 | 2.8 |
| TrackedDict, defaults | 450 | 160 | 450 |
| TrackedDict, `tracking_record_init=False` | 395 | 140 | 395 |
| TrackedDict, `tracking_auto_convert=True` | 535 | 190 | 535 |
| list of 1,000 ints: plain `list` | 1.3 | 1.00 | 1.3 |
| TrackedList, defaults | 359 | 280 | 359 |
| TrackedList, `tracking_record_init=False` | 323 | 250 | 323 |
| TrackedList, `tracking_auto_convert=True` | 428 | 330 | 428 |
| dict of 1,000 small dicts: plain `dict` | 3.9 | 1.00 | 3.9 |
| TrackedDict, defaults (children stay plain) | 680 | 170 | 680 |
| TrackedDict, `tracking_auto_convert=True` | 22,277 | 5,700 | 22,277 |
| TrackedDict, auto-convert, no `init` entry | 10,622 | 2,700 | 10,622 |

The `init` entry holds the `repr` of the input; auto-convert builds a tracked container, with its own `init` entry, for every dict or list inside.

#### History memory

| Case | Bytes per write (5,000 writes) | Entries kept at the root |
| :-- | --: | --: |
| flat dict, defaults | 837 | 5,001 |
| flat dict, `tracking_max_changes=100` | 22 | 100 |
| write 8 levels down, defaults | 3,261 | 5,001 |
| write 8 levels down, `tracking_max_changes=100` | 63 | 100 |
| flat dict, `tracking_capture_snapshots=True` | 7,688 | 5,001 |
| flat dict, `tracking_capture_stack=True` | 2,002 | 5,001 |

Measured with `tracemalloc` over the writes, so it includes everything a write keeps. With a cap the figure is the growth until the cap and then zero, averaged over the run.

#### Observers

| Case | Tracked write (ns) | Compared with no observer |
| :-- | --: | --: |
| 0 no-op observers on the dict | 6,908 | 1.00 |
| 1 no-op observers on the dict | 6,985 | 1.01 |
| 10 no-op observers on the dict | 7,498 | 1.09 |
| write 4 levels down, no observer | 14,659 | 1.00 |
| write 4 levels down, observer on the root | 15,495 | 1.06 |
| write 4 levels down, observer on the written dict | 15,066 | 1.03 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 7.6 | 8.0 | 8.8 | 1.00 |
| `tracking_actor(...)` around the writes | 7.8 | 7.8 | 8.7 | 1.00 |
| `tracking_capture_stack=True` | 18.1 | 17.8 | 19.5 | 2.22 |
| `tracking_capture_snapshots=True` | 10.0 | 92.1 | 888 | 100 |
| snapshots and stack | 9.9 | 92.0 | 876 | 99.9 |

One write, setting an existing key, on a dict of that many items.
