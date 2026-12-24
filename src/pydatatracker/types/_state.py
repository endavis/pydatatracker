# Project: pydatatracker
# Filename: pydatatracker/types/_state.py
#
# File Description: Per-thread call state and the constants the other tracking modules share.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Per-thread call state and the constants shared by the modules of ``TrackBase``.

The leaf of the import graph: nothing here imports another tracking module at run time.
"""

# Standard Library
import threading
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from ._conversion import _Populator
    from ._locks import _DeferredLink
    from ._pipeline import _ChangeScope

# Argument types that can never hold a tracked value; the pre-merge scan skips them.
_SCALAR_TYPES: frozenset[type] = frozenset({int, str, float, bool, bytes, type(None)})


# The kind a tracked type reports for ``_tracking_is_trackable``; "" means not tracked.
_TrackingKind = Literal["TrackedDict", "TrackedList", "TrackedAttr", ""]


# Yielded by ``_tracking_tree_children`` for a monitored name with no value yet. It is
# not trackable, so the uuid-tree skips it.
_TREE_MISSING: Any = object()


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
