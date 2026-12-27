"""g032: locker allocation that hands out the smallest free locker.

The module holds four pieces:

* LockerSystem: the base allocator. It keeps a min-heap of freed lockers plus a
  counter for lockers never used, so start-up cost does not depend on N.
* process_operations: a thin wrapper that runs a list of (op, user) pairs.
* LifoLockerSystem: Variant 2, which reuses the most recently freed locker.
* SizedLockerSystem: Variant 3, which keeps one min-heap per size class.
"""

from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Sequence, Tuple


class LockerError(Exception):
    """Raised on an invalid operation, such as a double STORE or a full building."""


class LockerSystem:
    """Smallest-free-number locker allocator.

    Lockers below ``self._next_fresh`` have been used at least once. A used
    locker that is free again sits in ``self._freed``. Every locker at or above
    ``self._next_fresh`` is free and has never been used. The smallest free
    locker is therefore the smaller of the heap top and ``self._next_fresh``.
    Each operation costs O(log F), where F is the number of freed lockers.
    """

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self._n = n
        self._next_fresh = 1                # smallest never-used locker
        self._freed: List[int] = []         # min-heap of reused-and-free lockers
        self._user_to_locker: Dict[str, int] = {}
        self._locker_to_user: Dict[int, str] = {}

    def store(self, user: str) -> int:
        """Give ``user`` the smallest free locker and return its number."""
        if user in self._user_to_locker:
            raise LockerError(f"user {user!r} already holds a locker")
        # Every freed locker is below _next_fresh, so the heap top wins when present.
        if self._freed:
            locker = heapq.heappop(self._freed)
        elif self._next_fresh <= self._n:
            locker = self._next_fresh
            self._next_fresh += 1
        else:
            raise LockerError("no free locker")
        self._user_to_locker[user] = locker
        self._locker_to_user[locker] = user
        return locker

    def pickup(self, user: str) -> int:
        """Free the locker that ``user`` holds and return its number."""
        locker = self._user_to_locker.pop(user, None)
        if locker is None:
            raise LockerError(f"user {user!r} holds no locker")
        del self._locker_to_user[locker]
        heapq.heappush(self._freed, locker)
        return locker

    def holder(self, locker: int) -> str | None:
        """Return the user in ``locker``, or None when it is free (Follow-up 3)."""
        return self._locker_to_user.get(locker)

    def free_count(self) -> int:
        """Return how many lockers are currently free."""
        return self._n - len(self._user_to_locker)


def process_operations(n: int, ops: Iterable[Tuple[str, str]]) -> List[int]:
    """Run (op, user) pairs on a fresh LockerSystem and return the printed numbers."""
    system = LockerSystem(n)
    out: List[int] = []
    for op, user in ops:
        if op == "STORE":
            out.append(system.store(user))
        elif op == "PICKUP":
            out.append(system.pickup(user))
        else:
            raise ValueError(f"unknown operation {op!r}")
    return out


def parse_and_run(text: str) -> List[int]:
    """Parse the practice-page input format and return the output numbers."""
    tokens = text.split()
    if not tokens:
        return []
    n, q = int(tokens[0]), int(tokens[1])
    ops = [(tokens[2 + 2 * i], tokens[3 + 2 * i]) for i in range(q)]
    return process_operations(n, ops)


class LifoLockerSystem:
    """Variant 2: reuse the most recently freed locker first.

    A plain list works as a stack of freed lockers. When the stack is empty,
    the next never-used locker is handed out. Every operation is O(1).
    """

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self._n = n
        self._next_fresh = 1
        self._stack: List[int] = []
        self._user_to_locker: Dict[str, int] = {}

    def store(self, user: str) -> int:
        if user in self._user_to_locker:
            raise LockerError(f"user {user!r} already holds a locker")
        if self._stack:
            locker = self._stack.pop()
        elif self._next_fresh <= self._n:
            locker = self._next_fresh
            self._next_fresh += 1
        else:
            raise LockerError("no free locker")
        self._user_to_locker[user] = locker
        return locker

    def pickup(self, user: str) -> int:
        locker = self._user_to_locker.pop(user, None)
        if locker is None:
            raise LockerError(f"user {user!r} holds no locker")
        self._stack.append(locker)
        return locker


class SizedLockerSystem:
    """Variant 3: lockers have size classes, and items take the smallest class that fits.

    ``sizes[i]`` is the size class of locker ``i + 1``. Each class keeps its own
    min-heap of free locker numbers. A STORE of size ``s`` scans classes from
    ``s`` upward and takes the top of the first non-empty heap. With K classes,
    a STORE costs O(K + log N) and a PICKUP costs O(log N).
    """

    def __init__(self, sizes: Sequence[int]) -> None:
        if any(s < 1 for s in sizes):
            raise ValueError("size classes start at 1")
        self._size_of: Dict[int, int] = {}
        self._heaps: Dict[int, List[int]] = {}
        for idx, s in enumerate(sizes, start=1):
            self._size_of[idx] = s
            self._heaps.setdefault(s, []).append(idx)
        for heap in self._heaps.values():
            heapq.heapify(heap)  # numbers were appended in order, heapify is a safe no-op
        self._classes = sorted(self._heaps)
        self._user_to_locker: Dict[str, int] = {}

    def store(self, user: str, item_size: int) -> int:
        if user in self._user_to_locker:
            raise LockerError(f"user {user!r} already holds a locker")
        for s in self._classes:
            if s >= item_size and self._heaps[s]:
                locker = heapq.heappop(self._heaps[s])
                self._user_to_locker[user] = locker
                return locker
        raise LockerError(f"no free locker fits size {item_size}")

    def pickup(self, user: str) -> int:
        locker = self._user_to_locker.pop(user, None)
        if locker is None:
            raise LockerError(f"user {user!r} holds no locker")
        heapq.heappush(self._heaps[self._size_of[locker]], locker)
        return locker


if __name__ == "__main__":
    import sys

    print("\n".join(map(str, parse_and_run(sys.stdin.read()))))
