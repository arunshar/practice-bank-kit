# Spatial block folds with a buffer

Author: Arun Sharma

A team predicts soil moisture from field sensors. Nearby sensors give similar readings. A random split puts neighbors on both sides of the split, so the test score looks better than it should. The team wants folds that keep whole blocks of land together, with an empty strip between training and test sensors.

## Task

Write this function.

```python
def spatial_block_folds(points, block_size, folds, buffer):
    ...
```

**Input:**

- `points` is a list of `(x, y)` integer pairs, in meters on a flat map. Two sensors may share one position.
- `block_size` is a positive integer.
- `folds` is an integer of at least 2.
- `buffer` is a non-negative integer.

**Rule 1, blocks:** The block of a point is `(floor(x / block_size), floor(y / block_size))`. The floor rounds toward negative infinity.

**Rule 2, fold assignment:** Sort the non-empty blocks by point count from largest to smallest. Break ties with the smaller `(column, row)` pair first. Take the blocks in this order, and give each one to the fold that holds the fewest points so far. Break ties with the smaller fold number.

**Rule 3, test and training sets:** The test set of fold `f` holds every point in the blocks of fold `f`. The training set of fold `f` holds every other point whose straight-line distance to every test point of fold `f` is strictly greater than `buffer`. A point at a distance of exactly `buffer` is dropped.

**Output:** Return a list with one `(train, test)` pair per fold, in fold order. Both parts are lists of point indices in increasing order. A training set may be empty.

**Error:** Raise `ValueError` if there are fewer non-empty blocks than folds.

## Constraints

- There are between 1 and 20,000 points.
- Coordinates are integers from -10,000,000 to 10,000,000.
- `2 <= folds <= 10`.
- `block_size` and `buffer` are at most 1,000,000.

## Examples

**Example 1:**

```text
points     = [(1, 1), (2, 8), (9, 5), (12, 5), (25, 5), (38, 5)]
block_size = 10, folds = 2, buffer = 4

result = [
    ([4, 5], [0, 1, 2]),
    ([0, 1], [3, 4, 5]),
]
```

Block `(0, 0)` holds three points and goes to fold 0. The other three blocks hold one point each and go to fold 1. Points 2 and 3 are 3 meters apart, so each one is dropped when the other is in the test set.

**Example 2:** Negative coordinates have their own blocks.

```text
points     = [(-5, 5), (5, 5), (25, 5)]
block_size = 10, folds = 2, buffer = 0

result = [
    ([1], [0, 2]),
    ([0, 2], [1]),
]
```

**Example 3:** A distance equal to the buffer is too close.

```text
points     = [(8, 0), (12, 0)]
block_size = 10, folds = 2, buffer = 4

result = [([], [0]), ([], [1])]
```

## Follow-ups

1. How would you choose the block size and the buffer?
2. What would you change if the coordinates were latitude and longitude?
3. How would you add time, so that training data never comes from the future?
4. The labels are rare. How would you keep some positive labels in every fold?
