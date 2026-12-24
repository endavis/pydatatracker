#!/usr/bin/env python3
"""Quick start: track changes to a dict and collect them with an observer."""

from pydatatracker import ChangeCollector, TrackedDict, tracking_actor


def main() -> None:
    """Record two changes and print what was logged."""
    payload = TrackedDict()
    collector = ChangeCollector()
    payload.tracking_add_observer(collector)

    with tracking_actor("importer"):
        payload["status"] = "ready"
    payload["status"] = "done"

    for entry in payload.tracking_changes():
        print(entry.extra["action"])

    last = payload.tracking_last_change()
    assert last is not None
    print("last action:", last.extra["action"])
    print("observer saw", len(collector.as_list()), "entries")


if __name__ == "__main__":
    main()
