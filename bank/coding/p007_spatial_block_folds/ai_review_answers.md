# Review answers: spatial block folds

The candidate has three planted bugs. Each input below fails because of its own bug alone. Fixing that bug repairs the result, and fixing the other two bugs does not.

## Bug 1: Blocks next to zero are joined

**Location:** `_block` uses `int(x / block_size)`.

**Why it is wrong:** `int` rounds toward zero, and the rule asks for a floor. Positions from -9 to 9 all land in block 0 when the block size is 10. The column and the row at zero become about twice as wide as the others.

```text
points     = [(-5, 5), (5, 5), (25, 5)]
block_size = 10, folds = 2, buffer = 0
expected   = [([1], [0, 2]), ([0, 2], [1])]
candidate  = [([2], [0, 1]), ([0, 1], [2])]
```

**Fix:** Use `x // block_size` and `y // block_size`.

## Bug 2: A distance equal to the buffer is accepted

**Location:** The distance test uses `<`.

**Why it is wrong:** The rule keeps a training point only when its distance is strictly greater than the buffer. A point at exactly the buffer distance must be dropped.

```text
points     = [(0, 8), (0, 12)]
block_size = 10, folds = 2, buffer = 4
expected   = [([], [0]), ([], [1])]
candidate  = [([1], [0]), ([0], [1])]
```

**Fix:** Use `<=` in the distance test.

## Bug 3: The search looks in only one direction along x

**Location:** The loop over `nx` visits `cx` and `cx + 1`, and it never visits `cx - 1`.

**Why it is wrong:** Looking in half of the directions is a valid shortcut when each close pair updates both of its points. This loop updates only point `i`. A point therefore never sees test points in the cell to its left.

```text
points     = [(9, 0), (11, 0)]
block_size = 10, folds = 2, buffer = 5
expected   = [([], [0]), ([], [1])]
candidate  = [([1], [0]), ([], [1])]
```

**Fix:** Visit `cx - 1`, `cx` and `cx + 1`.

## Property tests that catch these bugs

- For every fold, compute all distances between training and test points, and require that each one is greater than the buffer. This catches bugs 2 and 3.
- Move every point by a multiple of the block size. The groups of points that share a block must not change. This catches bug 1.

## Choices that look odd and are correct

- `width = max(buffer, 1)` prevents a division by zero when the buffer is 0. A buffer of 0 drops nothing extra, because two points at the same position always share a block.
- `near[i]` can contain the fold of point `i` itself. This is harmless, because the training list already excludes that fold.
- `min(range(folds), key=...)` returns the first fold among ties, so it follows the tie rule.
