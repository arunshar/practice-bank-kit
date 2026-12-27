# f020: Minimum meeting rooms, with a bus fleet variant

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level untagged | round phone screen and onsite coding | reported Sep 2026 | mentions 2 | difficulty medium | frequency single report

**Source:** a reported Snowflake interview (Sep 2026). The full question page was available for the meeting version. The bus version and its station follow-up were reported only as short summaries, without a signature, limits or examples.

## Problem

You receive a list of meetings. Each meeting is a pair `(start, end)` with `start < end`, and it needs one room for that time. A room can hold only one meeting at a time. If one meeting ends at time t and another starts at time t, they do not conflict, so they can use the same room.

Return the smallest number of rooms that can hold all of the meetings.

```python
def min_meeting_rooms(intervals) -> int: ...
```

## Examples

The first two examples come from the source. The others were written for this bank.

| Meetings | Rooms | Reason |
|---|---|---|
| (0, 40), (5, 10), (15, 20) | 2 | One room holds 0 to 40. The other room holds 5 to 10 and then 15 to 20. |
| (4, 9) | 1 | There is only one meeting. |
| (3, 8), (8, 12) | 1 | The first meeting frees the room at time 8. |
| (0, 3), (1, 3), (2, 3), (8, 9) | 3 | Three meetings run together from time 2 to time 3. |
| no meetings | 0 | No room is needed. |

## Constraints

These limits come from the source, and they apply to the meeting version only.

- The number of meetings is from 0 to 500.
- Every meeting satisfies 0 <= start < end <= 1,000,000.

The source does not say that the list is sorted.

## Variants

1. **Bus fleet (reported, phone screen):** You receive bus trips, and each trip has a departure time and an arrival time. Return the smallest number of buses that can run every trip. The source says that the limits and the equal-time rule of the meeting version must not be assumed here. Write `min_buses(trips, *, turnaround)`, where each trip is `(departure, arrival)`. The argument `turnaround` is the number of time units that a bus must wait after an arrival before it can leave again. For the trips (0, 10), (10, 20), the answer is 1 when `turnaround` is 0 and 2 when it is 1. This example and this signature were written for this bank.

## Follow-ups

The first follow-up is reported. The others were added for this bank.

1. **Stations (reported):** Each trip now also has a departure station and an arrival station. Return the smallest number of buses again. The source says that the rules for reusing a bus between stations were not given and must be clarified first. This bank asks for both natural readings, and each trip is `(departure, arrival, from_station, to_station)`.
   - **No empty moves:** A bus can start a trip only at the station where its last trip ended. Write `min_buses_with_stations(trips, *, turnaround)`.
   - **Empty moves allowed:** A bus may also drive without passengers between two trips. Write `min_buses_with_empty_moves(trips, travel_time, *, turnaround)`, where `travel_time[(a, b)]` is the time to drive empty from station a to station b.
   - **Example (ours):** The trips are (0, 10, "A", "B") and (20, 30, "A", "B"), and `turnaround` is 0. Without empty moves the answer is 2. With empty moves and a time of 10 from B to A, the answer is 1. With a time of 11, the answer is 2 again.
2. **Room numbers:** Return a room for each meeting too. Write `assign_rooms(intervals)`. For the first source example, the answer is [0, 1, 1].
3. **Checking your answer:** How would you test the bus count without trusting your own method?
4. **Live bookings:** New meetings are booked one by one. How would you update the room count after each booking?
5. **A depot:** Every bus must start and end the day at one depot. What changes?

## Assumptions

- **Touching meetings:** A meeting that ends at t and one that starts at t can share a room. The source states this.
- **Equal times for buses:** The source leaves this open, so the caller must pass `turnaround`. A bus that arrives at time t can leave at any time from `t + turnaround`. Times are integers, so 0 allows reuse at the same moment and 1 forbids it.
- **Turnaround values:** `turnaround` must be an integer of at least 0. Anything else raises `ValueError`.
- **Zero length:** A meeting with `start == end` raises `ValueError`, and so does a trip with `departure == arrival`. The source states this limit for meetings, and this bank extends it to trips.
- **Bad entries:** An entry of the wrong length raises `ValueError`. So does a time that is not an integer, and `True` and `1.0` are not accepted. A start after its end also raises `ValueError`.
- **Range of times:** The functions accept any integers, including values outside the source limits. A trip that passes midnight uses a time that keeps counting up.
- **Empty input:** The room count and every bus count are 0. The list of rooms is empty.
- **Buses are interchangeable:** Any bus can run any trip, and each trip needs exactly one bus.
- **First and last station:** A bus can start the day at any station and end it at any station, at no cost.
- **Station names:** A station is a non-empty string, and names must match exactly. Any other value raises `ValueError`. A trip may start and end at the same station.
- **Empty moves:** A bus makes at most one empty move between two trips. The move and the turnaround both have to fit, so the bus is ready at `arrival + turnaround + travel_time`.
- **Travel times:** Each time is an integer of at least 0, and it holds for one direction only. A missing pair means that the empty move is not allowed. Staying at one station takes 0, so an entry for `(a, a)` must be 0 if it is given. A bad key or value raises `ValueError`.
- **Room choice:** `assign_rooms` handles meetings by start time, with equal starts in input order. Each meeting gets the lowest-numbered room, counting from 0, that is free at its start.
