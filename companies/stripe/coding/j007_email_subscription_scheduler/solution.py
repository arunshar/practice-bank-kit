"""Email subscription scheduler with plan changes and renewals."""
from __future__ import annotations

import heapq
from typing import Any, Mapping, NamedTuple, Sequence

CHANGED_TITLE = "Changed"
RENEWED_TITLE = "Renewed"


class Email(NamedTuple):
    """One sent email: the day, the title, the user's name and the plan shown."""

    day: int
    title: str
    name: str
    plan: str


# Same-day priorities. Smaller numbers are handled first.
_PLAN_CHANGE, _RENEWAL, _NOTIFICATION = 0, 1, 2

# Version of a "start" email. It does not depend on the end date, so it never goes stale.
_ALWAYS_VALID = -1


class _User:
    """Mutable state of one subscription."""

    def __init__(self, index: int, name: str, plan: str, start: int, end: int) -> None:
        self.index = index  # position in user_accounts
        self.name = name
        self.plan = plan
        self.start = start
        self.end = end
        self.version = 0  # goes up by one at each renewal

    def is_active(self, day: int) -> bool:
        return self.start <= day <= self.end


def _field(record: Mapping[str, Any], key: str) -> Any:
    if key not in record:
        raise ValueError(f"missing field {key!r} in {record!r}")
    return record[key]


def _integer(record: Mapping[str, Any], key: str, minimum: int) -> int:
    value = _field(record, key)
    if type(value) is not int or value < minimum:  # type() also rejects booleans
        raise ValueError(f"{key} must be an integer of at least {minimum}, got {value!r}")
    return value


def _text(record: Mapping[str, Any], key: str) -> str:
    value = _field(record, key)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string, got {value!r}")
    return value


def _load_users(user_accounts: Sequence[Mapping[str, Any]]) -> tuple[list[_User], dict[str, _User]]:
    users: list[_User] = []
    by_name: dict[str, _User] = {}
    for account in user_accounts:
        start = _integer(account, "account_date", 0)
        end = start + _integer(account, "duration", 0)
        user = _User(len(users), _text(account, "name"), _text(account, "plan"), start, end)
        if user.name in by_name:
            raise ValueError(f"repeated user name {user.name!r}")
        users.append(user)
        by_name[user.name] = user
    return users, by_name


def _load_schedule(send_schedule: Mapping[Any, str]) -> list[tuple[int | None, str]]:
    """Turn each key into an offset from the end date, with None for "start"."""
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


def email_timeline(
    user_accounts: Sequence[Mapping[str, Any]],
    send_schedule: Mapping[Any, str],
    changes: Sequence[Mapping[str, Any]] = (),
    early: str = "skip",
) -> list[Email]:
    """Return every email as an Email record, in the order it is sent.

    Order within a day: "Changed" emails, then "Renewed" emails (both in the order
    of changes), then scheduled emails by user order and then schedule order.
    A change outside the user's active period (account date to current end date,
    both included) is skipped. After a renewal on day d, emails that depend on the
    end date are sent only on days after d.
    early="skip" drops a scheduled email dated before the account date.
    early="clamp" sends that email on the account date.
    Raise ValueError for bad input. The arguments are not modified.
    """
    if early not in ("skip", "clamp"):
        raise ValueError(f"early must be 'skip' or 'clamp', got {early!r}")
    users, by_name = _load_users(user_accounts)
    rules = _load_schedule(send_schedule)

    # Every event is (day, priority, order, rule index, version), all integers.
    # "order" is the change index for a change and the user index for a notification.
    events: list[tuple[int, int, int, int, int]] = []

    for index, change in enumerate(changes):
        if _text(change, "name") not in by_name:
            raise ValueError(f"change for unknown user {change['name']!r}")
        day = _integer(change, "change_date", 0)
        if ("new_plan" in change) == ("extension" in change):
            raise ValueError("a change needs exactly one of new_plan and extension")
        if "new_plan" in change:
            _text(change, "new_plan")
            events.append((day, _PLAN_CHANGE, index, 0, 0))
        else:
            _integer(change, "extension", 1)
            events.append((day, _RENEWAL, index, 0, 0))

    for user in users:
        for rule_index, (offset, _) in enumerate(rules):
            if offset is None:
                events.append((user.start, _NOTIFICATION, user.index, rule_index, _ALWAYS_VALID))
                continue
            day = user.end + offset
            if day < user.start:
                if early == "skip":
                    continue
                day = user.start
            events.append((day, _NOTIFICATION, user.index, rule_index, user.version))

    heapq.heapify(events)
    sent: list[Email] = []
    while events:
        day, priority, order, rule_index, version = heapq.heappop(events)

        if priority == _NOTIFICATION:
            user = users[order]
            if version in (_ALWAYS_VALID, user.version):  # otherwise the end date has moved
                sent.append(Email(day, rules[rule_index][1], user.name, user.plan))
            continue

        change = changes[order]
        user = by_name[change["name"]]
        if not user.is_active(day):
            continue
        if priority == _PLAN_CHANGE:
            user.plan = change["new_plan"]
            sent.append(Email(day, CHANGED_TITLE, user.name, user.plan))
            continue

        user.end += change["extension"]
        user.version += 1  # every pending end-based email of this user is now stale
        sent.append(Email(day, RENEWED_TITLE, user.name, user.plan))
        for new_rule, (offset, _) in enumerate(rules):
            if offset is not None and user.end + offset > day:
                heapq.heappush(
                    events,
                    (user.end + offset, _NOTIFICATION, user.index, new_rule, user.version),
                )
    return sent


def format_timeline(emails: Sequence[Email], aligned: bool = False) -> list[str]:
    """Return one output line per email, in the given order.

    A line is "<day>: [<title>] Subscription for <name> (<plan>)". With
    aligned=True, spaces after the colon make every title start in one column.
    """
    labels = [f"{email.day}:" for email in emails]
    width = max(map(len, labels), default=0) if aligned else 0
    return [
        f"{label:<{width}} [{email.title}] Subscription for {email.name} ({email.plan})"
        for label, email in zip(labels, emails)
    ]


def send_emails(
    user_accounts: Sequence[Mapping[str, Any]],
    send_schedule: Mapping[Any, str],
    changes: Sequence[Mapping[str, Any]] = (),
) -> None:
    """Print the email timeline, one unaligned line per email."""
    for line in format_timeline(email_timeline(user_accounts, send_schedule, changes)):
        print(line)
