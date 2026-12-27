# p041: Hotel booking classes with concurrent callers

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE (backend) | **Level:** senior in the experience report, untagged on the question page | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). A question page and a short experience report were available. The report gives only the two interfaces and the concurrency follow-up, and its author left some details out on purpose.

## Problem

Design and code a small hotel booking system with classes. A hotel has a fixed set of rooms, and each customer books one specific room for a range of dates. The system needs these two operations:

- `checkAvailability(dateRange)` reports which rooms are free for the whole range.
- `bookRoom(customerName, roomId, dateRange)` books that room and returns a confirmation, or it returns a failure.

The system must be able to tell whether a given room is free for a given range. It must refuse a booking that overlaps an existing booking of the same room. When a room is taken, the caller must get a clear failure.

The bank uses Python names for the interface. The source does not fix the return types, so these shapes are my choice:

- `DateRange(check_in, check_out)` holds one stay, and `overlaps(a, b)` tells whether two stays share a night.
- `HotelBookingSystem(room_ids)` creates a hotel with no bookings.
- `check_availability(stay)` returns the ids of the free rooms, in the order in which the rooms were given.
- `is_available(room_id, stay)` returns a boolean for one room.
- `book_room(customer_name, room_id, stay)` returns a `BookingResult` with the fields `booking` and `reason`, and a property `ok`.
- `bookings_for_room(room_id)` returns the bookings of one room, earliest first.

## Examples

The source shows no example. All of these are mine. The hotel has the rooms "101" and "102", and every date is in July 2026.

| Step | Call | Result |
|---|---|---|
| 1 | check_availability(10 to 13) | ["101", "102"] |
| 2 | book_room("Ada", "101", 10 to 13) | confirmed |
| 3 | book_room("Ben", "101", 12 to 14) | failure, because the night of the 12th is taken |
| 4 | book_room("Ben", "101", 13 to 15) | confirmed, because Ada leaves on the 13th |
| 5 | book_room("Cy", "101", 8 to 10) | confirmed, because Cy leaves when Ada arrives |
| 6 | book_room("Dee", "101", 1 to 31) | failure, because this stay covers other bookings |
| 7 | check_availability(12 to 14) | ["102"] |
| 8 | check_availability(15 to 16) | ["101", "102"] |

## Constraints

The source gives no limits. I set these practice goals.

- A room can hold tens of thousands of bookings, and a check of one room should stay fast.
- A stay can last from one night to many years.
- Many threads may call every method at the same time.

## Variants

The source describes one interface, which books a specific room. It also tells the candidate to settle whether the system books a named room or any room of a type. I wrote the class interfaces below for practice.

- **Shortest build:** Write `SimpleHotelBookingSystem` with the same methods and the same results. Aim for the least code that is still correct with many threads.
- **Any room from a list:** Add `book_any_room(customer_name, room_ids, stay)` to `HotelBookingSystem`. It books the first free room in the given list, for example the list of all double rooms. It fails when none of them is free.
- **Cancellation:** Add `cancel_booking(booking_id)` to `HotelBookingSystem`. It returns True when it cancels a booking and False when no active booking has that id.
- **No waiting behind a slow caller:** Write `NoWaitHotelBookingSystem` with the methods of the base problem. A caller that is slow to examine a room must not hold up another caller, even for the same room.
- **Shared SQLite file:** Write `SqliteHotelBookingSystem(path, room_ids)` with the methods of the base problem. Several objects or processes can open the same file, and they must never double book a room.

## Follow-ups

The first follow-up comes from the source. I wrote the others.

1. Two callers both see that a room is free, and both try to book it. How do you prevent the double booking when many threads run at once?
2. Why might one lock for the whole hotel be a poor choice, and when is it good enough?
3. How would you prevent double bookings when the service runs on many servers?
4. The customer sees a free room and then takes five minutes to pay. How do you handle that?
5. A client times out and sends the same booking again. How do you avoid a false failure?
6. How would you book two rooms together, so that the customer gets both or neither?

## Assumptions

- **Checkout day:** A stay covers the nights from `check_in` up to the night before `check_out`. The checkout day is free for the next guest, so two stays that only touch do not overlap.
- **Zero-length stay:** `check_out` must be later than `check_in`. An equal or earlier date raises `ValueError`.
- **Dates:** Both ends are plain `datetime.date` values. A `datetime` or any other type raises `ValueError`. The system has no clock, so it accepts dates in the past.
- **Rooms:** Room ids are nonempty strings, and a repeated id raises `ValueError`. A hotel with no rooms is allowed, and its availability list is empty.
- **Unknown room:** This is a caller mistake, so it raises `ValueError`. A taken room is a normal outcome, so it returns a failure.
- **Customer name:** It must be a string with at least one character that is not a space. The same customer may hold many bookings, even for the same dates in different rooms.
- **Failure:** `reason` is `ROOM_TAKEN` for `book_room` and `NO_ROOM_FREE` for `book_any_room`. It does not say who holds the room. On success, `reason` is an empty string.
- **Booking ids:** They are unique positive integers inside one hotel. The numbers may have gaps. `cancel_booking` returns False for any value that is not a plain integer, and that includes `True`.
- **Availability answer:** It is information and holds nothing. Another caller can take the room before the answer is used, so `book_room` decides on its own. With many threads, the list is not one frozen picture of all rooms.
- **Any room from a list:** An empty list or an unknown id raises `ValueError`, and nothing is booked. If a cancellation happens during the call, the call may miss the room that was just freed.
- **SQLite path:** It must name a file. An empty string or `":memory:"` raises `ValueError`, because each connection would get its own private database.
- **Rejected calls:** A call that fails or raises changes no booking.
