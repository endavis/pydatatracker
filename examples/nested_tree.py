#!/usr/bin/env python3
"""Nested auto-convert tree: child changes reach the root, and an exporter writes them."""

import json
import tempfile
from pathlib import Path

from pydatatracker import TrackedDict
from pydatatracker.exporters import JsonLinesExporter


def main() -> None:
    """Change a nested value and read the exported change log back."""
    with tempfile.TemporaryDirectory() as directory:
        log_path = Path(directory) / "changes.jsonl"

        root = TrackedDict(
            {"service": {"ports": [80]}},
            tracking_auto_convert=True,
        )
        root.tracking_add_observer(JsonLinesExporter(log_path))

        # The nested dict and list were converted to tracked containers, so these
        # changes are reported through the root.
        root["service"]["ports"].append(443)
        root["service"]["name"] = "web"

        print("root log:", [entry.extra["action"] for entry in root.tracking_changes()])

        exported = [json.loads(line) for line in log_path.read_text().splitlines()]
        print("exported", len(exported), "entries")
        assert exported


if __name__ == "__main__":
    main()
