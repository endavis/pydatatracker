# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.2] - 2026-12-30

### Changed

- Creating an entry and creating a container cost less again (#283). Median of 7 alternating
  runs, Python 3.12, one machine, in µs for 0.2.1, 0.4.1 and now: `ChangeLogEntry(...)` 1.01,
  2.48 and 1.35; `tracking_create_change(...)` 2.86, 5.14 and 3.47; `TrackedDict` of 2 items with
  its `init` entry 5.90, 10.45 and 6.51; without it 2.51, 4.25 and 2.35. Each plain item of a
  `TrackedDict` costs 0.23, 0.45 and 0.02 µs ((20 items minus 0 items) / 20, no `init` entry),
  and a `TrackedList` of 20 items without `init` 5.64, 10.05 and 2.39 µs. `ChangeLogEntry(...)`
  and `tracking_create_change(...)` stay 1.33 and 1.21 times 0.2.1: storing the nine fields of an
  immutable entry takes about 0.25 µs and copying `extra` into its read-only form about 0.07 µs.
  A plain value such as a number or a string is stored without conversion or link when no
  conversion hook is overridden, and an entry is filled in place. Entries, their order, observer
  calls, locks and rollback are the same.

## [0.4.1] - 2026-12-30

### Changed

- A write costs about as much as in 0.2.1 again (#280). Median of 11 alternating runs, Python
  3.12, one machine, for 0.2.1, 0.4.0 and now: a `TrackedAttr` change 5.24, 8.59 and 5.53 µs;
  `d[k] = v` 5.66, 8.25 and 6.07 µs; `append` 4.88, 6.85 and 5.04 µs; the first assignment of a
  declared field 1.12, 2.50 and 0.57 µs. Storing a plain value such as a number or a string, and
  writing to a container with no observer and no parent, now skip work that had no effect there.
  Entries, their order, observer calls, locks and rollback are the same.

### Fixed

- The 0.3.0 note "A write is no slower" compared before and after #224 only, not with the previous
  release. Writes in 0.3.0 and 0.4.0 were slower than in 0.2.1, as the figures above show for
  0.4.0 (#280).

## [0.4.0] - 2026-12-30

### Added

- `TrackedAttr.tracking_lock_exempt`: declared fields that a whole-object `tracking_lock()` leaves
  writable (#272). A container held only by exempt fields is not locked either. A name that is not
  in `tracking_fields` raises `ValueError` when the class is defined. Classes that do not declare it
  behave as before.

### Fixed

- The 0.3.0 note on overriding `lock`, `unlock`, `last_change` and `changes_since` was wrong about
  `tracking_lock`: an override of it is called when you call it and when an object is attached to a
  parent that is already locked, but not when a parent that already holds the object is locked
  (#272).
- Creating a `TrackedAttr` with `tracking_parent=` set to a locked container raised
  `AttributeError`. It is now created locked, as a `TrackedDict` or `TrackedList` is. A constructor
  that fails after linking to its parent now removes the link, so the parent keeps no half-built
  child (#274).
- A whole-object `tracking_lock()` or `tracking_unlock()` on a `TrackedAttr` now also locks and
  unlocks a child attached with `tracking_parent=` that no field holds, as it does for a
  `TrackedDict` or `TrackedList` parent. Before, a child attached before the lock stayed writable,
  and one attached after it stayed locked after the unlock (#275).

## [0.3.0] - 2026-12-24

### Breaking changes

- `unlock()` on a child now raises `RuntimeError` while any parent locks it, instead of
  clearing the child's flag and letting writes through a locked tree (#194). This applies to
  `TrackedDict`, `TrackedList` and the whole-object `TrackedAttr.unlock()`; nothing is changed
  or logged on refusal. `TrackedAttr.unlock("name")` is unchanged. Migration: unlock the parent
  (which unlocks every child no other parent still locks) instead of the child.
- `del obj.attr` on a monitored `TrackedAttr` attribute now records one `remove` entry
  (`location` is the attribute name, `value` the removed value) and raises `RuntimeError` when the
  attribute or the whole object is locked, like assignment (#192). This reverses the choice
  recorded in #31 and #54, where `del` recorded nothing and ignored locks. Migration: call
  `unlock()` before deleting a locked attribute, and expect a `remove` entry in
  `tracking_changes()` for each delete.
- `TrackedList.sort` takes `key` and `reverse` as keyword-only arguments, as `list.sort` does
  (#228). Migration: write `tl.sort(key=f, reverse=True)`; `tl.sort(f)` and `tl.sort(f, True)`
  now raise `TypeError`. When a key call or comparison raises, the list stays unchanged and no
  entry is recorded; the builtin may leave the list partly sorted.
- `TrackedAttr.lock(name)` and `unlock(name)` now raise `ValueError` for a name that is not
  monitored (neither declared in `_tracking_fields` nor added with
  `tracking_add_attribute_to_monitor`), instead of recording a lock that protected nothing. A
  monitored name that is currently unset can now be locked, which refuses its first assignment.
  `tracking_get_original_value(name)` now raises `KeyError` for a name that was never monitored,
  or monitored but never given a value, instead of returning `None`. Migration: lock only
  monitored names (add the name with `tracking_add_attribute_to_monitor` first), and catch
  `KeyError` where `None` was tested for.

- A call that changes nothing now records no entry (#220). Assigning to a `TrackedList` index or
  slice, a `TrackedDict` key or `update` key, or a monitored `TrackedAttr` attribute the same
  object, or an equal value of the same type, records nothing; `1` replaced by `1.0` or `True`,
  and a type whose `==` raises or returns a non-bool, still records. The new object is stored all
  the same, and an equal but distinct tracked child replaces the old one, which stops forwarding.
  `extend([])`, `+= []`, `*= 1`, `*=` on an empty list, assigning or deleting an empty slice,
  `update()`, `update({})`, `|= {}` and a `setdefault` whose conversion hook stored the key itself
  record nothing either. Migration: do not count on an entry per assignment; compare
  `tracking_changes()` lengths only for calls that change something.
- Observers now run after the call that made the change has finished its own work (#220). A
  change an observer makes to the same tree is recorded at once but its observers run after the
  ones already notified, so every observer, and each parent's history, sees the changes in the
  order they happened; before, a nested change reached the later observers first, and the parent
  history could list it out of order. An observer failure of a nested change is raised by the
  outermost call. Migration: an observer that mutated the tree and relied on being called again
  immediately, inside its own notification, is now called after the current round.
- Observers that keep changing the tree now end with a `RecursionError` ("observers keep changing
  the tree") from the outermost call instead of running without end. The limits are
  `MAX_OBSERVER_CHAIN` (100 links, each change made by an observer reacting to the previous one)
  and `MAX_OBSERVER_REACTIONS` (10,000 changes made by observers reacting to other observers in one
  call); one observer making any number of changes for one event is not limited. Past a limit the
  change and every earlier one stay stored and recorded at every parent, and no further observer
  is called. Migration: bound an observer that changes its own tree by a condition.
- Every deletion now records `remove` with the removed value, and every recorded value is the
  `repr` of the value, so `ast.literal_eval(entry.value)` gives back an equal value of the same
  type (#223). Before, `del d[k]`, `d.pop(k)` and `del l[i]` were recorded as `update`, the string
  `"1"` and the integer `1` were both `1`, and `None` and `"None"` were both `None`. A string is now
  recorded with its quotes (`'done'`, not `done`). This applies to `value`, `old_value`,
  `removed_items`, `data_pre_change`, `data_post_change`, `init_data`, `default` and
  `return_value`; the other extras, `location` included, are unchanged. A text limit now counts the
  quotes. Migration, by method:

  | Method | Before | Now |
  | :--- | :--- | :--- |
  | `d.pop(k)`, `del d[k]`, `del l[i]` | `update`, the removed value | `remove`, the removed value |
  | `del l[a:b]` | `update`, `value` the removed items | `remove`, `value` the removed items |
  | `d.setdefault(k, v)` of a missing key | `update`, no `value` | `add`, `value` the stored default |
  | `d.clear()`, `l.clear()` | `remove`, no `value` | `remove`, `path` `()`, `value` what was removed |
  | `d.update(...)` that adds only new keys, `d \|= ...` | `update` | `add` |
  | `d.update(...)` that replaces a key | `update` | `update`, plus `old_value` |
  | `l.sort()`, `l.reverse()` | `update` | `reorder`, `value` the permutation text |
  | any string value, such as `d["a"] = "x"` | `x` | `'x'` |
  | `None` and the empty string | not shown by `format_data` | shown (`None`, `''`) |

  Code that matched `action == "update"` to find deletions should match `"remove"`; code that
  compared `value` with a string should compare with its `repr`, or parse it with
  `ast.literal_eval`. `format_detailed()` and `tracking_get_formatted_updates()` show the
  parsed value, so a string appears with its quotes.

- A change is stored once and entries cannot be changed (#224). The container that makes a change
  creates one entry; each ancestor records a light view of it with its own `uuid`,
  `tracked_item_uuid`, `path`, `tree` and `extra["location"]`, so a change at depth 10 stores one
  entry and ten small views instead of eleven full copies (4.3 KB instead of 12.8 KB per change).
  Observers of an ancestor receive the view, and everything a reader got from a forwarded entry
  has the same content. Assigning to or deleting an attribute of an entry raises
  `AttributeError`; `extra` is a read-only `dict` whose writes raise `TypeError` (`json.dumps`,
  `==` and `{**extra}` still work, and `extra.copy()` is a plain `dict`); `stack` and `tree` are
  read-only lists that compare equal to a `list`; `to_dict()` returns fresh copies. `add_to_tree`
  is removed, `header_column_width` can no longer be set, and an entry takes no other attributes.
  Migration: build the entry you want with `entry.replace(tree=..., stack=..., uuid=...)` (any of
  `uuid`, `tracked_item_uuid`, `created_time`, `actor`, `stack`, `extra`, `path`, `tree`,
  `truncated`), pass `header_column_width=` to `format_detailed` or `format_data`, and change the
  copy from `to_dict()` rather than `entry.extra`. An entry pickled by an earlier release cannot be
  loaded; export with `to_dict()` to keep entries across releases.
- `lock()` and `unlock()` of a subtree now record one entry per history for the call (#224). Each
  node the call locks still records its own entry, but it no longer reaches a parent that the call
  also locks. Before, `root.lock()` added one entry to `root` per descendant and one to every node
  above it per descendant (a dict with 1,000 children gained 2,002 entries for `lock()` and
  `unlock()`); now `root` gains one and each descendant one. The parents above the node `lock()` was
  called on get one view of its entry, and a parent outside the locked subtree gets one view of
  each of its locked children. A `TrackedAttr` whole-object `lock()` keeps its per-attribute
  entries in its own history only. Migration: read a node's own history for the lock state of the
  node, and do not count on a `lock` or `unlock` entry per descendant in a parent's history.

### Added

- `tracking_uuid`, a read-only property on every container: the id entries carry in
  `tracked_item_uuid` and `tree` (#227).
- `tracking_detach_child(child)` undoes `tracking_parent=`: the child stops forwarding to the parent
  and the parent stops keeping it alive. It records no entry, raises `ValueError` for a child that is
  not attached or that the container really holds, and unlocks a child that only this parent locked
  (#227).
- Public names for the methods and extension points that shared a namespace with user attributes or
  were private: `tracking_lock`, `tracking_unlock`, `tracking_last_change`, `tracking_changes_since`,
  and the class-level hooks `tracking_convert_item`, `tracking_fields` and `tracking_record_init`.
  See Deprecated (#227).
- `__all__` in `pydatatracker.observers`, `pydatatracker.exporters` and `pydatatracker.config`
  (#227).
- `TrackedList[T]` and `TrackedDict[K, V]` are generic, so `TrackedList[int]` and
  `TrackedDict[str, int]` work for a type checker and at run time, and reads return `T` and `V`
  instead of `Any`. `TrackedList` accepts any iterable as data, `__getitem__`, `get`, `pop`,
  `setdefault`, `update` and `__setitem__` have the builtins' overloads, and iterating a
  `ChangeCollector` type-checks. Runtime behavior is unchanged except that `__orig_class__`
  (set by a call on `TrackedList[int]`) is no longer copied or pickled. A type checker now rejects a
  wrong-typed write, such as `TrackedList[int]().append("x")`, and asks for a type on an empty
  container (`ints: TrackedList[int] = TrackedList()`). `tests/package/typed_usage.py` is checked by
  `doit code_type_check`, and `disallow_any_generics` is on for the package source (#226).
- `ChangeLogEntry.replace(**changes)` returns a standalone entry with some attributes replaced;
  `FrozenList` and `ReadOnlyDict` in `pydatatracker.utils.changelog` are the read-only list and
  dict of an entry (#224).
- `ChangeLogEntry` has typed `action`, `method`, `path`, `value` and `old_value`. `path` is a tuple
  of the real keys and indexes from the recording container down to the change, so key `1` and key
  `"1"` differ; `extra` keeps its keys (its values change as described under Breaking changes).
  `FilteredObserver` takes `paths=` (a prefix match, a list in a JSON config). `to_dict()` gains `path` and always serialises to JSON: a key such as `bytes`,
  `date` or `frozenset` is exported as `{"type", "repr"}` instead of raising from the write.
  Rendered values longer than `MAX_RENDERED_LENGTH` (100,000 characters) are cut and end in
  `...<truncated N more characters>`. See [What a change entry contains](docs/usage/change-entries.md)
  and ADR-0005 (#222).
- `old_value` is set on an `update` that replaced a value: the old value of a key, index, slice
  or attribute, and for `dict.update` a `dict` of the replaced values. A first assignment, an
  assignment after `del`, an `add` and a `remove` have none (#223). A new action, `reorder`,
  is recorded by `sort` and `reverse`. Rendering `old_value` costs one more `repr` per
  overwrite, which shows only when the replaced value is large.
- `tests/package/test_entry_replay.py` replays the entries of a `TrackedDict`, `TrackedList` and
  `TrackedAttr` into their contents, as the reference for a consumer (#223).

### Deprecated

These names still work with the same signatures and behavior and raise `DeprecationWarning` at the
caller. They may be removed in 0.4.0 or later, never in the release that first ships the warning
(#227).

| Old | New |
| :--- | :--- |
| `lock()`, `lock(name)` | `tracking_lock()`, `tracking_lock(name)` |
| `unlock()`, `unlock(name)` | `tracking_unlock()`, `tracking_unlock(name)` |
| `last_change()` | `tracking_last_change()` |
| `changes_since(since)` | `tracking_changes_since(since)` |
| `_tracking_convert_item` (hook) | `tracking_convert_item` |
| `_tracking_fields` (class variable) | `tracking_fields` |
| `_tracking_record_init` (class variable) | `tracking_record_init` |

A class that still defines one of the three hooks gets one warning when it is defined, and its
definition keeps working; the most derived definition wins, and the new spelling wins within one
class. `super()._tracking_convert_item(...)` still reaches the default. The package never calls the
old method names, so an override of `lock`, `unlock`, `last_change` or `changes_since` is warned about
at class definition and is no longer called by the package. Override the `tracking_` name instead. An
override of `tracking_lock` is called when you call it and when the object is attached to a parent that
is already locked. It is not called when a parent that already holds the object is locked: that sets
the locks directly. To keep fields writable on a locked `TrackedAttr`, declare them in
`tracking_lock_exempt` (from the next release). A `TrackedAttr` can now have an attribute or
declared field named `lock`, `unlock`, `last_change` or `changes_since`.

### Changed

- `TrackBase` is split into private modules under `pydatatracker.types`, with `TrackBase`
  composing private mixins (#221). The public API and every behavior are unchanged, and
  `from pydatatracker.types._trackbase import TrackBase` still works. The one thing to notice is
  that `type(x).__mro__` of a tracked container lists the private mixin classes between
  `TrackBase` and the builtin base.
- Every surviving mutant of the mutation run is now caught by a test or recorded, with the reason
  it is harmless, in `.config/mutation-accepted.toml` (#261). Code that could never run was removed
  from the private modules on the way; the public API and every behavior are unchanged.
- `docs/usage/performance.md` is rewritten from `scripts/benchmark.py`, which now prints the
  page's tables in one run of under a minute per Python version (#230). It no longer says reads
  run at standard-library speed: `d[k]`, `l[i]` and attribute reads cost a few nanoseconds more than
  a plain read, while `len()` and iteration match. It adds what grows with size and depth.
- The tests of the package moved from `tests/` to `tests/package/`. The mutation-testing
  selection is that directory instead of a list of files, and the sdist ships `tests/package/`,
  `tests/benchmarks/` and `tests/conftest.py` instead of all of `tests/` (#230). The tests of the
  tooling, workflows, hooks and docs stay in `tests/`.
- A write is no slower and a nested write is much faster (#224). Minimum of three alternating
  runs of 40 repeats of 3,000 writes, one machine, before and after: `setitem` on a flat container
  7.9 to 7.7 µs and `append` 10.0 to 9.2 µs; `setitem` one, five and ten levels below the root
  11.3 to 10.4, 23.3 to 18.3 and 38.9 to 26.8 µs. Memory per change, all histories together: 1,209
  to 819 bytes flat, and 2,269 to 1,166, 6,755 to 2,551 and 12,822 to 4,282 bytes at one, five and
  ten levels. `lock()` and `unlock()` of a dict with 1,000 children take 13.5 ms instead of 20.1.
- Containers now share their tree lock through a group that is merged with one pointer, so the
  lock step of linking and unlinking takes constant time instead of walking the subtree (#225).
  Only that step is constant: the cycle check and the recorded `repr` of a link still walk the
  linked subtree. A container removed from a tree (pop, delete, overwrite, clear, attribute
  reassignment) now keeps sharing that tree's lock instead of getting a fresh one, which costs
  parallelism only; use `copy()` for an independent container with a lock of its own. An observer
  that stores a node of its tree into another tree while this thread holds both locks now links the
  node and merges the trees instead of raising `RuntimeError`. The private `RLock._is_owned` is
  no longer used.
- `build_observer_from_config` and `load_observers_from_json` errors name the observer type, the
  missing key or bad callable path, and (for the loader) the entry's index. A missing key is a
  `ConfigKeyError`, a `KeyError` subclass; the exception types are otherwise unchanged (#228).
- `telemetry_observer()` with no argument reuses one `pydatatracker_changes` counter per process,
  so a second call no longer fails on a duplicate Prometheus metric. `prometheus_client` is still
  not declared or installed by this package; the error says to install it (#228).
- `TrackedDict.pop(unhashable, default)` on an empty dict returns the default, `tl *= 1.5` and
  `d.update(a, b)` raise the builtins' `TypeError` messages (#228).
- A change now reaches a container's observers first, in priority order, and then its parents in
  link order. Before, a parent sat among the observers at priority 50, so an observer of the child
  with a priority above 50 ran after the parent saw the change; it now runs before it (#216).
- Registering an observer that is already registered at another priority now moves it to the new
  priority instead of adding a second entry that is called twice. Equal bound methods count as the
  same observer, and the duplicate check is a lookup (#216).
- A container now counts how many times it holds each child instead of rescanning its items
  after every removal (#217). A list reports a child's first index when a change is forwarded,
  found on demand and cached, so `insert`, `pop`, `sort` and `reverse` no longer cost a pass over
  the list per call. The counts are kept per container and copied by `copy`, `deepcopy` and
  `pickle`. A call that raises now puts back the links and counts it made, including those a
  `_tracking_convert_item` hook made through `tracking_parent=`. The private
  `_tracking_present_child_locations` and `_tracking_reindex_child_locations` methods are gone.
  A copy of a child written with `dict.__setitem__`, `list.__setitem__` or `list.append` on the
  base class bypasses tracking and is not counted, so removing the tracked copy unlinks the child.
- Removed the template skeleton's example scripts, the deployment and example pages, and the
  development-workflow half of the usage guide, which described a CLI and server this package does
  not have. `examples/` now holds three runnable scripts that use the package (#211).
- The source distribution now holds only the package, its tests, the docs, the licence, the
  README and the changelog, instead of every tracked file including the development tooling
  (#213).

### Fixed

- A child attached with `tracking_parent=` and then stored in a `TrackedDict` or `TrackedAttr` now
  forwards its changes with the key or attribute that holds it, not with `tracking_location` (#262).
- A value that waited unlinked because it would have closed a cycle, stored at two keys or
  attributes, is reported where it is held once the cycle breaks. Before, it was reported at the
  key it was stored at last, even after that key was removed (#264).
- A mutation-testing run limits the memory of each of its processes, so a mutant that allocates
  without end no longer takes down the machine (#258).
- The mutation-testing run starts again, and a pull-request check now runs its first steps (#256).
- The documented examples now run in the tests (`tests/package/test_doc_examples.py`) and are correct: the
  first usage example, the sort entry's `value`, the JSON observer, the telemetry observer (which needs
  `prometheus_client`, installed separately) and the benchmark commands. `tracking_changes_since`
  is documented as inclusive, and a failed `update`, `|=`, `extend` or `+=` is documented to change
  nothing.
- `format_detailed()` and `tracking_get_formatted_updates()` no longer hide a value that is `None`
  or an empty string, show `Location` whenever the entry has one, list `Old Value` after `Value`,
  and show a text that cannot be parsed (a cut one) in lines of at most 80 characters (#223).
- Copying an entry for a parent no longer renders or cuts its values a second time, so a cut text
  keeps one marker (#223).
- A value stored while it would close a cycle is now linked as soon as a removal in the tree
  breaks the cycle, so its changes reach the container that holds it (#228). Before, it stayed
  unlinked for good. A container still never links itself, and a copy does not carry the wait over.
- Auto-convert no longer raises `RecursionError` on input nested deeper than about 140 levels:
  children are filled from an explicit stack, and forwarding a change, `lock()`, `unlock()`,
  `copy()` and the pre-merge scan of a call's arguments no longer recurse per level either. A
  plain `dict` or `list` that contains itself now raises a `RecursionError` that says so (#228).
- `copy.deepcopy` and `pickle` of a container in a cycle no longer raise `AttributeError` when the
  copy starts from the linked child; the copy keeps the original's links and counts (#242).
- Every mutator, `TrackedAttr` assignment, `start monitoring` and `del obj.attr` now runs through
  one pipeline that builds the entry, records it and notifies (#220). `TrackedList.remove`
  records the element the list held, not the argument (`remove(True)` on `[1]` records `1`). A
  child whose `unlock()` observer raises while it is being stored (list, dict or attribute) now
  stays stored and linked, with the parent's entry recorded, and the failure is raised after the
  call's own state is final; a later failure in the same batch still undoes it. A mutation before
  `super().__init__()` raises `AttributeError` for a list and a dict.
  `lock()` and `unlock()` record every entry before the first observer runs.
- Reading a capped history (`tracking_changes`, `changes_since`, `last_change`,
  `tracking_get_formatted_updates`, `ChangeCollector`) no longer raises "deque mutated during
  iteration" while another thread writes; the read retries a copy and takes no lock (#228).
- `TrackedList` now takes the indexes `list` takes (#215). `__setitem__`, `__delitem__`, `insert`
  and `pop` accept objects with `__index__` (such as `numpy.int64`) and `bool`, and the recorded
  `location` is a plain `int`. A float index raises `TypeError` before anything is converted or
  linked, so `insert(1.5, child)` no longer changes the list or leaves a phantom child. `del` of an
  out-of-range index says `list assignment index out of range`, as `list` does.
- With `tracking_capture_stack=True` and no explicit actor, the actor is now the first frame
  outside the package instead of a line inside `changelog.py`, and the recorded stack skips the
  package's own frames, so its 25-frame limit counts caller frames only (#219).
  `add_to_ignore_in_stack` is now documented in the debugging guide.
- Two threads whose `_tracking_convert_item` hooks return nodes of each other's trees no longer
  deadlock (#225). The hook still runs once per stored value, inside the mutation, and sees the
  container state it saw before. When the other tree's lock is free the link is made at once; when
  it is busy, the call finishes without it and the link is made, with both locks taken in `id`
  order, as the outermost tracked call on that thread ends, before it returns. Until then the value
  is stored but not yet linked: changes to it are not forwarded and the trees are not merged. A
  call that fails leaves nothing behind. The same holds for `tracking_add_attribute_to_monitor`,
  construction with `tracking_parent=`, and a hook that mutates its own container or builds a
  container around a node of another tree.
- A long-lived child stored into many short-lived parents no longer collects one dead observer
  entry per parent, so a store stays constant-cost; a collected parent leaves nothing on its
  children (#216).
- Two threads that link each other's trees no longer deadlock when the tracked value comes in
  a list or tuple of pairs, a generator, a `deque`, a set, a dict view or an object with
  `keys()`, through `update`, `|=`, `extend`, `+=` or slice assignment (#214). Those arguments
  are read once, before the first tree lock is taken. `extend`, `+=`, `update`, `|=` and slice
  assignment on a locked container now raise `RuntimeError` without consuming a generator
  argument (`+=` used to read it first).
- A former parent no longer records an entry for a container it has stopped holding, for example
  when an observer unlinks the child during the notification round (#212). Each tracked call also
  keeps its own change context, so a nested call, or a call from another thread that enters after
  an observer unlinked the object, can no longer wipe it and produce an entry with no action,
  location or value.
- `tracking_get_original_value` returned `None` for attributes added with
  `tracking_add_attribute_to_monitor`; it now returns the value held when monitoring started.
- A stored or removed value whose `repr()` raises no longer leaves the container changed with no
  change entry and no observer notification (#196). The entry records a placeholder such as
  `<unrepresentable Handle: ValueError>`, and snapshots and the `init` entry do the same.
- Assigning a monitored attribute again after a `del` now records an `update` and keeps its
  original value instead of replacing it (#192).
- `unlock()` now clears the lock of an attribute that is unset, so it can be assigned again (#192).
- `lock()` and `unlock()` now finish the whole tree before re-raising observer failures (#193).
  Previously the first observer that raised left the rest of the tree writable and the parent
  without its `lock` entry. Every flag is now set first, every entry is recorded, and then the
  failure is raised: the exception itself when one observer failed, an `ExceptionGroup` when
  several did. `TrackedAttr` follows the same order.
- A child shared by two parents is now locked and logged once by `lock()` and `unlock()`, not
  twice (#193).
- `TrackedAttr` entries recorded during `lock()` now carry `locked=True`, because the object is
  flagged locked before its entries are written (#193).
- Constructing, copying or unpickling a `TrackedAttr`, `TrackedDict` or `TrackedList` subclass
  whose own `__repr__` or `__str__` reads an attribute assigned after `super().__init__()` no
  longer raises with `tracking_record_init=True` (#195). The `init` entry's `init_data` now
  comes from the overridable `_tracking_init_data()` hook: `dict.__repr__` / `list.__repr__`
  for `TrackedDict` / `TrackedList` (equal to `str()` for plain containers), and the class
  name for `TrackedAttr`.

## [0.2.1] - 2026-12-16

### Fixed

- An observer registered with `weak=True` that is a bound method of a builtin, such as
  `some_list.append`, is no longer silently dropped (#172). It is held through a weak reference
  to its owner. When the owner cannot be weakly referenced, it is kept as a strong reference.

## [0.2.0] - 2026-11-06

### Breaking changes

Migration notes for upgrading from 0.1.2:

- **Constructor options are keyword-only and unified** (#69). `TrackedDict`, `TrackedList` and
  `TrackedAttr` take the same keyword-only `tracking_*` options; an unknown option raises
  `TypeError`. `TrackedAttr`'s `tracking_auto_convert` now defaults to `False` — pass
  `tracking_auto_convert=True` to keep converting. `tracking_auto_converted_in` is removed.
  `TrackedDict` rejects `tracking_*` keyword data; pass such keys in a mapping,
  `TrackedDict({"tracking_x": 1})`. `_tracking_get_original_value` is renamed
  `tracking_get_original_value`.
- **Auto-convert only converts exact `dict` and `list`** (#60). Subclasses (`defaultdict`,
  `OrderedDict`, `Counter`, user subclasses) are stored unchanged. To keep converting a type,
  override `_tracking_convert_item`.
- **Already-tracked containers are linked when stored** (#67). Their changes forward to the new
  parent, they take the parent's lock state, and their tree joins the parent's thread lock. Store
  `x.copy()` to keep a container independent.
- **`TrackedDict.pop(missing_key)` raises `KeyError`** like `dict.pop` (#51). Use
  `pop(key, None)` for the old result.
- **Assigning a monitored attribute on a locked `TrackedAttr` raises `RuntimeError`** instead of
  being silently dropped (#54).
- **Observer failures** (#53): every observer now runs; one failure is re-raised as is, several
  as an `ExceptionGroup`. Use `except*` around mutations whose observers may fail, and do not
  retry — the mutation was already applied.
- **`copy()` is an untracked read** (#66, ADR-0002). It records no change entry and no longer
  raises when the container is locked. Code that relied on a `copy` entry in the history, or on
  `RuntimeError` from a locked copy, must read the container or check the lock itself.
- **Construction records only `init`** (#24). No per-item `update` entries; a parent no longer
  receives a child's construction entries when the child is assigned; child logs no longer start
  with `unlock`. Use the parent's add/update entry for the assignment as the creation record.

### Added

- `tracking_max_changes` caps change history; children inherit the parent's cap (#2).
- `_tracking_fields` declares monitored `TrackedAttr` fields on the class, and
  `tracking_record_init` makes the `init` entry optional (#5).
- `_tracking_convert_item(value, location)` hook to convert or reject items on every insert
  path (#6).
- Thread safety: each container tree shares one `RLock` held for the whole of each mutating
  call ([threading guide](docs/usage/threading.md), ADR-0001) (#65).
- `copy.copy`, `copy.deepcopy` and `pickle` produce independent objects with a new id, fresh
  history and no observers (ADR-0002) (#66).
- `tracking_add_observer(..., weak=True)` holds the observer weakly (#4).
- Read-only `tracking_name` and `tracking_created` properties (#69).
- `TrackedList.sort` and `reverse` record the permutation (#93).
- Benchmarks comparing tracked containers against the standard library, with a
  [performance page](docs/usage/performance.md) (#50).

### Changed

- Change-entry and object ids come from `random.getrandbits(128)`; they keep the 32-hex format
  but are no longer version-4 UUIDs and should be treated as opaque (#68).
- No-op operations (`pop` of a missing key with a default, `setdefault` on an existing key,
  `clear()` on an empty container, `sort()`/`reverse()` that keep the order) record nothing
  (#62).
- `tracking_get_formatted_updates` shows the most recent 20 changes, not the oldest (#57).
- Performance: recorded-change lookup is O(1) (#1); the tree lock is taken once per mutating
  call (#88); `TrackedList` skips child re-indexing when it has no children (#64); faster
  trackable checks (#63).
- Docs: observer configs are trusted code, and observers and exporters run inline under the
  tree lock (#73).

### Fixed

- Parent and child no longer keep each other alive through observer links (#4).
- Children assigned into an empty container are linked (#22).
- In-place operators (`+=`, `*=`, `|=`) and slice assignment/deletion are tracked and respect
  the lock (#3, #30).
- `TrackedList` child locations stay correct after `insert`, `pop`, `remove`, `del`, slice
  edits, `sort` and `reverse` (#37, #38); negative indexes are stored and logged as
  non-negative (#55).
- A duplicated child stays linked when one copy is removed (#39).
- Out-of-range `TrackedList` item assignment raises before converting or linking (#47).
- `TrackedAttr`: overwritten or deleted children stop forwarding (#31); declared fields are set
  before being monitored (#32); attributes registered before they are set are tracked (#76);
  type-changing assignments are recorded (#59); `lock(); lock(); unlock()` fully unlocks (#54).
- `ChangeLogEntry.copy` copies its tree and stack lists (#52) and skips stack/actor capture
  (#26).
- `async_queue_observer` raises a clear `RuntimeError` without a running event loop (#53).
- `TrackedList.extend` logs the stored values, so generators are recorded correctly (#61).
- `changes_since` accepts naive datetimes (#58).
- The uuid tree works for lists with equal items (#56).
- Tracking actors docs example reads the actor change (#27).

## [0.1.2] - 2026-11-02

### Changed
- Migrated project tooling to [pyproject-template](https://github.com/endavis/pyproject-template):
  doit tasks, hatch-vcs versioning from git tags, commitizen releases, pre-commit, mkdocs.
- `__version__` is generated from the git tag at build time, so it always matches the
  installed package metadata.

### Fixed
- Change-log entry timestamps are strictly increasing, so `changes_since()` and time ordering
  are correct on platforms with a coarse clock (Windows).
- Replaced the deprecated `asyncio.iscoroutinefunction` in `async_queue_observer`.

## [0.1.0] - 2025-12-04

First release on PyPI.

- Added change history helpers (`last_change`, `changes_since`).
- Made snapshots/stack capture opt-in and introduced `tracking_actor` context manager.
- Provided `ChangeCollector`, logging/JSON observer examples, and benchmarking command.
- Added debugging cookbook and packaging docs.
