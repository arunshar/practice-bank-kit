"""In-memory database of records, in four levels, with both reported forms of level 4.

- Database: levels 1 to 3. Its methods return Python values (None, bool, str, list of tuples).
- BackupDatabase: level 4 as BACKUP and RESTORE.
- LookBackDatabase: level 4 as GET_WHEN.
- run_commands: the assessment interface, with command arrays in and result strings out.
"""
from __future__ import annotations

from bisect import bisect_right

_ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- validation helpers
def _check_text(**named: str) -> None:
    """Reject any argument that is not a string. The empty string is allowed."""
    for label, value in named.items():
        if not isinstance(value, str):
            raise ValueError(f"{label} must be a string, got {value!r}")


def _check_int(label: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer of at least {minimum}, got {value!r}")


# ---------------------------------------------------------------- levels 1 to 3
class Database:
    """Levels 1 to 3. Every call carries a timestamp that is larger than the one before it."""

    def __init__(self, alive_at_expiry: bool = False) -> None:
        """Start empty. alive_at_expiry says whether a field is still visible at exactly ts + ttl."""
        self._alive_at_expiry = alive_at_expiry
        self._now = -1
        # key -> field -> (value, expiry). None as the expiry means that the value stays.
        self._records: dict[str, dict[str, tuple[str, int | None]]] = {}

    # Public methods validate first and move the clock last, so a rejected call changes nothing.
    def _tick(self, ts: int) -> None:
        _check_int("ts", ts, 0)
        if ts <= self._now:
            raise ValueError(f"timestamp {ts} is not later than {self._now}")
        self._now = ts

    def _expired(self, expiry: int | None, time: int) -> bool:
        """The one expiry rule. Every read, scan, backup and look-back calls it."""
        if expiry is None:
            return False
        return time > expiry if self._alive_at_expiry else time >= expiry

    def _current(self, key: str, field: str) -> str | None:
        """Return the visible value at the current time, or None."""
        value, expiry = self._records.get(key, {}).get(field, (None, None))
        return None if self._expired(expiry, self._now) else value

    def _live_fields(self, key: str) -> dict[str, tuple[str, int | None]]:
        """Drop the expired fields of one record and return the ones that are left."""
        fields = self._records.get(key)
        if fields is None:
            return {}
        # Collect the names first, because a dictionary cannot shrink while it is looped over.
        for name in [f for f, (_, expiry) in fields.items() if self._expired(expiry, self._now)]:
            del fields[name]
        if not fields:
            del self._records[key]
        return fields

    def _log(self, key: str, field: str, value: str | None, expiry: int | None) -> None:
        """Do nothing here. Every completed change calls this, and LookBackDatabase overrides it."""

    def _write(self, key: str, field: str, value: str, expiry: int | None) -> None:
        self._records.setdefault(key, {})[field] = (value, expiry)
        self._log(key, field, value, expiry)

    def _remove(self, key: str, field: str) -> None:
        del self._records[key][field]
        if not self._records[key]:
            del self._records[key]
        self._log(key, field, None, None)

    # ---- level 1
    def set(self, ts: int, key: str, field: str, value: str) -> None:
        """Store a value that never expires, and replace any earlier value and lifetime."""
        _check_text(key=key, field=field, value=value)
        self._tick(ts)
        self._write(key, field, value, None)

    def get(self, ts: int, key: str, field: str) -> str | None:
        """Return the value of the field, or None when it is missing or expired."""
        _check_text(key=key, field=field)
        self._tick(ts)
        return self._current(key, field)

    def delete(self, ts: int, key: str, field: str) -> bool:
        """Return True when a visible field was removed, and False when it was missing or expired."""
        _check_text(key=key, field=field)
        self._tick(ts)
        if self._current(key, field) is None:
            return False
        self._remove(key, field)
        return True

    def compare_and_set(self, ts: int, key: str, field: str, expected: str, new_value: str) -> bool:
        """Write new_value, without a lifetime, only when the visible value equals expected.

        Return True on an update and False otherwise. A missing field equals nothing, not even "".
        """
        _check_text(key=key, field=field, expected=expected, new_value=new_value)
        self._tick(ts)
        if self._current(key, field) != expected:  # None never equals a string
            return False
        self._write(key, field, new_value, None)
        return True

    def compare_and_delete(self, ts: int, key: str, field: str, expected: str) -> bool:
        """Remove the field only when its visible value equals expected. Return whether it was removed."""
        _check_text(key=key, field=field, expected=expected)
        self._tick(ts)
        if self._current(key, field) != expected:
            return False
        self._remove(key, field)
        return True

    # ---- level 2
    def scan(self, ts: int, key: str) -> list[tuple[str, str]]:
        """Return every visible (field, value) pair of the record, ordered by field name."""
        return self.scan_by_prefix(ts, key, "")

    def scan_by_prefix(self, ts: int, key: str, prefix: str) -> list[tuple[str, str]]:
        """Return the visible pairs whose field name starts with prefix, ordered by field name."""
        _check_text(key=key, prefix=prefix)
        self._tick(ts)
        fields = self._live_fields(key)
        return sorted((f, value) for f, (value, _) in fields.items() if f.startswith(prefix))

    # ---- level 3
    def set_with_ttl(self, ts: int, key: str, field: str, value: str, ttl: int) -> None:
        """Store a value that lives for ttl milliseconds, and replace any earlier value and lifetime."""
        _check_text(key=key, field=field, value=value)
        _check_int("ttl", ttl, 1)
        self._tick(ts)
        self._write(key, field, value, ts + ttl)


# ---------------------------------------------------------------- level 4, backup rotation
class BackupDatabase(Database):
    """Level 4, first rotation: back up and restore the whole database."""

    def __init__(self, alive_at_expiry: bool = False) -> None:
        """Start empty and without backups."""
        super().__init__(alive_at_expiry)
        self._backup_times: list[int] = []
        # Each snapshot maps key -> field -> (value, remaining lifetime or None).
        self._snapshots: list[dict[str, dict[str, tuple[str, int | None]]]] = []

    def backup(self, ts: int) -> None:
        """Save the visible contents. The saved lifetimes stand still until a restore."""
        self._tick(ts)
        snapshot = {}
        for key in list(self._records):  # a list, because a record can disappear in the loop
            fields = self._live_fields(key)
            if fields:
                snapshot[key] = {f: (value, None if expiry is None else expiry - ts)
                                 for f, (value, expiry) in fields.items()}
        self._backup_times.append(ts)
        self._snapshots.append(snapshot)

    def restore(self, ts: int, at_ts: int) -> bool:
        """Replace all contents with the latest backup that was made at or before at_ts.

        Return True on success. Return False and keep the contents when no such backup exists.
        An at_ts after ts is allowed and selects the latest backup.
        A restored field has the lifetime that it had left at the backup, counted from ts.
        """
        _check_int("at_ts", at_ts, 0)
        self._tick(ts)
        count = bisect_right(self._backup_times, at_ts)
        if count == 0:
            return False
        # Build new dictionaries, so later writes cannot change the stored snapshot.
        self._records = {
            key: {f: (value, None if left is None else ts + left) for f, (value, left) in fields.items()}
            for key, fields in self._snapshots[count - 1].items()
        }
        return True


# ---------------------------------------------------------------- level 4, look-back rotation
class LookBackDatabase(Database):
    """Level 4, second rotation: read one field as it was at an earlier time."""

    def __init__(self, alive_at_expiry: bool = False) -> None:
        """Start empty."""
        super().__init__(alive_at_expiry)
        # (key, field) -> change times, and in parallel (value, expiry). None as the value marks
        # a deletion. The log is separate from the records, so dropping expired fields is safe.
        self._times: dict[tuple[str, str], list[int]] = {}
        self._versions: dict[tuple[str, str], list[tuple[str | None, int | None]]] = {}

    def _log(self, key: str, field: str, value: str | None, expiry: int | None) -> None:
        self._times.setdefault((key, field), []).append(self._now)
        self._versions.setdefault((key, field), []).append((value, expiry))

    def get_when(self, ts: int, key: str, field: str, at_ts: int) -> str | None:
        """Return the value that the field had at time at_ts, or None when none was visible then.

        An at_ts of 0 is special and gives the same answer as get at time ts.
        """
        _check_text(key=key, field=field)
        _check_int("at_ts", at_ts, 0)
        _check_int("ts", ts, 0)
        if at_ts > ts:
            raise ValueError("at_ts must not be later than ts")
        self._tick(ts)
        if at_ts == 0:
            return self._current(key, field)
        count = bisect_right(self._times.get((key, field), []), at_ts)
        if count == 0:
            return None
        value, expiry = self._versions[(key, field)][count - 1]
        # An expired version hides the older ones, so there is no search further back.
        return None if self._expired(expiry, at_ts) else value


# ---------------------------------------------------------------- command interface
def _parse_int(text: str) -> int:
    """Accept only the ten ASCII digits. int() alone would also take "+5", " 5" and "1_0"."""
    if not text or not set(text) <= _ASCII_DIGITS:
        raise ValueError(f"expected a non-negative integer, got {text!r}")
    return int(text)


def _render(result: None | bool | str | list[tuple[str, str]]) -> str:
    """Turn a method result into the string that the harness expects."""
    if result is None:
        return ""
    if isinstance(result, bool):
        return "true" if result else "false"
    if isinstance(result, str):
        return result
    return ", ".join(f"{field}({value})" for field, value in result)


# Command -> (method name, argument kinds after the timestamp: "s" is text and "i" is an integer).
_COMMANDS = {
    "SET": ("set", "sss"),
    "GET": ("get", "ss"),
    "GET_AT": ("get", "ss"),
    "DELETE": ("delete", "ss"),
    "DELETE_AT": ("delete", "ss"),
    "COMPARE_AND_SET": ("compare_and_set", "ssss"),
    "COMPARE_AND_DELETE": ("compare_and_delete", "sss"),
    "SCAN": ("scan", "s"),
    "SCAN_AT": ("scan", "s"),
    "SCAN_BY_PREFIX": ("scan_by_prefix", "ss"),
    "SET_WITH_TTL": ("set_with_ttl", "sssi"),
    "SET_AT_WITH_TTL": ("set_with_ttl", "sssi"),
}
_ROTATIONS = {
    "backup": (BackupDatabase, {**_COMMANDS, "BACKUP": ("backup", ""), "RESTORE": ("restore", "i")}),
    "look_back": (LookBackDatabase, {**_COMMANDS, "GET_WHEN": ("get_when", "ssi")}),
}


def run_commands(commands: list[list[str]], rotation: str = "backup",
                 alive_at_expiry: bool = False) -> list[str]:
    """Run the commands in order on a new database and return one result string for each.

    rotation is "backup" (BACKUP and RESTORE exist) or "look_back" (GET_WHEN exists).
    Raise ValueError for an unknown rotation, an unknown command or bad arguments.
    """
    if rotation not in _ROTATIONS:
        raise ValueError(f"unknown rotation {rotation!r}")
    database_class, table = _ROTATIONS[rotation]
    database = database_class(alive_at_expiry)
    results = []
    for command in commands:
        if not command or not all(isinstance(part, str) for part in command):
            raise ValueError(f"a command is a non-empty list of strings, got {command!r}")
        name, *args = command
        if name not in table:
            raise ValueError(f"unknown command {name!r}")
        method, kinds = table[name]
        kinds = "i" + kinds  # every command starts with its timestamp
        if len(args) != len(kinds):
            raise ValueError(f"{name} takes {len(kinds)} arguments, got {len(args)}")
        values = [_parse_int(arg) if kind == "i" else arg for kind, arg in zip(kinds, args)]
        results.append(_render(getattr(database, method)(*values)))
    return results
