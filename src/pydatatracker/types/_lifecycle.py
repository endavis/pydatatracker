# Project: pydatatracker
# Filename: pydatatracker/types/_lifecycle.py
#
# File Description: Construction state, copying and pickling of TrackBase.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Runtime state creation, copying and pickling of tracked containers."""

# Standard Library
import copy
import datetime
import weakref
from collections import deque
from typing import TYPE_CHECKING, Any

# 3rd Party
# Project
from ..utils.changelog import ChangeLogEntry, Rendered, _new_id
from ._locks import _LockGroup, _TreeLockHold
from ._members import _Members
from ._observers import _ObserverRef

if TYPE_CHECKING:
    from ._trackbase import TrackBase

_TRACKING_RUNTIME_KEYS: frozenset[str] = frozenset(
    {
        "_tracking_group",
        "_tracking_uuid",
        "_tracking_observers",
        "_tracking_observer_index",
        "_tracking_change_uuids",
        "_tracking_changes",
        "_tracking_created",
        "_tracking_child_tracked_items",
        "_tracking_parents",
        "_tracking_unlinked_counts",
        "_tracking_site",
    }
)
"""Instance attributes that are runtime identity and history, never copied or pickled."""


_WAITING_KEY = "_tracking_waiting_parents"
"""Transient key on a bare shell: the parents waiting to link it once it is restored."""


def _tracking_rebuild[T](cls: type[T]) -> T:
    """Create an uninitialised instance of ``cls`` without calling ``__init__``.

    Used by ``__reduce_ex__`` and ``__deepcopy__``; module level so pickle can
    find it by reference.

    Args:
        cls: The class to instantiate.

    Returns:
        A bare instance whose state ``__setstate__`` fills in.

    """
    return cls.__new__(cls)


class _LifecycleMixin(_Members):
    """Runtime state, copying and pickling of ``TrackBase``."""

    @property
    def tracking_name(self) -> str | None:
        """The name given at construction, or None. Read-only."""
        return self._tracking_name

    @property
    def tracking_created(self) -> datetime.datetime:
        """When this object was created, as a timezone-aware UTC datetime. Read-only."""
        return self._tracking_created

    @property
    def tracking_uuid(self) -> str:
        """The unique id of this object, as recorded in change entries. Read-only.

        Every entry carries the id of the container it was made on
        (``tracked_item_uuid``) and the ids along the path to it (``tree``). Compare
        them with this value to tell which container an entry is about. A copy,
        ``copy.deepcopy`` or unpickled object gets a new id.
        """
        return self._tracking_uuid

    def _tracking_reset_runtime_state(self) -> None:
        """Create the per-object runtime state: lock, identity, observers and history.

        Every key set here is listed in ``_TRACKING_RUNTIME_KEYS``. Needs
        ``_tracking_max_changes`` to be set first.

        """
        # One group per tree: a root owns one, linking merges it with the child's.
        self._tracking_group: _LockGroup = _LockGroup()
        self._tracking_uuid = _new_id()
        # What an entry needs to describe this node in a tree: type, subscript flag, delimiter.
        self._tracking_site: tuple[str, bool, str] = (
            type(self)._tracking_kind,
            type(self)._tracking_subscript_locations,
            self._tracking_delimiter,
        )
        self._tracking_observers: dict[int, list[_ObserverRef]] = {}
        # The same entries keyed by ``_observer_key``, so a duplicate is a lookup.
        self._tracking_observer_index: dict[tuple[Any, ...], list[_ObserverRef]] = {}
        self._tracking_change_uuids: set[str] = set()
        self._tracking_created = datetime.datetime.now(datetime.UTC)
        # Each entry: ``location``, ``item``, ``count`` (occurrences held) and ``rescan``.
        self._tracking_child_tracked_items: dict[str, Any] = {}
        # Occurrences of a trackable value held but not linked (a store that would close a
        # cycle, or a shallow copy's contents), by ``id``. Moves into the entry on linking.
        self._tracking_unlinked_counts: dict[int, int] = {}
        # Live parents by uuid. A child can have several, so lock state and
        # lock merging look at all of them.
        self._tracking_parents: dict[str, weakref.ref[TrackBase]] = {}
        max_changes = self._tracking_max_changes
        self._tracking_changes: list[ChangeLogEntry] | deque[ChangeLogEntry] = (
            [] if max_changes is None else deque(maxlen=max_changes)
        )

    def _tracking_copy_payload(self) -> Any:
        """Return the container contents for a copy; the base has none.

        Returns:
            ``None`` here; containers return their items.

        """
        return None

    def _tracking_restore_payload(self, payload: Any) -> None:
        """Fill the container from ``_tracking_copy_payload`` output without tracking.

        Args:
            payload: What ``_tracking_copy_payload`` returned.

        """

    def __getstate__(self) -> dict[str, Any]:
        """Return a portable state: attributes, contents and linked children.

        Runtime identity and history (``_TRACKING_RUNTIME_KEYS``) are left out, and
        mutable bookkeeping is shallow-copied so a copy never shares it. Only this
        node is read under its tree lock.
        """
        with _TreeLockHold(self):
            attributes: dict[str, Any] = {}
            for key, value in self.__dict__.items():
                if key in _TRACKING_RUNTIME_KEYS or key == "__orig_class__":
                    continue  # ``__orig_class__``: set by ``TrackedList[int]()``, not state
                if key.startswith("_tracking_") and isinstance(value, list | set | dict):
                    value = copy.copy(value)
                attributes[key] = value
            return {
                "attributes": attributes,
                "payload": self._tracking_copy_payload(),
                "children": [
                    (entry["location"], entry["item"])
                    for entry in self._tracking_child_tracked_items.values()
                ],
            }

    def _tracking_init_data(self) -> str:
        """Return the ``init_data`` text for the ``init`` entry.

        Called during construction and ``__setstate__``, when a subclass's own
        ``__repr__`` or ``__str__`` may read attributes not yet assigned, so the
        default never calls them: it is the class name only. ``TrackedDict`` and
        ``TrackedList`` override it with their base type's formatter. It never raises.
        """
        return type(self).__name__

    def __setstate__(self, state: dict[str, Any]) -> None:
        """Restore a state from ``__getstate__`` as an independent tracked object.

        Gives the object a new uuid, fresh history (only its own ``init`` entry),
        no observers and a fresh tree lock, links the restored children, and keeps
        lock state as data (``tracking_lock()`` and ``tracking_unlock()`` are never called).
        """
        self.__dict__.update(state["attributes"])
        # Parents that met this object as a bare shell inside a cycle: they link it below.
        waiting: list[tuple[TrackBase, str | None]] = self.__dict__.pop(_WAITING_KEY, [])
        self._tracking_reset_runtime_state()
        self._tracking_restore_payload(state["payload"])
        for location, child in state["children"]:
            if "_tracking_uuid" in child.__dict__:
                self._tracking_link_child(location, child)
            else:
                # A cycle reached the child before its own restore: it links us in.
                child.__dict__.setdefault(_WAITING_KEY, []).append((self, location))
        self._tracking_count_held()
        if self._tracking_record_init:
            self.tracking_create_change(
                action="init", init_data=Rendered(self._tracking_init_data())
            )
        for parent, location in waiting:
            parent._tracking_link_child(location, self)  # type: ignore[arg-type]

    def __reduce_ex__(self, _protocol: Any) -> tuple[Any, ...]:
        """Pickle through ``_tracking_rebuild`` and ``__setstate__``, never replaying items.

        ``pickle`` and ``copy`` pass the protocol positionally; every protocol gets
        the same reduction.
        """
        return (_tracking_rebuild, (type(self),), self.__getstate__())

    def __copy__(self) -> Any:
        """Shallow copy: an independent tracked object sharing, not linking, children."""
        clone = _tracking_rebuild(type(self))
        state = self.__getstate__()
        state["children"] = []
        clone.__setstate__(state)
        return clone

    def __deepcopy__(self, memo: dict[int, Any]) -> Any:
        """Deep copy: an independent tracked object with copied, relinked children."""
        clone = _tracking_rebuild(type(self))
        memo[id(self)] = clone
        clone.__setstate__(copy.deepcopy(self.__getstate__(), memo))
        return clone
