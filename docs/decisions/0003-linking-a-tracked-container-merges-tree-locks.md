---
title: "ADR-0003: Linking a tracked container merges tree locks"
description: A tracked container stored into another is linked as a child with several parents allowed, and linking merges the two trees onto one lock
date: 2026-11-05
audience:
  - contributors
tags:
  - adr
---

# ADR-0003: Linking a tracked container merges tree locks

## Status

Accepted. Amended by #228: point 4 links a waiting value once its cycle is broken. Amended by #225: points 5 to 7 describe merging lock groups with one pointer; unlinking no longer changes locks, a thread that owns both trees' locks merges them instead of getting `RuntimeError`, and a value made by a conversion hook is linked without waiting for a second lock. Amended by #272: point 3 lets a `TrackedAttr` exempt declared fields from a whole-object lock. Amended by #275: the whole-object lock and unlock walks of a `TrackedAttr` also visit a child no field holds, as the rule in point 3 says.

## Decision

1. A tracked value (`TrackedDict`, `TrackedList`, `TrackedAttr`) stored into a tracked container is linked as a child if it is not one already, on every store path and whatever `tracking_auto_convert` is set to.
2. A child may have several parents. Each parent forwards the child's changes with its own path. `_tracking_parents` holds weak references to the live parents.
3. A child is locked while any parent locks it. `unlock()` on a parent leaves a child locked while another parent still locks it. Enforced in the public `unlock()` too: calling it on a child (or on a `TrackedAttr` without an attribute name) while any parent locks it raises `RuntimeError` and changes nothing. Unlock the parent instead (#194). `TrackedAttr.unlock(name)` is not refused: it clears that attribute's own lock only.
   A `TrackedAttr` may list declared fields in `tracking_lock_exempt` (#272). Its whole-object lock then leaves them writable and does not walk their values, and the lock rule for a child reads: locked if a name-locked field holds it, or, while the object is locked, if no field holds it (attached only) or a non-exempt field holds it. A container held only by exempt fields is not locked by this parent. A store into an exempt field of a locked object applies the rule after the value is in place, because the field that holds it decides the rule. The lock walk runs no user code, so the exemption is a declaration, not an overridable method.
4. A value that would close a cycle (the container itself, or anything holding it below) is stored and tallied as an unlinked occurrence, not linked, and registered as a hint in the tree's lock group. Every removal of a link in that tree re-checks each waiting value and links the ones that no longer close a cycle, with the count they have then, applying the lock rule of point 3. A container never links itself. The undo of a failed call removes links without scanning and scans once afterwards; a tally a relink already moved into the link is given back from the link. A deep copy or pickle does not carry the wait over: the copy's value stays unlinked after its cycle is broken.
5. Linking merges the lock groups of the two trees with one pointer: the lighter group points at the heavier, so no node is visited or rewritten. Only a thread that holds both locks merges. Every acquisition re-checks, once it holds the group's lock, that the group is still a root and retries on the root if it was merged away while it waited. A thread that held the merged-away group keeps its holds: the survivor is taken as many more times, so exclusion lasts until the last release.
6. The storing mutators merge before they take their own lock, locking the distinct groups in the `id()` order of their locks. Before that, a generator, set, `deque`, dict view or mapping-like argument of `update`, `|=`, `extend`, `+=` or slice assignment is read once into a list or dict (a locked container is checked first and reads nothing), so every value the call links is visible, including the second item of each `(key, value)` pair. A store made by a `_tracking_convert_item` hook cannot be seen ahead of time, and the hook must run once, inside the mutation, so the link takes the other group only with a non-blocking try while this thread holds a lock or is inside a tracked call. When the other group is busy the link is deferred: the value is stored and counted as held but unlinked (as for a value that would close a cycle), the call finishes, and the outermost tracked call on the thread links it after the thread's locks are released, waiting for the two groups in `id` order. No thread ever waits for a second tree lock while holding one. A deferred link is made only if the value is still held then; a call that fails or a removal in between makes it a no-op. A thread that already owns both trees' locks, for example an observer of one tree storing one of its nodes into another, merges them and links the node.
7. Unlinking never changes lock groups: a child removed from its last parent keeps sharing the lock of the tree it left, which costs parallelism only. `copy()` gives an independent lock. The group records its owning thread itself, so nothing reads the private `RLock._is_owned`.

This amends [ADR-0001](0001-tracked-containers-serialize-mutations-with-a-tree-wide-rlock.md): one lock per tree still holds, and a tree can now grow by merging.

## Rationale

- **Reject pre-built children.** Rejected: it breaks code that already stores them, and the change log would still silently lose their changes.
- **Leave them unlinked (the old behavior).** Rejected: forwarding, lock inheritance and tree paths silently do not apply to some children depending on who built them.
- **A per-tree lock with no merge.** Rejected: a child shared by two trees would be mutated under two different locks.
- **One global lock.** Rejected: separate trees would stop running in parallel.
- **Reject cycles.** Rejected: `d["self"] = d` stores fine today; linking it would forward without end, because every hop mints a new change uuid, and `lock()` would recurse forever. Storing without linking keeps today's behavior while the cycle exists.
- **A method the lock walk calls to ask which fields are exempt.** Rejected: the walk only sets flags and runs no user code, so a class-level declaration checked when the class is defined keeps it that way.
- **Leave a waiting value unlinked for good.** Rejected: once the cycle was broken, its changes never reached the container that holds it.

## Consequences

- Breaking change: pre-built children now forward changes, inherit lock state and merge thread locks. Store `x.copy()` or a plain value for the old behavior.
- Merged trees serialise against each other for good.
- A value made by a conversion hook, stored while the other tree's lock is busy, is stored but not yet linked until the outermost tracked call on that thread ends: changes to it are not forwarded and the trees are not merged in between. Observers of that call see it unlinked. An observer that mutates another tree while a thread in that tree does the reverse can still deadlock.
- Rejected: running the hook before the lock is taken (it would see state other threads can change, and run on a locked container), and restarting the call after merging (it would call the hook again, or reuse a result computed for older state).
- A removal while values wait re-checks each of them, which walks the subtree of the value (O(subtree) each). With nothing waiting, a removal costs one attribute read. The registry purges stale entries when it reaches its limit, so it does not grow without bound.
- A removed container keeps serialising with its former tree; `copy()` gives an independent lock.
- Only the lock step of a link or an unlink takes constant time. The cycle check and the recorded repr still walk the subtree.
- A copied or unpickled object has no parent of its own; children inside a copied tree are relinked to the copy ([ADR-0002](0002-copies-of-tracked-containers-are-independent-tracked-objects-with-fresh-history.md)).

## Documentation

- [Storing an already-tracked container](../usage/basics.md#storing-an-already-tracked-container)
- [Fields a whole-object lock leaves writable](../usage/basics.md#fields-a-whole-object-lock-leaves-writable)
- [Threading model](../usage/threading.md)

Issues: #67, #65, #194, #214, #225, #228, #272.
