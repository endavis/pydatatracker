# Project: pydatatracker
# Filename: pydatatracker/types/_children.py
#
# File Description: Child links and occurrence counts of TrackBase.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Parent and child links, occurrence counts and the store and release of held values."""

# Standard Library
import weakref
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

# 3rd Party
# Project
from ._locks import (
    _MUST_WAIT,
    _defer_link,
    _DeferredLink,
    _purge_blocked,
    _relink_blocked,
    _TreeLockHold,
)
from ._members import _Members
from ._state import _SCALAR_TYPES, _TALLY, _call_journal, _calls

if TYPE_CHECKING:
    from ._trackbase import TrackBase


class _ChildLinkMixin(_Members):
    """Child links and occurrence counts of ``TrackBase``."""

    # Equivalent mutants (#180): Default unused: every call site in src/ passes location.
    def _tracking_store_item(self, value: Any, location: Any = "") -> Any:  # pragma: no mutate
        """Run the conversion hook and link the trackable result as a child.

        Any trackable result (``TrackedDict``, ``TrackedList``, ``TrackedAttr``) that
        is not already a child is linked, whether this container created it or it was
        built elsewhere, and whatever ``tracking_auto_convert`` is set to. Each store
        adds one to the child's occurrence count; a child stored again stays one link.
        A result that would close a cycle is stored but not linked, and is tallied.

        Args:
            value: The value being stored.
            location: The index or key the value is stored at.

        Returns:
            The value to store.

        """
        converted = self.tracking_convert_item(value, location)
        self._tracking_link_stored_value(converted, location)
        return converted

    def _tracking_link_stored_value(self, value: Any, location: Any) -> None:
        """Count one stored occurrence of ``value``, linking it unless it closes a cycle.

        Untrackable values are ignored. A trackable value that is not yet a child is
        linked, unless that would close a cycle: then it is only tallied as held. Each
        occurrence is journalled so a call that raises can undo it.

        Args:
            value: The stored value.
            location: The index, key or attribute name it is stored at.

        """
        if value.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(value):
            return
        journal = _call_journal(self)
        entry = self._tracking_child_tracked_items.get(value._tracking_uuid)
        if entry is None:
            if value is self or value._tracking_reaches(self):
                tally = self._tracking_unlinked_counts
                tally[id(value)] = tally.get(id(value), 0) + 1
                if journal is not None:
                    journal.append((value, _TALLY, None))
                if value is not self:
                    self._tracking_block_store(value, location)
                return
            self._tracking_add_child_tracked_item(location, value)
            entry = self._tracking_child_tracked_items.get(value._tracking_uuid)
            if entry is None:
                # The link was deferred (the other tree's lock is busy): hold the value
                # as an unlinked occurrence until ``_settle_links`` links it.
                tally = self._tracking_unlinked_counts
                tally[id(value)] = tally.get(id(value), 0) + 1
                _calls.deferred[-1].counted = True
                if journal is not None:
                    journal.append((value, _TALLY, None))
                return
        if journal is not None:
            journal.append((value, entry["count"], entry["location"]))
        if entry["count"] <= 0:
            # Linked but not held until now (``tracking_parent=``): it sits here from now on.
            entry["location"] = location
        entry["count"] += 1

    def _tracking_block_store(self, value: "TrackBase", location: Any) -> None:
        """Note that ``value`` waits unlinked here until a removal breaks its cycle.

        Only a hint for ``_relink_blocked``; the unlinked tally stays the truth. Takes
        the tree lock, which the caller usually holds already.

        Args:
            value: The stored value that would close a cycle.
            location: The index, key or name it was stored at.

        """
        with _TreeLockHold(self):
            self._tracking_block_store_held(value, location)

    def _tracking_block_store_held(self, value: "TrackBase", location: Any) -> None:
        """Register a waiting value; the caller holds the tree lock."""
        group = self._tracking_tree_lock
        blocked = group.blocked
        if blocked is None:
            blocked = group.blocked = {}
        elif len(blocked) >= group.blocked_limit:
            _purge_blocked(group)
        blocked[(id(self), id(value))] = (weakref.ref(self), weakref.ref(value), location)

    def _tracking_release_child(self, item: Any, relocate: bool = True) -> None:
        """Count one occurrence of ``item`` leaving this container; unlink it at none left.

        Call it right after the write that removed the occurrence. An untrackable item
        is ignored, and an item with no link is taken off the unlinked tally.

        Args:
            item: The value that was removed or replaced.
            relocate: Let a child still held fix its recorded location.

        """
        if item.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(item):
            return
        entry = self._tracking_child_tracked_items.get(item._tracking_uuid)
        if entry is None:
            tally = self._tracking_unlinked_counts
            left = tally.get(id(item), 0) - 1
            if left > 0:
                tally[id(item)] = left
            else:
                tally.pop(id(item), None)
            return
        entry["count"] -= 1
        if entry["count"] <= 0:
            self._tracking_remove_child_tracked_item(item)
        elif relocate:
            self._tracking_relocate_child(entry)

    def _tracking_relocate_child(self, entry: dict[str, Any]) -> None:
        """Point a child still held at a place that holds it; the base does nothing.

        Called when one occurrence has left, and when a value that waited unlinked is linked.

        Args:
            entry: The child's entry in ``_tracking_child_tracked_items``.

        """

    def _tracking_child_location(self, entry: dict[str, Any]) -> Any:  # index, key or name
        """Return where the child of ``entry`` sits now; the base returns the stored location.

        Args:
            entry: The child's entry in ``_tracking_child_tracked_items``.

        """
        return entry["location"]

    def _tracking_held_values(self) -> Iterable[Any]:
        """Return every value the container holds, one per occurrence; the base holds none."""
        return ()

    def _tracking_count_held(self) -> None:
        """Count the held occurrences of every trackable value after a restore.

        A value with a link adds to its count; one without goes on the unlinked tally.
        """
        children = self._tracking_child_tracked_items
        tally = self._tracking_unlinked_counts
        for value in self._tracking_held_values():
            if value.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(value):
                continue
            entry = children.get(getattr(value, "_tracking_uuid", ""))  # no id yet in a cycle
            if entry is None:
                tally[id(value)] = tally.get(id(value), 0) + 1
            else:
                entry["count"] += 1
                if entry["count"] > 1:
                    entry["rescan"] = True

    def _tracking_undo_journal(self, journal: "list[tuple[Any, Any, Any]]") -> None:
        """Put back the links and counts a failed call made, newest first.

        A count record gives back one occurrence, and the location a child attached with
        ``tracking_parent=`` had before its first store. A link record unlinks the child once
        no occurrence is left and restores the lock state it had before the link. A
        child that was already linked before the call stays linked.

        Args:
            journal: The call's records, oldest first.

        """
        children = self._tracking_child_tracked_items
        restore: list[tuple[Any, bool]] = []
        for child, previous, before in reversed(journal):
            if previous is _TALLY:
                tally = self._tracking_unlinked_counts
                left = tally.get(id(child), 0) - 1
                if left > 0:
                    tally[id(child)] = left
                elif id(child) in tally:
                    del tally[id(child)]
                else:
                    # A relink moved the tally into the link: give back one occurrence.
                    linked = children.get(child._tracking_uuid)
                    if linked is not None:
                        linked["count"] -= 1
                        if linked["count"] <= 0:
                            self._tracking_remove_child_tracked_item(child, scan=False)
                continue
            entry = children.get(child._tracking_uuid)
            if entry is None:
                continue
            if previous is not None:
                entry["count"] -= 1
                if entry["count"] <= 0:
                    entry["location"] = before
            elif entry["count"] <= 0:
                self._tracking_remove_child_tracked_item(child, scan=False)
                restore.append((child, before))
        for child, was_locked in restore:
            if child._tracking_locked != was_locked:
                if was_locked:
                    child.tracking_lock()
                else:
                    child._tracking_unlock_unchecked()
        group = self._tracking_tree_lock
        if group.blocked:
            _relink_blocked(group)

    def _tracking_reaches(self, target: "TrackBase") -> bool:
        """Return True if ``target`` is this item or in its child subtree.

        Args:
            target: The item to look for.

        """
        visited: set[int] = set()
        stack: list[TrackBase] = [self]  # type: ignore[list-item]
        while stack:
            node = stack.pop()
            if node is target:
                return True
            if id(node) in visited:
                continue
            # Equivalent mutants (#180): The child graph is acyclic, so dropping the visited set
            # only adds work.
            visited.add(id(node))  # pragma: no mutate
            stack.extend(entry["item"] for entry in node._tracking_child_tracked_items.values())
        return False

    def _tracking_store_items(self, pairs: Iterable[tuple[Any, Any]]) -> list[Any]:
        """Store several ``(value, location)`` pairs and return the converted values.

        Nothing is undone here: when a hook raises part way, the tracked call that is
        running replays its journal, which unlinks every child linked since the call
        began and restores a pre-built child's lock state.

        Args:
            pairs: The ``(value, location)`` pairs to convert.

        Returns:
            The converted values, in order.

        """
        return [self._tracking_store_item(value, location) for value, location in pairs]

    def _tracking_add_child_tracked_item(
        self, location: str | None, trackable_item: "TrackBase"
    ) -> None:
        """Add a child tracked item to the current instance.

        This method registers a specified child tracked item within the tracking
        structure, allowing it to be monitored for changes. The child's tree lock is
        merged with this instance's (see ``_tracking_acquire_for_link``). It also
        ensures that the child item inherits the lock state of its parents: it is
        locked when any parent locks it, and only locked or unlocked when its state
        differs, so a matching child records nothing. The parent is recorded in the
        child's parent table, through which the child forwards its changes.

        Args:
            location: The location of the child item within the tracking structure.
            trackable_item: The child item to be added to the tracking structure.

        Returns:
            None

        """
        self._tracking_link_child(location, trackable_item, sync_lock=True)

    def _tracking_link_child(
        self,
        location: str | None,
        trackable_item: "TrackBase",
        sync_lock: bool = False,
        final: bool = False,
    ) -> None:
        """Register a child, merge its tree lock with this one and forward from it.

        When the child's tree lock is busy and waiting for it would mean holding another
        tree lock, nothing is linked: the link is deferred and made by ``_settle_links``
        once this thread holds no tree lock.

        Args:
            location: The location of the child item within the tracking structure.
            trackable_item: The child item to link.
            sync_lock: Lock or unlock the child when the any-parent rule says its
                state should differ (before the child is observed, so the entry is
                not forwarded). Copy restoration leaves it False so lock state is
                restored as data.
            final: Wait for the locks even while holding another (settling a deferred
                link).

        """
        held = (
            self._tracking_acquire_for_link(trackable_item, True)
            if final
            else self._tracking_acquire_for_link(trackable_item)
        )
        if held is _MUST_WAIT:
            _defer_link(self, trackable_item, location, sync_lock)
            return
        try:
            self._tracking_link_held(location, trackable_item, sync_lock)
        finally:
            for lock in reversed(held):
                lock.release()

    def _tracking_link_held(
        self, location: str | None, trackable_item: "TrackBase", sync_lock: bool
    ) -> None:
        """Link a child whose tree lock is already merged with this one's; both are held.

        Args:
            location: The location of the child item within the tracking structure.
            trackable_item: The child item to link.
            sync_lock: Apply the any-parent lock rule to the child.

        """
        entry = self._tracking_child_tracked_items.get(trackable_item._tracking_uuid)
        if entry is not None:
            if entry["count"] <= 0:  # a child held here keeps the location of its first store
                entry["location"] = location
        else:
            journal = _call_journal(self)
            if journal is not None:
                journal.append((trackable_item, None, trackable_item._tracking_locked))
            tally = self._tracking_unlinked_counts.pop(id(trackable_item), 0)
            self._tracking_child_tracked_items[trackable_item._tracking_uuid] = {
                "location": location,
                "item": trackable_item,
                "count": tally,
                "rescan": tally > 0,
            }
            if tally > 0:
                # The value waited unlinked and may have left the place it was last stored at.
                self._tracking_relocate_child(
                    self._tracking_child_tracked_items[trackable_item._tracking_uuid]
                )
        trackable_item._tracking_parents[self._tracking_uuid] = trackable_item._tracking_parent_ref(
            self  # type: ignore[arg-type]
        )
        if sync_lock:
            desired = trackable_item._tracking_any_parent_locks()
            if desired != trackable_item._tracking_locked:
                if desired:
                    trackable_item.tracking_lock()
                else:
                    trackable_item.tracking_unlock()

    def _tracking_settle_link(self, record: "_DeferredLink") -> None:
        """Make a deferred link now; the thread holds no tree lock.

        A counted store is linked only if this container still holds the value
        unlinked: a call that failed, or a removal since, took the tally away. A value
        that now closes a cycle stays tallied. A child some other store linked meanwhile
        takes the tally into its count.

        Args:
            record: The link ``_defer_link`` recorded.

        """
        child = record.child
        tally = self._tracking_unlinked_counts
        if record.counted and tally.get(id(child), 0) <= 0:
            return
        held = self._tracking_acquire_for_link(child, final=True)
        if held is _MUST_WAIT:  # pragma: no cover  # ``final`` never defers
            raise RuntimeError("a final link was deferred")
        try:
            if record.counted:
                waiting = tally.get(id(child), 0)
                if waiting <= 0:
                    return
                entry = self._tracking_child_tracked_items.get(child._tracking_uuid)
                if entry is not None:
                    tally.pop(id(child), None)
                    entry["count"] += waiting
                    entry["rescan"] = True
                    return
                if child is self or child._tracking_reaches(self):
                    if child is not self:
                        self._tracking_block_store_held(child, record.location)
                    return
            self._tracking_link_held(record.location, child, record.sync_lock)
        finally:
            for lock in reversed(held):
                lock.release()

    def _tracking_parent_items(self) -> list[tuple[str, "TrackBase"]]:
        """Return ``(uuid, parent)`` for the live parents, in link order.

        A parent's death callback may remove an entry while the snapshot is taken (it
        can run during any allocation), which makes ``dict`` iteration raise
        ``RuntimeError``; the snapshot is simply retried.
        """
        while True:
            try:
                refs = list(self._tracking_parents.items())
            except RuntimeError:
                continue
            break
        items: list[tuple[str, TrackBase]] = []
        for uuid, ref in refs:
            parent = ref()
            if parent is not None:
                items.append((uuid, parent))
        return items

    def _tracking_live_parents(self) -> list["TrackBase"]:
        """Return the parents still alive."""
        return [parent for _uuid, parent in self._tracking_parent_items()]

    def _tracking_locks_child(self, child: "TrackBase") -> bool:
        """Return True if this parent wants ``child`` to be locked.

        Args:
            child: One of this instance's children.

        """
        return self._tracking_locked

    def _tracking_any_parent_locks(self) -> bool:
        """Return True if any live parent locks this item."""
        return any(parent._tracking_locks_child(self) for parent in self._tracking_live_parents())  # type: ignore[arg-type]

    def _tracking_remove_child_tracked_item(
        self, trackable_item: "TrackBase", scan: bool = True
    ) -> None:
        """Remove a child tracked item from the current instance.

        This method unregisters a specified child tracked item from the tracking
        structure, ensuring that it is no longer monitored for changes. It also
        removes the parent from the child's parent table, breaking the
        relationship between the parent and child in the tracking system. Unlinking
        never changes lock groups: the child keeps sharing the lock of the tree it was
        removed from (``copy()`` gives an independent one).

        Args:
            trackable_item: The child item to be removed from the tracking structure.
            scan: Link the values waiting because they would have closed a cycle, if this
                removal broke it. The undo of a failed call passes False and scans once
                after all its removals.

        Returns:
            None

        """
        with _TreeLockHold(self):
            if trackable_item._tracking_uuid not in self._tracking_child_tracked_items:
                return
            self._tracking_child_tracked_items.pop(trackable_item._tracking_uuid, None)
            trackable_item._tracking_parents.pop(self._tracking_uuid, None)
            if scan:
                group = self._tracking_tree_lock
                if group.blocked:
                    _relink_blocked(group)
