# b098: Search a 2D matrix with sorted rows and columns

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported month:** not shown | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (month not shown). Only the title of the question was available, and it names the second version of the 2D matrix search problem. The statement below is the standard form of that problem in my own words. The source shows no example, limit, variant or follow-up, so all of those here are mine.

## Problem

You receive a matrix `matrix` with `m` rows and `n` columns of integers. The matrix is ordered in two ways:

- Each row ascends from left to right.
- Each column ascends from top to bottom.

A row can start with a value that is smaller than the last value of the row above it. The rows joined together are therefore not one sorted list in general.

You also receive an integer `target`. Return `True` when some cell holds `target`, and return `False` otherwise.

Write `search_matrix(matrix, target) -> bool`.

## Examples

All of these examples are mine. The first two use this matrix, called `GRID`:

```
 1  3  6 10
 2  5  8 13
 4  9 11 15
```

| matrix | target | result | what it covers |
|---|---|---|---|
| `GRID` | `9` | `True` | the target is inside the matrix |
| `GRID` | `7` | `False` | the target is absent but within the value range |
| `GRID` | `0` | `False` | the target is below every value |
| `GRID` | `16` | `False` | the target is above every value |
| `[]` | `1` | `False` | no rows |
| `[[]]` | `1` | `False` | one row with no columns |
| `[[5]]` | `5` | `True` | one cell |
| `[[-3,-1,0]]` | `-1` | `True` | one row |
| `[[-3],[-1],[0]]` | `0` | `True` | one column |

## Constraints

- The source gives no limits on the size or on the values.
- I add a goal for practice. Reading all $mn$ cells is too slow, and the base solution should take $O(m + n)$ time and $O(1)$ extra space.
- The input must stay unchanged.

## Variants

All of these variants are mine, for extra practice.

1. **Return the position:** Write `find_position(matrix, target)`. It returns a 0-based `(row, col)`, or `None` when the target is absent. When the target repeats, return the topmost row that holds it, and the rightmost matching column in that row. For `[[1,2,2],[2,2,3],[2,4,5]]` and target `2` the result is `(0, 2)`.

2. **Count the matches:** Values may repeat. Write `count_target(matrix, target) -> int` in $O(m + n)$ time. For `[[1,2,2],[2,2,3],[2,4,5]]` and target `2` the result is `5`.

3. **First version of the problem:** Each row now also starts at or after the last value of the row above. Write `search_fully_sorted(matrix, target) -> bool` so that it reads only $O(\log(mn))$ cells. For `[[1,3,5],[7,9,11]]` the result is `True` for `7` and `False` for `6`.

4. **One side is much longer:** Suppose there are 10 rows and a million columns. Write `search_long_matrix(matrix, target) -> bool` that reads far fewer than $m + n$ cells on this shape. It must also work when the rows are the longer side. For `[[1,4,6,9,12,20,31],[2,5,7,10,14,22,40]]` the result is `True` for `14` and `False` for `13`.

5. **The k-th smallest value:** Write `kth_smallest(matrix, k) -> int`, where `k` starts at 1 and repeated values are counted separately. For `GRID` and `k = 5` the result is `5`. For `[[1,2,2],[2,2,3],[2,4,5]]` the result is `2` for `k = 6` and `3` for `k = 7`.

## Follow-ups

All of these follow-ups are mine.

1. Which cell does your search read first, and why? Would another starting cell also work?
2. Can any algorithm beat $O(m + n)$ on a square matrix?
3. How does a binary search in each row compare with your method? Write it as `search_matrix_by_rows(matrix, target)`, which returns the same answer as `search_matrix`.
4. What changes when values repeat?
5. What changes when the rows descend while the columns still ascend?
6. The matrix is too large for memory and is stored on disk row by row. How many pages does the search read?
7. The same matrix gets millions of queries. What would you do?
8. Which tests would you write?

## Assumptions

1. **Meaning of the title:** The title is read as the standard problem, where rows and columns are each sorted and nothing more is promised.
2. **Ties:** "Ascends" means that no value is smaller than the one before it. Equal neighbors are allowed, and a strictly ascending matrix is a special case.
3. **Touching rows:** In variant 3, a row may start with the same value that ended the row above.
4. **Empty input:** A matrix with no rows or no columns contains nothing. The searches return `False`, `find_position` returns `None`, and `count_target` returns `0`.
5. **Shape:** Every row must have the same length. A ragged matrix raises `ValueError`, and this check costs $O(m)$.
6. **Trusted order:** The functions do not check that the matrix is sorted, because that check reads all $mn$ cells. The result is undefined for unsorted input.
7. **Values:** The values are integers of any sign.
8. **Bad k:** `kth_smallest` raises `ValueError` when `k` is not an integer or is outside $1$ to $mn$. An empty matrix has no legal `k`, so it raises too. A boolean does not count as an integer here.
