# Project: pydatatracker
# Filename: pydatatracker/types/trackeddict.py
#
# File Description: Holds a dictionary implementation with change tracking.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""A dictionary implementation with change tracking capabilities.

This module provides a dictionary class that extends Python's built-in dict with
comprehensive change tracking functionality. It's designed for applications that need
to monitor and log modifications to dictionary data structures. It includes methods for
locking and unlocking the dictionary, notifying observers of changes, and maintaining a
history of original values, making it a valuable tool for monitoring state changes in
an application.

Key Components:
    - TrackedDict: A class that extends TrackBase and dict to monitor data changes.
    - Methods for adding, locking, unlocking, and notifying changes to data.
    - Utility methods for handling data changes, conversions, and tracking.

Features:
    - Tracks all dictionary modifications (add, update, delete)
    - Supports nested tracking of mutable values
    - Maintains parent-child relationships between tracked objects
    - Provides UUID-based identification of tracked items
    - Implements observer pattern for change notifications
    - Locking mechanism to lock the dictionary and prevent changes.
    - Preserves standard dictionary operations
    - Automatic conversion of tracked data values.
    - Supports conversion between tracked and untracked states

Usage:
    - Instantiate TrackedDict to create a dictionary that tracks value changes.
    - Access original values and change logs through provided methods.

Classes:
    - `TrackedDict`: Represents a class that can track dictionary changes.

"""

# Standard Library
from collections.abc import Hashable, Iterable, Iterator
from typing import TYPE_CHECKING, Any, ClassVar, Self, overload

# 3rd Party
# Project
from ._trackbase import (
    _SCALAR_TYPES,
    TrackBase,
    _call_context,
    _stores_scalars_as_is,
    _tracking_populate,
    _TrackingKind,
    check_lock,
    materialises_iterables,
    merges_trees,
    track_changes,
)

if TYPE_CHECKING:
    from _typeshed import SupportsKeysAndGetItem


# Sentinel distinguishing "no default given" from an explicit ``default=None``.
_MISSING: Any = object()


class TrackedDict[K, V](TrackBase, dict[K, V]):
    """A dictionary class that tracks changes to its items.

    This class extends both TrackBase and Python's built-in dict to provide
    comprehensive change tracking capabilities. It is designed for applications
    that require monitoring and logging modifications to dictionary data structures.
    The class includes methods for locking and unlocking the dictionary, notifying
    observers of changes, and maintaining a history of original values.

    ``TrackedDict[str, int]`` is a dict of ``str`` to ``int`` to a type checker, and reads
    return ``int``. With ``tracking_auto_convert=True`` a stored ``dict`` or ``list``
    becomes a ``TrackedDict`` or ``TrackedList``, which is a ``dict`` or ``list``, so the
    declared type stays true; the checker just does not know the stored value is tracked.

    """

    _tracking_kind: ClassVar[_TrackingKind] = "TrackedDict"
    _tracking_subscript_locations: ClassVar[bool] = True

    def _tracking_init_data(self) -> str:
        """Return ``dict.__repr__(self)``, never the subclass's own ``__repr__``.

        A placeholder replaces the text when a stored value's ``repr()`` raises.
        """
        try:
            return dict.__repr__(self)
        except Exception as exc:
            return f"<unrepresentable {type(self).__name__}: {type(exc).__name__}>"

    @overload
    def __init__(
        self,
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self: "TrackedDict[str, V]",
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
        **kwargs: V,
    ) -> None: ...

    @overload
    def __init__(
        self,
        map: "SupportsKeysAndGetItem[K, V]",
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self: "TrackedDict[str, V]",
        map: "SupportsKeysAndGetItem[str, V]",
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
        **kwargs: V,
    ) -> None: ...

    @overload
    def __init__(
        self,
        m: Iterable[tuple[K, V]],
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self: "TrackedDict[str, V]",
        m: Iterable[tuple[str, V]],
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
        **kwargs: V,
    ) -> None: ...

    @overload
    def __init__(
        self: "TrackedDict[str, str]",
        m: Iterable[list[str]],
        /,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
    ) -> None: ...

    def __init__(  # type: ignore[misc]  # mypy cannot match ``*args``/``**kwargs`` to overloads
        self,
        *args: Any,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
        **kwargs: Any,
    ) -> None:
        """Initialize the tracked dictionary with optional tracking parameters.

        This constructor initializes the tracked dictionary with optional parameters
        for tracking configuration. It sets up the dictionary and tracking base class
        with the provided arguments.

        Args:
            *args: Positional arguments to initialize the dictionary.
            tracking_name: Optional name for tracking purposes.
            tracking_auto_convert: Boolean flag to enable/disable auto-conversion.
            tracking_parent: Optional parent tracking object.
            tracking_location: Optional string for tracking location context.
            tracking_record_init: Whether to record the ``init`` entry; None inherits.
            tracking_max_changes: Cap on stored change entries (oldest dropped); None
                inherits from the parent, else unbounded.
            **kwargs: Keyword arguments to initialize the dictionary. A key starting
                with ``tracking_`` that is not a documented option raises ``TypeError``.

        """
        if kwargs:
            reserved = sorted(key for key in kwargs if key.startswith("tracking_"))
            if reserved:
                msg = (
                    f"TrackedDict got unexpected tracking option(s) {reserved}. "
                    'Keyword keys starting with "tracking_" are reserved for options; '
                    'pass such data as a mapping instead, e.g. TrackedDict({"tracking_x": 1}).'
                )
                raise TypeError(msg)
        dict.__init__(self, *args, **kwargs)
        TrackBase.__init__(
            self,
            tracking_name=tracking_name,
            tracking_auto_convert=tracking_auto_convert,
            tracking_parent=tracking_parent,
            tracking_location=tracking_location,
            tracking_capture_snapshots=tracking_capture_snapshots,
            tracking_capture_stack=tracking_capture_stack,
            tracking_record_init=tracking_record_init,
            tracking_max_changes=tracking_max_changes,
            tracking_delimiter=":",
        )

    def _tracking_convert_all_values(self) -> None:
        """Convert all values in the dictionary to tracked objects.

        Iterates through all key-value pairs in the dictionary and converts each value
        to a tracked object if it is not already one. This ensures that all values in
        the dictionary are trackable and can be monitored for changes.

        Values are stored through ``dict.__setitem__`` so construction records no
        per-item change entries; only the container's own ``init`` entry is logged.

        When every value is an exact scalar and no conversion hook is overridden, there is
        nothing to convert, link or store, so the populator is not started.

        """
        cls = type(self)
        if (
            cls._tracking_convert_steps is _DICT_STEPS
            and _stores_scalars_as_is(cls, _DICT_LINK)
            and _SCALAR_TYPES.issuperset(map(type, dict.values(self)))
        ):
            return
        _tracking_populate(self)

    def _tracking_convert_steps(self) -> Iterator[None]:
        """Convert and store the values one at a time, yielding after each.

        ``_tracking_populate`` drives this, filling child containers between steps, so
        nested input does not recurse one level per container. An exact scalar is passed
        over when no conversion hook is overridden.
        """
        plain = _stores_scalars_as_is(type(self), _DICT_LINK)
        for key, value in list(dict.items(self)):
            if plain and value.__class__ in _SCALAR_TYPES:
                continue
            dict.__setitem__(self, key, self._tracking_store_item(value, key))
            yield

    def _tracking_held_values(self) -> Iterable[Any]:
        """Return every value, one per key."""
        return dict.values(self)

    def _tracking_link_stored_value(self, value: Any, location: Any) -> None:
        """Count one stored occurrence, flagging a child whose first key may have moved.

        A child already linked that is stored under a key already in the dict may now be
        first at a different key than its recorded location. It is flagged for a rescan
        the next time its location is fixed. A new key goes last, so it cannot become the
        first of several occurrences.

        Args:
            value: The stored value.
            location: The key it is stored under.

        """
        if value.__class__ not in _SCALAR_TYPES and self._tracking_is_trackable(value):
            entry = self._tracking_child_tracked_items.get(value._tracking_uuid)
            if entry is not None and dict.__contains__(self, location):
                entry["rescan"] = True
        super()._tracking_link_stored_value(value, location)

    def _tracking_relocate_child(self, entry: dict[str, Any]) -> None:
        """Point a still-held child at the first key holding it, scanning only if needed.

        The scan runs when the entry is flagged for one or its recorded key no longer
        holds the child.

        Args:
            entry: The child's entry in ``_tracking_child_tracked_items``.

        """
        item = entry["item"]
        if not entry["rescan"] and dict.get(self, entry["location"], _MISSING) is item:
            return
        for key, value in dict.items(self):
            if value is item:
                entry["location"] = key
                break
        entry["rescan"] = False

    @check_lock
    @track_changes
    def __delitem__(self, key: K) -> None:
        """Delete a key-value pair from the dictionary and track the change.

        This method deletes a key-value pair from the dictionary while tracking the
        operation. The tracking context is updated with details about the removed
        item, including its previous value and location.

        Args:
            key: The key to delete from the dictionary.

        Raises:
            KeyError: If the key is not found in the dictionary.

        Example:
            >>> tracked = TrackedDict({'a': 1, 'b': 2})
            >>> del tracked['a']  # Deletion is tracked
            >>> del tracked['c']  # Raises KeyError

        """
        ctx = _call_context(self)
        try:
            old_item = self[key]
        except KeyError:
            old_item = None

        super().__delitem__(key)
        self._tracking_release_child(old_item)

        if old_item is not None:
            ctx.setdefault("removed_items", []).append(old_item)
        ctx["action"] = "remove"
        ctx["value"] = old_item
        ctx["location"] = key

    @merges_trees
    @check_lock
    @track_changes
    def __setitem__(self, key: K, value: V) -> None:
        """Set a key-value pair in the dictionary and track the change.

        This method sets a key-value pair in the dictionary while tracking the
        operation. The tracking context is updated with details about the new or
        updated item, including its value and location.

        Args:
            key: The key to set in the dictionary.
            value: The value to associate with the key.

        Raises:
            TypeError: If the key is of an unhashable type.

        Example:
            >>> tracked = TrackedDict()
            >>> tracked['a'] = 1  # Addition is tracked
            >>> tracked['a'] = 2  # Update is tracked

        Setting an existing key to the same object, or an equal value of the same type,
        records nothing. The new object is stored all the same: an equal but distinct
        tracked child replaces the old one, which stops forwarding.

        """
        ctx = _call_context(self)
        action = "update" if key in self else "add"
        old_item: Any = dict.__getitem__(self, key) if action == "update" else None

        value = self._tracking_store_item(value, key)
        # Read after the hook ran: a hook may have changed the dict.
        replaced = dict.get(self, key, _MISSING)
        super().__setitem__(key, value)
        self._tracking_release_child(replaced, relocate=replaced is not value)
        if old_item is not None and old_item is not value:
            ctx.setdefault("removed_items", []).append(old_item)

        if action == "update":
            ctx["_replaces"] = [(old_item, value)]
            if replaced is not _MISSING:
                ctx["old_value"] = replaced
        ctx["action"] = action
        ctx["value"] = value
        ctx["location"] = key

    @overload
    def pop(self, key: K, /) -> V: ...

    @overload
    def pop(self, key: K, default: V, /) -> V: ...

    @overload
    def pop[T](self, key: K, default: T, /) -> V | T: ...

    @check_lock
    @track_changes
    def pop(self, key: K, default: Any = _MISSING) -> Any:
        """Remove and return the value for a specified key from the dictionary.

        This method removes the specified key from the dictionary and returns its
        value. If the key is not found, ``default`` is returned when given;
        otherwise ``KeyError`` is raised and no change entry is recorded. The
        removal is tracked, and the tracking context is updated with details about
        the removed item.

        Args:
            key: The key to remove from the dictionary.
            default: The value to return if the key is not found. When omitted,
                a missing key raises ``KeyError``.

        Returns:
            The value associated with the key if found, otherwise ``default``.

        Raises:
            KeyError: If the key is not found and no default value is provided.

        Example:
            >>> tracked = TrackedDict({'a': 1, 'b': 2})
            >>> value = tracked.pop('a')  # Returns 1 and tracks removal
            >>> value = tracked.pop('c', 3)  # Returns the default 3

        """
        ctx = _call_context(self)
        # An empty dict never hashes the key, so an unhashable key is missing, as in ``dict``.
        if dict.__len__(self) == 0 or not dict.__contains__(self, key):
            if default is _MISSING:
                raise KeyError(key)
            return default  # no-op: leave "action" unset so nothing is recorded
        value = super().pop(key)
        self._tracking_release_child(value)
        ctx.setdefault("removed_items", []).append(value)
        ctx["value"] = value

        ctx["action"] = "remove"
        ctx["location"] = key
        return value

    @check_lock
    @track_changes
    def popitem(self) -> tuple[K, V]:
        """Remove and return a (key, value) pair from the dictionary.

        This method removes and returns a (key, value) pair from the dictionary. The
        removal operation is tracked, and the tracking context is updated with details
        about the removed item.

        Returns:
            A tuple containing the key and value of the removed item.

        Raises:
            KeyError: If the dictionary is empty.

        Example:
            >>> tracked = TrackedDict({'a': 1, 'b': 2})
            >>> key, value = tracked.popitem()  # Removes and returns a pair
            >>> key, value = tracked.popitem()  # Removes and returns another pair

        """
        ctx = _call_context(self)
        key, value = super().popitem()
        self._tracking_release_child(value)

        ctx["action"] = "remove"
        ctx.setdefault("removed_items", []).append(value)
        ctx["value"] = value
        ctx["location"] = key

        return key, value

    @overload
    def update(self, m: "SupportsKeysAndGetItem[K, V]", /, **kwargs: V) -> None: ...

    @overload
    def update(self, m: Iterable[tuple[K, V]], /, **kwargs: V) -> None: ...

    @overload
    def update(self: "TrackedDict[str, V]", /, **kwargs: V) -> None: ...

    @materialises_iterables(  # type: ignore[misc]  # mypy cannot match ``*args`` to overloads
        lambda *args: range(len(args)), mapping=True
    )
    @merges_trees(pairs=True)
    @check_lock
    @track_changes
    def update(self, *args: Any, **kwargs: Any) -> None:
        """Update dictionary with elements from iterable of key/value pairs.

        This method updates the tracked dictionary with key-value pairs from another
        dictionary or an iterable of key-value pairs. The update operation is tracked,
        and the tracking context is updated with details about the added or updated
        items.

        Args:
            *args: Positional arguments containing dictionaries or iterables of
                key-value pairs to update the dictionary with.
            **kwargs: Keyword arguments representing key-value pairs to update the
                dictionary with.

        Example:
            >>> tracked = TrackedDict({'a': 1})
            >>> tracked.update({'b': 2})  # Updates with new key-value pair
            >>> tracked.update(a=3)  # Updates existing key-value pair

        An update that adds no key and replaces every existing value with the same
        object, or an equal value of the same type, records nothing; an empty update
        is one. The new objects are stored all the same.

        """
        ctx = _call_context(self)
        if len(args) > 1:
            raise TypeError(f"update expected at most 1 argument, got {len(args)}")
        removed_items: list[Hashable] = []
        replaced: list[Any] = []
        old_values: dict[Hashable, Any] = {}
        pairs: list[tuple[Any, Any]] = []
        all_existing = True
        transformed_data: dict[Any, Any] = {}
        incoming = dict(*args, **kwargs)
        converted_values = self._tracking_store_items(
            (value, key) for key, value in incoming.items()
        )
        for key, converted in zip(incoming, converted_values, strict=True):
            if key in self:
                old = dict.__getitem__(self, key)
                replaced.append(old)
                old_values[key] = old
                pairs.append((old, converted))
                if old is not converted:
                    removed_items.append(old)
            else:
                all_existing = False
            transformed_data[key] = converted
        super().update(transformed_data)
        for old in replaced:
            self._tracking_release_child(old)

        if all_existing:
            ctx["_replaces"] = pairs
        # Only new keys is an add; any replaced value makes the call an update.
        ctx["action"] = "update" if replaced else "add"
        if replaced:
            ctx["old_value"] = old_values
        ctx["removed_items"] = removed_items
        ctx["value"] = transformed_data
        ctx["path"] = ()

    @overload
    def setdefault[T](
        self: "TrackedDict[K, T | None]", key: K, default: None = None, /
    ) -> T | None: ...

    @overload
    def setdefault(self, key: K, default: V, /) -> V: ...

    @merges_trees
    @check_lock
    @track_changes
    def setdefault(self, key: K, default: Any = None) -> Any:
        """Set a default value for a key if it is not already in the dictionary.

        This method sets a default value for a specified key if the key is not already
        present in the dictionary. The operation is tracked, and the tracking context
        is updated with details about the default value and the return value.

        Args:
            key: The key to check in the dictionary.
            default: The default value to set if the key is not found.

        Returns:
            The value associated with the key if it exists, otherwise the default value.

        Raises:
            TypeError: If the key is of an unhashable type.

        Example:
            >>> tracked = TrackedDict({'a': 1})
            >>> value = tracked.setdefault('b', 2)  # Sets default and tracks
            >>> value = tracked.setdefault('a', 3)  # Returns existing value

        A key that is already present, or that a ``tracking_convert_item`` hook stored
        itself, records nothing.

        """
        ctx = _call_context(self)
        original_default = default

        if key in self:
            return dict.__getitem__(self, key)  # no-op: records nothing
        default = converted_default = self._tracking_store_item(default, key)
        # A hook may have set the key itself; then the converted default is not stored.
        hook_set_key = dict.__contains__(self, key)
        default = super().setdefault(key, default)
        if hook_set_key:
            self._tracking_release_child(converted_default)
            return default  # the hook stored the key: nothing was set here, records nothing

        ctx["action"] = "add"
        ctx["location"] = key
        ctx["value"] = default
        ctx["default"] = original_default
        ctx["return_value"] = default
        return default

    @check_lock
    @track_changes
    def clear(self) -> None:
        """Clear all items from the dictionary and track the operation.

        This method removes all key-value pairs from the dictionary. The clear
        operation is tracked, and the tracking context is updated with details
        about the removed items.

        Raises:
            RuntimeError: If the dictionary is locked and cannot be modified.

        Example:
            >>> tracked = TrackedDict({'a': 1, 'b': 2})
            >>> tracked.clear()  # Clears all items and tracks the operation

        """
        ctx = _call_context(self)
        if not dict.__len__(self):
            return  # no-op: records nothing
        old_items = list(dict.values(self))
        ctx["value"] = dict(dict.items(self))
        ctx["path"] = ()
        for item in old_items:
            ctx.setdefault("removed_items", []).append(item)

        super().clear()
        for item in old_items:
            self._tracking_release_child(item)

        ctx["action"] = "remove"

    def copy(self, untracked: bool = True) -> dict[K, V]:
        """Return a copy of the dictionary; this is a read.

        It records no change entry and works on a locked dictionary. The result is
        always a plain ``dict``, never tracked. For an independent tracked copy use
        ``copy.copy``, ``copy.deepcopy`` or ``pickle``.

        Args:
            untracked: If True (the default) the copy is deep, with nested tracked
                values converted to plain ``dict``/``list``. If False it is the
                shallow ``dict.copy`` result.

        Returns:
            A plain ``dict``.

        Example:
            >>> tracked = TrackedDict({'a': 1})
            >>> plain = tracked.copy()  # deep plain dict
            >>> shallow = tracked.copy(untracked=False)  # shallow plain dict

        """
        return self._tracking_convert_to_untrackable(self) if untracked else super().copy()

    def _tracking_copy_payload(self) -> Any:
        """Return the items for a copy."""
        return list(dict.items(self))

    def _tracking_restore_payload(self, payload: Any) -> None:
        """Fill the dictionary without tracking or conversion."""
        dict.update(self, payload)

    def _tracking_tree_children(self) -> Iterator[tuple[str, Any, bool]]:
        """Yield one ``(['key'], value, is_last)`` row per key."""
        left = list(self.keys())
        for key in self:
            left.remove(key)
            yield f"['{key}']", self[key], not left

    def __ior__(  # type: ignore[misc, override]  # pyright: ignore[reportIncompatibleMethodOverride]
        self, other: "SupportsKeysAndGetItem[K, V] | Iterable[tuple[K, V]]"
    ) -> Self:
        """In-place OR operation (``|=``) override for TrackedDict.

        Delegates to :meth:`update`, so it records one ``update`` change, converts and
        links new children, unlinks replaced ones, and raises ``RuntimeError`` when
        locked.

        Args:
            other: A mapping or an iterable of key/value pairs.

        Returns:
            This dictionary.

        Example:
            >>> tracked_dict = TrackedDict({'a': 1})
            >>> tracked_dict |= {'b': 2}  # Tracked as an update

        """
        self.update(other)
        return self


# The default steps and link of ``TrackedDict``, to tell at run time that a subclass changed them.
_DICT_STEPS = TrackedDict._tracking_convert_steps
_DICT_LINK = TrackedDict._tracking_link_stored_value
