"""r006: schedule future-dated employee changes in an HR system.

HRSystem is the base problem plus the follow-ups (backdating, retries, a feed of due changes).
SalarySchedule is the salary-only API form, with update, cancel and correction.
Both keep all data in SQLite, so nothing lives only in memory.
"""
from __future__ import annotations

import json
import sqlite3
import string
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from typing import Any

FIELDS = ("manager", "department", "salary", "title")
PAY_TYPES = ("annual", "hourly")
_MAX_INTEGER = 2**63 - 1  # the largest integer that a SQLite or BIGINT column holds


class NotFoundError(Exception):
    """Raise this when an employee, a submission or a salary change does not exist."""


class ConflictError(ValueError):
    """Raise this for a duplicate, a reused key with new input, or a stale version."""


class NotEditableError(ValueError):
    """Raise this when a salary change is in a state that the request does not allow."""


# ---------------------------------------------------------------- shared helpers

def _require_date(value: Any, name: str) -> str:
    """Return the ISO text of a plain date. ISO text sorts in calendar order."""
    # datetime is a subclass of date, so isinstance would let a time of day through.
    if type(value) is not date:
        raise ValueError(f"{name} must be a datetime.date")
    return value.isoformat()


def _require_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-blank string")
    return value


def _require_money(value: Any, name: str) -> int:
    # bool is a subclass of int, so True would otherwise pass as 1 cent.
    if type(value) is not int or not 0 < value <= _MAX_INTEGER:
        raise ValueError(f"{name} must be a positive integer in minor units")
    return value


def _require_employment(hire_date: Any, termination_date: Any) -> tuple[str, str | None]:
    hired = _require_date(hire_date, "hire_date")
    if termination_date is None:
        return hired, None
    ended = _require_date(termination_date, "termination_date")
    if ended < hired:
        raise ValueError("termination_date is before hire_date")
    return hired, ended


def _require_employed(employee: sqlite3.Row, day: str) -> None:
    """Both limits are inclusive: the hire date and the termination date are allowed."""
    if day < employee["hire_date"]:
        raise ValueError("effective_date is before the hire date")
    if employee["termination_date"] is not None and day > employee["termination_date"]:
        raise ValueError("effective_date is after the termination date")


class _Database:
    """A SQLite connection with explicit transactions."""

    def __init__(self, path: str, schema: str) -> None:
        self.connection = sqlite3.connect(path, timeout=30, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(schema)

    @contextmanager
    def transaction(self, mode: str) -> Iterator[sqlite3.Connection]:
        """IMMEDIATE takes the write lock before the first read, so a check stays true until
        the write. DEFERRED gives several reads one consistent snapshot."""
        self.connection.execute(f"BEGIN {mode}")
        try:
            yield self.connection
        except BaseException:
            self.connection.execute("ROLLBACK")
            raise
        self.connection.execute("COMMIT")

    def close(self) -> None:
        self.connection.close()


# ---------------------------------------------------------------- base problem

_HR_SCHEMA = """
CREATE TABLE IF NOT EXISTS Employee (
    employee_id TEXT PRIMARY KEY,
    hire_date TEXT NOT NULL,
    termination_date TEXT,
    manager TEXT, department TEXT NOT NULL, salary INTEGER NOT NULL, title TEXT NOT NULL
);
-- One row per changed field. Rows are only ever inserted.
CREATE TABLE IF NOT EXISTS EmployeeHistory (
    submission_id INTEGER NOT NULL,
    employee_id TEXT NOT NULL REFERENCES Employee(employee_id),
    field TEXT NOT NULL,
    new_value TEXT NOT NULL,          -- JSON, so that "no manager" is the text null
    effective_date TEXT NOT NULL,
    idempotency_key TEXT,
    PRIMARY KEY (submission_id, field),
    UNIQUE (idempotency_key, field)
);
CREATE INDEX IF NOT EXISTS history_as_of
    ON EmployeeHistory (employee_id, field, effective_date, submission_id);
CREATE INDEX IF NOT EXISTS history_by_day ON EmployeeHistory (effective_date);
"""


class HRSystem:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._db = _Database(db_path, _HR_SCHEMA)

    def close(self) -> None:
        self._db.close()

    def add_employee(self, employee_id: str, hire_date: date, department: str, salary: int,
                     title: str, manager: str | None = None,
                     termination_date: date | None = None) -> None:
        """Store an employee with the values that hold from the hire date."""
        _require_text(employee_id, "employee_id")
        hired, ended = _require_employment(hire_date, termination_date)
        values = {"manager": manager, "department": department, "salary": salary, "title": title}
        with self._db.transaction("IMMEDIATE") as db:
            if db.execute("SELECT 1 FROM Employee WHERE employee_id = ?", (employee_id,)).fetchone():
                raise ConflictError("the employee already exists")
            self._check_changes(db, employee_id, values)
            db.execute("INSERT INTO Employee VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (employee_id, hired, ended, manager, department, salary, title))

    def schedule_change(self, employee_id: str, changes: dict[str, Any], effective_date: date,
                        today: date, *, allow_past: bool = False,
                        idempotency_key: str | None = None) -> int:
        """Return the submission number. A later submission has a larger number."""
        day = _require_date(effective_date, "effective_date")
        now = _require_date(today, "today")
        if idempotency_key is not None:
            _require_text(idempotency_key, "idempotency_key")
        with self._db.transaction("IMMEDIATE") as db:
            employee = self._employee(db, employee_id)
            # Check the shape first, because the retry comparison below reads the dict.
            self._check_changes(db, employee_id, changes)
            if idempotency_key is not None:
                earlier = db.execute("SELECT * FROM EmployeeHistory WHERE idempotency_key = ?",
                                     (idempotency_key,)).fetchall()
                if earlier:
                    same = (earlier[0]["employee_id"] == employee_id
                            and earlier[0]["effective_date"] == day
                            and {r["field"]: json.loads(r["new_value"]) for r in earlier} == changes)
                    if not same:
                        raise ConflictError("the idempotency key was used with other input")
                    # This comes before the check on today, so a retry after midnight still works.
                    return earlier[0]["submission_id"]
            if day <= now and not allow_past:
                raise ValueError("effective_date must be after today")
            _require_employed(employee, day)
            submission_id = db.execute(
                "SELECT COALESCE(MAX(submission_id), 0) + 1 FROM EmployeeHistory").fetchone()[0]
            db.executemany(
                "INSERT INTO EmployeeHistory VALUES (?, ?, ?, ?, ?, ?)",
                [(submission_id, employee_id, field, json.dumps(value), day, idempotency_key)
                 for field, value in changes.items()])
            return submission_id

    def state_as_of(self, employee_id: str, on_date: date,
                    known_through: int | None = None) -> dict[str, Any] | None:
        """Return the four field values in force on a date, or None when not employed that day."""
        day = _require_date(on_date, "on_date")
        if known_through is None:
            known_through = _MAX_INTEGER
        elif type(known_through) is not int or not 0 <= known_through <= _MAX_INTEGER:
            raise ValueError("known_through must be a submission number or 0")
        with self._db.transaction("DEFERRED") as db:
            employee = self._employee(db, employee_id)
            try:
                _require_employed(employee, day)
            except ValueError:
                return None
            return {field: self._value_on(db, employee, field, day, known_through)
                    for field in FIELDS}

    def history(self, employee_id: str, today: date) -> list[dict[str, Any]]:
        """Return one entry per effective date, earliest first, for the History tab."""
        now = _require_date(today, "today")
        with self._db.transaction("DEFERRED") as db:
            self._employee(db, employee_id)
            rows = db.execute("SELECT * FROM EmployeeHistory WHERE employee_id = ? "
                              "ORDER BY effective_date, submission_id", (employee_id,)).fetchall()
        entries = []
        for (day, _), (changes, submission_ids) in _merge_rows(rows).items():
            entries.append({"effective_date": date.fromisoformat(day),
                            "status": "scheduled" if day > now else "effective",
                            "changes": changes,
                            "submission_ids": submission_ids})
        return entries

    def due_changes(self, after: date, through: date) -> list[tuple[date, str, dict[str, Any]]]:
        """Return (effective date, employee id, changes) for after < effective date <= through."""
        low, high = _require_date(after, "after"), _require_date(through, "through")
        if low > high:
            raise ValueError("after must not be later than through")
        rows = self._db.connection.execute(
            "SELECT * FROM EmployeeHistory WHERE effective_date > ? AND effective_date <= ? "
            "ORDER BY effective_date, employee_id, submission_id", (low, high)).fetchall()
        return [(date.fromisoformat(day), employee_id, changes)
                for (day, employee_id), (changes, _) in _merge_rows(rows).items()]

    def retroactive_effect(self, submission_id: int, today: date) -> dict[str, dict[str, Any]]:
        """Return, for each field, the past period whose value this submission replaced."""
        now = _require_date(today, "today")
        if type(submission_id) is not int or not 0 < submission_id <= _MAX_INTEGER:
            raise ValueError("submission_id must be a positive integer")
        effect: dict[str, dict[str, Any]] = {}
        with self._db.transaction("DEFERRED") as db:
            rows = db.execute("SELECT * FROM EmployeeHistory WHERE submission_id = ?",
                              (submission_id,)).fetchall()
            if not rows:
                raise NotFoundError("no such submission")
            employee = self._employee(db, rows[0]["employee_id"])
            start = rows[0]["effective_date"]
            last = min(now, employee["termination_date"] or now)
            for row in rows:
                before = self._value_on(db, employee, row["field"], start, submission_id - 1)
                after = json.loads(row["new_value"])
                if start > last or before == after:
                    continue
                # The new value holds until the next change of this field that was already known.
                following = db.execute(
                    "SELECT MIN(effective_date) FROM EmployeeHistory WHERE employee_id = ? "
                    "AND field = ? AND effective_date > ? AND submission_id < ?",
                    (row["employee_id"], row["field"], start, submission_id)).fetchone()[0]
                end = date.fromisoformat(last)
                if following is not None and following <= last:
                    end = date.fromordinal(date.fromisoformat(following).toordinal() - 1)
                effect[row["field"]] = {"first_day": date.fromisoformat(start), "last_day": end,
                                        "before": before, "after": after}
        return effect

    @staticmethod
    def _employee(db: sqlite3.Connection, employee_id: str) -> sqlite3.Row:
        _require_text(employee_id, "employee_id")
        row = db.execute("SELECT * FROM Employee WHERE employee_id = ?", (employee_id,)).fetchone()
        if row is None:
            raise NotFoundError("no such employee")
        return row

    @staticmethod
    def _value_on(db: sqlite3.Connection, employee: sqlite3.Row, field: str, day: str,
                  known_through: int) -> Any:
        """The latest effective date wins, and the later submission breaks a tie on the date."""
        row = db.execute(
            "SELECT new_value FROM EmployeeHistory WHERE employee_id = ? AND field = ? "
            "AND effective_date <= ? AND submission_id <= ? "
            "ORDER BY effective_date DESC, submission_id DESC LIMIT 1",
            (employee["employee_id"], field, day, known_through)).fetchone()
        return employee[field] if row is None else json.loads(row["new_value"])

    @staticmethod
    def _check_changes(db: sqlite3.Connection, employee_id: str, changes: Any) -> None:
        if not isinstance(changes, dict) or not changes:
            raise ValueError("changes must name at least one field")
        for field, value in changes.items():
            if field not in FIELDS:
                raise ValueError(f"unknown field: {field!r}")
            if field == "salary":
                _require_money(value, "salary")
            elif field != "manager":
                _require_text(value, field)
            elif value is not None:
                _require_text(value, "manager")
                if value == employee_id:
                    raise ValueError("an employee cannot be their own manager")
                if not db.execute("SELECT 1 FROM Employee WHERE employee_id = ?",
                                  (value,)).fetchone():
                    raise ValueError("the manager does not exist")


def _merge_rows(rows: list[sqlite3.Row]) -> dict[tuple[str, str], tuple[dict[str, Any], list[int]]]:
    """Group rows by (day, employee). Rows arrive in submission order, so a later row for the
    same field overwrites the earlier one and other fields stay."""
    merged: dict[tuple[str, str], tuple[dict[str, Any], list[int]]] = {}
    for row in rows:
        changes, ids = merged.setdefault((row["effective_date"], row["employee_id"]), ({}, []))
        changes[row["field"]] = json.loads(row["new_value"])
        if not ids or ids[-1] != row["submission_id"]:
            ids.append(row["submission_id"])
    return merged


# ---------------------------------------------------------------- salary-only API

_SALARY_SCHEMA = """
CREATE TABLE IF NOT EXISTS SalaryEmployee (
    employee_id TEXT PRIMARY KEY, hire_date TEXT NOT NULL, termination_date TEXT
);
CREATE TABLE IF NOT EXISTS SalaryChange (
    change_id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id TEXT NOT NULL REFERENCES SalaryEmployee(employee_id),
    amount INTEGER NOT NULL CHECK (amount > 0),
    currency TEXT NOT NULL,
    pay_type TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('active', 'cancelled', 'superseded')),
    version INTEGER NOT NULL DEFAULT 1,
    supersedes_id INTEGER REFERENCES SalaryChange(change_id)
);
-- At most one active change per employee and day. It also serves the lookup by date.
CREATE UNIQUE INDEX IF NOT EXISTS one_active_change_per_day
    ON SalaryChange (employee_id, effective_date) WHERE state = 'active';
CREATE TABLE IF NOT EXISTS SalaryRequest (
    idempotency_key TEXT PRIMARY KEY, request TEXT NOT NULL, response TEXT NOT NULL
);
-- The audit trail. A publisher can read the same rows as an outbox.
CREATE TABLE IF NOT EXISTS SalaryEvent (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT, change_id INTEGER NOT NULL,
    action TEXT NOT NULL, actor TEXT NOT NULL, version INTEGER NOT NULL
);
"""


class SalarySchedule:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._db = _Database(db_path, _SALARY_SCHEMA)

    def close(self) -> None:
        self._db.close()

    def add_employee(self, employee_id: str, hire_date: date,
                     termination_date: date | None = None) -> None:
        """Store the employment dates of a new employee."""
        _require_text(employee_id, "employee_id")
        hired, ended = _require_employment(hire_date, termination_date)
        try:
            self._db.connection.execute("INSERT INTO SalaryEmployee VALUES (?, ?, ?)",
                                        (employee_id, hired, ended))
        except sqlite3.IntegrityError:
            raise ConflictError("the employee already exists") from None

    def create(self, employee_id: str, amount: int, currency: str, pay_type: str,
               effective_date: date, today: date, actor: str,
               idempotency_key: str | None = None) -> dict[str, Any]:
        """Return the new change. The effective date is today or later."""
        now = _require_date(today, "today")
        _require_text(employee_id, "employee_id")
        _require_text(actor, "actor")
        values = self._checked(amount, currency, pay_type, effective_date)
        if idempotency_key is not None:
            _require_text(idempotency_key, "idempotency_key")
        request = json.dumps([employee_id, *values])
        with self._db.transaction("IMMEDIATE") as db:
            employee = self._employee(db, employee_id)
            if idempotency_key is not None:
                stored = db.execute("SELECT * FROM SalaryRequest WHERE idempotency_key = ?",
                                    (idempotency_key,)).fetchone()
                if stored is not None:
                    if stored["request"] != request:
                        raise ConflictError("the idempotency key was used with other input")
                    return self._decode(stored["response"])
            if values[3] < now:
                raise ValueError("effective_date must not be before today")
            _require_employed(employee, values[3])
            change_id = self._insert(db, employee_id, values, None)
            self._log(db, change_id, "created", actor)
            result = self._view(self._change(db, change_id), now)
            if idempotency_key is not None:
                db.execute("INSERT INTO SalaryRequest VALUES (?, ?, ?)",
                           (idempotency_key, request,
                            json.dumps(result, default=date.isoformat)))
            return result

    def update(self, change_id: int, expected_version: int, today: date, actor: str, *,
               amount: int | None = None, currency: str | None = None,
               pay_type: str | None = None, effective_date: date | None = None) -> dict[str, Any]:
        """Return the change after the edit. Only a change that is still scheduled can be edited."""
        now = _require_date(today, "today")
        _require_text(actor, "actor")
        if amount is currency is pay_type is effective_date is None:
            raise ValueError("name at least one value to update")
        with self._db.transaction("IMMEDIATE") as db:
            row = self._require_editable(db, change_id, expected_version, now, "scheduled")
            values = self._merged(row, amount, currency, pay_type, effective_date)
            if values[3] <= now:
                raise ValueError("a scheduled change must stay after today")
            _require_employed(self._employee(db, row["employee_id"]), values[3])
            try:
                db.execute("UPDATE SalaryChange SET amount = ?, currency = ?, pay_type = ?, "
                           "effective_date = ?, version = version + 1 WHERE change_id = ?",
                           (*values, change_id))
            except sqlite3.IntegrityError:
                raise ConflictError("another change holds that effective date") from None
            self._log(db, change_id, "updated", actor)
            return self._view(self._change(db, change_id), now)

    def cancel(self, change_id: int, expected_version: int, today: date, actor: str) -> dict[str, Any]:
        """Return the cancelled change. Only a change that is still scheduled can be cancelled."""
        now = _require_date(today, "today")
        _require_text(actor, "actor")
        with self._db.transaction("IMMEDIATE") as db:
            self._require_editable(db, change_id, expected_version, now, "scheduled")
            self._set_state(db, change_id, "cancelled")
            self._log(db, change_id, "cancelled", actor)
            return self._view(self._change(db, change_id), now)

    def correct(self, change_id: int, expected_version: int, today: date, actor: str, *,
                amount: int | None = None, currency: str | None = None,
                pay_type: str | None = None) -> dict[str, Any]:
        """Return the new change that replaces one already in effect, on the same date."""
        now = _require_date(today, "today")
        _require_text(actor, "actor")
        if amount is currency is pay_type is None:
            raise ValueError("name at least one value to correct")
        with self._db.transaction("IMMEDIATE") as db:
            row = self._require_editable(db, change_id, expected_version, now, "effective")
            values = self._merged(row, amount, currency, pay_type, None)
            # Free the date first, because the unique index allows one active row per day.
            self._set_state(db, change_id, "superseded")
            new_id = self._insert(db, row["employee_id"], values, change_id)
            self._log(db, change_id, "superseded", actor)
            self._log(db, new_id, "created", actor)
            return self._view(self._change(db, new_id), now)

    def salary_on(self, employee_id: str, on_date: date) -> dict[str, Any] | None:
        """Return amount, currency and pay_type in force on a date, or None when there is none."""
        day = _require_date(on_date, "on_date")
        with self._db.transaction("DEFERRED") as db:
            employee = self._employee(db, employee_id)
            try:
                _require_employed(employee, day)
            except ValueError:
                return None
            row = db.execute(
                "SELECT amount, currency, pay_type FROM SalaryChange WHERE employee_id = ? "
                "AND state = 'active' AND effective_date <= ? "
                "ORDER BY effective_date DESC LIMIT 1", (employee_id, day)).fetchone()
        return None if row is None else dict(row)

    def timeline(self, employee_id: str, today: date,
                 include_inactive: bool = False) -> list[dict[str, Any]]:
        """Return the past and scheduled changes, earliest effective date first."""
        now = _require_date(today, "today")
        with self._db.transaction("DEFERRED") as db:
            self._employee(db, employee_id)
            rows = db.execute("SELECT * FROM SalaryChange WHERE employee_id = ? "
                              "AND (state = 'active' OR ?) ORDER BY effective_date, change_id",
                              (employee_id, bool(include_inactive))).fetchall()
        return [self._view(row, now) for row in rows]

    def events(self, change_id: int) -> list[tuple[str, str, int]]:
        """Return (action, actor, version) for each step of a change, oldest first."""
        with self._db.transaction("DEFERRED") as db:
            self._change(db, change_id)
            rows = db.execute("SELECT action, actor, version FROM SalaryEvent "
                              "WHERE change_id = ? ORDER BY event_id", (change_id,)).fetchall()
        return [tuple(row) for row in rows]

    @staticmethod
    def _checked(amount: Any, currency: Any, pay_type: Any, day: Any) -> tuple[int, str, str, str]:
        _require_money(amount, "amount")
        if (not isinstance(currency, str) or len(currency) != 3
                or any(c not in string.ascii_uppercase for c in currency)):
            raise ValueError("currency must be three capital ASCII letters")
        if pay_type not in PAY_TYPES:
            raise ValueError("unknown pay_type")
        return amount, currency, pay_type, _require_date(day, "effective_date")

    def _merged(self, row: sqlite3.Row, amount: Any, currency: Any, pay_type: Any,
                day: Any) -> tuple[int, str, str, str]:
        """Fill every value that the caller left out from the stored row, then validate."""
        return self._checked(row["amount"] if amount is None else amount,
                             row["currency"] if currency is None else currency,
                             row["pay_type"] if pay_type is None else pay_type,
                             date.fromisoformat(row["effective_date"]) if day is None else day)

    @staticmethod
    def _employee(db: sqlite3.Connection, employee_id: str) -> sqlite3.Row:
        _require_text(employee_id, "employee_id")
        row = db.execute("SELECT * FROM SalaryEmployee WHERE employee_id = ?",
                         (employee_id,)).fetchone()
        if row is None:
            raise NotFoundError("no such employee")
        return row

    @staticmethod
    def _change(db: sqlite3.Connection, change_id: int) -> sqlite3.Row:
        if type(change_id) is not int or not 0 < change_id <= _MAX_INTEGER:
            raise ValueError("change_id must be a positive integer")
        row = db.execute("SELECT * FROM SalaryChange WHERE change_id = ?", (change_id,)).fetchone()
        if row is None:
            raise NotFoundError("no such salary change")
        return row

    def _require_editable(self, db: sqlite3.Connection, change_id: int, expected_version: int,
                          now: str, wanted_status: str) -> sqlite3.Row:
        # True == 1 in Python, so a loose comparison would accept True as version 1.
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        row = self._change(db, change_id)
        if self._status(row, now) != wanted_status:
            raise NotEditableError(f"the change is {self._status(row, now)}, not {wanted_status}")
        if row["version"] != expected_version:
            raise ConflictError("the change was edited since you read it")
        return row

    @staticmethod
    def _insert(db: sqlite3.Connection, employee_id: str, values: tuple[int, str, str, str],
                supersedes_id: int | None) -> int:
        try:
            cursor = db.execute(
                "INSERT INTO SalaryChange (employee_id, amount, currency, pay_type, "
                "effective_date, state, supersedes_id) VALUES (?, ?, ?, ?, ?, 'active', ?)",
                (employee_id, *values, supersedes_id))
        except sqlite3.IntegrityError:
            raise ConflictError("another change holds that effective date") from None
        return cursor.lastrowid

    @staticmethod
    def _set_state(db: sqlite3.Connection, change_id: int, state: str) -> None:
        db.execute("UPDATE SalaryChange SET state = ?, version = version + 1 WHERE change_id = ?",
                   (state, change_id))

    @staticmethod
    def _log(db: sqlite3.Connection, change_id: int, action: str, actor: str) -> None:
        db.execute("INSERT INTO SalaryEvent (change_id, action, actor, version) "
                   "SELECT change_id, ?, ?, version FROM SalaryChange WHERE change_id = ?",
                   (action, actor, change_id))

    @staticmethod
    def _status(row: sqlite3.Row, now: str) -> str:
        """An active row is scheduled or effective by its date alone, so no job flips a flag."""
        if row["state"] != "active":
            return row["state"]
        return "scheduled" if row["effective_date"] > now else "effective"

    def _view(self, row: sqlite3.Row, now: str) -> dict[str, Any]:
        return {"change_id": row["change_id"], "employee_id": row["employee_id"],
                "amount": row["amount"], "currency": row["currency"], "pay_type": row["pay_type"],
                "effective_date": date.fromisoformat(row["effective_date"]),
                "status": self._status(row, now), "version": row["version"],
                "supersedes_id": row["supersedes_id"]}

    @staticmethod
    def _decode(response: str) -> dict[str, Any]:
        result = json.loads(response)
        result["effective_date"] = date.fromisoformat(result["effective_date"])
        return result
