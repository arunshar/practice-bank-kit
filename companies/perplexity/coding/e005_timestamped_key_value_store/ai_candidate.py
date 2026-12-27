"""Time-aware key-value stores and an account ledger.

TimestampedStore keeps a sorted history per key and copies old values forward
on restore. BackfillStore accepts changes in any time order and resolves
restores while reading. BankLedger keeps running balances per account.
"""

from bisect import bisect_left, bisect_right, insort
from typing import Dict, List, Optional, Tuple

_LAST = float("inf")


def _check_time(timestamp: int) -> None:
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
        raise ValueError("timestamp must be a non-negative integer")


def _check_name(name: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError("name must be a non-empty string")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("value must be a string")


def _check_restore(timestamp: int, restore_to: int) -> None:
    _check_time(timestamp)
    _check_time(restore_to)
    if restore_to > timestamp:
        raise ValueError("restore_to must not be later than timestamp")


class TimestampedStore:
    """Key-value store with full history. Changes arrive in time order."""

    def __init__(self) -> None:
        # key -> (change times, values), where None marks a deletion
        self._history: Dict[str, Tuple[List[int], List[Optional[str]]]] = {}
        self._latest = 0

    def _check_order(self, timestamp: int) -> None:
        if timestamp < self._latest:
            raise ValueError("changes must arrive in time order")

    def _value_at(self, key: str, timestamp: int) -> Optional[str]:
        if key not in self._history:
            return None
        times, values = self._history[key]
        index = bisect_right(times, timestamp)
        return values[index - 1] if index > 0 else None

    def _write(self, key: str, value: Optional[str], timestamp: int) -> None:
        times, values = self._history.setdefault(key, ([], []))
        if times and times[-1] == timestamp:
            values[-1] = value
        else:
            times.append(timestamp)
            values.append(value)

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Store value under key from timestamp onward."""
        _check_name(key)
        _check_value(value)
        _check_time(timestamp)
        self._check_order(timestamp)
        self._latest = timestamp
        self._write(key, value, timestamp)

    def get(self, key: str, timestamp: int) -> Optional[str]:
        """Return the value held by key at timestamp, or None if absent."""
        _check_name(key)
        _check_time(timestamp)
        return self._value_at(key, timestamp)

    def delete(self, key: str, timestamp: int) -> bool:
        """Remove key from timestamp onward. Return whether it was present."""
        _check_name(key)
        _check_time(timestamp)
        self._check_order(timestamp)
        self._latest = timestamp
        if self._value_at(key, timestamp) is None:
            return False
        self._write(key, None, timestamp)
        return True

    def restore(self, timestamp: int, restore_to: int) -> None:
        """Bring the store at timestamp back to its contents at restore_to."""
        _check_restore(timestamp, restore_to)
        self._check_order(timestamp)
        self._latest = timestamp
        for key, (_, values) in self._history.items():
            restored = self._value_at(key, restore_to)
            if restored is not None and restored != values[-1]:
                self._write(key, restored, timestamp)


class BackfillStore:
    """Key-value store whose changes may arrive in any time order."""

    def __init__(self) -> None:
        # Entries are (timestamp, sequence number, payload), kept sorted.
        self._events: Dict[str, List[Tuple[int, int, Optional[str]]]] = {}
        self._restores: List[Tuple[int, int, int]] = []
        self._sequence = 0

    def _next_sequence(self) -> int:
        self._sequence += 1
        return self._sequence

    def _add_event(self, key: str, value: Optional[str], timestamp: int) -> None:
        entry = (timestamp, self._next_sequence(), value)
        insort(self._events.setdefault(key, []), entry)

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Store value under key from timestamp until its next change."""
        _check_name(key)
        _check_value(value)
        _check_time(timestamp)
        self._add_event(key, value, timestamp)

    def delete(self, key: str, timestamp: int) -> None:
        """Remove key from timestamp until its next change."""
        _check_name(key)
        _check_time(timestamp)
        self._add_event(key, None, timestamp)

    def restore(self, timestamp: int, restore_to: int) -> None:
        """Make the contents at timestamp equal to those at restore_to."""
        _check_restore(timestamp, restore_to)
        if restore_to < timestamp:
            insort(self._restores, (timestamp, self._next_sequence(), restore_to))

    def get(self, key: str, timestamp: int) -> Optional[str]:
        """Return the value of key at timestamp, or None if absent."""
        _check_name(key)
        _check_time(timestamp)
        events = self._events.get(key, [])
        event_times = [event[0] for event in events]
        current = timestamp
        while True:
            event_index = bisect_right(event_times, current) - 1
            if event_index < 0:
                return None
            restore_index = bisect_right(self._restores, (current, _LAST)) - 1
            event_time, _, value = events[event_index]
            if restore_index < 0 or self._restores[restore_index][0] <= event_time:
                return value
            current = self._restores[restore_index][2]


class BankLedger:
    """Signed account records that may be added in any time order."""

    def __init__(self) -> None:
        # account -> (record times, amounts, running balances)
        self._accounts: Dict[str, Tuple[List[int], List[int], List[int]]] = {}

    def add_record(self, account: str, amount: int, timestamp: int) -> None:
        """Add a signed amount to account at timestamp."""
        _check_name(account)
        if isinstance(amount, bool) or not isinstance(amount, int) or amount == 0:
            raise ValueError("amount must be a nonzero integer")
        _check_time(timestamp)
        times, amounts, balances = self._accounts.setdefault(account, ([], [], []))
        index = bisect_right(times, timestamp)
        previous = balances[index - 1] if index > 0 else 0
        times.insert(index, timestamp)
        amounts.insert(index, amount)
        balances.insert(index, previous)
        for i in range(index, len(balances)):
            balances[i] += amount

    def balance(self, account: str, timestamp: int) -> int:
        """Return the sum of records at or before timestamp."""
        _check_name(account)
        _check_time(timestamp)
        if account not in self._accounts:
            return 0
        times, _, balances = self._accounts[account]
        index = bisect_right(times, timestamp)
        return balances[index - 1] if index > 0 else 0

    def records(self, account: str, start: int, end: int) -> List[Tuple[int, int]]:
        """Return (timestamp, amount) pairs from start to end, inclusive."""
        _check_name(account)
        _check_time(start)
        _check_time(end)
        if start > end:
            raise ValueError("start must not be later than end")
        if account not in self._accounts:
            return []
        times, amounts, _ = self._accounts[account]
        low = bisect_left(times, start)
        high = bisect_right(times, end)
        return list(zip(times[low:high], amounts[low:high]))
