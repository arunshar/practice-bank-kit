from __future__ import annotations

from datetime import date, timedelta

import pytest

from practicebank.bank import BankError
from practicebank.review import FIELDS, INTERVALS, Attempt, add_attempt, log_path, read_attempts, schedule

DAY = date(2030, 1, 1)


def due_after(*results: str) -> int:
    attempts = [Attempt(DAY + timedelta(days=i), "c001", r) for i, r in enumerate(results)]
    return (schedule(attempts)[0].day - attempts[-1].day).days


def test_schedule_steps():
    assert due_after("solved") == INTERVALS[0]
    assert due_after("solved", "solved", "solved") == INTERVALS[2]
    assert due_after("slow") == INTERVALS[0]
    assert due_after("solved", "solved", "slow") == INTERVALS[1]
    assert due_after("solved", "solved", "missed") == INTERVALS[0]
    assert due_after(*["solved"] * 20) == INTERVALS[-1]


def test_schedule_sorts_by_due_date_and_accepts_unsorted_input():
    plan = schedule([Attempt(DAY + timedelta(days=9), "b", "missed"), Attempt(DAY, "a", "missed")])
    assert [d.question_id for d in plan] == ["a", "b"]


def test_log_round_trip(bank):
    assert read_attempts(bank) == []
    first = Attempt(DAY, "c001", "solved", 20, 'a note, with "quotes"')
    second = Attempt(DAY, "c002", "missed")
    add_attempt(bank, first)
    add_attempt(bank, second)
    assert read_attempts(bank) == [first, second]
    assert log_path(bank).read_text().splitlines()[0] == ",".join(FIELDS)


@pytest.mark.parametrize("row", ["2030-13-01,c001,solved,,", "2030-01-01,c001,great,,", "2030-01-01,c001"])
def test_bad_row_names_the_line(bank, row):
    log_path(bank).write_text(",".join(FIELDS) + "\n" + row + "\n")
    with pytest.raises(BankError, match="line 2"):
        read_attempts(bank)
