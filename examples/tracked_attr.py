#!/usr/bin/env python3
"""A TrackedAttr subclass with declared fields, plus lock and unlock."""

from pydatatracker import TrackedAttr


class Account(TrackedAttr):
    """Monitors ``owner`` and ``balance`` from their first assignment."""

    tracking_fields = ("owner", "balance")

    def __init__(self) -> None:
        super().__init__()
        self.owner = "ann"
        self.balance = 0


def main() -> None:
    """Change a declared field, then show that a locked object refuses writes."""
    account = Account()
    print("entries after construction:", len(account.tracking_changes()))

    account.balance = 5
    print("actions:", [entry.extra["action"] for entry in account.tracking_changes()])

    account.tracking_lock()
    try:
        account.balance = 10
    except RuntimeError:
        print("locked: write refused, balance is still", account.balance)
    account.tracking_unlock()

    account.balance = 10
    print("unlocked: balance is", account.balance)


if __name__ == "__main__":
    main()
