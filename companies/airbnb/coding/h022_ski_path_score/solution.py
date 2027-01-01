"""h022: Ski path with the best score."""

from __future__ import annotations

import heapq
import re
from collections import deque
from collections.abc import Callable, Collection, Sequence
from typing import Optional, Union

Number = Union[int, str]  # the source writes whole numbers as strings

# The small team version uses at most this many spots, or spots plus runs when
# the team shares the cost of a run.
MOST_ITEMS = 20

_Runs = dict[str, list[tuple[str, int]]]  # spot -> [(next spot, cost)]
_WHOLE_NUMBER = re.compile(r"[+-]?[0-9]+")


def _number(value: Number, label: str) -> int:
    if isinstance(value, str) and _WHOLE_NUMBER.fullmatch(value):
        return int(value)
    # bool is a subclass of int, so it has to be excluded by hand.
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    raise ValueError(f"{label} must be a whole number, got {value!r}")


def _spot(name: object) -> str:
    if not isinstance(name, str):
        raise ValueError(f"a spot must be a string, got {name!r}")
    return name


def _is_end(name: str) -> bool:
    return name.startswith("END")


def _build(
    travel: Sequence[Sequence], points: Sequence[Sequence], start: str
) -> tuple[_Runs, dict[str, int], list[str]]:
    """Validate the input. Return the runs, all rewards and a topological order."""
    rewards: dict[str, int] = {}
    for name, reward in points:
        if _spot(name) in rewards:
            raise ValueError(f"two rewards for {name!r}")
        rewards[name] = _number(reward, f"the reward of {name!r}")
    runs: _Runs = {name: [] for name in rewards}
    for source, cost, target in travel:
        runs.setdefault(_spot(target), [])
        runs.setdefault(_spot(source), []).append((target, _number(cost, "a cost")))
    runs.setdefault(_spot(start), [])
    for name in runs:
        rewards.setdefault(name, 0)  # the start has no entry in points
    return runs, rewards, _topological_order(runs)


def _topological_order(runs: _Runs) -> list[str]:
    """Kahn's algorithm. Every run points forward in the returned order."""
    waiting = {name: 0 for name in runs}  # number of unprocessed incoming runs
    for outgoing in runs.values():
        for target, _ in outgoing:
            waiting[target] += 1

    ready = deque(name for name, count in waiting.items() if count == 0)
    order: list[str] = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for target, _ in runs[node]:
            waiting[target] -= 1
            if waiting[target] == 0:
                ready.append(target)

    if len(order) != len(runs):  # nodes on or behind a cycle never get ready
        raise ValueError("the graph contains a cycle")
    return order


def _best_score(
    travel: Sequence[Sequence],
    points: Sequence[Sequence],
    start: str,
    is_end: Callable[[str], bool],
) -> Optional[int]:
    runs, rewards, order = _build(travel, points, start)
    # best[v] is the best score of a path from start to v. Spots that start
    # cannot reach stay out of the dictionary.
    best: dict[str, int] = {start: rewards[start]}
    for node in order:
        if node not in best:
            continue
        # All runs into node are done, so best[node] is final here.
        for target, cost in runs[node]:
            score = best[node] - cost + rewards[target]
            if target not in best or score > best[target]:
                best[target] = score
    return max((score for name, score in best.items() if is_end(name)), default=None)


def max_ski_score(
    travel: Sequence[Sequence], points: Sequence[Sequence], start: str = "start"
) -> Optional[int]:
    """Return the largest score of a path from start to a spot whose name starts with END.

    The score is the sum of the rewards on the path minus the sum of its costs. A
    spot that is not in points has the reward 0. Return None when no such path
    exists. Raise ValueError for invalid input or a graph with a cycle.
    """
    return _best_score(travel, points, start, _is_end)


def max_ski_score_to_ends(
    travel: Sequence[Sequence],
    points: Sequence[Sequence],
    ends: Collection[str],
    start: str = "start",
) -> Optional[int]:
    """Return the same score as max_ski_score when the finish spots are given by name.

    Names that are not in the graph are ignored. Raise ValueError when ends is one
    string, for invalid input or for a graph with a cycle.
    """
    if isinstance(ends, str):
        raise ValueError("ends must be a collection of names, not one string")
    return _best_score(travel, points, start, set(ends).__contains__)


def best_ski_path(
    travel: Sequence[Sequence], points: Sequence[Sequence], start: str = "start"
) -> Optional[tuple[int, list[str]]]:
    """Return (score, names) for the best path from start to an END spot.

    Among paths with the same score, return the one whose list of names is
    smallest in Python's list order. Return None when no path exists. Raise
    ValueError for invalid input or a graph with a cycle.
    """
    runs, rewards, order = _build(travel, points, start)

    # tail[v] = (best score of a path from v to an end, next spot or None).
    # Working backward makes the tie rule local: all candidate paths at v share
    # the name v, so stopping beats going on, and then the smaller next name wins.
    tail: dict[str, tuple[int, Optional[str]]] = {}
    for node in reversed(order):
        choice: Optional[tuple[int, Optional[str]]] = None
        if _is_end(node):
            choice = (rewards[node], None)
        for target, cost in runs[node]:
            if target not in tail:
                continue  # no end can be reached through target
            score = rewards[node] - cost + tail[target][0]
            if choice is None or score > choice[0]:
                choice = (score, target)
            elif score == choice[0] and choice[1] is not None and target < choice[1]:
                choice = (score, target)
        if choice is not None:
            tail[node] = choice

    if start not in tail:
        return None
    path: list[str] = []
    current: Optional[str] = start
    while current is not None:
        path.append(current)
        current = tail[current][1]
    return tail[start][0], path


def max_ski_score_with_limit(
    travel: Sequence[Sequence], points: Sequence[Sequence], max_runs: int, start: str = "start"
) -> Optional[int]:
    """Return the largest score of a path to an END spot that uses at most max_runs runs.

    Return None when no such path exists. Raise ValueError for invalid input, a
    graph with a cycle or a negative limit.
    """
    if not isinstance(max_runs, int) or isinstance(max_runs, bool) or max_runs < 0:
        raise ValueError("max_runs must be an int that is at least 0")
    runs, rewards, _ = _build(travel, points, start)

    # layer[v] is the best score of a path from start to v with exactly
    # `used` runs, where `used` grows by one in each round.
    layer: dict[str, int] = {start: rewards[start]}
    answer: Optional[int] = rewards[start] if _is_end(start) else None
    for _ in range(max_runs):
        following: dict[str, int] = {}
        for node, score_here in layer.items():
            for target, cost in runs[node]:
                score = score_here - cost + rewards[target]
                if target not in following or score > following[target]:
                    following[target] = score
        if not following:  # no path has this many runs
            break
        for name, score in following.items():
            if _is_end(name) and (answer is None or score > answer):
                answer = score
        layer = following
    return answer


def _check_skiers(skiers: int) -> None:
    if not isinstance(skiers, int) or isinstance(skiers, bool) or skiers < 1:
        raise ValueError("skiers must be an int that is at least 1")


def max_team_score_small(
    travel: Sequence[Sequence],
    points: Sequence[Sequence],
    skiers: int,
    start: str = "start",
    share_costs: bool = False,
) -> Optional[int]:
    """Return the best team score when every skier takes one path to an END spot.

    The team gets the reward of a spot once. Each skier pays for each run, or the
    team pays for a run only once when share_costs is True. Rewards may be negative.
    Return None when no END spot can be reached. Raise ValueError for invalid input,
    a graph with a cycle or more than MOST_ITEMS spots. With share_costs=True, runs
    count toward that limit too.
    """
    _check_skiers(skiers)
    runs, rewards, order = _build(travel, points, start)
    items = len(runs) + (sum(map(len, runs.values())) if share_costs else 0)
    if items > MOST_ITEMS:
        raise ValueError(f"at most {MOST_ITEMS} items, got {items}")

    spot_bit = {name: 1 << i for i, name in enumerate(order)}
    moves: dict[str, list[tuple[str, int, int]]] = {}  # spot -> [(next, cost, run bit or 0)]
    next_bit = 1 << len(order)
    for name in order:
        moves[name] = []
        for target, cost in runs[name]:
            moves[name].append((target, cost, next_bit if share_costs else 0))
            next_bit <<= 1

    # team[seen] is the best score after some skiers, where seen marks the spots
    # (and the shared runs) that the team has used already.
    team: dict[int, int] = {0: 0}
    for _ in range(skiers):
        here: dict[str, dict[int, int]] = {name: {} for name in order}
        for seen, score in team.items():
            gain = 0 if seen & spot_bit[start] else rewards[start]
            here[start][seen | spot_bit[start]] = score + gain
        after: dict[int, int] = {}
        for name in order:
            if _is_end(name):
                for seen, score in here[name].items():
                    after[seen] = max(score, after.get(seen, score))
            for target, cost, run_bit in moves[name]:
                there = here[target]
                for seen, score in here[name].items():
                    price = 0 if seen & run_bit else cost
                    gain = 0 if seen & spot_bit[target] else rewards[target]
                    now = seen | run_bit | spot_bit[target]
                    total = score - price + gain
                    there[now] = max(total, there.get(now, total))
        if after == team:
            break  # one more skier changes nothing, so the others do not either
        team = after
    return max(team.values(), default=None)


def max_team_score(
    travel: Sequence[Sequence], points: Sequence[Sequence], skiers: int, start: str = "start"
) -> Optional[int]:
    """Return the best team score when every skier takes one path to an END spot.

    The team gets the reward of a spot once, and each skier pays for each run.
    Return None when no END spot can be reached. Raise ValueError for invalid
    input, a graph with a cycle or a negative reward.
    """
    _check_skiers(skiers)
    runs, rewards, order = _build(travel, points, start)
    for name, reward in rewards.items():
        if reward < 0:
            raise ValueError(f"the reward of {name!r} is negative")

    # Min-cost flow. Spot i becomes the nodes 2i (arrive) and 2i + 1 (leave). One
    # unit of flow is one skier. The first skier through a spot takes the arc that
    # holds the reward, because it is cheaper than the free arc beside it.
    index = {name: i for i, name in enumerate(order)}
    source, sink = 2 * index[start], 2 * len(order)
    tips: list[int] = []
    room: list[int] = []
    price: list[int] = []
    arcs_from: list[list[int]] = [[] for _ in range(sink + 1)]

    def add_arc(a: int, b: int, capacity: int, cost: int) -> None:
        for tail_node, tip, cap, c in ((a, b, capacity, cost), (b, a, 0, -cost)):
            arcs_from[tail_node].append(len(tips))
            tips.append(tip)
            room.append(cap)
            price.append(c)

    for name in order:
        arrive, leave = 2 * index[name], 2 * index[name] + 1
        add_arc(arrive, leave, skiers, 0)
        if rewards[name] > 0:
            add_arc(arrive, leave, 1, -rewards[name])
        if _is_end(name):
            add_arc(leave, sink, skiers, 0)
        for target, cost in runs[name]:
            add_arc(leave, 2 * index[target], skiers, cost)

    # Node numbers follow the topological order, so one pass gives exact distances.
    infinity = float("inf")
    potential: list[float] = [infinity] * (sink + 1)
    potential[source] = 0
    for a in range(sink):
        if potential[a] < infinity:
            for arc in arcs_from[a]:
                if room[arc] and potential[a] + price[arc] < potential[tips[arc]]:
                    potential[tips[arc]] = potential[a] + price[arc]
    if potential[sink] == infinity:
        return None

    total = 0
    waiting = skiers
    while waiting:
        # Dijkstra on reduced costs, which are never negative.
        distance: list[float] = [infinity] * (sink + 1)
        distance[source] = 0
        via = [-1] * (sink + 1)
        heap: list[tuple[float, int]] = [(0, source)]
        while heap:
            d, a = heapq.heappop(heap)
            if d > distance[a]:
                continue
            for arc in arcs_from[a]:
                b = tips[arc]
                if room[arc]:
                    candidate = d + price[arc] + potential[a] - potential[b]
                    if candidate < distance[b]:
                        distance[b] = candidate
                        via[b] = arc
                        heapq.heappush(heap, (candidate, b))
        # A node that gets out of reach stays out of reach, so it needs no update.
        for a, d in enumerate(distance):
            if d < infinity:
                potential[a] += d

        path = []
        b = sink
        while b != source:
            path.append(via[b])
            b = tips[via[b] ^ 1]
        together = min(waiting, min(room[arc] for arc in path))
        for arc in path:
            room[arc] -= together
            room[arc ^ 1] += together
        waiting -= together
        total -= together * sum(price[arc] for arc in path)
    return total
