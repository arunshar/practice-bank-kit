# u124: Finish time of round trips between two timetables

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: SWE | level: SDE2 | round: online assessment, 70 minutes | reported month: Jul 2025 (last asked 10 Jul 2025) | mentions: 1 | difficulty: easy | listed frequency: single report

**Source:** a reported Uber interview (Jul 2025). The source says that this problem comes from an older assessment platform, and that newer assessments use other problems. It adds that a similar problem shape appears in batching for Uber Eats and in fleet scheduling.

## Problem

Two places, A and B, each have a fixed list of departure times. You start at A at time 0 and you must complete `missions` round trips, one after another.

One mission works like this:

1. Wait at A for the next departure. Its time must be at least the current time.
2. Travel to B, which takes 100 time units.
3. Wait at B for the next departure. Its time must be at least your arrival time.
4. Travel back to A, which takes 100 time units.

Return the time at which you arrive at A after the last mission.

```python
def finish_time(a_times: list[int], b_times: list[int], missions: int) -> int | None: ...
```

## Examples

The first example comes from the source. The others are mine.

| `a_times` | `b_times` | `missions` | Answer |
|---|---|---|---|
| `[0, 99, 300, 500]` | `[101, 220, 440, 900]` | 2 | 540 |
| `[0, 99, 300, 500]` | `[101, 220, 440, 900]` | 3 | `None` |
| `[0, 200]` | `[100, 300]` | 2 | 400 |
| `[50]` | `[149]` | 1 | `None` |

- **First example:** Mission 1 leaves A at 0, reaches B at 100, leaves B at 101 and returns at 201. Mission 2 leaves A at 300, reaches B at 400, leaves B at 440 and returns at 540.
- **Second example:** No departure from A is left at time 540 or later.
- **Third example:** Every departure happens at the exact moment of arrival, and that is allowed.
- **Fourth example:** You reach B at 150, one unit after its only departure.

## Constraints

The source says only that both lists are sorted and hold integers. It gives no limits. For practice, take up to `10^5` departures in each list, and let `missions` be any positive integer.

## Variants

The source shows no variant. This one is mine, for practice.

1. **Other leg times and another start:** The way out takes `out_leg`, the way back takes `back_leg`, and the clock begins at `start`. Write `finish_time_with_legs(a_times, b_times, missions, out_leg, back_leg, start=0)`. With the first example's timetables, 2 missions, `out_leg = 50` and `back_leg = 20`, the answer is 460.

## Follow-ups

The source shows no follow-up from an interviewer. These are mine.

1. Many users ask about the same two timetables, each with a different start time and mission count. Write a class `TripPlanner(a_times, b_times)` with a method `finish(start, missions)`. With the first example's timetables, `finish(100, 1)` returns 540.
2. Could it ever help to skip a departure and take a later one?
3. The timetable repeats every day, and the number of missions can be `10^12`. What do you do? Discuss it without code.
4. You must be back at A by a deadline after all missions. What is the latest time at which you can leave A for the first time? Discuss it without code.

## Assumptions

- **Start:** The clock starts at 0. The source example leaves A at time 0.
- **Touching times:** A departure at exactly the current time can be used. The source states this rule.
- **A mission that gets stuck:** The source says that the mission cannot be completed when no departure is left. It does not say what to return, so I return `None`. Ask the interviewer, because -1 is a common choice too.
- **Equal times:** A list may contain the same time more than once. Every leg takes at least one time unit, so you can never use two departures with the same time from the same place.
- **Empty timetables:** An empty list is allowed, and then no mission can be completed.
- **Bad input:** A list that is not sorted in ascending order, a negative time, a leg below 1, `missions` below 1, a negative start, a boolean and a non-integer value raise `ValueError`.
