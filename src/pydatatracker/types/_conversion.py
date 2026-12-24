# Project: pydatatracker
# Filename: pydatatracker/types/_conversion.py
#
# File Description: Conversion of stored values and the populator.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Conversion of values to and from tracked containers, and the populator that fills them."""

# Standard Library
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

# 3rd Party
# Project
from ._members import _Members
from ._state import _calls

if TYPE_CHECKING:
    from ._trackbase import TrackBase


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


class _ConversionMixin(_Members):
    """Conversion of stored values of ``TrackBase``."""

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
                tracking_parent=self,  # type: ignore[arg-type]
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
