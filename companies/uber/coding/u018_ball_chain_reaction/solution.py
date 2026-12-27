"""Fewest seconds to absorb all balls: base problem and variants."""

from __future__ import annotations

from math import isqrt
from typing import Sequence

Point = tuple[int, int]


def _checked(points: Sequence[Sequence[int]], d: int) -> list[Point]:
    """Validate the input and return the points as a new list of tuples."""
    # type(...) is int also rejects booleans, which isinstance would accept.
    if type(d) is not int or d < 1:
        raise ValueError(f"d must be an integer of at least 1, got {d!r}")
    checked: list[Point] = []
    for point in points:
        if (
            not isinstance(point, (list, tuple))
            or len(point) != 2
            or any(type(value) is not int for value in point)
        ):
            raise ValueError(f"each point must be two integers, got {point!r}")
        checked.append((point[0], point[1]))
    return checked


class _Groups:
    """Disjoint sets over items 0 to n - 1, with a running group count."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n  # Correct only at roots.
        self.count = n

    def find(self, item: int) -> int:
        parent = self.parent
        while parent[item] != item:
            parent[item] = parent[parent[item]]  # Path halving.
            item = parent[item]
        return item

    def join(self, a: int, b: int) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a == root_b:
            return
        if self.size[root_a] < self.size[root_b]:
            root_a, root_b = root_b, root_a
        self.parent[root_b] = root_a  # The smaller tree goes underneath.
        self.size[root_a] += self.size[root_b]
        self.count -= 1


def min_seconds_to_absorb(points: Sequence[Sequence[int]], d: int) -> int:
    """Return the fewest seconds needed to absorb every ball.

    Two balls attract when their Euclidean distance is strictly less than d.
    Return 0 for no balls. Raise ValueError for a malformed point or for a d
    that is not an integer of at least 1.
    """
    balls = _checked(points, d)
    groups = _Groups(len(balls))
    limit = d * d
    for i, (x1, y1) in enumerate(balls):
        for j in range(i):
            x2, y2 = balls[j]
            dx, dy = x1 - x2, y1 - y2
            # Squared integers keep the comparison exact at distance d.
            if dx * dx + dy * dy < limit:
                groups.join(i, j)
    return groups.count


def min_seconds_to_absorb_second_way(
    points: Sequence[Sequence[int]], d: int
) -> int:
    """Return the same answer as min_seconds_to_absorb by a different method.

    Raise ValueError for the same invalid inputs.
    """
    remaining = _checked(points, d)
    limit = d * d
    seconds = 0
    while remaining:
        seconds += 1  # Start one chain reaction from any ball that is left.
        stack = [remaining.pop()]
        while stack:
            x, y = stack.pop()
            far: list[Point] = []
            for ball in remaining:
                dx, dy = ball[0] - x, ball[1] - y
                if dx * dx + dy * dy < limit:
                    stack.append(ball)  # Absorbed now, spreads later.
                else:
                    far.append(ball)
            remaining = far
    return seconds


def min_seconds_same_line(points: Sequence[Sequence[int]], d: int) -> int:
    """Return the fewest seconds under the row and column rule.

    Two balls attract when they share x or share y, and the gap along the
    other axis is at most d. Return 0 for no balls. Raise ValueError for a
    malformed point or for a d that is not an integer of at least 1.
    """
    balls = _checked(points, d)
    groups = _Groups(len(balls))
    # First pass: rows (equal y), ordered by x. Second pass: columns.
    for line, along in ((1, 0), (0, 1)):
        order = sorted(
            range(len(balls)), key=lambda i: (balls[i][line], balls[i][along])
        )
        for a, b in zip(order, order[1:]):
            same_line = balls[a][line] == balls[b][line]
            if same_line and balls[b][along] - balls[a][along] <= d:
                groups.join(a, b)
    return groups.count


def min_seconds_many_balls(points: Sequence[Sequence[int]], d: int) -> int:
    """Return the same answer as min_seconds_to_absorb, for large inputs.

    Raise ValueError for the same invalid inputs.
    """
    balls = _checked(points, d)
    groups = _Groups(len(balls))
    limit = d * d

    # Two balls in one cell differ by at most side - 1 on each axis. This is
    # the largest side with 2 * (side - 1)^2 < d^2, so they always attract.
    side = isqrt((limit - 1) // 2) + 1
    cells: dict[Point, list[int]] = {}
    for i, (x, y) in enumerate(balls):
        members = cells.setdefault((x // side, y // side), [])
        if members:
            groups.join(members[0], i)
        members.append(i)

    # Balls that attract differ by at most d - 1 on each axis, so their cells
    # differ by at most this many steps. The value never exceeds 2.
    reach = (d - 1 + side - 1) // side
    # Half of the surrounding cells is enough, because pairs are symmetric.
    steps = [
        (cx, cy)
        for cx in range(reach + 1)
        for cy in range(-reach, reach + 1)
        if (cx, cy) > (0, 0)
    ]
    for (cell_x, cell_y), here in cells.items():
        for step_x, step_y in steps:
            there = cells.get((cell_x + step_x, cell_y + step_y))
            if there is None or groups.find(here[0]) == groups.find(there[0]):
                continue
            # One close pair joins the two whole cells, so stop at the first.
            if any(
                (balls[i][0] - balls[j][0]) ** 2
                + (balls[i][1] - balls[j][1]) ** 2
                < limit
                for i in here
                for j in there
            ):
                groups.join(here[0], there[0])
    return groups.count
