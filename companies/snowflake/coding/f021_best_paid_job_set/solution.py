"""Best paid set of jobs that do not overlap, with four variants."""

from bisect import bisect_right
from typing import List, Sequence, Tuple

# One job as (end, start, profit, input index), so plain sorting orders by end.
_Job = Tuple[int, int, int, int]


def _check_job(start: int, end: int, profit: int) -> None:
    if start >= end:
        raise ValueError(f"a job needs start < end, got {start} and {end}")
    if profit < 0:
        raise ValueError(f"profit must not be negative, got {profit}")


def _jobs_by_end(
    start_time: Sequence[int], end_time: Sequence[int], profit: Sequence[int]
) -> List[_Job]:
    """Validate the three arrays and return the jobs sorted by end time."""
    if not len(start_time) == len(end_time) == len(profit):
        raise ValueError("the three arrays must have the same length")
    jobs: List[_Job] = []
    for index, (start, end, pay) in enumerate(zip(start_time, end_time, profit)):
        _check_job(start, end, pay)
        jobs.append((end, start, pay, index))
    jobs.sort()
    return jobs


def _compatible_counts(jobs: List[_Job], rest: int = 0) -> List[int]:
    """For each sorted job, count the jobs with end + rest <= its start.

    The jobs are sorted by end, so those jobs form a prefix of the list.
    """
    ends = [job[0] for job in jobs]
    # Every compatible job sorts before job i, so the search can stop at i.
    return [
        bisect_right(ends, start - rest, 0, i)
        for i, (_, start, _, _) in enumerate(jobs)
    ]


def _best_prefix(jobs: List[_Job], counts: List[int]) -> List[int]:
    """best[i] is the largest total that uses only the first i sorted jobs."""
    best = [0] * (len(jobs) + 1)
    for i, (_, _, pay, _) in enumerate(jobs):
        # Either decline job i, or accept it on top of its compatible prefix.
        best[i + 1] = max(best[i], best[counts[i]] + pay)
    return best


def max_profit(
    start_time: Sequence[int], end_time: Sequence[int], profit: Sequence[int]
) -> int:
    """Return the largest total profit of a set of jobs that do not overlap.

    A job may start exactly when another job ends. No jobs give 0. Raise
    ValueError for arrays of different lengths, a job with start >= end, or a
    negative profit.
    """
    return max_profit_with_rest(start_time, end_time, profit, 0)


def chosen_jobs(
    start_time: Sequence[int], end_time: Sequence[int], profit: Sequence[int]
) -> List[int]:
    """Return the input indices of one best set of jobs, by start time.

    Any best set is acceptable. Invalid input raises ValueError as in
    max_profit.
    """
    jobs = _jobs_by_end(start_time, end_time, profit)
    counts = _compatible_counts(jobs)
    best = _best_prefix(jobs, counts)
    chosen: List[int] = []
    i = len(jobs)
    while i > 0:
        if best[i] == best[i - 1]:
            i -= 1  # The best total does not need job i - 1.
        else:
            chosen.append(jobs[i - 1][3])
            i = counts[i - 1]  # Continue with the jobs that fit before it.
    chosen.reverse()
    return chosen


def max_profit_with_rest(
    start_time: Sequence[int],
    end_time: Sequence[int],
    profit: Sequence[int],
    rest: int,
) -> int:
    """Return the best total when accepted jobs need a pause between them.

    The next job may start at the earliest at end + rest of the job before it.
    Raise ValueError for a negative rest, and for invalid jobs as in
    max_profit.
    """
    if rest < 0:
        raise ValueError(f"rest must not be negative, got {rest}")
    jobs = _jobs_by_end(start_time, end_time, profit)
    return _best_prefix(jobs, _compatible_counts(jobs, rest))[-1]


def max_profit_with_limit(
    start_time: Sequence[int],
    end_time: Sequence[int],
    profit: Sequence[int],
    limit: int,
) -> int:
    """Return the best total when at most limit jobs may be accepted.

    A limit of 0 gives 0. Raise ValueError for a negative limit, and for
    invalid jobs as in max_profit.
    """
    if limit < 0:
        raise ValueError(f"limit must not be negative, got {limit}")
    jobs = _jobs_by_end(start_time, end_time, profit)
    counts = _compatible_counts(jobs)
    # previous[i]: best total from the first i jobs with one job fewer allowed.
    previous = [0] * (len(jobs) + 1)
    for _ in range(min(limit, len(jobs))):
        current = [0] * (len(jobs) + 1)
        for i, (_, _, pay, _) in enumerate(jobs):
            current[i + 1] = max(current[i], previous[counts[i]] + pay)
        if current == previous:
            break  # One more job did not help, so further ones will not either.
        previous = current
    return previous[-1]


class JobStream:
    """Report the best total while jobs arrive in order of end time."""

    def __init__(self) -> None:
        self._ends: List[int] = []
        self._best: List[int] = [0]

    def add(self, start: int, end: int, profit: int) -> int:
        """Add one job and return the best total for all jobs added so far.

        Raise ValueError when start >= end, when profit is negative, or when
        the job ends before the previously added job. A rejected job changes
        nothing.
        """
        _check_job(start, end, profit)
        if self._ends and end < self._ends[-1]:
            raise ValueError("jobs must arrive in order of end time")
        fits_before = bisect_right(self._ends, start)
        self._ends.append(end)
        self._best.append(max(self._best[-1], self._best[fits_before] + profit))
        return self._best[-1]
