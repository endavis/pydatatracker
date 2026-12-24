"""The full text and place of the warnings for deprecated names (#261)."""

import sys
import warnings
from typing import Any

import pytest

from pydatatracker import TrackedAttr, TrackedDict
from pydatatracker.types._deprecated import _WARNING_SKIPS

HERE = __file__


@pytest.fixture(autouse=True)
def _skip_wrapper(monkeypatch: pytest.MonkeyPatch) -> None:
    """Treat mutmut's wrapper as part of the package: a mutation run wraps every function."""
    wrapper = getattr(sys.modules.get("mutmut.mutation.trampoline"), "__file__", None)
    if wrapper is not None:
        monkeypatch.setattr(
            "pydatatracker.types._deprecated._WARNING_SKIPS", [*_WARNING_SKIPS, wrapper]
        )
        monkeypatch.setattr(
            "pydatatracker.types._trackbase._WARNING_SKIPS", [*_WARNING_SKIPS, wrapper]
        )


def only(caught: pytest.WarningsRecorder) -> str:
    """Return the text of the one warning, which must point at this file."""
    assert len(caught) == 1
    assert caught[0].category is DeprecationWarning
    assert caught[0].filename == HERE
    return str(caught[0].message)


def test_defining_an_old_hook_name_warns_at_the_class_statement() -> None:
    with pytest.warns(DeprecationWarning) as caught:

        class Old(TrackedDict[str, Any]):
            _tracking_record_init = False

    name = Old.__qualname__
    assert only(caught) == (
        f"{name} defines '_tracking_record_init', which is deprecated and will not be "
        "supported from 0.4.0; define 'tracking_record_init' instead."
    )
    assert Old.tracking_record_init is False


def test_defining_both_names_warns_that_the_old_one_is_ignored() -> None:
    with pytest.warns(DeprecationWarning) as caught:

        class Both(TrackedAttr):
            _tracking_fields = ("old",)
            tracking_fields = ("new",)

    assert only(caught) == (
        f"{Both.__qualname__} defines '_tracking_fields', which is deprecated and will not be "
        "supported from 0.4.0; define 'tracking_fields' instead. The old definition is ignored."
    )
    assert Both._tracking_declared_fields == ("new",)


def test_a_mixin_with_an_old_hook_name_is_named_and_used() -> None:
    class Mixin:
        def _tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            return f"mixin {value}"

    with pytest.warns(DeprecationWarning) as caught:

        class Mixed(Mixin, TrackedDict[str, Any]):
            pass

    assert only(caught) == (
        f"{Mixin.__qualname__} defines '_tracking_convert_item', which is deprecated and will "
        "not be supported from 0.4.0; define 'tracking_convert_item' instead."
    )

    class Derived(Mixed):
        def tracking_convert_item(self, value: Any, location: Any = "") -> Any:  # noqa: ANN401  # hook
            return super()._tracking_convert_item(value, location) + "!"

    assert Mixed(a=1) == {"a": "mixin 1"}
    assert Derived(a=1) == {"a": "mixin 1!"}


def test_overriding_an_old_method_name_warns_at_the_class_statement() -> None:
    with pytest.warns(DeprecationWarning) as caught:

        class Mine(TrackedDict[str, Any]):
            def lock(self) -> None: ...

    assert only(caught) == (
        f"{Mine.__qualname__} overrides 'lock', which is deprecated; the package calls "
        "'tracking_lock' and never 'lock', so this override is not called by it. "
        "Override 'tracking_lock' instead."
    )


def test_the_packages_own_old_methods_are_not_overrides() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")

        class Same(TrackedDict[str, Any]):
            lock = TrackedDict.lock
            unlock = "user data"  # type: ignore[assignment]

    assert Same.unlock == "user data"


def test_a_method_registered_as_an_old_name_is_not_a_field_value() -> None:
    from pydatatracker.types._deprecated import _deprecated_alias, _is_deprecated_alias

    def forwarding() -> None: ...

    assert not _is_deprecated_alias(forwarding)
    assert _deprecated_alias(forwarding) is forwarding
    assert _is_deprecated_alias(forwarding)
