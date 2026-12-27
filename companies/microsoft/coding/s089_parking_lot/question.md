# s089: Parking lot class design

**Kind:** coding (object-oriented design) | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not given for this system, and the source says that Senior and Principal loops can include this type of round | **Round:** onsite coding or phone screen, 45 minutes | **Reported month:** Nov 2026 (last asked, for the whole object-oriented design family) | **Difficulty:** medium | **Mentions:** 1 (the family has 6 related discussions, and they are not split by system)

**Source:** a reported Microsoft interview (Nov 2026).

**What the source holds:** Only a one-line summary of this system was available. It names the three vehicle types, tiers of spots and pricing. It also says what the interviewer judges in this kind of round. The fit rule, the prices, the interface, the limits and every example below are mine.

## Problem

Design the classes for a parking lot, and implement the main part of them in code. The lot serves cars, motorcycles and trucks. Its spots come in tiers, and a stay costs money.

The interviewer expects working code, so a diagram alone is not enough. These points are judged:

- where the borders between classes, interfaces and abstract classes lie
- when you choose inheritance and when you choose composition
- whether each class has one job, and whether rules can change without edits in many places
- how you represent states, when the system has them
- how well the design takes a new requirement that arrives during the round

Write the class skeleton on an empty page first, with a target of 20 minutes. The generated blank exercise already shows the class names below.

**Concrete rules for this file:**

- The spot tiers are small, medium and large. A motorcycle fits in any tier. A car needs medium or large. A truck needs large.
- An arriving vehicle gets the smallest free tier that fits it, and the lowest spot id inside that tier.
- Each spot has a unique positive integer id and holds at most one vehicle.
- The driver gets a ticket on arrival and pays when leaving. The price is the hourly rate of the spot's tier times the number of started hours. A stay costs at least one hour.
- Time is a whole number of minutes that the caller passes in. Money is a whole number of cents.
- The rule that matches vehicles to tiers and the rule that prices a stay must both be replaceable without a change to the lot.

| Call | Result |
|---|---|
| `ParkingLot(spots, pricing, spot_policy=None)` | Creates an empty lot from `Spot(spot_id, tier)` objects and the two rules. Without a `spot_policy`, it uses `SmallestFitPolicy()`. |
| `park(vehicle, now)` | Returns a `Ticket`, or `None` when no free spot fits. |
| `fee_due(ticket_id, now)` | Returns the price if the stay ended now, and changes nothing. |
| `leave(ticket_id, now)` | Ends the stay, frees the spot and returns a `Receipt`. |
| `find_ticket(plate)` | Returns the open ticket of a plate, or `None`. |
| `free_count(tier)` | Returns the number of free spots of that tier. |

The data objects are `Vehicle(plate, vehicle_type)`, `Ticket(ticket_id, vehicle, spot, entry_minute)` and `Receipt(ticket, exit_minute, fee_cents)`. The two interfaces are:

| Interface | Method | Base implementation |
|---|---|---|
| `SpotPolicy` | `tiers_for(vehicle)` returns the usable tiers, best first | `SmallestFitPolicy()` |
| `PricingPolicy` | `fee(ticket, minutes)` returns cents | `HourlyByTierPricing(cents_per_hour)` |

## Examples

The source shows no examples, so all of these are mine. The hourly rates are 100 cents for small, 200 for medium and 400 for large.

**Example 1, assignment and price:** The lot has spots 1 (large), 2 (medium), 3 (small) and 4 (small).

| Step | Call | Result |
|---|---|---|
| 1 | park motorcycle M1 at minute 0 | spot 3 |
| 2 | park car C1 at minute 0 | spot 2 |
| 3 | park car C2 at minute 0 | spot 1 |
| 4 | park truck T1 at minute 5 | None |
| 5 | C2 leaves at minute 61 | fee 800, because two started hours in a large spot cost 2 times 400 |
| 6 | park truck T1 at minute 62 | spot 1 |

**Example 2, hour boundaries for a medium spot:**

| Minutes | 0 | 1 | 60 | 61 | 120 | 121 |
|---|---|---|---|---|---|---|
| Fee | 200 | 200 | 200 | 400 | 400 | 600 |

## Constraints

The source gives no limits. This file uses these.

- The lot has 0 to 100,000 spots, and there are up to 200,000 calls in total.
- Calls arrive one at a time from one thread.
- All state stays in memory.

## Variants

The source lists none for this system. I added these four, because each one is a likely new requirement during the round. The code covers all of them.

1. **Own tier only:** `OwnTierPolicy()` lets a vehicle use only the tier that is made for it. A motorcycle then never takes a medium spot.
2. **Price by vehicle type:** `HourlyByVehiclePricing(cents_per_hour)` charges by vehicle type, so a motorcycle in a large spot still pays the motorcycle rate.
3. **Daily maximum:** `DailyCapPricing(base, cap_cents)` limits the price of each 24-hour block, counted from the entry. It must work on top of any other pricing rule.
4. **Pay before exit:** `PayStation(lot, exit_minutes=15)` lets the driver pay first with `pay(ticket_id, now)`. The driver then has a few minutes to drive out with `leave(ticket_id, now)`. If the time runs out, the ticket counts as unpaid again, and the driver owes only the difference. `state(ticket_id, now)` returns `TicketState.UNPAID` or `TicketState.PAID`, and `amount_due(ticket_id, now)` returns the open amount.

**Example 3, daily maximum of 1000 cents in a medium spot:**

| Minutes | 0 | 240 | 300 | 301 | 1440 | 1441 | 2880 |
|---|---|---|---|---|---|---|---|
| Fee | 200 | 800 | 1000 | 1000 | 1000 | 1200 | 2000 |

**Example 4, pay before exit:** Car A enters a medium spot at minute 0. It cannot leave at minute 50 without paying. It pays 200 at minute 50 and is still paid at minute 65. At minute 66 it is unpaid again, and it pays 200 more. It leaves at minute 70, and the receipt shows 400.

The object-oriented design family also has a reported verbal version for Azure IC4. It asks for short definitions and is question s133 in this bank.

## Follow-ups

**From the source, stated for the whole family:**

1. The interviewer adds a new requirement during the round. How does the design absorb it?
2. The prompt turns into a system design question. How do the classes become services?

**Added by me as likely next questions:**

3. Why are there no `Car`, `Motorcycle` and `Truck` subclasses?
4. When do you choose an abstract class, and when an interface?
5. How do you encode the ticket states, with an enum or with state objects?
6. Several gates call the lot at once. What must change?
7. Some spots get chargers for electric cars. What changes?
8. What is your test plan?

## Assumptions

1. **Fit rule:** The source does not state it. I chose that a vehicle may use its own tier or any larger one, and that it takes exactly one spot.
2. **Tier names:** The source says only that tiers exist. I chose small, medium and large.
3. **Ties:** Equal free spots go to the lowest spot id.
4. **Full lot:** `park` returns `None` and changes nothing. There is no waiting line, and no ticket id is used up.
5. **Price rule:** The source does not state it. The base rule uses the tier of the spot, so a motorcycle in a large spot pays the large rate. Variant 2 changes this.
6. **Hour boundary:** Exactly 60 minutes is one hour, and 61 minutes is two. A stay of 0 minutes costs one hour.
7. **Day boundary:** Exactly 1440 minutes is one block. A new block starts with minute 1441, and it is priced as a new stay.
8. **Exit time:** A paid ticket is still valid when exactly `exit_minutes` have passed. It is unpaid one minute later. After that, the price covers the full stay up to now, minus what was already paid.
9. **One way out:** When a `PayStation` is used, vehicles leave only through it.
10. **Clock:** Different tickets may be handled in any time order. Within one ticket, a time before the entry or before the last payment raises `ValueError`.
11. **Ticket ids:** They start at 1, grow by 1 for each parked vehicle, and are never used again.
12. **Plates:** A plate is a non-blank string that is compared exactly, so "a1" and "A1" differ.
13. **Errors:** `ValueError` is raised for a wrong type or range, a duplicate spot id, an incomplete rate table, a plate that is already inside, a ticket that is not open, a second payment on a paid ticket, and an exit without payment. A failed call changes nothing.
14. **No moves:** A parked vehicle is never moved to another spot.
