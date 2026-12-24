---
title: Threading
description: How tracked containers behave under concurrent use, what the tree-wide lock guards, and what it does not
audience:
  - users
  - contributors
tags:
  - usage
  - threading
---

# Threading

Concurrent mutation of one tree of tracked containers is safe. The choice is recorded in
[ADR-0001](../decisions/0001-tracked-containers-serialize-mutations-with-a-tree-wide-rlock.md).

## The model

- Each tree shares one lock group. Every container points at a group that holds one
  `threading.RLock` and records the thread that owns it. A root has a group of its own; linking a
  child merges the child's group with its parent's.
- Linking an already-tracked container that has a group of its own (see
  [Storing an already-tracked container](basics.md#storing-an-already-tracked-container)) merges
  the two trees with one pointer, permanently: the lighter group points at the heavier, and no
  node under either is visited. Only a thread that holds both locks merges. A thread that waited on
  the group that was merged away re-checks once it has the lock and moves to the surviving one.
  Merged trees run serially from then on. Only this lock step takes constant time: the cycle check
  and the recorded `repr` of a link still walk the linked subtree.
- A value stored while it would close a cycle waits unlinked; a removal in the tree re-checks it
  under the same lock, and links it without waiting for a second tree lock because both ends
  already share the group. With nothing waiting, a removal pays one attribute read.
- Every mutating call holds the lock from the lock check to the last observer, so the mutation, its
  history entry and its forwarding to parents are one step. Mutations of one tree are serialised.
- Separate trees have separate locks and run in parallel.
- Unlinking a child (pop, delete, overwrite, clear, attribute reassignment) never changes locks. A
  removed container keeps sharing the lock of the tree it left and keeps serialising with it, which
  costs parallelism only. Use `copy()` for an independent container with a lock of its own.

## What is not locked

- Reads and iteration of your own data: iterating a tracked `dict` or `list` while another thread
  mutates it can raise, just as a plain `dict` can.
- Reads of the change history are safe against a concurrent writer: `tracking_changes()`,
  `tracking_changes_since()`, `tracking_last_change()`, `tracking_get_formatted_updates()` and a `ChangeCollector`
  copy the history, retrying if a write lands mid-copy, so they never raise "deque mutated during
  iteration". They take no lock, so a reader never waits for a slow observer; the result is a
  snapshot that may miss a write in flight.

## Unsupported

- Re-parenting a container while another thread uses it.
- An observer that mutates another tree while a thread in that tree does the reverse can deadlock
  (below). So can code that holds a tree lock itself and then calls into another tree.
- No thread waits for a second tree lock while it holds one when it links a value. Most values are
  seen before the call takes its first tree lock: the arguments of
  `update` and `|=` (a mapping, an object with `keys()`, a list or tuple of pairs, a generator,
  keyword data), of `extend`, `+=` and slice assignment (a list, tuple, `deque`, set, dict view or
  generator), and of `insert`, `append`, `setdefault` and item assignment. A generator, set,
  `deque`, view or mapping-like argument is read once, up front, into a list or dict. A locked
  container raises `RuntimeError` without reading it.
- A value made by a `tracking_convert_item` hook is seen only once the hook has run, inside the
  mutation, which is when the hook sees the container as before. The hook runs once per stored
  value. If the other tree's lock is free, the link is made at once. If it is busy, the call
  finishes without waiting: the value is stored but not linked yet, and the thread links it, taking
  both locks in `id` order, when its outermost tracked call ends and it holds no tree lock. Until
  then changes to the value are not forwarded and the trees are not merged; observers of the call
  see it unlinked. A call that fails, or a value removed meanwhile, links nothing. The same applies
  to a hook that mutates its own container, a hook that builds a container around a node of another
  tree, `tracking_add_attribute_to_monitor`, and construction with `tracking_parent=`.

## Observers

Observers run with the tree lock held, after the call that made the change has stored its values
and linked its children. A change an observer makes to the same tree is recorded at once and
delivered after the observers already notified, in the order the changes happened; a change it
makes to another tree is delivered when that call returns. A chain of observers that keep changing
the tree ends with a `RecursionError` from the outermost call, with the lock released (limits in
[Basics](basics.md)).

- An observer that mutates another tree while a thread in that tree does the reverse can deadlock.
- An observer that stores a node of its own tree into another tree, while this thread already holds
  both locks, links the node and merges the two trees; both locks are free once the call ends.
- `async_queue_observer` with an `asyncio` queue never blocks. With a bounded sync queue, `put`
  blocks while the lock is held; if the consumer thread mutates the same tree, that deadlocks.

## Copying and pickling

`copy.copy`, `copy.deepcopy` and `pickle` do not carry the lock group; the copy gets a fresh one.

Each node is read under its tree lock, but a whole-tree `deepcopy` is not atomic against
concurrent mutation of the tree. See [Copying and pickling](basics.md#copying-and-pickling) and
[ADR-0002](../decisions/0002-copies-of-tracked-containers-are-independent-tracked-objects-with-fresh-history.md).
