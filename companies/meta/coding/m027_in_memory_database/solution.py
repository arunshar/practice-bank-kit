"""In-memory key and field database: four levels, with both reported forms of level 4.

Class map:
- BasicDatabase: levels 1 and 2, without timestamps.
- TimedDatabase: level 3, where every call carries a timestamp and a write can expire.
- SnapshotDatabase: level 4 as whole-database backup and restore.
- HistoryDatabase: level 4 as a read of one field at an earlier time.
"""
from __future__ import annotations

from bisect import bisect_right


# ---------------------------------------------------------------- shared helpers
def _check_name(label: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _check_text(label: str, value: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a string, got {value!r}")


def _check_int(label: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer of at least {minimum}, got {value!r}")


def _expired(expiry: int | None, time: int) -> bool:
    """The one expiry rule, used by every read, scan, backup and historical read."""
    return expiry is not None and expiry <= time


# ---------------------------------------------------------------- levels 1 and 2
class BasicDatabase:
    """Levels 1 and 2: a store of string values addressed by key and field."""

    def __init__(self) -> None:
        self._records: dict[str, dict[str, str]] = {}

    def set(self, key: str, field: str, value: str) -> None:
        """Store the value, and replace any value that the field already has."""
        _check_name("key", key)
        _check_name("field", field)
        _check_text("value", value)
        self._records.setdefault(key, {})[field] = value

    def get(self, key: str, field: str) -> str | None:
        """Return the value of the field, or None when it is missing."""
        _check_name("key", key)
        _check_name("field", field)
        return self._records.get(key, {}).get(field)

    def delete(self, key: str, field: str) -> bool:
        """Return True when a stored field was removed, and False when it was missing."""
        _check_name("key", key)
        _check_name("field", field)
        fields = self._records.get(key, {})
        if field not in fields:
            return False
        del fields[field]
        if not fields:
            del self._records[key]
        return True

    def scan(self, key: str) -> list[tuple[str, str]]:
        """Return every (field, value) pair of the key, ordered by field."""
        return self.scan_by_prefix(key, "")

    def scan_by_prefix(self, key: str, prefix: str) -> list[tuple[str, str]]:
        """Return the (field, value) pairs whose field starts with the prefix, ordered by field."""
        _check_name("key", key)
        _check_text("prefix", prefix)
        fields = self._records.get(key, {})
        return sorted((f, v) for f, v in fields.items() if f.startswith(prefix))


# ---------------------------------------------------------------- level 3
class TimedDatabase:
    """Level 3: every call carries a timestamp, and a write can expire."""

    def __init__(self) -> None:
        self._now = 0
        # key -> field -> (value, expiry). The expiry is the first moment at which the
        # value is gone, and None means that the value never expires.
        self._records: dict[str, dict[str, tuple[str, int | None]]] = {}

    # Each public method validates everything first, so a rejected call changes nothing.
    def _check_time(self, timestamp: int) -> None:
        _check_int("timestamp", timestamp, 0)
        if timestamp < self._now:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._now}")

    def _drop_expired(self, key: str) -> dict[str, tuple[str, int | None]]:
        """Remove the expired fields of one key and return the fields that are left."""
        fields = self._records.get(key)
        if fields is None:
            return {}
        gone = [f for f, (_, expiry) in fields.items() if _expired(expiry, self._now)]
        for f in gone:
            del fields[f]
        if not fields:
            del self._records[key]
        return fields

    def _log(self, time: int, key: str, field: str, value: str | None, expiry: int | None) -> None:
        """Do nothing here. Every completed change calls this, and HistoryDatabase overrides it."""

    def _lookup(self, key: str, field: str) -> str | None:
        """Return the visible value of one field at the current time, or None."""
        value, expiry = self._records.get(key, {}).get(field, (None, None))
        return None if _expired(expiry, self._now) else value

    def set(self, timestamp: int, key: str, field: str, value: str) -> None:
        """Store a value that never expires, and replace any earlier value and expiry."""
        _check_name("key", key)
        _check_name("field", field)
        _check_text("value", value)
        self._check_time(timestamp)
        self._now = timestamp
        self._records.setdefault(key, {})[field] = (value, None)
        self._log(timestamp, key, field, value, None)

    def set_with_ttl(self, timestamp: int, key: str, field: str, value: str, ttl: int) -> None:
        """Store a value that is visible from timestamp up to, but not at, timestamp + ttl."""
        _check_name("key", key)
        _check_name("field", field)
        _check_text("value", value)
        _check_int("ttl", ttl, 1)
        self._check_time(timestamp)
        self._now = timestamp
        self._records.setdefault(key, {})[field] = (value, timestamp + ttl)
        self._log(timestamp, key, field, value, timestamp + ttl)

    def get(self, timestamp: int, key: str, field: str) -> str | None:
        """Return the value of the field, or None when it is missing or expired."""
        _check_name("key", key)
        _check_name("field", field)
        self._check_time(timestamp)
        self._now = timestamp
        return self._lookup(key, field)

    def delete(self, timestamp: int, key: str, field: str) -> bool:
        """Return True when a visible field was removed, and False when it was missing or expired."""
        _check_name("key", key)
        _check_name("field", field)
        self._check_time(timestamp)
        self._now = timestamp
        was_visible = self._lookup(key, field) is not None
        fields = self._records.get(key, {})
        if field in fields:  # an expired leftover is removed too
            del fields[field]
            if not fields:
                del self._records[key]
        if was_visible:
            self._log(timestamp, key, field, None, None)
        return was_visible

    def scan(self, timestamp: int, key: str) -> list[tuple[str, str]]:
        """Return the visible (field, value) pairs of the key, ordered by field."""
        return self.scan_by_prefix(timestamp, key, "")

    def scan_by_prefix(self, timestamp: int, key: str, prefix: str) -> list[tuple[str, str]]:
        """Return the visible pairs whose field starts with the prefix, ordered by field."""
        _check_name("key", key)
        _check_text("prefix", prefix)
        self._check_time(timestamp)
        self._now = timestamp
        fields = self._drop_expired(key)
        return sorted((f, value) for f, (value, _) in fields.items() if f.startswith(prefix))

    def scan_records(self, timestamp: int, key_prefix: str) -> list[tuple[str, list[tuple[str, str]]]]:
        """Return (key, visible pairs) for each key that starts with the prefix and has a visible field.

        Keys are in order, and the pairs of each key are ordered by field.
        """
        _check_text("key_prefix", key_prefix)
        self._check_time(timestamp)
        self._now = timestamp
        result = []
        for key in sorted(k for k in self._records if k.startswith(key_prefix)):
            fields = self._drop_expired(key)
            if fields:
                result.append((key, sorted((f, value) for f, (value, _) in fields.items())))
        return result


# ---------------------------------------------------------------- level 4, first form
class SnapshotDatabase(TimedDatabase):
    """Level 4, first form: back up and restore the whole database."""

    def __init__(self) -> None:
        super().__init__()
        self._backup_times: list[int] = []
        # Each snapshot maps key -> field -> (value, remaining time to live or None).
        self._backups: list[dict[str, dict[str, tuple[str, int | None]]]] = []

    def backup(self, timestamp: int) -> int:
        """Save the visible contents and return the number of keys that were saved."""
        self._check_time(timestamp)
        self._now = timestamp
        snapshot = {}
        for key in list(self._records):  # a list, because dropping can remove the key
            fields = self._drop_expired(key)
            if fields:
                snapshot[key] = {
                    f: (value, None if expiry is None else expiry - timestamp)
                    for f, (value, expiry) in fields.items()
                }
        self._backup_times.append(timestamp)
        self._backups.append(snapshot)
        return len(snapshot)

    def restore(self, timestamp: int, timestamp_to_restore: int) -> bool:
        """Replace all contents with the latest backup made at or before timestamp_to_restore.

        Return True on success. Return False and keep the contents when no such backup exists.
        A restored value keeps the time to live that it had left when the backup was made.
        """
        _check_int("timestamp_to_restore", timestamp_to_restore, 0)
        self._check_time(timestamp)
        if timestamp_to_restore > timestamp:
            raise ValueError("timestamp_to_restore must not be later than timestamp")
        self._now = timestamp
        count = bisect_right(self._backup_times, timestamp_to_restore)
        if count == 0:
            return False
        # Build new dictionaries, so later writes cannot change the stored snapshot.
        self._records = {
            key: {
                f: (value, None if remaining is None else timestamp + remaining)
                for f, (value, remaining) in fields.items()
            }
            for key, fields in self._backups[count - 1].items()
        }
        return True


# ---------------------------------------------------------------- level 4, second form
class HistoryDatabase(TimedDatabase):
    """Level 4, second form: read one field as it was at an earlier time."""

    def __init__(self) -> None:
        super().__init__()
        # (key, field) -> write times, and in parallel (value, expiry). A None value marks
        # a deletion. The logs are separate from the current records, so dropping an
        # expired value there loses no history.
        self._times: dict[tuple[str, str], list[int]] = {}
        self._versions: dict[tuple[str, str], list[tuple[str | None, int | None]]] = {}

    def _log(self, time: int, key: str, field: str, value: str | None, expiry: int | None) -> None:
        self._times.setdefault((key, field), []).append(time)
        self._versions.setdefault((key, field), []).append((value, expiry))

    def get_when(self, key: str, field: str, at: int) -> str | None:
        """Return the value that the field had at time at, or None when it had no visible value."""
        _check_name("key", key)
        _check_name("field", field)
        _check_int("at", at, 0)
        # bisect_right selects the last write at this time, so the last call wins a tie.
        count = bisect_right(self._times.get((key, field), []), at)
        if count == 0:
            return None
        value, expiry = self._versions[(key, field)][count - 1]
        # An expired version hides the older ones, so there is no search further back.
        return None if _expired(expiry, at) else value
