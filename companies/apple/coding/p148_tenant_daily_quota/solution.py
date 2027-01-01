"""p148: daily quota per tenant with reserve, commit and query."""

from __future__ import annotations

import sys
import threading
from collections import deque
from typing import Optional

Key = tuple[str, int]  # (tenant, day)


def _check_amount(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must not be negative")


class QuotaEnforcer:
    """Keeps the daily quota of every tenant."""

    def __init__(self, quota: int) -> None:
        _check_amount("quota", quota)
        self._quota = quota
        self._taken: dict[Key, int] = {}  # committed usage plus open reservations
        self._open: dict[int, tuple[Key, int]] = {}  # id -> (key, reserved amount)
        self._last_id = 0

    def reserve(self, tenant: str, day: int, amount: int) -> Optional[int]:
        """Return the id of the new reservation, or None when it does not fit."""
        _check_amount("amount", amount)
        key = (tenant, day)
        taken = self._taken.get(key, 0)
        if amount > self._quota - taken:
            return None
        self._taken[key] = taken + amount
        self._last_id += 1
        self._open[self._last_id] = (key, amount)
        return self._last_id

    def commit(self, reservation_id: int, actual: int) -> Optional[int]:
        """Return the remaining quota after the commit, or None for an error."""
        _check_amount("actual", actual)
        # A missing id was never given out or is already committed. Both are errors.
        key, amount = self._open.get(reservation_id, (None, -1))
        if key is None or actual > amount:
            return None
        del self._open[reservation_id]
        self._taken[key] -= amount - actual
        return self._quota - self._taken[key]

    def remaining(self, tenant: str, day: int) -> int:
        """Return the remaining quota of this tenant on this day."""
        return self._quota - self._taken.get((tenant, day), 0)


def run_commands(text: str) -> str:
    """Return the output for the whole input, one line per operation."""
    lines = [line.split() for line in text.split("\n") if line.strip()]
    if len(lines) < 2 or len(lines[0]) != 1 or len(lines[1]) != 1:
        raise ValueError("the input must start with Q and N on separate lines")
    enforcer = QuotaEnforcer(int(lines[0][0]))
    operations = lines[2:]
    if len(operations) != int(lines[1][0]):
        raise ValueError("the number of operations differs from N")
    output: list[str] = []
    for fields in operations:
        if fields[0] == "RESERVE" and len(fields) == 4:
            new_id = enforcer.reserve(fields[1], int(fields[2]), int(fields[3]))
            output.append("DENIED" if new_id is None else f"OK {new_id}")
        elif fields[0] == "COMMIT" and len(fields) == 3:
            left = enforcer.commit(int(fields[1]), int(fields[2]))
            output.append("ERROR" if left is None else f"OK {left}")
        elif fields[0] == "QUERY" and len(fields) == 3:
            output.append(str(enforcer.remaining(fields[1], int(fields[2]))))
        else:
            raise ValueError(f"bad operation: {' '.join(fields)}")
    return "\n".join(output)


class ExpiringQuotaEnforcer:
    """Variant 1: a reservation that is not committed in time becomes free again."""

    def __init__(self, quota: int, lifetime: int) -> None:
        _check_amount("quota", quota)
        if lifetime < 1:
            raise ValueError("lifetime must be at least 1")
        self._quota = quota
        self._lifetime = lifetime
        self._taken: dict[Key, int] = {}
        self._open: dict[int, tuple[Key, int]] = {}
        self._last_id = 0
        # (end time, id). Time never goes down and every reservation lives equally
        # long, so the oldest entry is also the next one to expire.
        self._ends: deque[tuple[int, int]] = deque()
        self._now: Optional[int] = None

    def _advance(self, now: int) -> None:
        """Move the clock to now and free every reservation that has expired."""
        if self._now is not None and now < self._now:
            raise ValueError("time must not go backward")
        self._now = now
        while self._ends and self._ends[0][0] <= now:
            _, old_id = self._ends.popleft()
            if old_id in self._open:  # otherwise it was committed in time
                key, amount = self._open.pop(old_id)
                self._taken[key] -= amount

    def reserve(self, tenant: str, day: int, amount: int, now: int) -> Optional[int]:
        """Return the id of the new reservation, or None when it does not fit."""
        _check_amount("amount", amount)
        self._advance(now)
        key = (tenant, day)
        taken = self._taken.get(key, 0)
        if amount > self._quota - taken:
            return None
        self._taken[key] = taken + amount
        self._last_id += 1
        self._open[self._last_id] = (key, amount)
        self._ends.append((now + self._lifetime, self._last_id))
        return self._last_id

    def commit(self, reservation_id: int, actual: int, now: int) -> Optional[int]:
        """Return the remaining quota after the commit, or None for an error."""
        _check_amount("actual", actual)
        self._advance(now)
        key, amount = self._open.get(reservation_id, (None, -1))
        if key is None or actual > amount:
            return None
        del self._open[reservation_id]
        self._taken[key] -= amount - actual
        return self._quota - self._taken[key]

    def remaining(self, tenant: str, day: int, now: int) -> int:
        """Return the remaining quota of this tenant on this day."""
        self._advance(now)
        return self._quota - self._taken.get((tenant, day), 0)


class _Hold:
    """One reservation of SharedQuotaEnforcer."""

    __slots__ = ("key", "amount", "open")

    def __init__(self, key: Key, amount: int) -> None:
        self.key = key
        self.amount = amount
        self.open = True


class SharedQuotaEnforcer:
    """Follow-up 1: the same answers as QuotaEnforcer when many threads call it."""

    _PARTS = 16

    def __init__(self, quota: int) -> None:
        _check_amount("quota", quota)
        self._quota = quota
        # Each (tenant, day) belongs to one part. The lock of the part guards its
        # amounts and the `open` flag of its reservations.
        self._locks = [threading.Lock() for _ in range(self._PARTS)]
        self._taken: list[dict[Key, int]] = [{} for _ in range(self._PARTS)]
        # This lock guards only the id counter and the map of reservations. A thread
        # that holds it never waits for a part, so a deadlock cannot form.
        self._id_lock = threading.Lock()
        self._holds: dict[int, _Hold] = {}
        self._last_id = 0

    def reserve(self, tenant: str, day: int, amount: int) -> Optional[int]:
        """Return the id of the new reservation, or None when it does not fit."""
        _check_amount("amount", amount)
        key = (tenant, day)
        part = hash(key) % self._PARTS
        with self._locks[part]:
            taken = self._taken[part].get(key, 0)
            if amount > self._quota - taken:
                return None
            self._taken[part][key] = taken + amount
            with self._id_lock:
                self._last_id += 1
                self._holds[self._last_id] = _Hold(key, amount)
                return self._last_id

    def commit(self, reservation_id: int, actual: int) -> Optional[int]:
        """Return the remaining quota after the commit, or None for an error."""
        _check_amount("actual", actual)
        with self._id_lock:
            hold = self._holds.get(reservation_id)
        if hold is None:
            return None
        part = hash(hold.key) % self._PARTS
        with self._locks[part]:
            # Two callers may have found the same hold, so check it under the lock.
            if not hold.open or actual > hold.amount:
                return None
            hold.open = False
            self._taken[part][hold.key] -= hold.amount - actual
            with self._id_lock:
                del self._holds[reservation_id]
            return self._quota - self._taken[part][hold.key]

    def remaining(self, tenant: str, day: int) -> int:
        """Return the remaining quota of this tenant on this day."""
        key = (tenant, day)
        part = hash(key) % self._PARTS
        with self._locks[part]:
            return self._quota - self._taken[part].get(key, 0)


if __name__ == "__main__":
    print(run_commands(sys.stdin.read()))
