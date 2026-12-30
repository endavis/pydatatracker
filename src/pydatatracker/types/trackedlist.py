# Project: pydatatracker
# Filename: pydatatracker/types/trackedlist.py
#
# File Description: Holds a list implementation with change tracking.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Module for monitoring and managing a list with tracking capabilities.

This module provides the `TrackedList` class, which allows for the tracking
of changes to lists and the management of relationships between their children.
It includes methods for locking and unlocking the list, notifying observers of
changes, and maintaining a history of original values, making it a valuable tool
for monitoring state changes in an application.

Key Components:
    - TrackedList: A class that extends TrackBase and list to monitor list
        changes.
    - Methods for adding, locking, unlocking, and notifying changes to the list.
    - Utility methods for handling list item changes, conversions, and tracking.

Features:
    - Automatic conversion of tracked values.
    - Management of parent-child relationships for tracked children.
    - Notification system for observers when list data changes occur.
    - Locking mechanism to prevent modifications to the list
    - Comprehensive logging of data changes and original values.

Usage:
    - Instantiate TrackedList to create an object that tracks list changes.
    - Lock and unlock the list using `lock` and `unlock` methods.
    - Access original values and change logs through provided methods.

Classes:
    - `TrackedList`: Represents a class that can track list changes.

"""

# Standard Library
import operator
from collections.abc import Callable, Iterable, Iterator
from typing import TYPE_CHECKING, Any, ClassVar, Self, SupportsIndex, cast, overload

# 3rd Party
# Project
from ._trackbase import (
    _SCALAR_TYPES,
    TrackBase,
    TrackingContext,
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
    from _typeshed import SupportsRichComparison, SupportsRichComparisonT


def _normalize_index(index: object) -> int:
    """Return ``index`` as a plain ``int``, raising the ``TypeError`` ``list`` raises."""
    if not hasattr(type(index), "__index__"):
        raise TypeError(f"list indices must be integers or slices, not {type(index).__name__}")
    return int(operator.index(index))  # type: ignore[arg-type]


class TrackedList[T](TrackBase, list[T]):
    """A list class that tracks changes to its items.

    This class extends both TrackBase and Python's built-in list to provide
    comprehensive change tracking capabilities. It is designed for applications
    that require monitoring and logging modifications to dictionary data structures.
    The class includes methods for locking and unlocking the list, notifying
    observers of changes, and maintaining a history of original values.

    ``TrackedList[int]`` is a list of ``int`` to a type checker, and reads return ``int``.
    With ``tracking_auto_convert=True`` a stored ``dict`` or ``list`` becomes a
    ``TrackedDict`` or ``TrackedList``, which is a ``dict`` or ``list``, so the declared
    type stays true; the checker just does not know the stored value is tracked.

    """

    _tracking_kind: ClassVar[_TrackingKind] = "TrackedList"
    _tracking_subscript_locations: ClassVar[bool] = True

    def _tracking_init_data(self) -> str:
        """Return ``list.__repr__(self)``, never the subclass's own ``__repr__``.

        A placeholder replaces the text when a stored value's ``repr()`` raises.
        """
        try:
            return list.__repr__(self)
        except Exception as exc:
            return f"<unrepresentable {type(self).__name__}: {type(exc).__name__}>"

    def __init__(
        self,
        data: Iterable[T] | None = None,
        *,
        tracking_name: str | None = None,
        tracking_auto_convert: bool = False,
        tracking_parent: "TrackBase | None" = None,
        tracking_location: str | None = "",
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
    ) -> None:
        """Initialize the tracked list.

        This constructor initializes the tracked list with optional initial data,
        tracking settings, and parent-child relationship management.

        Args:
            data: The initial data for the list.
            tracking_name: Optional name, read back through ``tracking_name``.
            tracking_auto_convert: Whether to automatically convert values.
            tracking_parent: The parent tracking object.
            tracking_location: The location of the tracking object.
            tracking_capture_snapshots: Record before/after reprs; None inherits.
            tracking_capture_stack: Record call stacks; None inherits.
            tracking_record_init: Whether to record the ``init`` entry; None inherits.
            tracking_max_changes: Cap on stored change entries (oldest dropped); None
                inherits from the parent, else unbounded.

        """
        if data is None:
            data = []
        list.__init__(self, data)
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
            tracking_delimiter="|",
        )

    def _tracking_convert_all_values(self) -> None:
        """Convert all values in the list to tracked objects.

        Iterates through all items in the list and converts each value to a tracked
        object if it is not already one. This ensures that all values in the list are
        trackable and can be monitored for changes.

        Values are stored through ``list.__setitem__`` so construction records no
        per-item change entries; only the container's own ``init`` entry is logged.

        When every item is an exact scalar and no conversion hook is overridden, there is
        nothing to convert, link or store, so the populator is not started.

        """
        cls = type(self)
        if (
            cls._tracking_convert_steps is _LIST_STEPS
            and _stores_scalars_as_is(cls, _LIST_LINK)
            and _SCALAR_TYPES.issuperset(map(type, list.__iter__(self)))
        ):
            return
        _tracking_populate(self)

    def _tracking_convert_steps(self) -> Iterator[None]:
        """Convert and store the values one at a time, yielding after each.

        ``_tracking_populate`` drives this, filling child containers between steps, so
        nested input does not recurse one level per container. An exact scalar is passed
        over when no conversion hook is overridden.
        """
        plain = _stores_scalars_as_is(type(self), _LIST_LINK)
        for index, value in enumerate(list(list.__iter__(self))):
            if plain and value.__class__ in _SCALAR_TYPES:
                continue
            list.__setitem__(self, index, self._tracking_store_item(value, index))
            yield

    def _tracking_held_values(self) -> Iterable[Any]:
        """Return every item, one per occurrence."""
        return list.__iter__(self)

    def _tracking_child_location(self, entry: dict[str, Any]) -> Any:  # an index
        """Return the index of the first occurrence of the child of ``entry``.

        The index is found when asked and cached in the entry. A child held once is
        trusted at its cached index while that index still holds it, so forwarding does
        not scan a list nothing has moved in. Before the first occurrence is written
        (a store the container has not yet completed) the stored location is returned
        and not cached.

        Args:
            entry: The child's entry in ``_tracking_child_tracked_items``.

        Returns:
            The first index holding the child.

        """
        if entry["count"] <= 0:
            return entry["location"]
        item = entry["item"]
        cached = entry["location"]
        if (
            entry["count"] == 1
            and type(cached) is int
            and 0 <= cached < list.__len__(self)
            and list.__getitem__(self, cached) is item
        ):
            return cached
        try:
            index = operator.indexOf(map(id, list.__iter__(self)), id(item))
        except ValueError:
            return cached
        entry["location"] = index
        return index

    @overload
    def __setitem__(self, index: SupportsIndex, item: T) -> None: ...

    @overload
    def __setitem__(self, index: slice, item: Iterable[T]) -> None: ...

    @materialises_iterables(lambda index, *_: [1] if isinstance(index, slice) else [])
    @merges_trees
    @check_lock
    @track_changes
    def __setitem__(self, index: SupportsIndex | slice, item: Any) -> None:
        """Set an item or a slice in the tracked list.

        An int index sets one item, converting it to a tracked value if necessary.
        A slice assigns an iterable, converting each new value, and is recorded as a
        single ``update`` whose location is ``repr(index)`` (for example
        ``"slice(0, 2, None)"``); old items no longer held are unlinked.

        Nothing is recorded when every replaced value is the same object as, or an
        equal value of the same type as, the one it replaces (an empty slice assigned
        to an empty slice included). The new object is stored all the same: an equal
        but distinct tracked child replaces the old one, which stops forwarding.

        Args:
            index: The index or slice at which to set the item(s).
            item: The item to set, or an iterable of items for a slice.

        Raises:
            TypeError: If the index is neither an integer, an object with ``__index__``
                nor a slice.
            IndexError: If an int index is out of range; nothing is converted, linked
                or recorded.
            ValueError: If an extended slice is assigned a sequence of the wrong size.

        """
        ctx = _call_context(self)
        if isinstance(index, slice):
            self._tracking_set_slice(ctx, index, item)
            return

        index = _normalize_index(index)

        try:
            old_item = self[index]
        except IndexError:
            raise IndexError("list assignment index out of range") from None

        if index < 0:
            index += len(self)

        item = self._tracking_store_item(item, index)
        # Read after the hook ran: a hook may have changed the list.
        replaced = list.__getitem__(self, index)
        super().__setitem__(index, item)
        self._tracking_release_child(replaced)

        if old_item is not None and old_item is not item:
            ctx.setdefault("removed_items", []).append(old_item)
        ctx["_replaces"] = [(old_item, item)]
        ctx["action"] = "update"
        ctx["old_value"] = replaced
        ctx["value"] = item
        ctx["location"] = index

    def _tracking_set_slice(self, ctx: TrackingContext, index: slice, items: Iterable[Any]) -> None:
        """Assign ``items`` to a slice and fill the tracking context.

        The values are snapshotted first, so ``tl[:] = tl`` and generators are safe.
        An extended-slice size mismatch raises before anything is converted or linked.

        Args:
            index: The slice being assigned.
            items: The iterable of new values.

        Raises:
            ValueError: If an extended slice is assigned a sequence of the wrong size.

        """
        values = list(items)
        old_items = list(list.__getitem__(self, index))
        start, _stop, step = index.indices(len(self))
        if step != 1 and len(old_items) != len(values):
            raise ValueError(
                f"attempt to assign sequence of size {len(values)} "
                f"to extended slice of size {len(old_items)}"
            )

        converted = self._tracking_store_items(
            (value, start + position * step) for position, value in enumerate(values)
        )
        replaced = list(list.__getitem__(self, index))
        list.__setitem__(self, index, converted)
        for old in replaced:
            self._tracking_release_child(old)

        kept = {id(new) for new in converted}
        removed = [old for old in old_items if id(old) not in kept]
        if removed:
            ctx.setdefault("removed_items", []).extend(removed)
        if len(old_items) == len(converted):
            ctx["_replaces"] = list(zip(old_items, converted, strict=True))
        ctx["action"] = "update"
        ctx["old_value"] = replaced
        ctx["value"] = converted
        ctx["location"] = repr(index)
        ctx["path"] = ()

    @check_lock
    @track_changes
    def __delitem__(self, index: SupportsIndex | slice) -> None:
        """Delete an item or a slice from the tracked list.

        An int index deletes one item. A slice deletes every item it covers and is
        recorded as a single ``remove`` whose location is ``repr(index)``; the removed
        items are unlinked. A slice that covers nothing records nothing.

        Args:
            index: The index or slice to delete.

        Raises:
            TypeError: If the index is neither an integer, an object with ``__index__``
                nor a slice.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> del tracked_list[1]  # Deletion is tracked
            >>> del tracked_list[0:2]  # Slice deletion is tracked
            >>> del tracked_list[5]  # Raises IndexError

        """
        ctx = _call_context(self)
        if isinstance(index, slice):
            old_items = list(list.__getitem__(self, index))
            if not old_items:
                return  # no-op: records nothing
            super().__delitem__(index)
            for old in old_items:
                self._tracking_release_child(old)
            ctx.setdefault("removed_items", []).extend(old_items)
            ctx["action"] = "remove"
            ctx["value"] = old_items
            ctx["location"] = repr(index)
            ctx["path"] = ()
            return

        index = _normalize_index(index)

        try:
            old_item = self[index]
        except IndexError:
            raise IndexError("list assignment index out of range") from None
        if index < 0:
            index += len(self)
        super().__delitem__(index)
        self._tracking_release_child(old_item)

        ctx.setdefault("removed_items", []).append(old_item)
        ctx["action"] = "remove"
        ctx["value"] = old_item
        ctx["location"] = index

    @merges_trees
    @check_lock
    @track_changes
    def append(self, item: T) -> None:
        """Append an item to the tracked list.

        This method appends an item to the end of the tracked list, converting
        the item to a tracked value if necessary. It also updates the tracking
        context with the action details.

        Args:
            item: The item to append to the list.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.append(4)  # Append is tracked
            >>> tracked_list.append('a')  # Append is tracked

        """
        ctx = _call_context(self)
        index = len(self)
        item = self._tracking_store_item(item, index)
        super().append(item)

        ctx["action"] = "add"
        ctx["value"] = item
        ctx["location"] = index

    @materialises_iterables(lambda *args: range(len(args)))
    @merges_trees
    @check_lock
    @track_changes
    def extend(self, items: Iterable[T]) -> None:
        """Extend the tracked list with items from another list.

        This method extends the tracked list by appending items from another list,
        converting each item to a tracked value if necessary. It also updates the
        tracking context with the action details. Extending with nothing records
        nothing.

        Args:
            items: The iterable of items to extend the tracked list with. It is
                consumed once; the change log records the stored values.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.extend([4, 5])  # Extend is tracked
            >>> tracked_list.extend(['a', 'b'])  # Extend is tracked

        """
        ctx = _call_context(self)
        items = list(items)
        if not items:
            return  # no-op: records nothing
        count = len(self)
        new_data = self._tracking_store_items(
            (item, count + offset) for offset, item in enumerate(items)
        )
        super().extend(new_data)

        extend_length = len(new_data)
        current_leng = len(self)

        locations = [str(i) for i in range(current_leng - extend_length, current_leng)]
        location = ",".join(locations)

        ctx["action"] = "add"
        ctx["value"] = new_data
        ctx["location"] = location
        ctx["path"] = ()

    def __iadd__(self, other: Iterable[T]) -> Self:  # type: ignore[misc, override]
        """Extend the list in place (``+=``) through :meth:`extend`.

        Records one ``extend`` change, converts and links new items, and honours the
        lock.

        Args:
            other: The iterable of items to append.

        Returns:
            This list.

        """
        self.extend(other)
        return self

    @check_lock
    @track_changes
    def __imul__(self, n: SupportsIndex) -> Self:
        """Repeat the list in place (``*=``) and track the change.

        ``n >= 1`` records an ``add`` for the new indexes (with ``multiplier``);
        ``n <= 0`` empties the list and records a ``remove`` that unlinks children.
        Repeated children stay a single child entry, whose occurrence count grows by
        the repeats. The ``tracking_convert_item`` hook is not called: no new values
        are added, only existing ones repeated. ``*= 1``, and any repeat of an empty
        list, changes nothing and records nothing.

        Args:
            n: The repeat count.

        Returns:
            This list.

        Raises:
            TypeError: If ``n`` is not an integer (nothing is mutated).

        """
        ctx = _call_context(self)
        try:
            count = operator.index(n)
        except TypeError:
            # The message the ``*=`` operator gives on a list.
            raise TypeError(
                f"can't multiply sequence by non-int of type '{type(n).__name__}'"
            ) from None
        old_items = list(list.__iter__(self))
        if not old_items or count == 1:
            return self  # no-op: records nothing
        if count <= 0:
            list.clear(self)
            for old in old_items:
                self._tracking_release_child(old)
            ctx["action"] = "remove"
            ctx["removed_items"] = old_items
            ctx["value"] = old_items
        else:
            list.__imul__(self, count)
            if count > 1:
                self._tracking_add_repeats(old_items, count - 1)
            ctx["action"] = "add"
            ctx["value"] = list(list.__iter__(self))[len(old_items) :]
            ctx["location"] = ",".join(str(i) for i in range(len(old_items), len(self)))
            ctx["path"] = ()
        ctx["multiplier"] = count
        return self

    def _tracking_add_repeats(self, old_items: list[Any], extra: int) -> None:
        """Count ``extra`` more occurrences of each trackable item in ``old_items``.

        Args:
            old_items: The items held before an in-place repeat.
            extra: How many more times each occurrence is now held.

        """
        children = self._tracking_child_tracked_items
        tally = self._tracking_unlinked_counts
        for old in old_items:
            if old.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(old):
                continue
            entry = children.get(old._tracking_uuid)
            if entry is None:
                tally[id(old)] = tally.get(id(old), 0) + extra
            else:
                entry["count"] += extra

    @merges_trees
    @check_lock
    @track_changes
    def insert(self, index: SupportsIndex, item: T) -> None:
        """Insert an item into the tracked list.

        This method inserts an item at the specified index in the tracked list,
        converting the item to a tracked value if necessary. It also updates
        the tracking context with the action details.

        Args:
            index: The index at which to insert the item.
            item: The item to insert into the list.

        Raises:
            TypeError: If the index is not an integer.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.insert(1, 4)  # Insert is tracked
            >>> tracked_list.insert(5, 'a')  # Insert is tracked

        """
        ctx = _call_context(self)
        index = int(operator.index(index))
        length = len(self)
        clamped = max(index + length, 0) if index < 0 else min(index, length)
        item = self._tracking_store_item(item, clamped)
        super().insert(clamped, item)

        ctx["action"] = "add"
        ctx["value"] = item
        ctx["location"] = clamped

    @check_lock
    @track_changes
    def remove(self, item: T) -> None:
        """Remove an item from the tracked list.

        This method removes the first occurrence of the specified item from the
        tracked list, updating the tracking context with the action details. The
        entry records the element the list held, which may differ from ``item`` when
        they only compare equal (``True`` and ``1``).

        Args:
            item: The item to remove from the list.

        Raises:
            ValueError: If the item is not found in the list.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.remove(2)  # Remove is tracked
            >>> tracked_list.remove(5)  # Raises ValueError

        """
        ctx = _call_context(self)
        try:
            index = super().index(item)
        except ValueError:
            super().remove(item)  # raises the builtin ValueError; nothing is recorded
            raise
        stored = list.__getitem__(self, index)
        list.__delitem__(self, index)
        self._tracking_release_child(stored)
        ctx.setdefault("removed_items", []).append(stored)

        ctx["action"] = "remove"
        ctx["value"] = stored
        ctx["location"] = index

    @check_lock
    @track_changes
    def pop(self, index: SupportsIndex = -1) -> T:
        """Remove and return an item from the tracked list.

        This method removes and returns an item at the specified index from the
        tracked list, updating the tracking context with the action details.

        Args:
            index: The index of the item to remove and return. Defaults to -1.

        Returns:
            The item removed from the list.

        Raises:
            IndexError: If the index is out of range.
            TypeError: If the index is not an integer.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.pop()  # Pop is tracked
            3
            >>> tracked_list.pop(0)  # Pop is tracked
            1
            >>> tracked_list.pop(5)  # Raises IndexError

        """
        ctx = _call_context(self)
        index = int(operator.index(index))
        passed_index = index
        actual_index = index + len(self) if index < 0 else index
        item = super().pop(index)
        self._tracking_release_child(item)

        ctx.setdefault("removed_items", []).append(item)
        ctx["action"] = "remove"
        ctx["value"] = item
        ctx["location"] = actual_index
        ctx["passed_index"] = passed_index

        return item

    @check_lock
    @track_changes
    def clear(self) -> None:
        """Clear all items from the tracked list.

        This method clears all items from the tracked list, updating the tracking
        context with the action details.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.clear()  # Clear is tracked

        """
        ctx = _call_context(self)
        if not list.__len__(self):
            return  # no-op: records nothing
        old_items = list(list.__iter__(self))
        for item in old_items:
            ctx.setdefault("removed_items", []).append(item)

        super().clear()
        for item in old_items:
            self._tracking_release_child(item)

        ctx["action"] = "remove"
        ctx["value"] = old_items
        ctx["path"] = ()

    def _tracking_apply_permutation(self, ctx: TrackingContext, order: "list[int]") -> None:
        """Reorder in place by ``order`` and record it; record nothing if no item moves."""
        items = list(list.__iter__(self))
        reordered = [items[i] for i in order]
        if all(a is b for a, b in zip(items, reordered, strict=True)):
            return  # no-op: records nothing
        list.__setitem__(self, slice(None), reordered)

        ctx["action"] = "reorder"
        ctx["value"] = order
        ctx["location"] = ",".join(str(i) for i in range(len(order)))
        ctx["path"] = ()

    @overload
    def sort(
        self: "TrackedList[SupportsRichComparisonT]", *, key: None = None, reverse: bool = False
    ) -> None: ...

    @overload
    def sort(
        self, *, key: "Callable[[T], SupportsRichComparison]", reverse: bool = False
    ) -> None: ...

    @check_lock
    @track_changes
    def sort(self, *, key: Callable[[Any], Any] | None = None, reverse: bool = False) -> None:
        """Sort the tracked list.

        This method sorts the tracked list in place, updating the tracking context
        with the action details. A child's index is found when asked, so nothing is
        updated here.

        A real reorder records one ``reorder`` entry whose ``value`` is the permutation:
        the old indexes in their new order, so ``new = [old[i] for i in value]``, and whose
        ``location`` lists every index, e.g. ``"0,1,2"``. A sort that changes nothing
        records no entry.

        ``key`` and ``reverse`` are keyword-only, as for ``list.sort``. If a key call or a
        comparison raises, the list is left unchanged and no entry is recorded; the builtin
        may leave the list partly sorted.

        Args:
            key: A function that serves as a key for the sort comparison.
            reverse: Whether to sort the list in reverse order.

        Example:
            >>> tracked_list = TrackedList([3, 1, 2])
            >>> tracked_list.sort()  # Sort is tracked
            >>> tracked_list.sort(reverse=True)  # Sort is tracked

        """
        ctx = _call_context(self)
        items = list(list.__iter__(self))
        order = sorted(
            range(len(items)),
            key=(lambda i: key(items[i]))
            if key is not None
            else cast("Callable[[int], Any]", items.__getitem__),
            reverse=reverse,
        )
        self._tracking_apply_permutation(ctx, order)

    @check_lock
    @track_changes
    def reverse(self) -> None:
        """Reverse the tracked list.

        This method reverses the order of items in the tracked list, updating the
        tracking context with the action details. A child's index is found when asked,
        so nothing is updated here. The entry's ``value`` is the permutation, as for ``sort``.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> tracked_list.reverse()  # Reverse is tracked

        """
        ctx = _call_context(self)
        self._tracking_apply_permutation(ctx, list(range(list.__len__(self) - 1, -1, -1)))

    def copy(self, untracked: bool = True) -> list[T]:
        """Return a copy of the list; this is a read.

        It records no change entry and works on a locked list. The result is always
        a plain ``list``, never tracked. For an independent tracked copy use
        ``copy.copy``, ``copy.deepcopy`` or ``pickle``.

        Args:
            untracked: If True (the default) the copy is deep, with nested tracked
                values converted to plain ``dict``/``list``. If False it is the
                shallow ``list.copy`` result.

        Returns:
            A plain ``list``.

        Example:
            >>> tracked_list = TrackedList([1, 2, 3])
            >>> plain = tracked_list.copy()  # deep plain list
            >>> shallow = tracked_list.copy(untracked=False)  # shallow plain list

        """
        return self._tracking_convert_to_untrackable(self) if untracked else super().copy()

    def _tracking_copy_payload(self) -> Any:
        """Return the items for a copy."""
        return list(list.__iter__(self))

    def _tracking_restore_payload(self, payload: Any) -> None:
        """Fill the list without tracking or conversion."""
        list.extend(self, payload)

    def _tracking_tree_children(self) -> Iterator[tuple[str, Any, bool]]:
        """Yield one ``([index], item, is_last)`` row per item."""
        last = len(self) - 1
        for pos, item in enumerate(self):
            yield f"[{pos}]", item, pos == last


# The default steps and link of ``TrackedList``, to tell at run time that a subclass changed them.
_LIST_STEPS = TrackedList._tracking_convert_steps
_LIST_LINK = TrackedList._tracking_link_stored_value
