# Project: pydatatracker
# Filename: pydatatracker/utils/changelog.py
#
# File Description: Holds items for change tracking
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
r"""Change logging functionality for tracking modifications in data structures.

This module provides utilities for tracking and logging changes in data structures,
with a focus on maintaining detailed records of modifications, their origins, and
their relationships.

Key Components:
    - ChangeLogEntry: Core class for recording individual changes
    - Stack trace management for identifying change origins
    - Hierarchical change tracking with parent-child relationships
    - Detailed formatting utilities for change visualization

Features:
    - Unique identifiers for each change entry
    - Timestamp tracking for change sequencing
    - Actor identification from call stack
    - Hierarchical change relationships
    - Detailed and summary change formatting
    - Stack trace filtering
    - Custom data formatting

Functions:
    add_to_ignore_in_stack: Add items to stack trace filter
    fix_header: Convert snake_case to Title Case for display

Classes:
    ChangeLogEntry: Main class for tracking individual changes

"""

# Standard Library
import ast
import datetime
import inspect
import os
import pprint
import threading
from collections.abc import Iterable
from pathlib import Path
from random import getrandbits
from typing import Any, ClassVar

# 3rd Party
# Project
from .safe_repr import safe_repr

# Globals
_IGNORE_IN_STACK: list[str] = []
_STACK_LIMIT = 25
# The package directory, resolved once, so frames inside it are told apart from a caller's own
# file by path and not by a name match (works on Windows and for an installed package).
_PACKAGE_PREFIX = os.path.normcase(str(Path(__file__).resolve().parent.parent)) + os.sep
_PACKAGE_FRAME_CACHE: dict[str, bool] = {}
_SNAPSHOT_ATTEMPTS = 1000

#: Longest rendered value kept in an entry, in characters. A longer one is cut and ends in a
#: visible marker (see ``TRUNCATION_MARKER``). Assign a new limit (a positive int, or None for
#: no limit) before the changes are made; entries already built keep what they hold.
MAX_RENDERED_LENGTH: int | None = 100_000
#: What a cut value ends in; ``{n}`` is the number of characters dropped.
TRUNCATION_MARKER = "...<truncated {n} more characters>"


class Rendered(str):
    """Text that is already rendered with ``repr``; an entry keeps it as it is.

    Pass it as a data field (``value``, ``data_pre_change`` and so on) so the entry does not
    render the text a second time. The entry stores it as a plain ``str``.
    """

    __slots__ = ()


#: Entry fields that hold data. Each is stored as the ``repr`` of what was passed (a
#: ``Rendered`` text is kept as it is), so a string keeps its quotes and a value reads back with
#: ``ast.literal_eval``. Every other field is a name or a flag and keeps a string as it is.
DATA_FIELDS: frozenset[str] = frozenset(
    {
        "value",
        "old_value",
        "data_pre_change",
        "data_post_change",
        "init_data",
        "removed_items",
        "default",
        "return_value",
    }
)
_FORMAT_PIECE_WIDTH = 80


def _snapshot(history: Iterable[Any]) -> list[Any]:
    """Copy a change history that another thread may be appending to.

    Iterating a capped history (a ``deque``) while a writer appends can raise
    ``RuntimeError: deque mutated during iteration``. The copy is retried, taking no lock,
    so a reader never waits for a writer or its observers.
    """
    for _ in range(_SNAPSHOT_ATTEMPTS - 1):
        try:
            return list(history)
        except RuntimeError:
            continue
    return list(history)


_TIMESTAMP_LOCK = threading.Lock()
_last_timestamp = datetime.datetime.min.replace(tzinfo=datetime.UTC)
_ONE_MICROSECOND = datetime.timedelta(microseconds=1)
_MISSING = object()


def bound_text(text: str, limit: int | None = None) -> tuple[str, bool]:
    """Cut ``text`` to the rendered-value limit and mark the cut.

    Args:
        text: The rendered text.
        limit: The limit in characters; ``MAX_RENDERED_LENGTH`` when omitted.

    Returns:
        The text and whether it was cut. A cut text is the first ``limit`` characters followed
        by ``TRUNCATION_MARKER``, so the result is at most ``limit`` plus the marker long.

    """
    if limit is None:
        limit = MAX_RENDERED_LENGTH
    if limit is None or len(text) <= limit:
        return text, False
    return text[:limit] + TRUNCATION_MARKER.format(n=len(text) - limit), True


def json_safe_key(key: Any) -> Any:
    """Return ``key`` in a form ``json.dumps`` always accepts, keeping its type visible.

    ``None``, ``bool``, ``int``, ``str`` and finite ``float`` pass through unchanged, so
    ``1``, ``1.0``, ``True`` and ``"1"`` stay four different values in the output. Any other
    key, and a subclass of those types, becomes ``{"type": <type name>, "repr": <bounded
    repr>}``; a ``repr`` that raises gives the placeholder of ``safe_repr``. So does an
    ``int`` with more digits than Python converts to text (``sys.get_int_max_str_digits``).

    Args:
        key: A key, index or name as held by a container.

    Returns:
        A JSON-serialisable value.

    """
    kind = type(key)
    if kind in (str, bool) or key is None:
        return key
    if kind is float and key - key == 0:  # finite: nan and inf give nan
        return key
    if kind is int:
        try:
            str(key)
        except ValueError:  # more digits than Python (and so ``json``) converts to text
            pass
        else:
            return key
    return {"type": kind.__name__, "repr": bound_text(safe_repr(key))[0]}


def _new_id() -> str:
    """Return an opaque 32-char lowercase hex identifier.

    Cheaper than ``uuid4().hex``; the value is random but not an RFC 4122 v4 UUID.
    """
    # Ids are opaque labels for dedup, equality and filenames, never secrets (#68).
    return f"{getrandbits(128):032x}"  # nosec B311  # opaque dedup id, not a secret


def _location_text(location: Any) -> str:
    """Return ``str(location)``, or the ``safe_repr`` placeholder when ``str`` raises."""
    try:
        return str(location)
    except Exception:
        return safe_repr(location)


def _next_timestamp() -> datetime.datetime:
    """Return a UTC timestamp strictly later than any previously returned one.

    The system clock can return the same value for consecutive calls (on Windows
    its resolution is coarse enough that a burst of changes shares one value), and
    change history is ordered and filtered by ``created_time``. Bumping a tied or
    earlier reading by one microsecond keeps the order of entries total.

    Returns:
        The current UTC time, or one microsecond past the previous timestamp if the
        clock has not advanced.
    """
    global _last_timestamp
    with _TIMESTAMP_LOCK:
        now = datetime.datetime.now(datetime.UTC)
        if now <= _last_timestamp:
            now = _last_timestamp + _ONE_MICROSECOND
        _last_timestamp = now
        return now


def _is_package_file(filename: str) -> bool:
    """Return True when ``filename`` is a source file of this package."""
    cached = _PACKAGE_FRAME_CACHE.get(filename)
    if cached is None:
        cached = os.path.normcase(os.path.realpath(filename)).startswith(_PACKAGE_PREFIX)
        _PACKAGE_FRAME_CACHE[filename] = cached
    return cached


def add_to_ignore_in_stack(tlist: list[str]) -> None:
    """Add entries to the list of items to ignore when processing stack traces.

    Extends the global _IGNORE_IN_STACK list with new entries that should be filtered
    out when choosing the actor of a change. Frames inside this package are always
    skipped, so only add frames of your own wrappers or helpers.

    Args:
        tlist: List of strings to add to the ignore list. Each string represents a
            pattern that will be excluded from stack trace analysis.
            Note: this is not a regex pattern, the string will be used as is

    """
    _IGNORE_IN_STACK.extend(tlist)


def fix_header(header_name: str) -> str:
    """Convert a header name from snake_case to Title Case format.

    Takes a string in snake_case format and converts it to Title Case by replacing
    underscores with spaces and capitalizing each word.

    Args:
        header_name: String to convert from snake_case to Title Case

    Returns:
        The formatted string in Title Case with spaces instead of underscores

    """
    return header_name.replace("_", " ").title()


class FrozenList(tuple[Any, ...]):
    """An immutable list: a ``tuple`` that also compares equal to a ``list`` of the same items.

    The ``stack`` and ``tree`` of an entry are one, so what a reader compared with a list before
    still compares, while nothing can append to or reassign them.
    """

    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        """Compare item by item with a ``tuple`` or a ``list``."""
        if isinstance(other, list):
            other = tuple(other)
        return tuple.__eq__(self, other) if isinstance(other, tuple) else NotImplemented

    def __ne__(self, other: object) -> bool:
        """Return the opposite of ``__eq__``."""
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    __hash__ = tuple.__hash__

    def __repr__(self) -> str:
        """Show the items as a list."""
        return repr(list(self))


def _read_only(self: Any, *_args: Any, **_kwargs: Any) -> Any:
    """Refuse a write to a read-only dict."""
    msg = f"{type(self).__name__} is read-only"
    raise TypeError(msg)


class ReadOnlyDict(dict[Any, Any]):
    """A ``dict`` that cannot be changed: every writing method raises ``TypeError``.

    The ``extra`` of an entry is one. It still is a ``dict``, so ``json.dumps(entry.extra)``,
    ``entry.extra == {...}`` and ``{**entry.extra}`` work; ``copy()`` returns a plain ``dict``
    that can be changed.
    """

    __slots__ = ()
    __setitem__ = __delitem__ = __ior__ = _read_only
    clear = pop = popitem = setdefault = update = _read_only

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle and copy as a ``ReadOnlyDict`` of the same items."""
        return (ReadOnlyDict, (dict(self),))


_put = object.__setattr__
_NO_STACK = FrozenList()
_NO_TREE = FrozenList()


def _tree_item(site: tuple[str, bool, str], uuid: str, location: Any) -> ReadOnlyDict:
    """Return the tree entry of one node: its type, uuid and, when given, its location."""
    kind, subscript, delimiter = site
    if location is None:
        return ReadOnlyDict({"type": kind, "uuid": uuid})
    formatted = f"[{safe_repr(location)}]" if subscript else f"{delimiter}{location}"
    return ReadOnlyDict({"type": kind, "uuid": uuid, "location": formatted})


def _rebuild_entry(fields: dict[str, Any]) -> "ChangeLogEntry":
    """Rebuild a standalone entry from ``ChangeLogEntry.__reduce__`` (pickle and copy)."""
    entry = ChangeLogEntry.__new__(ChangeLogEntry)
    for name, value in fields.items():
        _put(entry, name, value)
    _put(entry, "path", tuple(fields["path"]))
    _put(entry, "stack", FrozenList(fields["stack"]))
    _put(entry, "extra", ReadOnlyDict(fields["extra"]))
    _put(entry, "tree", FrozenList(ReadOnlyDict(item) for item in fields["tree"]))
    _put(entry, "_site", None)
    return entry


class ChangeLogEntry:
    """Represents an entry in the change log for tracking modifications.

    An entry records one change: when it happened, who made it, what it was and where. It is
    immutable: assigning to an attribute, its ``extra``, ``tree`` or ``stack`` raises, and
    ``to_dict()`` returns copies a caller can change.

    The container that makes a change creates the entry once. Each ancestor of that container
    records a light view of it: the same entry data with the ancestor's own ``uuid``,
    ``tracked_item_uuid``, ``path``, ``tree`` and ``location``. A view computes those from the
    entry below it when they are first read; what it computes is fixed by the change. Entries
    pickle and copy as standalone entries with the same content.

    """

    __slots__ = (
        "__weakref__",
        "_site",
        "actor",
        "created_time",
        "extra",
        "path",
        "stack",
        "tracked_item_uuid",
        "tree",
        "truncated",
        "uuid",
    )

    #: Width of the header column of ``format_detailed``; pass ``header_column_width`` to change it.
    header_column_width: ClassVar[int] = 17

    # An entry made by a container shows itself; a view (``_View``) shows the entry below it.
    _below: "ChangeLogEntry | None" = None
    _origin: "ChangeLogEntry | None" = None

    uuid: str
    tracked_item_uuid: str
    created_time: datetime.datetime
    actor: str
    stack: FrozenList
    extra: ReadOnlyDict
    path: tuple[Any, ...]
    tree: FrozenList
    #: True when a rendered value or the location text was cut at ``MAX_RENDERED_LENGTH``.
    truncated: bool

    def __init__(
        self,
        item_uuid: str,
        *,
        capture_stack: bool = True,
        **kwargs: Any,
    ) -> None:
        """Initialize a new ChangeLogEntry instance.

        Creates a new change log entry with a unique identifier and metadata. Sets up
        tracking information including timestamps, stack traces, and actor
        identification.

        Args:
            item_uuid: Identifier for the item being tracked
            capture_stack: Whether to record the caller's stack.
            **kwargs: Additional metadata to store about the change.
                Common keys include:
                    - path: A tuple of the real keys and indexes from the container that
                      records the entry down to the change; ``()`` is the container itself.
                      It is an attribute of the entry, not part of ``extra``.
                    - actor: Who made the change; the first frame outside this package
                      when not given. An attribute of the entry, not part of ``extra``.
                    - type: The class name of the container that recorded the change
                      (e.g., "TrackedDict"); the kind of change is ``action``
                    - value: The new value associated with the change
                    - location: Where in the data structure the change occurred
                    - action: The kind of change (e.g., "add", "update", "remove")
                    - method: The method name that caused the change

        """
        self._init(item_uuid, capture_stack, kwargs, None)

    @staticmethod
    def _create(
        item_uuid: str, capture_stack: bool, extra: dict[str, Any], site: Any
    ) -> "ChangeLogEntry":
        """Build the entry of a container's change; ``extra`` is used and changed in place."""
        entry = object.__new__(ChangeLogEntry)
        entry._init(item_uuid, capture_stack, extra, site)
        return entry

    def _init(
        self,
        item_uuid: str,
        capture_stack: bool,
        extra: dict[str, Any],
        site: Any,
    ) -> None:
        """Fill in this entry: compute every field first, then store; render and bound ``extra``.

        Capturing the actor and the stack calls ``get_stack`` and ``find_relevant_actor`` of
        this entry before anything is stored, so a subclass can override them. The entry never
        accepts an ordinary store, so it is immutable throughout.
        """
        path = extra.pop("path", ())
        actor = extra.pop("actor", None)
        if capture_stack and actor is None:
            stack = FrozenList(self.get_stack())
            actor = self.find_relevant_actor()
        else:
            stack = _NO_STACK
        truncated = False
        limit = MAX_RENDERED_LENGTH
        for item, content in extra.items():
            if (
                type(content) is str
                and item not in DATA_FIELDS
                and (limit is None or len(content) <= limit)
            ):
                continue
            if item in DATA_FIELDS:
                content = str(content) if isinstance(content, Rendered) else safe_repr(content)
            elif isinstance(content, str):
                if limit is None or len(content) <= limit:
                    continue
            elif item == "location":
                continue
            else:
                content = safe_repr(content)
            if limit is not None and len(content) > limit:
                content, _ = bound_text(content, limit)
                truncated = True
            extra[item] = content
        uuid = "%032x" % getrandbits(128)  # noqa: UP031  # nosec B311  # opaque dedup id
        created = _next_timestamp()
        read_only = ReadOnlyDict(extra)
        built_path = path if type(path) is tuple else tuple(path)
        if type(self) is ChangeLogEntry:
            _set_uuid(self, uuid)
            _set_tracked_item_uuid(self, item_uuid)
            _set_created_time(self, created)
            _set_actor(self, actor or "")
            _set_stack(self, stack)
            _set_extra(self, read_only)
            _set_path(self, built_path)
            _set_truncated(self, truncated)
            _set_site(self, site)
        else:
            _put(self, "uuid", uuid)
            _put(self, "tracked_item_uuid", item_uuid)
            _put(self, "created_time", created)
            _put(self, "actor", actor or "")
            _put(self, "stack", stack)
            _put(self, "extra", read_only)
            _put(self, "path", built_path)
            _put(self, "truncated", truncated)
            _put(self, "_site", site)

    def _view(self, item_uuid: str, location: Any, child_delimiter: str, site: Any) -> Any:
        """Return this entry as an ancestor sees it.

        The view shares this entry's data. Its own ``uuid``, ``tracked_item_uuid``, ``path``,
        ``tree`` and ``extra["location"]`` are computed from ``location`` (where this entry's
        container sits in the ancestor, as it is now), ``child_delimiter`` and ``site`` (the
        ancestor's type, subscript flag and delimiter) when first read.

        Args:
            item_uuid: The uuid of the ancestor.
            location: The key, index or name of this entry's container in the ancestor.
            child_delimiter: The delimiter of this entry's container.
            site: ``(type, subscript flag, delimiter)`` of the ancestor.

        Returns:
            A new entry.

        """
        view = _View.__new__(_View)
        _put(view, "uuid", f"{getrandbits(128):032x}")  # nosec B311  # opaque dedup id
        _put(view, "tracked_item_uuid", item_uuid)
        _put(view, "_below", self)
        _put(view, "_origin", self if self._origin is None else self._origin)
        _put(view, "_loc", location)
        _put(view, "_cdelim", child_delimiter)
        _put(view, "_site", site)
        return view

    def __setattr__(self, name: str, value: Any) -> None:
        """Refuse to change an entry."""
        msg = f"ChangeLogEntry is immutable: cannot set {name!r}"
        raise AttributeError(msg)

    def __delattr__(self, name: str) -> None:
        """Refuse to change an entry."""
        msg = f"ChangeLogEntry is immutable: cannot delete {name!r}"
        raise AttributeError(msg)

    def __getattr__(self, name: str) -> Any:
        """Compute a view's attribute on first read, then keep it.

        A view takes ``created_time``, ``actor``, ``stack`` and ``truncated`` from the entry
        it shows, and builds ``extra``, ``path`` and ``tree`` from the chain of views below it.
        What it builds is complete before it is stored, so a reader never sees a half-built
        value.
        """
        if name[0] == "_":
            raise AttributeError(name)
        if name == "tree":
            value: Any = self._compute_tree()
        elif self._origin is None:
            raise AttributeError(name)
        elif name == "extra":
            value = self._compute_extra()
        elif name == "path":
            value = self._compute_path()
        elif name in ("created_time", "actor", "stack", "truncated"):
            value = getattr(self._origin, name)
        else:
            raise AttributeError(name)
        _put(self, name, value)
        return value

    def _chain(self) -> list["ChangeLogEntry"]:
        """Return the views from this one down to, not including, the entry that is shown."""
        views: list[ChangeLogEntry] = []
        node = self
        while node._below is not None:
            views.append(node)
            node = node._below
        return views

    def _compute_path(self) -> tuple[Any, ...]:
        """Return the keys of the views, outermost first, then the path of the entry shown."""
        views = self._chain()
        return (*(view._loc for view in views), *self._origin.path)  # type: ignore[union-attr]

    def _compute_tree(self) -> FrozenList:
        """Return the tree: one item per view, outermost first, then the tree of the entry shown."""
        origin = self._origin
        if origin is None:  # an entry made by a container: its own place, or none
            site = self._site
            if site is None:
                return _NO_TREE
            return FrozenList(
                (_tree_item(site, self.tracked_item_uuid, self.extra.get("location")),)
            )
        items = [
            _tree_item(view._site, view.tracked_item_uuid, view._loc) for view in self._chain()
        ]
        return FrozenList((*items, *origin.tree))

    def _compute_extra(self) -> ReadOnlyDict:
        """Return the shown entry's extra with ``location`` prefixed by every view's location."""
        base = self._origin.extra  # type: ignore[union-attr]
        location: Any = base.get("location", _MISSING)
        for view in reversed(self._chain()):
            where = view._loc
            text = where if type(where) is str else _location_text(where)
            if location is _MISSING:
                location = text
            else:
                below = location if type(location) is str else _location_text(location)
                location = f"{text}{view._cdelim}{below}"
        merged = dict(base)
        merged["location"] = location
        return ReadOnlyDict(merged)

    def find_relevant_actor(self) -> str:
        """Return the first frame outside this package and the user's ignore list.

        If every frame is inside the package, the first frame above this method is
        returned instead.
        """
        frame = inspect.currentframe()
        if not frame:
            return ""
        frame = frame.f_back
        fallback = ""
        while frame:
            code = frame.f_code
            filename = code.co_filename
            if not any(ignore in filename for ignore in _IGNORE_IN_STACK):
                described = f'File "{filename}", line {frame.f_lineno}, in {code.co_name}'
                if not _is_package_file(filename):
                    return described
                fallback = fallback or described
            frame = frame.f_back
        return fallback

    def get_stack(self) -> list[str]:
        """Retrieve up to 25 caller frames, skipping frames inside this package.

        If every frame is inside the package, the unfiltered top frames are returned.
        """
        stack: list[str] = []
        fallback: list[str] = []
        frame = inspect.currentframe()
        if not frame:
            return stack
        frame = frame.f_back  # skip get_stack
        while frame and len(stack) < _STACK_LIMIT:
            code = frame.f_code
            described = f'File "{code.co_filename}", line {frame.f_lineno}, in {code.co_name}'
            if not _is_package_file(code.co_filename):
                stack.append(described)
            elif len(fallback) < _STACK_LIMIT:
                fallback.append(described)
            frame = frame.f_back
        return stack or fallback

    def _shown_extra(self) -> ReadOnlyDict:
        """Return the extra of the entry this one shows, without building a view's own."""
        origin = self._origin
        return self.extra if origin is None else origin.extra

    @property
    def action(self) -> str | None:
        """What happened: ``add``, ``update``, ``remove``, ``lock``, ``unlock`` and so on."""
        return self._shown_extra().get("action")

    @property
    def method(self) -> str | None:
        """The name of the method that made the change; None when the entry carries none."""
        return self._shown_extra().get("method")

    @property
    def value(self) -> str | None:
        """The new value as rendered text (``extra["value"]``); None when the entry has none."""
        return self._shown_extra().get("value")

    @property
    def old_value(self) -> str | None:
        """The replaced value as rendered text; None when the entry has none."""
        return self._shown_extra().get("old_value")

    def __repr__(self) -> str:
        """Return a string representation of the ChangeLogEntry.

        This method provides a concise summary of the ChangeLogEntry instance, including
        the creation time, tracked item UUID, and any additional information stored in
        the extra attribute. It is useful for debugging and logging purposes.

        Returns:
            A formatted string representing the ChangeLogEntry instance

        """
        return f"ChangeLogEntry: {self.created_time} {self.tracked_item_uuid} {self.extra}"

    def __eq__(self, value: object) -> bool:
        """Compare this ChangeLogEntry with another for equality.

        Determines if two ChangeLogEntry instances are equal by comparing their UUIDs.
        Returns False if the other object is not a ChangeLogEntry instance.

        Args:
            value: The object to compare with this ChangeLogEntry

        Returns:
            True if both objects are ChangeLogEntries with the same UUID, False
            otherwise

        """
        return self.uuid == value.uuid if isinstance(value, ChangeLogEntry) else False

    def __hash__(self) -> int:
        """Hash by UUID, consistent with ``__eq__``.

        Returns:
            The hash of this entry's UUID.

        """
        return hash(self.uuid)

    def __lt__(self, value: object) -> bool:
        """Compare if this ChangeLogEntry is less than another by creation time.

        Compares the created_time attributes of two entries. Returns False if the other
        object doesn't have a created_time attribute.

        Args:
            value: The object to compare with this ChangeLogEntry

        Returns:
            True if this entry was created earlier than the other, False otherwise

        """
        return self.created_time < value.created_time if hasattr(value, "created_time") else False

    def _standalone_fields(self) -> dict[str, Any]:
        """Return every attribute, computed, for a standalone entry (pickle, ``copy``)."""
        return {
            "uuid": self.uuid,
            "tracked_item_uuid": self.tracked_item_uuid,
            "created_time": self.created_time,
            "actor": self.actor,
            "stack": self.stack,
            "extra": self.extra,
            "path": self.path,
            "tree": self.tree,
            "truncated": self.truncated,
        }

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle and copy as a standalone entry with the same content.

        A view is flattened: the entries below it are not pickled with it.
        """
        fields = self._standalone_fields()
        fields["stack"] = list(fields["stack"])
        fields["tree"] = [dict(item) for item in fields["tree"]]
        fields["extra"] = dict(fields["extra"])
        return (_rebuild_entry, (fields,))

    def replace(self, **changes: Any) -> "ChangeLogEntry":
        """Return a standalone copy of this entry with some attributes replaced.

        An entry cannot be changed; this is the way to get one that differs, for a test or an
        exporter. Nothing is recaptured: the stack, actor and times are kept unless replaced.

        Args:
            **changes: Any of ``uuid``, ``tracked_item_uuid``, ``created_time``, ``actor``,
                ``stack``, ``extra``, ``path``, ``tree`` and ``truncated``. ``stack`` and
                ``tree`` take a list, ``extra`` a mapping and ``path`` a tuple.

        Returns:
            A new entry.

        Raises:
            TypeError: A name that is not an attribute of an entry.

        """
        fields = self._standalone_fields()
        unknown = sorted(set(changes) - set(fields))
        if unknown:
            msg = f"replace() got unexpected attributes {unknown}"
            raise TypeError(msg)
        fields.update(changes)
        return _rebuild_entry(fields)

    def copy(self, new_type: str, new_item_uuid: str) -> "ChangeLogEntry":
        """Create a standalone copy of this ChangeLogEntry with a new type and UUID.

        Creates a new ChangeLogEntry instance with the same metadata but a different type
        and UUID. Maintains the original timestamps, stack traces, path and tree.

        Args:
            new_type: The type to assign to the new entry
            new_item_uuid: The UUID to assign to the new entry

        Returns:
            A new ChangeLogEntry instance with copied data and new identifiers

        """
        fields = self._standalone_fields()
        extra = dict(fields["extra"])
        extra["type"] = new_type
        fields["extra"] = ReadOnlyDict(extra)
        fields["uuid"] = _new_id()
        fields["tracked_item_uuid"] = new_item_uuid
        return _rebuild_entry(fields)

    def format_detailed(
        self,
        show_stack: bool = False,
        data_lines_to_show: int = 10,
        header_column_width: int | None = None,
    ) -> list[str]:
        r"""Generate a detailed formatted representation of the change entry.

        Creates a list of formatted strings containing all relevant information about
        the change, including UUIDs, timestamps, values, and optionally stack traces.

        Args:
            show_stack: Whether to include stack trace in output
            data_lines_to_show: Maximum number of lines to show for each data field
            header_column_width: Width of the header column; ``header_column_width`` of the
                class (17) when omitted.

        Returns:
            List of formatted strings representing the change entry details

        """
        width = self.header_column_width if header_column_width is None else header_column_width
        item_order = [
            "created_time",
            "type",
            "actor",
            "location",
            "action",
            "sub_command",
            "method",
            "passed_index",
            "locked",
            "value",
            "old_value",
            "data_pre_change",
            "data_post_change",
            "removed_items",
        ]

        tmsg = [
            f"{'Change UUID':<{width}} : {self.uuid}",
            f"{'Object UUID':<{width}} : {self.tracked_item_uuid}",
        ]

        for item in item_order:
            tmsg.extend(self.format_data(item, data_lines_to_show, width))

        tree = self.tree
        if tree:
            item = tree[0]
            tmsg.append(
                f"{'Tree':<{width}} : {item['type']}({item['uuid']})"
                f"{' ' + item['location'] if 'location' in item else ''}"
            )
            indent = 2
            for item in tree[1:]:
                tmsg.append(
                    f"{'':<{width}} : {' ' * indent}|-> "
                    f"{item['type']}({item['uuid']})"
                    f"{' ' + item['location'] if 'location' in item else ''}"
                )
                indent += 4

        extra = self.extra
        if extra:
            for item in extra:
                if item in item_order or item == "tree":
                    continue

                tmsg.extend(self.format_data(item, data_lines_to_show, width))

        stack = self.stack
        if show_stack and stack:
            tmsg.append(f"{'Stack':<{width}} :")
            tmsg.extend([f"{'':<{width}} {line}" for line in stack[-40:] if line.strip()])

        return tmsg

    def to_dict(self) -> dict[str, Any]:
        """Serialize the change log entry to a dict ``json.dumps`` always accepts.

        ``path`` is a list with one ``json_safe_key`` form per key, so key ``1`` and key
        ``"1"`` stay different and a key JSON has no type for is a ``{"type", "repr"}``
        object. ``extra["location"]`` goes through the same conversion as a path element; the
        typed ``action``, ``method``, ``value`` and ``old_value`` are in ``extra`` already.
        Every container in the result is a fresh copy that the caller can change.
        """
        extra = dict(self.extra)
        if "location" in extra:
            extra["location"] = json_safe_key(extra["location"])
        return {
            "uuid": self.uuid,
            "tracked_item_uuid": self.tracked_item_uuid,
            "created_time": self.created_time.isoformat(),
            "actor": self.actor,
            "path": [json_safe_key(key) for key in self.path],
            "stack": list(self.stack),
            "tree": [dict(item) for item in self.tree],
            "extra": extra,
        }

    def format_data(
        self, name: str, data_lines_to_show: int, header_column_width: int | None = None
    ) -> list[str]:
        """Format the data for a given attribute or extra metadata.

        Retrieves the value of the specified attribute or extra metadata, formats it
        for display, and returns a list of formatted strings. Handles multi-line data
        and limits the number of lines shown.

        Args:
            name: The name of the attribute or extra metadata to format.
            data_lines_to_show: Maximum number of lines to show for each data field.
            header_column_width: Width of the header column; ``header_column_width`` of the
                class (17) when omitted.

        Returns:
            A list of formatted strings representing the data.

        """
        width = self.header_column_width if header_column_width is None else header_column_width
        header = fix_header(name)
        extra = self.extra
        if name in DATA_FIELDS:
            if name not in extra:
                return []
            return self._format_data_field(header, extra[name], data_lines_to_show, width)
        if name == "location":
            if name not in extra:
                return []
            return [f"{header:<{width}} : {_location_text(extra[name])}"]

        data = getattr(self, name, extra.get(name, _MISSING))

        if data is _MISSING:
            return []

        try:
            testdata = ast.literal_eval(data)
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            testdata = data

        if testdata in [None, "None", ""]:
            return []

        testdata_string = pprint.pformat(testdata, width=80).splitlines()

        if len(testdata_string) == 1:
            return [f"{header:<{width}} : {testdata}"]

        return self._format_lines(header, testdata_string, data_lines_to_show, width)

    def _format_data_field(
        self, header: str, text: Any, data_lines_to_show: int, width: int
    ) -> list[str]:
        """Format a data field: parsed and pretty-printed, or its raw text when it does not parse.

        A string value keeps its quotes, and ``None`` and ``""`` are shown. A text that does not
        parse (a cut one) is shown as it is, split into lines of at most 80 characters.
        """
        if not isinstance(text, str):
            text = safe_repr(text)
        try:
            lines = pprint.pformat(ast.literal_eval(text), width=_FORMAT_PIECE_WIDTH).splitlines()
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            lines = [
                line[start : start + _FORMAT_PIECE_WIDTH]
                for line in text.splitlines()
                for start in range(0, max(len(line), 1), _FORMAT_PIECE_WIDTH)
            ]
        return self._format_lines(header, lines or [""], data_lines_to_show, width)

    @staticmethod
    def _format_lines(
        header: str, lines: list[str], data_lines_to_show: int, width: int
    ) -> list[str]:
        """Lay out ``lines`` under ``header``, showing at most ``data_lines_to_show`` of them."""
        tmsg = [f"{header:<{width}} : {lines[0]}"]
        tmsg.extend(f"{'':<{width}} : {line}" for line in lines[1:data_lines_to_show])
        if len(lines) > data_lines_to_show:
            tmsg.append(f"{'':<{width}} : ...")
        return tmsg


class _View(ChangeLogEntry):
    """An entry as an ancestor sees it: the shared entry below plus what differs here."""

    __slots__ = ("_below", "_cdelim", "_loc", "_origin")


# One bound setter per built field, so filling an exact ``ChangeLogEntry`` skips the name lookup.
_set_uuid: Any = ChangeLogEntry.__dict__["uuid"].__set__
_set_tracked_item_uuid: Any = ChangeLogEntry.__dict__["tracked_item_uuid"].__set__
_set_created_time: Any = ChangeLogEntry.__dict__["created_time"].__set__
_set_actor: Any = ChangeLogEntry.__dict__["actor"].__set__
_set_stack: Any = ChangeLogEntry.__dict__["stack"].__set__
_set_extra: Any = ChangeLogEntry.__dict__["extra"].__set__
_set_path: Any = ChangeLogEntry.__dict__["path"].__set__
_set_truncated: Any = ChangeLogEntry.__dict__["truncated"].__set__
_set_site: Any = ChangeLogEntry.__dict__["_site"].__set__
