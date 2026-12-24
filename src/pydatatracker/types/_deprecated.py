# Project: pydatatracker
# Filename: pydatatracker/types/_deprecated.py
#
# File Description: The deprecated names of TrackBase and the machinery that resolves them.
#
# Docstrings last checked and updated: 12/24/2026
#
# By: Bast
"""Deprecated names of ``TrackBase`` and their replacements."""

# Standard Library
import types
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any

# The package's own directory: a warning raised at class creation skips every frame in it, so it
# points at the user's ``class`` statement however many ``__init_subclass__`` levels ran.
_PACKAGE_DIR = str(Path(__file__).resolve().parent.parent)
# Where a deprecation warning never points: it names the first caller outside these.
_WARNING_SKIPS = [_PACKAGE_DIR]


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
        skip_file_prefixes=tuple(_WARNING_SKIPS),
    )
