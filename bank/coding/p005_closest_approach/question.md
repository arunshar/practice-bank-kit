# Closest approach of two courier drones

Author: Arun Sharma

Two courier drones fly at the same height over a city. Each drone logs its position at irregular times. A safety officer wants to know when the two drones were closest to each other, and how close they were.

## Task

Write this function.

```python
def closest_approach(track_a, track_b):
    ...
```

**Input:** Each track is a non-empty list of `(t, x, y)` tuples of integers. The times in one track are strictly increasing. Between two neighboring samples a drone moves in a straight line at constant speed. A drone has no position before its first sample or after its last sample. A track with one sample exists only at that single instant.

**Output:** Return a pair `(time, squared_distance)` of `fractions.Fraction` values. The pair describes the smallest distance over all real times at which both drones have a position. If several times give the same smallest distance, return the earliest one. If no time is shared by both tracks, return `None`.

The answer is the squared distance, because the squared distance is always a rational number for integer input. This choice makes the result exact, so no tolerance is needed.

## Constraints

- Each track has between 1 and 20,000 samples.
- Times are integers from 0 to 1,000,000,000.
- Coordinates are integers from -1,000,000 to 1,000,000.
- The two tracks may use completely different sample times.

## Examples

**Example 1:** The drones pass each other between samples.

```text
track_a = [(0, 0, 0), (10, 10, 0)]
track_b = [(0, 10, 3), (10, 0, 3)]
result  = (5, 9)
```

At time 5 both drones have x = 5, and they are 3 units apart in y.

**Example 2:** Only one drone turns.

```text
track_a = [(0, 0, 0), (10, 0, 0)]
track_b = [(0, 0, 10), (5, 0, 1), (10, 0, 10)]
result  = (5, 1)
```

**Example 3:** The drones fly side by side, so every shared time ties. The earliest shared time is 2.

```text
track_a = [(0, 0, 0), (8, 8, 0)]
track_b = [(2, 2, 5), (6, 6, 5)]
result  = (2, 25)
```

**Example 4:** The tracks share no time.

```text
track_a = [(0, 0, 0), (3, 1, 1)]
track_b = [(4, 0, 0), (9, 1, 1)]
result  = None
```

## Follow-ups

1. How would you return every time interval during which the drones were closer than a given distance?
2. How would you change the solution if the inputs were floating-point numbers?
3. How would you find the closest pair among 5,000 drones without checking every pair in full?
4. What changes if the logged positions carry a known error of up to `e` units?
