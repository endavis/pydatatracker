"""Helpers for loading observer configurations."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from .observers import ConfigKeyError, build_observer_from_config
from .utils.changelog import ChangeLogEntry

__all__ = ["load_observers_from_json"]


def load_observers_from_json(path: str | Path) -> list[Callable[[ChangeLogEntry], None]]:
    """Load observer configs from a JSON file."""

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("config file must contain a list of observers")
    observers: list[Callable[[ChangeLogEntry], None]] = []
    for index, item in enumerate(data):
        try:
            observers.append(build_observer_from_config(item))
        except (KeyError, ValueError, TypeError, ImportError, AttributeError) as exc:
            kind = item.get("type") if isinstance(item, dict) else type(item).__name__
            message = f"observer config entry {index} (type {kind!r}): {exc}"
            wrapped: Exception
            if isinstance(exc, KeyError):
                wrapped = ConfigKeyError(message)
            else:
                try:
                    wrapped = type(exc)(message)
                except TypeError:
                    raise exc from None
            raise wrapped from exc
    return observers
