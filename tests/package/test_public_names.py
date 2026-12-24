"""Public names: ``tracking_uuid``, ``tracking_detach_child``, the ``tracking_`` methods and hooks.

The old spellings are covered here and nowhere else; the other tests use the new names.
"""

import copy
import gc
import importlib
import pickle
import sys
import warnings
import weakref
from typing import Any, ClassVar

import pytest

from pydatatracker import ChangeLogEntry, TrackedAttr, TrackedDict, TrackedList

HERE = __file__


def _locked(node: TrackedDict | TrackedList | TrackedAttr) -> bool:
    return bool(node._tracking_locked)


def _last(node: TrackedDict | TrackedList | TrackedAttr) -> ChangeLogEntry:
    entry = node.tracking_last_change()
    assert entry is not None
    return entry


def _old_warns(match: str) -> pytest.WarningsRecorder:
    return pytest.warns(DeprecationWarning, match=match)


def _is_caller(filename: str) -> bool:
    """Whether a warning raised at class creation names this file, the caller.

    A mutation run wraps ``__init_subclass__``, so there the nearest frame outside the package
    is mutmut's wrapper. In a normal run that module is not loaded and only this file passes.
    """
    wrapper = getattr(sys.modules.get("mutmut.mutation.trampoline"), "__file__", None)
    return filename in {HERE, wrapper}


# ---- tracking_uuid -------------------------------------------------------------------------


@pytest.mark.parametrize("factory", [TrackedDict, TrackedList, TrackedAttr])
def test_tracking_uuid_matches_entries_and_is_read_only(
    factory: type[TrackedDict] | type[TrackedList] | type[TrackedAttr],
) -> None:
    obj = factory()
    assert obj.tracking_uuid == obj._tracking_uuid
    assert obj.tracking_changes()[0].tracked_item_uuid == obj.tracking_uuid
    with pytest.raises(AttributeError):
        obj.tracking_uuid = "x"  # type: ignore[misc]


def test_copy_gets_new_uuid() -> None:
    a: TrackedDict[Any, Any] = TrackedDict()
    assert copy.copy(a).tracking_uuid != a.tracking_uuid


# ---- tracking_detach_child -----------------------------------------------------------------


def test_detach_stops_forwarding_and_releases_child() -> None:
    parent: TrackedDict[Any, Any] = TrackedDict()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=parent, tracking_location="kid")
    child["a"] = 1
    assert _last(parent).action == "add"
    count = len(parent.tracking_changes())
    parent.tracking_detach_child(child)
    child["b"] = 2
    assert len(parent.tracking_changes()) == count
    assert _last(child).path == ("b",)
    ref = weakref.ref(child)
    del child
    gc.collect()
    assert ref() is None


def test_detach_records_no_entry() -> None:
    parent: TrackedDict[Any, Any] = TrackedDict()
    child: TrackedList[Any] = TrackedList(tracking_parent=parent, tracking_location="kid")
    before = len(parent.tracking_changes())
    parent.tracking_detach_child(child)
    assert len(parent.tracking_changes()) == before


def test_detach_refuses_stored_child() -> None:
    child: TrackedDict[Any, Any] = TrackedDict()
    parent = TrackedDict({"k": child})
    with pytest.raises(ValueError, match="held by this container"):
        parent.tracking_detach_child(child)
    child["x"] = 1
    assert _last(parent).path == ("k", "x")


def test_detach_refuses_held_attribute_child() -> None:
    class Holder(TrackedAttr):
        tracking_fields: ClassVar[tuple[str, ...]] = ("kid",)

    kid: TrackedDict[Any, Any] = TrackedDict()
    holder = Holder()
    holder.kid = kid
    with pytest.raises(ValueError, match="held by this container"):
        holder.tracking_detach_child(kid)


def test_detach_refuses_attached_then_stored_child() -> None:
    parent: TrackedList[Any] = TrackedList()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=parent, tracking_location="0")
    parent.append(child)
    with pytest.raises(ValueError, match="held by this container"):
        parent.tracking_detach_child(child)


def test_detach_unattached_and_foreign_values() -> None:
    parent: TrackedDict[Any, Any] = TrackedDict()
    with pytest.raises(ValueError, match="not attached"):
        parent.tracking_detach_child(TrackedDict())
    with pytest.raises(TypeError):
        parent.tracking_detach_child({})  # type: ignore[arg-type]
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=parent)
    parent.tracking_detach_child(child)
    with pytest.raises(ValueError, match="not attached"):
        parent.tracking_detach_child(child)


def test_detach_on_locked_parent_unlocks_child() -> None:
    parent: TrackedDict[Any, Any] = TrackedDict()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=parent, tracking_location="kid")
    parent.tracking_lock()
    assert _locked(child)
    parent.tracking_detach_child(child)
    assert not _locked(child)
    child["free"] = 1
    assert _last(child).action == "add"
    with pytest.raises(RuntimeError):
        parent["x"] = 1


def test_detach_keeps_child_locked_by_another_parent() -> None:
    one: TrackedDict[Any, Any] = TrackedDict()
    two: TrackedDict[Any, Any] = TrackedDict()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=one, tracking_location="a")
    two._tracking_add_child_tracked_item("b", child)
    one.tracking_lock()
    two.tracking_lock()
    one.tracking_detach_child(child)
    assert _locked(child)
    two.tracking_unlock()
    assert not _locked(child)


def test_detach_leaves_directly_locked_child_under_unlocked_parent() -> None:
    parent: TrackedDict[Any, Any] = TrackedDict()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=parent, tracking_location="kid")
    parent.tracking_detach_child(child)
    child.tracking_lock()
    assert _locked(child)


# ---- deprecated methods --------------------------------------------------------------------


def test_old_method_names_warn_at_caller_and_behave() -> None:
    d: TrackedDict[Any, Any] = TrackedDict()
    with _old_warns(r"lock\(\) is deprecated; use tracking_lock") as rec:
        d.lock()
    assert rec[0].filename == HERE
    assert _locked(d)
    with _old_warns(r"unlock\(\) is deprecated; use tracking_unlock") as rec:
        d.unlock()
    assert rec[0].filename == HERE
    assert not _locked(d)
    d["a"] = 1
    with _old_warns(r"last_change\(\) is deprecated; use tracking_last_change") as rec:
        assert d.last_change() is d.tracking_last_change()
    assert rec[0].filename == HERE
    with _old_warns(r"changes_since\(\) is deprecated; use tracking_changes_since") as rec:
        assert d.changes_since(None) == d.tracking_changes_since(None)
    assert rec[0].filename == HERE


def test_old_attr_lock_names_keep_signature() -> None:
    class Hero(TrackedAttr):
        tracking_fields: ClassVar[tuple[str, ...]] = ("hp",)

    hero = Hero()
    hero.hp = 3
    with _old_warns("lock"):
        hero.lock("hp")
    with pytest.raises(RuntimeError):
        hero.hp = 4
    with _old_warns("unlock") as rec:
        hero.unlock(attribute_name="hp")
    assert rec[0].filename == HERE
    hero.hp = 4
    with _old_warns("lock"):
        hero.lock()
    with pytest.raises(RuntimeError):
        hero.hp = 5
    with _old_warns("unlock"):
        hero.unlock()


def test_override_of_old_method_warns_and_is_not_called_by_package() -> None:
    calls: list[str] = []
    with pytest.warns(DeprecationWarning, match="overrides 'lock'") as rec:

        class Mine(TrackedDict):
            def lock(self) -> None:
                calls.append("old")
                super().lock()

    assert _is_caller(rec[0].filename)
    parent = Mine()
    child: TrackedDict[Any, Any] = TrackedDict(tracking_parent=parent, tracking_location="k")
    parent.tracking_lock()
    assert _locked(child)
    assert calls == []
    with pytest.warns(DeprecationWarning, match="lock\\(\\) is deprecated"):
        parent.tracking_unlock()
        parent.lock()
    assert calls == ["old"]


@pytest.mark.parametrize("name", ["lock", "unlock", "last_change", "changes_since"])
def test_field_with_old_method_name_is_user_data(name: str) -> None:
    obj = type("Odd", (TrackedAttr,), {"tracking_fields": (name,)})()
    assert obj._tracking_attributes_to_monitor == []
    value: TrackedDict[Any, Any] = TrackedDict()
    setattr(obj, name, value)
    assert obj.__dict__[name] is value
    assert obj._tracking_is_lockable_name(name)
    value["x"] = 1
    assert _last(obj).path == (name, "x")
    obj.tracking_lock()
    assert _locked(value)
    obj.tracking_unlock()
    assert not _locked(value)


@pytest.mark.parametrize("name", ["lock", "unlock", "last_change", "changes_since"])
def test_declared_old_name_field_is_unset_until_assigned(name: str) -> None:
    ns = {"tracking_fields": (name,)}
    cls = type("Odd", (TrackedAttr,), ns)
    obj = cls()
    assert name not in obj.__dict__
    with pytest.raises(KeyError):
        obj.tracking_get_original_value(name)
    obj.tracking_lock(name)
    obj.tracking_unlock(name)
    obj.tracking_lock()
    obj.tracking_unlock()
    setattr(obj, name, 5)
    assert obj.tracking_get_original_value(name) == 5


@pytest.mark.parametrize("name", ["lock", "unlock", "last_change", "changes_since"])
def test_added_old_name_attribute_is_monitored_by_value(name: str) -> None:
    obj = TrackedAttr()
    obj.tracking_add_attribute_to_monitor(name)  # not set yet: only registered
    assert obj._tracking_pending_monitor == {name}
    setattr(obj, name, "v")
    assert obj.tracking_get_original_value(name) == "v"
    other = TrackedAttr()
    setattr(other, name, 7)
    other.tracking_add_attribute_to_monitor(name)
    assert other.tracking_get_original_value(name) == 7


# ---- hooks ---------------------------------------------------------------------------------


def test_old_convert_hook_works_warns_once_at_class_definition() -> None:
    seen: list[object] = []
    with pytest.warns(DeprecationWarning, match="'_tracking_convert_item'") as rec:

        class Old(TrackedList):
            def _tracking_convert_item(self, value: object, location: object = "") -> object:
                seen.append(value)
                assert isinstance(value, int)
                return super()._tracking_convert_item(value * 2, location)

    assert len(rec) == 1
    assert _is_caller(rec[0].filename)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        lst = Old()
        lst.append(2)
        lst.extend([3])
        lst[0] = 5
        assert lst == [10, 6]
    assert seen == [2, 3, 5]
    assert Old.tracking_convert_item is Old._tracking_convert_item


def test_new_convert_hook_does_not_warn() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")

        class New(TrackedDict):
            def tracking_convert_item(self, value: object, location: object = "") -> object:
                return super().tracking_convert_item(str(value), location)

        d = New()
        d["a"] = 1
    assert d["a"] == "1"
    assert New._tracking_convert_item is New.tracking_convert_item


def test_old_in_base_new_in_subclass_and_reverse() -> None:
    with pytest.warns(DeprecationWarning):

        class OldBase(TrackedList):
            def _tracking_convert_item(self, value: object, location: object = "") -> object:
                return super()._tracking_convert_item(f"old:{value}", location)

    class NewSub(OldBase):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            return super().tracking_convert_item(f"new:{value}", location)

    assert NewSub([1])[0] == "old:new:1"
    assert NewSub._tracking_convert_item is NewSub.tracking_convert_item

    class NewBase(TrackedList):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            return super().tracking_convert_item(f"new:{value}", location)

    with pytest.warns(DeprecationWarning):

        class OldSub(NewBase):
            def _tracking_convert_item(self, value: object, location: object = "") -> object:
                return super()._tracking_convert_item(f"old:{value}", location)

    # The most derived definition runs first, and ``super()`` reaches the base's.
    assert OldSub([1])[0] == "new:old:1"


def test_both_spellings_in_one_class_new_wins() -> None:
    with pytest.warns(DeprecationWarning, match="old definition is ignored"):

        class Both(TrackedList):
            def _tracking_convert_item(self, value: object, location: object = "") -> object:
                return "old"

            def tracking_convert_item(self, value: object, location: object = "") -> object:
                return "new"

    assert Both([1])[0] == "new"
    assert Both._tracking_convert_item is Both.tracking_convert_item


def test_old_fields_and_record_init_names() -> None:
    with pytest.warns(DeprecationWarning) as rec:

        class Old(TrackedAttr):
            _tracking_fields = ("a",)
            _tracking_record_init = True

    assert len(rec) == 2
    assert all(_is_caller(r.filename) for r in rec)
    assert Old._tracking_declared_fields == ("a",)
    obj = Old()
    obj.a = 1
    assert obj.tracking_changes()[0].action == "init"
    assert Old.tracking_fields == ("a",)
    assert Old.tracking_record_init is True

    class New(TrackedAttr):
        tracking_fields = ("a",)

    assert New().tracking_changes() == []
    assert New._tracking_record_init is False
    assert getattr(New, "_tracking_fields") == ("a",)  # noqa: B009  # old spelling, kept in step


def test_old_fields_in_base_new_in_subclass_are_unioned() -> None:
    with pytest.warns(DeprecationWarning):

        class Base(TrackedAttr):
            _tracking_fields = ("a",)

    class Sub(Base):
        tracking_fields = ("b",)

    assert Sub._tracking_declared_fields == ("a", "b")


def test_record_init_is_inherited_from_parent_and_option() -> None:
    class Quiet(TrackedDict):
        tracking_record_init = False

    assert Quiet().tracking_changes() == []
    assert Quiet(tracking_record_init=True).tracking_changes()[0].action == "init"
    kid: TrackedDict[Any, Any] = TrackedDict(tracking_parent=Quiet())
    assert kid.tracking_changes() == []


# ---- the package never uses an old name -----------------------------------------------------


def test_ordinary_operations_raise_no_deprecation_warning() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        root: TrackedDict[Any, Any] = TrackedDict(tracking_auto_convert=True)
        root["l"] = [1, {"x": 2}]
        root["l"].append(3)
        root["d"] = {"n": {"m": 1}}
        root["d"]["n"]["m"] = 2
        root.tracking_lock()
        root.tracking_unlock()
        other: TrackedDict[Any, Any] = TrackedDict()
        root["other"] = other
        root.tracking_lock()
        root.tracking_unlock()
        child: TrackedList[Any] = TrackedList(tracking_parent=root, tracking_location="c")
        root.tracking_lock()
        root.tracking_detach_child(child)
        root.tracking_unlock()
        root.tracking_changes_since(None)
        root.tracking_last_change()
        clone = root.copy()
        clone["z"] = 1

        class Hero(TrackedAttr):
            tracking_fields: ClassVar[tuple[str, ...]] = ("hp", "bag")
            hp: int
            bag: dict[str, int]
            extra: list[int]

        hero = Hero(tracking_auto_convert=True)
        hero.hp = 1
        hero.bag = {"a": 1}
        hero.bag["b"] = 2
        hero.tracking_lock("hp")
        hero.tracking_unlock("hp")
        hero.tracking_lock()
        hero.tracking_unlock()
        hero.tracking_add_attribute_to_monitor("extra")
        hero.extra = [1]
        del hero.hp
        pickle.loads(pickle.dumps(root))
        copy.deepcopy(hero)
        copy.copy(root)


# ---- __all__ -------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "module",
    [
        "pydatatracker",
        "pydatatracker.observers",
        "pydatatracker.exporters",
        "pydatatracker.config",
    ],
)
def test_all_names_exist_and_are_unique(module: str) -> None:
    mod = importlib.import_module(module)
    names = mod.__all__
    assert len(names) == len(set(names))
    for name in names:
        assert hasattr(mod, name)


def test_public_functions_and_classes_of_modules_are_listed() -> None:
    for module in ("observers", "exporters", "config"):
        mod = importlib.import_module(f"pydatatracker.{module}")
        public = {
            n
            for n, v in vars(mod).items()
            if not n.startswith("_")
            and "__mutmut_" not in n  # the copies a mutation run adds
            and getattr(v, "__module__", None) == mod.__name__
            and (isinstance(v, type) or callable(v))
        }
        assert public <= set(mod.__all__), public - set(mod.__all__)


def test_conversion_override_flag_is_resolved_at_class_creation() -> None:
    assert TrackedList._tracking_overrides_conversion is False
    assert TrackedAttr._tracking_overrides_conversion is False
    with pytest.warns(DeprecationWarning):

        class Old(TrackedList):
            def _tracking_convert_item(self, value: object, location: object = "") -> object:
                return value

    class New(TrackedDict):
        def tracking_convert_item(self, value: object, location: object = "") -> object:
            return value

    class Plain(TrackedList):
        pass

    class Sub(Old):
        pass

    assert Old._tracking_overrides_conversion is True
    assert New._tracking_overrides_conversion is True
    assert Sub._tracking_overrides_conversion is True
    assert Plain._tracking_overrides_conversion is False


# -- plain mixins and user values -----------------------------------------------------------


def test_a_plain_mixin_with_the_old_hook_name_still_converts() -> None:
    class Doubling:
        def _tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            return super()._tracking_convert_item(value * 2, location)  # type: ignore[misc]

    with pytest.warns(
        DeprecationWarning, match="Doubling defines '_tracking_convert_item'"
    ) as seen:

        class Doubled(Doubling, TrackedDict):
            pass

    assert len(seen) == 1
    assert _is_caller(seen[0].filename)
    with warnings.catch_warnings():
        warnings.simplefilter("error")

        class Child(Doubled):  # the base already uses the new name: no second warning
            pass

    assert Doubled({"k": 2})["k"] == 4
    assert Child({"k": 2})["k"] == 4
    assert Doubled._tracking_overrides_conversion is True


def test_a_plain_mixin_below_a_new_definition_is_not_used() -> None:
    class Old:
        def _tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            return "old"

    class New(TrackedDict):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            return "new"

    class Both(New, Old):
        pass

    assert Both({"k": 1})["k"] == "new"


def test_plain_mixins_with_the_old_class_variables_still_work() -> None:
    class Fields:
        _tracking_fields = ("a",)

    class Quiet:
        _tracking_record_init = False

    with pytest.warns(DeprecationWarning, match="Fields defines '_tracking_fields'"):

        class Holder(Fields, TrackedAttr):
            pass

    with pytest.warns(DeprecationWarning, match="Quiet defines '_tracking_record_init'"):

        class Silent(Quiet, TrackedDict):
            pass

    holder = Holder()
    holder.a = 1
    holder.a = 2
    # As before, fields of a mixin do not turn the ``init`` entry off.
    assert [entry.action for entry in holder.tracking_changes()] == ["init", "update"]
    assert Silent().tracking_changes() == []


def test_an_attribute_write_never_hashes_the_value() -> None:
    class NoHash:
        def __hash__(self) -> int:
            raise RuntimeError("hashed")

    class Holder(TrackedAttr):
        tracking_fields = ("a",)

    holder = Holder()
    holder.a = NoHash()
    holder.a = 1
    holder.tracking_lock("a")
    assert holder.a == 1  # type: ignore[attr-defined]
