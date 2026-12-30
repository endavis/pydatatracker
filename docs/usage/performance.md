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
  about 1.5 times as long on 3.12 and 1.15 to 1.35 times as long on 3.14; `l[i]` takes about
  1.9 times as long (3.12) and 1.35 times as long (3.14). In absolute terms that is 2 to 10 ns
  more per read. A monitored or unmonitored `TrackedAttr` attribute read costs 5 to 8 ns more than
  a plain one, which itself takes 2 ns. The likely cause for the container reads is that the
  interpreter's fast paths apply to exact `dict` and `list` only; this was not measured
  separately.
- **A write costs 4 to 5.5 microseconds**, a few hundred to about 2,000 times a plain write, because it
  builds and stores a change-log entry. The cost does not depend on how many items the
  container holds.
- **A write costs more the deeper it is.** Each ancestor records a view of the entry, so a write 8
  levels down costs about 3.5 times a write at the root and one 32 levels down about 12 times.
- **Some costs grow with the size of what is written**: storing a child, overwriting a large
  value and taking a snapshot all render the value into text, so they grow in proportion to its
  size. Locking and unlocking a tree takes 12 to 15 microseconds per container.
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
| Write at depth n | n: each ancestor records a view of the entry | about 2 microseconds more per level; depth 32 is about 12 times depth 1 |
| Store a tracked child | the depth of the receiving container (each ancestor records a view) and the size of the child (its `repr` is recorded) | a 1-item child 64 levels down is about 9 to 10 times the cost at depth 1; a 1,000-item child costs about 55 to 75 microseconds |
| Store a plain dict with `tracking_auto_convert=True` | the size of the dict: every inner dict or list becomes a tracked container | 1,000 items: 0.6 to 0.7 ms |
| Overwrite a large value | the size of the old and the new value: both are rendered | a 1,000-item list about 78 to 106 microseconds; 100,000 items 7.5 to 10 ms |
| `pop(0)` on a list | the length of the list, as for a plain list, on top of a fixed cost | the fixed cost is about 5 microseconds; at 100,000 items the tracked `pop(0)` is 1.7 to 2 times a plain one |
| `tracking_lock()` and `tracking_unlock()` | the number of containers in the tree | 12 to 15 microseconds per container: 10,000 containers take 0.13 to 0.14 s |
| Construct from existing items | the number of items, and with auto-convert the number of nested containers | 1,000 ints: about 0.34 to 0.54 ms; 1,000 small dicts with auto-convert: 21 ms |
| Keep the history | the number of writes, times the number of containers a write reaches | about 0.8 kB per flat write, about 3.3 kB per write 8 levels down; a cap of 100 keeps it near 20 bytes per write over 5,000 writes |
| Observers | whether the container has one, then hardly the number: a write with no observer and no parent skips delivery | the first no-op observer adds about 30% (1.6 microseconds); 10 add about the same |
| `tracking_capture_snapshots=True` | the size of the container: before and after are rendered | 10,000 items: about 0.7 to 1.2 ms per write, 140 to 200 times the default |
| `tracking_capture_stack=True` | nothing that grows | 2.6 to 2.7 times the default write |
| `tracking_actor(...)` | nothing | within 10% of the default write |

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
| dict `d[k]` | 15.9 | 23.5 | 1.48 |
| dict `d.get(k)` | 20.3 | 29.4 | 1.45 |
| dict `k in d` | 15.7 | 23.2 | 1.47 |
| dict `len(d)` | 10.7 | 11.1 | 1.04 |
| dict iteration, per key | 4.8 | 4.8 | 1.00 |
| list `l[i]` | 10.8 | 20.7 | 1.92 |
| list `len(l)` | 12.3 | 12.3 | 1.00 |
| list iteration, per item | 3.0 | 3.2 | 1.06 |
| attribute `obj.a`, monitored | 1.8 | 10.2 | 5.80 |
| attribute `obj.a`, not monitored | 1.8 | 10.2 | 5.84 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 8.4 | 4,405 | 520 |
| dict set existing key | 23.1 | 5,036 | 220 |
| dict `pop` | 18.7 | 4,976 | 270 |
| dict `update` of 100 keys | 1,449 | 47,281 | 32.6 |
| list `append` | 3.2 | 4,357 | 1,400 |
| list `pop()` from the end | 7.3 | 4,929 | 670 |
| list `extend` of 100 items | 58.2 | 33,513 | 580 |
| attribute write, monitored | 2.6 | 5,195 | 2,000 |
| attribute write, not monitored | 2.5 | 172 | 70.1 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 28.4 | 5,292 | 190 |
| 1,000 | 28.1 | 5,447 | 190 |
| 100,000 | 29.0 | 5,189 | 180 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 5,073 | 1.00 |
| 2 | 8,059 | 1.59 |
| 4 | 11,819 | 2.33 |
| 8 | 18,711 | 3.69 |
| 16 | 32,785 | 6.46 |
| 32 | 61,101 | 12.0 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 14.1 | 6.4 | 37.4 | 13.1 |
| 100 | 18.4 | 12.5 | 88.0 | 17.9 |
| 1,000 | 20.8 | 83.7 | 711 | 74.0 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 13.8 | 1.00 |
| 4 | 26.6 | 1.92 |
| 16 | 50.6 | 3.67 |
| 64 | 145 | 10.5 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 6.0 | 8.2 | 1,400 |
| 1,000 | 5.7 | 106 | 19,000 |
| 100,000 | 9.0 | 10,305 | 1,200,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 4.9 | 270 | 5.1 |
| 1,000 | 0.08 | 5.1 | 67.6 | 5.2 |
| 10,000 | 1.2 | 6.7 | 5.44 | 5.2 |
| 100,000 | 12.2 | 25.1 | 2.06 | 6.9 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 164 | 14.9 |
| 101 | 1,324 | 13.1 |
| 1,001 | 13,753 | 13.7 |
| 10,001 | 143,573 | 14.4 |
| 100 (a chain) | 1,374 | 13.7 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.4 | 1.00 | 2.4 |
| TrackedDict, defaults | 535 | 220 | 535 |
| TrackedDict, `tracking_record_init=False` | 439 | 180 | 439 |
| TrackedDict, `tracking_auto_convert=True` | 613 | 250 | 613 |
| list of 1,000 ints: plain `list` | 1.2 | 1.00 | 1.2 |
| TrackedList, defaults | 392 | 330 | 392 |
| TrackedList, `tracking_record_init=False` | 362 | 310 | 362 |
| TrackedList, `tracking_auto_convert=True` | 479 | 400 | 479 |
| dict of 1,000 small dicts: plain `dict` | 3.7 | 1.00 | 3.7 |
| TrackedDict, defaults (children stay plain) | 731 | 200 | 731 |
| TrackedDict, `tracking_auto_convert=True` | 21,276 | 5,700 | 21,276 |
| TrackedDict, auto-convert, no `init` entry | 10,359 | 2,800 | 10,359 |

The `init` entry holds the `repr` of the input; auto-convert builds a tracked container, with its own `init` entry, for every dict or list inside.

#### History memory

| Case | Bytes per write (5,000 writes) | Entries kept at the root |
| :-- | --: | --: |
| flat dict, defaults | 827 | 5,001 |
| flat dict, `tracking_max_changes=100` | 20 | 100 |
| write 8 levels down, defaults | 3,253 | 5,001 |
| write 8 levels down, `tracking_max_changes=100` | 63 | 100 |
| flat dict, `tracking_capture_snapshots=True` | 7,680 | 5,001 |
| flat dict, `tracking_capture_stack=True` | 1,990 | 5,001 |

Measured with `tracemalloc` over the writes, so it includes everything a write keeps. With a cap the figure is the growth until the cap and then zero, averaged over the run.

#### Observers

| Case | Tracked write (ns) | Compared with no observer |
| :-- | --: | --: |
| 0 no-op observers on the dict | 5,389 | 1.00 |
| 1 no-op observers on the dict | 7,093 | 1.32 |
| 10 no-op observers on the dict | 7,095 | 1.32 |
| write 4 levels down, no observer | 13,557 | 1.00 |
| write 4 levels down, observer on the root | 13,736 | 1.01 |
| write 4 levels down, observer on the written dict | 13,891 | 1.02 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 5.4 | 5.8 | 6.1 | 1.00 |
| `tracking_actor(...)` around the writes | 5.4 | 5.7 | 6.2 | 1.01 |
| `tracking_capture_stack=True` | 15.1 | 15.4 | 16.1 | 2.63 |
| `tracking_capture_snapshots=True` | 7.9 | 127 | 1,226 | 200 |
| snapshots and stack | 17.7 | 138 | 1,265 | 210 |

One write, setting an existing key, on a dict of that many items.

Finished in 26 s.

## Python 3.14 figures

Python 3.14.10 (CPython), Linux, 12th Gen Intel(R) Core(TM) i7-12650H; minimum of 9 repeats per case.

#### Reads

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict `d[k]` | 15.9 | 18.4 | 1.16 |
| dict `d.get(k)` | 22.2 | 29.2 | 1.32 |
| dict `k in d` | 17.0 | 22.5 | 1.32 |
| dict `len(d)` | 7.2 | 7.0 | 0.97 |
| dict iteration, per key | 4.8 | 5.0 | 1.04 |
| list `l[i]` | 8.8 | 11.9 | 1.36 |
| list `len(l)` | 7.0 | 6.9 | 0.99 |
| list iteration, per item | 2.9 | 2.8 | 0.98 |
| attribute `obj.a`, monitored | 1.9 | 7.2 | 3.71 |
| attribute `obj.a`, not monitored | 1.9 | 8.6 | 4.41 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 10.9 | 4,722 | 430 |
| dict set existing key | 23.6 | 5,357 | 230 |
| dict `pop` | 21.4 | 4,255 | 200 |
| dict `update` of 100 keys | 1,482 | 43,203 | 29.2 |
| list `append` | 5.2 | 3,978 | 760 |
| list `pop()` from the end | 9.5 | 4,196 | 440 |
| list `extend` of 100 items | 84.5 | 27,360 | 320 |
| attribute write, monitored | 3.3 | 5,345 | 1,600 |
| attribute write, not monitored | 2.8 | 123 | 43.9 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 24.1 | 5,298 | 220 |
| 1,000 | 26.2 | 4,982 | 190 |
| 100,000 | 22.8 | 5,509 | 240 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 5,194 | 1.00 |
| 2 | 8,532 | 1.64 |
| 4 | 12,036 | 2.32 |
| 8 | 18,231 | 3.51 |
| 16 | 31,179 | 6.00 |
| 32 | 64,104 | 12.3 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 15.3 | 7.0 | 39.4 | 15.8 |
| 100 | 20.8 | 12.3 | 93.5 | 20.7 |
| 1,000 | 24.1 | 66.9 | 626 | 55.3 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 15.1 | 1.00 |
| 4 | 27.8 | 1.84 |
| 16 | 49.7 | 3.30 |
| 64 | 133 | 8.83 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 6.3 | 7.9 | 1,300 |
| 1,000 | 6.1 | 77.8 | 13,000 |
| 100,000 | 9.8 | 7,564 | 770,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 4.5 | 270 | 4.4 |
| 1,000 | 0.06 | 4.5 | 72.1 | 4.5 |
| 10,000 | 1.2 | 6.2 | 5.36 | 5.1 |
| 100,000 | 14.7 | 24.5 | 1.66 | 6.6 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 145 | 13.1 |
| 101 | 1,245 | 12.3 |
| 1,001 | 12,340 | 12.3 |
| 10,001 | 125,258 | 12.5 |
| 100 (a chain) | 1,280 | 12.8 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.5 | 1.00 | 2.5 |
| TrackedDict, defaults | 460 | 190 | 460 |
| TrackedDict, `tracking_record_init=False` | 385 | 160 | 385 |
| TrackedDict, `tracking_auto_convert=True` | 523 | 210 | 523 |
| list of 1,000 ints: plain `list` | 1.3 | 1.00 | 1.3 |
| TrackedList, defaults | 340 | 260 | 340 |
| TrackedList, `tracking_record_init=False` | 305 | 230 | 305 |
| TrackedList, `tracking_auto_convert=True` | 414 | 310 | 414 |
| dict of 1,000 small dicts: plain `dict` | 3.6 | 1.00 | 3.6 |
| TrackedDict, defaults (children stay plain) | 634 | 180 | 634 |
| TrackedDict, `tracking_auto_convert=True` | 21,206 | 5,900 | 21,206 |
| TrackedDict, auto-convert, no `init` entry | 10,528 | 2,900 | 10,528 |

The `init` entry holds the `repr` of the input; auto-convert builds a tracked container, with its own `init` entry, for every dict or list inside.

#### History memory

| Case | Bytes per write (5,000 writes) | Entries kept at the root |
| :-- | --: | --: |
| flat dict, defaults | 835 | 5,001 |
| flat dict, `tracking_max_changes=100` | 20 | 100 |
| write 8 levels down, defaults | 3,261 | 5,001 |
| write 8 levels down, `tracking_max_changes=100` | 63 | 100 |
| flat dict, `tracking_capture_snapshots=True` | 7,688 | 5,001 |
| flat dict, `tracking_capture_stack=True` | 2,006 | 5,001 |

Measured with `tracemalloc` over the writes, so it includes everything a write keeps. With a cap the figure is the growth until the cap and then zero, averaged over the run.

#### Observers

| Case | Tracked write (ns) | Compared with no observer |
| :-- | --: | --: |
| 0 no-op observers on the dict | 5,496 | 1.00 |
| 1 no-op observers on the dict | 7,060 | 1.28 |
| 10 no-op observers on the dict | 7,128 | 1.30 |
| write 4 levels down, no observer | 12,817 | 1.00 |
| write 4 levels down, observer on the root | 13,830 | 1.08 |
| write 4 levels down, observer on the written dict | 12,831 | 1.00 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 5.1 | 5.4 | 5.2 | 1.00 |
| `tracking_actor(...)` around the writes | 5.2 | 5.4 | 5.6 | 1.09 |
| `tracking_capture_stack=True` | 14.4 | 13.8 | 13.8 | 2.67 |
| `tracking_capture_snapshots=True` | 6.6 | 74.6 | 734 | 140 |
| snapshots and stack | 15.4 | 81.9 | 754 | 150 |

One write, setting an existing key, on a dict of that many items.

Finished in 23 s.
