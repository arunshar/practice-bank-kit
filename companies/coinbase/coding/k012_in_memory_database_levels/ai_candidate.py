"""In-memory record database, built up in four levels.

`BasicDatabase` covers levels 1 and 2. `TimedDatabase` adds timestamps and expiry.
Level 4 comes in two forms: `SnapshotDatabase` backs up and restores the whole database,
and `HistoryDatabase` reads one field as it was at an earlier time.

Each stored value carries the absolute time at which it expires, so no timer is needed
and every read can decide on its own whether a value is still visible.
"""
from __future__ import annotations

from bisect import bisect_right
from typing import NamedTuple


def _require_name(label: str, value: str) -> None:
    """Raise ValueError unless value is a non-empty string."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _require_string(label: str, value: str) -> None:
    """Raise ValueError unless value is a string. The empty string is allowed."""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a string, got {value!r}")


def _require_int(label: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a real integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer of at least {minimum}, got {value!r}")


class _Cell(NamedTuple):
    """A stored value and the first time at which it is gone (None means never)."""

    value: str
    expires_at: int | None = None

    def visible_at(self, time: int) -> bool:
        return self.expires_at is None or time < self.expires_at


class _Version(NamedTuple):
    """One entry in the history of a field. A deletion has no value."""

    time: int
    value: str | None
    expires_at: int | None = None


class BasicDatabase:
    """Levels 1 and 2: string values addressed by key and field."""

    def __init__(self) -> None:
        self._records: dict[str, dict[str, str]] = {}

    def set(self, key: str, field: str, value: str) -> None:
        """Store the value and replace the old one."""
        _require_name("key", key)
        _require_name("field", field)
        _require_string("value", value)
        self._records.setdefault(key, {})[field] = value

    def get(self, key: str, field: str) -> str | None:
        """Return the value, or None when it is missing."""
        _require_name("key", key)
        _require_name("field", field)
        return self._records.get(key, {}).get(field)

    def delete(self, key: str, field: str) -> bool:
        """Remove the field and return True, or return False when there is nothing to remove."""
        _require_name("key", key)
        _require_name("field", field)
        fields = self._records.get(key)
        if fields is None or field not in fields:
            return False
        del fields[field]
        if not fields:
            del self._records[key]
        return True

    def scan(self, key: str) -> list[tuple[str, str]]:
        """Return all (field, value) pairs of the key, ordered by field name."""
        return self.scan_by_prefix(key, "")

    def scan_by_prefix(self, key: str, prefix: str) -> list[tuple[str, str]]:
        """Return the pairs whose field name starts with prefix, ordered by field name."""
        _require_name("key", key)
        _require_string("prefix", prefix)
        fields = self._records.get(key, {})
        return [(name, fields[name]) for name in sorted(fields) if name.startswith(prefix)]


class TimedDatabase:
    """Level 3: every call carries a timestamp, and a value can have a lifetime."""

    def __init__(self) -> None:
        self._clock = 0
        self._records: dict[str, dict[str, _Cell]] = {}

    def _advance(self, timestamp: int) -> None:
        """Validate the timestamp and move the clock to it."""
        _require_int("timestamp", timestamp, 0)
        if timestamp < self._clock:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._clock}")
        self._clock = timestamp

    def _purge(self, key: str) -> dict[str, _Cell]:
        """Drop the expired fields of one key and return the visible ones."""
        fields = self._records.get(key, {})
        for name in [n for n, cell in fields.items() if not cell.visible_at(self._clock)]:
            del fields[name]
        if not fields:
            self._records.pop(key, None)
        return fields

    def _record_change(self, key: str, field: str, value: str | None, expires_at: int | None) -> None:
        """Hook that runs after every change. Subclasses can override it."""

    def _write(self, key: str, field: str, cell: _Cell) -> None:
        self._records.setdefault(key, {})[field] = cell
        self._record_change(key, field, cell.value, cell.expires_at)

    def set(self, timestamp: int, key: str, field: str, value: str) -> None:
        """Store a value that never expires."""
        _require_name("key", key)
        _require_name("field", field)
        _require_string("value", value)
        self._advance(timestamp)
        self._write(key, field, _Cell(value))

    def set_with_ttl(self, timestamp: int, key: str, field: str, value: str, ttl: int) -> None:
        """Store a value that is visible for ttl time units, starting at timestamp."""
        _require_name("key", key)
        _require_name("field", field)
        _require_string("value", value)
        _require_int("ttl", ttl, 1)
        self._advance(timestamp)
        self._write(key, field, _Cell(value, timestamp + ttl))

    def get(self, timestamp: int, key: str, field: str) -> str | None:
        """Return the visible value of the field, or None."""
        _require_name("key", key)
        _require_name("field", field)
        self._advance(timestamp)
        cell = self._records.get(key, {}).get(field)
        if cell is None or not cell.visible_at(timestamp):
            return None
        return cell.value

    def delete(self, timestamp: int, key: str, field: str) -> bool:
        """Remove the field and return True, or return False when there is nothing to remove."""
        _require_name("key", key)
        _require_name("field", field)
        self._advance(timestamp)
        fields = self._records.get(key)
        if fields is None or field not in fields:
            return False
        del fields[field]
        if not fields:
            del self._records[key]
        self._record_change(key, field, None, None)
        return True

    def scan(self, timestamp: int, key: str) -> list[tuple[str, str]]:
        """Return the visible (field, value) pairs of the key, ordered by field name."""
        return self.scan_by_prefix(timestamp, key, "")

    def scan_by_prefix(self, timestamp: int, key: str, prefix: str) -> list[tuple[str, str]]:
        """Return the visible pairs whose field name starts with prefix, ordered by field name."""
        _require_name("key", key)
        _require_string("prefix", prefix)
        self._advance(timestamp)
        fields = self._purge(key)
        return [(name, fields[name].value) for name in sorted(fields) if name.startswith(prefix)]

    def scan_records(self, timestamp: int, key_prefix: str) -> list[tuple[str, list[tuple[str, str]]]]:
        """Return (key, visible pairs) for each matching key with a visible field, ordered by key."""
        _require_string("key_prefix", key_prefix)
        self._advance(timestamp)
        records = []
        for key in sorted(k for k in self._records if k.startswith(key_prefix)):
            fields = self._purge(key)
            if fields:
                records.append((key, [(name, fields[name].value) for name in sorted(fields)]))
        return records


class SnapshotDatabase(TimedDatabase):
    """Level 4, first form: back up and restore the whole database."""

    def __init__(self) -> None:
        super().__init__()
        self._backup_times: list[int] = []
        self._backups: list[dict[str, dict[str, _Cell]]] = []

    def backup(self, timestamp: int) -> int:
        """Save the visible contents and return the number of keys that were saved."""
        self._advance(timestamp)
        for key in list(self._records):
            self._purge(key)
        self._backup_times.append(timestamp)
        self._backups.append(self._records.copy())
        return len(self._records)

    def restore(self, timestamp: int, timestamp_to_restore: int) -> bool:
        """Bring back the latest backup made at or before timestamp_to_restore.

        Each restored value keeps the lifetime that it had left at the time of the backup.
        Return False and change nothing when no such backup exists.
        """
        _require_int("timestamp_to_restore", timestamp_to_restore, 0)
        _require_int("timestamp", timestamp, 0)
        if timestamp_to_restore > timestamp:
            raise ValueError("timestamp_to_restore must not be later than timestamp")
        self._advance(timestamp)
        index = bisect_right(self._backup_times, timestamp_to_restore) - 1
        if index < 0:
            return False
        elapsed = timestamp - self._backup_times[index]
        self._records = {
            key: {
                name: _Cell(value, None if expires_at is None else expires_at + elapsed)
                for name, (value, expires_at) in fields.items()
            }
            for key, fields in self._backups[index].items()
        }
        return True


class HistoryDatabase(TimedDatabase):
    """Level 4, second form: read one field as it was at an earlier time."""

    def __init__(self) -> None:
        super().__init__()
        self._history: dict[tuple[str, str], list[_Version]] = {}

    def _record_change(self, key: str, field: str, value: str | None, expires_at: int | None) -> None:
        self._history.setdefault((key, field), []).append(_Version(self._clock, value, expires_at))

    def get_when(self, key: str, field: str, at: int) -> str | None:
        """Return the value that the field had at time at, or None when nothing was visible."""
        _require_name("key", key)
        _require_name("field", field)
        _require_int("at", at, 0)
        versions = self._history.get((key, field), [])
        index = bisect_right(versions, at, key=lambda version: version.time) - 1
        if index < 0:
            return None
        _, value, expires_at = versions[index]
        if not value or (expires_at is not None and expires_at <= at):
            return None
        return value
