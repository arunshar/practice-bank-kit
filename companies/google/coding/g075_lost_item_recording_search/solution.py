"""g075: Find when a lost item went missing in 30 days of recordings.

Time is a flat index t in [0, N), where N = days * hours * minutes and
t = (day * hours + hour) * minutes + minute. Day 0 is the oldest day and
day `days - 1` is the most recent one.

The base problem assumes presence is monotone: the item is present for every
t < k and absent for every t >= k. The answer is the first absent minute k,
returned as (day, hour, minute), or None when the item never went missing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Set, Tuple

Minute = Tuple[int, int, int]
Predicate = Callable[[int, int, int], bool]


@dataclass(frozen=True)
class CostModel:
    """Latency of each storage step, in seconds."""

    folder: float = 2.0  # switch into a day folder
    file: float = 0.5  # open an hour file inside the current folder
    minute: float = 0.1  # check one minute inside the open file
    cold: float = 600.0  # retrieve cold storage (follow-up 1)
    cold_per_day: bool = False  # True: each cold day needs its own retrieval


@dataclass
class _Cursor:
    """What one reader currently has open. Each worker owns one cursor."""

    day: Optional[int] = None
    hour: Optional[int] = None

    def step_cost(self, day: int, hour: int, costs: CostModel) -> float:
        cost = 0.0
        if day != self.day:
            cost += costs.folder + costs.file
            self.day, self.hour = day, hour
        elif hour != self.hour:
            cost += costs.file
            self.hour = hour
        return cost + costs.minute


@dataclass
class RecordingArchive:
    """Wraps checkObject and charges latency the way the storage would.

    Opening a new day folder closes the current hour file, so the first check
    in a new day pays folder + file + minute. A check in the open file pays
    only the minute cost.
    """

    present: Predicate
    days: int = 30
    hours: int = 24
    minutes: int = 60
    costs: CostModel = field(default_factory=CostModel)
    cold_days: int = 0  # the most recent `cold_days` days sit in cold storage
    elapsed: float = 0.0
    probes: int = 0
    folder_opens: int = 0
    cold_retrievals: int = 0
    _cursor: _Cursor = field(default_factory=_Cursor)
    _unlocked: Set[int] = field(default_factory=set)
    _block_unlocked: bool = False

    def is_cold(self, day: int) -> bool:
        return day >= self.days - self.cold_days

    def _cold_cost(self, day: int) -> float:
        if not self.is_cold(day):
            return 0.0
        if self.costs.cold_per_day:
            if day in self._unlocked:
                return 0.0
            self._unlocked.add(day)
        else:
            if self._block_unlocked:
                return 0.0
            self._block_unlocked = True
        self.cold_retrievals += 1
        return self.costs.cold

    def check(self, day: int, hour: int, minute: int) -> bool:
        if not (0 <= day < self.days and 0 <= hour < self.hours and 0 <= minute < self.minutes):
            raise IndexError(f"minute out of range: {(day, hour, minute)}")
        if day != self._cursor.day:
            self.folder_opens += 1
        self.elapsed += self._cold_cost(day)
        self.elapsed += self._cursor.step_cost(day, hour, self.costs)
        self.probes += 1
        return self.present(day, hour, minute)


def to_index(m: Minute, hours: int = 24, minutes: int = 60) -> int:
    day, hour, minute = m
    return (day * hours + hour) * minutes + minute


def from_index(t: int, hours: int = 24, minutes: int = 60) -> Minute:
    day, rest = divmod(t, hours * minutes)
    hour, minute = divmod(rest, minutes)
    return (day, hour, minute)


# ---------------------------------------------------------------------------
# Base problem: hierarchical binary search (days, then hours, then minutes)
# ---------------------------------------------------------------------------


def _search_days(archive: RecordingArchive, lo: int, hi: int) -> int:
    """First day in [lo, hi) whose last minute is absent, or hi if none is."""
    last_h, last_m = archive.hours - 1, archive.minutes - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if archive.check(mid, last_h, last_m):
            lo = mid + 1
        else:
            hi = mid
    return lo


def _search_inside_day(archive: RecordingArchive, day: int) -> Minute:
    """The end of `day` is known to be absent. Find the first absent minute."""
    last_m = archive.minutes - 1
    lo, hi = 0, archive.hours - 1  # the hour that holds the flip
    while lo < hi:
        mid = (lo + hi) // 2
        if archive.check(day, mid, last_m):
            lo = mid + 1
        else:
            hi = mid
    hour = lo
    lo, hi = 0, last_m  # the minute that holds the flip
    while lo < hi:
        mid = (lo + hi) // 2
        if archive.check(day, hour, mid):
            lo = mid + 1
        else:
            hi = mid
    return (day, hour, lo)


def find_disappearance(archive: RecordingArchive) -> Optional[Minute]:
    """First minute the item is absent, or None if it is present throughout.

    Cost: at most ceil(log2(D+1)) + ceil(log2 H) + ceil(log2 M) probes
    (5 + 5 + 6 = 16 for 30 x 24 x 60), with about 6 folder opens.
    """
    day = _search_days(archive, 0, archive.days)
    if day == archive.days:
        return None
    return _search_inside_day(archive, day)


def find_boundary(archive: RecordingArchive) -> Tuple[Optional[Minute], Optional[Minute]]:
    """Variant: return (last present minute, first absent minute).

    Either side is None when it does not exist inside the window.
    """
    first_absent = find_disappearance(archive)
    if first_absent is None:
        return (from_index(archive.days * archive.hours * archive.minutes - 1,
                           archive.hours, archive.minutes), None)
    k = to_index(first_absent, archive.hours, archive.minutes)
    last_present = from_index(k - 1, archive.hours, archive.minutes) if k > 0 else None
    return (last_present, first_absent)


def flat_binary_search(archive: RecordingArchive) -> Optional[Minute]:
    """Plain binary search over the flat index, kept for cost comparison."""
    n = archive.days * archive.hours * archive.minutes
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if archive.check(*from_index(mid, archive.hours, archive.minutes)):
            lo = mid + 1
        else:
            hi = mid
    return None if lo == n else from_index(lo, archive.hours, archive.minutes)


# ---------------------------------------------------------------------------
# Variant: the item can disappear and reappear (no single flip point)
# ---------------------------------------------------------------------------


def find_all_missing_intervals(archive: RecordingArchive) -> List[Tuple[Minute, Minute]]:
    """Scan every minute in storage order and return each absent run.

    Each run is (first absent minute, last absent minute), inclusive. Without
    monotonicity no probe rules out unseen minutes, so a full scan is needed.
    Storage order keeps the cost at D folder opens and D*H file opens.
    """
    runs: List[Tuple[Minute, Minute]] = []
    start: Optional[Minute] = None
    prev: Optional[Minute] = None
    for d in range(archive.days):
        for h in range(archive.hours):
            for m in range(archive.minutes):
                here = archive.check(d, h, m)
                if not here and start is None:
                    start = (d, h, m)
                elif here and start is not None:
                    assert prev is not None
                    runs.append((start, prev))
                    start = None
                prev = (d, h, m)
    if start is not None and prev is not None:
        runs.append((start, prev))
    return runs


# ---------------------------------------------------------------------------
# Follow-up 1: the most recent days are in cold storage
# ---------------------------------------------------------------------------


def find_disappearance_cold(archive: RecordingArchive) -> Optional[Minute]:
    """Probe the hot/cold boundary first so cold storage is touched only if needed.

    If the item is already gone at the end of the last hot day, the answer is
    in hot storage and no retrieval happens. Otherwise the answer is cold (or
    the item never went missing), and one retrieval is unavoidable.
    """
    hot = archive.days - archive.cold_days  # days [0, hot) are hot
    if 0 < hot < archive.days:
        if archive.check(hot - 1, archive.hours - 1, archive.minutes - 1):
            day = _search_days(archive, hot, archive.days)
        else:
            day = _search_days(archive, 0, hot - 1)
            # day == hot - 1 means the end of day hot-1 holds the first absent
            # day, which we already know is absent, so the result is correct.
    else:
        day = _search_days(archive, 0, archive.days)
    if day == archive.days:
        return None
    return _search_inside_day(archive, day)


# ---------------------------------------------------------------------------
# Follow-up 2: P parallel workers (k-ary search over the flat index)
# ---------------------------------------------------------------------------


@dataclass
class ParallelResult:
    answer: Optional[Minute]
    rounds: int
    wall_time: float
    probes: int


def parallel_find(present: Predicate, workers: int, days: int = 30, hours: int = 24,
                  minutes: int = 60, costs: CostModel = CostModel()) -> ParallelResult:
    """Each round splits the candidate range into workers+1 parts.

    Rounds needed: ceil(log_{P+1}(N+1)), which is 3 for P = 100 and N = 43200.
    Every worker keeps its own open folder and file, and worker i always takes
    the i-th probe of a round, so probes stay sorted and workers drift little.
    A round lasts as long as its slowest probe.
    """
    if workers < 1:
        raise ValueError("need at least one worker")
    n = days * hours * minutes
    cursors = [_Cursor() for _ in range(workers)]
    lo, hi = 0, n  # the answer k lies in [lo, hi]
    rounds = probes = 0
    wall = 0.0
    while lo < hi:
        span = hi - lo  # candidate probe points are lo .. hi-1
        count = min(workers, span)
        points = sorted({lo + (span * (i + 1)) // (count + 1) for i in range(count)})
        points = [p for p in points if lo <= p < hi] or [lo]
        slowest = 0.0
        new_lo, new_hi = lo, hi
        for i, p in enumerate(points):
            d, h, m = from_index(p, hours, minutes)
            slowest = max(slowest, cursors[i].step_cost(d, h, costs))
            probes += 1
            if present(d, h, m):
                new_lo = max(new_lo, p + 1)
            else:
                new_hi = min(new_hi, p)
        lo, hi = new_lo, new_hi
        wall += slowest
        rounds += 1
    answer = None if lo == n else from_index(lo, hours, minutes)
    return ParallelResult(answer, rounds, wall, probes)


def make_flip_predicate(k: int, hours: int = 24, minutes: int = 60) -> Predicate:
    """Monotone presence: present for flat index < k, absent from k on."""
    def present(d: int, h: int, m: int) -> bool:
        return (d * hours + h) * minutes + m < k
    return present
