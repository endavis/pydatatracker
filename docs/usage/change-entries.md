---
title: What a change entry contains
description: The fields of a ChangeLogEntry, its actions, how values are rendered and bounded, the path of every mutator, how an ancestor stores a change, and that entries cannot be changed.
audience:
  - users
  - contributors
tags:
  - usage
  - change-log
---

# What a change entry contains

Every tracked change is recorded as a `ChangeLogEntry`. [ADR-0005](../decisions/0005-change-entries-have-one-structured-format.md) defines the format.

## Fields

| Attribute | Type | Meaning |
| :--- | :--- | :--- |
| `action` | `str` or `None` | What happened. Same as `extra["action"]`. |
| `method` | `str` or `None` | The method that made the change. `None` for a `start monitoring` entry. |
| `path` | `tuple` | The real keys and indexes from the container that holds the entry down to the change. |
| `value` | `str` or `None` | The new value as rendered text. Same as `extra["value"]`. |
| `old_value` | `str` or `None` | The replaced value of an `update`, as rendered text. `None` when nothing was replaced (a first assignment, an `add`, a `remove`). |
| `extra` | read-only `dict` | The flat dictionary of earlier releases, with the same keys: `action`, `method`, `value`, `location`, `type`, `locked` and the per-method extras. |
| `truncated` | `bool` | True when a rendered text was cut at the [limit](#bounded-values). |
| `tree` | read-only list | One `{"type", "uuid", "location"}` item per node from the container that holds the entry down to the one that made the change. |
| `stack` | read-only list | The caller frames; empty unless `tracking_capture_stack=True`. |
| `uuid`, `tracked_item_uuid`, `created_time`, `actor` | | As before. |

`action`, `method`, `value` and `old_value` read through to `extra`, so writing a change costs nothing more for them.

## Actions

| Action | Recorded by |
| :--- | :--- |
| `init` | construction, with `tracking_record_init=True` |
| `add` | a new key, `setdefault` of a missing key, `update(...)` that writes only new keys, `append`, `insert`, `extend`, `+=`, `*=` |
| `update` | an assignment to an existing key, index or attribute, `update(...)` that replaces at least one existing key, slice assignment |
| `remove` | every deletion: `del`, `pop`, `popitem`, `clear`, slice deletion, `list.remove`, `*= 0`, `del obj.attr` |
| `reorder` | `sort`, `reverse` |
| `lock`, `unlock` | `tracking_lock()` and `tracking_unlock()`; [one entry per history for the call](#tracking_lock-and-tracking_unlock-of-a-subtree) |
| `start monitoring` | the first assignment of an attribute added with `tracking_add_attribute_to_monitor` |

## Values are rendered text

`value` and `old_value` hold text, never the live object. An entry stays in the history, and a mutable object stored in a container changes under it; text recorded at the time of the change cannot.

Every data field is the `repr` of the value, strings included, so `ast.literal_eval(entry.value)` gives back an equal value of the same type: `1` is `'1'`, the string `"1"` is `"'1'"`, `None` is `'None'` and the string `"None"` is `"'None'"`. This holds for `value`, `old_value`, `removed_items`, `data_pre_change`, `data_post_change`, `init_data`, `default` and `return_value`; the other extras are names and flags and keep a string as it is. A value that is not a literal (an object, a tracked container's own class name) round-trips only as far as its `repr` does.

`value` is the new value, and for a `remove` the removed value; `old_value` is the value an `update` replaced:

| Change | `value` | `old_value` |
| :--- | :--- | :--- |
| `d[k] = v`, `l[i] = v`, an attribute set | the new value | the replaced value, unless the key or attribute is new or was deleted |
| `del`, `pop`, `popitem`, `list.remove`, `del obj.attr` | the removed value | not set |
| `d.clear()`, `l.clear()`, `*= 0`, slice deletion | a `dict` or `list` of what was removed | not set |
| `d.update(...)` | a `dict` of every key written | for an `update`, a `dict` of the values of the keys that existed |
| slice assignment | the list of new items | the list of replaced items |
| `extend`, `+=`, `*=` | the list of new items | not set |
| `sort`, `reverse` | the permutation: `new = [old[i] for i in value]` | not set |
| `setdefault` of a missing key | the stored default | not set |

### Replaying entries

The entries of a container rebuild its contents without reading the container: start from the `init` entry's `init_data` (or from the original values of declared attributes, which have no entry for their first assignment), then apply each entry by `action`, `path` and `value`, parsing text with `ast.literal_eval`. A slice entry has `path` `()` and its slice in `extra["location"]` as `slice(start, stop, step)`. [`tests/package/test_entry_replay.py`](https://github.com/endavis/pydatatracker/blob/main/tests/package/test_entry_replay.py) holds a reference reader for `TrackedDict`, `TrackedList` and `TrackedAttr`. A write of an equal value of the same type records nothing, so a replay can differ from the container in the types of items nested below the first level (`[1]` written over `[True]`).

### Bounded values

A rendered text longer than `pydatatracker.utils.changelog.MAX_RENDERED_LENGTH` (100,000 characters by default) is cut to that length and ends in `...<truncated N more characters>`, and the entry's `truncated` is `True`. This applies to every rendered field and to a text `location`. Set the module attribute to another number, or to `None` for no limit, before making changes; entries already built keep what they hold. The time to render a value is not bounded, only what the entry keeps.

A cut text is not a literal: `ast.literal_eval` raises on it. Round-tripping a recorded value holds for values within the limit. A string is cut after its `repr`, so the limit counts the quotes.

### Formatted output

`format_detailed()` and `tracking_get_formatted_updates()` show a data field by parsing its text and pretty-printing the result, so a string keeps its quotes, and `None` and an empty string are shown. A text that does not parse (a cut one) is shown as it is, in lines of at most 80 characters. `Old Value` follows `Value`. `Location` is shown whenever the entry has one.

## Path

`path` holds the real keys, so `("c", 1)` and `("c", "1")` differ, and so do `("c:a", "b")` and `("c", "a:b")`. A list index is an `int`, never negative. A parent puts the key of the child in front of the path it received, so the path is always relative to the container whose history you read. The keys are held, and keep their objects alive as long as the entry exists.

| Change | `path` |
| :--- | :--- |
| `d[k] = v`, `del d[k]`, `d.pop(k)`, `d.popitem()`, `d.setdefault(k, v)` | `(k,)` |
| `d.update(...)`, `d.clear()` | `()` (the keys are in `value`) |
| `l[i] = v`, `del l[i]`, `l.pop(i)`, `l.remove(x)`, `l.append(x)`, `l.insert(i, x)` | `(i,)`, the index the change happened at |
| slice assignment or deletion, `extend`, `+=`, `*=`, `sort`, `reverse`, `clear` | `()` |
| `init` | `()` |
| `tracking_lock()` and `tracking_unlock()` of the whole container | `()` |
| a `TrackedAttr` attribute set, deleted, `start monitoring`, `tracking_lock(name)`, `tracking_unlock(name)` | `(name,)` |
| a change in a child | `(key_of_child, *child_path)` |

This holds for attributes declared in `tracking_fields` and for those added with `tracking_add_attribute_to_monitor`.

### What equal paths mean

`path` equality is Python tuple equality, the same as a dict compares keys: `1`, `1.0` and `True` are one key. A container cannot hold two of them, but two entries from different containers can, and their paths compare equal. `to_dict()` keeps the type (`[1]`, `[1.0]`, `[true]`), so the exported form tells them apart.

## Matching on a path

```python
from pydatatracker import TrackedDict
from pydatatracker.observers import FilteredObserver

seen = []
observer = FilteredObserver(seen.append, paths=[("config", "db")])  # everything under config -> db

root = TrackedDict({"config": {"db": {}, "log": {}}}, tracking_auto_convert=True)
root.tracking_add_observer(observer)
root["config"]["db"]["host"] = "localhost"
root["config"]["log"]["level"] = "info"
assert [entry.path for entry in seen] == [("config", "db", "host")]
```

An entry matches when its `path` starts with one of the given paths. From a JSON config a path is a list: `{"type": "filtered", "options": {"paths": [["config", 1]]}, ...}`. `actions` and `locations` work as before; when several filters are given an entry must match all of them.

## Serialised form

`to_dict()` always gives something `json.dumps(..., allow_nan=False)` accepts. A path element that is `None`, a `bool`, an `int`, a `str` or a finite `float` stays as it is. Any other key (`bytes`, `date`, `frozenset`, `tuple`, `Decimal`, `nan`, an `int` with more digits than Python converts to text, a subclass of a plain type, any object) becomes `{"type": "<type name>", "repr": "<bounded repr>"}`, and a `repr` that raises gives a placeholder. `extra["location"]` is converted the same way. Two keys of one type with the same `repr` cannot be told apart in the output.

## One entry, many views

The container where a change happens creates one entry. Each ancestor records a view of it, and an observer of an ancestor receives that view. The view shares the entry's `created_time`, `actor`, `stack`, `truncated` and `extra` (apart from `location`), and has its own `uuid`, `tracked_item_uuid`, `path`, `tree` and `extra["location"]`, so a change at depth *d* stores one entry and *d* small views. A child reachable by two paths yields two views at the root, one per path.

A view builds its `path`, `tree` and `extra["location"]` from the keys it holds the first time they are read. They are fixed by the change: a later insert that moves a list item, a rename, or removing the child from the parent does not change an entry that was already made. A history holds the key objects and the entries below it, never a container or a stored value, so a removed child can be freed. Dropping an entry from one history (`tracking_max_changes`) does not touch the other histories.

## Entries cannot be changed

Assigning to or deleting an attribute of an entry raises `AttributeError`. `extra` is a `dict` that raises `TypeError` on every write (it still works with `json.dumps`, `==` and `{**extra}`, and `extra.copy()` is a plain `dict`). `stack` and `tree` are read-only lists, equal to a `list` with the same items, and each tree item is read-only. `to_dict()` returns fresh copies of all of them.

To get an entry that differs, for a test or an exporter, call `entry.replace(**changes)`; it returns a new standalone entry. `ChangeLogEntry.add_to_tree` is gone: `entry.replace(tree=[item, *entry.tree])` does the same. `format_detailed(header_column_width=...)` sets the width of the header column. Entries pickle, copy and deep-copy as standalone entries with the same content; a view does not carry the entries below it.

## `tracking_lock()` and `tracking_unlock()` of a subtree

Every node the call locks or unlocks records one `lock` or `unlock` entry in its own history, with path `()`. The entry reaches only the parents the call does not also lock, as one view each. So `root.tracking_lock()` adds one entry to `root` and one to each descendant, and nothing else: `root` does not hold an entry per descendant. `child.tracking_lock()` adds one entry to `child` and one view to each ancestor above it, with the path `(key_of_child, ...)`. A descendant that also has a parent outside the locked subtree reaches that parent as one view.

A `TrackedAttr` whole-object `tracking_lock()` records its per-attribute entries (`path` `(name,)`) in its own history only; its parents get the one summary entry. `tracking_lock(name)` records one entry with path `(name,)` that reaches the parents with their key in front, and the locked values' entries stay in their own histories. Both declared attributes and those added with `tracking_add_attribute_to_monitor` work the same way. A lock entry changes no contents, so a replay ignores it.
