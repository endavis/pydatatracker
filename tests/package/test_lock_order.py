"""Pin the order in which a merge acquires the tree locks of two separate trees."""

import threading
from typing import Any

import pytest

from pydatatracker import TrackedDict


class _LoggingLock:
    """Wrap a real ``RLock`` and append its name to a shared log on every acquire."""

    def __init__(self, name: str, log: list[str]) -> None:
        self.name = name
        self._log = log
        self._lock = threading.RLock()

    def acquire(self, *args: Any, **kwargs: Any) -> bool:  # noqa: ANN401  # stand-in for threading.RLock.acquire, which takes any args
        self._log.append(self.name)
        return self._lock.acquire(*args, **kwargs)

    def release(self) -> None:
        self._lock.release()

    def _is_owned(self) -> bool:
        return bool(self._lock._is_owned())  # type: ignore[attr-defined]

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, *exc: object) -> None:
        self.release()


@pytest.mark.parametrize("parent_first", [True, False])
def test_merge_acquires_both_locks_in_ascending_id_order(parent_first: bool) -> None:
    """Two threads linking the same pair from opposite sides must not deadlock.

    That holds only if every merge takes the two locks in one global order, the
    ``id()`` order, whichever tree is the parent.
    """
    log: list[str] = []
    low, high = sorted((_LoggingLock("a", log), _LoggingLock("b", log)), key=id)
    parent = TrackedDict()
    child = TrackedDict()
    parent._tracking_tree_lock = low if parent_first else high  # type: ignore[assignment]
    child._tracking_tree_lock = high if parent_first else low  # type: ignore[assignment]

    parent["c"] = child

    assert log[:2] == [low.name, high.name]
