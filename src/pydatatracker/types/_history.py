# Project: pydatatracker
# Filename: pydatatracker/types/_history.py
#
# File Description: The change history of TrackBase.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Creating, recording and reading change entries, and the uuid tree."""

# Standard Library
import datetime
import warnings
from collections.abc import Iterator
from typing import Any

# 3rd Party
# Project
from ..utils.changelog import ChangeLogEntry, _snapshot, _tree_item
from ._deprecated import _REMOVAL_RELEASE, _deprecated_alias
from ._locks import _TreeLockHold
from ._members import _Members
from ._pipeline import _ChangeScope
from .actor import current_actor


class _HistoryMixin(_Members):
    """The change history of ``TrackBase``."""

    def tracking_changes(self, most_recent: int | None = None) -> list[ChangeLogEntry]:
        """Return the recorded change log entries as a new list.

        The list is new, so changing it does not change the history; the entries in it are
        the recorded ones, which are immutable.

        Args:
            most_recent: Optional number of most recent entries to return.

        Returns:
            A list of the tracked change log entries, oldest first.

        """
        if most_recent is not None and most_recent <= 0:
            return []
        changes = _snapshot(self._tracking_changes)
        if most_recent is None or most_recent >= len(changes):
            return changes
        return changes[-most_recent:]

    def tracking_last_change(self) -> ChangeLogEntry | None:
        """Return the most recent change or None if no changes exist."""
        try:
            return self._tracking_changes[-1]
        except IndexError:
            return None

    @_deprecated_alias
    def last_change(self) -> ChangeLogEntry | None:
        """Deprecated: use ``tracking_last_change``.

        The same behavior and result. It warns with ``DeprecationWarning`` and goes
        from 0.4.0 at the earliest. A subclass that overrides this name is not called by
        the package, which uses ``tracking_last_change``.
        """
        warnings.warn(
            f"last_change() is deprecated; use tracking_last_change() (removal no earlier "
            f"than {_REMOVAL_RELEASE})",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.tracking_last_change()

    def tracking_changes_since(
        self, since: datetime.datetime | ChangeLogEntry | None
    ) -> list[ChangeLogEntry]:
        """Return changes occurring at or after the provided timestamp.

        Args:
            since: Datetime or ChangeLogEntry whose timestamp defines the lower bound.
                When None, returns all changes. A naive datetime is interpreted as
                local time.

        Returns:
            A list of changes ordered chronologically.

        """
        if since is None:
            return _snapshot(self._tracking_changes)
        threshold = since.created_time if isinstance(since, ChangeLogEntry) else since
        if threshold.tzinfo is None:
            threshold = threshold.astimezone()
        return [
            entry for entry in _snapshot(self._tracking_changes) if entry.created_time >= threshold
        ]

    @_deprecated_alias
    def changes_since(
        self, since: datetime.datetime | ChangeLogEntry | None
    ) -> list[ChangeLogEntry]:
        """Deprecated: use ``tracking_changes_since``.

        The same arguments, behavior and result. It warns with ``DeprecationWarning``
        and goes from 0.4.0 at the earliest.

        Args:
            since: See ``tracking_changes_since``.

        Returns:
            What ``tracking_changes_since`` returns.

        """
        warnings.warn(
            f"changes_since() is deprecated; use tracking_changes_since() (removal no "
            f"earlier than {_REMOVAL_RELEASE})",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.tracking_changes_since(since)

    def tracking_create_change(self, **kwargs: Any) -> None:
        """Create a change log entry for the tracked object under the tree lock.

        Takes the tree lock and calls ``_tracking_create_change_locked``. Internal
        mutating paths that already hold the lock call the locked body directly,
        so an override of this method does not see them.

        Args:
            **kwargs: Keyword arguments for the change log entry.

        """
        with _TreeLockHold(self):
            self._tracking_create_change_locked(**kwargs)

    def _tracking_create_change_locked(self, _skip: Any = None, **kwargs: Any) -> None:
        """Create a change log entry, record it and notify; the caller must hold the tree lock.

        The entry is built by ``_tracking_build_change`` and delivered through the open
        ``_ChangeScope`` of this tree, or a scope of its own when none is open: observers
        run after the call that is changing the tree has made all of its changes.

        Args:
            _skip: Ids of the nodes that record their own entry for the same call and so
                get no view of this one, or True when no parent gets one.
            **kwargs: Additional keyword arguments to include in the change log entry.

        """
        own = _ChangeScope(self)
        with own as scope:
            scope.add(
                self,
                self._tracking_build_change(**kwargs),
                settle=scope is not own,
                skip=_skip,
            )

    def _tracking_build_change(self, **kwargs: Any) -> ChangeLogEntry:
        """Build a change log entry for this object without recording it.

        This method generates a new change log entry based on the provided keyword
        arguments. It includes details such as the action performed, the state of
        the object before and after the change, and any additional context.

        Args:
            **kwargs: Additional keyword arguments to include in the change log entry.

        Returns:
            The new entry; its tree starts with this object's place.

        """
        return self._tracking_build_entry(kwargs)

    def _tracking_build_entry(self, kwargs: dict[str, Any]) -> ChangeLogEntry:
        """Build a change log entry from ``kwargs``, which is used and changed in place."""
        site = self._tracking_site
        if "locked" not in kwargs:
            kwargs["locked"] = "True" if self._tracking_locked else "False"
        if "type" not in kwargs:
            kwargs["type"] = site[0]
        if "actor" not in kwargs:
            kwargs["actor"] = current_actor.get()
        # The real key or index of a single-place change; a call that changes several
        # places (or the container as a whole) passes its own ``path``.
        if "path" not in kwargs or kwargs["path"] is None:
            kwargs["path"] = (kwargs["location"],) if "location" in kwargs else ()
        return ChangeLogEntry._create(
            self._tracking_uuid, self._tracking_capture_stack, kwargs, site
        )

    def _tracking_record_change(self, change_log_entry: ChangeLogEntry) -> bool:
        """Append an entry to the change history unless it is already recorded.

        Membership is checked against a set of entry UUIDs (O(1)) instead of scanning
        the list; ``ChangeLogEntry.__eq__`` compares UUIDs, so the result is the same.
        All writes to ``_tracking_changes`` go through here to keep both in sync.
        When ``tracking_max_changes`` is set and the history is full, the oldest
        entry (and its uuid) is evicted first.

        Args:
            change_log_entry: The entry to record.

        Returns:
            True if the entry was added, False if it was already recorded.

        """
        if change_log_entry.uuid in self._tracking_change_uuids:
            return False
        if self._tracking_max_changes is not None:
            if self._tracking_max_changes == 0:
                return False
            if len(self._tracking_changes) >= self._tracking_max_changes:
                # The deque drops this entry on append; forget its uuid too so
                # the set stays bounded. An evicted entry can be recorded again.
                self._tracking_change_uuids.discard(self._tracking_changes[0].uuid)
        self._tracking_change_uuids.add(change_log_entry.uuid)
        self._tracking_changes.append(change_log_entry)
        return True

    def _tracking_format_tree_location(self, location: Any = None) -> dict[str, str]:
        """Format the tree location for a change log entry.

        Builds the dictionary holding this object's type, UUID and, when a location is
        given, its location in the hierarchy. The location is a subscript such as
        ``['k']`` for types with ``_tracking_subscript_locations`` and otherwise the
        delimiter followed by the location.

        Args:
            location: The location of the tracked object within the hierarchy.

        Returns:
            A dictionary containing the type, UUID, and formatted location of the
            tracked object.

        """
        return dict(_tree_item(self._tracking_site, self._tracking_uuid, location))

    def _tracking_tree_children(self) -> Iterator[tuple[str, Any, bool]]:
        """Yield the ``(label, value, is_last)`` rows of this object's uuid tree.

        The base object has no children. Each tracked type overrides this to yield
        one row per child slot, with ``is_last`` set on the final slot.

        Yields:
            The location label, the value held there and whether it is the last slot.

        """
        yield from ()

    def _tracking_known_uuids_tree(
        self, level: int = 0, emptybar: dict[int, bool] | None = None
    ) -> list[str]:
        """Generate a list of known UUIDs in a tree structure.

        This method generates a list of known UUIDs for tracked items, formatted as a
        tree structure. It helps visualize the hierarchy and relationships between
        tracked items.

        Args:
            level: The current depth level in the tree.
            emptybar: A dictionary tracking whether to show empty bars at each
                level.

        Returns:
            A list of strings representing the formatted UUID tree structure.

        """
        if emptybar is None:
            emptybar = {}
        known_uuids: list[str] = []
        if level == 0:
            emptybar[level] = True
            known_uuids.append(f"{self._tracking_is_trackable(self)}:{self._tracking_uuid}")
            level += 1
        emptybar[level] = False
        pre_string = "".join("    " if emptybar[i] else " |  " for i in range(level))
        self._tracking_known_uuids_tree_helper(known_uuids, emptybar, level, pre_string)
        return known_uuids

    def _tracking_known_uuids_tree_helper(
        self,
        known_uuids: list[str],
        emptybar: dict[int, bool],
        level: int,
        pre_string: str,
    ) -> None:
        """Append a row, and its subtree, for each trackable child.

        Args:
            known_uuids: The list to append the formatted UUID strings to.
            emptybar: A dictionary tracking whether to show empty bars at each
                level.
            level: The current depth level in the tree.
            pre_string: The prefix string for formatting the tree structure.

        """
        for label, value, is_last in self._tracking_tree_children():
            if is_last:
                emptybar[level] = True
            kind = self._tracking_is_trackable(value)
            if kind:
                known_uuids.append(
                    f"{pre_string} |-> Location: {label} Item: {kind}:{value._tracking_uuid}"
                )
                known_uuids.extend(value._tracking_known_uuids_tree(level + 1, emptybar=emptybar))

    def tracking_get_formatted_updates(self) -> list[str]:
        """Retrieve a formatted list of the most recent changes.

        This method generates a formatted list of the most recent changes to the
        tracked object. It includes detailed information about each change, such as
        the action performed, the state of the object before and after the change,
        and any additional context. The formatted updates provide a comprehensive
        view of the modifications made to the object. It includes a separator for
        clarity and can be useful for logging or displaying the history of changes.

        Args:
            None

        Returns:
            A list of strings containing the formatted updates.

        """
        new_output = []
        for item in self.tracking_changes(most_recent=20):
            new_output.append("--------------------------------------")
            new_output.extend(item.format_detailed())
        new_output.append("--------------------------------------")
        return new_output
