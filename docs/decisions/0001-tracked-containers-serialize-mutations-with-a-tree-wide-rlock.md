---
title: "ADR-0001: Tracked containers serialize mutations with a tree-wide RLock"
description: Every tree of tracked containers shares one RLock held for the whole of each mutating call, so concurrent mutation of one tree is safe and reads stay unlocked
date: 2026-11-05
audience:
  - contributors
tags:
  - adr
---

# ADR-0001: Tracked containers serialize mutations with a tree-wide RLock

## Status

Accepted. Amended 2026-11-05 by [ADR-0003](0003-linking-a-tracked-container-merges-tree-locks.md) (#67): linking a tracked container into another tree merges the two trees onto one lock. Amended by #212: the per-call context is local to the call. Amended by #220: every mutator, `TrackedAttr` assignment and deletion included, runs through one pipeline that decides whether anything changed, records the entry and notifies once the call's own state is final. Amended by #225: the lock is held by a shared group that merges with one pointer, and unlinking never gives a container a new lock.

## Decision

1. Each tree of tracked containers shares one lock group, which holds one `threading.RLock`. Every node points at a group, and `_tracking_tree_lock` returns the root group of the node's tree.
2. A root creates its own group. Linking a child merges its group with its parent's with one pointer, so every descendant shares the lock without being visited. Unlinking never changes groups: a removed child keeps sharing its former tree's lock (`copy()` gives an independent one).
3. Every mutation entry point holds the lock for the whole call: the lock check, the mutation, building the change entry, forwarding it to parents and notifying observers.
4. Reads and iteration are not locked.
5. `copy`, `deepcopy` and `pickle` drop the group and give the copy a fresh one.

## Rationale

Three options were considered.

- **Per-instance locks.** Rejected: child-to-parent forwarding and parent-to-child `lock()` take locks in opposite orders, which risks deadlock.
- **A shared `_tracking_context` instance attribute.** Rejected after the fact (#212). The lock does not cover every call: (behavior before #225) an observer that unlinks the object being changed gave it a fresh lock, so another thread can enter the unfinished call and reset the shared attribute, and a nested call on the same object resets it too. The attribute is gone: each tracked call creates its own context and pushes it on a per-thread stack, popped when the call ends, even on an exception. The method body fetches its own context once, as its first statement, so nested calls, observers that mutate the same object and other threads cannot reset it. The method signatures are unchanged, so overrides that call `super()` are unaffected.
- **One lock per tree.** Chosen. Only one call holds the lock at a time in the normal case, and the lock order cannot invert because there is a single lock. Correctness of a call's context does not depend on the lock.

## Consequences

- Concurrent mutation of one tree is serialised; separate trees run in parallel.
- Observers run with the lock held, after the call has stored its values and recorded its entry; a change an observer makes to the same tree is delivered after the observers already notified, in the order the changes happened. An observer that mutates another tree while another thread does the reverse can deadlock, and so can a bounded sync queue behind `async_queue_observer`.
- Re-parenting a container while another thread uses it is unsupported for concurrent use. A container linked into two trees merges their locks, see [ADR-0003](0003-linking-a-tracked-container-merges-tree-locks.md).
- Each mutation pays for an uncontended RLock acquire; the figures are in the PR for #65.

## Documentation

- [Threading model](../usage/threading.md)

Issues: #65, #212, #220, #225.
