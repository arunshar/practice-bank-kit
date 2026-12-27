# l015: Earliest free slot for a new meeting

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged. **Round:** onsite coding, 60 minutes, run as an AI Coding round. **Difficulty:** medium. **Reported month:** Feb 2026. **Mentions:** 2 (the listing shows two related discussions and marks the frequency as low).

**Source:** a reported LinkedIn interview (Feb 2026). The full question page was available. It gives the task, the `Scheduler` interface, three examples and several follow-ups. Parts marked as written for this bank are not from the source.

## Problem

A calendar holds bookings. A new meeting may start no earlier than a given time and has a given length. Return the earliest start time at which it fits between the existing bookings.

Write the class `Scheduler`. It starts with no bookings.

- `add_booking(start, end)` records a booking.
- `find_earliest_slot(after, duration)` returns the earliest start, no earlier than `after`, of a free stretch of length `duration`. It books nothing.

A booking takes up the time from `start` up to, but not including, `end`. Times are whole numbers, for example minutes since midnight. The calendar has no last hour, so an answer exists for every valid call.

Also write the one-off form `earliest_start(meetings, not_before, duration)`. It was written for this bank. `meetings` is a list of `(start, end)` pairs in any order, and they may overlap each other. `not_before` plays the role of `after`.

## Examples

These three are from the source. The bookings are `(10, 20)` and `(30, 40)`.

| Call | Returns | Reason |
|---|---|---|
| `find_earliest_slot(5, 5)` | 5 | The meeting ends exactly when the first booking starts. |
| `find_earliest_slot(5, 15)` | 40 | No earlier stretch is long enough. |
| `find_earliest_slot(15, 5)` | 20 | A booking is still running at time 15. |

The next six were written for this bank, and they use `earliest_start`.

| # | `meetings` | `not_before` | `duration` | Returns | Reason |
|---|---|---|---|---|---|
| 1 | `[(60, 120), (150, 180)]` | 0 | 30 | 0 | The time before the first meeting is free. |
| 2 | `[(60, 120), (150, 180)]` | 70 | 30 | 120 | The new meeting fits exactly between 120 and 150. |
| 3 | `[(60, 120), (150, 180)]` | 70 | 31 | 180 | The gap of 30 is one minute too short. |
| 4 | `[(150, 180), (0, 100), (10, 20)]` | 15 | 40 | 100 | The list is unsorted, and one meeting lies inside another. |
| 5 | `[(60, 120)]` | 40 | 30 | 120 | Only 20 minutes are left before the meeting at 60. |
| 6 | `[]` | 25 | 10 | 25 | The calendar is empty. |

## Constraints

- The source gives no limits. This bank assumes up to about $10^5$ bookings, so checking every meeting again for every possible start is too slow.
- `duration` is at least 1.
- Each meeting has `start <= end`.
- The function must not change the input list.

## Variants

The first two are from the source. The others were added for this bank.

1. **Thread safety:** Several threads use one scheduler. Write `ThreadSafeScheduler` with `add_booking`, `find_earliest_slot` and `book_earliest_slot(after, duration)`. The last method finds the earliest start, books it and returns it. The source asks for thread safety, and this bank added the third method.
2. **AI-assisted version:** The statement is long, and you may use a coding assistant. The source says the assistant often misreads which interval ends are included.
3. **Latest end:** The new meeting must also finish by `latest_end`. Write `earliest_start_by(meetings, not_before, duration, latest_end)`, which returns `None` when no start works.
4. **Many questions on one calendar:** The meetings stay fixed, and a large number of `(not_before, duration)` questions arrive. Write the class `SlotFinder(meetings)` with the method `earliest_start(not_before, duration)`.
5. **A calendar with more operations:** Write the class `MeetingCalendar(meetings)` with these methods.
   - `earliest_start(not_before, duration)` answers the base question for the current calendar.
   - `add(start, end)` puts a meeting on the calendar, even if it overlaps others.
   - `book(not_before, duration)` finds the earliest start, puts the new meeting there and returns the start.
   - `reserve(start, duration)` books that exact start and returns `True`. It returns `False` and changes nothing if the time is not free.
   - `busy_blocks()` returns the busy time as a sorted list of `(start, end)` pairs, with overlapping and touching meetings joined.

   `ThreadSafeCalendar` has the same methods and is safe to share between threads.

## Follow-ups

The first three and the last are from the source. The others were added for this bank.

1. **Faster answers:** Your `add_booking` may already take $O(\log N)$ time while `find_earliest_slot` takes $O(N)$. How do you bring the second one down to $O(\log N)$?
2. **Both operations fast:** Make adding and finding both take $O(\log N)$. What do you give up against the simpler version? Write `LargeScheduler` with the same two methods as `Scheduler`.
3. **Concurrency:** Do reads or writes dominate? Which lock do you choose, and can one side starve the other? How do you stop a double booking?
4. **Several servers:** How does the answer change when many servers share one database?
5. **Several people or rooms:** How do you find a slot that suits every attendee? How do you find a slot when any one of $k$ rooms will do?
6. **Cancellation:** What must change so that a booking can be removed?
7. **Working hours:** How do you allow new meetings only between 9:00 and 17:00 on weekdays?
8. **Assistant use:** The interviewer watches who is in charge of the design. What would you give to the assistant, and what would you keep?

## Assumptions

- **Meaning of `after`:** The source does not say whether the start may equal `after`. Ask. This bank allows it, so the start is at or after `after`.
- **Touching meetings:** Intervals are half-open. A new meeting may start exactly when another ends, and it may end exactly when another starts.
- **Zero-length meetings:** A booking with `start == end` takes up no time, so it blocks nothing. A new meeting needs `duration >= 1`, and a smaller value raises `ValueError`.
- **Bad intervals:** A booking with `start > end` raises `ValueError` and changes nothing. In a list of meetings, this holds even when the answer does not depend on that meeting.
- **Types:** Times and durations are integers. Floats, strings and booleans raise `TypeError`. Negative times are valid, because the zero point of the clock is arbitrary.
- **Overlapping bookings:** `add_booking` accepts a booking that overlaps others and does not report a conflict. Only the meeting you are looking for must avoid overlaps.
- **Running meetings:** Meetings that end at or before `after` have no effect. A meeting that is running at `after` does block time.
- **No last hour:** The base problem has no end limit. The latest end variant adds one, and there the new meeting may end exactly at `latest_end`.
- **Answers only:** `find_earliest_slot` and `earliest_start` book nothing.
- **Threads:** Each single call on a thread-safe class is atomic. A separate question followed by a booking can lose the slot in between.
