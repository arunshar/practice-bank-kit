"""d053: remove qualifying orders one at a time until none qualifies."""
from collections import deque
from heapq import heappop, heappush
from typing import Any, Callable, List, Optional, Sequence, Tuple, TypeVar

T = TypeVar("T")
Rule = Callable[[Optional[T], T, Optional[T]], bool]

_END = -1  # marks "no neighbor on this side"


class _Line:
    """The orders that are still present, with O(1) removal from the middle."""

    def __init__(self, orders: Sequence[T], eligible: "Rule[T]") -> None:
        self.items: List[T] = list(orders)
        if any(item is None for item in self.items):
            raise ValueError("an order must not be None")
        n = len(self.items)
        self.eligible = eligible
        self.left = [i - 1 for i in range(n)]  # the first entry is _END
        self.right = [i + 1 if i + 1 < n else _END for i in range(n)]

    def qualifies(self, i: int) -> bool:
        a, b = self.left[i], self.right[i]
        return bool(self.eligible(
            None if a == _END else self.items[a],
            self.items[i],
            None if b == _END else self.items[b],
        ))

    def remove(self, i: int) -> Tuple[int, int]:
        """Unlink position i and return its former neighbors."""
        a, b = self.left[i], self.right[i]
        if a != _END:
            self.right[a] = b
        if b != _END:
            self.left[b] = a
        return a, b


def removal_order(orders: Sequence[T], eligible: "Rule[T]") -> List[T]:
    """Return the removed orders in removal order.

    Repeatedly remove the qualifying order closest to the front, until none
    qualifies. eligible(left, order, right) receives the current neighbors,
    with None for a missing one. The input is not changed.
    """
    line = _Line(orders, eligible)
    removed: List[T] = []
    cur = 0 if line.items else _END
    # Invariant: no present order in front of cur qualifies.
    while cur != _END:
        if line.qualifies(cur):
            removed.append(line.items[cur])
            a, b = line.remove(cur)
            # Only a and b have new neighbors, and a is the one in front.
            cur = a if a != _END else b
        else:
            cur = line.right[cur]
    return removed


def removal_order_longest_waiting(orders: Sequence[T], eligible: "Rule[T]") -> List[T]:
    """Return the removed orders when the longest waiting order goes first.

    Orders that qualify at the start wait in list order. After a removal the
    left neighbor, then the right neighbor, joins the end of the line if it
    qualifies and is not already waiting. An order that does not qualify at
    its turn leaves the line and may join again later.
    """
    line = _Line(orders, eligible)
    waiting = [False] * len(line.items)
    queue: "deque[int]" = deque()

    def offer(i: int) -> None:
        if i != _END and not waiting[i] and line.qualifies(i):
            waiting[i] = True
            queue.append(i)

    for i in range(len(line.items)):
        offer(i)

    removed: List[T] = []
    while queue:
        # A waiting order is always present: only its own turn can remove it.
        i = queue.popleft()
        waiting[i] = False
        if not line.qualifies(i):
            continue
        removed.append(line.items[i])
        for neighbor in line.remove(i):
            offer(neighbor)
    return removed


def removal_order_by_key(
    orders: Sequence[T], eligible: "Rule[T]", key: Callable[[T], Any]
) -> List[T]:
    """Return the removed orders when the smallest key(order) goes first.

    Equal keys are broken by position, front first. Only orders that qualify
    at the moment of removal are removed.
    """
    line = _Line(orders, eligible)
    waiting = [False] * len(line.items)
    heap: List[Tuple[Any, int]] = []

    def offer(i: int) -> None:
        if i != _END and not waiting[i] and line.qualifies(i):
            waiting[i] = True
            heappush(heap, (key(line.items[i]), i))

    for i in range(len(line.items)):
        offer(i)

    removed: List[T] = []
    while heap:
        _, i = heappop(heap)
        waiting[i] = False
        if not line.qualifies(i):
            continue
        removed.append(line.items[i])
        for neighbor in line.remove(i):
            offer(neighbor)
    return removed


def _check_limit(value: float) -> None:
    if not value >= 0:  # also rejects NaN
        raise ValueError("the limit must be zero or larger")


def within_distance(limit: float) -> "Rule[float]":
    """Return a rule: some current neighbor is at most limit away."""
    _check_limit(limit)

    def rule(left: Optional[float], order: float, right: Optional[float]) -> bool:
        return any(n is not None and abs(n - order) <= limit for n in (left, right))

    return rule


def inside_time_window(window: float) -> "Rule[float]":
    """Return a rule: every current neighbor is at most window away."""
    _check_limit(window)

    def rule(left: Optional[float], order: float, right: Optional[float]) -> bool:
        return all(n is None or abs(n - order) <= window for n in (left, right))

    return rule
