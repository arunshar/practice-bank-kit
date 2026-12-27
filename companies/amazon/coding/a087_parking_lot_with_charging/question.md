# a087: Parking lot with EV charging

- **Kind:** coding, asked as a low-level design exercise
- **Topic:** heaps, top-k, intervals and sweep line
- **Difficulty:** medium
- **Roles:** SWE
- **Level:** SDE I
- **Round:** low-level design
- **Reported month:** not given
- **Mentions:** 1 related discussion, with a single-report badge
- **Source:** a reported Amazon interview (month not given)

**What the source holds:** Only a two-sentence listing summary was available. It names the vehicle and spot counts, the two operations, the smallest-spot rule and the charging follow-up. The interface, the names, the limits and all the examples below are mine.

## Problem

Design an in-memory parking lot. The lot handles three types of vehicle and has spots in three sizes. Support two operations:

- **Park:** Assign the arriving vehicle to the smallest free spot that fits it, and report which spot it got.
- **Leave:** Release the spot that a parked vehicle holds, so that another vehicle can use it.

This file uses the following concrete version of the problem.

- The vehicle types are motorcycle, car and truck. The spot sizes are small, medium and large.
- A motorcycle fits in any spot. A car needs a medium or large spot. A truck needs a large spot.
- Each spot has a unique positive integer id, and it holds at most one vehicle.
- If several free spots are equally good, choose the one with the lowest id.

| Call | Result |
|---|---|
| `ParkingLot(spots)` | Creates an empty lot from a list of `Spot(spot_id, size)`. |
| `park(vehicle)` | Returns the id of the assigned spot, or `None` when no free spot fits. |
| `leave(plate)` | Frees the spot of that vehicle and returns the spot id. |
| `spot_of(plate)` | Returns the spot id of a parked vehicle, or `None`. |
| `free_count(size)` | Returns the number of free spots of that size. |

A vehicle is `Vehicle(plate, vehicle_type)`.

## Examples

All examples are mine, because the source shows none.

**Example 1, smallest fit:** The lot has spots 1 (large), 2 (medium), 3 (small) and 4 (small).

| Step | Call | Result |
|---|---|---|
| 1 | park motorcycle M1 | 3 |
| 2 | park car C1 | 2 |
| 3 | park car C2 | 1 |
| 4 | park truck T1 | None |
| 5 | leave C2 | 1 |
| 6 | park truck T1 | 1 |
| 7 | park motorcycle M2 | 4 |
| 8 | park motorcycle M3 | None |

**Example 2, a freed spot is used again:** The lot has small spots 5, 6 and 7. Motorcycles A, B and C receive 5, 6 and 7. B leaves, then A leaves. The next motorcycle receives 5, and the one after it receives 6.

## Constraints

The source gives no limits. This file uses these.

- The lot has 0 to 100,000 spots.
- There are up to 200,000 calls in total.
- The fleet has exactly three vehicle types and three spot sizes.
- Calls arrive one at a time from one thread.

## Variants

The source shows no variants. I added this one, because the reported follow-up leaves it open.

1. **Size before charger:** In the charging follow-up, a vehicle may have to choose between a better size and a better charger match. The default puts the charger match first. This variant puts the smaller size first and uses the charger match to choose within one size.

## Follow-ups

**From the source:**

1. Add spots with EV charging. An electric car prefers a charging spot and any other car prefers a regular spot. Each one can use the other kind when its preferred kind is not available.

The code models this with `Spot(spot_id, size, has_charger)`, `Vehicle(plate, vehicle_type, is_electric)` and `free_count(size, has_charger)`.

**Example 3, charging (mine):** The lot has medium spots 1 (regular), 2 (charger) and 3 (regular). Electric car E1 receives 2, electric car E2 receives 1, gas car G1 receives 3, and gas car G2 receives None. After E1 leaves, G2 receives 2.

**Example 4, the two orders differ (mine):** The lot has spot 1 (medium, regular) and spot 2 (large, charger). An electric car receives 2 when the charger comes first, and it receives 1 when the size comes first.

**Added by me as likely next questions:**

2. How do you make the lot safe when several gates call it at once?
3. How would you support a new vehicle type or a new preference rule?
4. A gas car holds the last charger while an electric car waits. What can the design do about it?
5. How would you choose the spot nearest to the gate where the vehicle entered?

## Assumptions

1. **Names:** The source does not name the types or sizes. I chose motorcycle, car, truck and small, medium, large.
2. **One spot each:** A vehicle uses exactly one spot, and a truck does not spread over several smaller spots.
3. **Full lot:** `park` returns `None` when no free spot fits, and the lot does not change. There is no waiting line.
4. **Ties:** Equal candidates go to the lowest spot id.
5. **Default order with chargers:** Every free spot that fits is ranked by charger match, then by smaller size, then by lower id. An electric vehicle therefore takes a large charging spot before a medium regular spot.
6. **All types may be electric:** The charger rule covers motorcycles and trucks as well as cars.
7. **No moves:** A parked vehicle is never moved to another spot.
8. **Plates:** A plate is a non-blank string that is compared exactly, so "a1" and "A1" differ.
9. **Errors:** `ValueError` is raised for a blank plate, a wrong type or size, a spot id that is not a positive integer, a duplicate spot id, a second `park` for a parked plate, and `leave` for a plate that is not parked. A failed call does not change the lot.
10. **No spots:** An empty lot is valid, and every `park` call on it returns `None`.
11. **Out of scope:** Tickets, fees, time and charging sessions are not modeled.
