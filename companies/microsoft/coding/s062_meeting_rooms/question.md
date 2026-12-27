# s062: Fewest meeting rooms (Meeting Rooms II variant)

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer (Azure Compute) | **Level:** not stated | **Round:** onsite round 3 of 4 | **Reported:** Oct 2026, for an interview tagged July to September 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Oct 2026). Only a title was available. The report says that a variant of Meeting Rooms II was asked, and it does not say what the variant changed. The problem below is the standard public form. The limits, the examples, the variants and the follow-ups were written for this bank.

## Problem

You receive a list of n meetings. Each meeting is a pair `(start, end)`, and it needs one room from `start` up to, but not including, `end`. A room holds one meeting at a time. When a meeting ends at time t, another meeting that starts at t can use the same room.

Return the smallest number of rooms that can hold all of the meetings.

```python
def min_meeting_rooms(intervals) -> int: ...
```

## Examples

The source shows no example. The first row is the well-known public example, and the others were written for this bank.

| Meetings | Rooms | Reason |
|---|---|---|
| (0, 30), (5, 10), (15, 20) | 2 | The long meeting overlaps each short one, and the short ones do not overlap. |
| (1, 5), (5, 9) | 1 | The first meeting frees the room at time 5. |
| (0, 3), (1, 3), (2, 3), (8, 9) | 3 | Three meetings run together at time 2. |
| no meetings | 0 | No room is needed. |

## Constraints

The source gives no limits. This bank uses the following ones.

- $0 \le n \le 100{,}000$
- $0 \le start < end \le 10^9$
- The meetings may come in any order.

## Variants

The source does not describe its variant. These are changes that an interviewer could plausibly make, and none of them is confirmed.

1. **Inclusive ends:** A meeting also uses its end moment, so (1, 5) and (5, 9) need two rooms. Write `min_rooms_inclusive_ends(intervals)`. For (1, 3), (2, 5), (3, 6), the answer is 3, and the base rule gives 2.
2. **A break between meetings:** A room needs `gap` time units after each meeting before it can be used again. Write `min_rooms_with_gap(intervals, gap)`. For the first example, a gap of 5 gives 2 and a gap of 6 gives 3.
3. **A room for each meeting:** Return a room number for each meeting, in input order, and use the fewest rooms. Write `assign_rooms(intervals)`. For the first example, the answer is [0, 1, 1].
4. **One person:** Decide whether one person can attend every meeting. Write `can_attend_all(intervals)`. For the first example, the answer is `False`.
5. **A fixed number of rooms:** You have `num_rooms` rooms, numbered from 0. Each meeting takes the free room with the lowest number. If every room is taken, the meeting waits for a room and keeps its length. Among waiting meetings, the one with the earliest original start goes first. Return the room that held the most meetings, and return the lowest number on a tie. Write `busiest_room(num_rooms, meetings)`. For 2 rooms and (0, 10), (1, 5), (2, 7), (3, 4), the answer is 0.

## Follow-ups

The source shows no follow-up. These were added for this bank.

1. Return the earliest time at which the most meetings are running. Write `first_busiest_time(intervals)`. For the first example, the answer is 5.
2. New meetings are booked one by one. How would you update the room count after each booking?
3. The list does not fit in memory. What changes?
4. The meetings are virtual machine reservations, and each one needs some number of cores. How would you find the number of cores to provision?

## Assumptions

- **Unknown variant:** The base problem is the standard form, and the likely changes are listed as variants.
- **Touching meetings:** A meeting that ends at t and one that starts at t can share a room. Only `min_rooms_inclusive_ends` and a positive `gap` change this.
- **Exact gap:** A room whose meeting ends at t can take a meeting that starts at exactly t + `gap`. No break is needed before the first meeting or after the last one.
- **Bad gap:** `gap` must be an integer of at least 0, or the function raises `ValueError`. A gap of 0 is the base problem.
- **Zero length:** `start == end` raises `ValueError`. The one exception is `min_rooms_inclusive_ends`, where the meeting uses that single moment.
- **Bad intervals:** An entry that is not a pair of integers raises `ValueError`, and so does a start after its end. `True` and `1.0` are not accepted as integers.
- **Range of times:** The functions accept any integers, including negative ones and values above the limit.
- **No meetings:** The room count is 0, one person can attend, the list of rooms is empty, and the busiest time is `None`.
- **Number of rooms:** `num_rooms` must be an integer of at least 1. With no meetings, every room ties at zero, so `busiest_room` returns 0.
- **Equal starts:** Meetings with the same start are handled in input order in `busiest_room` and `assign_rooms`.
- **Order of events at one time:** In `busiest_room`, a room that frees up at time t can be used by a meeting that starts at t.
- **Room choice:** `assign_rooms` gives each meeting the lowest-numbered room that is free at its start, so the answer is unique.
- **Input:** No function changes its input.
