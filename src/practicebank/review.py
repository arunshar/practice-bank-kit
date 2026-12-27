"""Spaced repetition: a log of attempts, and the date on which each question is due again.

The log is a CSV file in the bank's root. Git ignores it, because it is a personal record.
The due date is computed from the log each time, so the log is the only state.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from practicebank.bank import Bank, BankError

LOG_NAME = "reviews.csv"
FIELDS = ("date", "id", "result", "minutes", "note")
RESULTS = ("solved", "slow", "missed")
# Days until the next review, by the current step of a question.
INTERVALS = (1, 3, 7, 14, 30, 60)


@dataclass(frozen=True)
class Attempt:
    day: date
    question_id: str
    result: str
    minutes: int | None = None
    note: str = ""


@dataclass(frozen=True)
class Due:
    question_id: str
    day: date
    last_result: str


def log_path(bank: Bank) -> Path:
    return bank.root / LOG_NAME


def add_attempt(bank: Bank, attempt: Attempt) -> None:
    """Append one attempt to the log, and create the log when it does not exist."""
    path = log_path(bank)
    is_new = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        if is_new:
            writer.writerow(FIELDS)
        minutes = "" if attempt.minutes is None else attempt.minutes
        writer.writerow([attempt.day.isoformat(), attempt.question_id, attempt.result, minutes, attempt.note])


def read_attempts(bank: Bank) -> list[Attempt]:
    """Read the log. Raise BankError with the line number when a row is not valid."""
    path = log_path(bank)
    if not path.exists():
        return []
    attempts = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            try:
                if row["result"] not in RESULTS:
                    raise ValueError(f"unknown result {row['result']!r}")
                minutes = int(row["minutes"]) if row["minutes"] else None
                day = date.fromisoformat(row["date"])
                attempts.append(Attempt(day, row["id"], row["result"], minutes, row["note"] or ""))
            except (KeyError, TypeError, ValueError) as exc:
                raise BankError(f"{path.name} line {reader.line_num} is not valid: {exc}") from None
    return attempts


def schedule(attempts: Iterable[Attempt]) -> list[Due]:
    """Return the next review of each question, with the earliest date first.

    A solved attempt moves the question one step up, a slow one leaves it on its step, and a
    missed one sends it back to the first step."""
    step: dict[str, int] = {}
    due: dict[str, Due] = {}
    for attempt in sorted(attempts, key=lambda a: a.day):
        current = step.get(attempt.question_id, -1)
        if attempt.result == "solved":
            current = min(current + 1, len(INTERVALS) - 1)
        elif attempt.result == "slow":
            current = max(current, 0)
        else:
            current = 0
        step[attempt.question_id] = current
        next_day = attempt.day + timedelta(days=INTERVALS[current])
        due[attempt.question_id] = Due(attempt.question_id, next_day, attempt.result)
    return sorted(due.values(), key=lambda d: (d.day, d.question_id))
