"""First visitor who has come exactly once.

VisitorTracker keeps the one-time customers in arrival order and the repeat customers in a
set, so both visit() and firstUniqueVisitor() take O(1) amortized time. The other classes
build on it:

- FirstUnique is the integer queue variant.
- ConcurrentVisitorTracker shards the customers by ID and is safe to call from many threads.
- DurableVisitorTracker adds a write-ahead log and snapshots, so the state survives a restart.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Iterable, Optional, Union

NO_UNIQUE = -1


def _require_int(value: int, name: str, minimum: int) -> None:
    """Raise ValueError unless value is a real integer that is at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


class VisitorTracker:
    """Tracks a stream of visits and reports the earliest one-time customer."""

    def __init__(self) -> None:
        self._once: dict[int, None] = {}    # insertion order is arrival order
        self._repeated: set[int] = set()

    def visit(self, customer_id: int) -> None:
        """Record one visit by this customer."""
        _require_int(customer_id, "customer_id", 0)
        if customer_id in self._repeated:
            return
        if customer_id in self._once:
            del self._once[customer_id]
            self._repeated.add(customer_id)
        else:
            self._once[customer_id] = None

    def firstUniqueVisitor(self) -> Optional[int]:
        """Return the earliest customer with exactly one visit, or None."""
        return next(iter(self._once), None)

    def delete_customer(self, customer_id: int) -> bool:
        """Erase this customer's history. Return True if there was any."""
        _require_int(customer_id, "customer_id", 0)
        if customer_id in self._once:
            del self._once[customer_id]
            return True
        if customer_id in self._repeated:
            self._repeated.remove(customer_id)
            return True
        return False

    def export_state(self) -> tuple[list[int], list[int]]:
        """Return the one-time customers in arrival order, and the repeat customers."""
        return list(self._once), list(self._repeated)


class FirstUnique:
    """A queue of integers that reports its first value with exactly one occurrence."""

    def __init__(self, nums: Iterable[int]) -> None:
        self._tracker = VisitorTracker()
        for value in nums:
            self.add(value)

    def showFirstUnique(self) -> int:
        """Return the first unique value, or NO_UNIQUE if there is none."""
        first = self._tracker.firstUniqueVisitor()
        return NO_UNIQUE if first is None else first

    def add(self, value: int) -> None:
        """Append one value to the queue."""
        _require_int(value, "value", 1)
        self._tracker.visit(value)


class _Shard:
    """One partition of the customers, with its own lock."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.tracker = VisitorTracker()
        self.arrival: dict[int, int] = {}   # customer ID -> global arrival number


class ConcurrentVisitorTracker:
    """A thread-safe tracker that partitions customers across independently locked shards."""

    SHARD_COUNT = 16

    def __init__(self) -> None:
        self._shards = [_Shard() for _ in range(self.SHARD_COUNT)]
        self._clock_lock = threading.Lock()
        self._clock = 0

    def visit(self, customer_id: int) -> None:
        """Record one visit by this customer."""
        _require_int(customer_id, "customer_id", 0)
        shard = self._shard_for(customer_id)
        with shard.lock:
            if customer_id not in shard.arrival:
                shard.arrival[customer_id] = self._next_arrival()
            shard.tracker.visit(customer_id)

    def firstUniqueVisitor(self) -> Optional[int]:
        """Return the earliest customer with exactly one visit, or None."""
        # Every reader takes the locks in the same order, so readers cannot deadlock.
        for shard in self._shards:
            shard.lock.acquire()
        try:
            heads = []
            for shard in self._shards:
                head = shard.tracker.firstUniqueVisitor()
                if head is not None:
                    heads.append((shard.arrival[head], head))
            return min(heads)[1] if heads else None
        finally:
            for shard in self._shards:
                shard.lock.release()

    def delete_customer(self, customer_id: int) -> bool:
        """Erase this customer's history. Return True if there was any."""
        _require_int(customer_id, "customer_id", 0)
        shard = self._shard_for(customer_id)
        with shard.lock:
            return shard.tracker.delete_customer(customer_id)

    def _shard_for(self, customer_id: int) -> _Shard:
        return self._shards[customer_id % self.SHARD_COUNT]

    def _next_arrival(self) -> int:
        with self._clock_lock:
            number = self._clock
            self._clock += 1
            return number


class DurableVisitorTracker:
    """A tracker whose state survives a restart, using a write-ahead log and a snapshot."""

    def __init__(self, folder: Union[str, Path]) -> None:
        self._folder = Path(folder)
        self._snapshot_path = self._folder / "snapshot.json"
        self._tracker = VisitorTracker()
        self._last_event = -1
        self._load_snapshot()
        self._log = open(self._folder / "events.log", "a+b", buffering=0)
        self._sync_folder()
        self._log_size = 0                  # bytes of complete records
        self._replay_log()

    def visit(self, customer_id: int, event_number: int) -> bool:
        """Record one visit. Return False if this event was already recorded."""
        return self._record("visit", customer_id, event_number)

    def delete_customer(self, customer_id: int, event_number: int) -> bool:
        """Erase this customer's history. Return False if this event was already recorded."""
        return self._record("delete", customer_id, event_number)

    def firstUniqueVisitor(self) -> Optional[int]:
        """Return the earliest customer with exactly one visit, or None."""
        return self._tracker.firstUniqueVisitor()

    def compact(self) -> None:
        """Write the current state to a snapshot and empty the log."""
        once, repeated = self._tracker.export_state()
        state = {"last_event": self._last_event, "once": once, "repeated": repeated}
        temporary = self._folder / "snapshot.tmp"
        with open(temporary, "wb") as out:
            out.write(json.dumps(state).encode())
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, self._snapshot_path)
        self._sync_folder()
        self._log.truncate(0)
        self._log_size = 0
        os.fsync(self._log.fileno())

    def close(self) -> None:
        """Release the log file."""
        self._log.close()

    def _record(self, kind: str, customer_id: int, event_number: int) -> bool:
        _require_int(customer_id, "customer_id", 0)
        _require_int(event_number, "event_number", 0)
        if event_number <= self._last_event:
            return False
        self._append_to_log([kind, customer_id, event_number])
        self._apply(kind, customer_id, event_number)
        return True

    def _append_to_log(self, record: list) -> None:
        line = json.dumps(record).encode() + b"\n"
        self._log.truncate(self._log_size)  # remove the remains of a failed write
        if self._log.write(line) != len(line):
            raise OSError("the log record was only partly written")
        os.fsync(self._log.fileno())
        self._log_size += len(line)

    def _apply(self, kind: str, customer_id: int, event_number: int) -> None:
        if kind == "visit":
            self._tracker.visit(customer_id)
        else:
            self._tracker.delete_customer(customer_id)
        self._last_event = event_number

    def _load_snapshot(self) -> None:
        if not self._snapshot_path.exists():
            return
        state = json.loads(self._snapshot_path.read_bytes())
        for customer_id in state["once"]:
            self._tracker.visit(customer_id)
        for customer_id in state["repeated"]:
            self._tracker.visit(customer_id)
            self._tracker.visit(customer_id)
        self._last_event = state["last_event"]

    def _replay_log(self) -> None:
        """Apply the logged events that the snapshot does not cover yet."""
        self._log.seek(0)
        for line in self._log.readall().splitlines(keepends=True):
            if not line.endswith(b"\n"):
                break                       # the last record was cut short by a crash
            kind, customer_id, event_number = json.loads(line)
            if event_number >= self._last_event:
                self._apply(kind, customer_id, event_number)
            self._log_size += len(line)

    def _sync_folder(self) -> None:
        """Flush the folder entry, so that new and renamed files are durable."""
        handle = os.open(self._folder, os.O_RDONLY)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)
