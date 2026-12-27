# m055: Online assessment: hotel reservations

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, four levels | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). Only a short summary was available. It names the methods and gives a few rules, but it has no examples, no size limits and few return values. The Assumptions section fills those gaps.

## Problem

You write one in-memory class, `HotelSystem`, in four levels. Each level adds methods to the same class and keeps the earlier behavior. A stay that starts at time `s` and lasts `nights` nights occupies its room from `s` up to, but not including, `s + nights * day_length`.

**Level 1:** Booking.
- `book_room(timestamp, room_id, guest_id, nights)` books the room from `timestamp` on. It returns `None` and changes nothing when the stay would overlap another stay in that room. The success value is described in level 3.
- `cancel_booking(booking_id)` cancels a booking and returns `True`. It returns `False` when the id is unknown or already canceled.
- `get_room_status(timestamp, room_id)` returns the id of the guest who holds the room at that time, or `None` when the room is free.

**Level 2:** Ranking.
- `top_guests(n)` returns the `n` guests with the most booked nights in total, largest first. Canceled stays still count. Each entry is a string such as `"ana(5)"`, and equal totals are ordered by guest id, ascending.

**Level 3:** Prices and revenue.
- `set_rate(weekday_rate, weekend_rate)` sets the price of one weekday night and one weekend night for later bookings.
- `book_room` now returns a pair with the booking id and the total price, such as `("booking1", 400)`. The day number `(time // day_length) % 7`, taken at the start of each night, decides whether that night has the weekday or the weekend price.
- `get_revenue(start, end)` returns the money earned in the window from `start` up to, but not including, `end`. A night that lies only partly in the window counts in proportion to the part inside.

**Level 4:** Moving and merging.
- `move_booking(booking_id, room_id)` moves a booking to another room and returns `True`. It returns `False` and changes nothing when the stay would overlap another stay there, or when the booking is unknown or canceled.
- `merge_room_history(room1, room2)` moves every booking of `room2` into `room1` and returns `True`. It returns `False` and changes nothing when any two stays would overlap, or when both ids are the same.

The constructor is `HotelSystem(day_length=86_400, weekend_days=(5, 6))`.

## Examples

The source gives no examples. All three examples below are ours, and they follow the choices in the Assumptions section. Each one starts with `HotelSystem(day_length=10)`, so day 0 is the time from 0 to 9, and the first weekend is the time from 50 to 69.

**Example 1:** Levels 1 and 2. No rate is set, so every price is 0.

| Call | Result | Reason |
|---|---|---|
| `book_room(0, "101", "ana", 3)` | `("booking1", 0)` | The stay covers 0 to 29. |
| `book_room(29, "101", "bo", 1)` | `None` | The room is taken at 29. |
| `book_room(30, "101", "bo", 2)` | `("booking2", 0)` | The two stays only touch. |
| `get_room_status(29, "101")` | `"ana"` | |
| `get_room_status(30, "101")` | `"bo"` | |
| `get_room_status(50, "101")` | `None` | The second stay ended at 50. |
| `cancel_booking("booking1")` | `True` | |
| `cancel_booking("booking1")` | `False` | It is already canceled. |
| `get_room_status(0, "101")` | `None` | |
| `book_room(5, "101", "bo", 1)` | `("booking3", 0)` | The canceled stay does not block. |
| `top_guests(5)` | `["ana(3)", "bo(3)"]` | The canceled nights count. |
| `top_guests(1)` | `["ana(3)"]` | |

**Example 2:** Level 3, on a new system.

| Call | Result | Reason |
|---|---|---|
| `set_rate(100, 150)` | `None` | |
| `book_room(40, "101", "ana", 3)` | `("booking1", 400)` | The nights fall on days 4, 5 and 6. |
| `book_room(45, "102", "bo", 2)` | `("booking2", 250)` | The nights start at 45 and 55, on days 4 and 5. |
| `get_revenue(40, 70)` | `650` | |
| `get_revenue(45, 55)` | `225` | The parts are 50 + 75 for `ana` and 100 for `bo`. |
| `set_rate(200, 300)` | `None` | |
| `get_revenue(40, 70)` | `650` | Old bookings keep their prices. |
| `get_revenue(60, 63)` | `90` | Each guest has 3/10 of a night at 150. |
| `cancel_booking("booking2")` | `True` | |
| `get_revenue(40, 70)` | `400` | |

**Example 3:** Level 4, on a new system.

| Call | Result | Reason |
|---|---|---|
| `book_room(0, "101", "ana", 2)` | `("booking1", 0)` | It covers 0 to 19. |
| `book_room(20, "102", "bo", 2)` | `("booking2", 0)` | It covers 20 to 39. |
| `book_room(10, "103", "cy", 2)` | `("booking3", 0)` | It covers 10 to 29. |
| `move_booking("booking2", "101")` | `True` | It only touches `booking1`. |
| `get_room_status(20, "101")` | `"bo"` | |
| `get_room_status(20, "102")` | `None` | |
| `move_booking("booking3", "101")` | `False` | It overlaps both stays. |
| `move_booking("booking1", "104")` | `True` | |
| `merge_room_history("101", "103")` | `False` | `booking2` and `booking3` overlap. |
| `cancel_booking("booking2")` | `True` | |
| `merge_room_history("101", "103")` | `True` | |
| `get_room_status(15, "101")` | `"cy"` | |
| `book_room(15, "103", "di", 1)` | `("booking4", 0)` | Room 103 is empty again. |

## Constraints

- The source states no limits on the number of calls, rooms, guests or nights.
- The source suggests 15 to 20 minutes for each of the four levels.
- Times, nights and rates are integers. Our tests include one stay of several billion nights and one room with thousands of stays.

## Variants

The source shows no variants, and none are coded here. The follow-ups below cover the changes that an interviewer could ask for.

## Follow-ups

The source names only the four levels. The questions below are ours, and they suit a review conversation about the finished code.
1. What changes if `get_revenue` is called far more often than `book_room`?
2. What changes if each room has its own rates?
3. What changes if a guest cancels in the middle of a stay and pays for the nights already used?
4. How would you stop double bookings when many servers write to one database?
5. How would you find any free room for a given stay?
6. What becomes simpler if every booking starts at the current time and calls arrive in time order?

## Assumptions

1. **Time arguments:** The source signature is `book_room(room_id, guest_id, nights)`, with no start time. We add `timestamp` as the first argument of `book_room` and `get_room_status`, because their answers depend on time. The other methods keep the arguments that the source implies.
2. **Order of calls:** The system has no clock. Bookings can be made for any time and in any order.
3. **Unit:** `day_length` is 86,400 by default, so times are in seconds. A night lasts exactly one `day_length` from the start of the stay, even when that start is not a multiple of `day_length`.
4. **Touching stays:** A stay that starts exactly when another one ends does not overlap it. The guest who leaves at time `t` does not hold the room at `t`.
5. **Weekend:** Day numbers 5 and 6 are the weekend by default, so day 0 acts as a Monday. The source does not say which numbers are the weekend, so the constructor accepts others.
6. **Price of a night:** The whole night has the price of the day in which it starts, even when it crosses into another day.
7. **Rates:** One pair of rates holds for the whole hotel, and both are 0 before the first `set_rate`. A booking keeps the rates from the moment it was made. A move or a merge does not change its price.
8. **Rounding:** `get_revenue` adds all parts exactly and rounds the final sum down to an integer once.
9. **Empty window:** `get_revenue(t, t)` returns 0. A window with `end < start` raises `ValueError`.
10. **Cancellation:** A canceled stay is refunded in full. It earns nothing in any window and never blocks a room, including for times before the cancellation. Its nights stay in the ranking.
11. **Ranking details:** Guests appear after their first successful booking. When `n` is larger than the number of guests, all of them are returned. Ids compare as plain Python strings.
12. **Booking numbers:** Ids are `"booking1"`, `"booking2"` and so on from one counter. A refused booking does not use up a number.
13. **Rooms:** No method creates rooms, so every non-empty string is a valid room, and it starts out free.
14. **Move into the same room:** A booking does not overlap itself, so this returns `True` and changes nothing.
15. **Merge details:** Merging an empty `room2` returns `True`. After a merge, `room2` is free and can be booked again.
16. **Bad arguments:** An empty or non-string id, a negative time, a rate or `n` below 0, `nights` below 1, `day_length` below 1, a weekend day outside 0 to 6 and a non-integer number raise `ValueError`. Such a call changes nothing.
