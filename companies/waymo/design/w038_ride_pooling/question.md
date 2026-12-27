# w038: Shared-ride system in real time

**Metadata:** kind system-design, topic ML system design, roles SWE, level not stated, round onsite design, reported Aug 2026, difficulty not stated, mentions 1.

**Source:** a reported Waymo interview (Aug 2026). The candidate's own report gives the design task in one line, and the candidate felt that the design round went poorly. The requirements below come from the page's longer version of that line.

## Problem

Design the backend of a ride-pooling service that works in real time. Several riders who do not know each other can be in the same vehicle. A driver who already has a trip under way can be given another rider whose journey fits.

The system has to do the following:

- **Take requests:** A rider sends a pickup point, a destination, the number of people in the party and the longest wait they will accept.
- **Match:** The system pairs each request with a suitable driver, who may be free or may already be running a pooled trip.
- **Insert into a route:** Adding a rider changes the stop list of a vehicle. The new list must respect the number of seats, every rider's wait limit and every rider's detour limit.
- **Keep people informed:** Drivers and riders see current arrival times, the order of pickups and drop-offs, and the status of the trip.
- **Absorb change:** Vehicle positions arrive all the time. Riders cancel, and drivers or riders run late.
- **Be fast and correct:** Matching stays quick for a whole city, and a request never ends up assigned twice.

## Examples

The source shows no examples.

## Constraints

The source gives no numbers for city size, request rate, latency, seats or detour. Ask for them, or state your own before you design.

## Variants

No variants are reported.

## Follow-ups

The source lists these areas for discussion:

1. Which features, quality goals and business limits matter most?
2. What are the APIs, the main entities and their state machines?
3. What are the main components, and where does each kind of data live?
4. How do you match requests and insert stops into a route?
5. How do location updates and notifications flow, and how do you keep the views consistent?
6. How does the system scale, survive faults and get monitored?

The source's topic tags also name geospatial indexing, route planning, distributed consistency and event-driven architecture. Its hint and solution were not visible.

These extra follow-ups are ours, for practice:

7. What changes when the vehicle has no human driver?
8. How would you match two new requests to the same vehicle in one round?
9. How do you show that a new matching policy is better?

## Assumptions

Every number here is our choice, because the source gives none.

- **City:** One large metro area of 1,500 km² has 25,000 vehicles online and 20 new requests per second at peak. The design must survive three times that request rate.
- **Vehicle:** Each vehicle has 4 rider seats, and a plan holds at most 8 remaining stops.
- **Wait limit:** The rider's longest wait runs from the request time to the arrival of the vehicle at the pickup.
- **Detour limit:** Time on board may exceed the direct drive time by at most 10 minutes or 50 percent of the direct time, whichever is smaller.
- **Matching latency:** The 95th percentile is 5 seconds from request to a proposed match, when a feasible vehicle exists.
- **Driver consent:** A free driver accepts or declines an offer within 10 seconds. A driver on a pooled trip has agreed in advance to receive compatible riders, so an insertion needs no second approval.
- **No duplicate assignment:** A request has at most one active vehicle at any time. It can move to a new vehicle only after the old assignment is ended in the same transaction.
- **Out of scope:** We leave out scheduled rides, transfers between vehicles, payment and price setting.
- **Maps:** A routing service that returns travel times between many points already exists.
