# m131: Accept or reject reservations for one rental car

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Data Engineer | **Level:** not stated | **Round:** onsite | **Reported:** Dec 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Dec 2026). A full problem statement with one example was available.

## Problem

A rental company has one car. Reservation requests arrive one after another, and you decide each one in the order of arrival.

Each request has an id, a pickup date and a drop-off date. The car is taken on the pickup day, on the drop-off day and on every day between them. Reject a request when it shares at least one day with a reservation that you already accepted. Accept it otherwise. A rejected request does not take the car, so it has no effect on later requests.

**Input format:** The first line holds `n`, the number of requests. Each of the next `n` lines holds `id pickup_date dropoff_date`. Dates are written as `YYYY-MM-DD`, and the pickup date is never after the drop-off date.

**Output format:** Print one line per request, in input order. The line is `id accept` or `id reject`.

In Python the bank uses `decide_reservations(requests)`, which takes `(id, pickup, dropoff)` string triples and returns `(id, accepted)` pairs. `solve(text)` handles the text form.

## Examples

**Example 1 (from the source):**

```
3
10 2020-10-01 2020-10-03
11 2020-10-04 2020-10-05
12 2020-10-02 2020-10-05
```

Output:

```
10 accept
11 accept
12 reject
```

Request 12 shares days with both earlier reservations.

**Example 2 (written for this bank):**

| id | Pickup | Drop-off | Answer | Reason |
|---|---|---|---|---|
| 1 | 2026-03-10 | 2026-03-12 | accept | The car is free. |
| 2 | 2026-03-12 | 2026-03-14 | reject | Both requests need the car on 12 March. |
| 3 | 2026-03-13 | 2026-03-14 | accept | It starts the day after request 1 ends, and request 2 was never held. |
| 4 | 2026-03-09 | 2026-03-09 | accept | A one-day reservation ends the day before request 1. |

## Constraints

- 1 <= n <= 10^5.
- Ids are distinct.
- pickup date <= drop-off date.

## Variants

The source shows no variants. These three were written for this bank and are not reported questions.

1. **Cancellation:** Write `RentalCar` with `request(pickup, dropoff) -> bool` and `cancel(pickup, dropoff) -> bool`. `cancel` releases the reservation with exactly these dates and returns True, or returns False when there is none. A cancellation does not revisit earlier rejections.
2. **Several cars, chosen at once:** The company has `k` identical cars numbered 1 to `k`. Write `AssignedFleet(k)`. Its `request` gives the lowest-numbered car that is free on all the days and returns its number, or returns None. The choice never changes.
3. **Several cars, chosen at pickup:** Write `FlexibleFleet(k)`. All requests arrive before any car is picked up, and you promise only that some car will be there. Its `request` returns True when all accepted reservations can still be served by `k` cars, with one car for each whole reservation.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. How does your answer change if the drop-off day is free for the next renter?
2. What is the cost of your method for 10^5 requests in the worst case?
3. How would you store reservations in a database and still block double booking?
4. Two clients send overlapping requests at the same moment. How do you keep the data correct?
5. What changes when pickups and drop-offs have times and time zones?
6. If you could see all requests before answering, how would you accept as many as possible?

## Assumptions

- **Closed ranges:** Two ranges that share one day overlap, as the source states. A range that starts the day after another ends does not overlap it.
- **One-day rental:** A pickup date equal to the drop-off date takes the car for that one day.
- **Bad dates:** A date must have the exact shape `YYYY-MM-DD`, use ASCII digits and exist in the calendar. Otherwise the code raises ValueError. A pickup after the drop-off also raises ValueError.
- **Ids:** An id is a text token without spaces, and the code prints it unchanged. A repeated id raises ValueError.
- **Invalid batch:** The batch function checks every request before it decides any of them.
- **Text input:** The parser splits on whitespace. It raises ValueError when the count does not match `n`. It accepts `n = 0` and returns an empty string, although the source says `n >= 1`.
- **Upper size:** The code does not enforce the 10^5 limit.
- **Concurrency:** One caller uses an object at a time. Follow-up 4 covers parallel callers.
- **Fleet size:** `k` is an integer of at least 1. A smaller value, a fraction or a boolean raises ValueError.
