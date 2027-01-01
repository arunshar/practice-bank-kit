"""g033: Employee shift coverage timeline table.

Each shift is a half-open interval [start, end) for one employee. Version A
splits the timeline at every start and end time and reports, for each covered
piece, its bounds, the number of employees on duty and the sorted roster.
Version B (roster_timeline) also reports the pieces where nobody is on shift.

Notation used in the complexity comments:
  m = number of shift records
  S = output size, the sum of roster lengths over all reported segments
"""

from __future__ import annotations

import heapq
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

Shift = Tuple[str, str, int, int]  # (employee_id, employee_name, start, end)
Member = Tuple[str, str]  # (employee_id, employee_name)
IdKey = Callable[[str], object]


def default_id_key(employee_id: str) -> object:
    """Order IDs lexicographically as strings (assumption A3 in question.md)."""
    return employee_id


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    members: Tuple[Member, ...]  # sorted by employee ID

    @property
    def count(self) -> int:
        return len(self.members)

    def format(self) -> str:
        roster = ",".join(f"{eid}:{name}" for eid, name in self.members)
        return f"{self.start} {self.end} {self.count} {roster}"


def _validate(shifts: Iterable[Shift]) -> List[Shift]:
    out = list(shifts)
    for eid, _name, start, end in out:
        if not start < end:
            raise ValueError(f"shift for {eid} has start >= end: [{start}, {end})")
    return out


def _step(
    roster: List[Member],
    removed: set,
    added: List[Member],
    key: IdKey,
) -> List[Member]:
    """Apply one event time: drop ended IDs, then merge in sorted new starts.

    Cost is O(k + r + a log a) where k is the old roster size, r the number of
    removals and a the number of additions. The k term is paid for by the
    segment printed just before this time, so it folds into S.
    """
    if removed:
        roster = [mem for mem in roster if mem[0] not in removed]
    if added:
        added.sort(key=lambda mem: key(mem[0]))
        roster = list(heapq.merge(roster, added, key=lambda mem: key(mem[0])))
    return roster


# ---------------------------------------------------------------------------
# Version A: sweep over grouped events. O(m log m + S) time, O(m) extra space.
# ---------------------------------------------------------------------------
def coverage_timeline(
    shifts: Iterable[Shift], id_key: IdKey = default_id_key
) -> List[Segment]:
    shifts = _validate(shifts)
    starts: Dict[int, List[Member]] = defaultdict(list)
    ends: Dict[int, set] = defaultdict(set)
    for eid, name, start, end in shifts:
        starts[start].append((eid, name))
        ends[end].add(eid)

    times = sorted(set(starts) | set(ends))
    roster: List[Member] = []
    segments: List[Segment] = []
    for i, t in enumerate(times):
        # Half-open intervals: shifts ending at t leave before shifts starting at t join.
        roster = _step(roster, ends.get(t, set()), list(starts.get(t, [])), id_key)
        if roster and i + 1 < len(times):
            segments.append(Segment(t, times[i + 1], tuple(roster)))
    return segments


# ---------------------------------------------------------------------------
# Version B: [name, start, end] rows in, every segment out, gaps included.
# O(m log m + S) time, O(m) extra space.
# ---------------------------------------------------------------------------
def roster_timeline(roster: Iterable[Sequence]) -> List[list]:
    """Return one [left, right, names] row per segment of the whole timeline.

    Names are in start order, and equal starts keep their input order. Segments
    with nobody on shift are reported with an empty list.
    """
    joins: Dict[int, List[Tuple[str, int]]] = defaultdict(list)
    boundaries = set()
    for name, start, end in roster:
        if not start < end:
            raise ValueError(f"shift for {name} has start >= end: [{start}, {end})")
        joins[start].append((name, end))
        boundaries.update((start, end))
    times = sorted(boundaries)

    on_shift: List[Tuple[str, int]] = []  # (name, end), always in start order
    timeline: List[list] = []
    for left, right in zip(times, times[1:]):
        # Whoever ends at left is gone before whoever starts at left joins.
        on_shift = [(name, end) for name, end in on_shift if end > left]
        on_shift += joins.get(left, [])
        timeline.append([left, right, [name for name, _end in on_shift]])
    return timeline


# ---------------------------------------------------------------------------
# Version A again, built with a min-heap of end times (one candidate's approach).
# O(m log m + S) time, O(m) space. Each shift is pushed once and popped once.
# ---------------------------------------------------------------------------
def coverage_timeline_heap(
    shifts: Iterable[Shift], id_key: IdKey = default_id_key
) -> List[Segment]:
    shifts = sorted(_validate(shifts), key=lambda s: s[2])
    heap: List[Tuple[int, str]] = []  # (end, employee_id)
    roster: List[Member] = []
    segments: List[Segment] = []
    i, n = 0, len(shifts)
    t: Optional[int] = None
    while i < n or heap:
        # The next boundary is the smaller of the next start and the earliest end.
        candidates = []
        if i < n:
            candidates.append(shifts[i][2])
        if heap:
            candidates.append(heap[0][0])
        nxt = min(candidates)
        if t is not None and roster and nxt > t:
            segments.append(Segment(t, nxt, tuple(roster)))
        t = nxt
        removed = set()
        while heap and heap[0][0] == t:
            removed.add(heapq.heappop(heap)[1])
        added: List[Member] = []
        while i < n and shifts[i][2] == t:
            eid, name, _start, end = shifts[i]
            heapq.heappush(heap, (end, eid))
            added.append((eid, name))
            i += 1
        roster = _step(roster, removed, added, id_key)
    return segments


def format_timeline(segments: Sequence[Segment]) -> List[str]:
    return [seg.format() for seg in segments]


def parse_input(text: str) -> List[Shift]:
    """Parse "m" followed by m lines of "employee_id employee_name start end"."""
    tokens = text.split()
    if not tokens:
        return []
    m = int(tokens[0])
    shifts: List[Shift] = []
    for k in range(m):
        eid, name, start, end = tokens[1 + 4 * k : 5 + 4 * k]
        shifts.append((eid, name, int(start), int(end)))
    return shifts


def solve(text: str) -> str:
    return "\n".join(format_timeline(coverage_timeline(parse_input(text))))


# ---------------------------------------------------------------------------
# Variant V1: on-call consolidation. Union of covered time. O(m log m), O(m).
# ---------------------------------------------------------------------------
def merged_coverage(shifts: Iterable[Shift]) -> List[Tuple[int, int]]:
    spans = sorted((s, e) for _eid, _name, s, e in _validate(shifts))
    out: List[List[int]] = []
    for s, e in spans:
        if out and s <= out[-1][1]:  # touching spans [1,3) and [3,5) merge
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [(s, e) for s, e in out]


# ---------------------------------------------------------------------------
# Variant V2: compress adjacent segments that touch and share the same roster.
# O(S) on top of the base sweep.
# ---------------------------------------------------------------------------
def compress_timeline(segments: Sequence[Segment]) -> List[Segment]:
    out: List[Segment] = []
    for seg in segments:
        if out and out[-1].end == seg.start and out[-1].members == seg.members:
            out[-1] = Segment(out[-1].start, seg.end, seg.members)
        else:
            out.append(seg)
    return out


# ---------------------------------------------------------------------------
# Variant V3: counts only (Meeting Rooms II style). O(m log m), O(m).
# Returns (start, end, count) per covered segment, with no rosters.
# ---------------------------------------------------------------------------
def count_timeline(shifts: Iterable[Shift]) -> List[Tuple[int, int, int]]:
    delta: Dict[int, int] = defaultdict(int)
    for _eid, _name, s, e in _validate(shifts):
        delta[s] += 1
        delta[e] -= 1
    times = sorted(delta)
    out: List[Tuple[int, int, int]] = []
    active = 0
    for i, t in enumerate(times):
        active += delta[t]
        if active and i + 1 < len(times):
            out.append((t, times[i + 1], active))
    return out


def max_on_duty(shifts: Iterable[Shift]) -> int:
    return max((c for _s, _e, c in count_timeline(shifts)), default=0)


# ---------------------------------------------------------------------------
# Variant V4: point queries "who is on duty at time t". Build O(m log m + S),
# query O(log m + k) where k is the answer size.
# ---------------------------------------------------------------------------
class OnDutyIndex:
    def __init__(self, shifts: Iterable[Shift], id_key: IdKey = default_id_key):
        self._segments = coverage_timeline(shifts, id_key)
        self._starts = [seg.start for seg in self._segments]

    def at(self, t: int) -> Tuple[Member, ...]:
        i = bisect_right(self._starts, t) - 1
        if i >= 0 and self._segments[i].start <= t < self._segments[i].end:
            return self._segments[i].members
        return ()


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
