# Solution: closest approach of two courier drones

## Clarifying questions

- **Are the end samples part of a track?** Yes. Two tracks that touch at one instant share that instant.
- **Can the closest time fall between samples?** Yes. The time is a real number, so checking only the logged times is wrong.
- **Which time wins a tie?** The earliest time wins, including when the distance is constant for a while.
- **Why is the distance squared?** The true distance may be irrational. The squared distance is rational, so it can be returned exactly.

## Brute force

The simplest idea samples the shared span at small steps and keeps the best sample. It can miss a brief close pass, and no fixed step is safe for every input.

A correct brute force compares every segment of the first track with every segment of the second track. It minimizes the distance on the time that each pair shares. This costs O(n * m) time, which is 400 million pairs at the largest size.

## Key idea

Look at drone B from the point of view of drone A. The relative position is `r(t) = B(t) - A(t)`. The closest approach is the time when `r(t)` is nearest to the origin.

Take the sample times of both tracks inside the shared span, together with the two ends of that span. Neither drone turns between two neighboring times in this merged list. The relative position therefore moves along a straight line from `r0` to `r1`.

Let `w = r1 - r0`, and let `u` run from 0 to 1 over the interval. The squared distance is a quadratic in `u`:

```text
f(u) = |r0 + u w|^2 = |w|^2 u^2 + 2 (r0 . w) u + |r0|^2
```

When `w` is not zero, the lowest point is at `u = -(r0 . w) / |w|^2`. Clamp this value to the range from 0 to 1. When `w` is zero, the distance is constant and `u = 0` is the earliest choice.

## Correctness argument

1. The merged times split the shared span into closed intervals that cover it completely.
2. On each interval `f` is a constant or a strictly convex quadratic. A strictly convex function on a closed interval has one minimum, and clamping the free minimum gives it.
3. The smallest value over all intervals is therefore the smallest value over the whole span.
4. The loop visits intervals in time order and replaces the best value only when the new value is strictly smaller. Inside one interval the minimum is either unique or taken at the start. The stored time is therefore the earliest time that attains the final minimum.
5. All operations use rational numbers, so comparisons are exact.

## Complexity

Let `n` and `m` be the track lengths. Sorting the merged times takes O((n + m) log(n + m)) time. The two moving pointers and the interval loop take O(n + m) steps. A direct merge of the two sorted lists would remove the logarithmic factor. The memory use is O(n + m).

Each step works on fractions whose size is bounded by the input size, so the arithmetic cost per step is bounded by a constant for these limits. The constant is much larger than the cost of floating-point arithmetic.

## Follow-up answers

**1. Intervals below a distance:** On each merged interval solve `f(u) = D^2`. The solution set is empty or one interval, because `f` is convex. Clip it to the range from 0 to 1, convert it to time, and join pieces that touch. The interval ends can be irrational, so store floats with a tolerance or store the quadratic itself.

**2. Floating-point input:** Keep the same method. Treat `|w|^2` below a small threshold as zero, because the division is unstable there. Compute time and distance from the clamped `u`. Exact ties lose their meaning, so the statement needs a tolerance for the earliest time.

**3. Many drones:** Split each track into pieces with a short time span, and store the bounding box of each piece in a spatial index over x, y and time. The gap between two boxes that overlap in time is a lower bound on the distance. Examine pairs of boxes in order of that bound, and stop when the bound exceeds the best exact distance found so far. The worst case still examines every pair, for example when all drones hover together.

**4. Bounded position error:** If each logged position is wrong by at most `e`, linear interpolation also keeps the error at or below `e`. This holds because the error at an inner time is a weighted average of the two end errors. The true minimum distance then differs from the computed one by at most `2e`. Raise an alert when the computed distance is at most the safety limit plus `2e`. This statement covers logging error only. It does not cover a drone that leaves the straight line between samples.

## Pitfalls

- Using the sample times of only one track hides turns of the other track.
- Forgetting to clamp `u` reports a meeting outside the interval.
- Treating `start == end` as no overlap loses a valid instant.
- Dividing by `|w|^2` fails when both drones have the same velocity.
- Using `<=` in the comparison returns the latest tie instead of the earliest one.
