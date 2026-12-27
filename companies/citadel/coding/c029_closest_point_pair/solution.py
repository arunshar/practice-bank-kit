"""c029: smallest squared distance between two points in a plane."""
from __future__ import annotations

import sys
from typing import List, Sequence, Tuple

# A point together with its position in the caller's list: (x, y, index).
_Tagged = Tuple[int, int, int]
# A candidate answer: (squared distance, one index, the other index).
_Best = Tuple[int, int, int]

_ASCII_DIGITS = frozenset("0123456789")


def _tag_points(points: Sequence[Sequence[int]]) -> List[_Tagged]:
    """Check every point and attach its index."""
    if len(points) < 2:
        raise ValueError("at least two points are needed")
    tagged: List[_Tagged] = []
    for index, point in enumerate(points):
        if not isinstance(point, (tuple, list)) or len(point) != 2:
            raise ValueError(f"point {index} must be a pair, got {point!r}")
        x, y = point
        for value in (x, y):
            # bool is a subclass of int, so it needs its own test.
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"point {index} must hold integers, got {point!r}")
        tagged.append((x, y, index))
    return tagged


def _pair(a: _Tagged, b: _Tagged) -> _Best:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy, a[2], b[2]


def _merge_by_y(left: List[_Tagged], right: List[_Tagged]) -> List[_Tagged]:
    """Merge two lists that are already sorted by y."""
    merged: List[_Tagged] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i][1] <= right[j][1]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def _solve(by_x: List[_Tagged], lo: int, hi: int) -> Tuple[_Best, List[_Tagged]]:
    """Return the best pair in by_x[lo:hi] and that range sorted by y.

    The range holds at least two points. Each call halves the range, so the
    calls nest fewer than 20 deep for 200,000 points.
    """
    if hi - lo <= 3:
        # A range of 4 or more splits into halves of 2 or more, so every base
        # case has a real pair and no infinity value is needed.
        block = by_x[lo:hi]
        best = min(
            _pair(block[i], block[j])
            for i in range(len(block))
            for j in range(i + 1, len(block))
        )
        block.sort(key=lambda point: point[1])
        return best, block

    mid = (lo + hi) // 2
    split_x = by_x[mid][0]
    left_best, left_by_y = _solve(by_x, lo, mid)
    right_best, right_by_y = _solve(by_x, mid, hi)
    best = min(left_best, right_best)
    by_y = _merge_by_y(left_by_y, right_by_y)

    # A better pair has one point on each side of the split line, so both of
    # its points are closer to the line than the best distance so far.
    limit = best[0]
    strip = [p for p in by_y if (p[0] - split_x) * (p[0] - split_x) < limit]
    for i, lower in enumerate(strip):
        for j in range(i + 1, len(strip)):
            upper = strip[j]
            dy = upper[1] - lower[1]
            if dy * dy >= best[0]:
                break  # Every later point is at least this far up.
            candidate = _pair(lower, upper)
            if candidate[0] < best[0]:
                best = candidate
    return best, by_y


def _closest(points: Sequence[Sequence[int]]) -> _Best:
    by_x = _tag_points(points)
    by_x.sort()
    return _solve(by_x, 0, len(by_x))[0]


def smallest_squared_distance(points: Sequence[Sequence[int]]) -> int:
    """Return the smallest squared distance between two entries of points.

    Two entries with equal coordinates are at distance 0. Raise ValueError
    when there are fewer than two points, or when an entry is not a pair of
    integers. The input is not changed.
    """
    return _closest(points)[0]


def closest_pair_indices(points: Sequence[Sequence[int]]) -> Tuple[int, int]:
    """Return positions (i, j) with i < j of two closest entries of points.

    Any pair at the smallest distance is a correct answer. Raise ValueError
    for the same inputs as smallest_squared_distance.
    """
    _, first, second = _closest(points)
    return (first, second) if first < second else (second, first)


def _parse_int(token: str) -> int:
    digits = token[1:] if token.startswith("-") else token
    # int() alone would also accept "1_0", "+1" and non-ASCII digits.
    if not digits or not all(char in _ASCII_DIGITS for char in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def answer_from_text(text: str) -> str:
    """Return the smallest squared distance as text, for points given as text.

    The text holds n and then n pairs "x y", separated by whitespace. Raise
    ValueError when a token is not an integer, when the count does not match,
    or when n is below 2.
    """
    numbers = [_parse_int(token) for token in text.split()]
    if not numbers:
        raise ValueError("the input is empty")
    count = numbers[0]
    if count < 2 or len(numbers) != 1 + 2 * count:
        raise ValueError("n must be at least 2 and match the number of points")
    points = list(zip(numbers[1::2], numbers[2::2]))
    return str(smallest_squared_distance(points))


if __name__ == "__main__":
    print(answer_from_text(sys.stdin.read()))
