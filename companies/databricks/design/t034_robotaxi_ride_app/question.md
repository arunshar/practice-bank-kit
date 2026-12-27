# t034: Ride-hailing app for self-driving cars

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round not shown | reported month not shown | difficulty medium | mentions 1 | frequency single report

**Tags shown:** product design, location, system design.

**Source:** a reported Databricks interview (month not shown). Only a short summary was visible, and the listing links no discussions. Everything marked "ours" was added for this bank.

## Problem

Design an app that lets people ride in self-driving cars. Waymo is the reference product. The app faces the rider, so the answer must cover what the rider sees as well as the backend.

The summary names four jobs:

1. **Request:** A rider asks for a ride.
2. **Match:** The system picks a vehicle for the rider.
3. **Track:** The rider follows the trip.
4. **Lifecycle and edge cases:** The system moves the trip through its stages and handles what goes wrong.

The car has no human driver. Nobody in it can accept an offer, phone a late rider, choose a new place to stop or notice a bag on the seat. The design has to say who or what does each of those jobs. (This paragraph is ours.)

## Examples

The source gives no examples. These cases are ours, and they fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| Normal trip | The rider requests, a car arrives, the rider boards, presses Start and gets out at the destination. | There is one trip, one car and one charge. |
| Repeated tap | The phone loses signal and sends the same request twice. | Only one trip exists, and both responses return it. |
| Two riders, one car | Two riders are matched to car `v7` at the same moment. | One rider gets `v7`. The other gets a different car or keeps waiting. |
| Car drops out | Car `v7` reports a sensor fault on the way to the pickup. | The same trip gets a new car. The price stays the same, and the rider sees the new arrival time. |
| No-show | The car waits at the pickup spot, and nobody comes before the limit. | The trip ends as a no-show, and the car is released. |
| Lost connection | The car loses its network link with the rider on board. | The car continues safely. The app says that the position is old, and the trip is not given to another car. |

## Constraints

- The summary gives no fleet size, number of cities, latency target or price rule. Ask for each one, or state your own.
- The product is for riders. Tools for fleet operators matter only where the trip depends on them.
- The round length is not shown. The other reported design rounds that show a length are 60 minutes long.

## Variants

No variant was reported. These three are ours, for practice:

- **Product round:** The interviewer drops most of the scaling and spends the time on screens, states and messages to the rider.
- **Backend round:** The interviewer takes the app as given and asks about matching, commands to cars and consistency.
- **Mixed fleet:** Some vehicles have human drivers, so an offer step comes back for those vehicles only.

## Follow-ups

No follow-up was reported. The questions below are ours:

1. What changes when there is no human driver?
2. How do you make sure that a car never serves two trips?
3. The car loses its connection before the pickup. What happens? What if the rider is already inside?
4. How does the rider find and open the right car?
5. The car cannot stop at the chosen pickup spot. What does the rider see?
6. The rider cancels just as the car arrives. Who wins?
7. The rider changes the destination during the trip. What do you check?
8. How do you decide that a car can take its next rider?
9. Demand is twice what the fleet can carry. What do you do?
10. A whole area becomes unsafe because of a flood. How do you react?
11. How would you add scheduled rides?
12. How would you grow from 5,000 cars to 100,000?

## Assumptions

Every number here is our choice, because the source gives none.

- **Fleet:** There are 5,000 cars in 10 metro areas. The largest area has 1,000 cars and covers 300 square km. At the peak, 10% of the cars are charging, being cleaned or under repair.
- **Trips:** The fleet completes 125,000 trips a day, or 25 per car.
- **Car time per trip:** A trip uses a car for 25 minutes. This covers 7 minutes to the pickup, 3 minutes of waiting and boarding, and 15 minutes of riding.
- **Demand:** Riders send 6 requests per second at the peak across all areas. They ask for 5 quotes per request.
- **Telemetry:** Each car sends its position and status once a second.
- **Latency:** A quote returns within 1 second at p95. A car is assigned within 5 seconds at p95 when a suitable car is free. The rider sees a car position that is less than 3 seconds old at p95.
- **Hard rules:** A car has at most one active trip, and a trip has at most one active car. A door never opens for the wrong rider.
- **Control:** The backend sends goals, such as a pickup spot. The car alone decides how to drive and when it is safe to stop. The driving software is out of scope.
- **Remote support:** Trained staff can talk to the rider and advise the car. They do not steer it.
- **Price:** The price is fixed in the quote. A card authorization is made at the request, and the charge follows the trip. The payment provider is an existing service.
- **Ride type:** One party uses the car at a time. Shared rides are out of scope, and scheduled rides are a follow-up.
- **Service area:** Each metro area has a mapped zone where cars may drive. Weather and road closures can shrink it at any time.
- **Existing services:** Maps, a routing engine with travel times and an identity service already exist.
- **Waiting limit:** A car waits 5 minutes at the pickup spot, starting when it has stopped and the rider has been told.
- **Level:** The level is untagged, so the answer is written for a mid-level to senior SWE and marks what each level adds.
