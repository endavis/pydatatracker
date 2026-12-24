"""Tests for exporter utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from pydatatracker import TrackedDict
from pydatatracker.exporters import HttpExporter, JsonLinesExporter, KafkaExporter, S3Exporter
from pydatatracker.utils.changelog import ChangeLogEntry


def _make_change() -> ChangeLogEntry:
    tracked = TrackedDict()
    tracked["foo"] = "bar"
    change = tracked.tracking_last_change()
    assert change is not None
    return change


def test_json_lines_exporter(tmp_path: Path) -> None:
    change = _make_change()
    exporter = JsonLinesExporter(tmp_path / "changes.jsonl")
    exporter(change)
    data = (tmp_path / "changes.jsonl").read_text().strip().splitlines()
    assert len(data) == 1
    assert json.loads(data[0])["extra"]["location"] == "foo"


def test_http_exporter_invokes_post(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    def fake_post(url: str, json: dict[str, Any] | None = None, **kwargs: object) -> None:
        captured["url"] = url
        captured["json"] = json

    exporter = HttpExporter(fake_post, "https://api.example.com/")
    exporter(_make_change())
    assert captured["url"] == "https://api.example.com/"
    assert captured["json"]["extra"]["location"] == "foo"


def test_s3_exporter(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class Client:
        def __init__(self) -> None:
            self.calls: list[dict[str, object]] = []

        def put_object(self, **kwargs: object) -> None:
            self.calls.append(kwargs)

    client = Client()
    exporter = S3Exporter(client, bucket="test", prefix="logs")
    exporter(_make_change())
    assert client.calls
    assert client.calls[0]["Bucket"] == "test"


def test_kafka_exporter() -> None:
    class Producer:
        def __init__(self) -> None:
            self.messages: list[tuple[str, bytes]] = []

        def send(self, topic: str, payload: bytes) -> None:
            self.messages.append((topic, payload))

    producer = Producer()
    exporter = KafkaExporter(producer, topic="changes")
    exporter(_make_change())
    assert producer.messages


def test_json_lines_exporter_creates_nested_parent_directories(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / "changes.jsonl"
    exporter = JsonLinesExporter(target)
    exporter(_make_change())
    assert len(target.read_text().splitlines()) == 1


class _S3Client:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def put_object(self, **kwargs: object) -> None:
        self.calls.append(kwargs)


def test_s3_exporter_exact_key_and_body() -> None:
    client = _S3Client()
    change = _make_change()
    S3Exporter(client, bucket="test", prefix="logs")(change)
    assert client.calls == [
        {
            "Bucket": "test",
            "Key": f"logs/{change.uuid}.json",
            "Body": json.dumps(change.to_dict()).encode("utf-8"),
        }
    ]


def test_s3_exporter_default_prefix() -> None:
    client = _S3Client()
    change = _make_change()
    S3Exporter(client, bucket="b")(change)
    assert client.calls[0]["Key"] == f"changes/{change.uuid}.json"


@pytest.mark.parametrize("prefix", ["inboX", "inboX/"])
def test_s3_exporter_prefix_normalization_keeps_trailing_capital_x(prefix: str) -> None:
    client = _S3Client()
    change = _make_change()
    S3Exporter(client, bucket="b", prefix=prefix)(change)
    assert client.calls[0]["Key"] == f"inboX/{change.uuid}.json"


def test_kafka_exporter_exact_topic_and_payload() -> None:
    class Producer:
        def __init__(self) -> None:
            self.messages: list[tuple[str, bytes]] = []

        def send(self, topic: str, payload: bytes) -> None:
            self.messages.append((topic, payload))

    producer = Producer()
    change = _make_change()
    KafkaExporter(producer, topic="changes")(change)
    assert producer.messages == [("changes", json.dumps(change.to_dict()).encode("utf-8"))]
