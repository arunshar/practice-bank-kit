"""Email subscription scheduler.

The scheduler is an event simulation. Every change and every scheduled email is
an event on a min-heap, and the events are handled in time order, so each email
shows the plan and follows the end date that are current when it goes out.
With N events the simulation takes O(N log N) time and O(N) space.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Any, Mapping, NamedTuple, Sequence

CHANGED_TITLE = "Changed"
RENEWED_TITLE = "Renewed"


class Email(NamedTuple):
    """One sent email: the day, the title, the user's name and the plan shown."""

    day: int
    title: str
    name: str
    plan: str


# Changes take effect before the scheduled emails of the same day.
_CHANGE, _SCHEDULED = 0, 1


@dataclass
class _Subscription:
    index: int
    name: str
    plan: str
    start: int
    end: int


def _require(record: Mapping[str, Any], key: str) -> Any:
    if key not in record:
        raise ValueError(f"missing field {key!r} in {record!r}")
    return record[key]


def _require_int(record: Mapping[str, Any], key: str, minimum: int) -> int:
    value = _require(record, key)
    if type(value) is not int or value < minimum:
        raise ValueError(f"{key} must be an integer >= {minimum}, got {value!r}")
    return value


def _require_str(record: Mapping[str, Any], key: str) -> str:
    value = _require(record, key)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string, got {value!r}")
    return value


def _parse_users(user_accounts: Sequence[Mapping[str, Any]]) -> dict[str, _Subscription]:
    subscriptions: dict[str, _Subscription] = {}
    for index, account in enumerate(user_accounts):
        name = _require_str(account, "name")
        if name in subscriptions:
            raise ValueError(f"duplicate user name {name!r}")
        start = _require_int(account, "account_date", 0)
        end = start + _require_int(account, "duration", 0)
        subscriptions[name] = _Subscription(index, name, _require_str(account, "plan"), start, end)
    return subscriptions


def _parse_schedule(send_schedule: Mapping[Any, str]) -> list[tuple[int | None, str]]:
    """Return (offset from the end date, title) pairs. The offset of "start" is None."""
    rules: list[tuple[int | None, str]] = []
    for key, title in send_schedule.items():
        if key == "start":
            rules.append((None, title))
        elif key == "end":
            rules.append((0, title))
        elif type(key) is int:
            rules.append((key, title))
        else:
            raise ValueError(f"unknown schedule key {key!r}")
    return rules


def _check_change(change: Mapping[str, Any], subscriptions: Mapping[str, _Subscription]) -> int:
    """Validate one change and return its day."""
    name = _require_str(change, "name")
    if name not in subscriptions:
        raise ValueError(f"change for unknown user {name!r}")
    if ("new_plan" in change) == ("extension" in change):
        raise ValueError("a change needs exactly one of new_plan and extension")
    if "new_plan" in change:
        _require_str(change, "new_plan")
    else:
        _require_int(change, "extension", 1)
    return _require_int(change, "change_date", 0)


def email_timeline(
    user_accounts: Sequence[Mapping[str, Any]],
    send_schedule: Mapping[Any, str],
    changes: Sequence[Mapping[str, Any]] = (),
    early: str = "skip",
) -> list[Email]:
    """Return every email as an Email record, in the order it is sent.

    A change outside the user's active period is skipped. early="skip" drops a
    scheduled email dated before the account date, and early="clamp" sends it on
    the account date. Raise ValueError for bad input.
    """
    if early not in ("skip", "clamp"):
        raise ValueError(f"early must be 'skip' or 'clamp', got {early!r}")
    subscriptions = _parse_users(user_accounts)
    by_index = list(subscriptions.values())
    rules = _parse_schedule(send_schedule)

    # Each event is (day, kind, change index or user index, rule index).
    events: list[tuple[int, int, int, int]] = []
    for index, change in enumerate(changes):
        events.append((_check_change(change, subscriptions), _CHANGE, index, 0))
    for sub in by_index:
        for rule_index, (offset, _) in enumerate(rules):
            day = sub.start if offset is None else sub.end + offset
            if day < sub.start:
                if early == "skip":
                    continue
                day = sub.start
            events.append((day, _SCHEDULED, sub.index, rule_index))
    heapq.heapify(events)

    sent: list[Email] = []
    while events:
        day, kind, index, rule_index = heapq.heappop(events)
        if kind == _SCHEDULED:
            sub = by_index[index]
            sent.append(Email(day, rules[rule_index][1], sub.name, sub.plan))
            continue

        change = changes[index]
        sub = subscriptions[change["name"]]
        if not sub.start <= day <= sub.end:
            continue
        if "new_plan" in change:
            sub.plan = change["new_plan"]
            sent.append(Email(day, CHANGED_TITLE, sub.name, sub.plan))
            continue

        sub.end += change["extension"]
        sent.append(Email(day, RENEWED_TITLE, sub.name, sub.plan))
        # Replace this user's pending end-based emails with ones for the new end date.
        events = [
            event for event in events
            if event[1] == _CHANGE or event[2] != sub.index or rules[event[3]][0] is None
        ]
        for new_rule, (offset, _) in enumerate(rules):
            if offset is not None and sub.end + offset >= day:
                events.append((sub.end + offset, _SCHEDULED, sub.index, new_rule))
        heapq.heapify(events)
    return sent


def format_timeline(emails: Sequence[Email], aligned: bool = False) -> list[str]:
    """Return one line per email. aligned=True pads the day labels to one width."""
    labels = [f"{email.day}:" for email in emails]
    width = max(map(len, labels), default=0) if aligned else 0
    return [
        f"{label.ljust(width)} [{email.title}] Subscription for {email.name} ({email.plan})"
        for label, email in zip(labels, emails)
    ]


def send_emails(
    user_accounts: Sequence[Mapping[str, Any]],
    send_schedule: Mapping[Any, str],
    changes: Sequence[Mapping[str, Any]] = (),
) -> None:
    """Print every email in the order it goes out."""
    for line in format_timeline(email_timeline(user_accounts, send_schedule, changes)):
        print(line)
