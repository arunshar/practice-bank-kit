# h048: Maximum concurrent bookings

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** month not shown | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Airbnb interview (month not shown). Only the title was available. The statement below is the usual form of a problem with this title, and this bank wrote every example, limit, variant and follow-up.

## Problem

You receive a list of bookings. Each booking is a pair `(start, end)` of integers, such as day numbers. A booking is active from `start` up to, but not including, `end`. A guest who checks out on day 5 does not overlap a guest who checks in on day 5.

Return the largest number of bookings that are active at the same time. Return 0 when there are no bookings.

```python
def max_concurrent_bookings(bookings, *, closed=False) -> int: ...
```

Leave `closed` at its default for the base problem. Variant 1 uses it.

## Examples

All of these examples were written for this bank. The source shows none.

| Bookings | Answer | Reason |
|---|---|---|
| (1, 5), (2, 4), (4, 8) | 2 | The second guest leaves on day 4, when the third one arrives. |
| (1, 5), (5, 9) | 1 | The two bookings only touch on day 5. |
| (0, 3), (1, 3), (2, 3), (8, 9) | 3 | Three bookings are active on day 2. |
| no bookings | 0 | No booking is active. |

## Constraints

The source shows no limits. This bank uses the limits below.

- $0 \le n \le 100{,}000$
- $start < end$ in the base problem
- The times are integers of any size, and negative values are allowed.
- The input can be in any order.

## Variants

The source shows no variant. This one was added because the title leaves the rule open.

1. **The end counts as active:** A booking is still active at its `end`. Return the largest number of active bookings under this rule. This is `max_concurrent_bookings(bookings, closed=True)`. For (1, 5), (2, 4), (4, 8), the answer is 3.

## Follow-ups

The source shows no follow-up. These were added for this bank.

1. Return the earliest time at which the most bookings are active. Write `first_busiest_time(bookings)`. For (1, 5), (2, 4), (4, 8), the answer is 2.
2. A host has identical units and wants to know which unit each booking gets. Use as few units as you can. Write `assign_units(bookings)`. For (1, 5), (2, 4), (4, 8), the answer is [0, 1, 1].
3. Bookings arrive one at a time, in any order. Return the largest overlap so far after each one. Write a class `BookingCalendar` with `book(start, end) -> int`. The calls (10, 20), (50, 60), (10, 40), (5, 15) return 1, 1, 2, 3.
4. The bookings do not fit in memory. What changes?
5. The bookings are rows in a SQL table. How would you get the answer with a query?

## Assumptions

- **Touching bookings:** A booking that ends at t and one that starts at t do not overlap, because the checkout day is normally free for the next guest. With `closed=True` they do overlap.
- **Zero length:** `start == end` raises `ValueError`. The one exception is `closed=True`, where the booking is active at that single time and counts once.
- **Bad bookings:** An entry that is not a pair of integers raises `ValueError`, and so does a start after its end. `True` and `1.0` are not accepted as integers.
- **Scope:** All of the bookings count together. If the data covers several listings, the caller passes the bookings of one listing at a time.
- **Duplicates:** Two equal pairs are two separate bookings.
- **No bookings:** The largest count is 0, the busiest time is `None`, and the list of units is empty.
- **Unit choice:** `assign_units` handles bookings by start, with equal starts in input order. Each booking gets the lowest-numbered unit, counting from 0, that is free at its start.
- **Rejected calls:** When `book` raises `ValueError`, the calendar does not change.
- **Calendar rule:** `BookingCalendar` uses the base rule, so the end is not active.
