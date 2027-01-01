"""o014: Data labeling task scheduler."""

from __future__ import annotations

import heapq
from collections.abc import Callable, Sequence
from math import gcd

Assignment = tuple[int, int, int]  # (task, model, human)


def _check_size(name: str, value: int, smallest: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}")


def _check_integer(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")


def _is_feasible(t: int, m: int, h: int, k: int) -> bool:
    """Check the input types, then say whether a schedule exists."""
    for name, value in (("t", t), ("m", m), ("h", h)):
        _check_integer(name, value)
    _check_size("k", k, 0)
    return t > 0 and m > 0 and h > 0 and k <= t


# ---------------------------------------------------------------- reported parts


def build_basic_schedule(t: int, m: int, h: int, k: int) -> list[Assignment] | None:
    """Return jobs in which each human labels at least k different tasks.

    No human labels a task twice. Return None when t, m or h is 0 or less or when
    k > t. Otherwise return [] when k is 0. Raise ValueError for a value that is
    not an integer and for a negative k.
    """
    if not _is_feasible(t, m, h, k):
        return None
    return [(task, 0, human) for human in range(h) for task in range(k)]


def build_balanced_schedule(t: int, m: int, h: int, k: int) -> list[Assignment] | None:
    """Return h * k jobs that follow the rules of Part 1 and stay balanced.

    After any number of jobs, the model counts of each task differ by at most 1,
    and so do its human counts. The None, [] and ValueError cases are those of
    build_basic_schedule.
    """
    if not _is_feasible(t, m, h, k):
        return None
    labels_so_far = [0] * t
    jobs: list[Assignment] = []
    for turn in range(k):
        for human in range(h):
            task = (human + turn) % t
            jobs.append((task, labels_so_far[task] % m, human))
            labels_so_far[task] += 1
    return jobs


def build_pairwise_schedule(t: int, m: int, h: int, k: int) -> list[Assignment] | None:
    """Variant 1. Return h * k jobs in which all three kinds of pairs stay balanced.

    Each human labels exactly k different tasks. After any number of jobs, the
    counts of all (task, model) pairs differ by at most 1, and so do the counts of
    all (model, human) pairs and of all (task, human) pairs. The None, [] and
    ValueError cases are those of build_basic_schedule.
    """
    if not _is_feasible(t, m, h, k):
        return None
    # The grid formula deals tasks to humans, so task loads are even at all times
    # and a human meets k different tasks. Only the models are left to choose.
    pairs = [
        (_rotating_label(turn, human, h, t), human)
        for turn in range(k)
        for human in range(h)
    ]
    return assign_models(pairs, m)


class DailyScheduler:
    """Variant 2. Plan one day at a time while new tasks keep arriving."""

    def __init__(self, m: int, h: int) -> None:
        _check_size("m", m, 1)
        _check_size("h", h, 1)
        self._models = m
        self._done: list[set[int]] = [set() for _ in range(h)]  # human -> tasks
        self._open: list[tuple[int, int]] = []  # heap of (labels so far, task)

    def next_day(self, new_tasks: int) -> list[Assignment]:
        """Return the jobs of the next day, listed by human.

        First add new_tasks tasks with the next free numbers. Then each human in
        turn gets the task with the fewest labels so far among the tasks that this
        human has not labeled, with ties to the lowest number. A human with no such
        task gets no job. After any job, the model counts of each task over all
        days differ by at most 1. Raise ValueError for a bad number of tasks.
        """
        _check_size("new_tasks", new_tasks, 0)
        first = len(self._open)
        for task in range(first, first + new_tasks):
            heapq.heappush(self._open, (0, task))
        jobs: list[Assignment] = []
        for human, done in enumerate(self._done):
            skipped = []
            while self._open and self._open[0][1] in done:
                skipped.append(heapq.heappop(self._open))
            if self._open:
                labels, task = self._open[0]
                heapq.heapreplace(self._open, (labels + 1, task))
                done.add(task)
                jobs.append((task, labels % self._models, human))
            for entry in skipped:
                heapq.heappush(self._open, entry)
        return jobs


def assign_annotators(a: int, m: int, q: int, n: int) -> list[tuple[int, int, int]]:
    """Variant 3. Return n different (annotator, model, question) jobs.

    After any number of jobs, the counts of all (model, question) pairs differ by
    at most 1, and so do the model counts of each annotator. Raise ValueError when
    a, m or q is below 1 or when n is outside 0..a * m * q.
    """
    _check_size("a", a, 1)
    _check_size("m", m, 1)
    _check_size("q", q, 1)
    _check_size("n", n, 0)
    if n > a * m * q:
        raise ValueError("n is larger than the number of different jobs")
    jobs = []
    for number in range(n):
        block, model = divmod(number, m)
        row, annotator = divmod(block, a)
        jobs.append((annotator, model, _rotating_label(row, annotator, a, q)))
    return jobs


# ------------------------------------------- practice variants (the bank's own)


def _rotating_label(row: int, col: int, width: int, labels: int) -> int:
    """Label of one cell in a grid with `width` columns.

    Reading the grid row by row, the labels simply count 0, 1, 2, ... and wrap.
    That alone would repeat the same row pattern after `cycle` rows, so the
    count skips one extra label each time a cycle ends.
    """
    cycle = labels // gcd(width, labels)
    return (row * width + col + row // cycle) % labels


def build_schedule(t: int, m: int, h: int) -> list[Assignment]:
    """Return a fair list of (task, model, human) jobs.

    Every human labels every task once. Model counts differ by at most 1 within
    each task, within each human and overall. Jobs are listed by task, then human.
    Raise ValueError for a bad size.
    """
    _check_size("t", t, 0)
    _check_size("m", m, 1)
    _check_size("h", h, 1)
    return [
        (task, _rotating_label(task, human, h, m), human)
        for task in range(t)
        for human in range(h)
    ]


def schedule_every_answer(t: int, m: int, h: int) -> list[Assignment]:
    """Return jobs that cover every (task, model) pair exactly once.

    No human sees a task twice. Human loads differ by at most 1, both in total
    and among the jobs of each model. Raise ValueError when this cannot be done
    or when a size is bad.
    """
    _check_size("t", t, 0)
    _check_size("m", m, 1)
    _check_size("h", h, 1)
    if t > 0 and m > h:
        raise ValueError("a task has more answers than there are humans")
    # Same grid as build_schedule, with models as columns and humans as labels.
    return [
        (task, model, _rotating_label(task, model, m, h))
        for task in range(t)
        for model in range(m)
    ]


def schedule_with_overlap(t: int, m: int, h: int, k: int) -> list[Assignment]:
    """Return jobs in which each task is labeled by exactly k different humans.

    Human loads differ by at most 1. Model counts differ by at most 1 within each
    task, within each human and overall. Raise ValueError for a bad size or when
    k is outside 1..h.
    """
    _check_size("t", t, 0)
    _check_size("m", m, 1)
    _check_size("h", h, 1)
    _check_size("k", k, 1)
    if k > h:
        raise ValueError("k must not be larger than h")
    # Deal the t * k label slots to the humans like cards. The k slots of one
    # task are consecutive and k <= h, so they reach k different humans.
    pairs = [(slot // k, slot % h) for slot in range(t * k)]
    return assign_models(pairs, m)


def assign_models(pairs: Sequence[tuple[int, int]], m: int) -> list[Assignment]:
    """Give each (task, human) pair one model and return the jobs in input order.

    After any number of jobs, model counts differ by at most 1 within each task and
    within each human. Over the full list, the total model counts also differ by at
    most 1. Raise ValueError for a repeated pair, a bad number or a bad m.
    """
    _check_size("m", m, 1)
    pairs = [(task, human) for task, human in pairs]
    for task, human in pairs:
        _check_size("a task number", task, 0)
        _check_size("a human number", human, 0)
    if len(set(pairs)) != len(pairs):
        raise ValueError("a (task, human) pair is repeated")

    # Edges join a task node to a human node. Each task and human is split into
    # groups of m edges. If the edges of a group all get different models, a full
    # group uses each model once, so counts at that task or human differ by <= 1.
    nodes: list[dict[int, int]] = []  # node -> {model: edge}
    ends: list[tuple[int, int]] = []  # edge -> (task node, human node)
    model_of: list[int] = []
    current: dict[tuple[str, int], int] = {}
    degree: dict[tuple[str, int], int] = {}

    def node_for(side: str, number: int) -> int:
        key = (side, number)
        used = degree.get(key, 0)
        if used % m == 0:
            current[key] = len(nodes)
            nodes.append({})
        degree[key] = used + 1
        return current[key]

    def free_model(node: int) -> int:
        model = 0
        while model in nodes[node]:
            model += 1
        return model  # below m, because the node still has room for an edge

    def path_from(node: int, first: int, second: int) -> list[int]:
        """Edges met from node when the models alternate first, second, first."""
        path = []
        want, other = first, second
        while want in nodes[node]:
            edge = nodes[node][want]
            path.append(edge)
            left, right = ends[edge]
            node = right if node == left else left
            want, other = other, want
        return path

    def swap(path: list[int], first: int, second: int) -> None:
        """Exchange the two models on every edge of a path."""
        for edge in path:
            for node in ends[edge]:
                del nodes[node][model_of[edge]]
        for edge in path:
            model_of[edge] = second if model_of[edge] == first else first
            for node in ends[edge]:
                nodes[node][model_of[edge]] = edge

    for edge, (task, human) in enumerate(pairs):
        left, right = node_for("task", task), node_for("human", human)
        a, b = free_model(left), free_model(right)
        if a in nodes[right]:
            # Free model a at the human. The path enters task nodes through a,
            # and `left` has no edge with a, so the path never reaches `left`.
            swap(path_from(right, a, b), a, b)
        ends.append((left, right))
        model_of.append(a)
        nodes[left][a] = nodes[right][a] = edge

    # Every task and human is fair now. Move surplus between models until the
    # totals are fair too. A swap along a whole path keeps each group valid.
    totals = [0] * m
    for model in model_of:
        totals[model] += 1
    while True:
        big = max(range(m), key=totals.__getitem__)
        small = min(range(m), key=totals.__getitem__)
        if totals[big] - totals[small] <= 1:
            break
        path = _surplus_path(nodes, big, small, path_from)
        swap(path, big, small)
        totals[big] -= 1
        totals[small] += 1

    return [(task, model_of[i], human) for i, (task, human) in enumerate(pairs)]


def _surplus_path(
    nodes: list[dict[int, int]],
    big: int,
    small: int,
    path_from: Callable[[int, int, int], list[int]],
) -> list[int]:
    """A maximal path that alternates big and small and has one more big."""
    for node, used in enumerate(nodes):
        if big in used and small not in used:
            path = path_from(node, big, small)
            if len(path) % 2 == 1:
                return path
    raise AssertionError("a surplus path exists whenever big has more edges")


def job_at(n: int, t: int, m: int, h: int) -> Assignment:
    """Return job number n (from 0) of a full valid schedule of t * h jobs.

    After any number of jobs, human loads differ by at most 1, and so do model
    counts within each human, within each task and overall.
    Raise ValueError for a bad size or a job number outside the schedule.
    """
    _check_size("t", t, 0)
    _check_size("m", m, 1)
    _check_size("h", h, 1)
    _check_size("n", n, 0)
    if n >= t * h:
        raise ValueError("n is past the end of the schedule")
    task, human = divmod(n, h)
    return task, _rotating_label(task, human, h, m), human
