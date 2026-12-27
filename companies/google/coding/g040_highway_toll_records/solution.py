"""g040: Highway toll record processing with a directed fare table.

The core idea is one pass over the records with a hash map from plate to the
last checkpoint where that plate was seen. Each record costs O(1) on average.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Record = Tuple[str, int]
FareTable = Sequence[Sequence[int]]


def total_toll(fare: FareTable, records: Iterable[Record]) -> int:
    """Return the total toll for all vehicles over the day.

    The first record of each plate is free. Every later record adds
    fare[previous checkpoint][current checkpoint]. Python ints never overflow,
    and the comment in solution.md explains the 64-bit need in other languages.
    """
    last_seen: Dict[str, int] = {}
    total = 0
    for plate, checkpoint in records:
        prev = last_seen.get(plate)
        if prev is not None:
            total += fare[prev][checkpoint]
        last_seen[plate] = checkpoint
    return total


def per_vehicle_toll(fare: FareTable, records: Iterable[Record]) -> Dict[str, int]:
    """Variant 1: return each plate's total toll. Plates seen once map to 0."""
    last_seen: Dict[str, int] = {}
    bills: Dict[str, int] = {}
    for plate, checkpoint in records:
        prev = last_seen.get(plate)
        if prev is None:
            bills[plate] = 0
        else:
            bills[plate] += fare[prev][checkpoint]
        last_seen[plate] = checkpoint
    return bills


class TollProcessor:
    """Variant 2: streaming processor that charges each record as it arrives."""

    def __init__(self, fare: FareTable) -> None:
        n = len(fare)
        if any(len(row) != n for row in fare):
            raise ValueError("fare table must be square")
        self._fare = fare
        self._n = n
        self._last_seen: Dict[str, int] = {}
        self.total = 0

    def process(self, plate: str, checkpoint: int) -> int:
        """Record one sighting and return the charge for this record."""
        if not 0 <= checkpoint < self._n:
            raise ValueError(f"checkpoint {checkpoint} out of range")
        prev = self._last_seen.get(plate)
        charge = 0 if prev is None else self._fare[prev][checkpoint]
        self._last_seen[plate] = checkpoint
        self.total += charge
        return charge

    def last_checkpoint(self, plate: str) -> Optional[int]:
        """Return the last checkpoint for a plate, or None if never seen."""
        return self._last_seen.get(plate)


def parse_and_solve(text: str) -> int:
    """Variant 3: parse the practice-page text format and return the total.

    Format: "N M", then N rows of N fares, then M lines "license checkpoint".
    """
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("missing header")
    n, m = int(tokens[0]), int(tokens[1])
    pos = 2
    need = n * n + 2 * m
    if len(tokens) - pos < need:
        raise ValueError("input is truncated")
    fare: List[List[int]] = []
    for _ in range(n):
        fare.append([int(t) for t in tokens[pos:pos + n]])
        pos += n
    processor = TollProcessor(fare)
    for _ in range(m):
        plate, cp = tokens[pos], int(tokens[pos + 1])
        pos += 2
        processor.process(plate, cp)
    return processor.total


def total_toll_multiday(fare: FareTable, records: Iterable[Tuple[int, str, int]]) -> int:
    """Variant 4: records are (day, plate, checkpoint) with non-decreasing day.

    The first record of each plate on each day is free again. Clearing the map
    at each day boundary keeps memory bounded by one day's distinct plates.
    """
    last_seen: Dict[str, int] = {}
    current_day: Optional[int] = None
    total = 0
    for day, plate, checkpoint in records:
        if day != current_day:
            if current_day is not None and day < current_day:
                raise ValueError("days must be non-decreasing")
            last_seen.clear()
            current_day = day
        prev = last_seen.get(plate)
        if prev is not None:
            total += fare[prev][checkpoint]
        last_seen[plate] = checkpoint
    return total


if __name__ == "__main__":  # pragma: no cover
    import sys

    print(parse_and_solve(sys.stdin.read()))
