# Project: pydatatracker
# Filename: pydatatracker/types/_lockstate.py
#
# File Description: The lock and unlock walk of a tree.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Locking and unlocking a tree of tracked containers."""

# Standard Library
import warnings
from collections.abc import Callable, Generator
from functools import partial
from typing import Any

# 3rd Party
# Project
from ._deprecated import _REMOVAL_RELEASE, _deprecated_alias
from ._locks import _TreeLockHold
from ._members import _Members
from ._pipeline import _ChangeScope

_FlagSteps = Generator[Any, list[Callable[[], None]], list[Callable[[], None]]]
"""A lock or unlock flag walk: yields a child's walk, is sent its pending list, returns its own."""


def _run_flags(walk: _FlagSteps) -> list[Callable[[], None]]:
    """Run a flag walk and the walks it yields with an explicit stack.

    Args:
        walk: The generator from ``_tracking_lock_flag_steps`` or its unlock twin.

    Returns:
        The walk's pending change-entry notifications.

    """
    stack = [walk]
    result: list[Callable[[], None]] | None = None
    while stack:
        try:
            child = stack[-1].send(result)  # type: ignore[arg-type]
        except StopIteration as done:
            stack.pop()
            result = done.value
            continue
        stack.append(child)
        result = None
    return result or []


def _run_lock_notifications(node: Any, pending: list[Callable[[], None]], operation: str) -> None:
    """Record every pending lock/unlock entry, then notify observers and raise failures.

    The entries are recorded inside one ``_ChangeScope``, so every node has its entry
    before the first observer runs. A failing observer does not stop the rest. One
    failure is re-raised as is, several as an ``ExceptionGroup``. When the call is
    nested in another call on the same tree, delivery and failures wait for that call.

    Args:
        node: The node whose ``tracking_lock()`` or ``tracking_unlock()`` is running.
        pending: Callables that record one change entry each.
        operation: The public method name, for the group message.

    Raises:
        Exception: The single exception an observer raised.
        ExceptionGroup: Every exception raised, when more than one observer failed.

    """
    with _ChangeScope(node, operation):
        for notify in pending:
            notify()


class _LockStateMixin(_Members):
    """``tracking_lock`` and ``tracking_unlock`` of ``TrackBase``."""

    def tracking_lock(self) -> None:
        """Lock the instance and all child tracked items.

        This method sets the instance to a locked state, preventing modifications
        to its data. It also locks all child tracked items, ensuring that
        their values cannot be changed.

        Every locked node records one ``lock`` entry in its own history. The entry of a
        locked node does not reach a parent this call also locks, so a history holds one
        entry for the call, not one per locked descendant; the parents above the node
        you called it on get one view of its entry.

        Args:
            None

        Returns:
            None

        """
        with _TreeLockHold(self):
            _run_lock_notifications(self, self._tracking_lock_flags(set()), "lock()")

    @_deprecated_alias
    def lock(self) -> None:
        """Deprecated: use ``tracking_lock``.

        The same behavior. It warns with ``DeprecationWarning`` and goes from 0.4.0 at
        the earliest. A subclass that overrides this name is not called by the package,
        which uses ``tracking_lock``; override that instead. That override is called
        when you call it and when the object is attached to a parent that is already locked,
        not when a parent that already holds the object is locked.
        """
        warnings.warn(
            f"lock() is deprecated; use tracking_lock() (removal no earlier than "
            f"{_REMOVAL_RELEASE})",
            DeprecationWarning,
            stacklevel=2,
        )
        self.tracking_lock()

    def _tracking_lock_flags(self, seen: set[int]) -> list[Callable[[], None]]:
        """Set the lock flag on this node and its subtree; run no user code.

        Args:
            seen: ids of nodes already visited, so a node reachable twice is handled once.

        Returns:
            The pending change-entry notifications, children first and this node last.

        """
        return _run_flags(self._tracking_lock_flag_steps(seen))

    def _tracking_lock_flag_steps(self, seen: set[int]) -> _FlagSteps:
        """``_tracking_lock_flags`` as a generator: it yields each child's generator.

        ``_run_flags`` runs the generators with an explicit stack and sends each one's
        pending list back to the generator that yielded it, so depth does not matter.

        Args:
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications, through ``StopIteration.value``.

        """
        if id(self) in seen:
            return []
        seen.add(id(self))
        self._tracking_locked = True
        pending: list[Callable[[], None]] = []
        for key in list(self._tracking_child_tracked_items):
            child = self._tracking_child_tracked_items[key]["item"]
            pending.extend((yield child._tracking_lock_flag_steps(seen)))
        pending.append(partial(self._tracking_create_change_locked, action="lock", _skip=seen))
        return pending

    def tracking_unlock(self) -> None:
        """Unlock the instance and all child tracked items.

        This method sets the instance to an unlocked state, allowing modifications
        to its data. It also unlocks all child tracked items that no other parent
        still locks, ensuring that their values can be changed. Every flag is
        cleared and every entry recorded before an observer failure is raised. Entries are
        recorded as ``tracking_lock()`` does: one ``unlock`` entry per history for the call.

        ``tracking_lock()`` protects the whole tree, so an item cannot be unlocked on its own
        while a parent locks it. Unlock the parent instead; an item with several
        parents stays locked until none of them locks it.

        Args:
            None

        Returns:
            None

        Raises:
            RuntimeError: If a parent locks this item. Nothing is changed or logged.

        """
        with _TreeLockHold(self):
            self._tracking_check_unlock_allowed()
            self._tracking_unlock_unchecked()

    @_deprecated_alias
    def unlock(self) -> None:
        """Deprecated: use ``tracking_unlock``.

        The same behavior and errors. It warns with ``DeprecationWarning`` and goes
        from 0.4.0 at the earliest. A subclass that overrides this name is not called by
        the package, which uses ``tracking_unlock``; override that instead.
        """
        warnings.warn(
            f"unlock() is deprecated; use tracking_unlock() (removal no earlier than "
            f"{_REMOVAL_RELEASE})",
            DeprecationWarning,
            stacklevel=2,
        )
        self.tracking_unlock()

    def _tracking_check_unlock_allowed(self) -> None:
        """Raise ``RuntimeError`` if a parent locks this item, so it cannot be unlocked alone."""
        if self._tracking_any_parent_locks():
            raise RuntimeError(
                f"{self.__class__.__name__} is locked by a parent and cannot be unlocked "
                "on its own; unlock the parent instead."
            )

    def _tracking_unlock_unchecked(self) -> None:
        """Unlock this item and its unprotected subtree without the parent-lock check."""
        with _TreeLockHold(self):
            _run_lock_notifications(self, self._tracking_unlock_flags(set()), "unlock()")

    def _tracking_unlock_flags(self, seen: set[int]) -> list[Callable[[], None]]:
        """Clear the lock flag on this node and its unprotected subtree; run no user code.

        Args:
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications, children first and this node last.

        """
        return _run_flags(self._tracking_unlock_flag_steps(seen))

    def _tracking_unlock_flag_steps(self, seen: set[int]) -> _FlagSteps:
        """``_tracking_unlock_flags`` as a generator; see ``_tracking_lock_flag_steps``.

        Args:
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications, through ``StopIteration.value``.

        """
        if id(self) in seen:
            return []
        seen.add(id(self))
        self._tracking_locked = False
        pending: list[Callable[[], None]] = []
        for key in list(self._tracking_child_tracked_items):
            child = self._tracking_child_tracked_items[key]["item"]
            if not child._tracking_any_parent_locks():
                pending.extend((yield child._tracking_unlock_flag_steps(seen)))
        pending.append(partial(self._tracking_create_change_locked, action="unlock", _skip=seen))
        return pending
