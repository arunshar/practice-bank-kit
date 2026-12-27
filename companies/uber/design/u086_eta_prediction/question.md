# u086: ETA prediction

**Metadata:** kind ml-system-design | topic ML system design | roles MLE and Applied Scientist | level not stated | round onsite ML system design | reported month not given (the ML system design item had 3 mentions in the six months before May 2026 and 0 from May to Oct 2026) | mentions 1 as a named topic | difficulty untagged

**Source:** a reported Uber interview (before May 2026, exact month unknown). The source is a trend guide. It names ETA, next to recommendation, as a topic of the MLE and Applied Scientist onsite, and it gives no further detail. Everything below that names a number or a rule follows the standard form of the problem and is marked as such.

## Problem

Design a machine learning system that predicts the estimated time of arrival (ETA).

The source contains only that topic. The standard form for a ride-hailing company is below.

1. **Pickup ETA:** Predict how long an assigned or candidate driver needs to reach the rider.
2. **Trip ETA:** Predict how long the ride takes from pickup to dropoff.
3. **Inputs:** At request time the system knows the origin, the destination, the planned route, the current traffic, the time and the location context.
4. **Consumers:** The rider app shows the ETA, the matching system ranks drivers with it, and the pricing system uses the trip duration.
5. **Output:** Each prediction has a central estimate and an upper quantile, so that a consumer can see the uncertainty.

The answer should cover labels, features, a routing baseline with a learned residual, the loss, online serving, evaluation by segment, drift and online experiments.

## Examples

The source gives no examples. These two are illustrative and were written for this bank.

**Example 1, one trip prediction:**

| Field | Value |
|---|---|
| Kind | trip |
| Local time | Friday 17:40, light rain |
| Route distance | 9.2 km |
| Routing engine estimate | 840 s |
| Model output, P50 | 935 s |
| Model output, P90 | 1,131 s |
| Actual duration, known later | 1,000 s |

The routing engine was 160 s too low. The P50 was 65 s too low, and the actual time was below the P90.

**Example 2, ranking drivers for a pickup:**

| Driver | Straight-line distance | Routing engine estimate | Model P50 |
|---|---|---|---|
| A | 0.6 km | 290 s | 340 s |
| B | 1.1 km | 230 s | 250 s |

Driver A is closer on the map, but a river lies between the driver and the rider. Driver B should rank first.

## Constraints

The source states no scale, latency or accuracy target. These are the working targets of the standard form.

- The system serves 30 million trips per day in many cities.
- A single ETA returns within 50 ms at p99, and a batch of 20 candidate drivers returns within 100 ms at p99.
- Traffic data is at most 2 minutes old in normal operation.
- The service always returns an ETA. It falls back to a simpler estimate when the model or the live traffic is missing.
- Every feature must be known at prediction time.

## Variants

- **Food delivery ETA:** The total adds the restaurant preparation time, the courier assignment and pickup, the travel and the handoff at the door.
- **Live ETA during a trip:** The system predicts the remaining time and refreshes it as the vehicle moves.
- **Matching only:** The system ranks many drivers for one rider, so batch speed and unbiased ranking matter more than the displayed text.

These variants belong to the standard form. The source does not name them.

## Follow-ups

The source lists no follow-up for this topic. It says that Uber interviewers often add scale and edge cases in the middle of a design round. Prepare for these standard ones.

1. Why should the model learn a residual, when it could predict the ETA directly?
2. Which loss do you use, and why might the rider app, matching and pricing want different numbers?
3. Can you add the P90 of the pickup and the P90 of the trip to get the P90 of the total?
4. How do cancelled trips affect the labels?
5. Matching always picks the driver with the lowest predicted ETA. What does that do to the error?
6. Offline error improves, but the online metric does not. What do you check?
7. How do you run the A/B test when all riders share the same drivers?
8. A stadium event or a sudden road closure breaks the predictions. What happens?
9. How do you launch in a new city with little data?
10. Traffic grows by ten times. Which part fails first?

## Assumptions

- **Which ETA:** The answer designs pickup and trip ETA for rides with one shared model. Food delivery is a follow-up.
- **Who makes the route:** A routing engine already exists. It returns a route and a duration from segment speeds. This design improves its duration and does not replace it.
- **Definition of pickup time:** It starts when the driver accepts and ends when the driver arrives at the pickup point. Rider boarding time is a separate quantity.
- **Definition of trip time:** It starts when the trip starts and ends at dropoff. Trips whose destination changes, or that gain a stop, are removed from training and counted.
- **Scale:** 30 million trips per day is a round interview number. It is not a figure from the source or from Uber.
- **Output:** The model returns P50, P90 and a mean, because the consumers need different statistics.
- **Unit:** All times are in seconds inside the system. The app rounds to minutes.
- **Privacy:** Location traces are sensitive. The model uses no driver or rider identity as a feature.
