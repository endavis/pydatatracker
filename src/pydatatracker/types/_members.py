# Project: pydatatracker
# Filename: pydatatracker/types/_members.py
#
# File Description: Declares, for the type checker, what the mixins of TrackBase use of each other.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Members of ``TrackBase`` that more than one of its mixins uses, declared once.

``TrackBase`` is composed of mixins, each in its own module. A mixin reads instance state that
``TrackBase.__init__`` sets and calls methods that another mixin (or ``TrackBase`` itself)
defines, so the type checker needs those names on the mixin's own class. Every mixin derives
from ``_Members`` for that. All of it sits under ``TYPE_CHECKING``: at run time ``_Members`` is
an empty class, so it adds no attribute, no annotation and no method to the MRO. A stub here
must match the real method, and mypy checks that each mixin's definition is compatible with it.

A mixin's ``self`` is not a ``TrackBase`` to the type checker, so the few places that pass ``self``
where a ``TrackBase`` is expected carry ``# type: ignore[arg-type]`` (or ``[list-item]``). Each
code names the one error it silences, and ``warn_unused_ignores`` reports it once it is not needed.
"""

# Standard Library
import datetime
import threading
import weakref
from abc import abstractmethod
from collections import deque
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from ..utils.changelog import ChangeLogEntry
    from ._locks import _LockGroup
    from ._observers import _ObserverRef
    from ._state import _TrackingKind
    from ._trackbase import TrackBase


class _Members:
    """Empty at run time; declares the shared members of the ``TrackBase`` mixins."""

    if TYPE_CHECKING:
        # Class-level settings, set on ``TrackBase`` and by each tracked type.
        tracking_record_init: ClassVar[bool]
        _tracking_kind: ClassVar[_TrackingKind]
        _tracking_subscript_locations: ClassVar[bool]

        # Instance state set by ``TrackBase.__init__`` and ``_tracking_reset_runtime_state``.
        _tracking_name: str | None
        _tracking_locked: bool
        _tracking_auto_convert: bool
        _tracking_delimiter: str
        _tracking_debug_flag: bool
        _tracking_capture_snapshots: bool
        _tracking_capture_stack: bool
        _tracking_record_init: bool
        _tracking_max_changes: int | None
        _tracking_group: _LockGroup
        _tracking_uuid: str
        _tracking_site: tuple[str, bool, str]
        _tracking_observers: dict[int, list[_ObserverRef]]
        _tracking_observer_index: dict[tuple[Any, ...], list[_ObserverRef]]
        _tracking_change_uuids: set[str]
        _tracking_created: datetime.datetime
        _tracking_child_tracked_items: dict[str, Any]
        _tracking_unlinked_counts: dict[int, int]
        _tracking_parents: dict[str, weakref.ref[TrackBase]]
        _tracking_changes: list[ChangeLogEntry] | deque[ChangeLogEntry]

        # Methods one mixin calls on another (or on ``TrackBase`` itself).
        @abstractmethod
        def _tracking_count_held(self) -> None: ...

        @abstractmethod
        def _tracking_link_child(
            self,
            location: str | None,
            trackable_item: "TrackBase",
            sync_lock: bool = False,
            final: bool = False,
        ) -> None: ...

        @abstractmethod
        def tracking_create_change(self, **kwargs: Any) -> None: ...

        @abstractmethod
        def _tracking_create_change_locked(self, _skip: Any = None, **kwargs: Any) -> None: ...

        @abstractmethod
        def _tracking_scan_foreign(
            self,
            value: object,
            top: bool,
            lock: Any,
            foreign: list["TrackBase"],
            seen: set[int],
        ) -> None: ...

        @abstractmethod
        def _tracking_is_trackable(self, obj: Any) -> _TrackingKind: ...

        @abstractmethod
        def _tracking_acquire_for_link(
            self, child: "TrackBase", final: bool = False
        ) -> list[Any]: ...

        @property
        @abstractmethod
        def _tracking_tree_lock(self) -> Any: ...

        @_tracking_tree_lock.setter
        def _tracking_tree_lock(self, lock: threading.RLock) -> None: ...

        @abstractmethod
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any: ...

        @abstractmethod
        def _tracking_child_location(self, entry: dict[str, Any]) -> Any: ...

        @abstractmethod
        def _tracking_record_change(self, change_log_entry: ChangeLogEntry) -> bool: ...

        @abstractmethod
        def _tracking_any_parent_locks(self) -> bool: ...
