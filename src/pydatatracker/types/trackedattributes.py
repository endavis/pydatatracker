# Project: pydatatracker
# Filename: pydatatracker/types/trackedattributes.py
#
# File Description: Holds a class that monitors attributes
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Module for monitoring and managing attributes with tracking capabilities.

This module provides the `TrackedAttr` class, which allows for the tracking
of changes to attributes and the management of relationships between tracked
attributes and their children. It includes methods for locking and unlocking
attributes, notifying observers of changes, and maintaining a history of
original values, making it a valuable tool for monitoring state changes in
an application.

Key Components:
    - TrackedAttr: A class that extends TrackBase to monitor attribute changes.
    - Methods for adding, locking, unlocking, and notifying changes to attributes.
    - Utility methods for handling attribute changes, conversions, and tracking.

Features:
    - Automatic conversion of tracked attribute values.
    - Management of parent-child relationships for tracked attributes.
    - Notification system for observers when attribute changes occur.
    - Locking mechanism to prevent modifications to specific attributes.
    - Comprehensive logging of attribute changes and original values.

Usage:
    - Instantiate TrackedAttr to create an object that tracks attribute changes.
    - Use `tracking_add_attribute_to_monitor` to start monitoring specific attributes.
    - Lock and unlock attributes using `tracking_lock` and `tracking_unlock` methods.
    - Access original values and change logs through provided methods.

Classes:
    - `TrackedAttr`: Represents a class that can track attribute changes.

"""

# Standard Library
import warnings
from collections.abc import Callable, Iterator
from functools import partial
from typing import Any, ClassVar

# 3rd Party
# Project
from ..types._trackbase import (
    _REMOVAL_RELEASE,
    _SCALAR_TYPES,
    _TREE_MISSING,
    TrackBase,
    _call_context,
    _deprecated_alias,
    _FlagSteps,
    _is_deprecated_alias,
    _run_flags,
    _run_lock_notifications,
    _run_tracked,
    _TrackingKind,
    _TreeLockHold,
)
from . import _locks

_NOT_SET = object()


def _held(obj: Any, name: str) -> Any:
    """Return the value ``obj`` holds under ``name``, or ``_NOT_SET`` if there is none.

    The deprecated ``lock``-style methods are class attributes of every container: one of
    them is not a value, so a field of that name counts as unset until it is assigned.
    """
    value = getattr(obj, name, _NOT_SET)
    return _NOT_SET if _is_deprecated_alias(value) else value


class TrackedAttr(TrackBase):
    """Class for tracking and managing changes to attributes.

    This class extends the TrackBase class to provide functionality for monitoring
    changes to attributes, managing parent-child relationships, and handling
    attribute locking and unlocking. It includes methods for adding attributes to
    the monitoring list, notifying observers of changes, and maintaining original
    values of attributes.

    Subclasses can declare their monitored fields up front with the
    ``tracking_fields`` class variable (``_tracking_fields`` still works and warns
    once, when the class is defined). Declared fields are monitored from their
    first assignment without recording a ``start monitoring`` entry; later
    assignments record ``update`` entries as usual. Declared fields are unioned
    across the MRO (parent fields first). A class that declares fields defaults to
    not recording the ``init`` entry; pass ``tracking_record_init=True`` or set
    ``tracking_record_init = True`` on the class to keep it. Attributes added
    with ``tracking_add_attribute_to_monitor`` still record ``start monitoring``;
    their names may be registered before they are set, and the first assignment
    then records ``start monitoring``.

    ``tracking_lock_exempt`` lists declared fields that a whole-object
    ``tracking_lock()`` leaves writable. Names are combined across base classes, and
    one that is not in the declared ``tracking_fields`` raises ``ValueError`` when the
    class is defined. A tracked container held only by exempt fields is not locked by
    the whole-object lock; held by a non-exempt field too, it is. ``tracking_lock(name)``
    still locks an exempt field.

    """

    _tracking_kind: ClassVar[_TrackingKind] = "TrackedAttr"
    tracking_fields: ClassVar[tuple[str, ...]] = ()
    _tracking_declared_fields: ClassVar[tuple[str, ...]] = ()
    tracking_lock_exempt: ClassVar[tuple[str, ...]] = ()
    _tracking_lock_exempt_fields: ClassVar[frozenset[str]] = frozenset()
    # False once a class replaces a conversion hook: a scalar write then takes the full path.
    _tracking_plain_conversion: ClassVar[bool] = True

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Compute the declared monitored fields for a subclass.

        Args:
            **kwargs: Passed through to the parent implementation.

        """
        super().__init_subclass__(**kwargs)
        declared: list[str] = []
        exempt: list[str] = []
        for klass in reversed(cls.__mro__):
            own = klass.__dict__
            exempt.extend(own.get("tracking_lock_exempt", ()))
            # A plain mixin has only the name it was written with.
            for name in own.get("tracking_fields", own.get("_tracking_fields", ())):
                if name not in declared:
                    declared.append(name)
        cls._tracking_declared_fields = tuple(declared)
        unknown = [name for name in exempt if name not in declared]
        if unknown:
            raise ValueError(
                f"{cls.__name__}.tracking_lock_exempt names {unknown[0]!r}, which is not in "
                f"its declared tracking_fields."
            )
        cls._tracking_lock_exempt_fields = frozenset(exempt)
        cls._tracking_plain_conversion = (
            cls._tracking_convert_value is TrackBase._tracking_convert_value
            and cls._tracking_convert_to_trackable is TrackBase._tracking_convert_to_trackable
        )
        if cls.__dict__.get("tracking_fields") and "tracking_record_init" not in cls.__dict__:
            cls.tracking_record_init = False
            cls._tracking_record_init = False

    def __init__(
        self,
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
        """Initialize a TrackedAttr instance.

        This constructor initializes the TrackedAttr instance with the provided
        parameters for automatic conversion, parent tracking, and location tracking.
        It also sets up the base tracking attributes, including the list of attributes
        to monitor, locked attributes, and original values.

        Args:
            tracking_name: Optional name, read back through ``tracking_name``.
            tracking_auto_convert: Whether to automatically convert tracked attribute
                values (default False).
            tracking_parent: The parent TrackBase instance for hierarchical tracking.
            tracking_location: The location identifier for the tracked attribute.
            tracking_capture_snapshots: Whether to capture before/after repr snapshots.
            tracking_capture_stack: Whether to capture stack traces for changes.
            tracking_record_init: Whether to record the ``init`` entry. None
                inherits from the parent, else the class default (False for
                classes that declare ``tracking_fields``).
            tracking_max_changes: Cap on stored change entries (oldest dropped); None
                inherits from the parent, else unbounded.

        Returns:
            None

        """
        # Set before TrackBase.__init__: linking to a locked parent locks this object, and
        # the lock walk reads this state.
        self._tracking_attributes_to_monitor: list[str] = []
        self._tracking_locked_attributes: set[str] = set()
        self._tracking_original_values: dict[str, Any] = {}
        self._tracking_pending_monitor: set[str] = set()
        self._tracking_deleted_attributes: set[str] = set()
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
            tracking_delimiter=".",
        )
        try:
            for name in self._tracking_declared_fields:
                if name in self.__dict__ or _held(type(self), name) is not _NOT_SET:
                    self._tracking_start_declared_field(name, getattr(self, name))
        except BaseException:
            # A constructor that fails leaves no link on the parent.
            if tracking_parent is not None:
                tracking_parent._tracking_remove_child_tracked_item(self)
            raise

    def _tracking_start_declared_field(self, attribute_name: str, value: Any) -> None:
        """Begin monitoring a declared field without recording an entry.

        Args:
            attribute_name: The declared field name.
            value: The value being assigned; converted when auto-convert is on.

        """
        value = self._tracking_convert_value(value, attribute_name)
        moves = self._tracking_store_moves_lock(attribute_name, value)
        self._tracking_link_stored_value(value, attribute_name)
        object.__setattr__(self, attribute_name, value)
        self._tracking_attributes_to_monitor.append(attribute_name)
        self._tracking_original_values[attribute_name] = value
        if moves:
            self._tracking_sync_held_child(value)

    def _tracking_is_tracking_attribute(self, attribute_name: str) -> bool:
        """Check if the specified attribute is being tracked.

        This method verifies whether the given attribute name is present in the list
        of attributes being monitored. It returns False if the monitoring list does
        not exist.

        Args:
            attribute_name: The name of the attribute to check.

        Returns:
            True if the attribute is being tracked; otherwise, False.

        """
        if not hasattr(self, "_tracking_attributes_to_monitor"):
            # Equivalent mutants (#180): Reached only before __init__; every caller runs after it.
            return False  # pragma: no mutate
        return attribute_name in self._tracking_attributes_to_monitor

    def _tracking_is_locked_attribute(self, attribute_name: str) -> bool:
        """Check if the specified attribute is locked.

        This method verifies whether the given attribute name is present in the list
        of locked attributes. It returns False if the locked attributes list does
        not exist.

        Args:
            attribute_name: The name of the attribute to check.

        Returns:
            True if the attribute is locked; otherwise, False.

        """
        if not hasattr(self, "_tracking_locked_attributes"):
            # Equivalent mutants (#180): Reached only before __init__; every caller runs after it.
            return False  # pragma: no mutate
        return attribute_name in self._tracking_locked_attributes

    def _tracking_holding_names(self, value: Any) -> list[str]:
        """Return the monitored attribute names that currently hold ``value``.

        Args:
            value: The value to look for, by identity.

        """
        return [
            name
            for name in self._tracking_attributes_to_monitor
            if self.__dict__.get(name, _NOT_SET) is value
        ]

    def _tracking_recount_child(self, value: Any) -> None:
        """Set the occurrence count of ``value`` to the monitored attributes holding it.

        An attribute can be set or deleted straight through the instance, so the
        count is read from the attributes themselves.

        Args:
            value: The value stored or removed.

        """
        if value.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(value):
            return
        held = len(self._tracking_holding_names(value))
        entry = self._tracking_child_tracked_items.get(getattr(value, "_tracking_uuid", ""))
        tally = self._tracking_unlinked_counts
        if entry is None:
            if held:
                tally[id(value)] = held
            else:
                tally.pop(id(value), None)
        else:
            entry["count"] = held  # linking took the value off the tally

    def _tracking_count_held(self) -> None:
        """Count the monitored attributes holding each trackable value after a restore."""
        for name in self._tracking_attributes_to_monitor:
            self._tracking_recount_child(self.__dict__.get(name, _NOT_SET))

    def _tracking_locks_child(self, child: TrackBase) -> bool:
        """Return True if the whole object, or an attribute holding ``child``, is locked.

        Args:
            child: One of this instance's children.

        """
        exempt = self._tracking_lock_exempt_fields
        if self._tracking_locked and not exempt:
            return True
        locked: set[str] = self.__dict__.get("_tracking_locked_attributes") or set()
        if any(self.__dict__.get(name) is child for name in locked):
            return True
        if not self._tracking_locked:
            return False
        # Held by no field means attached only, which stays locked.
        names = self._tracking_holding_names(child)
        return not names or any(name not in exempt for name in names)

    def _tracking_syncs_on_link(self, location: Any) -> bool:
        """Return False for a store into an exempt field of a locked object.

        The value is not in ``__dict__`` yet, so the lock rule cannot see which field
        holds it; ``_tracking_sync_held_child`` applies the rule after the store.

        Args:
            location: The name the value is stored at.

        """
        return not (self._tracking_locked and location in self._tracking_lock_exempt_fields)

    def _tracking_refuses_write(self, attribute_name: str) -> bool:
        """Return True if a write to or delete of ``attribute_name`` is refused by a lock.

        Args:
            attribute_name: The attribute name.

        """
        if self._tracking_is_locked_attribute(attribute_name):
            return True
        return self._tracking_locked and attribute_name not in self._tracking_lock_exempt_fields

    def _tracking_store_moves_lock(self, attribute_name: str, value: Any) -> bool:
        """Return True if storing ``value`` changes the lock rule for it, so it needs a sync.

        Call it before the value is linked. Only a locked object with exempt fields
        can answer True.

        Args:
            attribute_name: The name the value is stored at.
            value: The value about to be stored.

        """
        exempt = self._tracking_lock_exempt_fields
        if not self._tracking_locked or not exempt:
            return False
        if value.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(value):
            return False
        entry = self._tracking_child_tracked_items.get(value._tracking_uuid)
        if attribute_name in exempt:
            return entry is None or entry["count"] <= 0
        if entry is None:
            return False
        others = [n for n in self._tracking_holding_names(value) if n != attribute_name]
        return bool(others) and all(n in exempt for n in others)

    def _tracking_sync_held_child(self, value: Any) -> None:
        """Lock or unlock a stored child to match the any-parent rule; run no user code.

        Args:
            value: The value just stored.

        """
        if value._tracking_uuid not in self._tracking_child_tracked_items:
            return  # deferred or waiting on a cycle: not linked, and its tree lock may not be held
        desired = value._tracking_any_parent_locks()
        if desired == value._tracking_locked:
            return
        with _TreeLockHold(value):
            if desired:
                _run_lock_notifications(value, value._tracking_lock_flags(set()), "lock()")
            else:
                value._tracking_unlock_unchecked()

    def _tracking_release_child(self, item: Any, relocate: bool = True) -> None:
        """Unlink a child no attribute holds, or relocate it if one still does.

        Args:
            item: The value that was replaced or deleted.
            relocate: Unused; kept to match the base signature.

        """
        if item.__class__ in _SCALAR_TYPES or not self._tracking_is_trackable(item):
            return
        self._tracking_recount_child(item)
        entry = self._tracking_child_tracked_items.get(item._tracking_uuid)
        if entry is None:
            return
        if entry["count"] > 0:
            self._tracking_relocate_child(entry)
        else:
            self._tracking_remove_child_tracked_item(item)

    def _tracking_relocate_child(self, entry: dict[str, Any]) -> None:
        """Point a child at the first monitored attribute holding it, if one does.

        Args:
            entry: The child's entry in ``_tracking_child_tracked_items``.

        """
        names = self._tracking_holding_names(entry["item"])
        if names:
            entry["location"] = names[0]

    def _tracking_start_monitoring(self, attribute_name: str, value: Any) -> None:
        """Convert a monitored attribute's value, store it and log ``start monitoring``.

        Runs as a tracked call: the change is described in the call's context and
        recorded, and observers are notified, once the call's state is final.

        Args:
            attribute_name: The monitored attribute name.
            value: The raw value; it is recorded unconverted in the change log.

        """
        ctx = _call_context(self)
        converted = self._tracking_convert_value(value, attribute_name)
        moves = self._tracking_store_moves_lock(attribute_name, converted)
        self._tracking_link_stored_value(converted, attribute_name)
        super().__setattr__(attribute_name, converted)
        self._tracking_recount_child(converted)
        self._tracking_original_values[attribute_name] = converted
        if moves:
            self._tracking_sync_held_child(converted)
        ctx.update(
            method=None,  # the entry carries no method
            action="start monitoring",
            location=f"{attribute_name}",
            value=value,
        )

    def tracking_add_attribute_to_monitor(self, attribute_name: str) -> None:
        """Add an attribute to the monitoring list.

        If the attribute exists and is not already monitored, it is appended to
        the monitoring list, its value is converted if necessary, and a
        ``start monitoring`` change log entry is created.

        If the attribute is not set yet, its name is registered straight away and
        the first assignment records the same ``start monitoring`` entry (and
        raises ``RuntimeError`` while the whole object is locked, unless the name is exempt).
        On a locked object, a container that only exempt fields held is locked now if
        this name is not exempt. A declared
        field that is still unset is left to its declared path: its first
        assignment records no entry.

        Args:
            attribute_name: The name of the attribute to be monitored.

        Returns:
            None

        """
        with _TreeLockHold(self):
            if attribute_name in self._tracking_attributes_to_monitor:
                return
            held = _held(self, attribute_name)
            if held is not _NOT_SET:
                self._tracking_attributes_to_monitor.append(attribute_name)
                _run_tracked(
                    self,
                    TrackedAttr._tracking_start_monitoring,
                    (attribute_name, held),
                    {},
                )
                return
            if attribute_name in self._tracking_declared_fields:
                return
            self._tracking_attributes_to_monitor.append(attribute_name)
            self._tracking_pending_monitor.add(attribute_name)

    def _tracking_attribute_change(
        self, method: str, attribute_name: str, original_value: Any, new_value: Any
    ) -> None:
        """Handle changes to tracked attributes and log the changes.

        This method is responsible for tracking changes to attributes by comparing
        the original value with the new value. If the values differ, it creates a
        change log entry that captures the details of the update, including the
        method that triggered the change and the state of the attribute before and
        after the change.

        The same object or same-type values whose equality returns True are unchanged:
        the call records nothing (see ``_same_value``; the new object is stored all the
        same). A type change, non-boolean equality or failed comparison records an update.

        Fills the running call's context; ``_run_tracked`` builds, records and delivers
        the entry.

        Args:
            method: The name of the method that triggered the attribute change.
            attribute_name: The name of the attribute that has changed.
            original_value: The original value of the attribute before the change.
            new_value: The new value of the attribute after the change.

        Returns:
            None

        """
        ctx = _call_context(self)
        if original_value is _NOT_SET:
            if attribute_name not in self._tracking_deleted_attributes:
                self._tracking_original_values.setdefault(attribute_name, new_value)
                return
            self._tracking_deleted_attributes.discard(attribute_name)
            # Assigned again after a delete: the first original value survives and
            # the assignment is always an ordinary update (nothing was held, so
            # ``data_pre_change`` is None and no equality shortcut applies).
            ctx.update(
                action="update",
                method=method,
                location=f"{attribute_name}",
                value=new_value,
                attribute_locked=False,  # a locked attribute refused the assignment
                data_pre_change=None,
                data_post_change=getattr(self, attribute_name),
            )
            return
        ctx.update(
            _replaces=[(original_value, new_value)],
            action="update",
            method=method,
            location=f"{attribute_name}",
            value=new_value,
            old_value=original_value,
            attribute_locked=False,
            data_pre_change=original_value,
            data_post_change=getattr(self, attribute_name),
        )

    def _tracking_convert_all_values(self) -> None:
        """Convert all tracked attribute values to their appropriate types.

        This method is intended to process and convert all values of the tracked
        attributes within the instance. It does not apply to this object because
        specific attributes are converted as needed when they are tracked.

        Args:
            None

        Returns:
            None

        """
        pass

    def tracking_get_original_value(self, attribute_name: str) -> Any:
        """Retrieve the original value of a specified tracked attribute.

        The original value is the value held when monitoring started: the first
        assignment of a declared field, the value present when
        ``tracking_add_attribute_to_monitor`` was called, or the first assignment
        of a name registered before it was set. It survives reassignment and
        ``del``. With auto-convert on it is the converted value, as stored.

        Args:
            attribute_name: The name of the attribute whose original value
                is to be retrieved.

        Returns:
            The original value of the specified attribute.

        Raises:
            KeyError: If the name was never monitored, or is monitored (or declared)
                but has never held a value.

        """
        try:
            return self._tracking_original_values[attribute_name]
        except KeyError:
            if self._tracking_is_lockable_name(attribute_name):
                raise KeyError(
                    f"{attribute_name!r} is monitored but has never held a value"
                ) from None
            raise KeyError(f"{attribute_name!r} is not a monitored attribute") from None

    def _tracking_is_lockable_name(self, attribute_name: str) -> bool:
        """Return whether a name is monitored or a declared field (set or not).

        Args:
            attribute_name: The attribute name.

        Returns:
            True if the name is monitored or declared in ``tracking_fields``.

        """
        return (
            attribute_name in self._tracking_attributes_to_monitor
            or attribute_name in self._tracking_declared_fields
        )

    def _tracking_require_monitored(self, attribute_name: str, verb: str) -> None:
        """Raise ``ValueError`` unless a name is monitored or a declared field.

        Args:
            attribute_name: The attribute name.
            verb: ``lock`` or ``unlock``, for the message.

        Raises:
            ValueError: If the name is neither monitored nor declared.

        """
        if not self._tracking_is_lockable_name(attribute_name):
            raise ValueError(
                f"Cannot {verb} {attribute_name!r}: it is not a monitored attribute of "
                f"{self.__class__.__name__}."
            )

    def _tracking_lock_attribute(self, attribute_name: str) -> None:
        """Lock a specified attribute to prevent modifications.

        This method adds the given attribute name to the list of locked attributes,
        ensuring that its value cannot be changed until it is unlocked. If the
        attribute is trackable, it also locks the attribute's value. Every flag is
        set before any observer runs; observer failures are raised afterwards.

        Args:
            attribute_name: The name of the attribute to be locked.

        Returns:
            None

        """
        with _TreeLockHold(self):
            self._tracking_require_monitored(attribute_name, "lock")
            seen: set[int] = set()
            pending = self._tracking_lock_attribute_flags(attribute_name, seen)
            # This object records its own entry: the locked values' entries do not reach it.
            seen.add(id(self))
            _run_lock_notifications(self, pending, "lock()")

    def _tracking_lock_attribute_flags(
        self, attribute_name: str, seen: set[int]
    ) -> list[Callable[[], None]]:
        """Set the flags for one attribute and its value; run no user code.

        Args:
            attribute_name: The name of the attribute to lock.
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications.

        """
        steps = self._tracking_lock_attribute_flag_steps(attribute_name, seen, forward=True)
        return _run_flags(steps)

    def _tracking_lock_attribute_flag_steps(
        self, attribute_name: str, seen: set[int], *, forward: bool
    ) -> _FlagSteps:
        """``_tracking_lock_attribute_flags`` as a generator; see ``_run_flags``.

        Args:
            attribute_name: The name of the attribute to lock.
            seen: ids of nodes already visited.
            forward: Whether the attribute's entry reaches the parents. A whole-object
                ``tracking_lock()`` passes False: its own entry is the summary the parents get.

        Returns:
            The pending change-entry notifications, through ``StopIteration.value``.

        """
        self._tracking_locked_attributes.add(attribute_name)
        pending: list[Callable[[], None]] = []
        value: Any = _held(self, attribute_name)
        if value is not _NOT_SET and self._tracking_is_trackable(value):
            pending.extend((yield value._tracking_lock_flag_steps(seen)))
        pending.append(
            partial(
                self._tracking_create_change_locked,
                _skip=seen if forward else True,
                action="lock",
                method="_tracking_lock_attribute",
                path=(attribute_name,),
                attribute_name=attribute_name,
                attribute_locked=self._tracking_is_locked_attribute(attribute_name),
            )
        )
        return pending

    # Equivalent mutants (#180): Default unused: every caller passes an explicit name.
    def _tracking_unlock_attribute(self, attribute_name: str = "") -> None:  # pragma: no mutate
        """Unlock a specified attribute to allow modifications.

        This method removes the given attribute name from the list of locked
        attributes, enabling changes to be made to its value. If the attribute is
        trackable, it also unlocks the attribute's value.

        Args:
            attribute_name: The name of the attribute to be unlocked.

        Returns:
            None

        """
        with _TreeLockHold(self):
            self._tracking_require_monitored(attribute_name, "unlock")
            seen: set[int] = set()
            pending = self._tracking_unlock_attribute_flags(attribute_name, seen)
            # This object records its own entry: the unlocked values' entries do not reach it.
            seen.add(id(self))
            _run_lock_notifications(self, pending, "unlock()")

    def _tracking_unlock_attribute_flags(
        self, attribute_name: str, seen: set[int]
    ) -> list[Callable[[], None]]:
        """Clear the flags for one attribute and its value; run no user code.

        Args:
            attribute_name: The name of the attribute to unlock.
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications.

        """
        steps = self._tracking_unlock_attribute_flag_steps(attribute_name, seen, forward=True)
        return _run_flags(steps)

    def _tracking_unlock_attribute_flag_steps(
        self, attribute_name: str, seen: set[int], *, forward: bool
    ) -> _FlagSteps:
        """``_tracking_unlock_attribute_flags`` as a generator; see ``_run_flags``.

        Args:
            attribute_name: The name of the attribute to unlock.
            seen: ids of nodes already visited.
            forward: Whether the attribute's entry reaches the parents. A whole-object
                ``tracking_unlock()`` passes False: its own entry is the summary the parents get.

        Returns:
            The pending change-entry notifications, through ``StopIteration.value``.

        """
        pending: list[Callable[[], None]] = []
        if attribute_name in self._tracking_locked_attributes:
            self._tracking_locked_attributes.discard(attribute_name)
            value = _held(self, attribute_name)
            if (
                value is not _NOT_SET
                and self._tracking_is_trackable(value)
                and not value._tracking_any_parent_locks()
            ):
                pending.extend((yield value._tracking_unlock_flag_steps(seen)))
            pending.append(
                partial(
                    self._tracking_create_change_locked,
                    _skip=seen if forward else True,
                    action="unlock",
                    path=(attribute_name,),
                    attribute_name=attribute_name,
                    attribute_locked=self._tracking_is_locked_attribute(attribute_name),
                )
            )
        return pending

    def tracking_lock(self, attribute_name: str = "") -> None:
        """Lock specified attributes to prevent modifications.

        This method locks the given attribute or all monitored attributes that
        currently hold a value, preventing changes to their values. A named
        attribute may be monitored but unset (declared and not yet assigned,
        registered and not yet assigned, or deleted): its first assignment is
        then refused. A locked object raises
        ``RuntimeError`` on assignment to any monitored attribute, including one
        added to monitoring after the lock, except a field in ``tracking_lock_exempt``,
        which stays writable (and so does a container only exempt fields hold).
        Locking is not counted: one ``unlock`` undoes any number of ``lock`` calls. Every
        flag in the tree is set and every entry recorded before an observer failure is raised.

        Args:
            attribute_name: The name of the attribute to be locked.
                If not provided, all monitored attributes will be locked.

        Returns:
            None

        Raises:
            ValueError: If ``attribute_name`` is not monitored and not a declared
                field (including a name that does not exist). Nothing is changed
                or logged.

        """
        if attribute_name:
            self._tracking_lock_attribute(attribute_name)
        else:
            with _TreeLockHold(self):
                _run_lock_notifications(self, self._tracking_lock_flags(set()), "lock()")

    @_deprecated_alias
    def lock(self, attribute_name: str = "") -> None:
        """Deprecated: use ``tracking_lock``.

        The same arguments, behavior and errors. It warns with ``DeprecationWarning``
        and goes from 0.4.0 at the earliest. The name is free for your own attribute:
        a field or attribute called ``lock`` shadows this method, and the package never
        calls it. A subclass that overrides it is not called by the package either;
        override ``tracking_lock``, which is called when you call it and when the object is
        attached to a parent that is already locked, not when a parent that already holds
        the object is locked. To keep fields writable on a locked object, use
        ``tracking_lock_exempt``.

        Args:
            attribute_name: See ``tracking_lock``.

        """
        warnings.warn(
            f"lock() is deprecated; use tracking_lock() (removal no earlier than "
            f"{_REMOVAL_RELEASE})",
            DeprecationWarning,
            stacklevel=2,
        )
        self.tracking_lock(attribute_name)

    def _tracking_lock_flags(self, seen: set[int]) -> list[Callable[[], None]]:
        """Set the whole-object flags; run no user code.

        Args:
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications, children first and this object last.

        """
        return _run_flags(self._tracking_lock_flag_steps(seen))

    def _tracking_lock_flag_steps(self, seen: set[int]) -> _FlagSteps:
        """``_tracking_lock_flags`` as a generator; see ``_run_flags``.

        Args:
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications, through ``StopIteration.value``.

        """
        if id(self) in seen:
            return []
        seen.add(id(self))
        pending: list[Callable[[], None]] = []
        exempt = self._tracking_lock_exempt_fields
        for attribute in self._tracking_attributes_to_monitor:
            if attribute not in exempt and _held(self, attribute) is not _NOT_SET:
                pending.extend(
                    (
                        yield from self._tracking_lock_attribute_flag_steps(
                            attribute, seen, forward=False
                        )
                    )
                )
        # A child attached with ``tracking_parent=`` and held by no field is locked too.
        for key in list(self._tracking_child_tracked_items):
            child = self._tracking_child_tracked_items[key]["item"]
            if not self._tracking_holding_names(child):
                pending.extend((yield child._tracking_lock_flag_steps(seen)))
        self._tracking_locked = True
        pending.append(
            partial(self._tracking_create_change_locked, action="lock", method="lock", _skip=seen)
        )
        return pending

    def tracking_unlock(self, attribute_name: str = "") -> None:
        """Unlock specified attributes to allow modifications.

        This method unlocks the given attribute or all monitored attributes,
        enabling changes to their values. Every flag is cleared before any
        observer failure is raised.

        ``tracking_lock()`` protects the whole tree, so the whole-object form (no
        ``attribute_name``) cannot unlock this object while a parent locks it.
        ``tracking_unlock("name")`` is not refused: it clears that attribute's own lock, and
        leaves the attribute's value locked while another parent still locks it. If a
        parent locks this object, the object stays locked, so writes to the attribute
        are still rejected. Without a name it also clears a lock by name on an exempt field
        (``tracking_lock_exempt``); with a name it makes an exempt field writable while the
        whole object stays locked.

        Args:
            attribute_name: The name of the attribute to be unlocked.
                If not provided, all monitored attributes will be unlocked.

        Returns:
            None

        Raises:
            ValueError: If ``attribute_name`` is not monitored and not a declared
                field. Unlocking a monitored name that is not locked does nothing.
            RuntimeError: Without ``attribute_name``, if a parent locks this object.
                Nothing is changed or logged.

        """
        if attribute_name:
            self._tracking_unlock_attribute(attribute_name)
        else:
            with _TreeLockHold(self):
                self._tracking_check_unlock_allowed()
                self._tracking_unlock_unchecked()

    @_deprecated_alias
    def unlock(self, attribute_name: str = "") -> None:
        """Deprecated: use ``tracking_unlock``.

        The same arguments, behavior and errors. It warns with ``DeprecationWarning``
        and goes from 0.4.0 at the earliest. See ``lock`` for the name's use as your own
        attribute and for overrides.

        Args:
            attribute_name: See ``tracking_unlock``.

        """
        warnings.warn(
            f"unlock() is deprecated; use tracking_unlock() (removal no earlier than "
            f"{_REMOVAL_RELEASE})",
            DeprecationWarning,
            stacklevel=2,
        )
        self.tracking_unlock(attribute_name)

    def _tracking_unlock_flags(self, seen: set[int]) -> list[Callable[[], None]]:
        """Clear the whole-object flags; run no user code.

        Args:
            seen: ids of nodes already visited.

        Returns:
            The pending change-entry notifications, children first and this object last.

        """
        return _run_flags(self._tracking_unlock_flag_steps(seen))

    def _tracking_unlock_flag_steps(self, seen: set[int]) -> _FlagSteps:
        """``_tracking_unlock_flags`` as a generator; see ``_run_flags``.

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
        extra = sorted(
            self._tracking_locked_attributes.difference(self._tracking_attributes_to_monitor)
        )
        for attribute in [*self._tracking_attributes_to_monitor, *extra]:
            pending.extend(
                (
                    yield from self._tracking_unlock_attribute_flag_steps(
                        attribute, seen, forward=False
                    )
                )
            )
        # A child attached with ``tracking_parent=`` and held by no field, unless another
        # parent still locks it.
        for key in list(self._tracking_child_tracked_items):
            child = self._tracking_child_tracked_items[key]["item"]
            if not self._tracking_holding_names(child) and not child._tracking_any_parent_locks():
                pending.extend((yield child._tracking_unlock_flag_steps(seen)))
        pending.append(partial(self._tracking_create_change_locked, action="unlock", _skip=seen))
        return pending

    def __setattr__(self, attribute_name: str, value: Any) -> None:
        """Set the value of the specified attribute.

        This method sets the value of the given attribute name. It first checks
        if the attribute is locked, and if so, raises a RuntimeError. It then
        retrieves the original value of the attribute and, if the attribute is
        being tracked, converts the new value if necessary. Finally, it updates
        the attribute value and logs the change if the attribute is being tracked.
        A replaced child stops forwarding its changes unless the same object is
        still held under another monitored attribute.

        Args:
            attribute_name: The name of the attribute to set.
            value: The new value to assign to the attribute.

        Returns:
            None

        Raises:
            RuntimeError: If the attribute is locked, or the whole object is locked
                (``tracking_lock()``) and the attribute is not in ``tracking_lock_exempt``,
                and the attribute is monitored. Nothing is stored or
                logged. An unmonitored attribute can still be assigned.

        """
        if attribute_name.startswith("_tracking_"):
            object.__setattr__(self, attribute_name, value)
            return
        monitored = self.__dict__.get("_tracking_attributes_to_monitor")
        if monitored is None or (
            attribute_name not in monitored and attribute_name not in self._tracking_declared_fields
        ):
            object.__setattr__(self, attribute_name, value)
            return
        scalar = value.__class__ in _SCALAR_TYPES
        if not scalar:
            self._tracking_premerge((value,), {})
        held = _locks._acquire_node_lock(self)
        try:
            if (
                scalar
                and attribute_name not in monitored
                and self._tracking_plain_conversion
                and not hasattr(type(self), attribute_name)
            ):
                # First assignment of a declared scalar: nothing to record, convert or link.
                if (
                    self._tracking_locked or self._tracking_locked_attributes
                ) and self._tracking_refuses_write(attribute_name):
                    raise RuntimeError(
                        f"{self.__class__.__name__}.{attribute_name} is locked "
                        "and cannot be modified."
                    )
                object.__setattr__(self, attribute_name, value)
                monitored.append(attribute_name)
                self._tracking_original_values[attribute_name] = value
                return
            _run_tracked(
                self,
                TrackedAttr._tracking_setattr_locked,
                (attribute_name, value, monitored),
                {},
            )
        finally:
            held.release()
            if _locks._deferred_total:
                _locks._settle_links()

    def _tracking_setattr_locked(
        self, attribute_name: str, value: Any, monitored: list[str]
    ) -> None:
        """Run ``__setattr__`` for an initialised object as a tracked call.

        The tree lock is held and the call's context is filled here; ``_run_tracked``
        records and delivers the entry. A first assignment of a declared field, or of
        a name that was only registered for monitoring, records no entry or a
        ``start monitoring`` entry, as before.

        Args:
            attribute_name: The name of the attribute to set.
            value: The new value to assign to the attribute.
            monitored: The list of monitored attribute names.

        """
        if attribute_name not in monitored:
            # ``__setattr__`` routes only monitored or declared names here, and the
            # monitored list is only ever appended to, so a name that is not monitored
            # is a declared field being assigned for the first time. If monitored names
            # can ever be removed, this case needs its own handling again.
            if self._tracking_refuses_write(attribute_name):
                raise RuntimeError(
                    f"{self.__class__.__name__}.{attribute_name} is locked and cannot be modified."
                )
            self._tracking_start_declared_field(attribute_name, value)
            return

        if (
            self._tracking_locked or self._tracking_locked_attributes
        ) and self._tracking_refuses_write(attribute_name):
            raise RuntimeError(
                f"{self.__class__.__name__}.{attribute_name} is locked and cannot be modified."
            )

        original_value = _held(self, attribute_name)
        if (
            original_value.__class__ in _SCALAR_TYPES
            and value.__class__ in _SCALAR_TYPES
            and self._tracking_plain_conversion
        ):
            # Nothing to convert, link or release for scalars.
            super().__setattr__(attribute_name, value)
            self._tracking_attribute_change("__setattr__", attribute_name, original_value, value)
            return
        if original_value is _NOT_SET and attribute_name in self._tracking_pending_monitor:
            self._tracking_pending_monitor.discard(attribute_name)
            self._tracking_start_monitoring(attribute_name, value)
            return

        is_tracking = self._tracking_is_tracking_attribute(attribute_name)
        if is_tracking:
            value = self._tracking_convert_value(value, attribute_name)
            moves = self._tracking_store_moves_lock(attribute_name, value)
            self._tracking_link_stored_value(value, attribute_name)
        else:
            moves = False
        super().__setattr__(attribute_name, value)
        if is_tracking:
            self._tracking_recount_child(value)
        if original_value is not value and original_value is not _NOT_SET:
            self._tracking_release_child(original_value)
        if moves:
            self._tracking_sync_held_child(value)

        if is_tracking:
            self._tracking_attribute_change("__setattr__", attribute_name, original_value, value)

    def __delattr__(self, attribute_name: str) -> None:
        """Delete an attribute, releasing a monitored attribute's child.

        A deleted monitored child is unlinked (or relocated when the same object is
        still held under another monitored attribute), then a ``remove`` entry is
        recorded and delivered. A monitored name is refused with ``RuntimeError`` while
        it, or the whole object, is locked; an unmonitored name is deleted plainly.

        Args:
            attribute_name: The name of the attribute to delete.

        Raises:
            RuntimeError: If a monitored attribute is locked, or the whole object is and
                the attribute is not in ``tracking_lock_exempt``.

        """
        monitored = self.__dict__.get("_tracking_attributes_to_monitor")
        if monitored is None or attribute_name not in monitored:
            object.__delattr__(self, attribute_name)
            return
        with _TreeLockHold(self):
            _run_tracked(self, TrackedAttr._tracking_delattr_locked, (attribute_name,), {})

    def _tracking_delattr_locked(self, attribute_name: str) -> None:
        """Delete a monitored attribute as a tracked call; the tree lock is held.

        Args:
            attribute_name: The monitored attribute to delete.

        Raises:
            RuntimeError: If the attribute, or the whole object, is locked.

        """
        ctx = _call_context(self)
        if self._tracking_refuses_write(attribute_name):
            raise RuntimeError(
                f"{self.__class__.__name__}.{attribute_name} is locked and cannot be modified."
            )
        old_value = self.__dict__.get(attribute_name)
        object.__delattr__(self, attribute_name)
        self._tracking_deleted_attributes.add(attribute_name)
        self._tracking_release_child(old_value)
        ctx.update(
            action="remove",
            method="__delattr__",
            location=f"{attribute_name}",
            value=old_value,
            attribute_locked=False,
            data_pre_change=old_value,
        )

    def _tracking_known_uuids_tree(
        self, level: int = 0, emptybar: dict[int, bool] | None = None, attribute_name: str = ""
    ) -> list[str]:
        """Generate a tree of known UUIDs for tracked attributes.

        This method generates a hierarchical representation of known UUIDs for
        tracked attributes, allowing for easy visualization of the relationships
        between them. It can process a specific attribute or all monitored attributes
        to construct the tree structure.

        Args:
            level: The current level of the tree traversal.
            emptybar: A dictionary to track the state of the tree traversal.
            attribute_name: The name of the attribute to start the traversal from.

        Returns:
            A list of strings representing the tree structure of known UUIDs.

        """
        if not attribute_name:
            return super()._tracking_known_uuids_tree(level, emptybar)
        if emptybar is None:
            emptybar = {}
        known_uuids: list[str] = []
        if level == 0:
            emptybar[level] = True
            known_uuids.append(f"{self._tracking_is_trackable(self)}:{self._tracking_uuid}")
            level += 1
        emptybar[level] = True
        pre_string = "".join("    " if emptybar[i] else " |  " for i in range(level))
        value = getattr(self, attribute_name)
        known_uuids.append(
            f"{pre_string} |-> Location: {attribute_name} Item: "
            f"{self._tracking_is_trackable(value)}:{value._tracking_uuid}"
        )

        known_uuids.extend(value._tracking_known_uuids_tree(level + 1, emptybar=emptybar))
        return known_uuids

    def _tracking_tree_children(self) -> Iterator[tuple[str, Any, bool]]:
        """Yield one ``(name, value, is_last)`` row per monitored attribute.

        A monitored name with no value yet yields ``_TREE_MISSING``, which is not
        trackable, so it is skipped.
        """
        left = self._tracking_attributes_to_monitor[:]
        for attribute_name in self._tracking_attributes_to_monitor:
            left.remove(attribute_name)
            value = _held(self, attribute_name)
            if value is _NOT_SET:
                # Equivalent mutants (#180): The only consumer skips non-trackable values, and None
                # is non-trackable too.
                value = _TREE_MISSING  # pragma: no mutate
            yield attribute_name, value, not left
