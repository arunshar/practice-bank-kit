# Review answers: closest approach

The candidate has three planted bugs. Each input below fails because of its own bug alone. Fixing that bug repairs the result, and fixing the other two bugs does not.

## Bug 1: The turns of the second track are ignored

**Location:** The candidate builds `times` from `track_a` only.

**Why it is wrong:** The relative motion is linear only between neighboring breakpoints of both tracks. When drone B turns inside an interval, the candidate draws a straight line through the turn.

```text
track_a   = [(0, 0, 0), (10, 0, 0)]
track_b   = [(0, -4, 1), (5, 0, 1), (10, 0, 9)]
expected  = (5, 1)
candidate = (1, 81/5)
```

**Fix:** Add the sample times of `track_b` that lie inside the shared span.

## Bug 2: The minimum may fall after the end of the interval

**Location:** The line that computes `u` applies a lower limit of 0 and no upper limit of 1.

**Why it is wrong:** The lowest point of the quadratic can lie past the end of the interval. The candidate then reports a meeting that never happened.

```text
track_a   = [(0, 0, 0), (4, 0, 0)]
track_b   = [(0, 0, 10), (4, 0, 6)]
expected  = (4, 36)
candidate = (10, 0)
```

The candidate reports time 10, and both logs end at time 4.

**Fix:** Use `u = min(Fraction(1), max(Fraction(0), ...))`.

## Bug 3: One shared instant is treated as no overlap

**Location:** The early return uses `start >= end`.

**Why it is wrong:** The tracks include their end samples, so `start == end` means that they share exactly one instant. The statement also allows a track with one sample.

```text
track_a   = [(0, 0, 0), (5, 5, 0)]
track_b   = [(5, 5, 3), (9, 9, 9)]
expected  = (5, 9)
candidate = None
```

**Fix:** Return `None` only when `start > end`.

## Choices that look odd and are correct

- The candidate skips an interval when the relative speed is zero. The distance is constant there, and the start of the interval was already compared.
- The comparison `d2 < best` is strict. This keeps the earliest time when two times tie.
- The binary search in `_position` costs an extra logarithmic factor. It is slower than a moving pointer, and its results are correct.
