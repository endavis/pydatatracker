---
title: "ADR-0005: Change entries have one structured format"
description: A ChangeLogEntry has typed action, method, path, value and old_value, a path of real keys, values rendered as bounded text, and a JSON-safe to_dict.
date: 2026-12-24
audience:
  - contributors
tags:
  - adr
  - change-log
---

# ADR-0005: Change entries have one structured format

## Status

Accepted and in place (Issues #222, #223 and #224). [What a change entry contains](../usage/change-entries.md) describes it.

## Decision

**Fields.** `action`, `method`, `path`, `value`, `old_value`, plus `uuid`, `tracked_item_uuid`, `created_time`, `actor`, `stack`, `tree`. `extra` stays as a compatibility mapping with today's content.

**Actions.** A closed set: `init`, `add`, `update`, `remove`, `reorder`, `lock`, `unlock`, `start monitoring`. Every deletion records `remove` with the removed value (`del`, `pop`, `popitem`, `clear`, slice deletion, `list.remove`, `*= 0`, `del obj.attr`). `setdefault` of a missing key records `add`, with the stored default as `value`. `sort` and `reverse` record `reorder`, with the permutation as `value`. `dict.update(...)` records `add` when it writes only new keys and `update` when it replaces at least one existing key, with `old_value` the values of the keys that existed. Nothing else changed action, so a consumer matching on `update` or `remove` sees each change in one place.

**Values are rendered text, not live objects.** `value` and `old_value` are strings made when the change happens. A live object would let a later write change what an earlier entry says, and would keep the whole object alive for as long as the history. Text also leaves what is recorded today as it is. Every data field (`value`, `old_value`, `removed_items`, `data_pre_change`, `data_post_change`, `init_data`, `default`, `return_value`) is the `repr` of the value, strings included, so `ast.literal_eval(value)` gives back an equal value of the same type and `"1"`, `1`, `"None"` and `None` are four different texts. Other extras are names and flags and keep a string as it is. `value` is the new value (the removed value for `remove`) and `old_value` the replaced value of an `update`, set only when something was replaced. A text already rendered (a snapshot of a container, `init_data`) is passed as `Rendered` and is not rendered again. Rendering `old_value` costs one `repr` on every overwrite, and rendering a string value costs one `repr` instead of none; the cost is measured in the pull request that made the change.

**Bounded.** A rendered text is cut at `MAX_RENDERED_LENGTH` characters (100,000; a module attribute, `None` for no limit) and ends in `...<truncated N more characters>`; `truncated` is set. The limit is high enough that ordinary values are untouched. A cut text is not a literal and `literal_eval` raises on it, so the round-trip rule holds for values within the limit and a consumer can tell the rest by the marker. The bound limits what an entry keeps, not the time to render.

**Path.** A tuple of the real keys and indexes from the container that records the entry down to the change; an index is a non-negative `int`. A single-place change is `(key,)`; a change that touches several places or the container as a whole is `()`, with the places in `value`: slice assignment and deletion, `extend`, `+=`, `*=`, `sort`, `reverse`, `clear`, `dict.update`, `init`, and `lock()`/`unlock()` of a whole container. A `TrackedAttr` attribute is `(name,)` for a set, delete, `start monitoring`, `lock(name)` and `unlock(name)`. A parent puts the child's key in front of the child's path. The path holds the key objects, so they live as long as the entry; keys are hashable but can be large.

**Equality of paths** is Python tuple equality, as a dict compares keys: `1`, `1.0` and `True` are equal. A container holds only one of them, so within one container no two keys give equal paths; across containers they can. `FilteredObserver(paths=...)` uses the same equality and matches by prefix. The exported form keeps the type.

**Serialised form.** `to_dict()` is always accepted by `json.dumps(allow_nan=False)`: `None`, `bool`, `int`, `str` and finite `float` stay, every other key is `{"type", "repr"}` with a bounded `repr` that cannot raise. Exporters need no handling of their own.

**Storage.** The container where a change happens creates one entry. Each ancestor records a view of it: the shared entry plus what differs per ancestor, which is its own `uuid` and `tracked_item_uuid`, the key of the child it came through (`path`, the `location` prefix) and its place in the `tree`. A view reads `created_time`, `actor`, `stack`, `truncated` and every `extra` key but `location` from the entry, so nothing is copied per level. The view's `path`, `tree` and `extra["location"]` are built from the key objects it holds when first read; they are fixed when the change is made, because the view keeps the key as it was, so a later move, rename or unlink of the child does not change an old entry. A child with two paths to a root yields two views, one per path. A view holds the entry below it and keys, never a container or a stored value. Each history drops its own entries: `tracking_max_changes` on an ancestor does not remove an entry from the origin, and the other way round.

**Immutable.** An entry cannot be changed: assigning to or deleting an attribute raises `AttributeError`; `extra` is a `dict` subclass whose writing methods raise `TypeError` (it still serialises with `json.dumps`, compares to a dict and `copy()`s to a plain one); `stack` and `tree` are read-only lists that compare equal to a `list`, and each tree item is read-only. `to_dict()` returns fresh containers the caller can change. `replace(**changes)` returns a standalone entry with some attributes replaced, for a test or an exporter; `add_to_tree` is gone. A view pickles, copies and deep-copies as a standalone entry with the same content; the entries below it are not carried along. The header width of `format_detailed` is an argument (`header_column_width`), not an attribute.

**`lock()` and `unlock()` of a subtree.** Every node the call locks or unlocks records one entry in its own history, with path `()`. That entry reaches only the parents the call does not also lock, as one view each; a parent the call locks records its own entry and gets no view of the descendant's. So a history holds one entry for the call, not one per descendant, and the parents above the node `lock()` was called on hold one view of its entry, with the path to it. A node with a parent outside the locked subtree reaches that parent as one view, like any change to a child. A `TrackedAttr` whole-object `lock()` records its per-attribute entries in its own history only; its parents get the summary entry. `lock(name)` records one entry with path `(name,)`, which reaches the parents with the path in front, and the locked value's entries stay in their own histories. This keeps the replay and path rules: the entry's `path` is the container that was locked, `()` for the node itself, and a lock entry changes no contents.

## Rationale

- **Live objects in `value`.** Rejected: aliasing, memory, and a change to what is recorded today.
- **A flat dictionary with a joined location.** Rejected: `1` and `"1"`, or a key holding the delimiter, cannot be told apart, and `bytes` or `date` keys break the JSON exporters.
- **Cutting by structure (`reprlib`).** Rejected: it changes the text of ordinary values.
- **Exact (type-aware) path equality.** Rejected for matching: it would disagree with the container, which treats `1` and `True` as one key.
- **A full copy of the entry per ancestor (the earlier behaviour).** Rejected: it grew by one entry per level and copied the stack, tree and extra each time.
- **A view that holds the live containers and looks the path up when read.** Rejected: a later move, rename or unlink would change an old entry, and the history would keep containers alive.
- **One `lock` entry per locked descendant at every ancestor (the earlier behaviour).** Rejected: `lock()` and `unlock()` of a dict with 1,000 children added 2,002 entries to the parent.
- **One summary entry that lists the locked descendants.** Rejected: its size would grow with the subtree, and each descendant already records its own entry.

## Consequences

- Additive now: new attributes, a `path` key in `to_dict()`, a `paths` argument of `FilteredObserver`, values over the limit cut.
- #223 is breaking: the action of every deletion, `setdefault`, `sort`, `reverse` and a `dict.update` that adds only, and the text of every string value, changed. The migration table is in `CHANGELOG.md`.
- #224 is breaking: `extra`, `tree` and `stack` of an entry are read-only and `add_to_tree` is gone; a parent no longer holds one `lock` or `unlock` entry per locked descendant, only one for the call (the migration is in `CHANGELOG.md`). A change at depth *d* stores one entry and *d* small views instead of *d* + 1 full copies.
- A view reads some attributes through the entry below it, so an entry that the origin's history dropped stays alive as long as an ancestor's view of it.
- A string value is quoted in the formatted output, and `None` and an empty string are shown.

## Related Documentation

- [What a change entry contains](../usage/change-entries.md)
- Issues: #222, #223, #224, tracking issue #191
- [`tests/package/test_entry_replay.py`](https://github.com/endavis/pydatatracker/blob/main/tests/package/test_entry_replay.py), a reference reader that replays entries
