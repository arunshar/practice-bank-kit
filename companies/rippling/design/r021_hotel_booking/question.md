# r021: Hotel booking over external inventory

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged on the question page, and also used in Staff phone screens | **Round:** phone screen or onsite system design, 60 minutes | **Reported month:** Jun to Aug 2026 | **Mentions:** 4

**Difficulty:** hard | **Frequency:** medium

**Tags:** API integration, transactions, idempotency, schema design, location, geohash

**Source:** a reported Rippling interview (Aug 2026)

## Problem

Design a product that lets people find and book hotel rooms. The rooms belong to other companies, so your system does not have the final word on what is free. Another website, a front desk or a chain's own app can sell a room at any moment, and your system may not hear about it at once. The interviewer mainly tests how you stay consistent under that condition.

The product must support these steps.

1. **Search:** A user gives a location, a range of dates, a number of rooms, and filters on the hotel or the room. The system returns hotels that fit.
2. **Select:** The user opens a hotel and picks a room.
3. **Confirm:** The user confirms, and the system either completes the booking or gives a clear failure.

The design must also cover these points.

- **Supply:** Inventory comes from large chains, small hotels and third-party APIs. The system calls those APIs to read availability and to confirm it.
- **Data model:** Define hotels, rooms, room attributes, availability and the state of a booking.
- **Competition:** Buyers in outside systems can go after the same room at the same time as your users.
- **Indexes:** Explain how you index the location query and the availability query.
- **Consistency plan:** State what is guaranteed at each step of a booking. Give the most detail for the check against the outside system.

## Examples

The source gives no example. These scenarios are mine. A stay runs from check-in to check-out, and the check-out day is not a paid night.

**Search input:**

```text
latitude 44.9778, longitude -93.2650, radius 5 km
check_in 2026-08-14, check_out 2026-08-17   (3 nights: 14, 15, 16)
rooms 2, filters: free wifi, king bed
```

**Availability for one hotel (rooms left per night):**

| Room type | 14 Aug | 15 Aug | 16 Aug | Can it serve 2 rooms? |
|---|---|---|---|---|
| Standard king | 6 | 2 | 4 | yes |
| Deluxe king | 5 | 1 | 5 | no, because one night has only 1 room |

**Events to handle:**

| Case | Event | Result the user should see |
|---|---|---|
| 1 | Another website sells the last standard king after the search and before the confirm step | A clear "sold out" message with other options, and no charge |
| 2 | The hotel API takes the booking request, and then the connection drops before the reply | One booking at most, a pending status, and later a final answer |
| 3 | The user presses the confirm button twice | One booking |
| 4 | The price rises between the search and the confirm step | The new price is shown, and the user must accept it |

## Constraints

- The source gives no traffic, size or latency figures. The candidate must propose them.
- The round lasts 60 minutes.
- One interviewer preferred latitude and longitude as the search input, because city names and zip codes are imprecise.
- The system cannot lock a room inside an outside system unless that system offers a hold.
- The source does not say whether the hotel APIs support holds or idempotency keys.

## Variants

The source lists no separate variants. The first two entries describe how the reported rounds differed, and the others are mine.

- **Staff phone screen:** The whole screen is this one design question.
- **Coordinate search:** The interviewer asks for a radius search around a point.
- **Mixed supply (mine):** Some small hotels give you a fixed set of rooms to sell. Your database is then the authority for those rooms.
- **Weak supplier (mine):** One supplier has no hold, no idempotency key and no way to look up a booking.

## Follow-ups

The question page lists no follow-ups. Questions 1 to 9 come from its discussion notes, and the others are mine.

1. When do you use cached availability, and when do you call the supplier live?
2. What are the states of a booking, what triggers each change, and who cleans up?
3. Would you enforce a hold with an expiry column in the database or with a Redis lock that expires?
4. The supplier call times out. How do you avoid a second booking?
5. How do you handle a single luxury suite that thousands of people want in peak season?
6. Which attributes and relationships do Hotel, Room, RoomType, Availability, Reservation and Booking have?
7. Which store serves search, which store holds bookings, and how do they stay in step?
8. Which parts are synchronous, and which parts run in the background with retries?
9. Would you use geohash, S2 cells or a bounding box for location?
10. What if the supplier has no idempotency key?
11. What if the hold expires while the payment is in progress?
12. What if the user wants three rooms and only two succeed?
13. What if two suppliers list the same hotel?
14. What if the supplier cancels a booking that you already confirmed?

## Assumptions

- **Scale:** I assume 1 million hotels, 50 suppliers, 20 million searches a day and 200,000 bookings a day. The answer shows the arithmetic.
- **Unit of sale:** Users book a room type for a set of nights. The hotel assigns the physical room at check-in. A `room` table is needed only for hotels that sell a named room.
- **Authority:** The supplier decides whether a room is free. The exception is a fixed set of rooms that a hotel gives us alone, where our database decides.
- **Holds:** Some suppliers offer a hold with a time limit, and others do not. The design records what each supplier can do and works for both.
- **Idempotency:** Some suppliers accept an idempotency key or our own reference, and some accept neither. The design covers all three cases.
- **Payment:** The source does not mention payment. I authorize the card before the supplier booking and capture the money after it. A provider handles the card data.
- **Hold length:** I use 10 minutes for our own rooms, which matches the lock example in the notes. A supplier hold uses the supplier's limit.
- **Rooms per booking:** One booking covers one hotel, one room type, one date range and one or more rooms. It succeeds or fails as a whole.
- **Dates:** A night is a calendar date at the hotel, not a moment in UTC.
- **Search freshness:** Search may be minutes old. The confirm step never relies on cached data.
- **Out of scope:** I leave out reviews, loyalty points, flights, ranking models and price setting.
