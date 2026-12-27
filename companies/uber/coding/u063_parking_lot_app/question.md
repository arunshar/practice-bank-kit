# u063: React parking lot app

- **Kind:** coding, asked as a front-end build
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** not given
- **Roles:** frontend or full-stack SWE
- **Level:** not given
- **Round:** onsite coding, the second coding round
- **Reported month:** May 2026
- **Mentions:** 1
- **Source:** a reported Uber interview (May 2026)

**What the source holds:** The page gives the full list of requirements. It has no examples, no size limits and no solution, and it gives no hint. The Python interface, the names, the limits and all the examples below are mine.

## Problem

Build a small app in React that manages a parking lot. The data lives in memory, and there is no backend.

**The lot:** It has F floors with S spots on each floor. You choose a numbering scheme for the spots, and the number of a spot must never change.

**What the user can do:**

- Type a license plate and pick a vehicle type. There must be at least two types.
- Click Park to receive a spot. You decide how the app picks the spot.
- Click Leave to free the spot.

**What the page shows:**

- The page shows how many spots are taken and free on each floor. Counts per vehicle type earn extra credit.
- A list or grid shows every spot with its status, plate and vehicle type.
- An error appears when the lot is full, when the plate is already parked, and when the input is not valid.

**What you must explain:**

- Say how the state is shared between components, for example with Context or a reducer.
- Every operation must be atomic. Quick repeated clicks must never give out one spot twice or give one vehicle two spots.

Use function components and Hooks. Present the component breakdown and the core code. Styling is optional, but the buttons must work.

**Python version for the drill:** The tests cover the rules behind the screen, without React. Write the components separately.

| Call | Result |
|---|---|
| `create_lot(floors, spots_per_floor)` | Returns an empty `LotState`. |
| `next_state(state, action)` | Returns the state after a `Park`, `Leave` or `Dismiss` action. The given state stays unchanged. |
| `normalize_plate(raw)` | Returns the stored form of a plate, or `None` when it is not valid. |
| `spot_rows(state)` | Returns one `SpotRow(spot_id, floor, number, plate, vehicle_type)` for every spot. |
| `floor_stats(state)` | Returns one `FloorStats(floor, total, occupied, free, by_type)` for every floor. |

The actions are `Park(plate, vehicle_type, at_ms)`, `Leave(plate, at_ms)` and `Dismiss()`. A `LotState` has the fields `vehicles`, `error`, `assigned_spot` and `receipt`. The last three describe only the latest action.

## Examples

All examples are mine, because the source shows none.

**Example 1, fill the lot:** The lot has 2 floors with 2 spots each.

| Step | Action | Result |
|---|---|---|
| 1 | Park abc-123, car | F1-S1 |
| 2 | Park M 7, motorcycle | F1-S2 |
| 3 | Park ABC123, truck | error `duplicate_plate` |
| 4 | Park T1, truck | F2-S1 |
| 5 | Park C2, car | F2-S2 |
| 6 | Park C3, car | error `lot_full` |
| 7 | Leave m7 | F1-S2 becomes free |
| 8 | Park C3, car | F1-S2 |

**Example 2, two fast clicks:** The lot has 1 floor with 3 spots. The user clicks Park twice for A1 before the page updates. A1 holds only F1-S1, and the second click gives `duplicate_plate`. When the two clicks carry A1 and B1, the vehicles get F1-S1 and F1-S2.

**Example 3, counts:** The lot has 2 floors with 2 spots each. Car A, truck B and car C park in that order. Floor 1 has 2 taken and 0 free, with 1 car and 1 truck. Floor 2 has 1 taken and 1 free, with 1 car.

## Constraints

- Use React with function components and Hooks. This comes from the source.
- Keep all data in memory, with no backend. This also comes from the source.
- The source gives no sizes. This file uses 1 to 10,000 spots in total, on 1 or more floors.

## Variants

The source lists these three as optional extras.

1. **Search by plate:** `search_by_plate(state, query)` returns the taken spots whose plate contains the query.
2. **Price from entry and exit times:** `fee_cents(vehicle_type, duration_ms)` returns the price of a stay. An accepted `Leave` puts a `Receipt(plate, spot_id, duration_ms, fee_cents)` in the state.
3. **Saving in localStorage:** `save_lot(state)` returns text, and `load_lot(text, floors, spots_per_floor)` rebuilds the lot from it.

**Example 4, a fee (mine):** Car A1 parks at time 1000 ms and leaves one hour and one millisecond later. The car rate is 300 cents per hour, so the fee is 600 cents.

## Follow-ups

**From the source, as parts of the task:**

1. How is the state organized across the components?
2. How do you make sure that quick clicks cannot allocate twice?

**Added by me as likely next questions:**

3. What changes when two browser tabs show the same lot?
4. What changes when several gates share one backend?
5. How would you support spots of different sizes?
6. How do you keep the page fast with 10,000 spots or more?
7. How would you test the app?

## Assumptions

1. **Numbering:** Floors and spots count from 1. The id is `F<floor>-S<number>`, such as F2-S11.
2. **Choosing a spot:** Every spot fits every vehicle type. A vehicle gets the free spot on the lowest floor, and the lowest number on that floor.
3. **Vehicle types:** The types are `car`, `motorcycle` and `truck`, spelled exactly so.
4. **Plates:** Spaces and hyphens are removed, and letters become upper case. The result must have 1 to 10 characters. Each one is a letter of any script or a digit from 0 to 9.
5. **Leave:** The user leaves by plate. A Leave button in the grid sends the plate of that spot.
6. **Error codes:** The codes are `invalid_plate`, `invalid_type`, `duplicate_plate`, `lot_full` and `not_parked`. The checks for Park run in that order, without the last one. A rejected action changes no spot.
7. **Messages:** Every action replaces the message of the action before it. `Dismiss` only clears the message.
8. **Time:** The action carries the time as whole milliseconds, 0 or more.
9. **Programmer errors:** An unknown action, a bad time or a lot size below 1 raises `ValueError`.
10. **Fees:** A car costs 300, a motorcycle 150 and a truck 500 cents per hour. Every started hour is charged. A stay of 0 ms costs 0, exactly one hour costs one hour, and one millisecond more costs two hours.
11. **Clock:** A device clock can move backwards. A stay that would be negative counts as 0 ms, so the vehicle can still leave.
12. **Search:** Case, spaces and hyphens in the query do not matter. An empty query matches every parked vehicle.
13. **Saved data:** `load_lot` accepts the text only as a whole. Text that is missing or broken, or that belongs to another lot size, gives an empty lot. Messages are not saved.
