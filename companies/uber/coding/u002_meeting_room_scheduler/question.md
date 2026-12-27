# u002: Meeting room scheduler and minimum rooms

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer (one note mentions a PhD machine learning intern) | **Level:** not stated | **Round:** phone screen and onsite coding, 45 to 60 minutes | **Reported:** Aug 2026 and Oct 2026 (last asked 18 Oct 2026) | **Mentions:** 4 | **Difficulty:** medium

**Source:** reported Uber interviews (Aug 2026 and Oct 2026). The scheduler, the yes or no version, the room count and the room assignment all have full statements. The answers to the listed follow-ups were hidden, so only their titles were available. One Oct 2026 phone screen report says only that the problem was a simpler form of a known meeting scheduler design exercise, so its exact rules are unknown.

## Problem

Build a scheduler for a fixed list of meeting rooms. Each room has a string id, such as `"RoomOne"`. A meeting uses its room from `start` up to, but not including, `end`. So a meeting that ends at 8 and one that starts at 8 can use the same room.

Support these operations:

- **Create:** The constructor receives the list of room ids.
- **Book:** `book_meeting(start, end)` finds a room that has no overlapping booking, records the meeting there, and returns the room id. If every room is taken, it returns `"No available room"`.
- **Cancel:** `cancel_meeting(room_id, start)` removes the booking in that room that begins at `start`.

```python
class MeetingScheduler:
    def __init__(self, room_ids) -> None: ...
    def book_meeting(self, start: int, end: int) -> str: ...
    def cancel_meeting(self, room_id: str, start: int) -> bool: ...
```

The source names the methods `bookMeeting` and `cancelMeeting`. This bank uses Python names.

## Examples

The source gives no worked run of the scheduler, so I wrote this one. The rooms are `["RoomOne", "RoomTwo"]`.

| Call | Result | Reason |
|---|---|---|
| `book_meeting(0, 8)` | `"RoomOne"` | Both rooms are free, and the first one wins. |
| `book_meeting(8, 10)` | `"RoomOne"` | The first meeting has left the room at 8. |
| `book_meeting(7, 9)` | `"RoomTwo"` | It overlaps both bookings in the first room. |
| `book_meeting(8, 9)` | `"No available room"` | Both rooms are taken at 8. |
| `cancel_meeting("RoomOne", 8)` | `True` | The booking (8, 10) is removed. |
| `book_meeting(8, 9)` | `"RoomOne"` | The room is free again. |

These examples for the variants come from the source:

| Function | Meetings | Result |
|---|---|---|
| `can_attend_all` | (0, 30), (5, 10), (15, 20) | `False` |
| `can_attend_all` | (5, 8), (9, 15) | `True` |
| `min_meeting_rooms` | (0, 40), (5, 10), (15, 20) | 2 |
| `min_meeting_rooms` | (0, 30), (5, 10), (15, 20) | 2 |
| `min_meeting_rooms` | (4, 9) | 1 |
| `min_meeting_rooms` | (1, 5), (5, 8) | 1 |
| `assign_rooms` | (0, 30), (5, 10), (15, 20) | 2 rooms, with numbers 0, 1, 1 |

## Constraints

The source gives no limits for the scheduler. The limits for the variants differ by report:

- **Yes or no version and room count, question page:** 0 to 500 meetings, with $0 \le start < end \le 1{,}000{,}000$.
- **Room count, two reports:** $0 \le n \le 100{,}000$ and $0 \le start < end \le 10^9$.
- **Room assignment, one report:** $1 \le n \le 200{,}000$ and $0 \le start < end \le 10^9$.

The meetings may come in any order.

## Variants

In these versions, all meetings are known up front.

1. **One person:** Decide whether one person can attend every meeting. Write `can_attend_all(intervals) -> bool`. The phone screen often opens with this version. Empty input gives `True`.
2. **Fewest rooms:** Return the smallest number of rooms that can hold every meeting. Write `min_meeting_rooms(intervals) -> int`. Empty input gives 0. One onsite report says only that its problem was similar to the scheduler, so any extra rules there are not confirmed. The text format has n on the first line and then n lines of `start end`. Write `rooms_from_text(text)` for it.
3. **Room for each meeting:** Return the fewest rooms and also a room number for each meeting, in input order. Numbers start at 0, and the source accepts any assignment that uses the fewest rooms. Write `assign_rooms(intervals) -> (count, rooms)`. The text output has the count on the first line and the room numbers on the second line. For the source example, it is `2` and then `0 1 1`. Write `assignment_from_text(text)` for it. In the live round, the interviewer asked for the count first and added the assignment later.

## Follow-ups

All of these are reported. The source shows only their titles or one line each, so the function names in 1, 4, 5 and 6 are this bank's choice, except for `lastNScheduled`. The source warns that follow-up 2 has cost several candidates a lot of time. It also says that the PhD intern round grades clear reasoning on the follow-ups and does not always expect code for each one.

1. Return the last n scheduled meetings (`lastNScheduled(n)`). Write `last_n_scheduled(n)` on the scheduler.
2. Two clients try to book the same room at the same moment. What happens?
3. Return a concrete room for every meeting, and not only the count. This is variant 3.
4. A meeting may be interrupted and moved to another room. What changes? Write `busy_profile(intervals)`, which returns `(from, to, rooms in use)` for each stretch of time. For the source example it returns (0, 5, 1), (5, 10, 2), (10, 15, 1), (15, 20, 2), (20, 30, 1).
5. Meetings arrive as a stream in any order, so you cannot sort them first. Write `StreamingRooms` with `add(start, end)`, which returns the fewest rooms for all meetings so far.
6. Meetings with different start and end times must be merged. Write `merge_meetings(intervals)`, which returns the blocks of time that hold at least one meeting.
7. How do you handle a new meeting that overlaps existing ones?

## Assumptions

- **Touching meetings:** A meeting that ends at t does not overlap one that starts at t. The source states this.
- **Zero length:** The source requires start < end, so `start == end` raises `ValueError`. So does a start after its end.
- **Room choice:** The scheduler takes the first free room in the order given to the constructor. The source warns that this is an assumption to say aloud.
- **No free room:** `book_meeting` returns the string `"No available room"` and records nothing. The source also allows an error. The public constant `NO_ROOM` holds this string.
- **Fixed bookings:** The scheduler never moves an earlier booking to make space for a new one.
- **Cancel result:** `cancel_meeting` returns `True` if it removed a booking, and `False` if no booking begins exactly at `start` in that room. An unknown room raises `ValueError`. The source does not state a result.
- **Room ids:** They are different strings. A repeated id, or the id `"No available room"`, raises `ValueError`. An empty list of rooms is allowed, and then every booking fails.
- **Last n:** The order is the time of the booking call, newest first. Failed and cancelled bookings are left out. If there are fewer than n bookings, all of them are returned. Each item is `(room_id, start, end)`. The source does not define the order.
- **Types:** Times and n must be integers. `True` and `1.0` raise `ValueError`.
- **Range of times:** The scheduler and the list functions accept any integers. The text functions accept only the digits 0 to 9. `StreamingRooms` accepts only $0 \le start < end \le 10^9$, and the public constant `MAX_TIME` holds that limit.
- **Unique assignment:** `assign_rooms` handles meetings by start, with equal starts in input order, and gives each one the lowest free number. The source accepts other optimal answers too.
- **Empty assignment:** No meetings give `(0, [])`. The text form is then `0` and an empty second line.
- **Bad text:** Empty text raises `ValueError`, and so does a count that does not match n.
- **Profile:** Stretches with no meeting are left out. Two touching stretches with the same number of rooms are joined.
- **Merging:** Meetings that touch are merged, because no free time lies between them.
