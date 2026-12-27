# a037: Meeting rooms and the largest number of concurrent intervals

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** SDE II in the full report, not stated elsewhere | **Round:** virtual onsite round 1 with the hiring manager (45 minutes is listed for the process version) | **Reported:** Aug 2026 and Sep 2026 | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026 and Sep 2026). The base problem comes from a full report of Sep 2026. The process version comes from a short listing summary. The first and third meeting-room versions were available only as a title in a trend guide.

## Problem

You receive a list of n meetings. Each meeting is a pair `(start, end)`, and it needs one room from `start` up to, but not including, `end`. A room holds one meeting at a time. When a meeting ends at time t, another meeting that starts at t can use the same room.

Return the smallest number of rooms that can hold all of the meetings.

```python
def min_meeting_rooms(intervals) -> int: ...
```

The report also gives a text format. The first line holds n, and each of the next n lines holds one start and one end. Write `rooms_from_text(text)` for that format.

## Examples

The first example comes from the source. The others were written for this bank.

| Meetings | Rooms | Reason |
|---|---|---|
| (0, 30), (5, 10), (15, 20) | 2 | The long meeting overlaps each short one, and the short ones do not overlap. |
| (1, 5), (5, 9) | 1 | The first meeting frees the room at time 5. |
| (0, 3), (1, 3), (2, 3), (8, 9) | 3 | Three meetings run together at time 2. |
| no meetings | 0 | No room is needed. |

The source example as text is `3`, `0 30`, `5 10`, `15 20`, with one item per line. The output is `2`.

## Constraints

These limits come from the source.

- $0 \le n \le 100{,}000$
- $0 \le start < end \le 10^9$

The meetings may come in any order.

## Variants

1. **Concurrent processes (listing summary):** Each interval is the time during which a process runs. Return the largest number of processes that run at one time. The summary shows the intervals [1,3], [2,5] and [3,6] but no expected output. It warns that shared end and start times are the main edge case. Write `max_concurrent_processes(intervals, *, closed)`. For these intervals, this bank's answers are 3 when `closed` is true and 2 when it is false.
2. **One person (title only):** Decide whether one person can attend every meeting. This bank uses the usual public form of the first version. Write `can_attend_all(intervals)`. For the source example, the answer is `False`.
3. **Numbered rooms (title only):** You have `num_rooms` rooms, numbered from 0. Each meeting takes the free room with the lowest number. If every room is taken, the meeting waits for a room and keeps its length. Among waiting meetings, the one with the earliest original start goes first. Return the room that held the most meetings, and return the lowest number on a tie. This bank uses the usual public form of the third version. Write `busiest_room(num_rooms, meetings)`. For 2 rooms and (0, 10), (1, 5), (2, 7), (3, 4), the answer is 0.

## Follow-ups

The first follow-up is reported. The others were added for this bank.

1. Could your method return zero? The hiring manager asked this after the candidate explained a method and forgot to say what it returns.
2. Return a room for each meeting too. Write `assign_rooms(intervals)`. For the source example, the answer is [0, 1, 1].
3. Return the earliest time at which the most meetings are running. Write `first_busiest_time(intervals)`. For the source example, the answer is 5.
4. New meetings are booked one by one. How would you update the room count after each booking?
5. The list does not fit in memory. What changes?

## Assumptions

- **Touching meetings:** A meeting that ends at t and one that starts at t do not overlap. The source states this for meetings.
- **Touching processes:** The source does not state the rule, so the caller must pass `closed`. When it is true, a process still runs at its end time. When it is false, the meeting rule applies.
- **Zero length:** The source requires start < end, so `start == end` raises `ValueError`. The one exception is `closed=True`, where the process runs at that single time and counts once.
- **Bad intervals:** An entry that is not a pair of integers raises `ValueError`, and so does a start after its end. `True` and `1.0` are not accepted as integers.
- **Range of times:** The list functions accept any integers, including values outside the source limits. The text format accepts only tokens made of the digits 0 to 9.
- **Bad text:** Empty text raises `ValueError`, and so does a count that does not match n. The text `0` gives 0.
- **No meetings:** The room count is 0, one person can attend, the list of rooms is empty, and the busiest time is `None`.
- **Number of rooms:** `num_rooms` must be an integer of at least 1. With no meetings, every room ties at zero, so `busiest_room` returns 0.
- **Equal starts:** Meetings with the same start are handled in input order in `busiest_room` and `assign_rooms`. The usual public form avoids this case by making the starts distinct.
- **Order of events at one time:** In `busiest_room`, a room that frees up at time t can be used by a meeting that starts at t.
- **Room choice:** `assign_rooms` gives each meeting the lowest-numbered room that is free at its start, so the answer is unique.
