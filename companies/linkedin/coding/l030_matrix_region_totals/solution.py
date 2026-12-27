"""Rectangle sums on an integer matrix that changes between queries."""

import re
import sys
from typing import List, Sequence, Tuple

_ASCII_INTEGER = re.compile(r"[+-]?[0-9]+")


def _check_integer(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _copy_matrix(matrix: Sequence[Sequence[int]]) -> List[List[int]]:
    try:
        rows = [list(row) for row in matrix]
    except TypeError:
        raise ValueError("the matrix must be a sequence of rows") from None
    if not rows or not rows[0]:
        raise ValueError("the matrix needs at least one row and one column")
    for row in rows:
        if len(row) != len(rows[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            _check_integer(value, "a matrix value")
    return rows


def _check_rectangle(
    row_count: int, col_count: int, r1: int, c1: int, r2: int, c2: int
) -> None:
    for index in (r1, c1, r2, c2):
        _check_integer(index, "an index")
    if not (0 <= r1 <= r2 < row_count and 0 <= c1 <= c2 < col_count):
        raise ValueError("the rectangle is reversed or outside the matrix")


class RectangleSums:
    """An integer matrix with single-cell changes and rectangle sums.

    The constructor raises ValueError if the matrix is empty, has rows of
    different lengths, or holds a value that is not an integer.
    """

    def __init__(self, matrix: Sequence[Sequence[int]]) -> None:
        self._cells = _copy_matrix(matrix)
        self._row_count = len(self._cells)
        self._col_count = len(self._cells[0])
        # Fenwick tree in both directions. Index 0 is unused. Node (i, j)
        # covers the last (i & -i) rows and the last (j & -j) columns that
        # end at row i and column j, counted from 1.
        tree = [[0] * (self._col_count + 1)]
        for row in self._cells:
            tree.append([0] + row)
        # Linear-time build: each node passes its total to its parent, first
        # along the columns and then along the rows.
        for i in range(1, self._row_count + 1):
            line = tree[i]
            for j in range(1, self._col_count + 1):
                parent = j + (j & -j)
                if parent <= self._col_count:
                    line[parent] += line[j]
        for i in range(1, self._row_count + 1):
            parent = i + (i & -i)
            if parent <= self._row_count:
                source, target = tree[i], tree[parent]
                for j in range(1, self._col_count + 1):
                    target[j] += source[j]
        self._tree = tree

    def _corner_sum(self, rows: int, cols: int) -> int:
        """Sum of the first `rows` rows and the first `cols` columns."""
        total = 0
        i = rows
        while i > 0:
            line = self._tree[i]
            j = cols
            while j > 0:
                total += line[j]
                j -= j & -j
            i -= i & -i
        return total

    def get(self, r1: int, c1: int, r2: int, c2: int) -> int:
        """Return the sum of rows r1 to r2 and columns c1 to c2, inclusive.

        Raise ValueError if the corners are reversed or outside the matrix.
        """
        _check_rectangle(self._row_count, self._col_count, r1, c1, r2, c2)
        return (
            self._corner_sum(r2 + 1, c2 + 1)
            - self._corner_sum(r1, c2 + 1)
            - self._corner_sum(r2 + 1, c1)
            + self._corner_sum(r1, c1)
        )

    def set(self, r: int, c: int, value: int) -> None:
        """Replace the value at row r and column c.

        Raise ValueError if the cell is outside the matrix or the value is
        not an integer.
        """
        _check_rectangle(self._row_count, self._col_count, r, c, r, c)
        _check_integer(value, "the value")
        change = value - self._cells[r][c]
        self._cells[r][c] = value
        i = r + 1
        while i <= self._row_count:
            line = self._tree[i]
            j = c + 1
            while j <= self._col_count:
                line[j] += change
                j += j & -j
            i += i & -i


def answer_queries(
    matrix: Sequence[Sequence[int]], queries: Sequence[Tuple]
) -> List[int]:
    """Return the answers of the get queries, in order.

    A query is ("get", r1, c1, r2, c2) or ("set", r, c, value). Raise
    ValueError for any other query. The input matrix is not changed.
    """
    sums = RectangleSums(matrix)
    answers: List[int] = []
    for query in queries:
        if len(query) == 5 and query[0] == "get":
            answers.append(sums.get(*query[1:]))
        elif len(query) == 4 and query[0] == "set":
            sums.set(*query[1:])
        else:
            raise ValueError(f"unknown query: {query!r}")
    return answers


def _parse_integer(token: str) -> int:
    # int() alone would accept "1_000" and digits outside ASCII.
    if not _ASCII_INTEGER.fullmatch(token):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def run_text(text: str) -> str:
    """Return the console output for a whole console input.

    The input holds R, C, the R * C matrix values, Q and then Q queries, all
    separated by whitespace. A query is "set r c v" or "get a b c d", where
    the get covers rows a to b - 1 and columns c to d - 1. The result has one
    answer per line and no newline at the end. Raise ValueError if the input
    does not follow this layout.
    """
    tokens = text.split()
    used = 0

    def take(count: int) -> List[str]:
        nonlocal used
        if used + count > len(tokens):
            raise ValueError("the input ends too early")
        used += count
        return tokens[used - count : used]

    def numbers(count: int) -> List[int]:
        return [_parse_integer(token) for token in take(count)]

    row_count, col_count = numbers(2)
    if row_count < 1 or col_count < 1:
        raise ValueError("R and C must be positive")
    sums = RectangleSums([numbers(col_count) for _ in range(row_count)])
    query_count = numbers(1)[0]
    if query_count < 0:
        raise ValueError("Q cannot be negative")
    answers: List[int] = []
    for _ in range(query_count):
        name = take(1)[0]
        if name == "set":
            sums.set(*numbers(3))
        elif name == "get":
            # The two row bounds come first, then the two column bounds.
            top, bottom, left, right = numbers(4)
            if not (0 <= top <= bottom <= row_count
                    and 0 <= left <= right <= col_count):
                raise ValueError("a range is reversed or outside the matrix")
            if top == bottom or left == right:
                answers.append(0)
            else:
                answers.append(sums.get(top, left, bottom - 1, right - 1))
        else:
            raise ValueError(f"unknown query: {name!r}")
    if used != len(tokens):
        raise ValueError("there is input after the last query")
    return "\n".join(map(str, answers))


def run_header_text(text: str) -> str:
    """Return the console output for input whose first line holds R, C and Q.

    Then come R matrix rows and Q queries, one per line. Here "get r1 c1 r2 c2"
    names two corners, and both belong to the rectangle. The result has one
    answer per line and no newline at the end. Raise ValueError if the input
    does not follow this layout.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 3:
        raise ValueError("the first line must hold R, C and Q")
    row_count, col_count, query_count = map(_parse_integer, lines[0])
    if row_count < 1 or col_count < 1 or query_count < 0:
        raise ValueError("R and C must be positive and Q cannot be negative")
    if len(lines) != 1 + row_count + query_count:
        raise ValueError("the number of lines does not match R and Q")
    matrix = [
        [_parse_integer(token) for token in line]
        for line in lines[1 : 1 + row_count]
    ]
    if any(len(row) != col_count for row in matrix):
        raise ValueError("a matrix row does not have C values")
    queries = [
        (line[0], *map(_parse_integer, line[1:]))
        for line in lines[1 + row_count :]
    ]
    return "\n".join(map(str, answer_queries(matrix, queries)))


class RectangleAddSums:
    """An integer matrix with rectangle additions and rectangle sums.

    The constructor raises ValueError for the same matrices as RectangleSums.
    """

    def __init__(self, matrix: Sequence[Sequence[int]]) -> None:
        cells = _copy_matrix(matrix)
        self._row_count = len(cells)
        self._col_count = len(cells[0])
        # The starting values never change, so a plain prefix table holds them.
        self._start = [[0] * (self._col_count + 1)]
        for row in cells:
            above = self._start[-1]
            line = [0]
            running = 0
            for j, value in enumerate(row, 1):
                running += value
                line.append(above[j] + running)
            self._start.append(line)
        # The additions live in a difference array D. Each node keeps four
        # totals: D, i * D, j * D and i * j * D.
        self._tree = [
            [[0, 0, 0, 0] for _ in range(self._col_count + 1)]
            for _ in range(self._row_count + 1)
        ]

    def _add_difference(self, row: int, col: int, delta: int) -> None:
        """Add delta to D at a position counted from 1."""
        if row > self._row_count or col > self._col_count:
            return  # This position lies past every possible query.
        parts = (delta, row * delta, col * delta, row * col * delta)
        i = row
        while i <= self._row_count:
            j = col
            while j <= self._col_count:
                node = self._tree[i][j]
                for k in range(4):
                    node[k] += parts[k]
                j += j & -j
            i += i & -i

    def add(self, r1: int, c1: int, r2: int, c2: int, delta: int) -> None:
        """Add delta to every cell in rows r1 to r2 and columns c1 to c2.

        Both ends are inclusive. Raise ValueError if the corners are reversed
        or outside the matrix, or if delta is not an integer.
        """
        _check_rectangle(self._row_count, self._col_count, r1, c1, r2, c2)
        _check_integer(delta, "delta")
        self._add_difference(r1 + 1, c1 + 1, delta)
        self._add_difference(r1 + 1, c2 + 2, -delta)
        self._add_difference(r2 + 2, c1 + 1, -delta)
        self._add_difference(r2 + 2, c2 + 2, delta)

    def _corner_sum(self, rows: int, cols: int) -> int:
        plain = by_row = by_col = by_both = 0
        i = rows
        while i > 0:
            j = cols
            while j > 0:
                node = self._tree[i][j]
                plain += node[0]
                by_row += node[1]
                by_col += node[2]
                by_both += node[3]
                j -= j & -j
            i -= i & -i
        # D[i][j] reaches (rows + 1 - i) * (cols + 1 - j) cells of the corner.
        added = (
            (rows + 1) * (cols + 1) * plain
            - (cols + 1) * by_row
            - (rows + 1) * by_col
            + by_both
        )
        return self._start[rows][cols] + added

    def get(self, r1: int, c1: int, r2: int, c2: int) -> int:
        """Return the sum of rows r1 to r2 and columns c1 to c2, inclusive.

        Raise ValueError if the corners are reversed or outside the matrix.
        """
        _check_rectangle(self._row_count, self._col_count, r1, c1, r2, c2)
        return (
            self._corner_sum(r2 + 1, c2 + 1)
            - self._corner_sum(r1, c2 + 1)
            - self._corner_sum(r2 + 1, c1)
            + self._corner_sum(r1, c1)
        )


class _AssignRow:
    """One row as a segment tree with lazy assignment."""

    def __init__(self, values: List[int]) -> None:
        self._size = 1
        while self._size < len(values):
            self._size *= 2
        padding = [0] * (self._size - len(values))
        self._total = [0] * self._size + values + padding
        for node in range(self._size - 1, 0, -1):
            self._total[node] = self._total[2 * node] + self._total[2 * node + 1]
        # None means "nothing waiting", because 0 is a legal value to assign.
        self._pending: List = [None] * (2 * self._size)

    def _fill(self, node: int, width: int, value: int) -> None:
        self._total[node] = value * width
        self._pending[node] = value

    def _push_down(self, node: int, width: int) -> None:
        value = self._pending[node]
        if value is not None:
            self._fill(2 * node, width // 2, value)
            self._fill(2 * node + 1, width // 2, value)
            self._pending[node] = None

    def assign(self, left: int, right: int, value: int) -> None:
        self._assign(1, 0, self._size, left, right + 1, value)

    def _assign(
        self, node: int, low: int, width: int, left: int, end: int, value: int
    ) -> None:
        # The node covers [low, low + width) and the target is [left, end).
        # The recursion is only log2(size) calls deep.
        if end <= low or low + width <= left:
            return
        if left <= low and low + width <= end:
            self._fill(node, width, value)
            return
        self._push_down(node, width)
        half = width // 2
        self._assign(2 * node, low, half, left, end, value)
        self._assign(2 * node + 1, low + half, half, left, end, value)
        self._total[node] = self._total[2 * node] + self._total[2 * node + 1]

    def total(self, left: int, right: int) -> int:
        return self._sum(1, 0, self._size, left, right + 1)

    def _sum(self, node: int, low: int, width: int, left: int, end: int) -> int:
        if end <= low or low + width <= left:
            return 0
        if left <= low and low + width <= end:
            return self._total[node]
        self._push_down(node, width)
        half = width // 2
        return self._sum(2 * node, low, half, left, end) + self._sum(
            2 * node + 1, low + half, half, left, end
        )


class RectangleSetSums:
    """An integer matrix with rectangle replacements and rectangle sums.

    The constructor raises ValueError for the same matrices as RectangleSums.
    """

    def __init__(self, matrix: Sequence[Sequence[int]]) -> None:
        cells = _copy_matrix(matrix)
        self._row_count = len(cells)
        self._col_count = len(cells[0])
        self._rows = [_AssignRow(row) for row in cells]

    def set(self, r1: int, c1: int, r2: int, c2: int, value: int) -> None:
        """Replace every cell in rows r1 to r2 and columns c1 to c2 by value.

        Both ends are inclusive. Raise ValueError if the corners are reversed
        or outside the matrix, or if the value is not an integer.
        """
        _check_rectangle(self._row_count, self._col_count, r1, c1, r2, c2)
        _check_integer(value, "the value")
        for r in range(r1, r2 + 1):
            self._rows[r].assign(c1, c2, value)

    def get(self, r1: int, c1: int, r2: int, c2: int) -> int:
        """Return the sum of rows r1 to r2 and columns c1 to c2, inclusive.

        Raise ValueError if the corners are reversed or outside the matrix.
        """
        _check_rectangle(self._row_count, self._col_count, r1, c1, r2, c2)
        return sum(self._rows[r].total(c1, c2) for r in range(r1, r2 + 1))


if __name__ == "__main__":
    output = run_text(sys.stdin.read())
    if output:
        print(output)
