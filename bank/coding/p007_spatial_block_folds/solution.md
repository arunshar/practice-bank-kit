# Solution: spatial block folds with a buffer

## Clarifying questions

- **How do negative coordinates round?** They round down. The point `(-5, 5)` is in block `(-1, 0)` when the block size is 10.
- **Is a point at exactly the buffer distance allowed in training?** No.
- **Which distance applies?** The statement uses straight-line distance between points. It does not use distance between blocks.
- **Does a dropped point disappear from the evaluation?** No. It is dropped from the training set of one fold, and it is still tested in its own fold.
- **Can a training set be empty?** Yes. The function returns it, and the caller should decide what to do.

## Brute force

Assign the folds first. For each fold, compare every remaining point with every test point. Each ordered pair of points in different folds is checked once, so the cost is O(n^2). With 20,000 points this is up to 400 million distance checks, which is slow in Python. The test file uses this method as the oracle for small inputs.

## Key idea

**Fold assignment:** Group the points by block with floor division. Sort the blocks and give each one to the fold with the smallest load. Placing large blocks first keeps the folds fairly even.

**Buffer:** Ask one question per point: which folds have a point within the buffer of this point? Point `i` belongs to the training set of fold `f` exactly when `f` is not its own fold and `f` is not in that set. One pass over the points then answers the question for all folds.

**Grid search:** Put the points in square cells whose width equals the buffer. If two points are within the buffer, their x values differ by at most one cell width. Their column numbers then differ by at most 1, and the same holds for rows. The search therefore needs only the 9 cells around a point.

Inside each cell the points are grouped by fold. The search skips a fold that is already blocked, and it stops at the first close point of a fold.

## Correctness argument

1. Every point is in exactly one block, and every block is in exactly one fold. Each point is therefore tested exactly once.
2. The grid search never misses a close pair. If `|x1 - x2| <= width`, then `floor(x1 / width)` and `floor(x2 / width)` differ by at most 1.
3. The set `blocked` holds the point's own fold and every fold with a test point at distance `buffer` or less. Rule 3 allows training for exactly the folds outside this set.
4. The loop visits points in index order, so all output lists are sorted.
5. The code compares squared integers, so the test at the exact boundary has no rounding error.

When the buffer is 0, only points at the same position are at distance 0. They share a block and a fold, so nothing extra is dropped.

## Complexity

Let `n` be the number of points, `b` the number of non-empty blocks, and `k` the number of folds.

- Grouping takes O(n) time, and sorting the blocks takes O(b log b) time.
- The assignment takes O(b * k) time.
- The grid search takes O(n * c) time, where `c` is the number of points in the 9 nearby cells.
- Building the output takes O(n * k) time.

The value of `c` is small when the buffer is small compared with the map. In the worst case all points lie in a few cells and the search is O(n^2). The early stop often helps, but it does not change this bound. In one run on a laptop, 20,000 points in two groups just beyond the buffer took about 14 seconds. Memory is O(n * k) for the output.

## Follow-up answers

**1. Choosing the sizes:** Start from the way the model will be used. If the model must predict fields that are 5 km from any sensor, then the split should create gaps of a similar size. A plot of how similarity falls with distance, called a variogram, shows the range of the correlation. A buffer near that range removes most of the direct leakage. A larger buffer also removes training data, so the score can become too pessimistic. Report how many training points each fold loses.

**2. Latitude and longitude:** One degree of longitude covers less ground near the poles, so square blocks in degrees are not square on the ground. Project the points to a suitable map projection for a small region. For a global data set, use an equal-area grid for blocks and great-circle distance for the buffer. The neighbor search must also handle the line at 180 degrees.

**3. Adding time:** Give each fold a test period as well as a test region. Training points must come from before the start of that period. Leave a time gap that is at least as long as the label window, so that a training label cannot use events from the test period. Then apply the space buffer to the points that remain.

**4. Rare labels:** Change the load of a block from its point count to a pair of counts for positive and total points. Assign blocks with the most positives first, each to the fold with the fewest positives. Break ties by total points. If a few blocks hold nearly all positives, no assignment can balance the folds. Report the positive count per fold, and pool the predictions before computing a rank-based score.

## Pitfalls

- `int(x / size)` rounds toward zero and joins the blocks on both sides of zero.
- Applying the buffer between blocks drops more points than the rule asks for.
- Searching half of the neighbor cells misses pairs unless both points are updated.
- Tuning model settings on the same folds that give the final score causes a second kind of leakage. Use nested folds for tuning.
- Fitting a scaler or an imputer on all points before the split also leaks test data.
