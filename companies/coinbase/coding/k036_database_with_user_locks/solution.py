"""k036: In-memory database with a user lock on each key.

Keys, users and values are strings. Keys and users must not be empty.
"""

from __future__ import annotations

import threading
from collections import OrderedDict

LOCKED = "locked"
WAITING = "waiting"
MISSING = "missing"


def _check_name(name: str, what: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"{what} must be a non-empty string")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("value must be a string")


class UserLockDatabase:
    """Records by key, where a user can lock a key against other users."""

    def __init__(self) -> None:
        """Start with no records and no locks."""
        self._records: dict[str, str] = {}
        # Only locked keys appear here, and each of them also has a record.
        self._owners: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        """Return the value of the key, or None when the key does not exist."""
        _check_name(key, "key")
        return self._records.get(key)

    def holder(self, key: str) -> str | None:
        """Return the user who holds the lock on the key, or None."""
        _check_name(key, "key")
        return self._owners.get(key)

    def _blocked(self, user: str, key: str) -> bool:
        return self._owners.get(key, user) != user

    def set_by_user(self, user: str, key: str, value: str) -> bool:
        """Store the value. Return False when another user holds the lock."""
        _check_name(user, "user")
        _check_name(key, "key")
        _check_value(value)
        if self._blocked(user, key):
            return False
        self._records[key] = value
        return True

    def delete_by_user(self, user: str, key: str) -> bool:
        """Remove the record and its lock.

        Return False when the key does not exist or another user holds the lock.
        """
        _check_name(user, "user")
        _check_name(key, "key")
        if key not in self._records or self._blocked(user, key):
            return False
        del self._records[key]
        self._owners.pop(key, None)
        return True

    def lock(self, user: str, key: str) -> bool:
        """Give the user the lock on an existing key.

        Return True when the user holds the lock after the call. Return False
        when the key does not exist or another user holds the lock.
        """
        _check_name(user, "user")
        _check_name(key, "key")
        if key not in self._records or self._blocked(user, key):
            return False
        self._owners[key] = user
        return True

    def unlock(self, user: str, key: str) -> bool:
        """Release the lock. Return False unless this user holds it."""
        _check_name(user, "user")
        _check_name(key, "key")
        if self._owners.get(key) != user:
            return False
        del self._owners[key]
        return True


class ReentrantLockDatabase(UserLockDatabase):
    """The holder may lock again, and each lock needs its own unlock."""

    def __init__(self) -> None:
        """Start with no records and no locks."""
        super().__init__()
        self._depth: dict[str, int] = {}

    def lock(self, user: str, key: str) -> bool:
        """Like the base lock, and count each successful call by the holder."""
        if not super().lock(user, key):
            return False
        self._depth[key] = self._depth.get(key, 0) + 1
        return True

    def unlock(self, user: str, key: str) -> bool:
        """Undo one lock call. The key is free after the last one is undone.

        Return False unless this user holds the lock.
        """
        _check_name(user, "user")
        _check_name(key, "key")
        if self._owners.get(key) != user:
            return False
        self._depth[key] -= 1
        if self._depth[key] == 0:
            del self._depth[key]
            del self._owners[key]
        return True

    def delete_by_user(self, user: str, key: str) -> bool:
        """Like the base delete, and forget every lock call on the key."""
        if not super().delete_by_user(user, key):
            return False
        self._depth.pop(key, None)
        return True


class QueuedLockDatabase(UserLockDatabase):
    """A user who asks for a busy key waits, in order of asking."""

    def __init__(self) -> None:
        """Start with no records, no locks and nobody waiting."""
        super().__init__()
        self._waiters: dict[str, OrderedDict[str, None]] = {}

    def lock(self, user: str, key: str) -> str:  # type: ignore[override]
        """Ask for the lock.

        Return LOCKED when the user holds it, WAITING when the user is in line,
        and MISSING when the key does not exist. Asking again keeps the place.
        """
        if super().lock(user, key):
            return LOCKED
        if key not in self._records:
            return MISSING
        self._waiters.setdefault(key, OrderedDict())[user] = None
        return WAITING

    def unlock(self, user: str, key: str) -> bool:
        """Release the lock and give it to the user who has waited longest.

        Return False, and change nothing, unless this user holds the lock.
        """
        if not super().unlock(user, key):
            return False
        line = self._waiters.get(key)
        if line:
            next_user, _ = line.popitem(last=False)
            self._owners[key] = next_user
            if not line:
                del self._waiters[key]
        return True

    def delete_by_user(self, user: str, key: str) -> bool:
        """Like the base delete, and send every waiting user away."""
        if not super().delete_by_user(user, key):
            return False
        self._waiters.pop(key, None)
        return True

    def waiting(self, key: str) -> list[str]:
        """Return the users in line for the key, longest wait first."""
        _check_name(key, "key")
        return list(self._waiters.get(key, ()))


class ExpiringLockDatabase:
    """Locks that end by themselves. Records do not expire.

    Every call that takes a timestamp must use a timestamp that is at least as
    large as the one before. A lock taken at time t with lifetime ttl is held
    at t + ttl - 1 and free at t + ttl.
    """

    def __init__(self) -> None:
        """Start with no records and no locks."""
        self._db = UserLockDatabase()
        self._ends: dict[str, int] = {}
        self._now: int | None = None

    def _advance(self, timestamp: int, key: str, user: str | None = None) -> None:
        """Check the arguments, move the clock and drop an ended lock."""
        _check_name(key, "key")
        if user is not None:
            _check_name(user, "user")
        if type(timestamp) is not int:
            raise ValueError("timestamp must be an int")
        if self._now is not None and timestamp < self._now:
            raise ValueError("timestamps must not go back")
        self._now = timestamp
        if key in self._ends and timestamp >= self._ends[key]:
            del self._ends[key]
            del self._db._owners[key]

    def get(self, key: str) -> str | None:
        """Return the value of the key, or None when the key does not exist."""
        return self._db.get(key)

    def holder(self, timestamp: int, key: str) -> str | None:
        """Return the user who holds the lock at this time, or None."""
        self._advance(timestamp, key)
        return self._db.holder(key)

    def set_by_user(self, timestamp: int, user: str, key: str, value: str) -> bool:
        """Store the value. Return False when another user holds the lock."""
        _check_value(value)
        self._advance(timestamp, key, user)
        return self._db.set_by_user(user, key, value)

    def delete_by_user(self, timestamp: int, user: str, key: str) -> bool:
        """Remove the record and its lock, unless the key is missing or busy."""
        self._advance(timestamp, key, user)
        if not self._db.delete_by_user(user, key):
            return False
        self._ends.pop(key, None)
        return True

    def lock(self, timestamp: int, user: str, key: str, ttl: int) -> bool:
        """Hold the key for ttl time units. The holder may call again to renew.

        Return False when the key does not exist or another user holds it.
        """
        if type(ttl) is not int or ttl <= 0:
            raise ValueError("ttl must be a positive int")
        self._advance(timestamp, key, user)
        if not self._db.lock(user, key):
            return False
        self._ends[key] = timestamp + ttl
        return True

    def unlock(self, timestamp: int, user: str, key: str) -> bool:
        """Release the lock. Return False unless this user holds it now."""
        self._advance(timestamp, key, user)
        if not self._db.unlock(user, key):
            return False
        del self._ends[key]
        return True


class ThreadSafeDatabase(UserLockDatabase):
    """The base database, safe to call from many threads at once."""

    def __init__(self) -> None:
        """Start with no records and no locks."""
        super().__init__()
        self._guard = threading.Lock()

    def get(self, key: str) -> str | None:
        """Thread-safe version of the base get."""
        with self._guard:
            return super().get(key)

    def holder(self, key: str) -> str | None:
        """Thread-safe version of the base holder."""
        with self._guard:
            return super().holder(key)

    def set_by_user(self, user: str, key: str, value: str) -> bool:
        """Thread-safe version of the base set."""
        with self._guard:
            return super().set_by_user(user, key, value)

    def delete_by_user(self, user: str, key: str) -> bool:
        """Thread-safe version of the base delete."""
        with self._guard:
            return super().delete_by_user(user, key)

    def lock(self, user: str, key: str) -> bool:
        """Thread-safe version of the base lock."""
        with self._guard:
            return super().lock(user, key)

    def unlock(self, user: str, key: str) -> bool:
        """Thread-safe version of the base unlock."""
        with self._guard:
            return super().unlock(user, key)
