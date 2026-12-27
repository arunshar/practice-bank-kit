# Depot visits from noisy pings

A delivery company wants a log of every visit that a truck makes to a depot. The truck sends its position from time to time, and each position has some error. A truck parked near the fence can appear to cross it many times in one hour. Your job is to turn the raw pings into a clean list of visits.

## Task

Write this function:

```python
def detect_visits(pings, center, r_in, r_out, enter_count, exit_count, max_gap):
    ...
```

- `pings` is a list of `(t, x, y)` tuples of integers, with `t` strictly increasing.
- `center` is `(cx, cy)`, the depot center, in integers.
- `r_in` and `r_out` are integer radii with `0 <= r_in <= r_out`.
- `enter_count` and `exit_count` are integers of at least 1.
- `max_gap` is a positive integer number of seconds.

## Rules

Let `d` be the distance from a ping to the center.

- **Zones:** The ping is INNER if `d <= r_in`. It is OUTER if `d > r_out`. Every other ping is BAND.
- **Opening a visit:** While no visit is open, INNER pings are counted. An OUTER ping sets the count back to zero, and a BAND ping leaves it unchanged. The visit opens when the count reaches `enter_count`. Its start is the time of the first INNER ping in that count.
- **Closing a visit:** While a visit is open, OUTER pings are counted. An INNER ping sets the count back to zero, and a BAND ping leaves it unchanged. The visit closes with status `"left"` when the count reaches `exit_count`.
- **End time:** The end of a visit is the time of the last ping before the first OUTER ping of the current count. If the current count is zero, the end is the time of the last ping seen.
- **Silence:** If two pings in a row are more than `max_gap` seconds apart, the signal was lost between them. An open visit closes with status `"lost"`, and its end follows the end time rule, applied just before the silence. Both counts go back to zero. The later ping is then handled as if it were the first ping of a new list.
- **End of input:** A visit that is still open after the last ping is reported with status `"open"`, and its end follows the end time rule.

Return a list of `(start, end, status)` tuples in time order.

## Constraints

- There are at most 200,000 pings.
- Every coordinate and radius has an absolute value of at most 10^9, and `0 <= t <= 10^12`.
- The answer must be exact, so a ping that sits exactly on a radius must land in the right zone.

## Example 1

```text
center = (0, 0), r_in = 10, r_out = 15
enter_count = 2, exit_count = 2, max_gap = 60

t    x    y   zone
0    30   0   OUTER
10    8   0   INNER
20   12   0   BAND
30    5   0   INNER
40   16   0   OUTER
50    9   0   INNER
60   20   0   OUTER
70   14   0   BAND
80   25   0   OUTER

result = [(10, 50, "left")]
```

The second INNER ping arrives at time 30, so the visit opens and its start is 10. The OUTER ping at time 40 is cancelled by the INNER ping at time 50. The OUTER pings at 60 and 80 close the visit. The last ping before time 60 is at time 50, so the end is 50.

## Example 2

The parameters are the same as in Example 1.

```text
t     x   y   zone
0     0   0   INNER
10    0   0   INNER
20   40   0   OUTER
100   0   0   INNER
110   0   0   INNER

result = [(0, 10, "lost"), (100, 110, "open")]
```

The pings at 20 and 100 are 80 seconds apart, which is more than 60. The first visit ends at 10 because the ping at 20 was already an OUTER ping.

## Follow-ups

1. How would you process an endless stream for a million trucks, and how much state does each truck need?
2. How would you handle pings that arrive late or out of order?
3. How would you choose the two radii and the two counts?
4. How would you watch 50,000 depots at the same time?
5. What changes if the fence is a polygon?
