"""In-memory object manager: fields per object, prefix scan, time windows and expiry cleanup."""
from __future__ import annotations

from dataclasses import dataclass


# ---------------------------------------------------------------- argument checks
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


# ---------------------------------------------------------------- one stored field
@dataclass(frozen=True)
class _Record:
    """A value with its window. start None means active from the beginning, end None means forever."""

    value: str
    start: int | None = None
    end: int | None = None  # the first moment at which the value is no longer valid

    def expired_at(self, time: int) -> bool:
        return self.end is not None and self.end <= time

    def valid_at(self, time: int) -> bool:
        return (self.start is None or self.start <= time) and not self.expired_at(time)


# ---------------------------------------------------------------- the manager
class ObjectManager:
    """A store of objects. Each object has a unique id and holds fields with string values."""

    def __init__(self) -> None:
        # object_id -> field -> record. An object without fields is never kept.
        self._objects: dict[str, dict[str, _Record]] = {}

    def set_value(self, object_id: str, field: str, value: str,
                  start_time: int | None = None, duration: int | None = None) -> None:
        """Store the value and replace the earlier value and window of the field.

        Without start_time the field is valid at every time. With start_time and duration it is
        valid from start_time up to, but not at, start_time + duration. With start_time alone it
        never expires. Raise ValueError for a bad argument or for a duration without start_time.
        """
        _check_name("object_id", object_id)
        _check_name("field", field)
        _check_text("value", value)
        end = None
        if start_time is not None:
            _check_int("start_time", start_time, 0)
        if duration is not None:
            _check_int("duration", duration, 1)
            if start_time is None:
                raise ValueError("duration needs a start_time")
            end = start_time + duration
        self._objects.setdefault(object_id, {})[field] = _Record(value, start_time, end)

    def get_value(self, object_id: str, field: str, timestamp: int | None = None) -> str | None:
        """Return the value of the field, or None when it is missing.

        Without timestamp, return the stored value whatever its window is. With timestamp, return
        the value only when it is valid at that time, and None otherwise.
        """
        _check_name("object_id", object_id)
        _check_name("field", field)
        self._check_optional_time(timestamp)
        record = self._objects.get(object_id, {}).get(field)
        if record is None or not self._visible(record, timestamp):
            return None
        return record.value

    def delete_value(self, object_id: str, field: str) -> bool:
        """Remove a stored field, whatever its window is. Return True when one was removed."""
        _check_name("object_id", object_id)
        _check_name("field", field)
        fields = self._objects.get(object_id)
        if fields is None or field not in fields:
            return False
        del fields[field]
        if not fields:
            del self._objects[object_id]
        return True

    def delete_object(self, object_id: str) -> bool:
        """Remove an object with all its fields. Return False when the object does not exist."""
        _check_name("object_id", object_id)
        return self._objects.pop(object_id, None) is not None

    def scan_by_prefix(self, object_id: str, prefix: str,
                       timestamp: int | None = None) -> list[tuple[str, str]]:
        """Return the (field, value) pairs whose field starts with prefix, ordered by field.

        The timestamp works as in get_value. An unknown object gives an empty list.
        """
        _check_name("object_id", object_id)
        _check_text("prefix", prefix)
        self._check_optional_time(timestamp)
        # startswith is False for a name shorter than the prefix, so no index can run past the end.
        return sorted((field, record.value)
                      for field, record in self._objects.get(object_id, {}).items()
                      if field.startswith(prefix) and self._visible(record, timestamp))

    def remove_expired(self, timestamp: int) -> int:
        """Remove every field that has expired at timestamp, and return how many were removed.

        Fields that are not active yet stay. An object that loses its last field is removed.
        """
        _check_int("timestamp", timestamp, 0)
        removed = 0
        for object_id in list(self._objects):  # a copy, because the loop may delete objects
            fields = self._objects[object_id]
            gone = [field for field, record in fields.items() if record.expired_at(timestamp)]
            for field in gone:
                del fields[field]
            removed += len(gone)
            if not fields:
                del self._objects[object_id]
        return removed

    def list_valid(self, timestamp: int) -> list[tuple[str, str, str]]:
        """Return (object_id, field, value) for every field that is valid at timestamp.

        The list is ordered by object_id and then by field. The call changes nothing.
        """
        _check_int("timestamp", timestamp, 0)
        return sorted((object_id, field, record.value)
                      for object_id, fields in self._objects.items()
                      for field, record in fields.items() if record.valid_at(timestamp))

    @staticmethod
    def _check_optional_time(timestamp: int | None) -> None:
        if timestamp is not None:
            _check_int("timestamp", timestamp, 0)

    @staticmethod
    def _visible(record: _Record, timestamp: int | None) -> bool:
        return timestamp is None or record.valid_at(timestamp)
