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
from typing import Any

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


class ChangeLogEntry:
    ...
    """Represents an entry in the change log for tracking modifications.

    This class is used to create and manage a change log entry, which
    records detailed information about modifications to data structures. Each
    entry includes metadata such as timestamps, stack traces, and actor
    identification, and supports hierarchical relationships between changes.

    """

    #: True when a rendered value or the location text was cut at ``MAX_RENDERED_LENGTH``.
    truncated: bool = False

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
                    - type: The type of change (e.g., "update", "add", "remove")
                    - value: The new value associated with the change
                    - location: Where in the data structure the change occurred
                    - action: The action that triggered the change
                    - method: The method name that caused the change

        """
        self.uuid = _new_id()
        self.tracked_item_uuid = item_uuid
        self.extra = kwargs
        self.path: tuple[Any, ...] = self.extra.pop("path", ())
        self.header_column_width = 17
        self.created_time = _next_timestamp()
        actor = self.extra.pop("actor", None)
        if capture_stack and actor is None:
            self.stack = self.get_stack()
            self.actor = self.find_relevant_actor()
        else:
            self.stack = []
            self.actor = actor or ""
        self.tree: list[Any] = []
        limit = MAX_RENDERED_LENGTH
        for item in self.extra:
            content = self.extra[item]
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
                self.truncated = True
            self.extra[item] = content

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

    @property
    def action(self) -> str | None:
        """What happened: ``add``, ``update``, ``remove``, ``lock``, ``unlock`` and so on."""
        return self.extra.get("action")

    @property
    def method(self) -> str | None:
        """The name of the method that made the change; None when the entry carries none."""
        return self.extra.get("method")

    @property
    def value(self) -> str | None:
        """The new value as rendered text (``extra["value"]``); None when the entry has none."""
        return self.extra.get("value")

    @property
    def old_value(self) -> str | None:
        """The replaced value as rendered text; None when the entry has none."""
        return self.extra.get("old_value")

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

    def copy(self, new_type: str, new_item_uuid: str) -> "ChangeLogEntry":
        """Create a copy of this ChangeLogEntry with a new type and UUID.

        Creates a new ChangeLogEntry instance with copied metadata but different type
        and UUID. Maintains the original timestamps, stack traces, and tree structure.

        Args:
            new_type: The type to assign to the new entry
            new_item_uuid: The UUID to assign to the new entry

        Returns:
            A new ChangeLogEntry instance with copied data and new identifiers

        """
        extra = self.extra.copy()
        extra["type"] = new_type
        # Built without ``__init__``: the values are rendered and bounded already, so they
        # are neither rendered nor cut a second time.
        new_log = ChangeLogEntry.__new__(ChangeLogEntry)
        new_log.uuid = _new_id()
        new_log.tracked_item_uuid = new_item_uuid
        new_log.extra = extra
        new_log.path = self.path
        new_log.header_column_width = self.header_column_width
        new_log.created_time = self.created_time
        new_log.actor = self.actor
        new_log.stack = list(self.stack)
        new_log.tree = list(self.tree)
        if self.truncated:
            new_log.truncated = True
        return new_log

    def format_detailed(self, show_stack: bool = False, data_lines_to_show: int = 10) -> list[str]:
        r"""Generate a detailed formatted representation of the change entry.

        Creates a list of formatted strings containing all relevant information about
        the change, including UUIDs, timestamps, values, and optionally stack traces.

        Args:
            show_stack: Whether to include stack trace in output
            data_lines_to_show: Maximum number of lines to show for each data field

        Returns:
            List of formatted strings representing the change entry details

        """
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
            f"{'Change UUID':<{self.header_column_width}} : {self.uuid}",
            f"{'Object UUID':<{self.header_column_width}} : {self.tracked_item_uuid}",
        ]

        for item in item_order:
            tmsg.extend(self.format_data(item, data_lines_to_show))

        if self.tree:
            item = self.tree[0]
            tmsg.append(
                f"{'Tree':<{self.header_column_width}} : {item['type']}({item['uuid']})"
                f"{' ' + item['location'] if 'location' in item else ''}"
            )
            indent = 2
            for item in self.tree[1:]:
                tmsg.append(
                    f"{'':<{self.header_column_width}} : {' ' * indent}|-> "
                    f"{item['type']}({item['uuid']})"
                    f"{' ' + item['location'] if 'location' in item else ''}"
                )
                indent += 4

        if self.extra:
            for item in self.extra:
                if item in item_order or item == "tree":
                    continue

                tmsg.extend(self.format_data(item, data_lines_to_show))

        if show_stack and self.stack:
            tmsg.append(f"{'Stack':<{self.header_column_width}} :")
            tmsg.extend(
                [
                    f"{'':<{self.header_column_width}} {line}"
                    for line in self.stack[-40:]
                    if line.strip()
                ]
            )

        return tmsg

    def to_dict(self) -> dict[str, Any]:
        """Serialize the change log entry to a dict ``json.dumps`` always accepts.

        ``path`` is a list with one ``json_safe_key`` form per key, so key ``1`` and key
        ``"1"`` stay different and a key JSON has no type for is a ``{"type", "repr"}``
        object. ``extra["location"]`` goes through the same conversion as a path element; the
        typed ``action``, ``method``, ``value`` and ``old_value`` are in ``extra`` already.
        """
        extra = self.extra.copy()
        if "location" in extra:
            extra["location"] = json_safe_key(extra["location"])
        return {
            "uuid": self.uuid,
            "tracked_item_uuid": self.tracked_item_uuid,
            "created_time": self.created_time.isoformat(),
            "actor": self.actor,
            "path": [json_safe_key(key) for key in self.path],
            "stack": self.stack,
            "tree": self.tree,
            "extra": extra,
        }

    def format_data(self, name: str, data_lines_to_show: int) -> list[str]:
        """Format the data for a given attribute or extra metadata.

        Retrieves the value of the specified attribute or extra metadata, formats it
        for display, and returns a list of formatted strings. Handles multi-line data
        and limits the number of lines shown.

        Args:
            name: The name of the attribute or extra metadata to format.
            data_lines_to_show: Maximum number of lines to show for each data field.

        Returns:
            A list of formatted strings representing the data.

        """
        header = fix_header(name)
        if name in DATA_FIELDS:
            if name not in self.extra:
                return []
            return self._format_data_field(header, self.extra[name], data_lines_to_show)
        if name == "location":
            if name not in self.extra:
                return []
            return [f"{header:<{self.header_column_width}} : {_location_text(self.extra[name])}"]

        data = getattr(self, name, self.extra.get(name, _MISSING))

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
            return [f"{header:<{self.header_column_width}} : {testdata}"]

        return self._format_lines(header, testdata_string, data_lines_to_show)

    def _format_data_field(self, header: str, text: Any, data_lines_to_show: int) -> list[str]:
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
        return self._format_lines(header, lines or [""], data_lines_to_show)

    def _format_lines(self, header: str, lines: list[str], data_lines_to_show: int) -> list[str]:
        """Lay out ``lines`` under ``header``, showing at most ``data_lines_to_show`` of them."""
        tmsg = [f"{header:<{self.header_column_width}} : {lines[0]}"]
        tmsg.extend(
            f"{'':<{self.header_column_width}} : {line}" for line in lines[1:data_lines_to_show]
        )
        if len(lines) > data_lines_to_show:
            tmsg.append(f"{'':<{self.header_column_width}} : ...")
        return tmsg

    def add_to_tree(self, info: dict[str, str]) -> None:
        """Add a new entry to the change tree.

        This method inserts a dictionary containing information about a change at
        the beginning of the tree structure. It allows for the organization of
        changes in a hierarchical manner, facilitating easy tracking of related
        changes.

        Args:
            info: A dictionary containing information about the
                change to be added to the tree.

        Returns:
            None

        """
        self.tree.insert(0, info)
