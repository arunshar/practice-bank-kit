# u102: Minimum time to complete a number of trips

**Metadata:** kind coding, topic binary search on index and on answer, roles not tagged, level not given, round not given, reported month not shown, mentions 1.

## Problem

The source is a reported Uber interview (month not shown). Only the title of this question was available, in a side list of other Uber problems. No report of the round or of the question itself was shown. The statement below is the standard form of the problem with this title, written in my own words. It is not confirmed as the version that Uber asks.

You have a fleet of buses. The list `time` holds one positive integer per bus, which is the number of time units that bus needs for one trip. All buses start at time 0. Each bus makes its trips one after another with no pause, and the buses run independently of each other. A trip counts once it is finished.

Given a positive integer `total_trips`, return the smallest integer time by which the whole fleet has finished at least `total_trips` trips.

## Examples

No example comes from the source. The first two are the usual examples of the standard form. The third is mine.

| `time` | `total_trips` | Answer | Why |
|---|---|---|---|
| `[1, 2, 3]` | 5 | 3 | By time 3 the buses have finished 3, 1 and 1 trips. |
| `[2]` | 1 | 2 | The only bus finishes its first trip at time 2. |
| `[5, 10, 10]` | 9 | 25 | By time 25 the buses have finished 5, 2 and 2 trips. |

## Constraints

These limits are the usual ones for the standard form. The source did not show any.

- `1 <= len(time) <= 10^5`
- `1 <= time[i] <= 10^7`
- `1 <= total_trips <= 10^7`

## Variants

The source showed no variant.

## Follow-ups

The source showed no follow-up. I added these three for practice.

1. Bus `i` cannot start before time `ready[i]`. Return the smallest time again. Example of mine: `time = [2, 3]`, `ready = [0, 4]`, `total_trips = 4` gives 7.
2. Every bus must rest `rest` time units between two of its trips. Return the smallest time again. Example of mine: `time = [2, 3]`, `rest = 1`, `total_trips = 4` gives 7.
3. Can you give a running time that depends only on the number of buses? Discuss it without code.

## Assumptions

- **Finishing on the boundary:** A trip that finishes exactly at time `T` counts as finished by time `T`.
- **Shared finishes:** Several buses may finish at the same moment, and every one of those trips counts.
- **Unfinished trips:** A trip that is still running at time `T` does not count.
- **Time values:** All durations, ready times, rest times and answers are integers.
- **Invalid input:** An empty fleet, a duration below 1, `total_trips` below 1, a negative ready or rest time and a non-integer value raise `ValueError`. A boolean is not accepted as an integer.
- **Upper limits:** The code does not enforce the upper limits, because Python integers do not overflow.
- **Ready times:** `ready` has one non-negative entry per bus.
- **Rest:** A bus needs no rest before its first trip. Its last counted trip does not need a rest after it.
