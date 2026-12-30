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
  about 1.5 times as long on 3.12 and 1.05 to 1.4 times as long on 3.14; `l[i]` takes about
  1.9 times as long (3.12) and 1.05 times as long (3.14). In absolute terms that is 1 to 10 ns
  more per read. A monitored or unmonitored `TrackedAttr` attribute read costs 5 to 8 ns more than
  a plain one, which itself takes 2 to 3 ns. The likely cause for the container reads is that the
  interpreter's fast paths apply to exact `dict` and `list` only; this was not measured
  separately.
- **A write costs 4 to 5 microseconds**, a few hundred to about 2,000 times a plain write, because it
  builds and stores a change-log entry. The cost does not depend on how many items the
  container holds.
- **A write costs more the deeper it is.** Each ancestor records a view of the entry, so a write 8
  levels down costs about 4 times a write at the root and one 32 levels down 11 to 13 times.
- **Some costs grow with the size of what is written**: storing a child, overwriting a large
  value and taking a snapshot all render the value into text, so they grow in proportion to its
  size. Locking and unlocking a tree takes 10 to 13 microseconds per container.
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
| Write at depth n | n: each ancestor records a view of the entry | about 2 microseconds more per level; depth 32 is 11 to 13 times depth 1 |
| Store a tracked child | the depth of the receiving container (each ancestor records a view) and the size of the child (its `repr` is recorded) | a 1-item child 64 levels down is 8 to 10 times the cost at depth 1; a 1,000-item child costs about 50 to 83 microseconds |
| Store a plain dict with `tracking_auto_convert=True` | the size of the dict: every inner dict or list becomes a tracked container | 1,000 items: 0.12 to 0.16 ms |
| Overwrite a large value | the size of the old and the new value: both are rendered | a 1,000-item list about 72 to 105 microseconds; 100,000 items 6.9 to 9.1 ms |
| `pop(0)` on a list | the length of the list, as for a plain list, on top of a fixed cost | the fixed cost is about 4 microseconds; at 100,000 items the tracked `pop(0)` is 1.5 to 1.7 times a plain one |
| `tracking_lock()` and `tracking_unlock()` | the number of containers in the tree | 10 to 13 microseconds per container: 10,000 containers take 0.12 to 0.13 s |
| Construct from existing items | the number of items, and with auto-convert the number of nested containers | 1,000 ints: about 36 to 77 microseconds (a dict is 56 to 77, a list 36 to 44); 1,000 small dicts with auto-convert: 16 ms |
| Keep the history | the number of writes, times the number of containers a write reaches | about 0.8 kB per flat write, about 3.3 kB per write 8 levels down; a cap of 100 keeps it near 20 bytes per write over 5,000 writes |
| Observers | whether the container has one, then hardly the number: a write with no observer and no parent skips delivery | the first no-op observer adds 20 to 30% (1.1 to 1.5 microseconds); 10 add about the same |
| `tracking_capture_snapshots=True` | the size of the container: before and after are rendered | 10,000 items: about 0.75 to 1.4 ms per write, 150 to 220 times the default |
| `tracking_capture_stack=True` | nothing that grows | 2.7 to 2.9 times the default write |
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

Python 3.12.12 (CPython), Linux, 12th Gen Intel(R) Core(TM) i7-12650H; minimum of 9 repeats per case

#### Reads

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict `d[k]` | 15.8 | 23.4 | 1.47 |
| dict `d.get(k)` | 20.4 | 31.2 | 1.53 |
| dict `k in d` | 17.6 | 25.4 | 1.45 |
| dict `len(d)` | 12.0 | 11.8 | 0.98 |
| dict iteration, per key | 4.7 | 4.8 | 1.01 |
| list `l[i]` | 10.7 | 20.8 | 1.94 |
| list `len(l)` | 11.5 | 12.3 | 1.07 |
| list iteration, per item | 3.1 | 3.1 | 0.99 |
| attribute `obj.a`, monitored | 1.8 | 9.5 | 5.26 |
| attribute `obj.a`, not monitored | 2.2 | 10.3 | 4.73 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 8.6 | 4,292 | 500 |
| dict set existing key | 24.8 | 4,935 | 200 |
| dict `pop` | 18.6 | 3,919 | 210 |
| dict `update` of 100 keys | 1,509 | 46,522 | 30.8 |
| list `append` | 3.0 | 3,864 | 1,300 |
| list `pop()` from the end | 7.2 | 4,075 | 570 |
| list `extend` of 100 items | 61.3 | 32,466 | 530 |
| attribute write, monitored | 2.5 | 4,748 | 1,900 |
| attribute write, not monitored | 2.7 | 168 | 61.7 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 28.1 | 4,852 | 170 |
| 1,000 | 26.9 | 4,864 | 180 |
| 100,000 | 28.9 | 4,883 | 170 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 4,784 | 1.00 |
| 2 | 8,155 | 1.70 |
| 4 | 12,201 | 2.55 |
| 8 | 18,783 | 3.93 |
| 16 | 34,347 | 7.18 |
| 32 | 63,360 | 13.2 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 13.8 | 6.4 | 25.8 | 13.8 |
| 100 | 18.7 | 12.9 | 38.6 | 18.2 |
| 1,000 | 25.4 | 82.7 | 159 | 66.3 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 13.3 | 1.00 |
| 4 | 25.8 | 1.94 |
| 16 | 48.3 | 3.62 |
| 64 | 137 | 10.3 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 5.8 | 8.2 | 1,400 |
| 1,000 | 6.2 | 105 | 17,000 |
| 100,000 | 19.4 | 9,125 | 470,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 4.2 | 270 | 4.0 |
| 1,000 | 0.07 | 4.2 | 60.8 | 4.1 |
| 10,000 | 1.2 | 5.2 | 4.46 | 4.0 |
| 100,000 | 12.2 | 18.1 | 1.48 | 4.9 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 127 | 11.6 |
| 101 | 1,061 | 10.5 |
| 1,001 | 10,732 | 10.7 |
| 10,001 | 128,154 | 12.8 |
| 100 (a chain) | 1,190 | 11.9 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.5 | 1.00 | 2.5 |
| TrackedDict, defaults | 77.4 | 31.1 | 77.4 |
| TrackedDict, `tracking_record_init=False` | 17.1 | 6.88 | 17.1 |
| TrackedDict, `tracking_auto_convert=True` | 88.3 | 35.5 | 88.3 |
| list of 1,000 ints: plain `list` | 1.2 | 1.00 | 1.2 |
| TrackedList, defaults | 44.4 | 36.5 | 44.4 |
| TrackedList, `tracking_record_init=False` | 12.0 | 9.86 | 12.0 |
| TrackedList, `tracking_auto_convert=True` | 43.7 | 35.9 | 43.7 |
| dict of 1,000 small dicts: plain `dict` | 3.7 | 1.00 | 3.7 |
| TrackedDict, defaults (children stay plain) | 792 | 210 | 792 |
| TrackedDict, `tracking_auto_convert=True` | 16,871 | 4,500 | 16,871 |
| TrackedDict, auto-convert, no `init` entry | 10,408 | 2,800 | 10,408 |

The `init` entry holds the `repr` of the input; auto-convert builds a tracked container, with its own `init` entry, for every dict or list inside.

#### History memory

| Case | Bytes per write (5,000 writes) | Entries kept at the root |
| :-- | --: | --: |
| flat dict, defaults | 827 | 5,001 |
| flat dict, `tracking_max_changes=100` | 20 | 100 |
| write 8 levels down, defaults | 3,253 | 5,001 |
| write 8 levels down, `tracking_max_changes=100` | 63 | 100 |
| flat dict, `tracking_capture_snapshots=True` | 7,680 | 5,001 |
| flat dict, `tracking_capture_stack=True` | 2,026 | 5,001 |

Measured with `tracemalloc` over the writes, so it includes everything a write keeps. With a cap the figure is the growth until the cap and then zero, averaged over the run.

#### Observers

| Case | Tracked write (ns) | Compared with no observer |
| :-- | --: | --: |
| 0 no-op observers on the dict | 4,872 | 1.00 |
| 1 no-op observers on the dict | 6,329 | 1.30 |
| 10 no-op observers on the dict | 6,340 | 1.30 |
| write 4 levels down, no observer | 12,147 | 1.00 |
| write 4 levels down, observer on the root | 12,559 | 1.03 |
| write 4 levels down, observer on the written dict | 12,655 | 1.04 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 4.9 | 4.9 | 6.1 | 1.00 |
| `tracking_actor(...)` around the writes | 4.9 | 4.9 | 6.0 | 0.99 |
| `tracking_capture_stack=True` | 13.9 | 14.0 | 16.4 | 2.70 |
| `tracking_capture_snapshots=True` | 7.1 | 114 | 1,357 | 220 |
| snapshots and stack | 16.0 | 124 | 1,406 | 230 |

One write, setting an existing key, on a dict of that many items.

Finished in 21 s.

## Python 3.14 figures

Python 3.14.10 (CPython), Linux, 12th Gen Intel(R) Core(TM) i7-12650H; minimum of 9 repeats per case

#### Reads

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict `d[k]` | 17.2 | 18.4 | 1.07 |
| dict `d.get(k)` | 21.7 | 28.8 | 1.33 |
| dict `k in d` | 17.7 | 24.9 | 1.41 |
| dict `len(d)` | 8.8 | 8.6 | 0.98 |
| dict iteration, per key | 5.3 | 5.3 | 1.00 |
| list `l[i]` | 13.1 | 13.6 | 1.04 |
| list `len(l)` | 8.5 | 8.7 | 1.02 |
| list iteration, per item | 3.2 | 3.2 | 0.99 |
| attribute `obj.a`, monitored | 2.9 | 8.4 | 2.90 |
| attribute `obj.a`, not monitored | 2.9 | 9.0 | 3.10 |

A container of 1,000 items; one read per step, the empty loop's cost taken off except for the iteration rows.

#### Flat writes

| Operation | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| dict set new key | 11.7 | 4,439 | 380 |
| dict set existing key | 22.8 | 5,142 | 230 |
| dict `pop` | 20.8 | 4,187 | 200 |
| dict `update` of 100 keys | 1,505 | 44,034 | 29.3 |
| list `append` | 6.5 | 3,939 | 600 |
| list `pop()` from the end | 9.3 | 4,316 | 470 |
| list `extend` of 100 items | 84.4 | 29,695 | 350 |
| attribute write, monitored | 2.9 | 4,771 | 1,600 |
| attribute write, not monitored | 3.2 | 130 | 41.1 |

Default options. Each repeat starts from a fresh container (1,000 items for the existing-key, `pop` and `pop()` rows).

#### A write against the size of the container

| Items in the dict | Plain (ns) | Tracked (ns) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 25.3 | 4,917 | 190 |
| 1,000 | 24.2 | 5,156 | 210 |
| 100,000 | 24.6 | 5,193 | 210 |

Setting an existing key to a new value. The cost does not grow with the size.

#### A write against its depth

| Depth of the written dict | Tracked write (ns) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 5,193 | 1.00 |
| 2 | 8,356 | 1.61 |
| 4 | 12,537 | 2.41 |
| 8 | 19,808 | 3.81 |
| 16 | 33,608 | 6.47 |
| 32 | 58,099 | 11.2 |

The root is the depth-1 dict. Every ancestor sees the entry, so the cost grows with the number of ancestors.

#### Storing a dict of m items as a child

| Items in the child | Plain (ns) | Tracked, plain dict stored (µs) | Tracked, auto-convert (µs) | Tracked, tracked child stored (µs) |
| :-- | --: | --: | --: | --: |
| 10 | 14.4 | 6.5 | 26.9 | 15.2 |
| 100 | 19.4 | 11.3 | 36.5 | 17.8 |
| 1,000 | 23.9 | 56.7 | 124 | 49.7 |

The recorded entry holds the child's `repr`, so every row grows with the child; auto-convert also builds a tracked dict and an `init` entry for it.

#### Storing a one-item tracked child below the root

| Depth of the receiving dict | Tracked store (µs) | Compared with depth 1 |
| :-- | --: | --: |
| 1 | 14.9 | 1.00 |
| 4 | 26.9 | 1.80 |
| 16 | 48.0 | 3.22 |
| 64 | 125 | 8.37 |

Every ancestor of the receiving dict records a view of the entry, as for any write at that depth.

#### Overwriting a large value

| Items in the list value | Plain (ns) | Tracked (µs) | Tracked / plain |
| :-- | --: | --: | --: |
| 10 | 6.5 | 7.8 | 1,200 |
| 1,000 | 6.3 | 72.4 | 11,000 |
| 100,000 | 7.2 | 6,920 | 960,000 |

`d[0] = a` then `d[0] = b`, lists of ints; each write renders the old and the new value into the entry. A rendered text is cut at 100,000 characters, after it is built.

#### Deleting at the front of a long list

| Length | Plain `pop(0)` (µs) | Tracked `pop(0)` (µs) | Tracked / plain | Tracked `pop()` (µs) |
| :-- | --: | --: | --: | --: |
| 100 | 0.02 | 4.6 | 250 | 4.4 |
| 1,000 | 0.07 | 4.6 | 62.4 | 4.3 |
| 10,000 | 1.2 | 5.5 | 4.76 | 4.3 |
| 100,000 | 12.2 | 20.9 | 1.71 | 6.4 |

#### Locking and unlocking a tree

| Containers in the tree | `tracking_lock()` + `tracking_unlock()` (µs) | Per container (µs) |
| :-- | --: | --: |
| 11 | 134 | 12.1 |
| 101 | 1,177 | 11.7 |
| 1,001 | 11,810 | 11.8 |
| 10,001 | 119,522 | 12.0 |
| 100 (a chain) | 1,181 | 11.8 |

A list holding that many tracked dicts, then a chain. Both calls are made on the root.

#### Constructing a container from 1,000 items

| Construction | Time (µs) | Compared with plain | Per item (ns) |
| :-- | --: | --: | --: |
| dict of 1,000 ints: plain `dict` | 2.6 | 1.00 | 2.6 |
| TrackedDict, defaults | 56.0 | 21.5 | 56.0 |
| TrackedDict, `tracking_record_init=False` | 15.8 | 6.06 | 15.8 |
| TrackedDict, `tracking_auto_convert=True` | 60.9 | 23.4 | 60.9 |
| list of 1,000 ints: plain `list` | 1.3 | 1.00 | 1.3 |
| TrackedList, defaults | 35.9 | 28.1 | 35.9 |
| TrackedList, `tracking_record_init=False` | 12.9 | 10.1 | 12.9 |
| TrackedList, `tracking_auto_convert=True` | 35.5 | 27.7 | 35.5 |
| dict of 1,000 small dicts: plain `dict` | 3.9 | 1.00 | 3.9 |
| TrackedDict, defaults (children stay plain) | 715 | 180 | 715 |
| TrackedDict, `tracking_auto_convert=True` | 16,380 | 4,200 | 16,380 |
| TrackedDict, auto-convert, no `init` entry | 8,723 | 2,300 | 8,723 |

The `init` entry holds the `repr` of the input; auto-convert builds a tracked container, with its own `init` entry, for every dict or list inside.

#### History memory

| Case | Bytes per write (5,000 writes) | Entries kept at the root |
| :-- | --: | --: |
| flat dict, defaults | 835 | 5,001 |
| flat dict, `tracking_max_changes=100` | 20 | 100 |
| write 8 levels down, defaults | 3,261 | 5,001 |
| write 8 levels down, `tracking_max_changes=100` | 63 | 100 |
| flat dict, `tracking_capture_snapshots=True` | 7,688 | 5,001 |
| flat dict, `tracking_capture_stack=True` | 2,042 | 5,001 |

Measured with `tracemalloc` over the writes, so it includes everything a write keeps. With a cap the figure is the growth until the cap and then zero, averaged over the run.

#### Observers

| Case | Tracked write (ns) | Compared with no observer |
| :-- | --: | --: |
| 0 no-op observers on the dict | 5,189 | 1.00 |
| 1 no-op observers on the dict | 6,335 | 1.22 |
| 10 no-op observers on the dict | 6,083 | 1.17 |
| write 4 levels down, no observer | 11,889 | 1.00 |
| write 4 levels down, observer on the root | 13,335 | 1.12 |
| write 4 levels down, observer on the written dict | 12,962 | 1.09 |

The two groups are compared with the first row of their own group.

#### Snapshots, stack capture and actors

| Writing with | 10 items (µs) | 1,000 items (µs) | 10,000 items (µs) | Compared with defaults at 10,000 |
| :-- | --: | --: | --: | --: |
| defaults | 4.8 | 5.1 | 5.1 | 1.00 |
| `tracking_actor(...)` around the writes | 4.9 | 5.2 | 5.3 | 1.04 |
| `tracking_capture_stack=True` | 13.9 | 14.5 | 14.6 | 2.87 |
| `tracking_capture_snapshots=True` | 6.9 | 76.4 | 747 | 150 |
| snapshots and stack | 15.3 | 85.0 | 754 | 150 |

One write, setting an existing key, on a dict of that many items.

Finished in 18 s.
