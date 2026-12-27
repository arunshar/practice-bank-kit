# Could the van have stopped at the site?

A survey van reports its position, but the signal sometimes drops. After one trip, the site manager asks a simple question: during the silence, could the van have driven to a storage site, parked there for a while, and still reached the place where it was seen next?

You know the last fix before the silence, the first fix after it, and the top speed of the van. The ground is flat, and the van can drive in any direction.

## Task

Write these two functions:

```python
def longest_stay(fix_a, fix_b, vmax, site):
    ...

def classify_gap(fix_a, fix_b, vmax, site, min_stay):
    ...
```

- `fix_a` and `fix_b` are `(t, x, y)` tuples with `fix_a[0] < fix_b[0]`. Time is in seconds and position is in meters.
- `vmax` is the top speed in meters per second, and `vmax > 0`.
- `site` is `(cx, cy, r)`, a closed disk with `r >= 0`. A radius of 0 means a single point.
- `min_stay` is the parking time in seconds, and `min_stay >= 0`.

## Rules

- The van moves at any speed from 0 to `vmax`, and it can turn instantly.
- A stop means that the van stands still at one point of the disk. The edge of the disk belongs to the site.
- `longest_stay` returns `None` if the van cannot get from `fix_a` to `fix_b` in time, even on a straight line.
- Otherwise `longest_stay` returns the longest possible stop at the site, in seconds, as a float. If the van cannot reach the site and still arrive on time, the result is negative, and its size is the number of extra seconds that the van would need.
- `classify_gap` returns `"broken"` if `longest_stay` is `None`. It returns `"possible"` if the longest stay is at least `min_stay`, and `"ruled_out"` if it is not.
- Every comparison of times allows a tolerance of `1e-7` seconds in favor of the van.

## Constraints

- All inputs are integers or floats, and coordinates have an absolute value of at most 10^5.
- An answer from `longest_stay` is accepted if its error is at most `1e-6` seconds for `vmax >= 1`.

## Example 1

```text
fix_a = (0, 0, 0), fix_b = (100, 60, 0), vmax = 1
site  = (30, 40, 0)
```

The van drives 50 meters to the point and 50 meters back to the second position. This uses all 100 seconds, so `longest_stay` returns `0.0`. With `min_stay = 0` the class is `"possible"`, and with `min_stay = 1` it is `"ruled_out"`.

## Example 2

The site grows to `(30, 40, 10)`. The best parking point is now `(30, 30)`, and the drive is `2 * sqrt(30^2 + 30^2) = 84.8528` meters long. The function returns about `15.1472`.

## Example 3

```text
fix_a = (0, -30, 30), fix_b = (70, 30, 30), vmax = 1
site  = (0, 0, 10)
```

The straight line between the fixes is 60 meters long, so the van can explain the gap. The shortest path that touches the disk goes through `(0, 10)` and is `2 * sqrt(30^2 + 20^2) = 72.1110` meters long. The function returns about `-2.1110`, and the class is `"ruled_out"` for every `min_stay`.

## Example 4

With `fix_a = (0, 0, 0)`, `fix_b = (10, 11, 0)` and `vmax = 1`, the van would need 11 seconds and has only 10. `longest_stay` returns `None`, and the class is `"broken"`.

## Follow-ups

1. Which region of the plane could the van have visited at all, and what is its shape?
2. How would you test one gap against a million sites?
3. The van needs time to visit two sites in one gap. How does the test change?
4. The fixes have an error of up to `e` meters each. How do you keep the answer safe?
5. What changes on a road network?
