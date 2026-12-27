"""o022: rebalance shards with overlapping key ranges.

All ranges are inclusive at both ends: Shard("A", 0, 4) holds keys 0, 1, 2, 3, 4.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass(frozen=True)
class Shard:
    id: str
    start: int
    end: int


def _check_int(value: object, name: str) -> None:
    """Reject bool and every other non-integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _by_position(shard: Shard) -> tuple[int, int, str]:
    return (shard.start, shard.end, shard.id)


class ShardManager:
    def __init__(self, limit: int) -> None:
        _check_int(limit, "limit")
        if limit < 1:
            raise ValueError(f"limit must be at least 1, got {limit}")
        self._limit = limit
        self._shards: dict[str, Shard] = {}

    def add_shard(self, shard_id: str, start: int, end: int) -> None:
        """Register a shard that holds every key from start to end, both included."""
        if not isinstance(shard_id, str) or not shard_id:
            raise ValueError(f"shard id must be a non-empty string, got {shard_id!r}")
        if shard_id in self._shards:
            raise ValueError(f"shard {shard_id!r} already exists")
        _check_int(start, "start")
        _check_int(end, "end")
        if start > end:
            raise ValueError(f"start {start} is after end {end}")
        self._shards[shard_id] = Shard(shard_id, start, end)

    def remove_shard(self, shard_id: str) -> None:
        """Forget this shard. Raise ValueError when the id is unknown."""
        if not isinstance(shard_id, str) or shard_id not in self._shards:
            raise ValueError(f"unknown shard {shard_id!r}")
        del self._shards[shard_id]

    def shards(self) -> list[Shard]:
        """Return the current shards by start, then end, then id."""
        return sorted(self._shards.values(), key=_by_position)

    def rebalance(self, key_space: Optional[tuple[int, int]] = None) -> list[Shard]:
        """Return the shards after the limit and the no-hole rule are restored."""
        ordered = self.shards()
        # Validate first, so a bad call leaves the manager unchanged.
        if key_space is not None:
            low, high = key_space
            _check_int(low, "low")
            _check_int(high, "high")
            if low > high:
                raise ValueError(f"low {low} is above high {high}")
            for shard in ordered:
                if shard.start < low or shard.end > high:
                    raise ValueError(f"shard {shard.id!r} is outside the key space")

        balanced = self._fill(self._trim(ordered), key_space)
        self._shards = {shard.id: shard for shard in balanced}
        return self.shards()

    def _trim(self, ordered: list[Shard]) -> list[Shard]:
        """Cut the start of a shard whenever all `limit` lanes are busy.

        A lane is a row of ranges that do not overlap. Only its last end matters.
        """
        lane_ends: list[int] = []  # min-heap with at most `limit` entries
        kept: list[Shard] = []
        for shard in ordered:
            if len(lane_ends) < self._limit:
                heapq.heappush(lane_ends, shard.end)  # an unused lane is free
                kept.append(shard)
                continue
            # The lane that ends first is the first one that can take this shard.
            start = max(shard.start, lane_ends[0] + 1)
            if start > shard.end:
                continue  # every key of this shard already has `limit` holders
            heapq.heapreplace(lane_ends, shard.end)
            kept.append(Shard(shard.id, start, shard.end))
        return kept  # the new starts never decrease

    @staticmethod
    def _fill(kept: list[Shard], key_space: Optional[tuple[int, int]]) -> list[Shard]:
        """Extend the shard just before each hole up to the next start."""
        if not kept:
            return []
        result = list(kept)
        if key_space is not None:
            first = result[0]
            result[0] = Shard(first.id, key_space[0], first.end)
        reach = 0  # index of the shard with the largest end so far
        for i in range(1, len(result)):
            last = result[reach]
            if result[i].start > last.end + 1:
                result[reach] = Shard(last.id, last.start, result[i].start - 1)
            if result[i].end > result[reach].end:
                reach = i
        if key_space is not None:
            last = result[reach]
            result[reach] = Shard(last.id, last.start, key_space[1])
        return result


def _index_by_id(shards: Iterable[Shard]) -> dict[str, Shard]:
    index: dict[str, Shard] = {}
    for shard in shards:
        if shard.id in index:
            raise ValueError(f"shard {shard.id!r} appears twice")
        if shard.start > shard.end:
            raise ValueError(f"shard {shard.id!r} starts after its end")
        index[shard.id] = shard
    return index


def movement_cost(before: Iterable[Shard], after: Iterable[Shard]) -> int:
    """Return the number of keys lost plus the number of keys gained, over all shards."""
    old, new = _index_by_id(before), _index_by_id(after)
    total = 0
    for shard_id in old.keys() | new.keys():
        a, b = old.get(shard_id), new.get(shard_id)
        if a is not None:
            total += a.end - a.start + 1
        if b is not None:
            total += b.end - b.start + 1
        if a is not None and b is not None:
            shared = min(a.end, b.end) - max(a.start, b.start) + 1
            total -= 2 * max(0, shared)  # shared keys did not move
    return total
