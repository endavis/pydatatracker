---
title: Architecture Notes
description: How pydatatracker tracked containers, change logs and observers fit together
audience:
  - contributors
tags:
  - architecture
---

# Architecture Notes

## Goals

- Provide light-weight tracking primitives that higher-level data pipelines can compose.
- Emit consistent change log entries across dict/list/attribute tracking layers.
- Keep side effects observable through the observer hooks in `TrackBase`.

## Key modules

- `pydatatracker.types._trackbase.TrackBase`: shared behaviors for locking,
  observer coordination, and change log orchestration. It is composed of private mixins, one
  per module under `pydatatracker.types` (see [`TrackBase` modules](#trackbase-modules)).
- `pydatatracker.types.trackedlist.TrackedList` / `trackeddict.TrackedDict`:
  public containers surfaced to client code.
- `pydatatracker.utils.changelog.ChangeLogEntry`: serializable audit records that tie
  into future persistence layers.

## `TrackBase` modules

`_trackbase.py` composes `TrackBase` from mixins and re-exports every name the containers and the
tests import from it (`from pydatatracker.types._trackbase import TrackBase` is the entry point).
Each module has one job; imports run downward, so there is no cycle.

| Module | Holds |
| :--- | :--- |
| `_state.py` | Per-thread call state (`_calls`) and shared constants. The leaf of the import graph. |
| `_deprecated.py` | The deprecated names and what resolves them (`_deprecated_alias`, `_adopt_from_mixin`). |
| `_locks.py` | The lock protocol: `_LockGroup`, `_TreeLockHold`, `check_lock`, `merges_trees`, deferred links, and `_LinkLockMixin` (acquiring the locks of two trees being joined). |
| `_pipeline.py` | The call pipeline and delivery: `_run_tracked`, `_record_in_scope` (the same for `tracking_create_change`), `track_changes`, `_ChangeScope`, `_Delivery`, and `MAX_OBSERVER_CHAIN` and `MAX_OBSERVER_REACTIONS`. A call that owns its scope and has no observer, no parent and no queued entry records its entry directly instead of queueing a delivery. |
| `_lockstate.py` | `tracking_lock` and `tracking_unlock` and the walk over a tree (`_LockStateMixin`). |
| `_children.py` | Child links, parent links and occurrence counts (`_ChildLinkMixin`). |
| `_conversion.py` | Conversion of stored values and the populator (`_ConversionMixin`). A plain value skips the populator, and its hooks, when no conversion or store hook is overridden (`_stores_scalars_as_is` in `_trackbase.py`). |
| `_observers.py` | `_ObserverRef` and observer registration and notification (`_ObserverMixin`). |
| `_history.py` | Change entries: creating, recording and reading them, and the uuid tree (`_HistoryMixin`). |
| `_lifecycle.py` | Runtime state, copying and pickling (`_LifecycleMixin`). |
| `_members.py` | Type-checking only: the members the mixins use of each other. Empty at run time. |
| `_trackbase.py` | `TrackBase` itself: `__init__` and class creation, the methods that must name `TrackBase` at run time (`tracking_detach_child`, `_tracking_is_trackable`, `_tracking_scan_foreign`, `_tracking_parent_ref`), and `materialises_iterables`. |

Three rules keep the split safe:

- A module global that is rebound or patched has one home. `_deferred_total` and
  `_acquire_node_lock` are in `_locks.py`, next to the code that reads them; a copy imported into
  another module would go stale, so `_trackbase.py` does not re-export them. `trackedattributes.py`
  also reads them, through the `_locks` module and never by name. A test that patches them patches
  `_locks`.
- The module name of the `pydatatracker.types._trackbase` logger stays: `_tracking_debug` is
  a method of `TrackBase` in `_trackbase.py`.
- A mixin never imports `_trackbase` at run time. A name that must be `TrackBase` when the code
  runs lives in `_trackbase.py`.

## Data flow

1. Client code mutates a tracked container.
2. Decorators defined in `_locks` and `_pipeline` note the mutation and populate the tracking
   context.
3. When the mutation finishes, a `ChangeLogEntry` is created and dispatched to all
   observers.
4. Observers can persist, aggregate, or further inspect these records to build the
   wrapper-specific workflows.

## Future work

- Define concrete observer interfaces for persistence targets (files, HTTP sinks,
  telemetry services).
- Document additional examples that demonstrate how tracked containers simplify
  multi-stage data workflows.
- Provide CLI helpers for inspecting change logs or exporting history snapshots.

## Observability controls

All three container types share one keyword-only option set (see [Constructor options](../usage/basics.md#constructor-options)); `None` for an inheritable option means "inherit from `tracking_parent`, else the default".

- `tracking_capture_snapshots`: opt-in repr snapshots per container
- `tracking_capture_stack`: opt-in stack/actor inference for debugging
- `tracking_max_changes`: opt-in cap on stored change entries (`collections.deque(maxlen=...)`); inherited from `tracking_parent`, default unbounded
- `tracking_actor` context manager: sets the actor stored on each ChangeLogEntry without stack inspection
- Frame inspection (the stack and the inferred actor) only runs when `tracking_capture_stack` is on and no actor was set with `tracking_actor`; otherwise no frame is read
- Consumers should rely on `tracking_last_change()` and `tracking_changes_since()` when inspecting history.
