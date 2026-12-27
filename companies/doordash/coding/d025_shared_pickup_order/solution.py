"""Reference solution for d025: longest shared pickup order for two drivers."""
from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterator, Sequence


def _check_route(route: Sequence[str]) -> None:
    # A bare string is a sequence of letters, which is almost surely a mistake.
    if isinstance(route, str):
        raise ValueError("a route must be a list of restaurant names, not one string")
    for name in route:
        if not isinstance(name, str) or not name:
            raise ValueError(f"each restaurant must be a non-empty string, got {name!r}")


def _check_no_repeats(route: Sequence[str]) -> None:
    if len(set(route)) != len(route):
        raise ValueError("a restaurant appears more than once in one route")


def _suffix_lengths(first: Sequence[str], second: Sequence[str]) -> list[list[int]]:
    """lengths[i][j] is the best length for first[i:] and second[j:]."""
    n, m = len(first), len(second)
    # The extra row and column of zeros stand for a route with no stops left.
    lengths = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row, below = lengths[i], lengths[i + 1]
        for j in range(m - 1, -1, -1):
            if first[i] == second[j]:
                row[j] = 1 + below[j + 1]
            else:
                row[j] = max(below[j], row[j + 1])
    return lengths


def longest_shared_order(first: Sequence[str], second: Sequence[str]) -> list[str]:
    """Return the longest list of stops that follows the order of both routes.

    On a tie, return the answer whose stops come earliest in `first`: compare
    the position of the first stop, then of the second stop, and so on.
    Raise ValueError for an invalid route.
    """
    _check_route(first)
    _check_route(second)
    lengths = _suffix_lengths(first, second)
    stops: list[str] = []
    i = j = 0
    while lengths[i][j] > 0:
        if first[i] == second[j]:
            stops.append(first[i])
            i += 1
            j += 1
        elif lengths[i][j + 1] == lengths[i][j]:
            # Skip in `second` when that costs nothing, so first[i] keeps its
            # chance. This test must come first, or the tie rule breaks.
            j += 1
        else:
            i += 1
    return stops


def shared_order_length(first: Sequence[str], second: Sequence[str]) -> int:
    """Return only the number of stops in the longest shared order.

    Keep the extra memory small, because the routes can be long.
    Raise ValueError for an invalid route.
    """
    _check_route(first)
    _check_route(second)
    if len(second) > len(first):
        first, second = second, first
    return _forward_row(first, 0, len(first), second, 0, len(second))[-1]


def _forward_row(
    first: Sequence[str], a: int, b: int, second: Sequence[str], c: int, d: int
) -> list[int]:
    """row[t] is the best length for first[a:b] and second[c:c + t]."""
    row = [0] * (d - c + 1)
    for i in range(a, b):
        stop = first[i]
        diagonal = 0  # The old row[t - 1], from before this pass changed it.
        for t in range(1, d - c + 1):
            above = row[t]
            if stop == second[c + t - 1]:
                row[t] = diagonal + 1
            elif row[t - 1] > above:
                row[t] = row[t - 1]
            diagonal = above
    return row


def _backward_row(
    first: Sequence[str], a: int, b: int, second: Sequence[str], c: int, d: int
) -> list[int]:
    """row[t] is the best length for first[a:b] and second[c + t:d]."""
    row = [0] * (d - c + 1)
    for i in range(b - 1, a - 1, -1):
        stop = first[i]
        diagonal = 0
        for t in range(d - c - 1, -1, -1):
            below = row[t]
            if stop == second[c + t]:
                row[t] = diagonal + 1
            elif row[t + 1] > below:
                row[t] = row[t + 1]
            diagonal = below
    return row


def longest_shared_order_low_memory(
    first: Sequence[str], second: Sequence[str]
) -> list[str]:
    """Return a longest shared order. Any longest one is accepted on a tie.

    Keep the extra memory small, because the routes can be long.
    Raise ValueError for an invalid route.
    """
    _check_route(first)
    _check_route(second)
    if len(second) > len(first):
        first, second = second, first
    stops: list[str] = []

    def solve(a: int, b: int, c: int, d: int) -> None:
        if a == b or c == d:
            return
        if b - a == 1:
            if any(first[a] == second[j] for j in range(c, d)):
                stops.append(first[a])
            return
        middle = (a + b) // 2
        left = _forward_row(first, a, middle, second, c, d)
        right = _backward_row(first, middle, b, second, c, d)
        cut = c + max(range(d - c + 1), key=lambda t: left[t] + right[t])
        del left, right  # Free both rows before going deeper.
        solve(a, middle, c, cut)
        solve(middle, b, cut, d)

    # The range of `first` halves each time, so the depth is about log2(n).
    solve(0, len(first), 0, len(second))
    return stops


def longest_shared_order_no_repeats(
    first: Sequence[str], second: Sequence[str]
) -> list[str]:
    """Return the longest shared order when no route repeats a restaurant.

    Use the tie rule of longest_shared_order. The routes can hold 100,000
    stops each. Raise ValueError for an invalid route or a repeat in a route.
    """
    for route in (first, second):
        _check_route(route)
        _check_no_repeats(route)
    place = {name: index for index, name in enumerate(second)}
    shared = [name for name in first if name in place]

    # Go from right to left. best[i] is the longest valid list that starts at
    # shared[i]. negated[k] is minus the largest starting place in `second`
    # among the lists of length k + 1 seen so far, so it stays sorted.
    best = [0] * len(shared)
    negated: list[int] = []
    for i in range(len(shared) - 1, -1, -1):
        value = -place[shared[i]]
        k = bisect_left(negated, value)
        if k == len(negated):
            negated.append(value)
        else:
            negated[k] = value
        best[i] = k + 1

    stops: list[str] = []
    needed, last = len(negated), -1
    for i, name in enumerate(shared):
        # The place test is a safeguard. Among stops with equal best, places
        # fall from left to right, so the first one found already fits.
        if best[i] == needed and place[name] > last:
            stops.append(name)
            last = place[name]
            needed -= 1
    return stops


def all_longest_shared_orders(
    first: Sequence[str], second: Sequence[str], limit: int
) -> list[list[str]]:
    """Return the different longest shared orders, sorted, at most `limit`.

    Sort them as Python sorts lists of strings, and keep the first `limit`.
    Two orders are different when their names differ. With no shared
    restaurant, the only answer is the empty order, so return [[]].
    Raise ValueError for an invalid route or a limit that is not a whole
    number of at least 1.
    """
    _check_route(first)
    _check_route(second)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError(f"limit must be a whole number of at least 1, got {limit!r}")
    lengths = _suffix_lengths(first, second)
    if lengths[0][0] == 0:
        return [[]]

    in_first: dict[str, list[int]] = {}
    in_second: dict[str, list[int]] = {}
    for route, places in ((first, in_first), (second, in_second)):
        for index, name in enumerate(route):
            places.setdefault(name, []).append(index)
    names = sorted(in_first.keys() & in_second.keys())

    def next_steps(i: int, j: int) -> Iterator[tuple[str, int, int]]:
        """Yield each next stop that keeps the best length, in name order."""
        for name in names:
            rows, columns = in_first[name], in_second[name]
            r, c = bisect_left(rows, i), bisect_left(columns, j)
            if r == len(rows) or c == len(columns):
                continue
            # The earliest copy leaves the most room, so other copies add nothing.
            after_i, after_j = rows[r] + 1, columns[c] + 1
            if 1 + lengths[after_i][after_j] == lengths[i][j]:
                yield name, after_i, after_j

    orders: list[list[str]] = []
    path: list[str] = []
    stack = [next_steps(0, 0)]  # An explicit stack has no recursion limit.
    while stack and len(orders) < limit:
        step = next(stack[-1], None)
        if step is None:
            stack.pop()
            if path:
                path.pop()
            continue
        name, i, j = step
        path.append(name)
        if lengths[i][j] == 0:
            orders.append(path.copy())
            path.pop()
        else:
            stack.append(next_steps(i, j))
    return orders


def longest_shared_order_many(routes: Sequence[Sequence[str]]) -> list[str]:
    """Return the longest list of stops that follows the order of every route.

    There is at least one route, and no route repeats a restaurant. On a tie,
    use the rule of longest_shared_order with routes[0] as `first`.
    Raise ValueError for no routes, an invalid route or a repeat in a route.
    """
    if isinstance(routes, str) or len(routes) == 0:
        raise ValueError("give a list with at least one route")
    for route in routes:
        _check_route(route)
        _check_no_repeats(route)
    places = [{name: index for index, name in enumerate(route)} for route in routes]
    shared = [name for name in routes[0] if all(name in place for place in places)]
    spots = [tuple(place[name] for place in places) for name in shared]

    def before(x: int, y: int) -> bool:
        return all(p < q for p, q in zip(spots[x], spots[y]))

    # best[i] is the longest valid list that starts at shared[i].
    best = [1] * len(shared)
    for i in range(len(shared) - 1, -1, -1):
        for j in range(i + 1, len(shared)):
            if best[j] >= best[i] and before(i, j):
                best[i] = best[j] + 1

    stops: list[str] = []
    needed, last = max(best, default=0), -1
    for i, name in enumerate(shared):
        if best[i] == needed and (last < 0 or before(last, i)):
            stops.append(name)
            last = i
            needed -= 1
    return stops


def longest_shared_run(first: Sequence[str], second: Sequence[str]) -> list[str]:
    """Return the longest list of stops that are next to each other in both routes.

    On a tie, return the one that starts earliest in `first`.
    Raise ValueError for an invalid route.
    """
    _check_route(first)
    _check_route(second)
    # row[j + 1] is the length of the shared run that ends at first[i] and second[j].
    row = [0] * (len(second) + 1)
    best, end = 0, 0
    for i, stop in enumerate(first):
        # Go from right to left, so row[j] still holds the value for first[i - 1].
        for j in range(len(second) - 1, -1, -1):
            row[j + 1] = row[j] + 1 if stop == second[j] else 0
            # Only a strictly longer run replaces the best, so the earliest wins.
            if row[j + 1] > best:
                best, end = row[j + 1], i + 1
    return list(first[end - best:end])
