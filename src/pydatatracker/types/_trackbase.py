# Project: pydatatracker
# Filename: pydatatracker/types/_trackbase.py
#
# File Description: Holds the TrackBase class for tracking changes to objects.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Module for monitoring and managing data with tracking capabilities.

This module provides the `TrackBase` class, which allows for the tracking
of changes to objects and the management of relationships between tracked
objects and their children. It includes methods for locking and unlocking
objects, notifying observers of changes, and maintaining a history of
original values, making it a valuable tool for monitoring state changes in
an application.

Key Components:
    - TrackBase: A class that provides a framework for tracking and managing
      changes to objects.
    - Methods for adding, locking, unlocking, and notifying changes to objects.
    - Utility methods for handling object changes, conversions, and tracking.

Features:
    - Automatic conversion of tracked values.
    - Management of parent-child relationships for tracked objects.
    - Notification system for observers when object changes occur.
    - Locking mechanism to prevent modifications to objects.
    - Comprehensive logging of object changes and original values.

Usage:
    - Instantiate TrackBase to create an object that tracks changes.
    - Use `tracking_add_observer` to add an observer to monitor changes.
    - Lock and unlock the object using `tracking_lock` and `tracking_unlock` methods.
    - Access original values and change logs through provided methods.
    - when modifying an object, create a change log entry using
        `tracking_create_change` to record the change.

Classes:
    - `TrackBase`: Represents a class that can track object changes.

The behavior of ``TrackBase`` is split over private modules, each holding one mixin and the
helpers it needs (``_lifecycle``, ``_locks``, ``_lockstate``, ``_children``, ``_conversion``,
``_observers``, ``_history``), next to ``_state``, ``_pipeline`` and ``_deprecated``. This module
composes them and keeps what must name ``TrackBase`` at run time. Names other modules import
from here are re-exported below, except the ones that are rebound or patched (``_deferred_total``,
``_acquire_node_lock``, ``_acquire_in_order``, ``MAX_OBSERVER_CHAIN``,
``MAX_OBSERVER_REACTIONS``): those live in ``_locks`` and ``_pipeline``.

"""

# Standard Library
import logging
import types
import warnings
import weakref
from collections.abc import Callable, Iterable, Mapping
from functools import wraps
from typing import Any, ClassVar, cast

# 3rd Party
# Project
from ..utils.changelog import Rendered
from ._children import _ChildLinkMixin
from ._conversion import (
    _ConversionMixin,
    _Populator,
    _tracking_populate,
)
from ._deprecated import (
    _ALIAS_FUNCTIONS,
    _PACKAGE_DIR,
    _REMOVAL_RELEASE,
    _RENAMED_HOOKS,
    _RENAMED_METHODS,
    _WARNING_SKIPS,
    _adopt_from_mixin,
    _deprecated_alias,
    _is_deprecated_alias,
    _warn_old_hook,
)
from ._history import _HistoryMixin
from ._lifecycle import (
    _TRACKING_RUNTIME_KEYS,
    _WAITING_KEY,
    _LifecycleMixin,
    _tracking_rebuild,
)
from ._locks import (
    _MUST_WAIT,
    _UNLOCKED_BODIES,
    _count_deferred,
    _defer_link,
    _deferred_lock,
    _DeferredLink,
    _get_ident,
    _LinkLockMixin,
    _lock_owned,
    _LockGroup,
    _MethodDecorator,
    _purge_blocked,
    _relink_blocked,
    _settle_links,
    _TreeLockHold,
    check_lock,
    merges_trees,
)
from ._lockstate import (
    _FlagSteps,
    _LockStateMixin,
    _run_flags,
    _run_lock_notifications,
)
from ._observers import (
    _BuiltinMethodRef,
    _observer_key,
    _ObserverMixin,
    _ObserverRef,
)
from ._pipeline import (
    _OVERFLOW_MESSAGE,
    _ChangeScope,
    _contains,
    _covering_scope,
    _Delivery,
    _run_tracked,
    _same_value,
    track_changes,
)
from ._state import (
    _SCALAR_TYPES,
    _TALLY,
    _TREE_MISSING,
    TrackingContext,
    _call_context,
    _call_journal,
    _calls,
    _CallState,
    _TrackingKind,
)

__all__ = [
    "_ALIAS_FUNCTIONS",
    "_MUST_WAIT",
    "_OVERFLOW_MESSAGE",
    "_PACKAGE_DIR",
    "_REMOVAL_RELEASE",
    "_RENAMED_HOOKS",
    "_RENAMED_METHODS",
    "_SCALAR_TYPES",
    "_TALLY",
    "_TRACKING_RUNTIME_KEYS",
    "_TREE_MISSING",
    "_UNLOCKED_BODIES",
    "_WAITING_KEY",
    "_WARNING_SKIPS",
    "TrackBase",
    "TrackingContext",
    "_BuiltinMethodRef",
    "_CallState",
    "_ChangeScope",
    "_ChildLinkMixin",
    "_ConversionMixin",
    "_DeferredLink",
    "_Delivery",
    "_FlagSteps",
    "_HistoryMixin",
    "_LifecycleMixin",
    "_LinkLockMixin",
    "_LockGroup",
    "_LockStateMixin",
    "_MethodDecorator",
    "_ObserverMixin",
    "_ObserverRef",
    "_Populator",
    "_TrackingKind",
    "_TreeLockHold",
    "_adopt_from_mixin",
    "_call_context",
    "_call_journal",
    "_calls",
    "_contains",
    "_count_deferred",
    "_covering_scope",
    "_defer_link",
    "_deferred_lock",
    "_deprecated_alias",
    "_get_ident",
    "_is_deprecated_alias",
    "_lock_owned",
    "_materialisation",
    "_observer_key",
    "_purge_blocked",
    "_relink_blocked",
    "_resolve_renamed_names",
    "_run_flags",
    "_run_lock_notifications",
    "_run_tracked",
    "_same_value",
    "_settle_links",
    "_stores_scalars_as_is",
    "_tracking_populate",
    "_tracking_rebuild",
    "_warn_old_hook",
    "check_lock",
    "logger",
    "materialises_iterables",
    "merges_trees",
    "track_changes",
]

logger = logging.getLogger(__name__)


def _materialisation(arg: Any, mapping: bool) -> type[dict[Any, Any]] | type[list[Any]] | None:
    """Return ``dict`` or ``list`` when ``arg`` must be read into one, else ``None``.

    Lists, tuples, dicts, tracked containers, strings and non-iterables stay as they
    are (a non-iterable then fails in the method with the builtin's error). Nothing
    is read here.

    Args:
        arg: A positional argument the method will iterate.
        mapping: True when an object with ``keys()`` is a mapping (``update``).

    """
    if arg.__class__ in _SCALAR_TYPES or isinstance(
        arg, TrackBase | str | bytes | list | tuple | dict
    ):
        return None
    if mapping and hasattr(arg, "keys"):
        return dict
    if hasattr(arg, "__iter__") or hasattr(arg, "__getitem__"):
        return list
    return None


def materialises_iterables(
    positions: Callable[..., Iterable[int]],
    *,
    mapping: bool = False,
) -> _MethodDecorator:
    """Read the iterable arguments of a mutator once, before ``merges_trees`` scans them.

    Place this above ``merges_trees``. A generator, set, deque, dict view or
    mapping-like object becomes a list or dict, so the values the method will link are
    visible before any tree lock is taken. Before reading anything a locked container
    is checked under its tree lock: it raises ``RuntimeError`` and consumes nothing.
    ``check_lock`` checks again once the lock is held. A call with nothing to read
    takes no extra lock.

    Args:
        positions: Called with the call's positional arguments; returns the positions
            the method iterates.
        mapping: Pass True for ``update``.

    Returns:
        The decorator.

    """

    def decorator[**P, R](method: Callable[P, R]) -> Callable[P, R]:
        @wraps(method)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            wanted = set(positions(*args))
            kinds = {
                index: kind
                for index, arg in enumerate(args)
                if index in wanted and (kind := _materialisation(arg, mapping)) is not None
            }
            if kinds and getattr(self, "_tracking_tree_lock", None) is not None:
                with _TreeLockHold(self):
                    if self._tracking_locked:
                        raise RuntimeError(
                            f"{self.__class__.__name__} is locked and cannot be modified."
                        )
                args = tuple(
                    kinds[index](arg) if index in kinds else arg for index, arg in enumerate(args)
                )
            return method(self, *args, **kwargs)

        return cast("Callable[P, R]", wrapper)

    return decorator


_DELIVERY_STEPS = (
    "_tracking_receive_change",
    "_tracking_deliver_change",
    "_tracking_run_observers",
    "_tracking_finish_delivery",
)


def _resolve_renamed_names(cls: type) -> None:
    """Make a class that still uses an old extension-point or method name work, and warn once.

    Runs once per class, at class creation, so the write path never pays for it. For
    each old hook name the class defines itself:

    - only the old name: the definition is also bound to the new name, so the package
      (which reads only the new names) finds it, and one ``DeprecationWarning`` points
      at the ``class`` statement;
    - both names: the new one wins and the old definition is replaced by it;
    - only the new name: the old name is bound to it, so ``super()`` calls and reads
      of the old name still see the most derived definition;
    - neither: a plain mixin among the bases may define the old name
      (``_adopt_from_mixin``).

    The most derived class that defines either name wins, whichever name its bases used.
    A ``def`` of an old method name (``lock`` and the like) is not forwarded: the package never
    calls the old names, so it is warned about and then only reachable by its own name.
    Plain attributes of those names are user data and are left alone.

    Args:
        cls: The class that was just created.

    """
    own = cls.__dict__
    for old, new in _RENAMED_HOOKS.items():
        has_old = old in own
        has_new = new in own
        if has_old:
            _warn_old_hook(cls, old, new, " The old definition is ignored." if has_new else "")
        if has_old and not has_new:
            setattr(cls, new, own[old])
        elif has_new:
            setattr(cls, old, own[new])
        else:
            _adopt_from_mixin(cls, old, new)
    cls._tracking_overrides_conversion = (  # type: ignore[attr-defined]
        cls.tracking_convert_item is not TrackBase.tracking_convert_item  # type: ignore[attr-defined]
        or cls._tracking_convert_value is not TrackBase._tracking_convert_value  # type: ignore[attr-defined]
    )
    cls._tracking_plain_delivery = all(  # type: ignore[attr-defined]
        getattr(cls, name) is getattr(TrackBase, name) for name in _DELIVERY_STEPS
    )
    for old, new in _RENAMED_METHODS.items():
        value = own.get(old)
        if isinstance(value, types.FunctionType) and not _is_deprecated_alias(value):
            warnings.warn(
                f"{cls.__qualname__} overrides {old!r}, which is deprecated; the package "
                f"calls {new!r} and never {old!r}, so this override is not called by it. "
                f"Override {new!r} instead.",
                DeprecationWarning,
                stacklevel=2,
                skip_file_prefixes=tuple(_WARNING_SKIPS),
            )


class TrackBase(
    _LifecycleMixin,
    _LinkLockMixin,
    _LockStateMixin,
    _ChildLinkMixin,
    _ConversionMixin,
    _ObserverMixin,
    _HistoryMixin,
):
    """Base class for tracking changes to objects.

    This class provides a framework for tracking and managing changes to objects.
    It includes methods for adding observers, locking and unlocking objects,
    notifying observers of changes, and maintaining a history of changes. It
    supports automatic conversion of values to trackable types and management of
    parent-child relationships for tracked objects.

    Thread safety: every tree of tracked containers shares one
    lock that is held for the whole of each mutating call, so concurrent mutation
    of one tree is serialised. Linking a tracked container into another tree
    merges the two locks with one pointer; unlinking never splits them. Reads are
    not locked. See
    ``docs/usage/threading.md``.

    Copy semantics: ``copy.copy``, ``copy.deepcopy`` and ``pickle`` build an
    independent tracked object (new uuid, history of only its own ``init`` entry,
    no observers or parent, configuration and lock state kept, fresh tree lock).
    ``copy()`` on a container is a read. See ``docs/usage/basics.md``.

    """

    # Whether a new instance records the ``init`` entry unless told otherwise; a subclass
    # sets ``tracking_record_init = False`` to skip it. ``_tracking_record_init`` is the
    # deprecated spelling, kept in step with it for the classes that still use it.
    tracking_record_init: ClassVar[bool] = True
    _tracking_record_init: bool = True
    # True when the class (or a base below TrackBase) replaces ``tracking_convert_item`` or
    # ``_tracking_convert_value``, under either spelling. Resolved once at class creation by
    # ``_resolve_renamed_names``, after the old and new names are bound to one function.
    _tracking_overrides_conversion: ClassVar[bool] = False
    # True when the class replaces none of the delivery steps in ``_DELIVERY_STEPS``, so a
    # call that nobody observes may record its entry directly (see ``_run_tracked``).
    _tracking_plain_delivery: ClassVar[bool] = True

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Bind the old extension-point names to the new ones (``_resolve_renamed_names``).

        Args:
            **kwargs: Passed through to the parent implementation.

        """
        super().__init_subclass__(**kwargs)
        _resolve_renamed_names(cls)

    # Set by each tracked type; ``_tracking_is_trackable`` reports it.
    _tracking_kind: ClassVar[_TrackingKind] = ""
    # True where tree locations are subscripts (``['k']``) rather than delimiter-led.
    _tracking_subscript_locations: ClassVar[bool] = False

    def __init__(
        self,
        *,
        tracking_name: str | None = None,
        # Equivalent mutants (#180): Default unused: every subclass passes it, and TrackBase is not
        # public.
        tracking_auto_convert: bool = False,  # pragma: no mutate
        tracking_parent: "TrackBase | None" = None,
        # Equivalent mutants (#180): Default unused: every subclass passes it, and TrackBase is not
        # public.
        tracking_location: str | None = "",  # pragma: no mutate
        tracking_capture_snapshots: bool | None = None,
        tracking_capture_stack: bool | None = None,
        tracking_record_init: bool | None = None,
        tracking_max_changes: int | None = None,
        # Equivalent mutants (#180): Default unused: every subclass passes it, and TrackBase is not
        # public.
        tracking_delimiter: str = "+",  # pragma: no mutate
    ) -> None:
        """Initialize a new instance of the TrackBase class.

        All options are keyword-only and shared by ``TrackedDict``, ``TrackedList``
        and ``TrackedAttr``. An unknown option raises ``TypeError``. See
        ``docs/usage/basics.md#constructor-options``.

        Args:
            tracking_name: An optional name for the instance, read back through
                the ``tracking_name`` property.
            tracking_auto_convert: Convert stored ``dict`` and ``list`` values to
                tracked containers (default False).
            tracking_parent: An optional parent instance for establishing a hierarchy.
            tracking_location: The location of the tracked attribute.
            tracking_capture_snapshots: Record before/after reprs. ``None`` inherits
                from ``tracking_parent``, else False.
            tracking_capture_stack: Record the call stack. ``None`` inherits from
                ``tracking_parent``, else False.
            tracking_record_init: Whether the ``init`` change entry (with the full
                ``init_data``) is recorded. ``init_data`` comes from
                ``_tracking_init_data`` and never calls the instance's own
                ``__repr__`` or ``__str__``. ``None`` inherits from
                ``tracking_parent``, else the class default
                ``tracking_record_init`` (True).
            tracking_max_changes: Caps the change history at that many entries
                (oldest dropped first); ``0`` keeps none. ``None`` inherits from
                ``tracking_parent``, else history is unbounded. A child cannot pass
                None to lift a parent's cap. A negative value raises ``ValueError``.
            tracking_delimiter: The delimiter used for tracking attribute locations.
                Set by each container type; not a container option.

        Returns:
            None

        """
        shell = _calls.shell
        if shell is not None:
            _calls.shell = None
        self._tracking_name = tracking_name
        self._tracking_locked = False
        self._tracking_auto_convert = tracking_auto_convert
        self._tracking_delimiter = tracking_delimiter
        self._tracking_debug_flag = False
        snapshots = tracking_capture_snapshots
        stack = tracking_capture_stack
        max_changes = tracking_max_changes
        record_default = type(self).tracking_record_init
        if tracking_parent is not None:
            if snapshots is None:
                snapshots = getattr(tracking_parent, "_tracking_capture_snapshots", False)
            if stack is None:
                stack = getattr(tracking_parent, "_tracking_capture_stack", False)
            inherited = getattr(tracking_parent, "_tracking_record_init", None)
            if inherited is not None:
                record_default = bool(inherited)
            if max_changes is None:
                max_changes = getattr(tracking_parent, "_tracking_max_changes", None)
        self._tracking_capture_snapshots = bool(snapshots)
        self._tracking_capture_stack = bool(stack)
        self._tracking_record_init = (
            record_default if tracking_record_init is None else tracking_record_init
        )
        if max_changes is not None and max_changes < 0:
            msg = f"tracking_max_changes must be >= 0 or None, got {max_changes}"
            raise ValueError(msg)
        self._tracking_max_changes = max_changes
        self._tracking_reset_runtime_state()
        if self._tracking_record_init:
            self.tracking_create_change(
                action="init", init_data=Rendered(self._tracking_init_data())
            )
        populator = _calls.populator
        if shell is not None and populator is not None:
            # Filled by the populator that is converting the parent, not by a nested call.
            populator.new_shells.append((self, shell))
        else:
            self._tracking_convert_all_values()
        # Link after construction so the parent never sees this child's own
        # construction entries.
        if tracking_parent is not None:
            try:
                tracking_parent._tracking_add_child_tracked_item(tracking_location, self)
            except BaseException:
                # A constructor that fails leaves no link on the parent.
                tracking_parent._tracking_remove_child_tracked_item(self)
                raise

    def _tracking_debug(self, message: str) -> None:
        """Log a debug message if debugging is enabled.

        This method checks if the debugging flag is set for the instance. If debugging
        is enabled, it logs the provided message using the logging module, including
        a shortened version of the instance's UUID for identification.

        Args:
            message: The debug message to be logged.

        Returns:
            None

        """
        if self._tracking_debug_flag:
            logger.info("%s..%s - %s", self._tracking_uuid[:4], self._tracking_uuid[-4:], message)

    def _tracking_parent_ref(self, parent: "TrackBase") -> "weakref.ref[TrackBase]":
        """Return a weak reference to ``parent`` that removes its own entry when it dies.

        The callback can run in any thread at any time, including during garbage
        collection, so it takes no lock and runs no user code: one ``dict.pop`` on this
        child's parent table, found through a weak reference to the child. It removes the
        entry only if it still holds this reference. Readers take their snapshot
        through ``_tracking_parent_items``, which tolerates the pop.
        """
        child_ref = weakref.ref(self)
        uuid = parent._tracking_uuid

        def forget(ref: weakref.ref[TrackBase]) -> None:
            child = child_ref()
            if child is None:
                return
            parents = child._tracking_parents
            if parents.get(uuid) is ref:
                parents.pop(uuid, None)

        return weakref.ref(parent, forget)

    def _tracking_scan_foreign(
        self,
        value: object,
        top: bool,
        lock: Any,
        foreign: list["TrackBase"],
        seen: set[int],
    ) -> None:
        """Collect trackable values under ``value`` whose lock group is not ``lock``.

        Only builtin containers are read: ``materialises_iterables`` has already
        turned sets, deques, views, iterators and mapping-like arguments into lists
        and dicts.

        Args:
            value: An argument, a pair of one, or something found inside one.
            top: True for a direct argument or a pair, whose containers are always
                scanned; below that, containers are scanned only with
                ``tracking_auto_convert`` on.
            lock: The lock group of the instance being mutated.
            foreign: Receives the values found.
            seen: Ids of the plain containers already scanned.

        """
        auto_convert = self._tracking_auto_convert
        stack: list[tuple[object, bool]] = [(value, top)]
        while stack:
            value, top = stack.pop()
            if isinstance(value, TrackBase):
                if self._tracking_is_trackable(value) and value._tracking_tree_lock is not lock:
                    foreign.append(value)
                continue
            if not (top or auto_convert) or id(value) in seen:
                continue
            if isinstance(value, Mapping):
                seen.add(id(value))
                items = list(value.values())
            elif isinstance(value, list | tuple):
                seen.add(id(value))
                items = list(value)
            else:
                continue
            stack.extend(
                (item, False) for item in reversed(items) if item.__class__ not in _SCALAR_TYPES
            )

    def tracking_detach_child(self, child: "TrackBase") -> None:
        """Stop tracking a child that was attached with ``tracking_parent=``.

        Constructing a tracked container with ``tracking_parent=parent`` links it to
        ``parent`` without storing it there: ``parent`` keeps it alive and passes its
        changes up under the given location. This is the way to undo that. After it,
        the child's changes no longer reach ``parent`` (nor the parent's observers and
        history) and ``parent`` no longer keeps the child alive. The child keeps its
        own history, observers and any other parents. Attaching records no entry, and
        neither does detaching.

        A child that ``parent`` really holds (a value of a dict or list, or of a monitored
        attribute) is refused: the store would still hold it. Remove it from the
        container instead, which unlinks it.

        Detaching is allowed on a locked parent, as attaching is. The any-parent lock
        rule then applies as it does to any unlinked child: a child that only this parent
        locked is unlocked (one ``unlock`` entry in its own history, which reaches its
        other parents, if any), and a child another parent still locks stays locked.

        Args:
            child: The container to detach.

        Raises:
            TypeError: If ``child`` is not a tracked container.
            ValueError: If ``child`` is not attached to this container, or is held by it.

        """
        if not isinstance(child, TrackBase) or "_tracking_uuid" not in child.__dict__:
            raise TypeError(f"expected a tracked container, got {type(child).__name__}")
        with _TreeLockHold(self):
            entry = self._tracking_child_tracked_items.get(child._tracking_uuid)
            if entry is None:
                if id(child) in self._tracking_unlinked_counts:
                    raise ValueError(
                        "the child is held by this container; remove it from the container instead"
                    )
                raise ValueError("the child is not attached to this container")
            if entry["count"] > 0:
                raise ValueError(
                    "the child is held by this container; remove it from the container instead"
                )
            locked_here = self._tracking_locks_child(child)
            self._tracking_remove_child_tracked_item(child)
            if locked_here and child._tracking_locked and not child._tracking_any_parent_locks():
                child._tracking_unlock_unchecked()

    def _tracking_is_trackable(self, obj: Any) -> _TrackingKind:
        """Check if an object is trackable.

        This method determines if the provided object is an instance of a trackable
        type, such as `TrackedDict`, `TrackedList`, or `TrackedAttr`. It returns a
        string representing the type of the trackable object, or an empty string if
        the object is not trackable.

        Args:
            obj: The object to check for trackability.

        Returns:
            A string indicating the type of the trackable object, or an empty string
            if the object is not trackable.

        """
        return type(obj)._tracking_kind if isinstance(obj, TrackBase) else ""


# The conversion and store hooks as they are here, captured at import. A class keeps the default
# behavior for a plain value when every one of them is still the original, whatever was patched
# on it or on ``TrackBase`` since the class was made.
_ORIGINAL_HOOKS: tuple[tuple[str, Any], ...] = tuple(
    (name, getattr(TrackBase, name))
    for name in (
        "tracking_convert_item",
        "_tracking_convert_value",
        "_tracking_convert_to_trackable",
        "_tracking_store_item",
    )
)


def _stores_scalars_as_is(cls: type, link: Any) -> bool:
    """Return True when ``cls`` stores an exact scalar without conversion, link or store.

    Checked when asked, by identity against the functions captured at import, so a hook
    patched on an existing class (or on ``TrackBase``) is seen. A hook set on one instance is
    not considered.

    Args:
        cls: The container class.
        link: The class's own default ``_tracking_link_stored_value``.

    Returns:
        Whether every conversion, store and link hook of ``cls`` is the default one.

    """
    for name, original in _ORIGINAL_HOOKS:
        if getattr(cls, name) is not original:
            return False
    return bool(cls._tracking_link_stored_value is link)  # type: ignore[attr-defined]
