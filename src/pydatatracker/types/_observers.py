# Project: pydatatracker
# Filename: pydatatracker/types/_observers.py
#
# File Description: Observer references and the observer methods of TrackBase.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Observer references and the methods that register, remove and notify observers."""

# Standard Library
import types
import weakref
from collections.abc import Callable
from typing import Any

# 3rd Party
# Project
from ..utils.changelog import ChangeLogEntry
from ._locks import _TreeLockHold
from ._members import _Members
from ._pipeline import _Delivery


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


class _ObserverMixin(_Members):
    """Observer registration and notification of ``TrackBase``."""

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
            # Equivalent mutants (#261): Never reached; the check is there for the type checker.
            raise failures[0]  # pragma: no mutate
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
