"""Pin the order in which a merge acquires the tree locks of two separate trees."""

import threading
from typing import Any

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


def _first_two_acquisitions() -> tuple[list[str], dict[str, _LoggingLock]]:
    """Link two fresh trees and return the first two lock acquisitions it made."""
    log: list[str] = []
    locks = {"parent": _LoggingLock("parent", log), "child": _LoggingLock("child", log)}
    parent = TrackedDict()
    child = TrackedDict()
    parent._tracking_tree_lock = locks["parent"]  # type: ignore[assignment]
    child._tracking_tree_lock = locks["child"]  # type: ignore[assignment]
    parent["c"] = child
    return log[:2], locks


def test_merge_acquires_both_locks_in_ascending_id_order() -> None:
    """Two threads linking the same pair from opposite sides must not deadlock.

    That holds only if every merge takes the two locks in one global order, the
    ``id()`` order, whichever tree is the parent.
    """
    seen_orders: set[tuple[str, str]] = set()
    for _ in range(200):
        first_two, locks = _first_two_acquisitions()
        assert sorted(first_two) == ["child", "parent"]
        ids = [id(locks[name]) for name in first_two]
        assert ids == sorted(ids)
        seen_orders.add((first_two[0], first_two[1]))
        if len(seen_orders) == 2:
            break
    assert seen_orders == {("parent", "child"), ("child", "parent")}
