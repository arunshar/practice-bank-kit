"""n040: assign jobs to the fewest workers with fixed tie rules.

A job is a pair (start, duration) and runs on [start, start + duration).
Worker IDs start at 1.
"""
from __future__ import annotations

import heapq
from typing import Sequence

Job = Sequence[int]

_DIGITS = frozenset("0123456789")


def _checked_job(start: object, duration: object) -> tuple[int, int]:
    """Return (start, duration), or raise ValueError for a bad job."""
    for value in (start, duration):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"job values must be integers, got {value!r}")
    if start < 0 or duration < 1:
        raise ValueError(f"need start >= 0 and duration >= 1, got {(start, duration)}")
    return start, duration


def _checked_jobs(jobs: Sequence[Job]) -> list[tuple[int, int]]:
    checked = []
    for job in jobs:
        try:
            start, duration = job
        except (TypeError, ValueError):
            raise ValueError(f"a job must be a (start, duration) pair, got {job!r}") from None
        checked.append(_checked_job(start, duration))
    return checked


def _start_order(jobs: list[tuple[int, int]]) -> list[int]:
    # sorted() is stable, so equal starts keep their input order.
    return sorted(range(len(jobs)), key=lambda i: jobs[i][0])


class WorkerPool:
    """Give a worker ID to each job as it arrives, in order of start time.

    A job gets the smallest ID among the workers that are free at its start.
    A worker is free at time t when its last job ends at or before t. When no
    worker is free, a new worker gets the next ID.
    """

    def __init__(self) -> None:
        self._busy: list[tuple[int, int]] = []  # (end, worker ID)
        self._free: list[int] = []  # worker IDs
        self._count = 0
        self._last_start = 0

    @property
    def worker_count(self) -> int:
        """Return the number of workers created so far."""
        return self._count

    def assign(self, start: int, duration: int) -> int:
        """Return the worker ID for this job.

        Raise ValueError for a bad job, or for a start earlier than the
        previous accepted start.
        """
        start, duration = _checked_job(start, duration)
        if start < self._last_start:
            raise ValueError(f"start {start} is earlier than {self._last_start}")
        self._last_start = start
        # Release every finished worker before choosing, so the smallest ID is visible.
        while self._busy and self._busy[0][0] <= start:
            heapq.heappush(self._free, heapq.heappop(self._busy)[1])
        if self._free:
            worker = heapq.heappop(self._free)
        else:
            self._count += 1
            worker = self._count
        heapq.heappush(self._busy, (start + duration, worker))
        return worker


def assign_jobs(jobs: Sequence[Job]) -> tuple[int, list[int]]:
    """Return (worker count, worker ID of each job in input order).

    Jobs are placed by increasing start, then input order, using the rules of
    WorkerPool. The worker count is the smallest possible.
    """
    checked = _checked_jobs(jobs)
    pool = WorkerPool()
    workers = [0] * len(checked)
    for i in _start_order(checked):
        workers[i] = pool.assign(*checked[i])
    return pool.worker_count, workers


def solve(text: str) -> str:
    """Turn the input text (n, then n lines "start duration") into the output text.

    The output is the worker count, then one worker ID per job in input order.
    Raise ValueError for text that does not match the format.
    """
    tokens = text.split()
    if not tokens or not all(_DIGITS.issuperset(token) for token in tokens):
        raise ValueError("input must be non-negative integers written with digits 0 to 9")
    n, values = int(tokens[0]), [int(token) for token in tokens[1:]]
    if len(values) != 2 * n:
        raise ValueError(f"expected {n} jobs, got {len(values)} values after the count")
    count, workers = assign_jobs(list(zip(values[0::2], values[1::2])))
    return "\n".join(map(str, [count, *workers]))


def min_workers(jobs: Sequence[Job]) -> int:
    """Return the smallest number of workers that can run all the jobs."""
    checked = _checked_jobs(jobs)
    starts = sorted(start for start, _ in checked)
    ends = sorted(start + duration for start, duration in checked)
    finished = best = 0
    for started, start in enumerate(starts, 1):
        while ends[finished] <= start:
            finished += 1
        best = max(best, started - finished)
    return best


def busiest_worker(jobs: Sequence[Job], num_workers: int) -> int:
    """Return the ID of the worker that runs the most jobs, smallest ID on a tie.

    Only num_workers workers exist, with IDs 1 to num_workers. Jobs are taken
    by original start, then input order. A job takes the smallest free ID. If
    no worker is free, it waits for the first one to finish (smallest ID on a
    tie) and keeps its duration. Raise ValueError if num_workers is below 1.
    """
    if not isinstance(num_workers, int) or isinstance(num_workers, bool) or num_workers < 1:
        raise ValueError("num_workers must be an integer of at least 1")
    checked = _checked_jobs(jobs)
    # n jobs can reach at most n different workers.
    usable = min(num_workers, max(len(checked), 1))
    free = list(range(1, usable + 1))  # already a valid heap
    busy: list[tuple[int, int]] = []
    done = [0] * (usable + 1)
    for i in _start_order(checked):
        start, duration = checked[i]
        while busy and busy[0][0] <= start:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            worker, begin = heapq.heappop(free), start
        else:
            begin, worker = heapq.heappop(busy)
        done[worker] += 1
        heapq.heappush(busy, (begin + duration, worker))
    return max(range(1, usable + 1), key=lambda w: done[w])
