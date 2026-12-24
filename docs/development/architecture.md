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
  observer coordination, and change log orchestration.
- `pydatatracker.types.trackedlist.TrackedList` / `trackeddict.TrackedDict`:
  public containers surfaced to client code.
- `pydatatracker.utils.changelog.ChangeLogEntry`: serializable audit records that tie
  into future persistence layers.

## Data flow

1. Client code mutates a tracked container.
2. Decorators defined in `_trackbase` note the mutation and populate the tracking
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
