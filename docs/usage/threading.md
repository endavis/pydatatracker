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

- Each tree shares one `threading.RLock`. A root owns it; a child adopts its parent's lock when it
  is linked, and so does everything under it.
- Linking an already-tracked container that has a lock of its own (see
  [Storing an already-tracked container](basics.md#storing-an-already-tracked-container)) merges
  the two trees onto one lock, permanently. The thread that links takes the locks in a fixed
  order before it mutates, and threads waiting on the replaced lock move to the surviving one.
  Merged trees run serially from then on.
- Every mutating call holds the lock from the lock check to the last observer, so the mutation, its
  history entry and its forwarding to parents are one step. Mutations of one tree are serialised.
- Separate trees have separate locks and run in parallel.
- Unlinking a child (pop, delete, overwrite, clear, attribute reassignment) from its last parent
  gives it, and whatever is connected to it, a fresh lock of its own. A child that still has
  another parent, or that stays connected to the old parent through a shared descendant, keeps its
  lock. The former parent's side is never split back into separate locks.

## What is not locked

- Reads and iteration of your own data: iterating a tracked `dict` or `list` while another thread
  mutates it can raise, just as a plain `dict` can.
- Reads of the change history are safe against a concurrent writer: `tracking_changes()`,
  `changes_since()`, `last_change()`, `tracking_get_formatted_updates()` and a `ChangeCollector`
  copy the history, retrying if a write lands mid-copy, so they never raise "deque mutated during
  iteration". They take no lock, so a reader never waits for a slow observer; the result is a
  snapshot that may miss a write in flight.

## Unsupported

- Re-parenting a container while another thread uses it.
- Linking two trees from two threads at once through a value that a `_tracking_convert_item` hook
  makes can deadlock, as can an observer that does the reverse of another thread (below). Every
  other value a call links is seen before the call takes its first tree lock: the arguments of
  `update` and `|=` (a mapping, an object with `keys()`, a list or tuple of pairs, a generator,
  keyword data), of `extend`, `+=` and slice assignment (a list, tuple, `deque`, set, dict view or
  generator), and of `insert`, `append`, `setdefault` and item assignment. A generator, set,
  `deque`, view or mapping-like argument is read once, up front, into a list or dict. A locked
  container raises `RuntimeError` without reading it.

## Observers

Observers run with the tree lock held.

- An observer that mutates another tree while a thread in that tree does the reverse can deadlock.
- An observer that stores a node of its own tree into another tree, while this thread is already
  mutating both, raises `RuntimeError` and links nothing.
- `async_queue_observer` with an `asyncio` queue never blocks. With a bounded sync queue, `put`
  blocks while the lock is held; if the consumer thread mutates the same tree, that deadlocks.

## Copying and pickling

`copy.copy`, `copy.deepcopy` and `pickle` do not carry the lock; the copy gets a fresh one.

Each node is read under its tree lock, but a whole-tree `deepcopy` is not atomic against
concurrent mutation of the tree. See [Copying and pickling](basics.md#copying-and-pickling) and
[ADR-0002](../decisions/0002-copies-of-tracked-containers-are-independent-tracked-objects-with-fresh-history.md).
