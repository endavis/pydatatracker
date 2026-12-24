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

Accepted. Part of it is in place (Issue #222); the rest is decided and built by Issues #223 and #224. [What a change entry contains](../usage/change-entries.md) marks which.

## Decision

**Fields.** `action`, `method`, `path`, `value`, `old_value`, plus `uuid`, `tracked_item_uuid`, `created_time`, `actor`, `stack`, `tree`. `extra` stays as a compatibility mapping with today's content.

**Actions.** A closed set: `init`, `add`, `update`, `remove`, `reorder`, `lock`, `unlock`, `start monitoring`. In place: all but `reorder`, and `remove` is not yet used for `del`, `dict.pop` and slice deletion. Decided, built by #223: every deletion records `remove`; `setdefault` of a missing key records `add`; `sort` and `reverse` record `reorder`.

**Values are rendered text, not live objects.** `value` and `old_value` are strings made when the change happens. A live object would let a later write change what an earlier entry says, and would keep the whole object alive for as long as the history. Text also leaves what is recorded today as it is. Today strings are recorded raw and everything else as `repr`. Decided, built by #223: every value, strings included, is its `repr`, so `ast.literal_eval(value)` gives back an equal value of the same type; `value` is the new value (the removed value for `remove`) and `old_value` the replaced value of an `update`. `old_value` is `None` until then: rendering it costs a `repr` on every overwrite and belongs with the change that defines it.

**Bounded.** A rendered text is cut at `MAX_RENDERED_LENGTH` characters (100,000; a module attribute, `None` for no limit) and ends in `...<truncated N more characters>`; `truncated` is set. The limit is high enough that ordinary values are untouched. A cut text is not a literal and `literal_eval` raises on it, so the round-trip rule of #223 holds for values within the limit and a consumer can tell the rest by the marker. The bound limits what an entry keeps, not the time to render.

**Path.** A tuple of the real keys and indexes from the container that records the entry down to the change; an index is a non-negative `int`. A single-place change is `(key,)`; a change that touches several places or the container as a whole is `()`, with the places in `value`: slice assignment and deletion, `extend`, `+=`, `*=`, `sort`, `reverse`, `clear`, `dict.update`, `init`, and `lock()`/`unlock()` of a whole container. A `TrackedAttr` attribute is `(name,)` for a set, delete, `start monitoring`, `lock(name)` and `unlock(name)`. A parent puts the child's key in front of the child's path. The path holds the key objects, so they live as long as the entry; keys are hashable but can be large.

**Equality of paths** is Python tuple equality, as a dict compares keys: `1`, `1.0` and `True` are equal. A container holds only one of them, so within one container no two keys give equal paths; across containers they can. `FilteredObserver(paths=...)` uses the same equality and matches by prefix. The exported form keeps the type.

**Serialised form.** `to_dict()` is always accepted by `json.dumps(allow_nan=False)`: `None`, `bool`, `int`, `str` and finite `float` stay, every other key is `{"type", "repr"}` with a bounded `repr` that cannot raise. Exporters need no handling of their own.

**Storage (decided, built by #224).** The origin container creates one immutable entry; an ancestor stores a view, the entry plus its own path prefix, and a child with two paths to a root yields two views. `extra` becomes read-only, `to_dict()` returns copies, and `lock()`/`unlock()` of a subtree may record one summary entry per ancestor. Until then every ancestor holds a copy with the path prefix added.

## Rationale

- **Live objects in `value`.** Rejected: aliasing, memory, and a change to what is recorded today.
- **A flat dictionary with a joined location.** Rejected: `1` and `"1"`, or a key holding the delimiter, cannot be told apart, and `bytes` or `date` keys break the JSON exporters.
- **Cutting by structure (`reprlib`).** Rejected: it changes the text of ordinary values.
- **Exact (type-aware) path equality.** Rejected for matching: it would disagree with the container, which treats `1` and `True` as one key.

## Consequences

- Additive now: new attributes, a `path` key in `to_dict()`, a `paths` argument of `FilteredObserver`, values over the limit cut.
- #223 and #224 are breaking and follow this format.

## Related Documentation

- [What a change entry contains](../usage/change-entries.md)
- Issues: #222, #223, #224, tracking issue #191
