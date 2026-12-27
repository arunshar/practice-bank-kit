# m018: Dinosaur speed from two sensor lines

**Metadata:** kind coding | topic binary search on index and on answer | difficulty medium | roles Production Engineer, Infra Eng, Perf Eng | level IC4 (named in one report) | round phone screen and onsite coding | reported Aug 2026 | mentions 3

**Source:** a reported Meta interview (Aug 2026). Two of the three mentions are short summaries of the task. The third is a title only: a candidate names a "dinosaur" coding problem in the first screen of an IC4 Production Engineer loop. That candidate dates the loop to late 2025. No mention gives a function signature.

## Problem

Two parallel sensor lines cross a trail, and the distance between them is known. Each line writes down the time whenever a dinosaur steps over it. The sensors record only times, so nothing in the data says which dinosaur made a crossing.

Match each crossing of the first line with the later crossing of the second line that the same dinosaur most likely made. A match is believable only when the travel time falls inside a window that you agree on with the interviewer. Then report the speed of each matched dinosaur, which is the distance divided by its travel time.

Write `dinosaur_speeds(line1, line2, distance, min_dt, max_dt)`:

- `line1` and `line2` hold the crossing times, sorted from earliest to latest.
- A pair `(a, b)` is allowed when `min_dt <= b - a <= max_dt`.
- Go through `line1` in time order. Each crossing takes the allowed crossing of `line2` with the smallest time gap that no earlier dinosaur took.
- Return a list of `(a, b, speed)` tuples in the order of `line1`. Leave out every crossing that has no partner.

## Examples

The first row comes from the source, but the source gives no window, so the window in that row is mine. All other rows are mine.

| `line1` | `line2` | `distance` | window | Result |
|---|---|---|---|---|
| `[1, 5, 10]` | `[2, 6, 12]` | 100 | 1 to 3 | `(1, 2, 100.0)`, `(5, 6, 100.0)`, `(10, 12, 50.0)` |
| `[0, 10]` | `[11, 12]` | 132 | 1 to 12 | `(0, 11, 12.0)`, `(10, 12, 66.0)` |
| `[0, 10]` | `[3, 14]` | 12 | 1 to 3 | `(0, 3, 4.0)` |
| `[5]` | `[1, 5, 7]` | 10 | 1 to 4 | `(5, 7, 5.0)` |
| `[1, 2]` | `[3]` | 10 | 1 to 5 | `(1, 3, 5.0)` |
| `[]` | `[3]` | 10 | 1 to 5 | no pairs |

In the third row, the second dinosaur needs 4 time units, which is over the limit of 3. In the fifth row, the earlier dinosaur chooses first.

## Constraints

- The source gives no size limits. I use up to $10^5$ crossings on each line as a working size.
- The source says that comparing every crossing with every other crossing is too slow for this question.
- The source lists 45 minutes for the round. It suggests that you practice until you can write the base version from memory in under 12 minutes.
- The source says that this question rarely appears outside Production Engineer loops. The usual second question in that phone screen asks for the most frequent words in a file, which is m076 in this bank.

## Variants

The source shows no separate variants. These two are mine, and both come from open points in its wording.

1. **Smallest gap first:** The source says to pair greedily by the smallest time difference, and that phrase has a second reading. Among all allowed pairs of unused crossings, take the pair with the smallest gap, and repeat until no allowed pair is left. Write `dinosaur_speeds_closest_first(line1, line2, distance, min_dt, max_dt)`. Return the tuples sorted by first time and then by second time. For `line1 = [1, 2]`, `line2 = [3]` and a window of 1 to 5, the only pair is `(2, 3)`.
2. **A short first line and a very long second line:** Write `dinosaur_speeds_few_starts(line1, line2, distance, min_dt, max_dt)`. It returns the same result as `dinosaur_speeds`, but it may read only a small part of `line2`. It trusts that `line2` is sorted and valid.

## Follow-ups

These three come from the source. The function names and exact contracts are mine.

1. Keep only the dinosaurs above a speed threshold. Write `pairs_faster_than(line1, line2, distance, min_dt, max_dt, threshold)`, where the threshold uses the same units as the result.
2. What happens when several dinosaurs are between the two lines at the same time?
3. Return only the pairs that move faster than N miles per hour. Write `pairs_faster_than_mph(line1, line2, distance_feet, min_dt, max_dt, mph)`, where times are in seconds and the returned speeds are in miles per hour.

These three are mine:

4. How would you run this on a live feed that never ends?
5. How would you choose the window?
6. What changes when dinosaurs can walk in both directions?

## Assumptions

- **Window limits:** The source asks only for a reasonable window. The caller passes `min_dt` and `max_dt`, and both limits are included.
- **Positive travel time:** `min_dt` must be greater than zero. Two crossings at the same instant are never a pair, so no speed divides by zero.
- **Competing crossings:** In the base function, the earlier crossing of `line1` chooses first. The source does not settle this, so confirm it with the interviewer.
- **One use each:** Each crossing belongs to at most one pair.
- **Repeated times:** Equal times on one line are separate crossings by different dinosaurs.
- **Order of input:** Both lists must already be sorted, and a list that goes backward raises `ValueError`. The one exception is `line2` in `dinosaur_speeds_few_starts`, which is trusted.
- **Valid numbers:** Every number must be a finite `int` or `float`, and `True` and `False` do not count. An integer too large to convert to a float is also invalid. Times may be negative because the clock's zero point is arbitrary. The distance must be greater than zero, `max_dt` must be at least `min_dt`, and a threshold must be zero or more. Anything else raises `ValueError`.
- **Threshold rule:** "Faster than" is strict, so a dinosaur at exactly the threshold is left out.
- **Order of steps:** The pairs are chosen first and filtered by speed afterward. A slow pair still uses up its crossings.
- **Fractional times:** The gap is the computed value of `b - a`. Whole numbers, such as milliseconds, avoid rounding surprises at the window limits.
- **Inputs:** The functions do not change the caller's lists.
