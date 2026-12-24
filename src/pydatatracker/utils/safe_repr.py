"""Exception-safe ``repr()`` shared by the change-log and tracked containers.

This module imports nothing from ``pydatatracker`` so both ``utils.changelog``
and ``types._trackbase`` can use it without an import cycle. It is shared so other
callers (for example issue 195) can reuse it.
"""

from typing import Any


def safe_repr(obj: Any) -> str:
    """Return ``repr(obj)``, or a placeholder when ``repr()`` raises.

    The placeholder uses only type names, so it never calls ``repr`` or ``str`` on
    the exception or on the user object.
    """
    try:
        return repr(obj)
    except Exception as exc:
        return f"<unrepresentable {type(obj).__name__}: {type(exc).__name__}>"
