"""Task order on a single-threaded CPU, with three variants."""

import heapq
from typing import List, Sequence, Tuple


def _arrivals(tasks: Sequence[Sequence[int]]) -> List[Tuple[int, int, int]]:
    """Validate the tasks and return (enqueue, index, processing), sorted."""
    arrivals = []
    for index, task in enumerate(tasks):
        if not isinstance(task, (list, tuple)) or len(task) != 2:
            raise ValueError(f"task {index} must be a pair")
        enqueue, processing = task
        # type(...) is int also rejects Booleans, which are a subclass of int.
        if type(enqueue) is not int or type(processing) is not int:
            raise ValueError(f"task {index} must hold two integers")
        if enqueue < 0 or processing < 1:
            raise ValueError(f"task {index} has a time out of range")
        arrivals.append((enqueue, index, processing))
    arrivals.sort()
    return arrivals


def get_order(tasks: Sequence[Sequence[int]]) -> List[int]:
    """Return the task indices in the order in which the CPU runs them.

    Raise ValueError when a task is not a valid pair of times.
    """
    return [index for index, _, _ in get_schedule(tasks)]


def get_schedule(tasks: Sequence[Sequence[int]]) -> List[Tuple[int, int, int]]:
    """Return (index, start, finish) for every task, in execution order.

    Raise ValueError when a task is not a valid pair of times.
    """
    arrivals = _arrivals(tasks)
    waiting: List[Tuple[int, int]] = []  # min-heap of (processing, index)
    schedule: List[Tuple[int, int, int]] = []
    clock = 0
    upcoming = 0  # position of the first arrival that is not in the heap yet

    while upcoming < len(arrivals) or waiting:
        if not waiting:
            # Nothing can run, so jump over the idle gap (if there is one).
            clock = max(clock, arrivals[upcoming][0])
        # "<=" admits a task that arrives exactly now.
        while upcoming < len(arrivals) and arrivals[upcoming][0] <= clock:
            _, index, processing = arrivals[upcoming]
            heapq.heappush(waiting, (processing, index))
            upcoming += 1
        processing, index = heapq.heappop(waiting)
        schedule.append((index, clock, clock + processing))
        clock += processing
    return schedule


def get_preemptive_segments(
    tasks: Sequence[Sequence[int]],
) -> List[Tuple[int, int, int]]:
    """Return the uninterrupted runs (index, start, end) in time order.

    A new task interrupts the running one only when it needs strictly less
    time than the running one has left. Raise ValueError for an invalid task.
    """
    arrivals = _arrivals(tasks)
    waiting: List[Tuple[int, int]] = []  # min-heap of (time left, index)
    segments: List[Tuple[int, int, int]] = []
    clock = 0
    upcoming = 0

    while upcoming < len(arrivals) or waiting:
        if not waiting:
            # Earlier arrivals were admitted during the last run, so this
            # never moves the clock backward.
            clock = arrivals[upcoming][0]
        while upcoming < len(arrivals) and arrivals[upcoming][0] <= clock:
            _, index, processing = arrivals[upcoming]
            heapq.heappush(waiting, (processing, index))
            upcoming += 1

        time_left, running = heapq.heappop(waiting)
        start = clock
        finish = start + time_left
        # Only an arrival before the finish can interrupt this run.
        while upcoming < len(arrivals) and arrivals[upcoming][0] < finish:
            clock, index, processing = arrivals[upcoming]
            upcoming += 1
            heapq.heappush(waiting, (processing, index))
            if processing < finish - clock:
                # Pause here. The outer loop admits any other task that
                # arrives at this same moment and then picks the best one.
                heapq.heappush(waiting, (finish - clock, running))
                break
        else:
            clock = finish
        segments.append((running, start, clock))
    return segments


def get_multi_cpu_schedule(
    tasks: Sequence[Sequence[int]], cpu_count: int
) -> List[Tuple[int, int, int, int]]:
    """Return (index, cpu, start, finish) in the order of placement.

    Raise ValueError for an invalid task or a cpu_count below 1.
    """
    if type(cpu_count) is not int or cpu_count < 1:
        raise ValueError("cpu_count must be an integer of at least 1")
    arrivals = _arrivals(tasks)
    # More CPUs than tasks can never be used, because the smallest free
    # number is taken first.
    free = list(range(min(cpu_count, len(arrivals))))  # min-heap of CPU numbers
    busy: List[Tuple[int, int]] = []  # min-heap of (finish, cpu)
    waiting: List[Tuple[int, int]] = []  # min-heap of (processing, index)
    schedule: List[Tuple[int, int, int, int]] = []
    upcoming = 0

    while upcoming < len(arrivals) or waiting:
        # Move to the next moment at which something changes. Placement below
        # stops when a pool is empty, so no choice is possible before it.
        moments = []
        if upcoming < len(arrivals):
            moments.append(arrivals[upcoming][0])
        if busy:
            moments.append(busy[0][0])
        clock = min(moments)

        while busy and busy[0][0] <= clock:
            heapq.heappush(free, heapq.heappop(busy)[1])
        while upcoming < len(arrivals) and arrivals[upcoming][0] <= clock:
            _, index, processing = arrivals[upcoming]
            heapq.heappush(waiting, (processing, index))
            upcoming += 1
        while free and waiting:
            processing, index = heapq.heappop(waiting)
            cpu = heapq.heappop(free)
            schedule.append((index, cpu, clock, clock + processing))
            heapq.heappush(busy, (clock + processing, cpu))
    return schedule
