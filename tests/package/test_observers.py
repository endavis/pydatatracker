import gc
import sys
import threading
import types
import weakref
from collections import deque
from collections.abc import Iterator
from typing import Any

import pytest

from pydatatracker import TrackedDict
from pydatatracker.observers import ChangeCollector, MetricsObserver, telemetry_observer
from pydatatracker.types._trackbase import _BuiltinMethodRef, _ObserverRef
from pydatatracker.utils.changelog import ChangeLogEntry


class DummyCounter:
    def __init__(self) -> None:
        self.counts: dict[tuple[tuple[str, object], ...], int] = {}

    def labels(self, **labels: object) -> object:
        key = tuple(sorted(labels.items()))
        if key not in self.counts:
            self.counts[key] = 0

        class Inc:
            def __init__(self, parent: DummyCounter, key: tuple[tuple[str, object], ...]) -> None:
                self.parent = parent
                self.key = key

            def inc(self) -> None:
                self.parent.counts[self.key] += 1

        return Inc(self, key)


def test_telemetry_observer_counts() -> None:
    tracked = TrackedDict()
    counter = DummyCounter()
    tracked.tracking_add_observer(telemetry_observer(counter))
    tracked["foo"] = "bar"
    assert counter.counts


def test_metrics_observer_counts_action_label() -> None:
    counter = DummyCounter()
    MetricsObserver(counter)(ChangeLogEntry("u", action="update"))
    assert counter.counts == {(("action", "update"),): 1}


def test_metrics_observer_unknown_action_default() -> None:
    counter = DummyCounter()
    MetricsObserver(counter)(ChangeLogEntry("u", location="x"))
    assert counter.counts == {(("action", "unknown"),): 1}


@pytest.fixture(autouse=True)
def _reset_default_counter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("pydatatracker.observers._default_counter", None)


def test_telemetry_observer_missing_prometheus(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "prometheus_client", None)
    with pytest.raises(
        RuntimeError,
        match=r"^prometheus_client is not installed .*pip install .*existing counter$",
    ) as info:
        telemetry_observer()
    assert isinstance(info.value.__cause__, ImportError)


def test_telemetry_observer_default_counter(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeCounter(DummyCounter):
        def __init__(self, *args: object, **kwargs: object) -> None:
            super().__init__()
            self.args = args
            self.kwargs = kwargs

    module = types.ModuleType("prometheus_client")
    module.Counter = FakeCounter  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "prometheus_client", module)

    observer = telemetry_observer()
    counter = observer.counter
    assert isinstance(counter, FakeCounter)
    assert counter.args == ("pydatatracker_changes", "Total changes", ["action"])
    assert counter.kwargs == {}
    observer(ChangeLogEntry("u", action="add"))
    assert counter.counts == {(("action", "add"),): 1}


# --- weak observer reference semantics (#4) ---


class _Recorder:
    def __init__(self) -> None:
        self.calls = 0

    def on_change(self, entry: object) -> None:
        self.calls += 1


def test_parent_and_child_freed_without_gc() -> None:
    gc.disable()
    try:
        parent = TrackedDict({"child": {"a": 1}}, tracking_auto_convert=True)
        parent_ref = weakref.ref(parent)
        child_ref = weakref.ref(parent["child"])
        del parent
        assert parent_ref() is None
        assert child_ref() is None
    finally:
        gc.enable()


def test_empty_parent_setitem_child_freed_without_gc() -> None:
    gc.disable()
    try:
        parent = TrackedDict(tracking_auto_convert=True)
        parent["child"] = {"a": 1}
        parent_ref = weakref.ref(parent)
        child_ref = weakref.ref(parent["child"])
        del parent
        assert parent_ref() is None
        assert child_ref() is None
    finally:
        gc.enable()


class _Counter:
    def __init__(self) -> None:
        self.calls = 0


class _Obs:
    def __init__(self, counter: _Counter) -> None:
        self.counter = counter

    def on_change(self, entry: object) -> None:
        self.counter.calls += 1


def test_weak_observer_collected_not_called_and_no_error() -> None:
    tracked = TrackedDict()
    counter = _Counter()
    obs = _Obs(counter)
    tracked.tracking_add_observer(obs.on_change, weak=True)
    tracked["a"] = 1
    seen = counter.calls
    assert seen > 0
    del obs
    gc.collect()
    tracked["b"] = 2
    assert counter.calls == seen


def test_default_lambda_stays_alive_and_called() -> None:
    tracked = TrackedDict()
    calls: list[object] = []
    tracked.tracking_add_observer(lambda entry: calls.append(entry))
    gc.collect()
    tracked["a"] = 1
    assert calls


def test_weak_lambda_without_reference_is_dropped() -> None:
    tracked = TrackedDict()
    calls: list[object] = []
    tracked.tracking_add_observer(lambda entry: calls.append(entry), weak=True)
    gc.collect()
    tracked["a"] = 1
    assert calls == []


def test_priority_order_preserved() -> None:
    tracked = TrackedDict()
    order: list[int] = []

    def high(entry: object) -> None:
        order.append(1)

    def low(entry: object) -> None:
        order.append(2)

    tracked.tracking_add_observer(low, priority=70)
    tracked.tracking_add_observer(high, priority=10, weak=True)
    order.clear()
    tracked["a"] = 1
    assert order == [1, 2]


@pytest.mark.parametrize("weak", [False, True])
def test_remove_bound_method_and_no_duplicates(weak: bool) -> None:
    tracked = TrackedDict()
    rec = _Recorder()
    tracked.tracking_add_observer(rec.on_change, weak=weak)
    tracked.tracking_add_observer(rec.on_change, weak=weak)
    tracked["a"] = 1
    first = rec.calls
    tracked["a"] = 2
    assert rec.calls == first * 2
    tracked.tracking_remove_observer(rec.on_change)
    tracked["a"] = 3
    assert rec.calls == first * 2


def test_weak_builtin_method_of_unweakrefable_owner_falls_back_to_strong() -> None:
    items: list[object] = []
    tracked = TrackedDict(tracking_record_init=False)
    tracked.tracking_add_observer(items.append, weak=True)
    gc.collect()
    tracked["a"] = 1
    assert len(items) == 1
    tracked.tracking_remove_observer(items.append)
    tracked["b"] = 2
    assert len(items) == 1


# --- registry and reference semantics (#167) ---


class _SlotCallable:
    """Callable that cannot be weakly referenced: ``__slots__`` and no ``__weakref__``."""

    __slots__ = ("calls",)

    def __init__(self) -> None:
        self.calls: list[object] = []

    def __call__(self, entry: object) -> None:
        self.calls.append(entry)


def test_unweakrefable_callable_registered_weak_is_held_strongly() -> None:
    tracked = TrackedDict()
    observer = _SlotCallable()
    with pytest.raises(TypeError):
        weakref.ref(observer)
    tracked.tracking_add_observer(observer, weak=True)
    tracked["a"] = 1
    assert len(observer.calls) == 1


def test_remove_observer_keeps_the_other_registered_observer() -> None:
    tracked = TrackedDict()
    calls: list[str] = []

    def first(_entry: object) -> None:
        calls.append("first")

    def second(_entry: object) -> None:
        calls.append("second")

    tracked.tracking_add_observer(first)
    tracked.tracking_add_observer(second)
    tracked.tracking_remove_observer(first)
    tracked["a"] = 1
    assert calls == ["second"]


def test_default_priority_runs_before_a_higher_priority_number() -> None:
    tracked = TrackedDict()
    calls: list[str] = []

    def late(_entry: object) -> None:
        calls.append("late")

    def default(_entry: object) -> None:
        calls.append("default")

    tracked.tracking_add_observer(late, priority=51)
    tracked.tracking_add_observer(default)
    tracked["a"] = 1
    assert calls == ["default", "late"]


def test_same_observer_registered_twice_is_called_once() -> None:
    tracked = TrackedDict()
    calls: list[object] = []

    def observer(entry: object) -> None:
        calls.append(entry)

    tracked.tracking_add_observer(observer)
    tracked.tracking_add_observer(observer)
    tracked["a"] = 1
    assert len(calls) == 1


def test_collected_weak_observer_entry_is_removed_on_notify() -> None:
    tracked = TrackedDict()
    obs = _Obs(_Counter())
    tracked.tracking_add_observer(obs.on_change, weak=True)
    assert len(tracked._tracking_observers[50]) == 1
    del obs
    gc.collect()
    tracked["a"] = 1
    assert tracked._tracking_observers[50] == []


def test_collected_weak_observer_does_not_stop_a_live_one() -> None:
    tracked = TrackedDict()
    obs = _Obs(_Counter())
    live = _Counter()
    live_obs = _Obs(live)
    tracked.tracking_add_observer(obs.on_change, weak=True)
    tracked.tracking_add_observer(live_obs.on_change, weak=True)
    del obs
    gc.collect()
    tracked["a"] = 1
    assert live.calls == 1


# --- builtin bound-method observers (#172) ---


@pytest.mark.parametrize("factory", [set, deque])
def test_weak_builtin_method_of_weakrefable_owner_is_called(factory: type) -> None:
    owner = factory()
    method = owner.add if isinstance(owner, set) else owner.append
    tracked = TrackedDict(tracking_record_init=False)
    tracked.tracking_add_observer(method, weak=True)
    del method
    gc.collect()
    tracked["a"] = 1
    assert len(owner) == 1


def test_weak_builtin_method_is_dropped_when_owner_is_collected() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    s: set[object] = set()
    ref = weakref.ref(s)
    tracked.tracking_add_observer(s.add, weak=True)
    del s
    gc.collect()
    assert ref() is None
    tracked["a"] = 1
    assert tracked._tracking_observers[50] == []


def test_weak_builtin_method_can_be_removed() -> None:
    tracked = TrackedDict(tracking_record_init=False)
    s: set[object] = set()
    tracked.tracking_add_observer(s.add, weak=True)
    tracked.tracking_remove_observer(s.add)
    tracked["a"] = 1
    assert len(s) == 0


def test_weak_builtin_method_shadowed_by_instance_attribute_is_held_strongly() -> None:
    class _Set(set):
        pass

    s = _Set()
    method = s.add
    s.add = lambda e: None  # type: ignore[method-assign]
    tracked = TrackedDict(tracking_record_init=False)
    tracked.tracking_add_observer(method, weak=True)
    tracked["a"] = 1
    assert len(s) == 1


def test_builtin_method_ref_rejects_a_name_that_does_not_resolve() -> None:
    class _Fake:
        __name__ = "missing"

    fake = _Fake()
    fake.__self__ = _Fake()  # type: ignore[attr-defined]
    with pytest.raises(TypeError, match="'missing' does not resolve back to the method"):
        _BuiltinMethodRef(fake)


def test_observer_ref_defaults_to_a_strong_reference() -> None:
    ref = _ObserverRef(lambda entry: None)
    gc.collect()
    assert ref.alive()


def test_entry_from_an_item_that_is_not_a_child_is_accepted() -> None:
    """An entry whose item is neither this object nor a child does not raise.

    An observer can unlink a child while that child's change is being forwarded, so
    the former parent is still handed the entry. The notifier is private; calling it
    directly is the simplest way to reach that state.
    """
    parent = TrackedDict()
    stranger = TrackedDict()
    stranger["k"] = 1
    entry = stranger.tracking_changes()[-1]

    parent._tracking_notify_observers(entry)

    assert entry.extra["location"] == "k"


def test_telemetry_observer_reuses_one_default_counter(monkeypatch: pytest.MonkeyPatch) -> None:
    created: list[object] = []

    class OnceCounter(DummyCounter):
        def __init__(self, *args: object) -> None:
            super().__init__()
            if created:
                raise ValueError("Duplicated timeseries in CollectorRegistry")
            created.append(self)

    module = types.ModuleType("prometheus_client")
    module.Counter = OnceCounter  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "prometheus_client", module)

    first = telemetry_observer()
    second = telemetry_observer()
    assert first.counter is second.counter is created[0]
    first(ChangeLogEntry("u", action="add"))
    second(ChangeLogEntry("u", action="add"))
    assert created[0].counts == {(("action", "add"),): 2}


def test_history_reads_retry_while_a_writer_appends() -> None:
    """A copy of a capped history that raises mid-iteration is retried, not propagated."""

    class Flaky(deque):
        failures = 0

        def __iter__(self) -> Iterator[Any]:
            if Flaky.failures:
                Flaky.failures -= 1
                raise RuntimeError("deque mutated during iteration")
            return super().__iter__()

    tracked = TrackedDict(tracking_max_changes=5)
    for i in range(4):
        tracked[i] = i
    flaky = Flaky(tracked._tracking_changes, maxlen=5)

    tracked._tracking_changes = flaky
    expected = [e.uuid for e in flaky]
    Flaky.failures = 3
    assert [e.uuid for e in tracked.tracking_changes()] == expected
    Flaky.failures = 3
    assert [e.uuid for e in tracked.tracking_changes(2)] == expected[-2:]
    Flaky.failures = 3
    assert [e.uuid for e in tracked.tracking_changes_since(None)] == expected
    Flaky.failures = 3
    assert len(tracked.tracking_get_formatted_updates()) > 1
    assert tracked.tracking_last_change() is not None

    collector = ChangeCollector(capacity=3)
    for entry in list(flaky):
        collector(entry)
    collector._changes = Flaky(collector._changes, maxlen=3)
    Flaky.failures = 3
    assert len(collector.as_list()) == 3
    Flaky.failures = 3
    assert len(collector.filtered("add")) == 3
    Flaky.failures = 3
    assert len(list(collector)) == 3


def test_history_reads_survive_a_concurrent_writer() -> None:
    tracked = TrackedDict(tracking_max_changes=50)
    stop = threading.Event()
    errors: list[BaseException] = []

    def write() -> None:
        i = 0
        while not stop.is_set():
            tracked[i % 7] = i
            i += 1

    def read() -> None:
        try:
            for _ in range(300):
                tracked.tracking_changes(5)
                tracked.tracking_changes()
                tracked.tracking_changes_since(None)
                tracked.tracking_get_formatted_updates()
                tracked.tracking_last_change()
        except BaseException as exc:
            errors.append(exc)

    writer = threading.Thread(target=write)
    writer.start()
    try:
        read()
    finally:
        stop.set()
        writer.join()
    assert errors == []
