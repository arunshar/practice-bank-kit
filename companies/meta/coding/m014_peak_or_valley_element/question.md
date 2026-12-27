# m014: Find any peak, or any local minimum, in an array

**Metadata:** kind coding | topic binary search on index and on answer | difficulty medium | roles SWE, MLE, Infra Eng | level E5+ (named only as advice to practice the 2D form) | round phone screen and onsite coding | reported Jul 2026 and Aug 2026 | mentions 4

**Source:** a reported Meta interview (Jul 2026 and Aug 2026). The peak version is a short summary with notes and no examples. The local-minimum version has a full statement and one example, but it gave no hint and no test cases.

## Problem

You receive a non-empty list of integers in which no two adjacent values are equal. A peak is a position whose value is strictly larger than the value on each side. Treat the missing neighbor beyond either end as negative infinity, so the first and last positions can be peaks.

Write `find_peak(nums)`, which returns the index of a peak. If the list has several peaks, you may return any one of them.

## Examples

The source gives one example, and it belongs to the local-minimum variant: for `n = 5` and values `9 7 3 5 8`, the output is `2`. All the examples in this table are mine.

| `nums` | Accepted results | Reason |
|---|---|---|
| `[1, 6, 4]` | 1 | 6 is larger than 1 and 4. |
| `[2, 5, 9]` | 2 | The last position has no right neighbor. |
| `[9, 5, 2]` | 0 | The first position has no left neighbor. |
| `[1, 3, 2, 7, 4]` | 1 or 3 | Both 3 and 7 are peaks. |
| `[-8]` | 0 | A single value has no neighbors. |
| `[]` | `ValueError` | An empty list has no position to return. |

## Constraints

- The target running time is $O(\log n)$.
- Adjacent values are never equal. Values that are not adjacent may repeat.
- The local-minimum version states $1 \le n \le 2 \cdot 10^5$. I use the same limit for the peak version.
- The source lists this as a 40-minute question. It suggests that you practice until the 1D version takes less than 8 minutes, including the argument for why it is correct.

## Variants

The first three come from the source. The function names are mine.

1. **Local minimum:** Write `find_local_minimum(nums)`, which returns any index whose value is strictly smaller than the value on each side. Missing neighbors now count as positive infinity. The interviewer required an iterative solution without recursion, in $O(\log n)$ time. The reported program reads `n` on one line and the values on the next, and it prints the index. Write `solve_local_minimum(text)` for that format.
2. **2D peak:** Write `find_peak_grid(grid)`, which returns `(row, column)` for a cell that is strictly larger than its neighbors above, below, left and right. Cells outside the grid count as negative infinity. The source reports this form in onsite rounds and not in phone screens. My target is $O(R \log C)$ time for $R$ rows and $C$ columns.
3. **Adjacent values may be equal:** The source warns that a strict local minimum may then not exist. As a coding version of mine, write `find_strict_local_minimum(nums)`, which returns the smallest index that is a strict local minimum, or `None` when there is none.

My examples for the variants:

| Call | Accepted results |
|---|---|
| `find_local_minimum([4, 1, 3, 0, 2])` | 1 or 3 |
| `find_peak_grid([[1, 4], [3, 2]])` | `(0, 1)` or `(1, 0)` |
| `find_strict_local_minimum([2, 2, 1, 3])` | 2 |
| `find_strict_local_minimum([5, 5, 5])` | `None` |

## Follow-ups

These come from the source:

1. How few conditional checks can the local-minimum version use? The candidate discussed keeping a pointer to the previous element. As a coding form of mine, write `find_local_minimum_fewest_branches(nums)`, which has the same contract as `find_local_minimum`.
2. State the invariant of your loop, dry-run it at both ends, and test an answer in the middle too. Say how your code treats equal values. How do you know that the loop never looks at the same region forever?

These are mine:

3. What changes when the first and last positions do not count as answers?
4. Can the 2D version be solved faster than your first answer?

## Assumptions

- **Endpoints:** The first and last positions count, because missing neighbors are infinitely low for a peak and infinitely high for a local minimum.
- **Comparisons:** They are strict. An element equal to a neighbor is neither a peak nor a local minimum.
- **Adjacent ties:** The caller promises that there are none, except in `find_strict_local_minimum`. The other functions do not check this promise, because the check alone would read the whole input. Their result on a list with adjacent ties is not specified.
- **Several answers:** Any valid answer is accepted. Only `find_strict_local_minimum` must return the smallest index.
- **Empty input:** Every function raises `ValueError` for an empty list, an empty grid, or a grid whose rows are empty.
- **Grid shape:** Rows of different lengths raise `ValueError`. Diagonal cells are not neighbors.
- **Text format:** `solve_local_minimum` splits on any whitespace and returns the index as a string. It raises `ValueError` when a token is not a decimal integer in ASCII digits, or when the number of values differs from `n`.
- **Input:** No function changes its input.
