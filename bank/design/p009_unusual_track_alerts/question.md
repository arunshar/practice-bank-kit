# Alert service for unusual vehicle tracks

Author: Arun Sharma

A regional road agency runs 50,000 service vehicles, such as snow plows, repair vans and street sweepers. Each active vehicle sends its position every 5 seconds. Dispatchers want an alert when a vehicle behaves in an unusual way. Examples are a long stop in a traffic lane, a route far from the planned one, or a position that jumps an impossible distance.

Design the service that receives the positions, finds unusual behavior and shows alerts to dispatchers.

## Requirements

- An alert appears within 30 seconds of the ping that completes the evidence for it.
- Pings can arrive late, twice or out of order. A vehicle can be offline for up to 2 hours and then send its stored pings.
- Dispatchers can mark an alert as useful or not useful.
- A new detection rule or model can be tested without showing its alerts to dispatchers.
- Raw pings are kept for 30 days, and alerts are kept for 2 years.
- The service must say clearly when it cannot judge a vehicle, for example when no data arrives.

## What to cover

1. State your assumptions and estimate traffic, storage and the size of live state.
2. Draw the main components and the path of one ping.
3. Explain the detection logic and the life of an alert.
4. Explain how you handle late, repeated and missing pings.
5. Estimate how many alerts dispatchers can handle, and design for that number.
6. Describe failures, monitoring and the release of a new model.

## Follow-ups

1. A storm makes 10,000 vehicles slow down at the same time. What do dispatchers see?
2. The fleet grows to 2,000,000 vehicles. Which part fails first?
3. How would you prove that the service misses few real problems?
4. Vehicle positions reveal the habits of drivers. What do you protect, and how?
