"""o022: rebalance shards with overlapping key ranges.

All ranges are inclusive at both ends: Shard("A", 0, 4) holds keys 0, 1, 2, 3, 4.
"""

from __future__ import annotations

import hashlib
import heapq
import re
from bisect import bisect_right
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


def _check_limit(limit: object) -> None:
    _check_int(limit, "limit")
    if limit < 1:  # type: ignore[operator]
        raise ValueError(f"limit must be at least 1, got {limit}")


def _check_id(shard_id: object) -> None:
    if not isinstance(shard_id, str) or not shard_id:
        raise ValueError(f"shard id must be a non-empty string, got {shard_id!r}")


def _walk_order(shards: Iterable[Shard]) -> list[Shard]:
    """By start, then end. Equal ranges keep the order in which they came."""
    return sorted(shards, key=lambda shard: (shard.start, shard.end))


def _trim(ordered: list[Shard], limit: int) -> list[Shard]:
    """Cut the start of a shard whenever all `limit` lanes are busy.

    A lane is a row of ranges that do not overlap. Only its last end matters.
    """
    lane_ends: list[int] = []  # min-heap with at most `limit` entries
    kept: list[Shard] = []
    for shard in ordered:
        if len(lane_ends) < limit:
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


class Shards:
    """A set of shards, where at most `limit` of them should hold any key."""

    def __init__(self, limit: int) -> None:
        _check_limit(limit)
        self._limit = limit
        self._shards: dict[str, Shard] = {}  # in the order of add_shard

    def add_shard(self, shard: Shard) -> None:
        """Register a shard that holds every key from its start to its end, both included."""
        if not isinstance(shard, Shard):
            raise ValueError(f"expected a Shard, got {shard!r}")
        _check_id(shard.id)
        if shard.id in self._shards:
            raise ValueError(f"shard {shard.id!r} already exists")
        _check_int(shard.start, "start")
        _check_int(shard.end, "end")
        if shard.start > shard.end:
            raise ValueError(f"start {shard.start} is after end {shard.end}")
        self._shards[shard.id] = shard

    def remove_shard(self, shard_id: str) -> None:
        """Forget this shard. Raise ValueError when the id is unknown."""
        if not isinstance(shard_id, str) or shard_id not in self._shards:
            raise ValueError(f"unknown shard {shard_id!r}")
        del self._shards[shard_id]

    def shards(self) -> list[Shard]:
        """Return the current shards by start, then end, then id."""
        return sorted(self._shards.values(), key=lambda s: (s.start, s.end, s.id))

    def rebalance(self, key_space: Optional[tuple[int, int]] = None) -> list[Shard]:
        """Return the shards after the limit and the no-hole rule are restored."""
        # Validate first, so a bad call leaves the shards unchanged.
        if key_space is not None:
            low, high = key_space
            _check_int(low, "low")
            _check_int(high, "high")
            if low > high:
                raise ValueError(f"low {low} is above high {high}")
            for shard in self._shards.values():
                if shard.start < low or shard.end > high:
                    raise ValueError(f"shard {shard.id!r} is outside the key space")

        kept = _trim(_walk_order(self._shards.values()), self._limit)
        new = {shard.id: shard for shard in self._fill(kept, key_space)}
        self._shards = {i: new[i] for i in self._shards if i in new}
        return self.shards()

    @staticmethod
    def _fill(kept: list[Shard], key_space: Optional[tuple[int, int]]) -> list[Shard]:
        """Extend the shard that reaches closest to each hole up to the next start."""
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


# ---------------------------------------------------------------- string form

_ROW = re.compile(r"([^:]+):(-?[0-9]+):(-?[0-9]+)", re.DOTALL)


def rebalance(limit: int, shards: list[str]) -> list[str]:
    """Return the balanced shards as "id:start:end" strings."""
    _check_limit(limit)
    parsed: list[Shard] = []
    for text in shards:
        match = _ROW.fullmatch(text) if isinstance(text, str) else None
        if match is None:
            raise ValueError(f"expected 'id:start:end', got {text!r}")
        parsed.append(Shard(match[1], int(match[2]), int(match[3])))
    _index_by_id(parsed)  # refuses a repeated id and a start after its end

    kept = _trim(_walk_order(parsed), limit)
    reach = kept[0].end if kept else 0  # the largest end so far
    for i in range(1, len(kept)):
        if kept[i].start > reach + 1:
            # This form names the shard to extend: the one kept just before the hole.
            last = kept[i - 1]
            kept[i - 1] = Shard(last.id, last.start, kept[i].start - 1)
        reach = max(reach, kept[i].end)
    return [f"{shard.id}:{shard.start}:{shard.end}" for shard in kept]


# ---------------------------------------------------------------- keys to shards

_POINTS_PER_SHARD = 200


def _position(text: str) -> int:
    # The built-in hash() of a string changes from one process to the next.
    return int.from_bytes(hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest(), "big")


class KeyRouter:
    """Assign every key to one of the shards."""

    def __init__(self) -> None:
        self._ids: set[str] = set()
        # Sorted (position, shard id) pairs on a ring. The id breaks a tie of
        # positions, so the order of the add_shard calls never matters.
        self._ring: list[tuple[int, str]] = []

    def add_shard(self, shard_id: str) -> None:
        """Add a shard. Raise ValueError when the id is bad or already present."""
        _check_id(shard_id)
        if shard_id in self._ids:
            raise ValueError(f"shard {shard_id!r} already exists")
        self._ids.add(shard_id)
        self._ring.extend((_position(f"{i}:{shard_id}"), shard_id)
                          for i in range(_POINTS_PER_SHARD))
        self._ring.sort()

    def remove_shard(self, shard_id: str) -> None:
        """Forget this shard. Raise ValueError when the id is unknown."""
        if not isinstance(shard_id, str) or shard_id not in self._ids:
            raise ValueError(f"unknown shard {shard_id!r}")
        self._ids.remove(shard_id)
        self._ring = [point for point in self._ring if point[1] != shard_id]

    def get_shard(self, key: str) -> str:
        """Return the id of the shard that holds this key.

        Raise ValueError when the key is not a string or no shard exists.
        """
        if not isinstance(key, str):
            raise ValueError(f"a key must be a string, got {key!r}")
        if not self._ring:
            raise ValueError("there is no shard")
        # The first point after the key owns it, and the ring wraps around.
        index = bisect_right(self._ring, _position(key), key=lambda point: point[0])
        return self._ring[index % len(self._ring)][1]


# ---------------------------------------------------------------- helper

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
