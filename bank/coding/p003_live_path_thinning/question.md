# Live path thinning with a guaranteed error

A tag on a grazing animal records a position every few seconds. The radio link is expensive, so the tag should send only some of the pings. The base station fills the gaps by assuming a constant velocity between two pings that it received. The research team accepts a small error, but the limit must hold at every recorded time.

The tag has very little memory. It must decide while the pings arrive, and it cannot store the whole path.

## Task

Write this class and this function:

```python
class PathThinner:
    def __init__(self, eps): ...
    def push(self, t, x, y): ...   # returns a kept ping (t, x, y) or None
    def finish(self): ...          # returns a kept ping (t, x, y) or None

def thin_path(pings, eps):         # returns the list of kept pings
    ...
```

## Rules

- **Rebuilt position:** Let `a` and `b` be two kept pings with no kept ping between them. The rebuilt position at a time between them is on the straight line from `a` to `b`, at the point that a constant velocity gives.
- **Error limit:** A segment from `a` to `b` is good if, for every dropped ping between them, the rebuilt `x` differs from the true `x` by at most `eps`, and the same holds for `y`. An error of exactly `eps` is allowed.
- **Which pings to keep:** The first ping is always kept. For each new ping `p`, look at the segment from the last kept ping to `p`. If the segment is good, nothing is kept yet. If it is not good, keep the ping just before `p`, and `p` then becomes the first ping after a new last kept ping. The last ping of the path is always kept, exactly once.
- **`push`:** The method returns the ping that this call decided to keep, or `None`. The first call returns the first ping.
- **`finish`:** The method returns the last ping if it has not been returned before. If it has, or if there was no ping, the method returns `None`.

## Constraints

- All values are integers, `t` is strictly increasing, and `eps >= 0`.
- Values have an absolute value of at most 10^9.
- `PathThinner` may store only a constant number of pings and numbers.
- The decisions must be exact, so rounding must not change them.

## Example 1

```text
eps = 1
pings = (0, 0, 0) (1, 2, 1) (2, 4, 0) (3, 6, 0) (4, 6, 4) (5, 6, 8)
kept  = (0, 0, 0) (3, 6, 0) (5, 6, 8)
```

The segment from time 0 to time 3 rebuilds `(2, 0)` at time 1, and the true position is `(2, 1)`. The error is 1, so the segment is good. The segment from time 0 to time 4 is not good, because it rebuilds `y = 2` at time 2 and the true `y` is 0. The ping at time 3 is kept.

## Example 2

```text
pings = (0, 0, 0) (1, 5, 0) (10, 10, 0)
eps = 1  ->  all three pings are kept
eps = 4  ->  kept = (0, 0, 0) (10, 10, 0)
```

The three points lie on one line, but the animal was fast at first and slow later. The rebuilt `x` at time 1 is 1 and the true `x` is 5, so the error is 4.

## Example 3

```text
eps = 1
pings = (0, 0, 0) (1, 0, 0) (2, 3, 0) (3, 3, 0)
kept  = all four pings
```

The first and the last ping alone would also meet the limit, because they rebuild `x = 1` and `x = 2`. The rule still keeps all four, because the tag decides at the first segment that is not good.

## Follow-ups

1. How would you find the smallest possible set of kept pings if the whole path were stored?
2. How would you limit the straight-line distance between the true and the rebuilt position, in place of the error for each axis?
3. Why is the distance from a ping to the line between two kept pings a poor error measure here?
4. The tag can lose power at any moment. How do you limit the loss?
5. The recorded positions are noisy. What does the guarantee say about the true path?
