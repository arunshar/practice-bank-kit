"""In-memory parcel attribute store, level by level.

Class map:
- ParcelStore: levels 1 and 2, where the timestamp has no effect.
- TtlParcelStore: level 3, where a write can expire.
- HistoryParcelStore: a practice level 4 that reads one attribute at an earlier time.
- SnapshotParcelStore: a practice level 4 with backup and restore.
"""
from __future__ import annotations

from bisect import bisect_right
from typing import NamedTuple


# ---------------------------------------------------------------- shared helpers
def _check_name(label: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _check_text(label: str, value: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a string, got {value!r}")


def _check_int(label: str, value: int) -> None:
    """Reject bools, non-integers and negative numbers."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be an integer of at least 0, got {value!r}")


# ---------------------------------------------------------------- levels 1 and 2
class ParcelStore:
    """Levels 1 and 2: parcels with named string attributes. Timestamps have no effect."""

    def __init__(self) -> None:
        self._parcels: dict[str, dict[str, str]] = {}  # parcel id -> attribute -> value

    def set(self, timestamp: int, parcel_id: str, attr: str, value: str) -> None:
        """Create the attribute, or replace the value that it has."""
        _check_int("timestamp", timestamp)
        _check_name("parcel_id", parcel_id)
        _check_name("attr", attr)
        _check_text("value", value)
        self._parcels.setdefault(parcel_id, {})[attr] = value

    def get(self, timestamp: int, parcel_id: str, attr: str) -> str | None:
        """Return the value of the attribute, or None when it is missing."""
        _check_int("timestamp", timestamp)
        _check_name("parcel_id", parcel_id)
        _check_name("attr", attr)
        return self._parcels.get(parcel_id, {}).get(attr)

    def update_if_match(
        self, timestamp: int, parcel_id: str, attr: str, expected: str, new_value: str
    ) -> bool:
        """Write new_value and return True if the current value equals expected.

        Otherwise change nothing and return False.
        """
        _check_text("expected", expected)
        _check_text("new_value", new_value)
        # A missing attribute reads as None, which no string equals.
        if self.get(timestamp, parcel_id, attr) != expected:
            return False
        self._parcels[parcel_id][attr] = new_value
        return True

    def list_attr_by_parcel_id(self, timestamp: int, parcel_id: str) -> list[str]:
        """Return every attribute of the parcel as "name(value)", ordered by name."""
        return self.list_attr_by_parcel_id_with_attr_prefix(timestamp, parcel_id, "")

    def list_attr_by_parcel_id_with_attr_prefix(
        self, timestamp: int, parcel_id: str, prefix: str
    ) -> list[str]:
        """Return "name(value)" for each name that starts with the prefix, ordered by name."""
        _check_int("timestamp", timestamp)
        _check_name("parcel_id", parcel_id)
        _check_text("prefix", prefix)
        attrs = self._parcels.get(parcel_id, {})
        # Sort the names first and build the text after, because "(" would affect the order.
        return [f"{name}({attrs[name]})" for name in sorted(attrs) if name.startswith(prefix)]


# ---------------------------------------------------------------- level 3
class _Record(NamedTuple):
    """The one current value of an attribute, with its last write time and its TTL."""

    value: str
    written_at: int
    ttl: int  # 0 means that the value never expires

    def is_alive(self, now: int) -> bool:
        """The one expiry rule. Every read, listing, update and level 4 method uses it."""
        return self.ttl == 0 or now < self.written_at + self.ttl


class TtlParcelStore:
    """Level 3: an attribute can expire, and a ttl of 0 means that it never does.

    A timestamp earlier than that of an accepted call raises ValueError.
    """

    def __init__(self) -> None:
        self._now = 0
        self._parcels: dict[str, dict[str, _Record]] = {}

    # Each public method validates everything first, so a rejected call changes nothing.
    def _advance(self, timestamp: int) -> None:
        _check_int("timestamp", timestamp)
        if timestamp < self._now:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._now}")
        self._now = timestamp

    def _live_value(self, parcel_id: str, attr: str) -> str | None:
        record = self._parcels.get(parcel_id, {}).get(attr)
        return record.value if record is not None and record.is_alive(self._now) else None

    def _live_attrs(self, parcel_id: str) -> dict[str, _Record]:
        """Drop the expired attributes of one parcel, and return the ones that are left.

        Dropping is safe because the clock never goes back.
        """
        attrs = self._parcels.get(parcel_id, {})
        for name in [n for n, record in attrs.items() if not record.is_alive(self._now)]:
            del attrs[name]
        if not attrs:
            self._parcels.pop(parcel_id, None)
        return attrs

    def _write(self, parcel_id: str, attr: str, record: _Record) -> None:
        """Every successful write ends here, so a subclass can observe it."""
        self._parcels.setdefault(parcel_id, {})[attr] = record

    def set(self, timestamp: int, parcel_id: str, attr: str, value: str, ttl: int = 0) -> None:
        """Create or replace the attribute. A positive ttl makes it expire at timestamp + ttl."""
        _check_name("parcel_id", parcel_id)
        _check_name("attr", attr)
        _check_text("value", value)
        _check_int("ttl", ttl)
        self._advance(timestamp)
        self._write(parcel_id, attr, _Record(value, timestamp, ttl))

    def get(self, timestamp: int, parcel_id: str, attr: str) -> str | None:
        """Return the value of the attribute, or None when it is missing or expired."""
        _check_name("parcel_id", parcel_id)
        _check_name("attr", attr)
        self._advance(timestamp)
        return self._live_value(parcel_id, attr)

    def update_if_match(
        self,
        timestamp: int,
        parcel_id: str,
        attr: str,
        expected: str,
        new_value: str,
        ttl: int = 0,
    ) -> bool:
        """Write new_value with the new ttl and return True if the live value equals expected.

        Otherwise change nothing and return False. An expired attribute never matches.
        """
        _check_name("parcel_id", parcel_id)
        _check_name("attr", attr)
        _check_text("expected", expected)
        _check_text("new_value", new_value)
        _check_int("ttl", ttl)
        self._advance(timestamp)
        if self._live_value(parcel_id, attr) != expected:
            return False
        self._write(parcel_id, attr, _Record(new_value, timestamp, ttl))
        return True

    def list_attr_by_parcel_id(self, timestamp: int, parcel_id: str) -> list[str]:
        """Return every live attribute of the parcel as "name(value)", ordered by name."""
        return self.list_attr_by_parcel_id_with_attr_prefix(timestamp, parcel_id, "")

    def list_attr_by_parcel_id_with_attr_prefix(
        self, timestamp: int, parcel_id: str, prefix: str
    ) -> list[str]:
        """Return "name(value)" for each live name that starts with the prefix, ordered by name."""
        _check_name("parcel_id", parcel_id)
        _check_text("prefix", prefix)
        self._advance(timestamp)
        attrs = self._live_attrs(parcel_id)
        return [f"{n}({attrs[n].value})" for n in sorted(attrs) if n.startswith(prefix)]


# ---------------------------------------------------------------- practice level 4, first form
class HistoryParcelStore(TtlParcelStore):
    """Practice level 4, first form: read one attribute as it was at an earlier time."""

    def __init__(self) -> None:
        super().__init__()
        # Per attribute, every write in time order. This is separate from the current
        # records, so dropping an expired record there loses no history.
        self._log: dict[tuple[str, str], list[_Record]] = {}

    def _write(self, parcel_id: str, attr: str, record: _Record) -> None:
        super()._write(parcel_id, attr, record)
        self._log.setdefault((parcel_id, attr), []).append(record)

    def get_at(self, timestamp: int, parcel_id: str, attr: str, at: int) -> str | None:
        """Return the value that the attribute had at time at, or None when it had no live value.

        Raise ValueError when at is later than timestamp.
        """
        _check_name("parcel_id", parcel_id)
        _check_name("attr", attr)
        _check_int("at", at)
        _check_int("timestamp", timestamp)
        if at > timestamp:
            raise ValueError("at must not be later than timestamp")
        self._advance(timestamp)
        log = self._log.get((parcel_id, attr), [])
        # bisect_right selects the last write at this time, so the last call wins a tie.
        count = bisect_right(log, at, key=lambda record: record.written_at)
        if count == 0:
            return None
        record = log[count - 1]
        # An expired write hides the older ones, so there is no search further back.
        return record.value if record.is_alive(at) else None


# ---------------------------------------------------------------- practice level 4, second form
class SnapshotParcelStore(TtlParcelStore):
    """Practice level 4, second form: back up and restore the whole store."""

    def __init__(self) -> None:
        super().__init__()
        self._backup_times: list[int] = []
        self._backups: list[dict[str, dict[str, _Record]]] = []

    def backup(self, timestamp: int) -> int:
        """Save the live contents and return the number of parcels that were saved."""
        self._advance(timestamp)
        snapshot = {}
        for parcel_id in list(self._parcels):  # a list, because dropping can remove the parcel
            attrs = self._live_attrs(parcel_id)
            if attrs:
                snapshot[parcel_id] = dict(attrs)  # records are immutable, so this copy is enough
        self._backup_times.append(timestamp)
        self._backups.append(snapshot)
        return len(snapshot)

    def restore(self, timestamp: int, timestamp_to_restore: int) -> bool:
        """Replace all contents with the latest backup made at or before timestamp_to_restore.

        Return True on success. Return False and keep the contents when no such backup exists.
        A restored attribute keeps the lifetime that it had left when the backup was made.
        """
        _check_int("timestamp_to_restore", timestamp_to_restore)
        _check_int("timestamp", timestamp)
        if timestamp_to_restore > timestamp:
            raise ValueError("timestamp_to_restore must not be later than timestamp")
        self._advance(timestamp)
        count = bisect_right(self._backup_times, timestamp_to_restore)
        if count == 0:
            return False
        # Shifting every write time by the pause keeps the remaining lifetime unchanged.
        pause = timestamp - self._backup_times[count - 1]
        self._parcels = {
            parcel_id: {n: r._replace(written_at=r.written_at + pause) for n, r in attrs.items()}
            for parcel_id, attrs in self._backups[count - 1].items()
        }
        return True
