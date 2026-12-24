# Project: pydatatracker
# Filename: pydatatracker/__init__.py
#
# File Description: a "package" to manage records
#
# By: Bast
"""Change tracking for Python data: tracked containers, change entries and observers.

The package wraps ``dict``, ``list`` and object attributes so that every change is recorded
as an immutable ``ChangeLogEntry`` and delivered to observers, in the container that made it and
in every parent it is nested in.

Key Components:
    - ``TrackedDict`` and ``TrackedList``: a ``dict`` and a ``list`` that record each change.
    - ``TrackedAttr``: a base class that monitors attribute assignment, declared in
      ``tracking_fields`` or added with ``tracking_add_attribute_to_monitor``.
    - ``ChangeLogEntry``: one recorded change (action, path, value, actor, tree, ...).
    - ``ChangeCollector`` and the other observers in ``pydatatracker.observers``, and the
      exporters in ``pydatatracker.exporters``.
    - ``tracking_actor`` and ``add_to_ignore_in_stack``: say who made a change.

Features:
    - Containers nest; a change in a child is recorded at every parent with its path.
    - ``tracking_lock()`` and ``tracking_unlock()`` refuse changes to a tree.
    - History is opt-in extra detail (snapshots, stack capture) and can be capped with
      ``tracking_max_changes``.
    - Copies and pickles are independent tracked objects with fresh history.
    - One tree is safe to mutate from several threads.

Usage:
    - ``TrackedDict()["key"] = value`` records an entry; read it with
      ``tracking_last_change()``, ``tracking_changes()`` or ``tracking_changes_since()``.
    - Register an observer with ``tracking_add_observer``.
    - See the usage guide in the documentation for the details.
"""

from ._version import __version__

__all__ = [
    "ChangeCollector",
    "ChangeLogEntry",
    "TrackedAttr",
    "TrackedDict",
    "TrackedList",
    "__version__",
    "add_to_ignore_in_stack",
    "tracking_actor",
]

from .observers import ChangeCollector
from .types.actor import tracking_actor
from .types.trackedattributes import TrackedAttr
from .types.trackeddict import TrackedDict
from .types.trackedlist import TrackedList
from .utils.changelog import ChangeLogEntry, add_to_ignore_in_stack
