"""Maximum profit from non-overlapping jobs, with six variants."""

from __future__ import annotations

import heapq
from bisect import bisect_right
from collections.abc import Sequence

Job = tuple[int, int, int]  # (start, end, profit)


def _is_int(value: object) -> bool:
    """bool is a subclass of int in Python, so refuse it explicitly."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_job(job: Job) -> None:
    if not isinstance(job, (tuple, list)) or len(job) != 3 or not all(map(_is_int, job)):
        raise ValueError(f"a job must be three integers (start, end, profit), got {job!r}")
    if job[0] >= job[1]:
        raise ValueError(f"a job must start before it ends, got {job!r}")


def _check_count(value: int, name: str) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f"{name} must be an integer >= 0, got {value!r}")


def _sort_and_link(jobs: Sequence[Job], gap: int = 0) -> tuple[list[int], list[int]]:
    """Return (order, fits).

    order lists the input positions sorted by end time. fits[i] is how many jobs
    at the front of that order end early enough to come before job order[i].
    """
    for job in jobs:
        _check_job(job)
    order = sorted(range(len(jobs)), key=lambda i: jobs[i][1])
    ends = [jobs[i][1] for i in order]
    # bisect_right counts ends <= start - gap, so touching jobs are compatible.
    # A job never counts itself, because its own end is after its start.
    fits = [bisect_right(ends, jobs[i][0] - gap) for i in order]
    return order, fits


def _best_prefix(jobs: Sequence[Job], order: list[int], fits: list[int]) -> list[int]:
    """best[i] is the largest profit that uses only the first i jobs of order."""
    best = [0]
    for i, position in enumerate(order):
        take = best[fits[i]] + jobs[position][2]
        best.append(max(best[i], take))
    return best


def max_profit(jobs: Sequence[Job]) -> int:
    """Return the largest total profit of a set of jobs in which no two overlap.

    Each job is (start, end, profit). Jobs that only touch do not overlap.
    Return 0 when no job is worth doing. Raise ValueError for a malformed job.
    """
    return max_profit_with_gap(jobs, 0)


def best_schedule(jobs: Sequence[Job]) -> tuple[int, list[int]]:
    """Return (profit, positions) for one best set of non-overlapping jobs.

    positions holds indices into jobs, ordered by start time. Any best set is
    accepted, and it never contains a job with a profit of 0 or less.
    """
    order, fits = _sort_and_link(jobs)
    best = _best_prefix(jobs, order, fits)
    chosen: list[int] = []
    i = len(order)
    while i > 0:
        if best[i] == best[i - 1]:
            i -= 1  # the last job is not needed for this profit
        else:
            chosen.append(order[i - 1])
            i = fits[i - 1]
    chosen.reverse()
    return best[-1], chosen


def max_profit_with_gap(jobs: Sequence[Job], gap: int) -> int:
    """Return the best profit when consecutive chosen jobs need a break.

    The next job may start at the earliest gap time units after the previous
    one ends. Raise ValueError when gap is negative.
    """
    _check_count(gap, "gap")
    order, fits = _sort_and_link(jobs, gap)
    return _best_prefix(jobs, order, fits)[-1]


def max_profit_at_most_k(jobs: Sequence[Job], k: int) -> int:
    """Return the best profit of at most k non-overlapping jobs.

    Raise ValueError when k is negative.
    """
    _check_count(k, "k")
    order, fits = _sort_and_link(jobs)
    previous = [0] * (len(order) + 1)  # best prefixes with one job fewer
    for _ in range(min(k, len(order))):
        current = [0]
        for i, position in enumerate(order):
            take = previous[fits[i]] + jobs[position][2]
            current.append(max(current[i], take))
        if current == previous:
            break  # one more job does not help, so further rounds cannot either
        previous = current
    return previous[-1]


def max_profit_with_workers(jobs: Sequence[Job], workers: int) -> int:
    """Return the best total profit when several identical workers share the jobs.

    Each worker does one job at a time, and each job is done at most once.
    Raise ValueError when workers is negative.
    """
    _check_count(workers, "workers")
    for job in jobs:
        _check_job(job)
    useful = [job for job in jobs if job[2] > 0]
    if not useful or workers == 0:
        return 0
    workers = min(workers, len(useful))

    # Min-cost flow on a time line. One unit of flow is one worker moving through time.
    times = sorted({t for start, end, _ in useful for t in (start, end)})
    node = {t: i for i, t in enumerate(times)}
    size = len(times)
    # Edge e and its reverse e ^ 1 are neighbours in these lists.
    head: list[int] = []
    room: list[int] = []
    cost: list[int] = []
    edges_from: list[list[int]] = [[] for _ in range(size)]

    def add_edge(a: int, b: int, capacity: int, price: int) -> None:
        for tail, tip, cap, c in ((a, b, capacity, price), (b, a, 0, -price)):
            edges_from[tail].append(len(head))
            head.append(tip)
            room.append(cap)
            cost.append(c)

    for i in range(size - 1):
        add_edge(i, i + 1, workers, 0)  # waiting is free
    for start, end, profit in useful:
        add_edge(node[start], node[end], 1, -profit)

    # Every edge with room points forward in time, so one pass gives exact distances.
    infinity = float("inf")
    potential: list[float] = [0] + [infinity] * (size - 1)
    for a in range(size):
        for e in edges_from[a]:
            if room[e]:
                potential[head[e]] = min(potential[head[e]], potential[a] + cost[e])

    total = 0
    for round_number in range(workers):
        if round_number:
            # Dijkstra on reduced costs, which are never negative.
            distance: list[float] = [infinity] * size
            distance[0] = 0
            via = [-1] * size
            heap: list[tuple[float, int]] = [(0, 0)]
            while heap:
                d, a = heapq.heappop(heap)
                if d > distance[a]:
                    continue
                for e in edges_from[a]:
                    if room[e]:
                        b = head[e]
                        candidate = d + cost[e] + potential[a] - potential[b]
                        if candidate < distance[b]:
                            distance[b] = candidate
                            via[b] = e
                            heapq.heappush(heap, (candidate, b))
            for a in range(size):
                potential[a] += distance[a]
        else:
            # Recover the first path from the exact distances.
            via = [-1] * size
            for a in range(size):
                for e in edges_from[a]:
                    if room[e] and potential[a] + cost[e] == potential[head[e]]:
                        via[head[e]] = e
        gain = -int(potential[size - 1])
        if gain <= 0:
            break  # another worker would earn nothing
        total += gain
        # The path uses a job edge, whose capacity is 1, so it carries one unit.
        b = size - 1
        while b != 0:
            e = via[b]
            room[e] -= 1
            room[e ^ 1] += 1
            b = head[e ^ 1]
    return total


def max_profit_in_horizon(jobs: Sequence[Job], horizon: int) -> int:
    """Return the same value as max_profit when all times lie in 0..horizon.

    Raise ValueError when horizon is negative or a time is outside the range.
    """
    _check_count(horizon, "horizon")
    ending_at: list[list[Job]] = [[] for _ in range(horizon + 1)]
    for job in jobs:
        _check_job(job)
        if job[0] < 0 or job[1] > horizon:
            raise ValueError(f"times must lie in 0..{horizon}, got {job!r}")
        ending_at[job[1]].append(job)
    best = [0] * (horizon + 1)  # best[t] uses only jobs that end by time t
    for t in range(1, horizon + 1):
        best[t] = best[t - 1]
        for start, _, profit in ending_at[t]:
            best[t] = max(best[t], best[start] + profit)
    return best[horizon]


class ProfitTracker:
    """Track the best profit while jobs arrive in order of end time."""

    def __init__(self) -> None:
        self._ends: list[int] = []
        self._best: list[int] = [0]

    def add(self, start: int, end: int, profit: int) -> int:
        """Add one job and return the best profit over all jobs added so far.

        Raise ValueError, and change nothing, when the job is malformed or ends
        before the previously added job.
        """
        _check_job((start, end, profit))
        if self._ends and end < self._ends[-1]:
            raise ValueError("jobs must arrive in order of end time")
        # Look up before the append. The new job is not in the list yet.
        take = self._best[bisect_right(self._ends, start)] + profit
        self._ends.append(end)
        self._best.append(max(self._best[-1], take))
        return self._best[-1]
