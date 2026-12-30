---
title: Usage Guide
description: Using the tracked containers, observers and exporters
audience:
  - users
tags:
  - usage
  - getting-started
---

# Usage Guide

This guide covers using the package.

## Package Usage

### Tracking changes to a container

```python
from pydatatracker import TrackedDict

payload = TrackedDict()
payload["status"] = "ready"
payload["status"] = "done"

assert payload.tracking_last_change().action == "update"
assert len(payload.tracking_changes()) == 3  # init, add, update
```

`TrackedDict`, `TrackedList` and `TrackedAttr` can be nested; changes to children are
reported through the parent, including children assigned after construction.

Constructing a container records a single `init` entry. Converting the initial items,
with or without `tracking_auto_convert`, adds no per-item entries, and a child's own
construction entries are not forwarded to its parent. Assigning a container into a
parent records one `add` or `update` entry on the parent whose value holds the
assigned container. Replacing or deleting a monitored `TrackedAttr` attribute stops
forwarding from the old child, unless the same object is still held under another
monitored attribute. Deleting a monitored attribute records one `remove` entry and raises
`RuntimeError` when the attribute or the object is locked; assigning it again records an
`update` and keeps the original value.

A call that changes nothing records nothing. Besides the calls that were already no-ops
(`pop` of a missing key with a default, `clear` of an empty container, a `sort` or `reverse` that
moves nothing), these now record no entry: `extend([])`, `+= []`, `*= 1`, any `*=` on an empty
list, assigning or deleting an empty slice, `update()` and `update({})`, a `setdefault` whose
`tracking_convert_item` hook stored the key itself, and assigning a value to an index, key,
slice, `update` key or monitored attribute that is the same object as the old one or an equal
value of the same type (`==` returns the `bool` `True`). `1` replaced by `1.0` or `True`, or a type
whose `==` raises or returns a non-bool, still records. An equal value is stored all the same: the
new object replaces the old one, and an equal but distinct tracked child is linked while the old
one stops forwarding, without an entry. `TrackedList.remove` records the element the list held,
which can differ from the argument (`True` removes `1`).

Observers run once the call's own state is final: the value is stored, the child linked and the
change recorded at every parent. When an observer changes the same tree, that change is recorded
at once but its observers run after the ones already notified, so every observer sees the changes
in the order they happened, and each parent's history lists them in that order too. An observer
failure raised by a nested change surfaces from the outermost call. A change to another tree
is delivered when that call ends.

Observers that keep changing the tree are stopped. A chain of changes in which each is made by an
observer reacting to the previous one is limited to `MAX_OBSERVER_CHAIN` (100) links, and the
changes made by observers reacting to other observers' changes (link 2 and beyond) in one outermost
call to `MAX_OBSERVER_REACTIONS` (10,000), which also stops an observer that makes two changes per
event from growing exponentially. One observer making any number of changes in reaction to one
event is not limited. Past a limit the change is still stored and recorded, at every parent too,
but no observer is called for it or for the entries still waiting; the outermost call raises a
`RecursionError` saying that observers keep changing the tree, the lock is released and the next
call works. Both constants are in `pydatatracker.types._pipeline`.

In-place operators (`list += x`, `list *= n`, `dict |= x`) and slice assignment or
deletion on a `TrackedList` are tracked and respect `tracking_lock()`. A slice change is one entry
(`update` for an assignment, `remove` for a deletion) whose location is `repr(slice)`, for example
`slice(0, 2, None)`.

A `TrackedAttr` locked with `tracking_lock()` raises `RuntimeError` on assignment to any
monitored attribute, including one added to monitoring after the lock, and stores and
logs nothing. Unmonitored attributes can still be assigned. A class can leave declared fields
writable on a locked object: see [Fields a whole-object lock leaves writable](#fields-a-whole-object-lock-leaves-writable). Locks are not counted: one
`tracking_unlock()` (or `tracking_unlock(name)`) undoes any number of `tracking_lock()` calls.

`tracking_lock(name)` and `tracking_unlock(name)` on a `TrackedAttr` raise `ValueError`, changing and logging
nothing, for a name that is not monitored (declared in `tracking_fields` or added with
`tracking_add_attribute_to_monitor`), including a name that does not exist. A monitored name
that is currently unset (a declared field not yet assigned, a name registered before it is set,
or a deleted one) can be locked: its assignment then raises `RuntimeError` until `tracking_unlock(name)`.
`tracking_lock()` without a name locks the monitored attributes that hold a value, and the object lock
refuses assignment to the others.

`tracking_lock()` protects the whole tree: `tracking_unlock()` on a child raises `RuntimeError`, and changes and
logs nothing, while any parent locks it. Unlock the parent instead; it unlocks every child that
no other parent still locks. `tracking_unlock("name")` on a `TrackedAttr` is not refused: it clears that
attribute's lock, but the object stays locked while a parent locks it, so writes are still rejected.

If an observer raises during `tracking_lock()` or `tracking_unlock()`, the exception still reaches the caller,
but only after every node in the tree is locked or unlocked and every `lock` or `unlock`
entry is recorded, before the first observer runs. One failure is raised as is; several
are raised together as an `ExceptionGroup`. A child shared by two parents is locked, and logged, once.

### A failed batch changes nothing

`update`, `|=`, `extend` and `+=` are all-or-nothing. When one fails part way (a malformed pair, a
generator that raises, a `tracking_convert_item` hook that rejects a value, a locked container), the
container keeps its old contents and records no entry, where the builtin would already have stored the
items before the failure. A plain `dict.update([("q", 1), ("r",)])` leaves `q` set and raises; the
tracked dict raises with nothing set. Slice assignment behaves as the builtin does: both read the
whole right-hand side first, so a failure stores nothing.

```python
from pydatatracker import TrackedDict, TrackedList

plain = {}
try:
    plain.update([("q", 1), ("r",)])
except ValueError:
    pass
assert plain == {"q": 1}  # the builtin applied the first pair

tracked = TrackedDict()
try:
    tracked.update([("q", 1), ("r",)])
except ValueError:
    pass
assert tracked == {}
assert [entry.action for entry in tracked.tracking_changes()] == ["init"]


def two_then_fail():
    yield 1
    yield 2
    raise ValueError("stopped")


items = TrackedList()
try:
    items.extend(two_then_fail())
except ValueError:
    pass
assert items == []
```

### Storing an already-tracked container

A `TrackedDict`, `TrackedList` or `TrackedAttr` built elsewhere and stored into a tracked
container becomes a child of it, the same as one the container converts itself. This holds for
every store path (constructor, `__setitem__`, `update`, `|=`, `setdefault`, `append`, `insert`,
`extend`, `+=`, slice assignment, attribute assignment and declared fields), and
whatever `tracking_auto_convert` is set to.

```python
parent = TrackedDict()
child = TrackedDict({"x": 0})
parent["c"] = child
child["x"] = 1
assert parent.tracking_last_change().extra["location"] == "c:x"  # recorded at the parent
assert parent.tracking_last_change().path == ("c", "x")
```

- **Several parents.** A child can be stored in more than one container. Each forwards the
  change with its own path, so a change reached by two paths in one tree (a diamond) is recorded
  once per path. Removing the child from one parent keeps it linked to the others.
- **Same object twice.** Storing a child that is already a child of the container changes
  nothing; removing one of two copies keeps it linked and relocates it.
  Store the second copy through the container's own methods: a copy written with
  `dict.__setitem__`, `list.__setitem__` or `list.append` on the base class bypasses tracking and
  is not counted, so removing the tracked copy unlinks the child.
- **Locks.** A child is locked while any of its parents locks it. Storing a child into a
  locked container is still rejected. Storing a locked standalone child into an unlocked
  container unlocks it. `tracking_unlock()` on one parent leaves the child locked while another parent
  still locks it. `tracking_unlock()` on the child itself raises `RuntimeError` while any parent locks it. For a `TrackedAttr` parent, locking the attribute that holds the child counts. A container held only by fields the parent exempts with `tracking_lock_exempt` is not locked by the parent's whole-object lock ([details](#fields-a-whole-object-lock-leaves-writable)).
- **Thread locks.** Linking merges the two trees onto one lock group; see [Threading](threading.md).
- **Cycles.** A value that would close a cycle (the container itself, or anything that already
  holds the container below it) is stored but not linked, so it does not forward. It waits as an
  unlinked occurrence, and is linked as soon as a removal anywhere in the tree breaks the cycle,
  with the count of occurrences it has then; a container never links itself. A deep copy or
  pickle of a structure holding a waiting value keeps that value unlinked in the copy, even after
  the copy's cycle is broken (a shallow copy never links its contents either).
- **Unlinking.** Removing or overwriting the child unlinks it from that parent. A child left
  with no parent keeps sharing the lock of the tree it left; `copy()` gives an independent one.

A child built with `tracking_parent=parent` is linked to `parent` without being stored in it.
`parent.tracking_detach_child(child)` undoes that: the child's changes stop reaching `parent`, and
`parent` stops keeping it alive. Attaching and detaching record no entry. It raises `TypeError` for a
non-container, and `ValueError` for a child that is not attached to `parent`, or that `parent` holds as
a value or a monitored attribute (remove it from the container instead, which unlinks it). It works on
a locked parent, as attaching does: a child that only this parent locked is unlocked (one `unlock`
entry in the child's own history), and a child another parent still locks stays locked.

Migration: before this behavior, a pre-built child was stored without being linked. To keep a
snapshot that does not forward, lock or share a thread lock, store `child.copy()` or a plain value.

### Tracking actors

Set a temporary actor when mutating tracked objects to avoid stack inspection overhead:

```python
from pydatatracker import TrackedDict, tracking_actor

tracked = TrackedDict()
with tracking_actor("provisioner"):
    tracked["status"] = "ready"

assert tracked.tracking_changes()[-1].actor == "provisioner"
```

Snapshots (`tracking_capture_snapshots=True`), stack capture (`tracking_capture_stack=True`),
and actors are all opt-in so the fast path stays lightweight. Enable only the knobs you need for
debugging or auditing.

### Inspecting change history

Each tracked object exposes `tracking_changes()`, `tracking_last_change()`, and `tracking_changes_since(...)` so
callers can inspect audit history without dipping into private attributes:

```python
first_change = tracked.tracking_last_change()
tracked["state"] = "running"
changes = tracked.tracking_changes_since(first_change)
# the bound is inclusive: the entry passed in comes back too
assert [entry.extra["location"] for entry in changes] == ["status", "state"]
```

`tracking_changes_since(...)` returns the entries made at or after the given entry or datetime, so the
entry itself is included. It also accepts a datetime; a naive datetime is interpreted as local time.

### Sort and reverse entries

`TrackedList.sort` and `TrackedList.reverse` record one `reorder` entry for a real reorder. Its
`value` is the permutation as text: the old indexes in their new order, so
`new = [old[i] for i in ast.literal_eval(value)]`. Its `location` lists every index, comma-joined.
A sort or reverse that leaves the order unchanged records nothing.

```python
from pydatatracker import TrackedList

tracked = TrackedList(["c", "a", "b"])
tracked.sort()
entry = tracked.tracking_last_change()
assert entry.action == "reorder"
assert entry.extra["value"] == "[1, 2, 0]"
assert entry.extra["location"] == "0,1,2"
```

Equal items keep their relative order, as in `list.sort`.

### Capping change history

By default every change is kept, so a long-running process grows without limit. Pass
`tracking_max_changes` to keep only the newest entries:

```python
from pydatatracker import TrackedList

items = TrackedList(tracking_max_changes=100)
for i in range(10_000):
    items.append(i)
assert len(items.tracking_changes()) == 100  # the newest entry is last
```

- Children inherit the cap from `tracking_parent` unless they pass their own. A child cannot
  pass `None` to lift a parent's cap.
- `0` keeps no history, but observers still receive every change.
- A negative value raises `ValueError`.
- `tracking_changes()`, `tracking_last_change()` and `tracking_changes_since()` keep their return types.
- An entry evicted from the history can be recorded again if the same entry is re-submitted,
  because its uuid is dropped from the dedup set to keep memory bounded.

### Identifiers

A change entry's `uuid` and an object's `tracking_uuid` are opaque 32-character lowercase hex
identifiers, random and unique but not guaranteed to be RFC 4122 v4 UUIDs. Treat them as strings
to compare, not as UUIDs to parse.

`container.tracking_uuid` is a read-only property. An entry's `tracked_item_uuid` is the id of the
container it was recorded on, and its `tree` lists the ids along the path, so
`entry.tracked_item_uuid == container.tracking_uuid` tells which container an entry is about. A copy,
deep copy or unpickled object gets a new id.

### Copying and pickling

`copy()` is a read: it returns a deep, plain `dict`/`list` snapshot (nested tracked values become
plain containers), records no change entry and works on a locked container.
`copy(untracked=False)` returns the shallow plain `dict.copy` / `list.copy` result.

`copy.copy`, `copy.deepcopy` and `pickle` instead give an independent tracked object:

- A new `_tracking_uuid` and a history of only its own `init` entry (none when
  `tracking_record_init=False`).
- No observers and no parent. It gets a fresh tree lock.
- Configuration (`tracking_auto_convert`, snapshot and stack capture, `tracking_max_changes`,
  delimiter, name) and lock state are kept, including the locked attributes of a `TrackedAttr`.
- `deepcopy` and `pickle` copy the tracked children and relink them, so a change to a copied child
  forwards to the copy only. A child shared by two parents inside the copied tree stays one shared
  child in the copy, linked to both copied parents. A copied child whose other parent is outside
  the copied tree loses that parent.
- `copy.copy` shares the child objects without linking them, so a change to a shared child forwards
  to the original only.
- The constructor is not called on reconstruction, and classes you pickle must be module-level.

See [ADR-0002](../decisions/0002-copies-of-tracked-containers-are-independent-tracked-objects-with-fresh-history.md).

### Deprecated names

These names still work with the same signatures and behavior, and raise `DeprecationWarning` pointing
at the caller. They go no earlier than 0.4.0.

| Old | New |
| :--- | :--- |
| `lock()`, `lock(name)` | `tracking_lock()`, `tracking_lock(name)` |
| `unlock()`, `unlock(name)` | `tracking_unlock()`, `tracking_unlock(name)` |
| `last_change()` | `tracking_last_change()` |
| `changes_since(since)` | `tracking_changes_since(since)` |
| `_tracking_convert_item` (hook) | `tracking_convert_item` |
| `_tracking_fields` (class variable) | `tracking_fields` |
| `_tracking_record_init` (class variable) | `tracking_record_init` |

The package never calls the old names, so a `TrackedAttr` can have an attribute or declared field
called `lock`, `unlock`, `last_change` or `changes_since`. A subclass that overrides one of those four
methods is warned about when the class is defined, and the override is not called by the package.
Override the `tracking_` name instead. An override of `tracking_lock` is called when you call it and when the
object is attached to a parent that is already locked. It is not called when a parent that already holds the object is
locked: that sets the locks directly. To keep fields writable on a locked `TrackedAttr`, declare them in
`tracking_lock_exempt`. A subclass
that still defines one of the three hooks keeps working and gets one warning, when the class is
defined; if it and a base class (or the same class) define both spellings, the most derived
definition wins, and in one class the new spelling wins. `super()._tracking_convert_item(...)` in an
existing override still reaches the default. A name set on the class after it was created is not
seen.

### Declaring monitored fields

Subclass `TrackedAttr` and list the fields to monitor in `tracking_fields`. Declared fields
are monitored from their first assignment without a `start monitoring` entry, so creating the
object logs nothing; later assignments record `update` entries.

```python
from pydatatracker import TrackedAttr


class Account(TrackedAttr):
    tracking_fields = ("owner", "balance")

    def __init__(self) -> None:
        super().__init__()
        self.owner = "ann"
        self.balance = 0

account = Account()
assert account.tracking_changes() == []
account.balance = 5
assert account.tracking_last_change().action == "update"
```

Declared fields are combined across subclasses (parent fields first). Classes that declare
fields do not record the `init` entry by default. Pass `tracking_record_init=True` (or set
`tracking_record_init = True` on the class) to keep it, or `tracking_record_init=False` on
`TrackedDict` / `TrackedList` / `TrackedAttr` to drop it. Children inherit the setting from
their parent. `tracking_add_attribute_to_monitor` still records `start monitoring` for
dynamic attributes. You may call it before the attribute is set: the name is registered at
once and the first assignment records `start monitoring`, the same log as setting first.

The `init` entry's `init_data` extra never calls the instance's own `__repr__` or `__str__`,
because a subclass's may read attributes assigned after `super().__init__()`. `TrackedDict` and
`TrackedList` record `dict.__repr__(self)` / `list.__repr__(self)` (a `<unrepresentable ...>`
placeholder if a stored value's `repr()` raises); `TrackedAttr` records the class name only.
Override `_tracking_init_data(self) -> str` to change it; it must not raise.

### Fields a whole-object lock leaves writable

`tracking_lock()` refuses writes to every monitored field. List declared fields in
`tracking_lock_exempt` to keep them writable on a locked object, for example a flag that records
progress on an otherwise frozen record. The names must be in `tracking_fields`, inherited ones
included; any other name, including one monitored only at runtime, raises `ValueError` when the
class is defined.

```python
from pydatatracker import TrackedAttr, TrackedDict


class Line(TrackedAttr):
    tracking_fields = ("text", "sent", "meta")
    tracking_lock_exempt = ("sent", "meta")

    def __init__(self) -> None:
        super().__init__(tracking_auto_convert=True)
        self.text = "hello"
        self.sent = False
        self.meta = {"tries": 0}


line = Line()
line.tracking_lock()
line.sent = True  # exempt: written, and recorded as an `update`
line.meta["tries"] = 1  # a container held only by an exempt field is not locked
assert line.tracking_last_change().action == "update"
try:
    line.text = "bye"
except RuntimeError:
    pass
else:
    raise AssertionError("text is locked")

try:
    class Bad(TrackedAttr):
        tracking_fields = ("a",)
        tracking_lock_exempt = ("b",)
except ValueError:
    pass
else:
    raise AssertionError("b is not declared")
```

- **Inheritance.** Exemptions are combined across base classes and plain mixins, as
  `tracking_fields` is. A subclass cannot remove one.
- **Locks by name.** `tracking_lock("sent")` still refuses writes to an exempt field, before or
  after the whole-object lock. `tracking_unlock("sent")` makes it writable again while the object
  stays locked. The whole-object `tracking_unlock()` clears a lock by name on an exempt field too.
- **Containers.** A tracked container is left unlocked by the whole-object lock when only exempt
  fields hold it. It stays locked if a non-exempt field of the object, or another parent that
  locks it, holds it too. Storing a container that was locked on its own into an exempt field of
  a locked object unlocks it unless a parent locks it, as storing it into an unlocked object does.
  `tracking_lock("name")` on an exempt field locks the container for as long as the name is locked.
- **Attached children.** A child attached with `tracking_parent=` that no field holds is locked
  by the whole-object lock, whether it was attached before or after it, whatever its
  `tracking_location`. Unlocking the object unlocks it unless another parent locks it. It is
  unlocked when it is stored in an exempt field.
- **Parent locks.** The exemption applies the same way whether the object is attached to a parent
  before or after that parent is locked.

### Constructor options

`TrackedDict`, `TrackedList` and `TrackedAttr` take the same keyword-only options with the same
defaults. An unknown option raises `TypeError`, and options cannot be passed positionally.

| Option | Type | Default | Inheritance |
| --- | --- | --- | --- |
| `tracking_name` | `str \| None` | `None` | Not inherited; read back with `tracking_name` |
| `tracking_auto_convert` | `bool` | `False` | Not inherited |
| `tracking_parent` | `TrackBase \| None` | `None` | Links this object under a parent |
| `tracking_location` | `str \| None` | `""` | Location label under the parent |
| `tracking_capture_snapshots` | `bool \| None` | `False` | `None` inherits from the parent |
| `tracking_capture_stack` | `bool \| None` | `False` | `None` inherits from the parent |
| `tracking_record_init` | `bool \| None` | class default | `None` inherits from the parent |
| `tracking_max_changes` | `int \| None` | unbounded | `None` inherits from the parent |

`tracking_created` is a read-only, timezone-aware UTC datetime. `TrackedAttr` exposes the first
value of each monitored attribute through `tracking_get_original_value(name)`: the value held
when monitoring started, which survives reassignment and `del`. It raises `KeyError` for a name
that was never monitored, and `KeyError` with a different message for a monitored name that has
never held a value.

`TrackedDict(a=1)` keeps keyword data. A keyword starting with `tracking_` that is not an option
raises `TypeError`; store such a key with `TrackedDict({"tracking_x": 1})`.

See [ADR-0004](../decisions/0004-tracked-containers-share-one-keyword-only-option-set.md).

### What auto-convert converts

With `tracking_auto_convert=True`, a container converts only values whose exact type is `dict` or
`list`, recursively. A subclass instance (`defaultdict`, `OrderedDict`, `Counter`, your own
`class Foo(dict)`) is stored as-is: it keeps its type and behavior (a `defaultdict` still builds
missing keys) but its contents are not tracked. Replacing such a value is still recorded as a
change on the container. To track your own types, convert them in `tracking_convert_item`, below.

### Converting items on insert

`TrackedList` and `TrackedDict` call `tracking_convert_item(value, location)` for every value
they store: construction, `append`, `insert`, `extend`, `+=`, item and slice assignment,
`update`, `|=` and `setdefault` (only when the key is missing). `*=` does not call it, since it
only repeats existing items. The hook runs whatever `tracking_auto_convert` is set to. Override it
to wrap values or to reject them:

```python
from typing import Any

from pydatatracker import TrackedDict, TrackedList


class RecordList(TrackedList):
    def tracking_convert_item(self, value: Any, location: Any = "") -> Any:
        if isinstance(value, bytes):
            raise TypeError("bytes are not allowed")
        if isinstance(value, str):
            return TrackedDict({"text": value})
        return super().tracking_convert_item(value, location)


records = RecordList()
records.append("hello")
assert isinstance(records[0], TrackedDict) and records[0]["text"] == "hello"
```

A new tracked result is linked as a child, so its changes are forwarded to the container, and so is
a value that is already tracked and returned unchanged (see
[Storing an already-tracked container](#storing-an-already-tracked-container)). If the hook raises, the
insert is rejected and the container (contents, change log and child links) is left unchanged,
including for batch inserts such as `extend` and `update`. Construction calls the hook inside
`TrackBase.__init__`, so set any state the hook needs before calling `super().__init__()`.

Each value gets exactly one hook call, in depth-first order. A hook that calls the default conversion
through `super()` gets a complete child, with its own values already converted, and may read or
change it.

### Deeply nested input

Auto-convert, writes, `tracking_lock()`, `tracking_unlock()` and `copy()` do not use a Python stack
frame per level of nesting, so they are no longer limited to about 140 levels. Two costs grow with
depth: the `init` entry of each container holds the `repr` of its input, so converting a structure of N levels costs about N squared in time (turn off
the entries with `tracking_record_init=False` for very deep input), and a write at the deepest node
of N levels records one entry in each of its N ancestors. A hook whose result is another container
with an overridden hook converts one level per call and so is limited by the recursion limit.
`copy.deepcopy`, `pickle` and the private `_tracking_known_uuids_tree` helper still recurse
per level, so with Python's default recursion limit they stop at about 160 levels
(`copy.deepcopy`, which recurses for plain containers too), about 500 (the uuid helper) and about
2000 (`pickle`).

A plain `dict` or `list` that contains itself, directly or through other containers, cannot be
converted: auto-convert raises `RecursionError` saying the input refers to itself.

### Type annotations

The package ships `py.typed`. `TrackedList[T]` is a `list[T]` and `TrackedDict[K, V]` is a
`dict[K, V]` to a type checker, so reads return `T` or `V`, writes of the wrong type are errors,
and `TrackedList` takes any iterable (`range`, a tuple, a generator):

```python
from pydatatracker import TrackedDict, TrackedList

ints = TrackedList(range(3))          # TrackedList[int]
ints[0]                               # int
ints.append("text")                   # error: expected "int"
counts: TrackedDict[str, int] = TrackedDict({"a": 1})
counts.get("a")                       # int | None
```

At run time a call on `TrackedList[int]` returns a plain `TrackedList` and nothing is checked: the
parameters are for the checker only. The generic classes add `Generic` to the MRO after `list`
and `dict`; `isinstance`, `type(x)`, `copy`, `deepcopy` and `pickle` are as before. Setting
`__orig_class__`, which Python does after a call on `TrackedList[int]`, is neither recorded nor
copied nor pickled.

With `tracking_auto_convert=True` a stored `dict` or `list` becomes a `TrackedDict` or
`TrackedList`. Both are still a `dict` or `list`, so the declared type stays true, but the
checker reads the declared type, not the tracked one:

```python
rows: TrackedList[dict[str, int]] = TrackedList([{"a": 1}], tracking_auto_convert=True)
rows[0]                               # dict[str, int] to the checker; a TrackedDict at run time
```

Use `isinstance(rows[0], TrackedDict)` to reach the tracking methods of a child. An empty
container needs a type, as an empty `dict` does: `ints: TrackedList[int] = TrackedList()`.
Observers are `Callable[[ChangeLogEntry], object]`, and iterating a `ChangeCollector` yields
`ChangeLogEntry`. `disallow_any_generics` is on for the package's own source.

### Observers

Register observers to receive every `ChangeLogEntry` as it happens. The bundled
`ChangeCollector` stores entries in memory:

```python
from pydatatracker import ChangeCollector, TrackedDict

tracked = TrackedDict()
collector = ChangeCollector()
tracked.tracking_add_observer(collector)
tracked["mode"] = "debug"

assert collector.as_list()[-1].extra["location"] == "mode"
```

Observers are held strongly by default. Pass `weak=True` to `tracking_add_observer` to hold
them weakly (they are dropped silently once garbage collected). The parent-to-child link between
tracked objects is always weak, and a parent that is garbage collected leaves nothing behind on
its children.

Registering an observer that is already registered, at any priority, does not add it twice. At a
different priority the existing registration moves to the new priority; at the same priority
nothing changes. Equal bound methods (`obj.method` written twice) are the same observer.

A change reaches a container's observers in priority order, then its parents in the order they
were linked. A parent is not an observer, so no priority places it between observers: observers
of the child always run before its parents see the change, whatever their priority. Every
observer and every parent runs, in that order, even when an earlier one raises. After they have all
run, a single failure is re-raised as the original exception and several are raised together as
an `ExceptionGroup` (catch with `except*`). Each carries a note naming the change entry. The
mutation and its change entry are already committed when this happens, so do not retry it.
`KeyboardInterrupt` and other `BaseException`s propagate at once.

`async_queue_observer` pushes changes onto an `asyncio.Queue`, and `telemetry_observer()` wraps a
Prometheus-compatible counter to increment labels per action. With no argument it shares one
`pydatatracker_changes` counter per process and needs `prometheus_client`, which this package does
not install: add it yourself or pass your own counter. Observer lists can also be defined
in JSON and loaded with `pydatatracker.config.load_observers_from_json`.

### Exporters

Builders in `pydatatracker.exporters` (`JsonLinesExporter`, `HttpExporter`, `S3Exporter`,
`KafkaExporter`) stream serialized change dicts to external systems.

Exporters run inline in the mutating call, and config files that name callables by dotted path
run code when loaded; see [Observers and exporters run inline](debugging.md#observers-and-exporters-run-inline)
and [Config files are trusted code](debugging.md#config-files-are-trusted-code).

### Demo scripts

- `examples/quick_start.py`, `examples/nested_tree.py` and `examples/tracked_attr.py` are runnable examples of the sections above.
- `uv run python scripts/cli.py demo` writes a tracked change to stdout.
- `uv run python scripts/benchmark.py` measures the overhead of the observability options.

See the [Debugging & Observability Cookbook](debugging.md) for more recipes.

### API Documentation

See the [API Reference](../reference/api.md) for complete documentation of all available functions and classes.

## Next Steps

- Check the [API Reference](../reference/api.md) for complete documentation
- Read [CONTRIBUTING.md](https://github.com/endavis/pydatatracker/blob/main/.github/CONTRIBUTING.md) for contribution guidelines
