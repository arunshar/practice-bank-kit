"""u005: First visitor who has come exactly once."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Iterable, Optional, Union

NO_UNIQUE = -1


def _check_int(value: int, name: str, lowest: int) -> None:
    """Reject anything that is not an integer of at least lowest (bool is a subclass of int)."""
    if not isinstance(value, int) or isinstance(value, bool) or value < lowest:
        raise ValueError(f"{name} must be an integer >= {lowest}, got {value!r}")


# ---------------------------------------------------------------- base problem

class _Node:
    """One link of the doubly linked list of customers with exactly one visit."""

    __slots__ = ("customer_id", "prev", "next")

    def __init__(self, customer_id: Optional[int] = None) -> None:
        self.customer_id = customer_id
        # A new node points at itself, so a lone sentinel is an empty circular list.
        self.prev: _Node = self
        self.next: _Node = self


class VisitorTracker:
    """Base problem, plus the delete follow-up."""

    def __init__(self) -> None:
        # The sentinel sits between the tail and the head, so no link is ever None.
        self._sentinel = _Node()
        # Missing key: no visit yet. Node: exactly one visit. None: two or more visits.
        self._record: dict[int, Optional[_Node]] = {}

    def visit(self, customer_id: int) -> None:
        """Record one visit by this customer."""
        _check_int(customer_id, "customer_id", 0)
        if customer_id not in self._record:
            node = _Node(customer_id)
            self._append(node)
            self._record[customer_id] = node
            return
        node = self._record[customer_id]
        if node is not None:            # this is the second visit
            self._unlink(node)
            self._record[customer_id] = None
        # From the third visit on, nothing changes.

    def firstUniqueVisitor(self) -> Optional[int]:
        """Return the earliest customer with exactly one visit, or None if there is none."""
        # The sentinel itself carries None, so the empty case needs no branch.
        return self._sentinel.next.customer_id

    def delete_customer(self, customer_id: int) -> bool:
        """Forget every visit by this customer. Return True if there was any visit to forget."""
        _check_int(customer_id, "customer_id", 0)
        if customer_id not in self._record:
            return False
        node = self._record.pop(customer_id)
        if node is not None:
            self._unlink(node)
        return True

    def _append(self, node: _Node) -> None:
        tail = self._sentinel.prev
        node.prev, node.next = tail, self._sentinel
        tail.next = node
        self._sentinel.prev = node

    @staticmethod
    def _unlink(node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _export(self) -> tuple[list[int], list[int]]:
        """List the one-time customers, earliest first, and then the repeat customers."""
        once = []
        node = self._sentinel.next
        while node is not self._sentinel:
            once.append(node.customer_id)
            node = node.next
        return once, [cid for cid, entry in self._record.items() if entry is None]


# ------------------------------------------- variant 1: a queue of integers

class FirstUnique:
    """Variant 1."""

    def __init__(self, nums: Iterable[int]) -> None:
        self._tracker = VisitorTracker()
        for value in nums:
            self.add(value)

    def showFirstUnique(self) -> int:
        """Return the first value that occurs exactly once, or NO_UNIQUE if there is none."""
        first = self._tracker.firstUniqueVisitor()
        # Compare with None. A truth test would be wrong for a value of 0.
        return NO_UNIQUE if first is None else first

    def add(self, value: int) -> None:
        """Append one value to the queue."""
        _check_int(value, "value", 1)
        self._tracker.visit(value)


# ------------------------------------- follow-up 1: calls from many threads

_SHARD_COUNT = 16


class _Shard:
    """The customers whose ID has one particular remainder."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.tracker = VisitorTracker()
        # The global position of each customer's first visit.
        self.ticket: dict[int, int] = {}


class ConcurrentVisitorTracker:
    """Follow-up 1. Several threads may call the methods at the same time."""

    def __init__(self) -> None:
        self._shards = [_Shard() for _ in range(_SHARD_COUNT)]
        self._ticket_lock = threading.Lock()
        self._next_ticket = 0

    def visit(self, customer_id: int) -> None:
        """Record one visit by this customer."""
        _check_int(customer_id, "customer_id", 0)
        shard = self._shards[customer_id % _SHARD_COUNT]
        with shard.lock:
            if customer_id not in shard.ticket:
                # The ticket is drawn while the shard lock is held. Tickets therefore
                # rise along each shard's list, and its head has its smallest ticket.
                with self._ticket_lock:
                    shard.ticket[customer_id] = self._next_ticket
                    self._next_ticket += 1
            shard.tracker.visit(customer_id)

    def firstUniqueVisitor(self) -> Optional[int]:
        """Return the earliest customer with exactly one visit, or None if there is none."""
        held = []
        try:
            # Holding every lock gives one consistent moment. All readers take the
            # locks in the same order and a visit takes one, so there is no deadlock.
            for shard in self._shards:
                shard.lock.acquire()
                held.append(shard)
            best = None
            for shard in self._shards:
                head = shard.tracker.firstUniqueVisitor()
                if head is not None:
                    candidate = (shard.ticket[head], head)
                    if best is None or candidate < best:
                        best = candidate
            return None if best is None else best[1]
        finally:
            for shard in held:
                shard.lock.release()

    def delete_customer(self, customer_id: int) -> bool:
        """Forget every visit by this customer. Return True if there was any visit to forget."""
        _check_int(customer_id, "customer_id", 0)
        shard = self._shards[customer_id % _SHARD_COUNT]
        with shard.lock:
            shard.ticket.pop(customer_id, None)
            return shard.tracker.delete_customer(customer_id)


# ------------------------------------------- follow-up 2: survive a restart

class DurableVisitorTracker:
    """Follow-up 2. A new object on the same folder continues where the last one stopped."""

    def __init__(self, folder: Union[str, Path]) -> None:
        self._folder = Path(folder)
        self._snapshot_path = self._folder / "snapshot.json"
        self._tracker = VisitorTracker()
        self._last_event = -1
        self._load_snapshot()
        # Unbuffered, so that a write either reaches the system or raises here.
        self._log = open(self._folder / "visits.log", "a+b", buffering=0)
        self._sync_folder()             # a new log file must itself survive a power cut
        self._log_size = 0              # the length of the complete records
        self._replay_log()

    def visit(self, customer_id: int, event_number: int) -> bool:
        """Record one visit. Return True if the event is new, and False if it is a repeat."""
        return self._handle("visit", customer_id, event_number)

    def delete_customer(self, customer_id: int, event_number: int) -> bool:
        """Forget every visit by this customer.

        Return True if the event is new, and False if it is a repeat.
        """
        return self._handle("delete", customer_id, event_number)

    def firstUniqueVisitor(self) -> Optional[int]:
        """Return the earliest customer with exactly one visit, or None if there is none."""
        return self._tracker.firstUniqueVisitor()

    def compact(self) -> None:
        """Shrink the stored files to what the current customers need. No answer changes."""
        once, repeated = self._tracker._export()
        state = {"last_event": self._last_event, "once": once, "repeated": repeated}
        temporary = self._folder / "snapshot.tmp"
        with open(temporary, "wb") as out:
            out.write(json.dumps(state).encode())
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, self._snapshot_path)
        self._sync_folder()
        # A crash before this line leaves old records in the log. The replay skips
        # them, because their numbers are not above last_event.
        self._log.truncate(0)
        self._log_size = 0
        os.fsync(self._log.fileno())

    def close(self) -> None:
        """Release the files. The object must not be used afterwards."""
        self._log.close()

    def _handle(self, kind: str, customer_id: int, event_number: int) -> bool:
        _check_int(customer_id, "customer_id", 0)
        _check_int(event_number, "event_number", 0)
        if event_number <= self._last_event:
            return False
        self._write([kind, customer_id, event_number])      # disk first, memory second
        self._apply(kind, customer_id, event_number)
        return True

    def _write(self, record: list) -> None:
        line = json.dumps(record).encode() + b"\n"
        self._log.truncate(self._log_size)      # drop what a failed write left behind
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
        for customer_id in state["once"]:       # the list is in arrival order
            self._tracker.visit(customer_id)
        for customer_id in state["repeated"]:
            self._tracker.visit(customer_id)
            self._tracker.visit(customer_id)
        self._last_event = state["last_event"]

    def _replay_log(self) -> None:
        self._log.seek(0)
        for line in self._log.readall().splitlines(keepends=True):
            if not line.endswith(b"\n"):
                break                   # a crash cut the last record short
            kind, customer_id, event_number = json.loads(line)
            if event_number > self._last_event:
                self._apply(kind, customer_id, event_number)
            self._log_size += len(line)

    def _sync_folder(self) -> None:
        """Make new and renamed files in the folder durable (POSIX systems)."""
        handle = os.open(self._folder, os.O_RDONLY)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)


if __name__ == "__main__":
    demo = VisitorTracker()
    for cid in (7, 3, 7, 3):
        demo.visit(cid)
        print(f"visit({cid}) -> first one-time visitor is {demo.firstUniqueVisitor()}")
