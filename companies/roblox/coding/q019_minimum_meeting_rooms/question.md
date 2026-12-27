# q019: Fewest meeting rooms

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE | level: untagged | round: untagged | reported month: untagged | mentions: 1 (a single report) | difficulty: medium

**Source:** a reported Roblox interview (month not stated). Only a one-sentence summary was available. It says that the problem is LeetCode 253. The details below follow the usual public form of that problem, and they are this bank's choices.

## Problem

You receive a list of meetings. Each meeting is a pair `(start, end)`, and it needs one room from `start` up to, but not including, `end`. A room holds one meeting at a time. When a meeting ends at time t, another meeting that starts at t can use the same room.

Return the smallest number of rooms that can hold all of the meetings.

```python
def min_meeting_rooms(intervals) -> int: ...
```

## Examples

The source shows no examples. All of these were written for this bank.

| Meetings | Rooms | Reason |
|---|---|---|
| (0, 30), (5, 10), (15, 20) | 2 | The long meeting overlaps each short one, and the short ones do not overlap. |
| (1, 5), (5, 9) | 1 | The first meeting frees the room at time 5. |
| (0, 3), (1, 3), (2, 3), (8, 9) | 3 | Three meetings run together at time 2. |
| no meetings | 0 | No room is needed. |

The text below calls the first row the main example.

## Constraints

The source states no limits. This bank uses the following ones.

- The number of meetings n satisfies $0 \le n \le 100{,}000$.
- Every meeting has integer times with `start < end`.
- The meetings may come in any order.

## Variants

The source lists no variants. These three are common relatives of the problem, and they were added for this bank.

1. **Concurrent processes:** Each interval is the time during which a process runs. Return the largest number of processes that run at one time. The caller says whether a process still runs at its end time. Write `max_concurrent_processes(intervals, *, closed)`. For [1,3], [2,5] and [3,6], the answer is 3 when `closed` is true and 2 when it is false.
2. **One person:** Decide whether one person can attend every meeting. Write `can_attend_all(intervals)`. For the main example, the answer is `False`.
3. **Numbered rooms:** You have `num_rooms` rooms, numbered from 0. Each meeting takes the free room with the lowest number. If every room is taken, the meeting waits for a room and keeps its length. Among waiting meetings, the one with the earliest original start goes first. Return the room that held the most meetings, and return the lowest number on a tie. Write `busiest_room(num_rooms, meetings)`. For 2 rooms and (0, 10), (1, 5), (2, 7), (3, 4), the answer is 0.

## Follow-ups

The source lists no follow-ups. These were added for this bank.

1. Could your method return zero?
2. Return a room for each meeting too. Write `assign_rooms(intervals)`. For the main example, the answer is [0, 1, 1].
3. Return the earliest time at which the most meetings are running. Write `first_busiest_time(intervals)`. For the main example, the answer is 5.
4. New meetings are booked one by one. How would you update the room count after each booking?
5. The list does not fit in memory. What changes?

## Assumptions

- **Touching meetings:** A meeting that ends at t and one that starts at t do not overlap. The summary does not state this, so confirm it with the interviewer.
- **Touching processes:** The caller must pass `closed`. When it is true, a process still runs at its end time. When it is false, the meeting rule applies.
- **Zero length:** A meeting with `start == end` raises `ValueError`. The one exception is `closed=True`, where the process runs at that single time and counts once.
- **Bad intervals:** An entry that is not a list or tuple of two integers raises `ValueError`, and so does a start after its end. `True` and `1.0` are not accepted as integers.
- **Range of times:** The functions accept any integers, including negative ones.
- **No meetings:** The room count is 0, one person can attend, the list of rooms is empty, and the busiest time is `None`.
- **Number of rooms:** `num_rooms` must be an integer of at least 1. With no meetings, every room ties at zero, so `busiest_room` returns 0.
- **Equal starts:** Meetings with the same start are handled in input order in `busiest_room` and `assign_rooms`.
- **Order of events at one time:** In `busiest_room`, a room that frees up at time t can be used by a meeting that starts at t.
- **Room choice:** `assign_rooms` gives each meeting the lowest-numbered room that is free at its start, so the answer is unique.
- **Input list:** The functions do not change the caller's list.
