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

"""

# Standard Library
import copy
import datetime
import logging
import threading
import types
import warnings
import weakref
from collections import deque
from collections.abc import Callable, Generator, Iterable, Iterator, Mapping
from functools import partial, wraps
from pathlib import Path
from typing import Any, ClassVar, Literal, Protocol, cast, overload

# 3rd Party
# Project
from ..utils.changelog import ChangeLogEntry, Rendered, _new_id, _snapshot, _tree_item
from ..utils.safe_repr import safe_repr
from .actor import current_actor

logger = logging.getLogger(__name__)

# Argument types that can never hold a tracked value; the pre-merge scan skips them.
_SCALAR_TYPES: frozenset[type] = frozenset({int, str, float, bool, bytes, type(None)})

# The kind a tracked type reports for ``_tracking_is_trackable``; "" means not tracked.
_TrackingKind = Literal["TrackedDict", "TrackedList", "TrackedAttr", ""]

# Yielded by ``_tracking_tree_children`` for a monitored name with no value yet. It is
# not trackable, so the uuid-tree skips it.
_TREE_MISSING: Any = object()


_get_ident = threading.get_ident


class _LockGroup:
    """The tree lock of a set of linked containers, merged with a single pointer.

    Every container points at a group. Linking two trees merges their groups: the
    lighter one gets ``parent`` set to the heavier, so no container is rewritten.
    Only a thread holding both locks merges. A thread waiting on a group that was
    merged away re-checks ``parent`` once it has the lock and retries on the root.

    The group records the owning thread and the recursion depth itself, so nothing
    reads a private attribute of ``threading.RLock``.

    Attributes:
        lock: The underlying reentrant lock.
        parent: The group this one was merged into, or None for a root.
        owner: Thread id of the holder, or None when free.
        depth: Units held by ``owner``, counting units forwarded from merged groups.
        weight: Number of groups merged into this root, itself included.
        forward: The group that took over this one's units at a merge, while held.
        blocked: Stores refused because they would close a cycle, or None. Maps
            ``(id(container), id(value))`` to ``(weakref, weakref, location)``. A hint
            only: ``_relink_blocked`` re-checks each entry. Read and written with the
            lock held; a merge moves the loser's entries to the survivor.
        blocked_limit: Size at which ``blocked`` purges stale entries before growing.

    """

    __slots__ = (
        "blocked",
        "blocked_limit",
        "depth",
        "forward",
        "lock",
        "owner",
        "parent",
        "weight",
    )

    def __init__(self) -> None:
        self.lock: Any = threading.RLock()
        self.parent: _LockGroup | None = None
        self.owner: int | None = None
        self.depth = 0
        self.weight = 1
        self.forward: _LockGroup | None = None
        self.blocked: dict[tuple[int, int], tuple[Any, Any, Any]] | None = None
        self.blocked_limit = 32

    def root(self) -> "_LockGroup":
        """Return the root group, shortening the path walked (path halving).

        Takes no lock and does not rely on the GIL. It only writes a pointer to an
        ancestor, which is a valid answer at any later time: ``parent`` is set once,
        from None, by the thread that holds the lock, and never reset.
        """
        group = self
        while (up := group.parent) is not None:
            above = up.parent
            if above is None:
                return up
            group.parent = above
            group = above
        return group

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        """Take the lock and record the owning thread; same contract as ``RLock.acquire``."""
        if not self.lock.acquire(blocking, timeout):
            return False
        self.owner = _get_ident()
        self.depth += 1
        return True

    def release(self) -> None:
        """Release one unit of this group and one of each group it forwards to.

        Raises:
            RuntimeError: The calling thread does not own this group.

        """
        if self.owner != _get_ident():
            raise RuntimeError("cannot release a tree lock this thread does not hold")
        group: _LockGroup | None = self
        while group is not None:
            following = group.forward
            group.depth -= 1
            if group.depth == 0:
                # Clear before the lock goes: after that another thread may own it.
                group.owner = None
                group.forward = None
            group.lock.release()
            group = following

    def _is_owned(self) -> bool:
        """Return True if the calling thread holds this group (the lock-protocol name)."""
        return self.owner == _get_ident()

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, *exc: object) -> None:
        self.release()

    def merge(self, other: "_LockGroup") -> "_LockGroup":
        """Merge two root groups and return the survivor. The caller holds both.

        The heavier group survives; ``self`` on a tie. The survivor is taken as many
        more times as the loser is held (reentrant, so it cannot block) and the loser
        forwards to it. A thread that holds the loser more than once then stays
        protected after the inner holds end.

        Args:
            other: The other root group.

        Returns:
            The group that is now the root of both.

        """
        if other is self:
            return self
        survivor, loser = (other, self) if other.weight > self.weight else (self, other)
        held = loser.depth
        for _ in range(held):
            survivor.lock.acquire()
        survivor.depth += held
        survivor.weight += loser.weight
        if held:
            survivor.owner = _get_ident()
            loser.forward = survivor
        if loser.blocked:
            if survivor.blocked is None:
                survivor.blocked = loser.blocked
            else:
                survivor.blocked.update(loser.blocked)
            survivor.blocked_limit = max(survivor.blocked_limit, loser.blocked_limit)
        loser.blocked = None
        # Last: a thread that sees the pointer sees a finished merge.
        loser.parent = survivor
        return survivor


def _lock_owned(group: Any) -> bool:
    """Return True if the calling thread holds the given tree lock group."""
    return bool(group.owner == _get_ident())


def _acquire_in_order(order: "list[_LockGroup]") -> None:
    """Take every group in ``order`` (sorted by lock ``id``), waiting for each in turn.

    Only a thread that holds no tree lock calls this, so every waiter holds only locks
    lower in the order than the one it waits for, and no cycle can form.
    """
    for group in order:
        group.acquire()


def _acquire_node_lock(node: Any) -> Any:
    """Acquire ``node``'s tree lock group and return it.

    A merge can move a node's group while this thread waits on the old one, so the
    group is checked to still be a root once its lock is held, and the acquire is
    retried on the root if it is not. The caller must release the returned group.
    """
    group = node._tracking_group
    while True:
        if group.parent is not None:
            group = node._tracking_tree_lock
        group.lock.acquire()
        if group.parent is None:
            group.owner = _get_ident()
            group.depth += 1
            return group
        # Merged away while waiting: leave it as it was and retry on the root.
        group.lock.release()
        group = node._tracking_tree_lock


def _purge_blocked(group: _LockGroup) -> None:
    """Drop the entries of ``group.blocked`` that can no longer link; the lock is held.

    An entry is stale when the container or the value is gone, the container no longer
    holds the value unlinked, or the value is linked since. The limit then grows with
    what is left, so a large live set is not purged on every store.
    """
    blocked = group.blocked
    if blocked is None:
        return
    for key, (container_ref, value_ref, _location) in list(blocked.items()):
        container = container_ref()
        value = value_ref()
        if (
            container is None
            or value is None
            or container._tracking_unlinked_counts.get(id(value), 0) <= 0
            or value._tracking_uuid in container._tracking_child_tracked_items
        ):
            del blocked[key]
    group.blocked_limit = max(32, 2 * len(blocked))


def _relink_blocked(group: _LockGroup) -> None:
    """Link every waiting value whose cycle is now broken; the lock of ``group`` is held.

    Each entry is checked against the graph as it is then, so a link made earlier in
    the pass counts. Both ends of an entry share ``group``, so no second tree lock is
    waited for. An entry that can never link, or never will, is dropped; one still
    closing a cycle stays.
    """
    blocked = group.blocked
    if not blocked:
        return
    for key, (container_ref, value_ref, location) in list(blocked.items()):
        if key not in blocked:
            continue
        container = container_ref()
        value = value_ref()
        if (
            container is None
            or value is None
            or container._tracking_unlinked_counts.get(id(value), 0) <= 0
            or value._tracking_uuid in container._tracking_child_tracked_items
            or container._tracking_tree_lock is not group
            or value._tracking_tree_lock is not group
        ):
            del blocked[key]
            continue
        if container is value or value._tracking_reaches(container):
            continue
        del blocked[key]
        container._tracking_link_held(location, value, True)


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


class _TreeLockHold:
    """Context manager holding a node's tree lock with the acquire-and-recheck rule."""

    __slots__ = ("_lock", "_node")

    def __init__(self, node: Any) -> None:
        self._node = node
        # Equivalent mutants (#180): __enter__ always sets _lock before __exit__ can read it.
        self._lock: Any = None  # pragma: no mutate

    def __enter__(self) -> None:
        self._lock = _acquire_node_lock(self._node)

    def __exit__(self, *exc: object) -> None:
        self._lock.release()
        if _deferred_total:
            _settle_links()


# Maps a ``track_changes`` wrapper to its lock-free body, so ``check_lock`` can
# run it under the lock it already holds. A registry, not a wrapper attribute:
# ``functools.wraps`` copies ``__dict__`` and would leak it to outer wrappers.
_UNLOCKED_BODIES: dict[Callable[..., Any], Callable[..., Any]] = {}


class _MethodDecorator(Protocol):
    """A decorator that keeps the signature of the method it wraps."""

    def __call__[**P, R](self, method: Callable[P, R], /) -> Callable[P, R]: ...


@overload
def merges_trees[**P, R](method: Callable[P, R], *, pairs: bool = False) -> Callable[P, R]: ...


@overload
def merges_trees(method: None = None, *, pairs: bool = False) -> _MethodDecorator: ...


def merges_trees(method: Callable[..., Any] | None = None, *, pairs: bool = False) -> Any:
    """Merge the tree locks of already-tracked arguments into the instance's before storing.

    Place this outermost (or just below ``materialises_iterables``), above
    ``check_lock``. Merging before the instance's lock is taken means no thread ever
    has to take two tree locks while holding one. The one case left is a value made
    by a ``tracking_convert_item`` hook. It is merged inside the mutation only while
    that costs no wait: when the other tree's lock is busy, the link is deferred
    (``_defer_link``) until this thread holds no tree lock.

    Args:
        method: The storing mutator to decorate.
        pairs: Pass True for ``update``, whose list or tuple arguments hold
            ``(key, value)`` pairs.

    Returns:
        The wrapped method, or the decorator when called with ``pairs=``.

    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            self._tracking_premerge(args, kwargs, pairs=pairs)
            return func(self, *args, **kwargs)

        return wrapper

    return decorator if method is None else decorator(method)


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


def check_lock[**P, R](method: Callable[P, R]) -> Callable[P, R]:
    """Ensure methods are not called on locked objects.

    This decorator wraps a method to check if the instance is locked before
    executing the method. If the instance is locked, it raises a RuntimeError,
    preventing any modifications to the object.

    The check and the wrapped method run under one acquisition of the tree
    lock. If ``method`` is a ``track_changes`` wrapper, its lock-free body runs
    under that acquisition instead of taking the lock again.

    Args:
        method: The method to be decorated for lock checking.

    Returns:
        The wrapped method that includes lock checking functionality.

    """

    # When wrapping a ``track_changes`` wrapper, run its lock-free body: this
    # wrapper already holds the tree lock, so the tree lock is taken once per call.
    body = _UNLOCKED_BODIES.get(method, method)

    @wraps(method)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        """Check if the instance is locked before executing the method.

        This function is used as a decorator to ensure that a method cannot be called
        if the instance is in a locked state. If the instance is locked, it raises a
        RuntimeError, preventing any modifications to the object.

        Args:
            self: The instance of the class.
            *args: Positional arguments to be passed to the method.
            **kwargs: Keyword arguments to be passed to the method.

        Returns:
            The result of the method if the instance is not locked.

        Raises:
            RuntimeError: If the instance is locked.
            AttributeError: If the instance is used before ``TrackBase.__init__`` ran.

        """
        held = _acquire_node_lock(self)
        try:
            if self._tracking_locked:
                raise RuntimeError(f"{self.__class__.__name__} is locked and cannot be modified.")
            return body(self, *args, **kwargs)
        finally:
            held.release()
            if _deferred_total:
                _settle_links()

    return cast("Callable[P, R]", wrapper)


TrackingContext = dict[str, Any]
"""One tracked call's change details: ``action``, ``value``, ``location``, and so on."""


class _CallState(threading.local):
    """Per-thread call state; each thread starts with empty stacks."""

    def __init__(self) -> None:
        self.stack: list[tuple[Any, Any, Any]] = []
        self.scopes: list[_ChangeScope] = []
        self.deferred: list[_DeferredLink] = []
        # The populator now filling containers, and the source id a container being built
        # as a shell was made from (read and cleared by ``TrackBase.__init__``).
        self.populator: _Populator | None = None
        self.shell: int | None = None


_calls = _CallState()
"""Per-thread state of the tracked calls now running.

``stack`` holds ``(owner, context, journal)`` for each call. The journal lists the child
links and occurrence counts the call made, so a call that raises can put them back (see
``TrackBase._tracking_undo_journal``). ``scopes`` holds the open ``_ChangeScope`` objects,
which deliver the calls' entries once the outermost call's state is final.
"""


class _Populator:
    """Fills a container and the containers inside it with an explicit stack.

    Converting nested input one constructor call per level would use seven stack frames
    per level. A child container made while its parent is being filled is a *shell*: its
    constructor registers it here instead of filling it, and ``run`` fills it right after
    the parent's current step, so the conversion hooks keep their depth-first order.
    ``path`` holds the ids of the plain sources of the shells being filled, which is how
    a source that contains itself is caught.
    """

    __slots__ = ("current", "frames", "new_shells", "path", "stack_len")

    def __init__(self) -> None:
        self.frames: list[tuple[Any, Iterator[None], int | None]] = []
        self.new_shells: list[tuple[Any, int]] = []
        self.path: set[int] = set()
        self.current: Any = None
        self.stack_len = 0

    def start(self, node: Any, source: int | None = None) -> None:
        """Put ``node`` on the stack to be filled; ``source`` is the id of its plain input."""
        if source is not None:
            self.path.add(source)
        self.frames.append((node, node._tracking_convert_steps(), source))

    def run(self, root: Any) -> None:
        """Fill ``root`` and every shell made while doing so, one step at a time."""
        self.start(root)
        frames = self.frames
        tracked_calls = _calls.stack
        while frames:
            node, steps, source = frames[-1]
            self.current = node
            self.stack_len = len(tracked_calls)
            self.new_shells = []
            try:
                next(steps)
            except StopIteration:
                frames.pop()
                if source is not None:
                    self.path.discard(source)
                continue
            for shell, shell_source in reversed(self.new_shells):
                self.start(shell, shell_source)
        self.current = None


def _tracking_populate(root: Any) -> None:
    """Fill ``root`` from the values it was built with, without a stack frame per level.

    Args:
        root: A container whose values are to be converted and linked.

    """
    state = _calls
    previous = state.populator
    populator = _Populator()
    state.populator = populator
    try:
        populator.run(root)
    finally:
        state.populator = previous


_MUST_WAIT: list[Any] = []
"""Returned by ``_tracking_acquire_for_link`` when the link must wait; compared by identity."""

_deferred_total = 0
"""Links deferred by all threads and not yet settled; the normal path reads only this."""

_deferred_lock = threading.Lock()


class _DeferredLink:
    """A link postponed because the other tree's lock was busy, made once this thread is free.

    Attributes:
        parent: The container that stores the child.
        child: The tracked container to link.
        location: The index, key or name it was stored at.
        sync_lock: Apply the any-parent lock rule when linking.
        counted: The store is tallied in ``parent._tracking_unlinked_counts``; the link is
            made only while the tally is still there.
    """

    __slots__ = ("child", "counted", "location", "parent", "sync_lock")

    def __init__(self, parent: Any, child: Any, location: Any, sync_lock: bool) -> None:
        self.parent = parent
        self.child = child
        self.location = location
        self.sync_lock = sync_lock
        self.counted = False


def _count_deferred(change: int) -> None:
    """Add ``change`` to the number of links waiting to be settled."""
    global _deferred_total
    with _deferred_lock:
        _deferred_total += change


def _defer_link(parent: Any, child: Any, location: Any, sync_lock: bool) -> _DeferredLink:
    """Postpone linking ``child`` under ``parent``; ``_settle_links`` makes the link."""
    record = _DeferredLink(parent, child, location, sync_lock)
    _calls.deferred.append(record)
    _count_deferred(1)
    return record


def _settle_links() -> None:
    """Make this thread's deferred links once it is out of every tracked call.

    Called after a tree lock is released. It does nothing while a tracked call is still
    running on this thread, or while the thread still holds the lock of a tree to be
    linked: the outermost call or hold settles. The thread holds no tree lock of its own
    then, so waiting for the two locks of one link, in ``id`` order, cannot deadlock with
    another thread doing the same.

    A link that raises does not stop the ones after it; the first error is raised at the
    end.
    """
    state = _calls
    pending = state.deferred
    if state.stack or state.scopes:
        return
    if any(
        _lock_owned(node._tracking_tree_lock)
        for record in pending
        for node in (record.parent, record.child)
    ):
        return
    error: Exception | None = None
    while pending:
        record = pending.pop(0)
        _count_deferred(-1)
        try:
            record.parent._tracking_settle_link(record)
        except Exception as exc:
            error = error or exc
    if error is not None:
        raise error


# Second element of a journal record for a tally increment (a refused, unlinked store).
_TALLY: Any = object()


def _call_journal(owner: Any) -> "list[tuple[Any, Any, Any]] | None":
    """Return the journal of the nearest running tracked call on ``owner``, else None.

    A child built inside a hook links itself through ``tracking_parent=`` while the
    hook runs, so the links made then belong to the call that is running the hook.
    A nested tracked call on the same container has its own frame and journal.

    Args:
        owner: The container whose links are being recorded.

    Returns:
        The journal list, or None when no tracked call is running on ``owner``.

    """
    stack = getattr(_calls, "stack", None)
    if stack:
        for frame in reversed(stack):
            if frame[0] is owner:
                journal: list[tuple[Any, Any, Any]] = frame[2]
                return journal
    return None


def _call_context(owner: Any) -> TrackingContext:
    """Return the context of the tracked call running on ``owner`` in this thread.

    A method body calls this once, as its first statement, and uses the result
    from then on. Each call has its own dict, so a nested call, an observer that
    mutates the same object, or another thread cannot reset it.

    Args:
        owner: The instance whose tracked method is running.

    Returns:
        The running call's context.

    Raises:
        RuntimeError: If no tracked call is running on ``owner`` in this thread.

    """
    stack = getattr(_calls, "stack", None)
    if stack and stack[-1][0] is owner:
        context: TrackingContext = stack[-1][1]
        return context
    raise RuntimeError("a tracked method body ran outside its tracked call")


def track_changes[**P, R](method: Callable[P, R]) -> Callable[P, R]:
    """Track changes made to an object.

    This decorator wraps a method to monitor changes to the object.
    It gives each call its own tracking context (see ``_call_context``), captures
    the state before and after the method execution, and logs any changes,
    including removed items and updates to tracked objects.

    The wrapper takes the tree lock itself. Under ``check_lock`` the lock-free
    body runs instead, inside the lock ``check_lock`` holds.

    Args:
        method: The method to be decorated for change tracking.

    Returns:
        The wrapped method that includes change tracking functionality.

    """

    @wraps(method)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        """Track changes to the object under the tree lock.

        Args:
            self: The instance of the class.
            *args: Positional arguments to be passed to the method.
            **kwargs: Keyword arguments to be passed to the method.

        Returns:
            The result of the method execution.

        """
        with _TreeLockHold(self):
            return _run_tracked(self, method, args, kwargs)

    def unlocked(self: Any, *args: Any, **kwargs: Any) -> Any:
        return _run_tracked(self, method, args, kwargs)

    _UNLOCKED_BODIES[wrapper] = unlocked
    return cast("Callable[P, R]", wrapper)


MAX_OBSERVER_CHAIN = 100
"""Longest chain of changes in which each is made by an observer reacting to the last.

The change made by the outermost call is link 0. A change that would be link
``MAX_OBSERVER_CHAIN + 1`` is recorded, but no observer is called for it and the outermost
call raises ``RecursionError``.
"""

MAX_OBSERVER_REACTIONS = 10_000
"""Most changes, in one outermost call, made by observers reacting to other observers.

Only links 2 and beyond count, so one observer making any number of changes in reaction
to one event is not limited. This stops an observer that makes several changes per event
from growing the work exponentially until the chain limit is reached.
"""

_OVERFLOW_MESSAGE = (
    "observers keep changing the tree: a change made by an observer reacting to a change "
    "made by an observer exceeded the limit ({limit}); the change was recorded but no "
    "observer was called for it"
)


def _contains(failure: BaseException, target: BaseException) -> bool:
    """Return True if ``failure`` is ``target`` or an exception group holding it."""
    if failure is target:
        return True
    if isinstance(failure, BaseExceptionGroup):
        return any(_contains(inner, target) for inner in failure.exceptions)
    return False


def _same_value(old: Any, new: Any) -> bool:
    """Return True if replacing ``old`` with ``new`` changes nothing a log would show.

    The same object, or two objects of the same type whose ``==`` returns the bool
    ``True``. A different type (``1`` and ``1.0``), a non-bool result or an exception
    raised by ``==`` all count as a change.

    Args:
        old: The value held before.
        new: The value stored.

    """
    if old is new:
        return True
    if type(old) is not type(new):
        return False
    try:
        equal = old == new
    except Exception:
        return False
    return isinstance(equal, bool) and equal


def _location_text(location: Any) -> str:
    """Return ``str(location)``, or the ``safe_repr`` placeholder when ``str`` raises."""
    if type(location) is str:
        return location
    try:
        return str(location)
    except Exception:
        return safe_repr(location)


class _Delivery:
    """One change entry on its way to a node, its observers and its parents.

    ``receive`` re-homes and records the entry at the node, ``settle`` does that for
    every ancestor too, and ``run`` also calls the observers. Each step happens once.
    """

    __slots__ = ("depth", "entry", "forwards", "node", "received", "skip")

    def __init__(self, node: Any, entry: ChangeLogEntry, depth: int = 0, skip: Any = None) -> None:
        self.depth = depth
        # Ids of the nodes that record their own entry for this call and so get no view of
        # this one (a ``tracking_lock()`` of a subtree), or True to forward to no parent.
        self.skip = skip
        self.node = node
        self.entry: ChangeLogEntry | None = entry
        self.received = False
        self.forwards: list[_Delivery] | None = None

    def receive(self) -> bool:
        """Record the entry at the node; return False if the node dropped it."""
        if not self.received:
            self.received = True
            self.entry = self.node._tracking_receive_change(self.entry)
        return self.entry is not None

    def expand(self) -> "list[_Delivery]":
        """Return one delivery per live parent of the node, made on first use."""
        if self.forwards is None:
            entry = self.entry
            if entry is None or not self.node._tracking_parents:
                self.forwards = []
                return self.forwards
            skip = self.skip
            if skip is True:
                self.forwards = []
                return self.forwards
            self.forwards = [
                _Delivery(parent, entry, self.depth, skip)
                for _uuid, parent in self.node._tracking_parent_items()
                if skip is None or id(parent) not in skip
            ]
        return self.forwards

    def settle(self) -> None:
        """Record the entry at the node and at every ancestor, without notifying."""
        pending: list[_Delivery] = [self]
        while pending:
            delivery = pending.pop()
            if delivery.receive():
                pending.extend(reversed(delivery.expand()))

    def begin(self) -> bool:
        """Record the entry at the node if needed; return False if the node dropped it."""
        if self.received:
            return self.entry is not None
        return self.receive()

    def run(self) -> None:
        """Record the entry at the node if needed, then notify its observers and parents."""
        if self.begin():
            self.node._tracking_deliver_change(self)

    def drive(self) -> None:
        """Notify the node's observers, then each parent's delivery, with no recursion.

        Per node: the observers, then the parents in link order, each one in full; then
        the node's failures are noted and raised (see ``TrackBase._tracking_finish_delivery``).
        A failure a parent's delivery raises counts as one failure of the child.
        """
        observed = self.node._tracking_run_observers(self)
        stack: list[tuple[_Delivery, list[Exception], Iterator[_Delivery]]] = [
            (self, observed, iter(self.expand()))
        ]
        while stack:
            delivery, failures, forwards = stack[-1]
            for forward in forwards:
                try:
                    if not forward.begin():
                        continue
                    forward_failures = forward.node._tracking_run_observers(forward)
                    forward_parents = iter(forward.expand())
                except Exception as exc:
                    failures.append(exc)
                    continue
                stack.append((forward, forward_failures, forward_parents))
                break
            else:
                stack.pop()
                try:
                    delivery.node._tracking_finish_delivery(delivery, failures)
                except Exception as exc:
                    if not stack:
                        raise
                    stack[-1][1].append(exc)


class _ChangeScope:
    """Delivers the entries of one outermost call on a tree once its state is final.

    A scope opens on a per-thread stack when a tracked call starts and no open scope
    covers its node. A call on the same tree made while it is open (an observer, a
    ``tracking_convert_item`` hook, ``child.tracking_unlock()`` during linking) joins it: its
    data and history are written at once, its notifications queue in the order the
    changes happened. A call on another tree opens its own scope and delivers when it
    ends. The caller must hold the tree lock for the whole ``with`` block.
    """

    __slots__ = ("current", "node", "opened", "operation", "overflow", "queue", "reactions")

    def __init__(self, node: Any, operation: str | None = None) -> None:
        self.node = node
        self.operation = operation
        self.queue: deque[_Delivery] = deque()
        self.current: _Delivery | None = None
        self.opened = False
        self.reactions = 0
        self.overflow: RecursionError | None = None

    def covers(self, node: Any) -> bool:
        """Return True if a change on ``node`` is delivered by this scope."""
        return (
            node._tracking_tree_lock is self.node._tracking_tree_lock
            or (self.current is not None and self.current.node is node)
            or any(delivery.node is node for delivery in self.queue)
        )

    def __enter__(self) -> "_ChangeScope":
        if _calls.scopes:
            joined = _covering_scope(self.node)
            if joined is not None:
                return joined
        self.opened = True
        _calls.scopes.append(self)
        return self

    def add(self, node: Any, entry: ChangeLogEntry, settle: bool = True, skip: Any = None) -> None:
        """Record ``entry`` at ``node`` and queue its notification.

        Histories stay in the order the changes happened: before a new entry is
        recorded, the delivery in progress and the last queued one are settled, since
        every earlier one already is. The scope's own call passes ``settle=False`` so
        its entry reaches the ancestors only when it is delivered.

        Args:
            node: The node the entry belongs to.
            entry: The entry, already built.
            settle: Record the entry at the ancestors now.
            skip: Ids of the nodes that get no view of the entry, or True for no parent.

        """
        current = self.current
        depth = 0
        if current is not None:
            current.settle()
            depth = current.depth + 1
        if self.queue:
            self.queue[-1].settle()
        delivery = _Delivery(node, entry, depth, skip)
        if depth > 1:
            self.reactions += 1
        if depth > MAX_OBSERVER_CHAIN or self.reactions > MAX_OBSERVER_REACTIONS:
            # Keep every history complete, but call no observer for this entry.
            delivery.settle()
            limit = MAX_OBSERVER_CHAIN if depth > MAX_OBSERVER_CHAIN else MAX_OBSERVER_REACTIONS
            error = RecursionError(_OVERFLOW_MESSAGE.format(limit=limit))
            if self.overflow is None:
                self.overflow = error
            raise error
        if settle:
            delivery.settle()
        self.queue.append(delivery)

    def _drain(self) -> list[Exception]:
        """Deliver the queued entries in order, also those queued meanwhile.

        After a runaway chain (``overflow``) the rest are only recorded, no observer runs.
        """
        failures: list[Exception] = []
        while self.queue:
            self.current = delivery = self.queue.popleft()
            if self.overflow is not None:
                # No more observers after a runaway: only keep every history complete.
                delivery.settle()
                self.current = None
                continue
            try:
                if delivery.node._tracking_tree_lock is self.node._tracking_tree_lock:
                    delivery.run()
                else:
                    with _TreeLockHold(delivery.node):
                        delivery.run()
            except Exception as exc:
                failures.append(exc)
            self.current = None
        return failures

    def __exit__(self, kind: Any, exc: BaseException | None, _tb: Any) -> None:
        if not self.opened:
            return
        failures: list[Exception] = []
        try:
            if exc is None or isinstance(exc, Exception):
                failures = self._drain()
        finally:
            _calls.scopes.remove(self)
        overflow = self.overflow
        if overflow is not None and not any(_contains(f, overflow) for f in failures):
            failures.append(overflow)
        if not failures:
            return
        if exc is not None:
            for failure in failures:
                exc.add_note(f"an observer of an earlier change also raised {failure!r}")
            return
        if len(failures) == 1 and self.operation is None:
            raise failures[0]
        flat: list[Exception] = []
        for failure in failures:
            if isinstance(failure, ExceptionGroup):
                flat.extend(e for e in failure.exceptions if isinstance(e, Exception))
            else:
                flat.append(failure)
        if len(flat) == 1:
            raise flat[0]
        raise ExceptionGroup(
            f"{len(flat)} observers raised during {self.operation or 'one call'}", flat
        )


def _covering_scope(node: Any) -> "_ChangeScope | None":
    """Return the innermost open scope of this thread that delivers ``node``'s changes."""
    scopes = _calls.scopes
    if scopes:
        for scope in reversed(scopes):
            if scope.covers(node):
                return scope
    return None


def _run_tracked(self: Any, method: Callable[..., Any], args: Any, kwargs: Any) -> Any:
    """Run ``method`` and record its change; the caller must hold the tree lock.

    The body fills its call-local context (see ``_call_context``) with the change it
    made. Here the entry is built, recorded and delivered: no ``action`` means nothing
    changed, and a body that replaced values one for one lists the pairs under
    ``_replaces``; when every pair is ``_same_value`` nothing is recorded either.
    Observers run once the call's own state is final, in the order the changes
    happened. A body that raises has the child links and counts it made undone, and
    its exception wins over observer failures.
    """
    own = _ChangeScope(self)
    with own as scope:
        snapshots = self._tracking_capture_snapshots and self._tracking_is_trackable(self) in [
            "TrackedDict",
            "TrackedList",
        ]
        data_pre_change = Rendered(safe_repr(self)) if snapshots else None

        # This call's own context: the body fills it, nothing else can reach it.
        ctx: TrackingContext = {}
        journal: list[tuple[Any, Any, Any]] = []

        stack = _calls.stack
        stack.append((self, ctx, journal))
        try:
            result = method(self, *args, **kwargs)
        except BaseException:
            stack.pop()
            self._tracking_undo_journal(journal)
            raise
        stack.pop()

        replaces: list[tuple[Any, Any]] | None = ctx.pop("_replaces", None)
        unchanged = replaces is not None
        if replaces is not None:
            for old, new in replaces:
                if not _same_value(old, new):
                    unchanged = False
                    break
        if "action" in ctx and not unchanged:
            if snapshots:
                ctx["data_pre_change"] = data_pre_change
                ctx["data_post_change"] = Rendered(safe_repr(self))
            ctx.setdefault("method", method.__name__)
            if ctx["method"] is None:
                del ctx["method"]
            scope.add(self, self._tracking_build_change(**ctx), settle=scope is not own)

    return result


class _BuiltinMethodRef:
    """Weak reference to a builtin bound method, held as its owner plus method name.

    A builtin bound method such as ``items.append`` is a temporary created by the
    attribute access, so ``weakref.ref`` on it dies at once. The owner is held weakly
    and the method is looked up by name at call time. Rebinding ``owner.<name>`` after
    registration (an instance attribute shadowing a C method on a builtin subclass)
    changes what a call resolves to; that is accepted.
    """

    def __init__(self, method: Any) -> None:
        """Hold ``method`` by a weak reference to its owner and its name.

        Raises:
            TypeError: If the owner cannot be weakly referenced, or the name does not
                resolve back to ``method``.
        """
        owner = method.__self__
        self._owner: weakref.ref[Any] = weakref.ref(owner)
        self._name: str = method.__name__
        if getattr(owner, self._name, None) != method:
            raise TypeError(f"{self._name!r} does not resolve back to the method")

    def __call__(self) -> Callable[..., Any] | None:
        """Return the bound method, or None once its owner has been collected."""
        owner = self._owner()
        if owner is None:
            return None
        method: Callable[..., Any] = getattr(owner, self._name)
        return method


def _observer_key(observer: Callable[..., Any]) -> tuple[Any, ...]:
    """Return a hashable bucket key such that equal observers share a key.

    Bound methods compare equal when they have the same ``__self__`` (by identity) and
    an equal ``__func__``, yet each attribute access builds a new object, so they are
    keyed by the owner's ``id``. Other hashable callables are keyed by their hash;
    unhashable ones share one bucket and are compared with ``==``. Different observers
    may share a key, so a lookup still compares the bucket's entries with ``matches``.
    """
    owner = getattr(observer, "__self__", None)
    if owner is not None:
        return ("owner", id(owner))
    try:
        return ("hash", hash(observer))
    except TypeError:
        return ("unhashable",)


class _ObserverRef:
    """Holds an observer weakly (or strongly) and resolves it on demand."""

    def __init__(
        self, observer: Callable[..., Any], weak: bool = False, priority: int = 50
    ) -> None:
        self.key: tuple[Any, ...] = _observer_key(observer)
        self.priority: int = priority
        self._strong: Callable[..., Any] | None = None
        # Equivalent mutants (#180): _weak is read only when _strong is None, and every path sets
        # one of them.
        # pragma: no mutate start
        self._weak: weakref.ref[Any] | weakref.WeakMethod[Any] | _BuiltinMethodRef | None = None
        # pragma: no mutate end
        if not weak:
            self._strong = observer
            return
        try:
            if hasattr(observer, "__self__") and hasattr(observer, "__func__"):
                self._weak = weakref.WeakMethod(observer)
            elif isinstance(observer, (types.BuiltinMethodType, types.MethodWrapperType)):
                self._weak = _BuiltinMethodRef(observer)
            else:
                self._weak = weakref.ref(observer)
        except TypeError:
            # Not weakly referenceable (some callables, or an owner that is not): hold strongly.
            self._strong = observer

    def get(self) -> Callable[..., Any] | None:
        """Return the observer, or None if it has been garbage collected."""
        if self._strong is not None:
            return self._strong
        return self._weak() if self._weak is not None else None

    def alive(self) -> bool:
        """Return True while the observer can still be called."""
        return self.get() is not None

    def matches(self, observer: Callable[..., Any]) -> bool:
        """Return True if the referenced observer equals the given one."""
        current = self.get()
        return current is not None and current == observer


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


# The package's own directory: a warning raised at class creation skips every frame in it, so it
# points at the user's ``class`` statement however many ``__init_subclass__`` levels ran.
_PACKAGE_DIR = str(Path(__file__).resolve().parent.parent)

# Removal of every deprecated name below is not allowed before this release.
_REMOVAL_RELEASE = "0.4.0"

# Functions that only forward a deprecated name to its replacement. A value read through
# one is never user data, so ``TrackedAttr`` treats the name as unset.
_ALIAS_FUNCTIONS: set[Any] = set()


def _deprecated_alias(func: Callable[..., Any]) -> Callable[..., Any]:
    """Register ``func`` as a deprecated forwarding method and return it."""
    _ALIAS_FUNCTIONS.add(func)
    return func


def _is_deprecated_alias(value: Any) -> bool:
    """Return True if ``value`` is a deprecated forwarding method, bound or not.

    Only a function is looked up, so a user value is never hashed or compared.
    """
    if isinstance(value, types.MethodType):
        value = value.__func__
    return isinstance(value, types.FunctionType) and value in _ALIAS_FUNCTIONS


# Deprecated method names of ``TrackBase`` and their replacements.
_RENAMED_METHODS: dict[str, str] = {
    "lock": "tracking_lock",
    "unlock": "tracking_unlock",
    "last_change": "tracking_last_change",
    "changes_since": "tracking_changes_since",
}

# Deprecated extension-point names and their public replacements.
_RENAMED_HOOKS: dict[str, str] = {
    "_tracking_convert_item": "tracking_convert_item",
    "_tracking_fields": "tracking_fields",
    "_tracking_record_init": "tracking_record_init",
}


def _adopt_from_mixin(cls: type, old: str, new: str) -> None:
    """Let ``cls`` use a hook that a plain mixin among its bases defines under the old name.

    A mixin that is not a tracked container has no class-creation step of its own, so its
    old name is bound here. The first class in the MRO that defines either name decides.

    Args:
        cls: The class that was just created; it defines neither name itself.
        old: The deprecated name.
        new: Its replacement.

    """
    for base in cls.__mro__[1:]:
        names = base.__dict__
        if new in names:
            return
        if old in names:
            _warn_old_hook(base, old, new, "")
            # ``TrackedAttr`` collects the fields of every class in the MRO itself.
            if new != "tracking_fields":
                setattr(cls, new, names[old])
                setattr(cls, old, names[old])
            return


def _warn_old_hook(owner: type, old: str, new: str, extra: str) -> None:
    """Warn, at the user's ``class`` statement, that ``owner`` defines a hook's old name."""
    warnings.warn(
        f"{owner.__qualname__} defines {old!r}, which is deprecated and will not be "
        f"supported from {_REMOVAL_RELEASE}; define {new!r} instead.{extra}",
        DeprecationWarning,
        stacklevel=2,
        skip_file_prefixes=(_PACKAGE_DIR,),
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
    for old, new in _RENAMED_METHODS.items():
        value = own.get(old)
        if isinstance(value, types.FunctionType) and not _is_deprecated_alias(value):
            warnings.warn(
                f"{cls.__qualname__} overrides {old!r}, which is deprecated; the package "
                f"calls {new!r} and never {old!r}, so this override is not called by it. "
                f"Override {new!r} instead.",
                DeprecationWarning,
                stacklevel=2,
                skip_file_prefixes=(_PACKAGE_DIR,),
            )


class TrackBase:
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
            tracking_parent._tracking_add_child_tracked_item(tracking_location, self)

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

    @property
    def _tracking_tree_lock(self) -> Any:
        """The root lock group of this container's tree (merges leave the old one stale).

        Points the container at the root, so groups merged away can be freed.

        Raises:
            AttributeError: Before the runtime state exists.

        """
        group = self._tracking_group
        if group.parent is None:
            return group
        root = group.root()
        self.__dict__["_tracking_group"] = root
        return root

    @_tracking_tree_lock.setter
    def _tracking_tree_lock(self, lock: threading.RLock) -> None:
        """Replace the lock of this container's root group (tests install their own)."""
        self._tracking_group.root().lock = lock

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

    # Equivalent mutants (#180): Default unused: every call site in src/ passes location.
    def _tracking_convert_value(self, value: Any, location: Any = "") -> Any:  # pragma: no mutate
        """Convert a value to a trackable type if automatic conversion is enabled.

        This method checks if automatic conversion is enabled for the instance and,
        if so, converts the provided value into a trackable type. It ensures that
        the value is appropriately formatted for tracking purposes, allowing for
        consistent monitoring of changes.

        Args:
            value: The value to be converted to a trackable type.
            location: An optional string indicating the location of the value.

        Returns:
            The converted trackable value, or the original value if no conversion
                is performed.

        """
        if hasattr(self, "_tracking_auto_convert") and self._tracking_auto_convert:
            value = self._tracking_convert_to_trackable(
                value,
                tracking_auto_convert=self._tracking_auto_convert,
                tracking_parent=self,
                tracking_location=location,
            )
        return value

    # Equivalent mutants (#180): Default unused: every call site in src/ passes location.
    def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # pragma: no mutate
        """Convert a value being stored in this container (public override hook).

        ``TrackedList`` and ``TrackedDict`` call this for every value they store:
        construction, ``append``, ``insert``, ``extend``, ``+=``, ``__setitem__``
        (including slices), ``update``, ``|=`` and ``setdefault`` (missing key only).
        It runs whatever ``tracking_auto_convert`` is set to. The default delegates
        to ``_tracking_convert_value``.

        A subclass may return a wrapped value or raise (for example ``TypeError``) to
        reject it; a rejected insert leaves the container unchanged. Construction
        calls the hook inside ``TrackBase.__init__``, so a subclass must set any state
        the hook needs before calling ``super().__init__()``.

        Every value gets one hook call, in depth-first order. The child that the default
        conversion returns to an override is complete, with its own values converted. A
        class that does not override the hook fills its children after they are stored
        instead, so nested input of any depth converts without recursion.

        Args:
            value: The value being stored.
            location: The index or key the value is stored at.

        Returns:
            The value to store.

        """
        return self._tracking_convert_value(value, location)

    # The old name of the hook: the same function, not a forwarder, so ``super()`` in a
    # subclass that still overrides ``_tracking_convert_item`` reaches the default, never itself.
    _tracking_convert_item = tracking_convert_item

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
            journal.append((value, entry["count"], None))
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
        """Fix a still-held child's location after one occurrence left; the base does nothing.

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

        A count record gives back one occurrence. A link record unlinks the child once
        no occurrence is left and restores the lock state it had before the link. A
        child that was already linked before the call stays linked.

        Args:
            journal: The call's records, oldest first.

        """
        children = self._tracking_child_tracked_items
        restore: list[tuple[Any, bool]] = []
        for child, previous, was_locked in reversed(journal):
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
            elif entry["count"] <= 0:
                self._tracking_remove_child_tracked_item(child, scan=False)
                restore.append((child, was_locked))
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
        stack: list[TrackBase] = [self]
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
        trackable_item._tracking_parents[self._tracking_uuid] = trackable_item._tracking_parent_ref(
            self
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

    def _tracking_acquire_for_link(self, child: "TrackBase", final: bool = False) -> list[Any]:
        """Hold the locks needed to link ``child`` here and merge their trees into one.

        A group this thread already holds is taken first, so the lock the caller is
        inside of stays valid. A thread that holds both merges them without taking
        either again, so an observer of one tree can store one of its nodes into another.

        This thread never waits for a second tree lock while it holds one. With a lock
        held, or inside a tracked call, the other group is only tried: when it is busy
        nothing is taken and ``_MUST_WAIT`` is returned, and the caller defers the link. A
        thread that holds nothing, or ``final``, waits for the two groups in ``id`` order
        of their locks.

        Args:
            child: The container to link.
            final: Wait even while holding a lock (settling a deferred link).

        Returns:
            The groups to release, in acquire order, or ``_MUST_WAIT`` (an empty list that
            is never changed) when the link must wait.

        """
        while True:
            parent_group = self._tracking_tree_lock
            child_group = child._tracking_tree_lock
            if parent_group is child_group:
                return [_acquire_node_lock(self)]
            parent_owned = _lock_owned(parent_group)
            child_owned = _lock_owned(child_group)
            if parent_owned and child_owned:
                parent_group.merge(child_group)
                return []
            if parent_owned:
                order = [parent_group, child_group]
            elif child_owned:
                order = [child_group, parent_group]
            else:
                order = sorted((parent_group, child_group), key=lambda group: id(group.lock))
            if final or not (parent_owned or child_owned or _calls.stack or _calls.scopes):
                _acquire_in_order(order)
            else:
                taken: list[_LockGroup] = []
                for group in order:
                    if _lock_owned(group):
                        group.acquire()
                    elif not group.acquire(False):
                        for done in reversed(taken):
                            done.release()
                        return _MUST_WAIT
                    taken.append(group)
            if parent_group.parent is None and child_group.parent is None:
                parent_group.merge(child_group)
                return order
            for group in reversed(order):
                group.release()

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
        return any(parent._tracking_locks_child(self) for parent in self._tracking_live_parents())

    def _tracking_premerge(
        self, args: tuple[Any, ...], kwargs: dict[str, Any], pairs: bool = False
    ) -> None:
        """Merge the tree locks of already-tracked values in a call's arguments into this one.

        Looks at the arguments, the values of a mapping, the elements of a list or
        tuple, the items of a ``(key, value)`` pair (``pairs``) and, with
        ``tracking_auto_convert`` on, inside plain dicts and lists. It never iterates
        anything else: ``materialises_iterables`` has already turned iterators, sets,
        deques, views and mapping-like objects into lists and dicts. What is left to
        ``_tracking_acquire_for_link`` is a value made by a ``tracking_convert_item``
        hook, which it merges only if no wait is needed and otherwise defers. A merge
        for a value the hook later rejects is kept, which only costs parallelism.

        Args:
            args: The positional arguments of the mutator.
            kwargs: Its keyword arguments.
            pairs: A list or tuple argument holds ``(key, value)`` pairs, so each
                pair is scanned too.

        """
        lock = getattr(self, "_tracking_tree_lock", None)
        if lock is None:
            return
        foreign: list[TrackBase] = []
        seen: set[int] = set()
        for arg in args:
            if arg.__class__ not in _SCALAR_TYPES:
                self._tracking_scan_foreign(arg, True, lock, foreign, seen)
                if pairs and isinstance(arg, list | tuple):
                    for pair in arg:
                        if pair.__class__ not in _SCALAR_TYPES:
                            self._tracking_scan_foreign(pair, True, lock, foreign, seen)
        for arg in kwargs.values():
            if arg.__class__ not in _SCALAR_TYPES:
                self._tracking_scan_foreign(arg, True, lock, foreign, seen)
        if not foreign:
            return
        while True:
            groups = {
                id(group): group
                for group in [self._tracking_tree_lock, *(n._tracking_tree_lock for n in foreign)]
            }
            if len(groups) == 1 or any(_lock_owned(group) for group in groups.values()):
                return
            order = sorted(groups.values(), key=lambda group: id(group.lock))
            _acquire_in_order(order)
            try:
                if all(group.parent is None for group in order):
                    survivor = order[0]
                    for group in order[1:]:
                        survivor = survivor.merge(group)
                    return
            finally:
                for group in reversed(order):
                    group.release()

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
            parent._tracking_link_child(location, self)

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

    def _tracking_convert_all_values(self) -> None:
        """Convert all values of the instance to trackable types.

        This method iterates through all attributes of the instance and converts
        them to trackable types if automatic conversion is enabled. It ensures that
        all values are appropriately formatted for tracking purposes, allowing for
        consistent monitoring of changes. This method should be overridden in any
        subclass.

        Args:
            None

        Returns:
            None

        """
        raise NotImplementedError

    def tracking_add_observer(
        self, observer: Callable[[ChangeLogEntry], object], priority: int = 50, weak: bool = False
    ) -> None:
        """Add an observer to the list of observers for tracking changes.

        Observers are notified in the order of their priority, with lower priority
        values notified first.

        By default the observer is held by a strong reference. With ``weak=True`` it is
        held by ``weakref.WeakMethod`` (bound methods), by a weak reference to its owner
        plus the method name (bound methods of builtin types, such as ``items.append``),
        or by ``weakref.ref`` (other callables), so registering it does not keep it
        alive; once collected it is dropped silently during notification. A callable or
        builtin method owner that cannot be weakly referenced (for example a ``list``)
        falls back to a strong reference. A weakly registered temporary
        lambda with no other reference is dropped. Parents of a tracked object are not
        observers: they are held weakly in a separate table and notified after every
        observer registered here.

        Registering an observer that is already registered, at any priority, does not add
        a second entry: at a different priority the existing entry moves to the new
        priority (it is called once, there), and at the same priority nothing changes.
        Equal bound methods count as the same observer.

        An observer that raises does not stop later observers. After all have run, one
        failure is re-raised as is and several are raised as an ``ExceptionGroup``; the
        mutation and its change entry are already committed, so do not retry. Catch
        with ``except*`` when more than one observer may fail.

        Args:
            observer: The callable to be added as an observer.
            priority: The priority level of the observer.
            weak: Hold only a weak reference to the observer.

        Returns:
            None

        """
        with _TreeLockHold(self):
            if observer == self._tracking_notify_observers:
                return
            bucket = self._tracking_observer_index.setdefault(_observer_key(observer), [])
            for entry in list(bucket):
                if not entry.alive():
                    self._tracking_drop_observer_entry(entry)
                elif entry.matches(observer):
                    if entry.priority != priority:
                        self._tracking_observers[entry.priority].remove(entry)
                        entry.priority = priority
                        self._tracking_observers.setdefault(priority, []).append(entry)
                    return
            new_entry = _ObserverRef(observer, weak=weak, priority=priority)
            self._tracking_observers.setdefault(priority, []).append(new_entry)
            self._tracking_observer_index.setdefault(new_entry.key, []).append(new_entry)

    def _tracking_drop_observer_entry(self, entry: _ObserverRef) -> None:
        """Remove ``entry`` from the priority table and the lookup index."""
        entries = self._tracking_observers.get(entry.priority)
        if entries is not None and entry in entries:
            entries.remove(entry)
        bucket = self._tracking_observer_index.get(entry.key)
        if bucket is not None:
            if entry in bucket:
                bucket.remove(entry)
            if not bucket:
                del self._tracking_observer_index[entry.key]

    def tracking_remove_observer(self, observer: Callable[[ChangeLogEntry], object]) -> None:
        """Remove an observer from the list of observers for tracking changes.

        Observers are matched by equality, so a bound method removes the entry
        registered from an equal bound method. Dead weak references are pruned too.

        Args:
            observer: The callable to be removed from the list of observers.

        Returns:
            None

        """
        with _TreeLockHold(self):
            for priority, entries in self._tracking_observers.items():
                self._tracking_observers[priority] = [
                    entry for entry in entries if entry.alive() and not entry.matches(observer)
                ]
            index: dict[tuple[Any, ...], list[_ObserverRef]] = {}
            for entries in self._tracking_observers.values():
                for entry in entries:
                    index.setdefault(entry.key, []).append(entry)
            self._tracking_observer_index = index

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

    def _tracking_notify_observers(self, change_log_entry: ChangeLogEntry) -> None:
        """Re-home, record and notify observers of a change entry, and pass it to the parents.

        Runs a ``_Delivery`` of the entry to this node, now. A call that is changing the
        tree delivers through its ``_ChangeScope`` instead, so observers run after the
        call's own state is final.

        Args:
            change_log_entry: The change log entry that records changes to an object.

        Raises:
            Exception: The single exception an observer raised.
            ExceptionGroup: Every exception raised, when more than one observer failed.

        """
        _Delivery(self, change_log_entry).run()

    def _tracking_receive_change(self, change_log_entry: ChangeLogEntry) -> ChangeLogEntry | None:
        """Re-home and record a change entry at this node; run no observer.

        An entry that came from a linked child is first replaced by a view of it under this
        object: the child's location is added to the tree, prefixed to
        ``extra["location"]`` and put in front of ``path``; the entry itself is shared, not
        copied. An entry from a source that is neither
        this object nor a current child is dropped: nothing is recorded. The (possibly re-homed)
        entry is then recorded here, which is a no-op for an entry this object created itself.

        Args:
            change_log_entry: The entry this node was given.

        Returns:
            The entry as recorded here, or None if it was dropped.

        """
        if change_log_entry.tracked_item_uuid != self._tracking_uuid:
            child = self._tracking_child_tracked_items.get(change_log_entry.tracked_item_uuid)
            if child is None:
                # The source is no longer a child of this object, for example an observer
                # unlinked it first: record nothing.
                return None
            change_log_entry = change_log_entry._view(
                self._tracking_uuid,
                self._tracking_child_location(child),
                child["item"]._tracking_delimiter,
                self._tracking_site,
            )

        self._tracking_record_change(change_log_entry)
        return change_log_entry

    def _tracking_deliver_change(self, delivery: _Delivery) -> None:
        """Call this node's observers with a recorded entry, then its parents'.

        Every live observer runs, in priority order, even when an earlier one raises.
        Only ``Exception`` is collected; a ``BaseException`` such as ``KeyboardInterrupt``
        propagates at once. Parents come after every user observer, in link order. After
        the loop, a single failure is re-raised as the original exception object and
        several are raised together as an ``ExceptionGroup`` in run order. Each failure
        gets a note naming the change entry and saying the mutation and entry were
        already committed. The parents' deliveries are driven without recursion, so the
        depth of the tree does not matter.

        Args:
            delivery: The delivery whose entry ``_tracking_receive_change`` recorded.

        Raises:
            Exception: The single exception an observer raised.
            ExceptionGroup: Every exception raised, when more than one observer failed.

        """
        if delivery.entry is None:
            return
        delivery.drive()

    def _tracking_run_observers(self, delivery: _Delivery) -> list[Exception]:
        """Call this node's observers with the delivery's entry; return what they raised.

        Args:
            delivery: The delivery whose entry ``_tracking_receive_change`` recorded.

        Returns:
            The ``Exception`` objects the observers raised, in run order.

        """
        failures: list[Exception] = []
        change_log_entry = delivery.entry
        observers = self._tracking_observers
        for priority in sorted(observers) if observers else ():
            for entry in list(observers[priority]):
                observer = entry.get()
                if observer is None:
                    self._tracking_drop_observer_entry(entry)
                    continue
                try:
                    observer(change_log_entry)
                except Exception as exc:
                    failures.append(exc)
        return failures

    def _tracking_finish_delivery(self, delivery: _Delivery, failures: list[Exception]) -> None:
        """Note every failure of a delivery and raise it: one as is, several as a group.

        Args:
            delivery: The delivery whose observers and parents have all run.
            failures: What the observers and the parents' deliveries raised.

        Raises:
            Exception: The single failure.
            ExceptionGroup: Every failure, when there is more than one.

        """
        change_log_entry = delivery.entry
        if not failures:
            return
        if change_log_entry is None:  # pragma: no cover  # a driven delivery has its entry
            raise failures[0]
        note = (
            f"raised by an observer of change entry {change_log_entry.uuid} "
            f"(action={change_log_entry.action}); the mutation and the "
            "entry were already committed, so do not retry"
        )
        for failure in failures:
            failure.add_note(note)
        if len(failures) == 1:
            raise failures[0]
        raise ExceptionGroup(
            f"{len(failures)} observers raised for change entry {change_log_entry.uuid}",
            failures,
        )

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
        which uses ``tracking_lock``; override that instead.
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

    def _tracking_convert_to_trackable(
        self,
        obj: Any,
        # Equivalent mutants (#180): Default unused: the only caller passes every argument.
        tracking_auto_convert: bool = False,  # pragma: no mutate
        tracking_parent: "TrackBase | None" = None,
        # Equivalent mutants (#180): Default unused: the only caller passes every argument.
        tracking_location: str | None = "",  # pragma: no mutate
    ) -> Any:
        """Convert an object to a trackable type if necessary.

        This method converts an object whose exact type is ``dict`` or ``list`` to a
        `TrackedDict` or `TrackedList` respectively. Subclass instances
        (``defaultdict``, ``OrderedDict``, ``Counter``, user subclasses) and already
        tracked containers are returned unchanged; override ``tracking_convert_item``
        to convert your own types. It ensures that the object is appropriately formatted
        for tracking purposes, allowing for consistent monitoring of changes.

        Args:
            obj: The object to be converted to a trackable type.
            tracking_auto_convert: Flag indicating whether to automatically convert
            values.
            tracking_parent: An optional parent instance for establishing a hierarchy.
            tracking_location: The location of the tracked attribute.

        Returns:
            The converted trackable object, or the original object if no conversion
            is performed.

        """
        kind = type(obj)
        if kind is not dict and kind is not list:
            return obj
        state = _calls
        populator = state.populator
        shell: int | None = None
        if populator is not None:
            if id(obj) in populator.path:
                raise RecursionError(
                    f"cannot convert a {kind.__name__} that refers to itself: "
                    "the input contains itself, directly or through other containers"
                )
            if (
                tracking_parent is not None
                and populator.current is tracking_parent
                # A hook may read or change the child it gets, so it must be complete.
                and not tracking_parent._tracking_overrides_conversion
                and len(state.stack) == populator.stack_len
            ):
                shell = id(obj)
        from .trackeddict import TrackedDict
        from .trackedlist import TrackedList

        container = TrackedDict if kind is dict else TrackedList
        state.shell = shell
        try:
            return container(
                obj,
                tracking_auto_convert=tracking_auto_convert or False,
                tracking_parent=tracking_parent,
                tracking_location=tracking_location,
            )
        finally:
            state.shell = None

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

    def _tracking_convert_to_untrackable(self, obj: Any) -> Any:
        """Convert a trackable object to its untrackable form.

        This method checks if the provided object is a trackable type, such as
        `TrackedDict` or `TrackedList`, and converts it to its untrackable form.
        It recursively processes the object's elements, ensuring that all nested
        trackable items are also converted to their untrackable forms.

        Args:
            obj: The trackable object to be converted to an untrackable form.

        Returns:
            The untrackable form of the object, or the original object if it is not
            trackable.

        """
        kind = self._tracking_is_trackable(obj)
        if kind != "TrackedDict" and kind != "TrackedList":
            return obj
        result: Any = {} if kind == "TrackedDict" else []
        # Each frame: the container being read, its values, and the plain one being built.
        frames: list[tuple[Any, Iterator[tuple[Any, Any]], Any]] = [
            (obj, self._tracking_untrack_pairs(obj, kind), result)
        ]
        active = {id(obj)}
        while frames:
            source, pairs, target = frames[-1]
            for key, value in pairs:
                child_kind = self._tracking_is_trackable(value)
                if child_kind == "TrackedDict" or child_kind == "TrackedList":
                    if id(value) in active:
                        raise RecursionError(
                            "cannot convert a container that refers to itself to plain values"
                        )
                    plain: Any = {} if child_kind == "TrackedDict" else []
                    frames.append((value, self._tracking_untrack_pairs(value, child_kind), plain))
                    active.add(id(value))
                    value = plain
                    self._tracking_untrack_put(target, key, value)
                    break
                self._tracking_untrack_put(target, key, value)
            else:
                frames.pop()
                active.discard(id(source))
        return result

    @staticmethod
    def _tracking_untrack_pairs(obj: Any, kind: str) -> Iterator[tuple[Any, Any]]:
        """Yield ``(key, value)`` for a tracked dict, ``(None, item)`` for a tracked list."""
        if kind == "TrackedDict":
            for key in obj:
                yield key, obj[key]
        else:
            for item in obj:
                yield None, item

    @staticmethod
    def _tracking_untrack_put(target: Any, key: Any, value: Any) -> None:
        """Store a converted value in the plain dict (at ``key``) or list (appended)."""
        if isinstance(target, dict):
            target[key] = value
        else:
            target.append(value)
