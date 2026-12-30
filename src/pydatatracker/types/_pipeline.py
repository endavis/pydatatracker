# Project: pydatatracker
# Filename: pydatatracker/types/_pipeline.py
#
# File Description: The call pipeline and the delivery of change entries.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""The tracked-call pipeline: ``_run_tracked``, ``_ChangeScope`` and ``_Delivery``.

``MAX_OBSERVER_CHAIN`` and ``MAX_OBSERVER_REACTIONS`` are read here, so they are set here.
"""

# Standard Library
from collections import deque
from collections.abc import Callable, Iterator
from functools import wraps
from typing import Any, cast

# 3rd Party
# Project
from ..utils.changelog import ChangeLogEntry, Rendered
from ..utils.safe_repr import safe_repr
from ._locks import _UNLOCKED_BODIES, _TreeLockHold
from ._state import TrackingContext, _calls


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
        # Lock groups only merge, so a node queued here can never belong to another tree.
        return bool(node._tracking_tree_lock is self.node._tracking_tree_lock)

    def __enter__(self) -> "_ChangeScope":
        if _calls.scopes:
            joined = _covering_scope(self.node)
            if joined is not None:
                return joined
        self.opened = True
        _calls.scopes.append(self)
        return self

    def add(self, node: Any, entry: ChangeLogEntry, *, settle: bool, skip: Any = None) -> None:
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
    scopes = _calls.scopes
    scope = _covering_scope(self) if scopes else None
    own = scope is None
    if scope is None:
        scope = _ChangeScope(self)
        scope.opened = True
        scopes.append(scope)
    try:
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
            entry = self._tracking_build_entry(ctx)
            # The same condition as in ``_record_in_scope``: keep the two in step.
            if (
                own
                and not scope.queue
                and scope.overflow is None
                and not self._tracking_observers
                and not self._tracking_parents
                and self._tracking_plain_delivery
            ):
                # Nobody to notify: what delivery would do is record the entry here.
                self._tracking_record_change(entry)
            else:
                scope.add(self, entry, settle=not own)
    except BaseException as exc:
        if own:
            scope.__exit__(type(exc), exc, None)
        raise
    if own:
        if scope.queue or scope.overflow is not None:
            scope.__exit__(None, None, None)
        else:
            scopes.remove(scope)
    return result


def _record_in_scope(node: Any, kwargs: dict[str, Any], skip: Any) -> None:
    """Build the entry of ``tracking_create_change`` and deliver it; the caller holds the lock.

    A scope is opened before the entry is built, because rendering a value or finding the actor
    can run user code, and a change that code makes must join it. The flat conditions are tested
    after the build, so an observer or a parent added meanwhile is seen. Without a queue, an
    overflow, an observer or a parent, delivery would only record the entry on ``node``, so that
    is done at once. The same condition is in ``_run_tracked``: keep the two in step.
    """
    scopes = _calls.scopes
    scope = _covering_scope(node) if scopes else None
    own = scope is None
    if scope is None:
        scope = _ChangeScope(node)
        scope.opened = True
        scopes.append(scope)
    try:
        entry = node._tracking_build_change(**kwargs)
        if (
            own
            and not scope.queue
            and scope.overflow is None
            and not node._tracking_observers
            and not node._tracking_parents
            and node._tracking_plain_delivery
        ):
            node._tracking_record_change(entry)
        else:
            scope.add(node, entry, settle=not own, skip=skip)
    except BaseException as exc:
        if own:
            scope.__exit__(type(exc), exc, None)
        raise
    if own:
        if scope.queue or scope.overflow is not None:
            scope.__exit__(None, None, None)
        else:
            scopes.remove(scope)
