"""Tests for observer configuration loading."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pydatatracker import TrackedDict
from pydatatracker.config import load_observers_from_json


def test_load_observers_from_json(tmp_path: Path) -> None:
    config = [
        {"type": "change_collector", "options": {"capacity": 5}},
        {
            "type": "filtered",
            "observer": {"type": "json_file", "options": {"path": str(tmp_path / "log.jsonl")}},
            "options": {"actions": ["add"]},
        },
    ]
    cfg_path = tmp_path / "observers.json"
    cfg_path.write_text(json.dumps(config))

    observers = load_observers_from_json(cfg_path)
    tracked = TrackedDict()
    for observer in observers:
        tracked.tracking_add_observer(observer)

    tracked["foo"] = "bar"
    assert (tmp_path / "log.jsonl").read_text()


def test_load_observers_from_json_rejects_non_list(tmp_path: Path) -> None:
    cfg_path = tmp_path / "observers.json"
    cfg_path.write_text(json.dumps({"type": "change_collector"}))
    with pytest.raises(ValueError, match=r"^config file must contain a list of observers$"):
        load_observers_from_json(cfg_path)


def test_load_observers_from_json_reads_utf8(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The file is read as UTF-8, whatever the locale encoding is."""
    target = tmp_path / "log \u00e9.jsonl"
    cfg_path = tmp_path / "observers.json"
    cfg_path.write_bytes(
        json.dumps(
            [{"type": "json_file", "options": {"path": str(target)}}], ensure_ascii=False
        ).encode("utf-8")
    )
    real_read_text = Path.read_text
    encodings: list[str | None] = []

    def spy(self: Path, encoding: str | None = None, errors: str | None = None) -> str:
        encodings.append(encoding)
        return real_read_text(self, encoding="utf-8", errors=errors)

    monkeypatch.setattr(Path, "read_text", spy)

    (observer,) = load_observers_from_json(cfg_path)
    tracked = TrackedDict()
    tracked.tracking_add_observer(observer)
    tracked["k"] = 1

    assert encodings == ["utf-8"]
    assert target.exists()
