"""b044: multiply two sparse matrices.

Base problem: multiply (dense lists in, dense lists out, zeros skipped).
Variants: multiply_triplets, multiply_csr, sparse_dot.
Follow-ups: multiply_vector, count_multiplications. Helper: dense_to_csr.
JSON format of the practice page: solve.
"""

import json
import sys
from collections import defaultdict
from typing import Dict, List, NamedTuple, Sequence, Tuple

Matrix = Sequence[Sequence[int]]
Triplet = Tuple[int, int, int]  # (row, column, value)


class CsrMatrix(NamedTuple):
    """Compressed sparse row storage.

    Row i owns the positions row_starts[i] up to, but not including,
    row_starts[i + 1] of the two parallel lists columns and values.
    """

    row_count: int
    column_count: int
    row_starts: List[int]
    columns: List[int]
    values: List[int]


def _check_integer(value: object) -> None:
    """Raise ValueError unless value is an int. A bool is refused too."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"expected an integer, got {value!r}")


def _check_index(index: object, size: int) -> None:
    """Raise ValueError unless 0 <= index < size."""
    _check_integer(index)
    # A negative index would silently read from the end of a Python list.
    if not 0 <= index < size:
        raise ValueError(f"index {index} is outside 0..{size - 1}")


def _check_size(size: object) -> None:
    """Raise ValueError unless size is an integer that is not negative."""
    _check_integer(size)
    if size < 0:
        raise ValueError(f"a matrix size cannot be negative: {size}")


def _check_dense(matrix: Matrix) -> Tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a bad dense matrix."""
    if not isinstance(matrix, (list, tuple)) or not matrix:
        raise ValueError("a matrix needs at least one row")
    if not all(isinstance(row, (list, tuple)) for row in matrix):
        raise ValueError("every row must be a list")
    width = len(matrix[0])
    if width == 0:
        raise ValueError("a matrix needs at least one column")
    for row in matrix:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        for value in row:
            _check_integer(value)
    return len(matrix), width


def _check_inner_sizes(left_columns: int, right_rows: int) -> None:
    """Raise ValueError unless the product is defined."""
    if left_columns != right_rows:
        raise ValueError(f"inner sizes differ: {left_columns} and {right_rows}")


def multiply(a: Matrix, b: Matrix) -> List[List[int]]:
    """Return the dense product of a (m by k) and b (k by n).

    Let T be the number of pairs of nonzero entries a[i][t], b[t][j].
    Time O(mk + kn + mn + T). Extra space O(k + nonzeros of b).
    """
    row_count, inner = _check_dense(a)
    b_row_count, column_count = _check_dense(b)
    _check_inner_sizes(inner, b_row_count)

    # Read b once, and keep only the nonzero (column, value) pairs of each row.
    b_rows = [[(j, value) for j, value in enumerate(row) if value] for row in b]

    # Build a new list for each row. [[0] * n] * m would share one row.
    product = [[0] * column_count for _ in range(row_count)]
    for i, a_row in enumerate(a):
        product_row = product[i]
        for t, left in enumerate(a_row):
            if left == 0:
                continue
            # a[i][t] meets only row t of b.
            for j, right in b_rows[t]:
                product_row[j] += left * right
    return product


def _sum_duplicates(
    entries: Sequence[Triplet], row_count: int, column_count: int
) -> Dict[Tuple[int, int], int]:
    """Check the triplets and add up the values that share a cell."""
    cells: Dict[Tuple[int, int], int] = defaultdict(int)
    for entry in entries:
        if len(entry) != 3:
            raise ValueError(f"expected (row, column, value), got {entry!r}")
        row, column, value = entry
        _check_index(row, row_count)
        _check_index(column, column_count)
        _check_integer(value)
        cells[row, column] += value
    return cells


def multiply_triplets(
    a_entries: Sequence[Triplet],
    b_entries: Sequence[Triplet],
    shape: Tuple[int, int, int],
) -> List[Triplet]:
    """Variant 1: Return the nonzero cells of the product as sorted triplets.

    shape is (m, k, n). Entries may come in any order, and repeated cells are
    added. With T the number of nonzero products and r the number of cells
    that receive one, the expected time is
    O(entries of a + entries of b + T + r log r).
    """
    row_count, inner, column_count = shape
    for size in shape:
        _check_size(size)

    a_cells = _sum_duplicates(a_entries, row_count, inner)
    b_rows: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
    for (t, j), value in _sum_duplicates(b_entries, inner, column_count).items():
        if value:
            b_rows[t].append((j, value))

    product: Dict[Tuple[int, int], int] = defaultdict(int)
    for (i, t), left in a_cells.items():
        if left:
            # get() does not add an empty row to the defaultdict.
            for j, right in b_rows.get(t, ()):
                product[i, j] += left * right
    # Positive and negative products can cancel, so filter the zeros here.
    return sorted((i, j, value) for (i, j), value in product.items() if value)


def dense_to_csr(matrix: Matrix) -> CsrMatrix:
    """Return the compressed sparse row form of a dense matrix."""
    row_count, column_count = _check_dense(matrix)
    row_starts, columns, values = [0], [], []
    for row in matrix:
        for j, value in enumerate(row):
            if value:
                columns.append(j)
                values.append(value)
        row_starts.append(len(columns))
    return CsrMatrix(row_count, column_count, row_starts, columns, values)


def _check_csr(matrix: CsrMatrix) -> None:
    """Raise ValueError unless the five fields describe a valid matrix."""
    _check_size(matrix.row_count)
    _check_size(matrix.column_count)
    starts = matrix.row_starts
    if len(matrix.columns) != len(matrix.values):
        raise ValueError("columns and values must have the same length")
    if len(starts) != matrix.row_count + 1:
        raise ValueError("row_starts needs one more item than there are rows")
    for start in starts:
        _check_integer(start)
    if starts[0] != 0 or starts[-1] != len(matrix.columns):
        raise ValueError("row_starts must run from 0 to the number of entries")
    # Check all of the bounds before any of them is used as a list position.
    if any(starts[i] > starts[i + 1] for i in range(matrix.row_count)):
        raise ValueError("row_starts must not decrease")
    for i in range(matrix.row_count):
        previous = -1
        for position in range(starts[i], starts[i + 1]):
            column = matrix.columns[position]
            _check_index(column, matrix.column_count)
            _check_integer(matrix.values[position])
            if column <= previous:
                raise ValueError("columns must increase inside each row")
            previous = column


def multiply_csr(a: CsrMatrix, b: CsrMatrix) -> CsrMatrix:
    """Variant 2: Return the product in the same row format as the inputs.

    With T the number of products formed and r_i the number of touched cells
    in output row i, the expected time is
    O(m + k + entries of a + entries of b + T + sum of r_i log r_i).
    """
    _check_csr(a)
    _check_csr(b)
    _check_inner_sizes(a.column_count, b.row_count)

    row_starts, columns, values = [0], [], []
    for i in range(a.row_count):
        row: Dict[int, int] = defaultdict(int)  # Output row i: column to sum.
        for p in range(a.row_starts[i], a.row_starts[i + 1]):
            left, t = a.values[p], a.columns[p]
            if left == 0:
                continue  # A stored zero is legal, and it adds nothing.
            for q in range(b.row_starts[t], b.row_starts[t + 1]):
                row[b.columns[q]] += left * b.values[q]
        for j in sorted(row):
            if row[j]:  # Drop the cells that cancelled to zero.
                columns.append(j)
                values.append(row[j])
        row_starts.append(len(columns))
    return CsrMatrix(a.row_count, b.column_count, row_starts, columns, values)


def _check_sparse_vector(vector: Sequence[Tuple[int, int]]) -> None:
    """Raise ValueError unless the indices are valid and strictly increase."""
    previous = -1
    for entry in vector:
        if len(entry) != 2:
            raise ValueError(f"expected (index, value), got {entry!r}")
        index, value = entry
        _check_integer(index)
        _check_integer(value)
        # Starting from -1 makes this test refuse a negative first index too.
        if index <= previous:
            raise ValueError("indices must be nonnegative and increasing")
        previous = index


def sparse_dot(
    u: Sequence[Tuple[int, int]], v: Sequence[Tuple[int, int]]
) -> int:
    """Variant 3: Return the dot product of two sorted (index, value) lists.

    Time O(len(u) + len(v)). Extra space O(1).
    """
    _check_sparse_vector(u)
    _check_sparse_vector(v)
    total = i = j = 0
    while i < len(u) and j < len(v):
        if u[i][0] < v[j][0]:
            i += 1
        elif u[i][0] > v[j][0]:
            j += 1
        else:
            total += u[i][1] * v[j][1]
            i += 1
            j += 1
    return total


def multiply_vector(matrix: CsrMatrix, vector: Sequence[int]) -> List[int]:
    """Follow-up 1: Return the product of a sparse matrix and a dense vector.

    Time O(rows + columns + entries). The column term only checks the vector.
    """
    _check_csr(matrix)
    _check_inner_sizes(matrix.column_count, len(vector))
    for value in vector:
        _check_integer(value)
    result = []
    for i in range(matrix.row_count):
        total = 0
        for p in range(matrix.row_starts[i], matrix.row_starts[i + 1]):
            total += matrix.values[p] * vector[matrix.columns[p]]
        result.append(total)
    return result


def count_multiplications(a: Matrix, b: Matrix) -> int:
    """Follow-up 2: Return how many products multiply(a, b) forms.

    Time O(mk + kn). Extra space O(k).
    """
    _, inner = _check_dense(a)
    b_row_count, _ = _check_dense(b)
    _check_inner_sizes(inner, b_row_count)
    a_column_counts = [0] * inner
    for row in a:
        for t, value in enumerate(row):
            if value:
                a_column_counts[t] += 1
    # Each nonzero in column t of a meets each nonzero in row t of b.
    return sum(
        a_column_counts[t] * sum(1 for value in row if value)
        for t, row in enumerate(b)
    )


def solve(text: str) -> str:
    """Return the product as JSON text for a JSON object with keys A and B."""
    try:
        data = json.loads(text)  # Bad JSON raises a subclass of ValueError.
    except RecursionError as error:
        raise ValueError("the JSON lists are nested too deeply") from error
    if not isinstance(data, dict) or "A" not in data or "B" not in data:
        raise ValueError("expected a JSON object with the keys A and B")
    return json.dumps(multiply(data["A"], data["B"]), separators=(",", ":"))


if __name__ == "__main__":
    print(solve(sys.stdin.read()))
