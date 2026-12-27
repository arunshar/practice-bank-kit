# m097: Ride sharing system

**Metadata:** kind system-design | topic ML system design | roles SWE | level not stated | round onsite, second system design round | reported Sep 2026 | mentions 1 | difficulty medium (set by this bank)

**Source:** a reported Meta interview (Sep 2026).

**What was reported:** The reports give a title and three keywords, which are ride sharing, geographic index and matching. They give no requirements, numbers, examples or follow-ups. The rest of this page follows the standard form of the problem, and each added part is marked as ours.

## Problem

Design a service that connects people who need a ride with nearby drivers.

The reported keywords ask for two parts:

- The system keeps driver locations in a geographic index and can find drivers near a point.
- The system matches a ride request to a driver.

We add these actions to complete the standard problem:

- A driver can go online or offline, and the driver's phone sends its position while online.
- A rider can enter a pickup and a destination, and then see a price and an estimated pickup time.
- A rider can request the ride, and the driver can accept or decline the offer.
- Both people can follow the trip until it is completed or canceled.
- The rider is charged once after the trip.

You have 45 minutes. Explain how a location update travels through the system, how a request becomes a match, and how two riders never get the same driver.

## Examples

The source gives no example input or output. The two small cases below were made for this bank, and they only fix the expected behavior.

**Case 1: one request**

| Step | Event | Expected result |
|---|---|---|
| 1 | Drivers D1 and D2 are online near rider R1. | Both can be found by a search around R1. |
| 2 | R1 accepts a quote and requests a ride. | One trip exists, even if the phone sends the request twice. |
| 3 | The system offers the trip to D1. | D1 cannot receive another offer while this one is open. |
| 4 | D1 does not answer in time. | The offer expires, and the system offers the trip to D2. |
| 5 | D2 accepts, and then D1 sends a late accept. | D2 keeps the trip, and D1 is told that the offer has expired. |
| 6 | D2 completes the trip. | R1 is charged once, and D2 becomes available again. |

**Case 2: two requests at the same time**

The table shows pickup times in minutes.

| | D1 | D2 |
|---|---|---|
| R1 | 2 | 3 |
| R2 | 3 | 10 |

A greedy match that serves R1 first gives R1-D1 and R2-D2, for a total of 12 minutes. The best joint match is R1-D2 and R2-D1, for a total of 6 minutes.

## Constraints

The source reports no numbers. The values below are ours, and they give the design a scale to work against.

| Item | Chosen value |
|---|---|
| Ride requests | 25 million per day, of which 20 million become completed trips |
| Drivers online at peak | 2 million |
| Location update interval | every 4 seconds |
| Peak load | 3 times the daily average |
| Time from request to first driver offer | under 5 seconds at p95 |
| Active trips per driver | at most one at any moment |

## Variants

The source reports no variants. A related question in this bank, m095, lets many drivers accept one request, and then the rider picks a driver who must confirm.

## Follow-ups

The source reports no follow-ups. These are likely ones, chosen by this bank.

1. Which geographic index do you choose, and why?
2. How do you stop one driver from being assigned to two riders?
3. What happens when a driver accepts while the rider cancels?
4. How do you handle a stadium or an airport where demand jumps in one small area?
5. How do you set the price, and what happens if surge changes after the rider sees a quote?
6. What happens when the location index loses a node?
7. How would you support a shared ride with two separate riders in one car?
8. How would you detect a driver who sends false GPS positions?
9. How would you run the service in several regions?
10. How would the design change for the m095 version, where the rider picks the driver?

## Assumptions

Every choice below is ours, because the prompt leaves the point open.

1. **Meaning of ride sharing:** One rider party books one car on demand. Pooled rides are a follow-up.
2. **Who chooses:** The system picks the driver and offers the trip to one driver at a time.
3. **Offer window:** A driver has 12 seconds to answer. The system stops searching after 3 minutes and tells the rider.
4. **Price:** The rider sees an upfront price that is fixed for 5 minutes. A change of destination creates a new quote.
5. **Freshness:** A driver whose last position is more than 15 seconds old does not receive new offers.
6. **Trip length:** An average trip takes 15 minutes, plus 5 minutes for the pickup.
7. **Consistency:** Assignment, trip state and payment need strong consistency. Locations and surge may be a few seconds old.
8. **Markets:** Each metro area is one market. A driver belongs to one market at a time and changes market only while idle.
9. **External services:** Road routing, the map and the card processor exist already, and we call them through interfaces.
10. **Out of scope:** Scheduled rides, food delivery, driver onboarding, chat and ratings are left out.
11. **AI in the round:** The report labels the round as AI system design. Other reports say that AI is often not turned on, so the answer assumes that it is absent.
