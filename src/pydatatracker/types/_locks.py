# Project: pydatatracker
# Filename: pydatatracker/types/_locks.py
#
# File Description: Lock groups, the tree-lock hold, deferred links and the lock decorators.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""The lock protocol: merge-only lock groups, the tree-lock hold, deferred links and decorators.

``_deferred_total`` is rebound here and read on the hot path of ``check_lock`` and
``_TreeLockHold.__exit__``, and ``_acquire_node_lock`` and ``_acquire_in_order`` are looked up
by the code in this module only, so each has one home: this module.
"""

# Standard Library
import threading
from collections.abc import Callable
from functools import wraps
from typing import TYPE_CHECKING, Any, Protocol, cast, overload

# 3rd Party
# Project
from ._members import _Members
from ._state import _SCALAR_TYPES, _calls

if TYPE_CHECKING:
    from ._trackbase import TrackBase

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
            if kwargs:
                self._tracking_premerge(args, kwargs, pairs=pairs)
            else:
                for arg in args:
                    if arg.__class__ not in _SCALAR_TYPES:
                        self._tracking_premerge(args, kwargs, pairs=pairs)
                        break
            return func(self, *args, **kwargs)

        return wrapper

    return decorator if method is None else decorator(method)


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


class _LinkLockMixin(_Members):
    """Lock acquisition for linking trees; merges the lock groups of the trees it joins."""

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

    def _tracking_acquire_for_link(self, child: "TrackBase") -> list[Any]:
        """Hold the locks needed to link ``child`` here and merge their trees into one.

        A group this thread already holds is taken first, so the lock the caller is
        inside of stays valid. A thread that holds both merges them without taking
        either again, so an observer of one tree can store one of its nodes into another.

        This thread never waits for a second tree lock while it holds one. With a lock
        held, or inside a tracked call, the other group is only tried: when it is busy
        nothing is taken and ``_MUST_WAIT`` is returned, and the caller defers the link. A
        thread that holds nothing waits for the two groups in ``id`` order
        of their locks.

        Args:
            child: The container to link.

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
            if not (parent_owned or child_owned or _calls.stack or _calls.scopes):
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
