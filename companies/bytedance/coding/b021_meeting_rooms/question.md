# b021: Meeting rooms family: attend all, fewest rooms, busiest room

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE (AML team). **Level:** new graduate. **Round:** hiring manager round. **Reported month:** Oct 2026. **Mentions:** 2. **Difficulty:** untagged.

**Source:** a reported ByteDance interview (Oct 2026). The report gives only the names of parts one and two, which were asked in the same round, after about half an hour of resume questions. The source added their full rules and the limits for practice. A trend row for the fourth quarter of 2026 also names a part three, but it gives no rules. Part three below is the standard form of that problem. Parts one and two match the well-known practice problems Meeting Rooms and Meeting Rooms II. The source tags the family with arrays, intervals, sorting, heaps and greedy choices.

## Problem

You receive a list of meetings in any order. Each meeting is a pair `[start, end]`. The meeting uses its start moment, but it does not use its end moment. A second meeting can therefore begin exactly when the first one ends.

**Part one, attend all:** One person wants to go to every meeting. Return `true` if no two meetings overlap, and return `false` otherwise.

**Part two, fewest rooms:** Each room holds one meeting at a time. A meeting cannot be moved or split. Return the smallest number of rooms that can hold all the meetings.

**Part three, busiest room:** You now have a fixed number of rooms, `room_count`, numbered from 0. All start times differ. Place the meetings with these rules:

1. A meeting goes to the free room with the lowest number.
2. If every room is busy, the meeting waits for the room that becomes free first. If several rooms become free at that same moment, it takes the lowest number.
3. A delayed meeting keeps its original length.
4. Waiting meetings get rooms in the order of their original start times.

Return the number of the room that held the most meetings. If several rooms tie, return the lowest number.

## Examples

These examples for parts one and two come from the source:

| Meetings | Part one | Part two | Reason |
|---|---|---|---|
| `[[0,30],[5,10],[15,20]]` | `false` | `2` | The first meeting overlaps each of the other two, and those two do not overlap. |
| `[[7,10],[2,4]]` | `true` | `1` | The second meeting ends before the first one starts. |

I wrote these examples for parts one and two:

| Meetings | Part one | Part two | Reason |
|---|---|---|---|
| `[]` | `true` | `0` | There is nothing to attend and nothing to place. |
| `[[4,6],[1,4]]` | `true` | `1` | The meetings touch at 4, and touching is not an overlap. |
| `[[2,5],[2,5]]` | `false` | `2` | Two equal meetings overlap. |
| `[[0,4],[1,3],[3,5],[4,6]]` | `false` | `2` | Each room is used again at the moment it becomes free. |

I also wrote these examples for part three, because the source has none:

| `room_count` | Meetings | Output | Reason |
|---|---|---|---|
| `2` | `[[0,6],[1,3],[2,5],[4,7]]` | `0` | The third meeting runs in room 1 from 3 to 6. Both rooms then become free at 6, so the last meeting takes room 0. Each room holds two meetings, and the lower number wins. |
| `3` | `[[0,9],[1,2],[2,4],[3,5],[5,6]]` | `1` | Room 1 holds the meetings that start at 1, 2 and 5. Rooms 1 and 2 are both free at 5, and the lower number wins. |
| `2` | `[[0,10],[1,4],[2,9],[5,6],[12,13]]` | `0` | The third meeting keeps its length of 7, so it runs in room 1 from 4 to 11. The fourth meeting then goes to room 0 at 10. |

## Constraints

- There are 0 to 10,000 meetings.
- Every meeting has `0 <= start < end <= 1000000`.
- The source says that it added these limits for practice, so they are not confirmed for the real round.
- In the practice form, the input for parts one and two is one line that holds a JSON array of pairs.
- The source gives no limit for `room_count`.

## Variants

The source gives no variant beyond the three parts. I added these two:

1. **Room plan (my addition):** Return a room number for each meeting, in input order. Use the fewest rooms, and give each meeting the lowest free number at its start.
2. **Small time range (my addition):** All times are integers up to a known small limit $T$. Solve part two without a comparison sort.

## Follow-ups

The source shows no follow-up. I added these:

1. **Most meetings for one person:** If one person cannot attend everything, what is the largest number of whole meetings that the person can attend?
2. **Closed ends:** What changes if a meeting also uses its end moment?
3. **Meetings that arrive one at a time:** How would you answer parts one and two after each new booking?
4. **Less memory:** Can you reduce the extra space of parts one and two?
5. **Many rooms:** What happens in part three if `room_count` is far larger than the number of meetings?

## Assumptions

1. **Touching rule:** `[1,4]` and `[4,6]` do not overlap. In every part, a room that becomes free at time $t$ can take a meeting that starts at $t$.
2. **Zero-length rule:** A meeting with `start == end` raises `ValueError`, because the limits require `start < end`. A meeting with `start > end` also raises `ValueError`.
3. A negative start raises `ValueError`, and so does a meeting without exactly two values. The code does not enforce the upper limits of 10,000 and 1,000,000.
4. Times are integers. The functions receive a parsed list, so reading the JSON line is left to the caller.
5. An empty list gives `true` in part one, `0` in part two and room `0` in part three.
6. `room_count` must be at least 1. A smaller value raises `ValueError`, even when there are no meetings.
7. **Equal starts in part three:** The standard form promises different starts. If two starts are equal anyway, the meeting that comes first in the input gets its room first.
8. **Equal starts in the room plan:** The same input-order rule applies.
9. No function changes its input.
