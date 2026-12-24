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
  about 1.5 times as long on 3.12 and 1.1 to 1.35 times as long on 3.14; `l[i]` takes about
  twice as long (3.12) and 1.35 times as long (3.14). In absolute terms that is 1 to 11 ns more
  per read. A monitored or unmonitored `TrackedAttr` attribute read costs 5 to 7 ns more than a
  plain one, which itself takes 1 to 3 ns. The likely cause for the container reads is that the
  interpreter's fast paths apply to exact `dict` and `list` only; this was not measured
  separately.
- **A write costs 6 to 8 microseconds**, several hundred to a few thousand times a plain write, because it
  builds and stores a change-log entry. The cost does not depend on how many items the
  container holds.
- **A write costs more the deeper it is.** Each ancestor records a view of the entry, so a write 8
  levels down costs about 2.8 times a write at the root and one 32 levels down 8 to 9 times.
- **Some costs grow with the size of what is written**: storing a child, overwriting a large
  value and taking a snapshot all render the value into text, so they grow in proportion to its
  size. Locking and unlocking a tree takes 13 to 15 microseconds per container.
- **History grows without bound by default**: about 0.8 kB per write to a flat dict.
  `tracking_max_changes` caps it.

## How the figures were taken

- `scripts/benchmark.py` times each case with `time.perf_counter` and reports the **minimum of
  9 repeats**, with the garbage collector off. Other load on the machine can add to a
  repeat but not take from it, so the minimum is the figure least affected by it. The machine
  was not idle, and whole runs differed by up to a third in the slowest rows; the ratios
  between rows of one table are steadier than the absolute numbers.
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
| Write at depth n | n: each ancestor records a view of the entry | about 2 microseconds more per level; depth 32 is 8 to 9 times depth 1 |
| Store a tracked child | the depth of the receiving container (each ancestor records a view) and the size of the child (its `repr` is recorded) | a 1-item child 64 levels down is about 7 times the cost at depth 1; a 1,000-item child costs about 65 to 70 microseconds |
| Store a plain dict with `tracking_auto_convert=True` | the size of the dict: every inner dict or list becomes a tracked container | 1,000 items: 0.6 to 0.7 ms |
| Overwrite a large value | the size of the old and the new value: both are rendered | a 1,000-item list about 85 to 95 microseconds; 100,000 items 8 to 9 ms |
| `pop(0)` on a list | the length of the list, as for a plain list, on top of a fixed cost | the fixed cost is about 6 microseconds; at 100,000 items the tracked `pop(0)` is about twice a plain one |
| `tracking_lock()` and `tracking_unlock()` | the number of containers in the tree | 13 to 15 microseconds per container: 10,000 containers take about 0.14 s |
| Construct from existing items | the number of items, and with auto-convert the number of nested containers | 1,000 ints: about 0.35 to 0.52 ms; 1,000 small dicts with auto-convert: 21 to 22 ms |
| Keep the history | the number of writes, times the number of containers a write reaches | about 0.8 kB per flat write, about 3.3 kB per write 8 levels down; a cap of 100 keeps it near 22 bytes per write over 5,000 writes |
| Observers | the number of observers, slightly | 10 no-op observers add under 10% |
| `tracking_capture_snapshots=True` | the size of the container: before and after are rendered | 10,000 items: about 0.9 to 1.3 ms per write, 100 to 150 times the default |
| `tracking_capture_stack=True` | nothing that grows | 2.2 to 2.5 times the default write |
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
| dict `d[k]` | 15.7 | 23.4 | 1.49 |
| dict `d.get(k)` | 20.3 | 31.3 | 1.54 |
| dict `k in d` | 17.5 | 25.2 | 1.44 |
| dict `len(d)` | 11.9 | 10.9 | 0.92 |
| dict iteration, per key | 4.8 | 4.8 | 0.99 |
| list `l[i]` | 9.9 | 20.7 | 2.08 |
| list `len(l)` | 12.0 | 10.2 | 0.85 |
| list iteration, per item | 2.9 | 3.0 | 1.01 |
| attribute `obj.a`, monitored | 1.1 | 8.2 | 7.50 |
| attribute `obj.a`, not monitored | 1.1 | 8.3 | 7.44 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 7.8 | 6,248 | 800 |
| dict set existing key | 25.4 | 6,822 | 270 |
| dict `pop` | 19.9 | 5,735 | 290 |
| dict `update` of 100 keys | 1,421 | 46,722 | 32.9 |
| list `append` | 3.4 | 6,218 | 1,800 |
| list `pop()` from the end | 8.1 | 5,898 | 730 |
| list `extend` of 100 items | 63.7 | 33,256 | 520 |
| attribute write, monitored | 3.0 | 8,029 | 2,600 |
| attribute write, not monitored | 3.1 | 170 | 54.5 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 28.6 | 7,355 | 260 |
| 1,000 | 28.5 | 7,280 | 260 |
| 100,000 | 26.7 | 7,091 | 270 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 7,105 | 1.00 |
| 2 | 9,358 | 1.32 |
| 4 | 13,591 | 1.91 |
| 8 | 20,294 | 2.86 |
| 16 | 34,944 | 4.92 |
| 32 | 63,821 | 8.98 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 14.2 | 8.1 | 38.2 | 18.1 |
| 100 | 17.7 | 14.4 | 89.5 | 21.8 |
| 1,000 | 21.3 | 76.6 | 616 | 70.4 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 17.6 | 1.00 |
| 4 | 26.3 | 1.50 |
| 16 | 47.2 | 2.69 |
| 64 | 131 | 7.44 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 5.6 | 9.7 | 1,700 |
| 1,000 | 5.8 | 94.4 | 16,000 |
| 100,000 | 6.6 | 8,945 | 1,400,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 6.2 | 390 | 5.9 |
| 1,000 | 0.07 | 6.1 | 93.2 | 6.2 |
| 10,000 | 1.2 | 7.5 | 6.47 | 5.9 |
| 100,000 | 12.3 | 26.6 | 2.16 | 9.7 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 159 | 14.4 |
| 101 | 1,341 | 13.3 |
| 1,001 | 13,615 | 13.6 |
| 10,001 | 141,803 | 14.2 |
| 100 (a chain) | 1,363 | 13.6 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.4 | 1.00 | 2.4 |
| TrackedDict, defaults | 518 | 210 | 518 |
| TrackedDict, `tracking_record_init=False` | 431 | 180 | 431 |
| TrackedDict, `tracking_auto_convert=True` | 599 | 250 | 599 |
| list of 1,000 ints: plain `list` | 1.2 | 1.00 | 1.2 |
| TrackedList, defaults | 394 | 340 | 394 |
| TrackedList, `tracking_record_init=False` | 355 | 310 | 355 |
| TrackedList, `tracking_auto_convert=True` | 474 | 410 | 474 |
| dict of 1,000 small dicts: plain `dict` | 3.5 | 1.00 | 3.5 |
| TrackedDict, defaults (children stay plain) | 714 | 200 | 714 |
| TrackedDict, `tracking_auto_convert=True` | 21,042 | 6,000 | 21,042 |
| TrackedDict, auto-convert, no `init` entry | 10,061 | 2,900 | 10,061 |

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
| 0 no-op observers on the dict | 7,470 | 1.00 |
| 1 no-op observers on the dict | 7,769 | 1.04 |
| 10 no-op observers on the dict | 7,999 | 1.07 |
| write 4 levels down, no observer | 14,526 | 1.00 |
| write 4 levels down, observer on the root | 15,286 | 1.05 |
| write 4 levels down, observer on the written dict | 15,076 | 1.04 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 7.5 | 8.1 | 8.8 | 1.00 |
| `tracking_actor(...)` around the writes | 8.0 | 7.9 | 8.7 | 1.00 |
| `tracking_capture_stack=True` | 17.7 | 17.4 | 19.2 | 2.19 |
| `tracking_capture_snapshots=True` | 10.1 | 132 | 1,278 | 150 |
| snapshots and stack | 20.8 | 141 | 1,316 | 150 |

One write, setting an existing key, on a dict of that many items.

Finished in 26 s.

## Python 3.14 figures

Python 3.14.10 (CPython), Linux, 12th Gen Intel(R) Core(TM) i7-12650H; minimum of 9 repeats per case.

#### Reads

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict `d[k]` | 17.1 | 18.2 | 1.07 |
| dict `d.get(k)` | 22.4 | 29.2 | 1.30 |
| dict `k in d` | 18.1 | 24.5 | 1.35 |
| dict `len(d)` | 8.8 | 8.6 | 0.98 |
| dict iteration, per key | 5.3 | 5.3 | 1.00 |
| list `l[i]` | 9.9 | 13.2 | 1.34 |
| list `len(l)` | 8.5 | 8.6 | 1.00 |
| list iteration, per item | 3.7 | 3.2 | 0.85 |
| attribute `obj.a`, monitored | 2.9 | 8.5 | 2.89 |
| attribute `obj.a`, not monitored | 2.9 | 8.2 | 2.80 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 11.4 | 6,330 | 560 |
| dict set existing key | 22.7 | 7,197 | 320 |
| dict `pop` | 21.2 | 5,859 | 280 |
| dict `update` of 100 keys | 1,500 | 47,086 | 31.4 |
| list `append` | 5.4 | 5,898 | 1,100 |
| list `pop()` from the end | 9.2 | 5,955 | 640 |
| list `extend` of 100 items | 91.3 | 31,822 | 350 |
| attribute write, monitored | 2.9 | 8,030 | 2,700 |
| attribute write, not monitored | 3.8 | 134 | 35.5 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 24.3 | 7,246 | 300 |
| 1,000 | 23.7 | 7,256 | 310 |
| 100,000 | 28.0 | 7,303 | 260 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 7,333 | 1.00 |
| 2 | 9,360 | 1.28 |
| 4 | 13,763 | 1.88 |
| 8 | 20,724 | 2.83 |
| 16 | 34,669 | 4.73 |
| 32 | 60,581 | 8.26 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 14.5 | 8.0 | 41.4 | 21.8 |
| 100 | 22.5 | 14.6 | 104 | 26.4 |
| 1,000 | 26.6 | 75.2 | 683 | 65.3 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 20.6 | 1.00 |
| 4 | 31.8 | 1.54 |
| 16 | 56.3 | 2.73 |
| 64 | 145 | 7.03 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 7.7 | 10.4 | 1,400 |
| 1,000 | 7.6 | 84.5 | 11,000 |
| 100,000 | 9.9 | 8,143 | 820,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 7.0 | 380 | 6.5 |
| 1,000 | 0.08 | 6.8 | 87.9 | 6.8 |
| 10,000 | 1.3 | 8.3 | 6.58 | 7.2 |
| 100,000 | 14.5 | 28.9 | 1.99 | 9.0 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 159 | 14.4 |
| 101 | 1,341 | 13.3 |
| 1,001 | 13,678 | 13.7 |
| 10,001 | 134,097 | 13.4 |
| 100 (a chain) | 1,308 | 13.1 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.6 | 1.00 | 2.6 |
| TrackedDict, defaults | 465 | 180 | 465 |
| TrackedDict, `tracking_record_init=False` | 422 | 170 | 422 |
| TrackedDict, `tracking_auto_convert=True` | 536 | 210 | 536 |
| list of 1,000 ints: plain `list` | 1.3 | 1.00 | 1.3 |
| TrackedList, defaults | 352 | 270 | 352 |
| TrackedList, `tracking_record_init=False` | 326 | 250 | 326 |
| TrackedList, `tracking_auto_convert=True` | 419 | 320 | 419 |
| dict of 1,000 small dicts: plain `dict` | 3.9 | 1.00 | 3.9 |
| TrackedDict, defaults (children stay plain) | 695 | 180 | 695 |
| TrackedDict, `tracking_auto_convert=True` | 22,400 | 5,800 | 22,400 |
| TrackedDict, auto-convert, no `init` entry | 10,359 | 2,700 | 10,359 |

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
| 0 no-op observers on the dict | 7,425 | 1.00 |
| 1 no-op observers on the dict | 8,116 | 1.09 |
| 10 no-op observers on the dict | 8,010 | 1.08 |
| write 4 levels down, no observer | 14,471 | 1.00 |
| write 4 levels down, observer on the root | 15,079 | 1.04 |
| write 4 levels down, observer on the written dict | 15,870 | 1.10 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 7.4 | 7.9 | 8.9 | 1.00 |
| `tracking_actor(...)` around the writes | 7.8 | 7.8 | 8.8 | 0.99 |
| `tracking_capture_stack=True` | 18.3 | 18.1 | 19.9 | 2.25 |
| `tracking_capture_snapshots=True` | 10.2 | 90.6 | 892 | 100 |
| snapshots and stack | 21.2 | 102 | 871 | 98.2 |

One write, setting an existing key, on a dict of that many items.

Finished in 25 s.
