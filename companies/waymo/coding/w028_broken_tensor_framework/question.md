# w028: Debug a small matrix and tensor framework

**Metadata:** kind: coding | topic: ML coding from scratch | roles: MLE | level: not stated | round: onsite coding, 45 min | reported month: May 2026 | mentions: 1 | difficulty: medium

**Source:** a reported Waymo interview (May 2026). Only a short summary was available. It describes the parts of the framework and three kinds of planted bug, but it shows no code. The program and all the numbers below were written for this bank. To avoid spoiling the drill, the three reported kinds are listed only in `solution.md`.

**Round context:** The round lasts about 45 minutes and is live. The interviewer gives you the code. Finding and explaining the bugs counts as much as patching them.

## Problem

**What the source says:** You receive a small framework built on NumPy. It has a matrix class, a tensor class, conversion helpers and a path that acts partly like distributed code. Several bugs are planted in it. Read the code, reproduce each failure, and fix it.

**Practice program (written for this bank):** The code below is also in `broken_framework.py`, which adds an empty stub for variant 1 and the short helper of variant 2. It runs without errors on simple inputs, and its authors believe that it works.

```python
"""The framework as it is handed to you. It holds several planted bugs."""
from __future__ import annotations

import numpy as np

class Matrix:
    """A two-dimensional grid of numbers with at least one row and one column."""

    def __init__(self, rows):
        if not rows or not rows[0]:
            raise ValueError("a matrix needs at least one row and one column")
        if any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("all rows must have the same length")
        self._rows = rows
        self.shape = (len(rows), len(rows[0]))

    @classmethod
    def zeros(cls, height, width):
        return cls([[0.0] * width] * height)

    @classmethod
    def from_ndarray(cls, array):
        if array.ndim != 2 or array.dtype.kind not in "iuf":
            raise ValueError("expected a two-dimensional array of real numbers")
        return cls(array.astype(np.int32).tolist())

    def to_ndarray(self):
        whole = all(isinstance(v, (int, np.integer)) for row in self._rows for v in row)
        try:
            return np.array(self._rows, dtype=np.int64 if whole else np.float64)
        except OverflowError as exc:
            raise ValueError("a value does not fit in the array type") from exc

    def to_lists(self):
        return [list(row) for row in self._rows]

    def _check(self, position):
        i, j = position
        if not (0 <= i < self.shape[0] and 0 <= j < self.shape[1]):
            raise ValueError(f"position {position} is outside {self.shape}")
        return i, j

    def __getitem__(self, position):
        i, j = self._check(position)
        return self._rows[i][j]

    def __setitem__(self, position, value):
        i, j = self._check(position)
        self._rows[i][j] = value

class Tensor:
    """A two-axis block of numbers (rows, columns) stored in one NumPy array."""

    def __init__(self, values):
        self.values = np.array(values)
        if self.values.ndim != 2 or 0 in self.values.shape or self.values.dtype.kind not in "iuf":
            raise ValueError("expected a non-empty two-dimensional block of real numbers")

    @classmethod
    def from_matrix(cls, matrix):
        return cls(matrix.to_ndarray())

    def to_matrix(self):
        return Matrix.from_ndarray(self.values)

    def row_sums(self):
        return self.values.sum(axis=0)

    def center_rows(self):
        return Tensor(self.values - self.values.mean())

def split_rows(matrix, workers):
    height = matrix.shape[0]
    if not 1 <= workers <= height:
        raise ValueError("workers must be between 1 and the number of rows")
    rows = matrix.to_lists()
    size = height // workers
    return [Matrix(rows[w * size:(w + 1) * size]) for w in range(workers)]

def distributed_column_means(matrix, workers):
    partial = [block.to_ndarray().mean(axis=0) for block in split_rows(matrix, workers)]
    return np.mean(partial, axis=0)
```

**What each part should do:**

- `Matrix(rows)` holds its own cells. Later changes to the caller's lists do not affect it, and its changes do not affect the caller.
- `Matrix.zeros(height, width)` returns a matrix filled with 0.0.
- `matrix[i, j] = value` changes exactly one cell.
- `Matrix.from_ndarray(array)` keeps every value of the array.
- `to_ndarray()` returns int64 when every cell is a whole-number type, and float64 otherwise.
- `Tensor.from_matrix` and `to_matrix` keep every value that `to_ndarray` can hold.
- `tensor.row_sums()` returns one sum per row.
- `tensor.center_rows()` returns a new tensor in which each row has its own mean subtracted.
- `split_rows(matrix, workers)` gives each worker one block of consecutive rows. The blocks stay in order and cover every row. Their sizes differ by at most one, and larger blocks come first.
- `distributed_column_means(matrix, workers)` returns the mean of each column of the whole matrix. Each worker sees only its own block, and one final step combines the results.

**Your tasks:**

1. Find every bug. For each one, write a tiny example that fails before you edit any code.
2. Fix the code without changing the public names.
3. For each bug, state the root cause, the smallest patch, and the test that would have caught it.

To practice with the tests, copy `broken_framework.py` over `exercise.py` in this folder and repair that copy.

## Examples

The source gives no example with numbers. All of these were written for this bank. The table shows the correct results, and the code above does not produce all of them.

| Example | Call | Correct result |
|---|---|---|
| 1 | `m = Matrix.zeros(3, 2)`, then `m[0, 1] = 5` | rows `[[0, 5], [0, 0], [0, 0]]` |
| 2 | `rows = [[1, 2], [3, 4]]`, `m = Matrix(rows)`, then `rows[0][0] = 9` | `m` still holds `[[1, 2], [3, 4]]` |
| 3 | `Matrix.from_ndarray(np.array([[0.5, -1.75, 2.0]]))` | rows `[[0.5, -1.75, 2.0]]` |
| 4 | `Matrix.from_ndarray(np.array([[3000000000, -7]]))` | rows `[[3000000000, -7]]` |
| 5 | `Tensor([[1, 2, 3], [4, 5, 6]]).row_sums()` | `[6, 15]` |
| 6 | `Tensor([[1, 2, 3], [10, 20, 30]]).center_rows()` | `[[-1, 0, 1], [-10, 0, 10]]` |
| 7 | `split_rows` on rows `[1, 10], [2, 20], [3, 30], [4, 40], [10, 100]` with 2 workers | a block with the first three rows and a block with the last two |
| 8 | `distributed_column_means` on the same rows with 2 workers | `[4, 40]` |

**A smoke test that passes today:** The code above already gives the right answer on these square or evenly divided inputs.

- `Matrix.zeros(2, 2)` prints four zeros.
- `Matrix.from_ndarray(np.array([[1, 2], [3, 4]]))` keeps its four values.
- `Tensor([[1, 2], [2, 1]]).row_sums()` gives `[3, 3]`.
- `Tensor([[1, 3], [3, 1]]).center_rows()` gives `[[-1, 1], [1, -1]]`.
- Four rows split evenly between 2 workers, and the column means are right.

## Constraints

The source gives none beyond the round length. This bank uses the following rules.

- Every matrix and tensor has two axes, with at least one row and one column.
- Values are real numbers of an integer or floating type.
- `workers` is between 1 and the number of rows.
- NumPy is allowed, because the source describes a NumPy framework.

## Variants

The source reports no variants. Both of these were written for this bank.

1. **Checked type change:** Write `exact_cast(array, dtype)`. It returns a new array of the requested type when every value stays the same. It raises `ValueError` when any value would change.
2. **Scaled conversion:** A teammate added the helper below, for example to change centimeters into meters. `scaled_matrix(array, divisor)` should return a `Matrix` in which each cell is the array value divided by the divisor. Write a failing example, then fix it. It should raise `ValueError` for a divisor that is zero or not a finite real number.

```python
def scaled_matrix(array, divisor):
    return Matrix.from_ndarray(array // divisor)
```

| Call | Correct result |
|---|---|
| `scaled_matrix(np.array([[250, -7, 100]]), 100)` | rows `[[2.5, -0.07, 1.0]]` |
| `scaled_matrix(np.array([[4, 6]]), 2)` | rows `[[2.0, 3.0]]` (the unfixed helper already gives these values) |

## Follow-ups

The source reports no follow-ups. These were written for this bank.

1. In which order do you look for bugs when you have 45 minutes and code that you have never seen?
2. Which tests would you add so that this class of bug cannot return?
3. How would the column means work on real workers that exchange messages? Which results can they combine safely?
4. How would you extend the row operations to a tensor with more than two axes?
5. When should a constructor copy its input, and when should it share memory?
6. Explain each of your fixes in one sentence that gives the cause, the patch and the test.
7. Which parts of `Matrix` could use NumPy's own array constructors? What would you check first?

## Assumptions

- **Unknown code:** The source does not show the framework. It also gives no detail about the distributed path, so both functions at the end of the program were written for this bank.
- **Number of bugs:** The source says only that there are several. The program keeps the three reported kinds and adds related ones.
- **Empty shapes:** A matrix or tensor with no rows or no columns raises `ValueError`. So do ragged rows.
- **Positions:** A row or column index outside the matrix raises `ValueError`. A negative index never counts from the end.
- **Worker count:** A count below 1 or above the number of rows raises `ValueError`. A count equal to the number of rows gives one row to each worker.
- **Uneven split:** The first blocks take the extra rows, one each.
- **Value types:** Boolean, complex, text and object arrays raise `ValueError` in the conversion.
- **Type after a round trip:** The values survive, but the array type may change. An int32 array comes back as int64.
- **Mixed cells:** A matrix with both whole numbers and fractions becomes float64. A whole number above $2^{53}$ in such a matrix can round.
- **Values too large:** `to_ndarray` raises `ValueError` when a whole-number matrix does not fit in int64.
- **Special floats:** NaN and infinity pass through the conversion unchanged. In `exact_cast`, NaN counts as equal to NaN, and negative zero counts as equal to zero.
- **Rounding:** Column means and the centered values of whole numbers use float64. A tensor of a smaller floating type is centered in its own type. Tests on random values allow a small tolerance.
- **Scaled values:** `scaled_matrix` returns float64 cells, even when every quotient is a whole number. It converts to float64 before it divides, so a whole number above $2^{53}$ can round. A boolean divisor, or a whole number too large for a float, raises `ValueError`.
- **Overflow in row sums:** `row_sums` uses NumPy's own integer type, and a sum outside its range wraps. The bank does not treat this as a planted bug.
