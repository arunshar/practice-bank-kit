# u065: Booking calendar that rejects overlaps

**Metadata:** kind coding, topic binary search on index and on answer, roles SWE, level L5a (the candidate was then leveled down to L4), round onsite (exact round not stated), difficulty not tagged, reported Jun 2026, mentions 1. Source: a reported Uber interview (Jun 2026).

**Source note:** The candidate's own report says only that one onsite item was to design a calendar. The source page attached the full problem below, which is the well-known My Calendar I (LC 729). The real round may have been the calendar system design in u069, so prepare for both.

## Problem

Build a calendar that starts empty and receives booking requests one at a time. A request is a half-open interval [start, end), which contains start and does not contain end.

Write a class `MyCalendar` with one required method, `book(start, end) -> bool`:

- If the requested interval overlaps any booking that the calendar already holds, reject it, leave the calendar unchanged and return false.
- Otherwise store the request as a booking and return true.

Two intervals [a, b) and [c, d) overlap exactly when a < d and c < b. An event that ends at the moment when another one starts does not overlap it. A rejected request has no effect on later requests.

**Input format:** The practice version reads a line with q, then q lines that each hold "start end". It prints q lines, and each one is `true` or `false`.

## Examples

**Example 1 (from the source):**

| Request | Answer | Reason |
|---|---|---|
| [10, 20) | true | The calendar is empty. |
| [15, 25) | false | It shares [15, 20) with the first booking. |
| [20, 30) | true | It only touches the first booking at 20, and the rejected request was never stored. |

As text input this is `3`, `10 20`, `15 25`, `20 30`, one per line. The output is `true`, `false`, `true`, one per line.

**Example 2 (written for this bank):**

| Request | Answer | Reason |
|---|---|---|
| [10, 20) | true | The calendar is empty. |
| [30, 40) | true | It lies after the first booking. |
| [20, 30) | true | It fills the gap exactly and touches both neighbors. |
| [5, 50) | false | It covers every booking. |
| [12, 13) | false | It lies inside the first booking. |
| [0, 10) | true | It ends where the first booking starts. |

## Constraints

- 1 <= q <= 1000.
- 0 <= start < end <= 10^9.

The source gives no time limit. It gave no hint and no test cases, so they are not covered here.

## Variants

The source lists no variants. These four were written for this bank as likely next steps.

1. **Cancel a booking:** Add `cancel(start, end) -> bool`. It removes the booking with exactly these endpoints and returns true, or returns false when there is no such booking.
2. **Earliest free slot:** Add `earliest_free(not_before, duration) -> int`. It returns the smallest time t >= not_before for which [t, t + duration) overlaps no booking. It does not book the slot.
3. **Limited double booking:** Write `CapacityCalendar(capacity)`. Its `book` accepts a request when no moment would then be covered by more than `capacity` bookings. Capacity 1 is the base problem, and capacity 2 is My Calendar II (LC 731).
4. **Peak load:** Write `PeakCalendar`. Its `book` accepts every request and returns the largest number of bookings that cover a single moment so far. This is My Calendar III (LC 732).

**Variant examples (written for this bank):**

- After bookings [10, 20) and [25, 30), `earliest_free(0, 10)` returns 0, `earliest_free(12, 5)` returns 20, and `earliest_free(12, 6)` returns 30.
- With capacity 2, the requests [10, 20), [50, 60), [10, 40), [5, 15), [5, 10), [25, 55) return true, true, true, false, true, true.
- For peak load, the requests [10, 20), [50, 60), [10, 40), [5, 15), [5, 10), [25, 55) return 1, 1, 2, 3, 3, 3.

## Follow-ups

The source lists no follow-ups. These were written for this bank.

1. With q at most 1000, is a simple method good enough?
2. What changes when the calendar holds millions of bookings?
3. How do you support many rooms, or many people, at once?
4. Two clients send overlapping requests at the same moment. How do you keep the calendar correct?
5. How would you store the bookings in a database and still block overlaps?
6. How would you handle time zones and repeating events?

## Assumptions

- **Touching:** Bookings that share only an endpoint do not overlap, as the source states.
- **Zero-length or reversed requests:** The constraints exclude start >= end. The code raises ValueError and leaves the calendar unchanged.
- **Negative times:** The constraints exclude them. The code raises ValueError.
- **Upper limit:** The code does not enforce the 10^9 limit, because larger times work the same way.
- **Request order:** Requests are answered in arrival order. An earlier accepted booking is never moved or removed to fit a later one.
- **Repeated request:** A second identical request overlaps the first one, so it is rejected.
- **Extra method:** `bookings()` returns the stored bookings in time order. It is an addition for testing and is not in the source.
- **Cancel:** The endpoints must match one stored booking exactly. Cancelling part of a booking returns false.
- **Free slot search:** Time has no upper end, so an answer exists for every valid call. `duration` must be at least 1 and `not_before` at least 0.
- **Capacity:** `capacity` must be at least 1.
- **Text input:** Numbers use the ten ASCII digits. The parser raises ValueError when numbers are missing, extra or malformed. It accepts q = 0 and returns an empty string.
- **Concurrency:** The class serves one caller at a time. Follow-up 4 covers parallel callers.
