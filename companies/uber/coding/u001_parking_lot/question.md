# u001: Multi-level parking lot object design

- **Kind:** coding, asked as an object-oriented design round
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium
- **Roles:** SWE
- **Level:** SDE II in several reports, not given in the others
- **Round:** phone screen, screening round and onsite coding, 60 minutes
- **Reported month:** May, Jul, Sep and Oct 2026 (last asked in Oct 2026)
- **Mentions:** 5 between May and Oct 2026, the highest count for a technical question in the trend guide
- **Source:** reported Uber interviews (May to Oct 2026)

**What the source holds:** One question page gives the rules, two interfaces and one example. The May 2026 report has a full design prompt without examples. The Jul and Sep 2026 reports hold only a few lines and give no slot types, prices or signatures.

## Problem

Design a parking lot that has several levels, and write code that runs. Each level has a fixed row of slots, and each slot has a type, which is bike or car.

The vehicle types follow these rules:

- A motorcycle uses one slot of either type. It takes a bike slot when one is free, and a car slot otherwise.
- A car uses one car slot.
- A bus uses five consecutive car slots on a single level. Only some interviews include the bus.

The lot supports these operations:

| Call | Result |
|---|---|
| `ParkingLot(levels)` | Creates an empty lot. Each level is a list of `(slot_id, SlotType)` pairs. |
| `park(vehicle)` | Returns the slot id, or `None` when the vehicle does not fit. |
| `unpark(slot_id)` | Removes the vehicle in that slot. It returns nothing. |
| `available_slots(level, slot_type)` | Returns the number of free slots of that type on that level. |
| `slots_of(license_plate)` | Returns all slot ids that this plate holds. I added this call to make a bus easy to check. |

A vehicle is `Motorcycle(license_plate)`, `Car(license_plate)` or `Bus(license_plate)`. All three extend an abstract `Vehicle`.

Interviewers grade the class structure, inheritance, encapsulation, naming, choice of data structures, speed and edge cases.

## Examples

**Example 1, from the source, for the plate-keyed variant:** The spots are m1 (MOTORCYCLE), m2 (MOTORCYCLE) and r1 (REGULAR).

| Step | Call | Result |
|---|---|---|
| 1 | park moto-1 | It takes a motorcycle spot. |
| 2 | park car-1 | It takes r1. |
| 3 | park car-2 | It fails, because no regular spot is left. |
| 4 | check_car moto-1 | It returns the assignment with the spot. |
| 5 | unpark moto-1 | It frees the spot. |
| 6 | park moto-2 | It may take any free compatible spot, and a motorcycle spot comes first. |

With the tie rule in this file, steps 1 and 6 both give m1.

**Example 2, two levels (mine):** Level 0 has a0 (bike) and a1 (car). Level 1 has b0 (bike) and b1 (car).

| Step | Call | Result |
|---|---|---|
| 1 | park motorcycle M1 | a0 |
| 2 | park motorcycle M2 | b0 |
| 3 | park motorcycle M3 | a1 |
| 4 | available_slots(0, CAR) | 0 |
| 5 | park car C1 | b1 |
| 6 | park car C2 | None |
| 7 | unpark a1 | nothing |
| 8 | park car C2 | a1 |

**Example 3, a bus (mine):** Level 0 is four car slots, one bike slot and three car slots. Level 1 is six car slots, b0 to b5. Bus B1 receives b0 and holds b0 to b4. One car slot stays free on level 1. Bus B2 receives None. After `unpark("b3")`, all six car slots on level 1 are free.

## Constraints

The source gives no limits. This file uses these:

- The lot has 0 to 100 levels and 0 to 100,000 slots in total.
- There are up to 200,000 calls, and they arrive one at a time.
- The set of slots does not change after the lot is created.

## Variants

1. **License plate as the key:** The lot has no levels, and the spot types are named `MOTORCYCLE` and `REGULAR`. `PlateParkingLot(spots)` offers three calls. `park(vehicle)` returns a `ParkingAssignment(license_plate, spot_id)`, and it raises an error for a plate that is already parked or when no spot fits. `unpark(license_plate)` frees the spot and returns the assignment, and it raises an error for a plate that is not parked. `check_car(license_plate)` returns the assignment or `None`.
2. **Tickets, with check-in and check-out:** Some interviews name the operations this way, and the May 2026 prompt asks for tickets and their validation. Here `ParkingGarage(levels, billing)` offers `check_in(vehicle, minute)`, which returns a `Ticket` or `None`, and `check_out(ticket_id, minute)`, which returns a `Receipt`.
3. **Design first, code later:** One screening round began with the high-level structure and a few methods, with other parts as black boxes. The interviewer then asked for code that runs.
4. **Design only:** The May 2026 prompt asks for the classes, key fields, main calls, flows and lookup cost. It does not require running code, but the design must be possible to implement.

## Follow-ups

**From the source:**

1. Charge an hourly rate for each vehicle type.
2. Log every entry and exit.
3. Add the bus in the middle of the round.
4. Turn the high-level design into code that runs.

The code for the first two uses `HourlyRate(cents_per_hour)`, `FlatRate(cents)` and `MembershipRate(member_plates, others)`. Each one has `fee(vehicle, minutes)`. `ParkingGarage.events()` returns the log as `ParkingEvent(minute, action, license_plate, slot_ids)` rows.

**Example 4, tickets and fees (mine):** One level has a0 (bike) and a1 to a5 (car). A car costs 300 cents per hour. Car C1 checks in at minute 10 and receives ticket T1 for a1. It checks out at minute 71. The stay lasts 61 minutes, so the fee is 600 cents.

**Added by me as likely next questions:**

5. How do you add a new vehicle type? The tests write one as a subclass of `Vehicle` with two class attributes. `slot_preference` lists the allowed slot types, best first, and `slots_needed` is the number of consecutive slots.
6. How do you make the lot safe when several gates call it at once?
7. How would you make bus parking faster on very large levels?

## Assumptions

1. **Key for leaving:** The base problem uses the slot id, variant 1 uses the plate, and variant 2 uses the ticket id.
2. **Full lot:** `ParkingLot.park` and `check_in` return `None`, and nothing changes. `PlateParkingLot.park` raises `ParkingError`, as its report says.
3. **Ties:** The better slot type wins first across the whole lot. The lowest level comes next, and then the earliest slot in the row. A motorcycle therefore takes a bike slot on level 1 before a car slot on level 0.
4. **Consecutive:** Slots are consecutive when they are neighbors in the row of one level. A bike slot or a taken slot between car slots breaks the run. A run never continues on another level.
5. **Bus result:** `park` returns the first of the five slot ids. `unpark` accepts any of the five and frees all of them.
6. **Levels:** Levels are numbered from 0, and a level may be empty. A negative or unknown level raises `ValueError`.
7. **Ids:** Slot ids are non-blank strings that are unique in the whole lot. Plates are non-blank strings that are compared exactly, and a vehicle keeps its plate for good.
8. **Errors:** `ParkingError` is a kind of `ValueError`. It reports a plate that is parked twice, a slot that is already free, a plate that is not parked, and a ticket that is unknown or used. Bad input, such as an id that is not a string, raises a plain `ValueError`. A failed call changes nothing.
9. **Plate-keyed vehicles:** That report has only motorcycles and cars, so a vehicle that needs several spots raises `ValueError` there.
10. **Time and money:** Times are whole minutes that the caller passes in. Prices are whole cents. A check-out minute before the check-in minute raises `ValueError`. `HourlyRate.fee` raises `ValueError` for a vehicle class that has no rate, and the message contains the word "rate".
11. **Rounding:** Every started hour is charged. A stay of 0 minutes costs 0, 60 minutes cost one hour, and 61 minutes cost two.
12. **Tickets:** Ticket ids are T1, T2 and so on, in the order of successful check-ins. A ticket works once.
13. **No moves:** A parked vehicle is never moved to make room.
