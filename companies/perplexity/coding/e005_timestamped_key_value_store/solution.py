"""Stores that answer reads about any point in time, with delete and restore."""

from bisect import bisect_left, bisect_right, insort
from typing import Dict, List, Optional, Tuple

_LAST = float("inf")  # sorts after every call number that shares a timestamp


def _check_time(timestamp: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
        raise ValueError("a timestamp must be an integer of at least 0")


def _check_name(name: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError("a key or account must be a non-empty string")


def _check_value(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("a value must be a string")


def _check_restore(timestamp: int, restore_to: int) -> None:
    _check_time(timestamp)
    _check_time(restore_to)
    if restore_to > timestamp:
        raise ValueError("restore_to must not be after timestamp")


class TimestampedStore:
    """A store whose set, delete and restore calls arrive in time order."""

    def __init__(self) -> None:
        # Each key maps to two parallel lists: change times and values.
        # The times strictly increase. None as a value marks an absence.
        self._data: Dict[str, Tuple[List[int], List[Optional[str]]]] = {}
        self._clock = 0  # time of the latest accepted change call

    def _check_order(self, timestamp: int) -> None:
        if timestamp < self._clock:
            raise ValueError("changes must arrive in time order")

    def _lookup(self, key: str, timestamp: int) -> Optional[str]:
        if key not in self._data:
            return None
        times, values = self._data[key]
        count = bisect_right(times, timestamp)  # changes at or before timestamp
        # Without this guard, index -1 would return the newest value.
        return values[count - 1] if count else None

    def _record(self, key: str, value: Optional[str], timestamp: int) -> None:
        times, values = self._data.setdefault(key, ([], []))
        if times and times[-1] == timestamp:
            values[-1] = value  # the later call wins a tie
        else:
            times.append(timestamp)
            values.append(value)

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Make key hold value from timestamp onward.

        Raise ValueError for a bad argument or for a time before the latest
        accepted change. A rejected call changes nothing.
        """
        _check_name(key)
        _check_value(value)
        _check_time(timestamp)
        self._check_order(timestamp)
        self._clock = timestamp
        self._record(key, value, timestamp)

    def get(self, key: str, timestamp: int) -> Optional[str]:
        """Return the value that key held at timestamp, or None if absent.

        Raise ValueError for a bad argument.
        """
        _check_name(key)
        _check_time(timestamp)
        return self._lookup(key, timestamp)

    def delete(self, key: str, timestamp: int) -> bool:
        """Make key absent from timestamp onward.

        Return True when key was present just before the call, else False.
        Raise ValueError for a bad argument or for a time before the latest
        accepted change. A rejected call changes nothing.
        """
        _check_name(key)
        _check_time(timestamp)
        self._check_order(timestamp)
        self._clock = timestamp
        if self._lookup(key, timestamp) is None:
            return False
        self._record(key, None, timestamp)
        return True

    def restore(self, timestamp: int, restore_to: int) -> None:
        """Make the store at timestamp equal to what it was at restore_to.

        Reads about times before timestamp keep their answers. Raise
        ValueError for a bad argument, for restore_to after timestamp, or
        for a time before the latest accepted change. A rejected call
        changes nothing.
        """
        _check_restore(timestamp, restore_to)
        self._check_order(timestamp)
        self._clock = timestamp
        for key, (_, values) in self._data.items():
            old = self._lookup(key, restore_to)
            # values[-1] is the current value, because changes come in order.
            if old != values[-1]:
                # The key already exists, so the dictionary keeps its size.
                self._record(key, old, timestamp)


class BackfillStore:
    """A store that accepts set, delete and restore calls in any time order."""

    def __init__(self) -> None:
        # Each entry starts with (time, call number). Call numbers are unique,
        # so sorting never compares the third part.
        self._events: Dict[str, List[Tuple[int, int, Optional[str]]]] = {}
        self._restores: List[Tuple[int, int, int]] = []  # third part: restore_to
        self._calls = 0

    def _next_call(self) -> int:
        self._calls += 1
        return self._calls

    def set(self, key: str, value: str, timestamp: int) -> None:
        """Make key hold value from timestamp until its next change in time.

        Raise ValueError for a bad argument.
        """
        _check_name(key)
        _check_value(value)
        _check_time(timestamp)
        insort(self._events.setdefault(key, []), (timestamp, self._next_call(), value))

    def delete(self, key: str, timestamp: int) -> None:
        """Make key absent from timestamp until its next change in time.

        Raise ValueError for a bad argument.
        """
        _check_name(key)
        _check_time(timestamp)
        insort(self._events.setdefault(key, []), (timestamp, self._next_call(), None))

    def restore(self, timestamp: int, restore_to: int) -> None:
        """Make the store at timestamp equal to what it is at restore_to.

        Calls received later still count, in order of their own times. Raise
        ValueError for a bad argument or for restore_to after timestamp.
        """
        _check_restore(timestamp, restore_to)
        # A restore to its own time changes nothing. Skipping it also means
        # that every stored jump goes strictly back in time.
        if restore_to < timestamp:
            insort(self._restores, (timestamp, self._next_call(), restore_to))

    def get(self, key: str, timestamp: int) -> Optional[str]:
        """Return the value of key at timestamp, or None if absent.

        The answer comes from applying every call received so far in time
        order. Raise ValueError for a bad argument.
        """
        _check_name(key)
        _check_time(timestamp)
        events = self._events.get(key, [])
        time = timestamp
        while True:
            e = bisect_right(events, (time, _LAST))
            if e == 0:
                return None  # a jump back in time cannot find an event either
            r = bisect_right(self._restores, (time, _LAST))
            if r == 0 or self._restores[r - 1][:2] < events[e - 1][:2]:
                return events[e - 1][2]
            time = self._restores[r - 1][2]  # the restore is newer, so follow it


class BankLedger:
    """Account records that may be added in any time order."""

    def __init__(self) -> None:
        # account -> (record times, amounts, balance after each record)
        self._accounts: Dict[str, Tuple[List[int], List[int], List[int]]] = {}

    def add_record(self, account: str, amount: int, timestamp: int) -> None:
        """Store a signed change of amount to account at timestamp.

        Raise ValueError for a bad argument.
        """
        _check_name(account)
        if isinstance(amount, bool) or not isinstance(amount, int) or amount == 0:
            raise ValueError("an amount must be a nonzero integer")
        _check_time(timestamp)
        times, amounts, balances = self._accounts.setdefault(account, ([], [], []))
        index = bisect_right(times, timestamp)  # after the records that tie
        times.insert(index, timestamp)
        amounts.insert(index, amount)
        balances.insert(index, balances[index - 1] if index else 0)
        for i in range(index, len(balances)):
            balances[i] += amount

    def balance(self, account: str, timestamp: int) -> int:
        """Return the sum of the account's records at or before timestamp.

        Return 0 for an unknown account. Raise ValueError for a bad argument.
        """
        _check_name(account)
        _check_time(timestamp)
        if account not in self._accounts:
            return 0
        times, _, balances = self._accounts[account]
        count = bisect_right(times, timestamp)
        return balances[count - 1] if count else 0

    def records(self, account: str, start: int, end: int) -> List[Tuple[int, int]]:
        """Return (timestamp, amount) pairs with start <= timestamp <= end.

        The pairs are in time order, and ties keep the order in which they
        were added. Return [] for an unknown account. Raise ValueError for a
        bad argument or for start after end.
        """
        _check_name(account)
        _check_time(start)
        _check_time(end)
        if start > end:
            raise ValueError("start must not be after end")
        if account not in self._accounts:
            return []
        times, amounts, _ = self._accounts[account]
        low, high = bisect_left(times, start), bisect_right(times, end)
        return list(zip(times[low:high], amounts[low:high]))
