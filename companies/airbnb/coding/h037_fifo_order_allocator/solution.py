"""h037: fill an order from inventory batches, oldest stock first."""

from __future__ import annotations

from collections import deque
from typing import Deque, Iterable, List, Set, Tuple

_ASCII_DIGITS = frozenset("0123456789")


def _check_quantity(value: object, name: str) -> int:
    """Return value if it is a non-negative int, else raise ValueError."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")
    return value


def _check_batch(reference_id: object, available: object, seen: Set[str]) -> None:
    """Raise ValueError for a bad or repeated id, or for a bad quantity."""
    if (
        not isinstance(reference_id, str)
        or not reference_id
        or any(ch.isspace() for ch in reference_id)
    ):
        raise ValueError(f"invalid reference_id {reference_id!r}")
    if reference_id in seen:
        raise ValueError(f"duplicate reference_id {reference_id!r}")
    _check_quantity(available, "available")
    seen.add(reference_id)


def allocate_order(
    quantity: int,
    batches: Iterable[Tuple[str, int]],
    all_or_nothing: bool = False,
) -> Tuple[List[Tuple[str, int]], int]:
    """Fill one order from batches that are listed from oldest to newest.

    Return (allocations, unfulfilled). allocations lists (reference_id,
    allocated) for every batch that is used, in the order of allocation.
    unfulfilled is the number of units that are still missing.
    With all_or_nothing=True, an order that cannot be filled completely
    returns ([], quantity). Raise ValueError for invalid input.
    """
    remaining = _check_quantity(quantity, "quantity")
    seen: Set[str] = set()
    allocations: List[Tuple[str, int]] = []
    for reference_id, available in batches:
        # The loop keeps going after the order is full only to validate the rest.
        _check_batch(reference_id, available, seen)
        taken = min(remaining, available)
        if taken > 0:
            allocations.append((reference_id, taken))
            remaining -= taken
    if all_or_nothing and remaining > 0:
        return [], quantity
    return allocations, remaining


def _parse_count(token: str) -> int:
    """Read a non-negative integer that uses only ASCII digits."""
    if not token or any(ch not in _ASCII_DIGITS for ch in token):
        raise ValueError(f"expected a non-negative integer, got {token!r}")
    return int(token)


def run_order(text: str) -> str:
    """Read one order in the line format and return the text to print.

    The input has the order quantity, the number of batches, and then one
    "reference_id quantity" line per batch. The result has one
    "reference_id allocated" line per used batch, and a last line
    "UNFULFILLED missing" when the stock is too small. Lines are joined
    with a newline. Blank input returns "". Raise ValueError for bad input.
    """
    lines = [line.strip() for line in text.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return ""
    if len(lines) < 2:
        raise ValueError("the number of batches is missing")
    quantity = _parse_count(lines[0])
    count = _parse_count(lines[1])
    if len(lines) - 2 != count:
        raise ValueError(f"expected {count} batch lines, got {len(lines) - 2}")

    batches: List[Tuple[str, int]] = []
    for line in lines[2:]:
        fields = line.split()
        if len(fields) != 2:
            raise ValueError(f"expected 'reference_id quantity', got {line!r}")
        batches.append((fields[0], _parse_count(fields[1])))

    allocations, unfulfilled = allocate_order(quantity, batches)
    output = [f"{reference_id} {taken}" for reference_id, taken in allocations]
    if unfulfilled > 0:
        output.append(f"UNFULFILLED {unfulfilled}")
    return "\n".join(output)


def allocate_unordered(
    quantity: int, batches: Iterable[Tuple[str, int, int]]
) -> Tuple[List[Tuple[str, int]], int]:
    """Fill one order from (reference_id, available, received_at) batches.

    The batches come in any order, and a smaller received_at is older.
    Batches with equal times are used in their input order. Return the same
    pair as allocate_order. Raise ValueError for invalid input.
    """
    batches = list(batches)  # An iterator could be read only once.
    for _, _, received_at in batches:
        if isinstance(received_at, bool) or not isinstance(received_at, int):
            raise ValueError(f"received_at must be an integer, got {received_at!r}")
    # sorted() is stable, so ties keep their input order.
    ordered = sorted(batches, key=lambda batch: batch[2])
    return allocate_order(quantity, [(ref, available) for ref, available, _ in ordered])


class OrderAllocator:
    """Keep the stock between orders and fill each order from the oldest units."""

    def __init__(self, batches: Iterable[Tuple[str, int]] = ()) -> None:
        """Start with batches that are listed from oldest to newest."""
        self._stock: Deque[Tuple[str, int]] = deque()  # Holds only non-empty batches.
        self._seen: Set[str] = set()
        self._total = 0
        for reference_id, available in batches:
            self.receive(reference_id, available)

    def receive(self, reference_id: str, available: int) -> None:
        """Add a batch that is newer than every earlier batch.

        Raise ValueError for a bad quantity, or for an id that is invalid or
        was used before, even if that batch is now empty.
        """
        _check_batch(reference_id, available, self._seen)
        if available > 0:
            self._stock.append((reference_id, available))
            self._total += available

    def allocate(
        self, quantity: int, all_or_nothing: bool = False
    ) -> Tuple[List[Tuple[str, int]], int]:
        """Fill one order, remove its units from the stock, and report it.

        Return (allocations, unfulfilled) as allocate_order does. With
        all_or_nothing=True, an order that cannot be filled completely
        returns ([], quantity) and leaves the stock unchanged.
        Raise ValueError for an invalid quantity.
        """
        remaining = _check_quantity(quantity, "quantity")
        if all_or_nothing and remaining > self._total:
            return [], remaining
        allocations: List[Tuple[str, int]] = []
        while remaining > 0 and self._stock:
            reference_id, available = self._stock[0]
            taken = min(remaining, available)
            allocations.append((reference_id, taken))
            remaining -= taken
            self._total -= taken
            if taken == available:
                self._stock.popleft()
            else:
                self._stock[0] = (reference_id, available - taken)
        return allocations, remaining

    def total_available(self) -> int:
        """Return the number of units left in all batches."""
        return self._total

    def remaining_batches(self) -> List[Tuple[str, int]]:
        """Return (reference_id, available) for non-empty batches, oldest first."""
        return list(self._stock)


if __name__ == "__main__":
    import sys

    sys.stdout.write(run_order(sys.stdin.read()))
