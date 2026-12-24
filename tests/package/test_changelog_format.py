"""Behavior tests for ChangeLogEntry formatting and helpers (issue #169)."""

import datetime
import os
import re
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from pydatatracker import ChangeLogEntry, TrackedDict
from pydatatracker.utils import changelog
from pydatatracker.utils.changelog import fix_header

_A36 = "a" * 36
_B37 = "b" * 37


def _pinned_entry(**overrides: object) -> ChangeLogEntry:
    kwargs: dict[str, object] = {
        "type": "update",
        "location": "loc-1",
        "action": "set",
        "sub_command": "sub",
        "method": "__setitem__",
        "passed_index": 3,
        "locked": False,
        "value": [f"line-{i:02d}" for i in range(12)],
        "data_pre_change": "before",
        "data_post_change": "after",
        "removed_items": ["gone"],
        "tree": "ignored",
        "note": ["a" * 30, "b" * 30, "c" * 30],
    }
    kwargs.update(overrides)
    entry = ChangeLogEntry("obj-1", capture_stack=False, actor="tester", **kwargs)
    return entry.replace(
        uuid="c" * 32,
        created_time=datetime.datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=datetime.UTC),
        tree=[
            {"type": "TrackedDict", "uuid": "t0", "location": "root"},
            {"type": "TrackedList", "uuid": "t1"},
            {"type": "TrackedDict", "uuid": "t2", "location": "k2"},
            {"type": "TrackedAttr", "uuid": "t3", "location": "k3"},
        ],
        stack=['File "a.py", line 1, in f', 'File "b.py", line 2, in g'],
    )


_TOP = [
    "Change UUID       : " + "c" * 32,
    "Object UUID       : obj-1",
    "Created Time      : 2026-01-02 03:04:05.000006+00:00",
    "Type              : update",
    "Actor             : tester",
    "Location          : loc-1",
    "Action            : set",
    "Sub Command       : sub",
    "Method            : __setitem__",
    "Passed Index      : 3",
    "Locked            : False",
    "Value             : ['line-00',",
    *[f"                  :  'line-{i:02d}'," for i in range(1, 10)],
    "                  : ...",
    "Data Pre Change   : 'before'",
    "Data Post Change  : 'after'",
    "Removed Items     : ['gone']",
]
_TREE = [
    "Tree              : TrackedDict(t0) root",
    "                  :   |-> TrackedList(t1)",
    "                  :       |-> TrackedDict(t2) k2",
    "                  :           |-> TrackedAttr(t3) k3",
]
_NOTE = [
    "Note              : ['aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',",
    "                  :  'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',",
    "                  :  'cccccccccccccccccccccccccccccc']",
]
_STACK = [
    "Stack             :",
    '                  File "a.py", line 1, in f',
    '                  File "b.py", line 2, in g',
]


def test_fix_header() -> None:
    assert fix_header("data_pre_change") == "Data Pre Change"
    assert fix_header("type") == "Type"


def test_default_capture_stack_and_width() -> None:
    entry = ChangeLogEntry("u", type="x")
    assert entry.stack
    assert entry.actor
    assert entry.header_column_width == 17


def test_find_relevant_actor_without_frames(monkeypatch: pytest.MonkeyPatch) -> None:
    entry = ChangeLogEntry("u", capture_stack=False, actor="x")
    monkeypatch.setattr(changelog, "inspect", types.SimpleNamespace(currentframe=lambda: None))
    assert entry.find_relevant_actor() == ""
    assert entry.get_stack() == []


def test_find_relevant_actor_all_frames_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    entry = ChangeLogEntry("u", capture_stack=False, actor="x")
    monkeypatch.setattr(changelog, "_IGNORE_IN_STACK", [""])
    assert entry.find_relevant_actor() == ""


def _recurse(entry: ChangeLogEntry, n: int) -> list[str]:
    if n == 0:
        return entry.get_stack()
    return _recurse(entry, n - 1)


def test_get_stack_depth_cap_and_format() -> None:
    entry = ChangeLogEntry("u", capture_stack=False, actor="x")
    stack = _recurse(entry, 40)
    assert len(stack) == 25
    for line in stack:
        assert isinstance(line, str)
        assert re.fullmatch(r'File "[^"]+", line \d+, in \S+', line)
    own = [line for line in stack if line.startswith(f'File "{__file__}"')]
    assert len(own) >= 20
    recursed = [line for line in own if line.endswith(", in _recurse")]
    assert len(recursed) >= 20


def test_eq_and_hash() -> None:
    entry = ChangeLogEntry("u", capture_stack=False, actor="x")
    assert (entry == object()) is False
    assert entry.__eq__(5) is False
    assert entry.__eq__(types.SimpleNamespace(uuid=entry.uuid)) is False
    assert hash(entry) == hash(entry.uuid)


def test_to_dict_exact() -> None:
    entry = ChangeLogEntry("obj-1", capture_stack=False, actor="tester", type="update").replace(
        uuid="c" * 32,
        created_time=datetime.datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=datetime.UTC),
        stack=["frame-a"],
        tree=[{"type": "TrackedDict", "uuid": "p"}],
    )
    assert entry.to_dict() == {
        "uuid": "c" * 32,
        "tracked_item_uuid": "obj-1",
        "created_time": "2026-01-02T03:04:05.000006+00:00",
        "actor": "tester",
        "path": [],
        "stack": ["frame-a"],
        "tree": [{"type": "TrackedDict", "uuid": "p"}],
        "extra": {"type": "update"},
    }


def test_format_data_attribute_lookup() -> None:
    entry = _pinned_entry()
    assert entry.format_data("actor", 10) == ["Actor             : tester"]


def test_format_data_literal_eval() -> None:
    entry = _pinned_entry(note="'abc'")
    assert entry.format_data("note", 10) == ["Note              : abc"]


def test_format_data_none_string_filtered() -> None:
    entry = _pinned_entry(note="'None'")
    assert entry.format_data("note", 10) == []


def test_format_data_empty_filtered() -> None:
    entry = _pinned_entry(note="")
    assert entry.format_data("note", 10) == []


def test_format_data_width_boundary() -> None:
    entry = _pinned_entry(note=repr([_A36, _B37]))
    assert len(entry.extra["note"]) == 81
    assert entry.format_data("note", 10) == [
        f"Note              : ['{_A36}',",
        f"                  :  '{_B37}']",
    ]


def test_format_data_exactly_n_lines() -> None:
    entry = _pinned_entry(note=repr(["a" * 30, "b" * 30, "c" * 30]))
    assert entry.format_data("note", 3) == _NOTE


def test_format_data_truncation() -> None:
    entry = _pinned_entry()
    assert entry.format_data("value", 4) == [
        "Value             : ['line-00',",
        "                  :  'line-01',",
        "                  :  'line-02',",
        "                  :  'line-03',",
        "                  : ...",
    ]


def test_format_detailed_golden() -> None:
    entry = _pinned_entry()
    assert entry.format_detailed(show_stack=True) == [*_TOP, *_TREE, *_NOTE, *_STACK]


def test_format_detailed_defaults() -> None:
    entry = _pinned_entry()
    assert entry.format_detailed() == [*_TOP, *_TREE, *_NOTE]


def test_format_detailed_root_without_location() -> None:
    entry = _pinned_entry().replace(tree=[{"type": "TrackedDict", "uuid": "t0"}])
    assert entry.format_detailed() == [
        *_TOP,
        "Tree              : TrackedDict(t0)",
        *_NOTE,
    ]


def test_format_detailed_stack_truncation() -> None:
    entry = _pinned_entry().replace(stack=[f"frame-{i:02d}" for i in range(45)])
    lines = entry.format_detailed(show_stack=True)
    idx = lines.index("Stack             :")
    assert lines[idx + 1 :] == [f"                  frame-{i:02d}" for i in range(5, 45)]


# --- caller-based actor and stack ---


@pytest.fixture
def skip_mutmut_frames(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip the frames of mutmut's wrappers, which stand between the package and its caller.

    A mutation run wraps every function of the package. In a normal run the wrapper module is
    not loaded and this does nothing.
    """
    wrapper = getattr(sys.modules.get("mutmut.mutation.trampoline"), "__file__", None)
    if wrapper is None:
        return
    is_package_file = changelog._is_package_file
    monkeypatch.setattr(
        changelog, "_is_package_file", lambda name: name == wrapper or is_package_file(name)
    )
    monkeypatch.setattr(changelog, "_IGNORE_IN_STACK", [wrapper])


def _mutate_from_named_function() -> ChangeLogEntry:
    d = TrackedDict(tracking_capture_stack=True)
    d["status"] = "ready"
    entry = d.tracking_last_change()
    assert entry is not None
    return entry


@pytest.mark.usefixtures("skip_mutmut_frames")
def test_actor_and_stack_are_the_caller_not_the_package() -> None:
    entry = _mutate_from_named_function()
    assert "_mutate_from_named_function" in entry.actor
    assert entry.stack[0] == entry.actor
    pkg = os.path.join("src", "pydatatracker") + os.sep
    assert not [line for line in entry.stack if pkg in line]


def test_stack_limit_counts_caller_frames_only() -> None:
    def deep(d: TrackedDict, n: int) -> None:
        if n == 0:
            d["k"] = 1
        else:
            deep(d, n - 1)

    d = TrackedDict(tracking_capture_stack=True)
    deep(d, 40)
    entry = d.tracking_last_change()
    assert entry is not None
    assert len(entry.stack) == 25


@pytest.mark.usefixtures("skip_mutmut_frames")
def test_file_with_package_name_in_path_is_not_skipped(tmp_path: Path) -> None:
    folder = tmp_path / "pydatatracker" / "src" / "pydatatracker"
    folder.mkdir(parents=True)
    script = folder / "user_code.py"
    script.write_text(
        "from pydatatracker import TrackedDict\n"
        "def business(d):\n    d['a'] = 1\n"
        "def run():\n    d = TrackedDict(tracking_capture_stack=True)\n"
        "    business(d)\n    return d.tracking_last_change()\n"
    )
    namespace: dict[str, Any] = {}
    exec(compile(script.read_text(), str(script), "exec"), namespace)
    entry = namespace["run"]()
    assert str(script) in entry.actor
    assert "in business" in entry.actor


@pytest.mark.usefixtures("skip_mutmut_frames")
def test_all_frames_in_package_falls_back_to_unfiltered(monkeypatch: pytest.MonkeyPatch) -> None:
    entry = ChangeLogEntry("u", capture_stack=False, actor="x")
    monkeypatch.setattr(changelog, "_is_package_file", lambda _name: True)
    stack = entry.get_stack()
    assert 0 < len(stack) <= 25
    assert "in test_all_frames_in_package" in entry.find_relevant_actor()
