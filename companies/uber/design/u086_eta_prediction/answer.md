# u086: ETA prediction, design answer

All scale figures are assumptions for the interview. The source gives none.

**Short version:** Let the routing engine produce a physical estimate, and train one model to correct it. The model predicts quantiles and a mean of the correction. The model scores a request in a few milliseconds from memory, and the service falls back to the routing estimate. Judge it by error and bias per segment offline, and by switchback experiments online.

## **Clarify:**

I would ask these questions and state a default for each one.

- **Which arrival?** I take pickup ETA and trip ETA for rides. Food delivery adds preparation time and comes later.
- **Who uses the number?** I assume three consumers: the rider app, matching and upfront pricing. This choice drives the loss.
- **Does a routing engine exist?** I assume yes, with segment speeds from live traffic.
- **What does a mistake cost?** I assume that a late arrival hurts a rider more than an early one. Matching and pricing want an estimate without bias.
- **What are the targets?** I assume p99 below 50 ms for one ETA, and at least a 10% lower mean absolute error than the routing engine before launch.

**Framing:** This is a regression problem with uncertainty. The unit is one (origin, destination, departure time, route) request. For a routing estimate `b` and an actual duration `y`, both in seconds, the target is:

```text
r = log((y + 60) / (b + 60))
y_hat = max(0, (b + 60) * exp(r_hat) - 60)
```

The log ratio makes a 10% error on a short trip and on a long trip similar in size. The 60-second offset stops very short pickups from producing extreme ratios.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Rider app predictions | 30M trips x 4 app sessions per trip x 10 predictions | 1.2B per day |
| Matching predictions | 30M trips x 20 drivers x 2 rounds | 1.2B per day |
| Live trip refreshes | 30M trips x 20 active minutes x 2 per minute | 1.2B per day |
| Average load | 3.6B / 86,400 s | about 41,700 per second |
| Peak load | 3 x average | about 125,000 per second |
| Location pings | 1.5M online drivers / one ping per 4 s | 375,000 per second |
| Raw ping volume | 375,000 x 100 bytes x 86,400 s | about 3.2 TB per day |
| Live speeds in memory | 200M directed segments x 8 bytes | 1.6 GB |
| Weekly speed profile | 200M x 672 quarter-hour bins x 2 bytes | about 269 GB |
| Training rows, 90 days | 2.7B trips x 2 labels (pickup, trip) x 5% sample | 270M |
| Training matrix | 270M x 200 features x 4 bytes | 216 GB |

- **Model compute:** If one core scores 2,000 rows per second in batches, the peak needs 125,000 / 2,000 = 63 cores. With twice the headroom it needs about 126 cores.
- **Routing compute:** If one route takes 1 ms of core time, the peak needs 125 cores, or 250 with headroom. Routing costs more than the model here, so I optimize routing first.
- **Speed profile:** The full weekly profile is too large for each server. I keep exact profiles for the busiest 10% of segments (about 27 GB, sharded by region). Other segments use an average for their road class and area.

Both per-core rates are guesses. I would measure them before I size the fleet.

## **API:**

```text
POST /v1/eta:batch
{
  "request_id": "abc",
  "kind": "PICKUP" | "TRIP",
  "consumer": "RIDER_APP" | "MATCHING" | "PRICING",
  "departure_time": "2026-06-05T17:40:00-05:00",
  "product": "standard",
  "legs": [ {"leg_id": "d1", "origin": [lat, lon], "destination": [lat, lon]} ]
}

200 OK
{
  "model_version": "eta-42",
  "results": [
    {"leg_id": "d1", "route_id": "r9", "distance_m": 9200, "route_seconds": 840,
     "p50": 935, "p90": 1131, "mean": 945,
     "source": "MODEL" | "ROUTE_ONLY" | "HISTORICAL",
     "traffic_age_s": 45}
  ]
}
```

- The call is read-only, so a client may retry it safely.
- The `source` field tells a consumer that it received a fallback. Matching can then widen its search or lower its confidence.
- A streaming channel sends live trip updates. It sends a new value only when the change is large enough to matter to the rider.

## **Data model:**

| Store | Key | Content | Technology type |
|---|---|---|---|
| Road graph | segment id, map version | length, class, speed limit, turn costs | memory-mapped file, one per region |
| Live speeds | segment id | speed, sample count, updated time | in-memory store, replaced every minute |
| Speed profile | segment id, week bin | typical speed and spread | read-optimized files |
| Area features | geo cell, time | demand, supply, recent model error | online feature store |
| Prediction log | request id, leg id | features used, route, outputs, model version | append-only log, then a data lake table |
| Outcome table | trip id | accept, arrive, start and end times, status | data lake table |

**Labels:** A daily job joins the prediction log to the outcome table for training. A streaming join does the same within minutes, and it feeds the recent-error feature and the alerts.

- **Pickup label:** It is the arrival time minus the accept time. A driver can tap "arrived" early, so I check the tap against the location trace and use the first stable entry into the pickup area.
- **Trip label:** It is the end time minus the start time.
- **Removed rows:** I remove trips with an added stop, a changed destination or a broken trace. I report the removed share for each city, because a rising share is a data problem.
- **Cancelled trips:** A trip that ends before arrival has no full label. Long pickups are cancelled more often, so dropping them biases the model low. I keep the elapsed time as a lower bound (a right-censored label), or I weight completed trips by the inverse of their estimated completion probability.
- **No leakage:** I train on the features logged at prediction time. The actual route and later traffic are never inputs.

**Features:**

| Group | Examples | Freshness |
|---|---|---|
| Route | baseline duration, distance, share by road class, turns, signals, bridges | per request |
| Traffic | route speed divided by typical speed, share of route with live data, traffic age | 1 to 2 minutes |
| Time | minute of the week in local time, holiday flag | per request |
| Place | geo cells of origin and destination at two sizes, airport or venue flag | static |
| Context | rain, snow, event nearby, local demand and supply | 5 to 15 minutes |
| Recent error | median residual in the origin area over the last 30 minutes | 5 minutes |
| Request | kind, product, consumer region | per request |

I hash each geo cell at several resolutions, so a cell with little data can borrow strength from the larger cell around it. I leave out driver and rider identity for privacy and fairness.

## **Architecture:**

```text
 ONLINE PATH
 app / matching / pricing
          |
          v
   +-------------+     +----------------+     +------------------+
   | ETA service |---->| Routing engine |<----| Live speeds +    |
   | (batching,  |     | (route, b)     |     | speed profile    |
   |  fallback)  |     +----------------+     +------------------+
   |             |                                     ^
   |             |---->  Online feature store          |
   |             |---->  Residual model (in process)   |
   +-------------+                                     |
          |                                            |
          | prediction log                             |
          v                                            |
 NEAR-REAL-TIME PATH                                   |
 driver pings -> stream -> map matching -> speeds per segment (1 min)
                                 |
                                 +-> recent error per area (5 min)
 OFFLINE PATH
 prediction log + outcomes -> label join -> data checks -> training
     -> offline gate -> model registry -> shadow -> switchback -> ramp
```

**Request flow:**

1. The service snaps the origins and destinations to the road graph.
2. The routing engine returns a route and a baseline `b` for each leg. For 20 drivers and one rider, one backward search from the pickup point serves all legs.
3. The service reads area features in one batched call.
4. The model scores all legs in one batch and returns P50, P90 and the mean.
5. The service clips impossible values, picks the statistic for the consumer, logs the inputs and returns.

**Latency budget at p99 for one ETA:** snapping takes 5 ms, routing 20 ms, features 8 ms, the model 5 ms, and network plus overhead 12 ms. The total is 50 ms. A batch of 20 drivers shares one backward search and one model call, so its budget is 100 ms.

## **Deep dives:**

### 1. Baselines, model and loss

I would build these in order and move on only when the next one wins on held-out weeks.

1. **Routing engine alone:** This is the number to beat. It adds segment times along the route.
2. **Correction table:** It multiplies `b` by the median ratio for the city, hour and kind. It exposes simple bias in a day of work.
3. **Gradient boosted trees on `r`:** This is a strong first launch. It handles mixed features and trains quickly.
4. **Small neural network on `r`:** It uses embeddings for geo cells and for bucketed numeric features, a light interaction layer and separate heads. One model can cover all cities and both kinds. Uber engineers have publicly described a similar residual design. I recall this from general knowledge, so I would not quote its details.

**Why a residual:** The routing engine already knows the map and current speeds. The model only learns what the engine misses, such as pickup friction, parking, signals and driver behavior. It also gives a safe fallback, because a zero correction is still a usable ETA.

**Loss:** The quantile heads use pinball loss. For an error `u = r - r_hat` and quantile `tau`, the loss is `max(tau * u, (tau - 1) * u)`. Quantiles survive the exponential transform, because it always increases. A mean does not, so the mean head is trained on the error measured in seconds, with a squared or Huber loss. Huber loss resists outliers, but it can bias the mean, so I check that bias on held-out data.

**No crossing:** The network predicts P50, then adds `softplus(d)` to get P90. The P90 can therefore never be below the P50.

**Worked example:** The baseline is 840 s, and the heads return 0.10 for P50 and 0.28 for P90.

```text
P50 = 900 * exp(0.10) - 60 = 935 s
P90 = 900 * exp(0.28) - 60 = 1131 s
```

**Which number each consumer gets:** Suppose one late minute costs `c_late`, and one early minute costs `c_early`. The best single quantile is `c_late / (c_late + c_early)`. If late is three times as costly, that is 3 / 4, or P75. The app can show a value near that quantile, or a range. Pricing needs the mean, because errors must cancel over many trips. Matching also uses the mean, because it minimizes total waiting time.

### 2. Calibration

A P90 is useful only if about 90% of trips finish before it. I check this coverage for each city, hour and distance band. When a segment is off, I use a recent holdout set to compute a small shift that restores its coverage (conformal calibration). The guarantee assumes that the holdout resembles today's traffic, so I refresh it daily and keep monitoring coverage.

### 3. Selection bias in matching

Matching picks the lowest prediction out of many candidates. The chosen driver is then likely to be one whose ETA was predicted too low. Assume 20 drivers have the same true ETA and independent normal errors with a standard deviation of 60 s. The lowest prediction is on average about 1.87 x 60 = 112 s too low.

- I measure bias on chosen drivers separately from bias on random candidates.
- A second model call with the same inputs would repeat the same error. For the chosen driver, I therefore add a correction that is fitted on past chosen drivers, and I display the corrected value.
- I lower the variance with better pickup features, since a smaller error directly shrinks this bias.
- Labels exist only for chosen drivers. A small random swap between near-equal drivers gives cleaner data at a low cost.

### 4. Offline evaluation

- **Split:** I train on past weeks and test on later weeks. A random split leaks the traffic of a given evening into both sets.
- **Metrics:** I report mean absolute error, P90 of the absolute error, signed bias, pinball loss, P90 coverage and the share of arrivals more than 3 minutes late.
- **Segments:** I report by city, kind, hour, distance band, airport, weather and data density. An average can hide a bad result for short pickups.
- **Gate:** A new model must beat the live one overall. It must not make any large segment worse by more than an agreed margin, such as 2%.

### 5. Online evaluation

- **Shadow mode:** The new model scores live traffic without affecting users. I compare feature values, latency and error.
- **Switchback test:** Riders in one area share drivers, so a rider-level split lets one group affect the other. I switch a whole city between models in time windows, in a random order. I drop the first minutes of each window and compute errors at the window level.
- **Primary metrics:** I use late arrival rate, cancellations after a match and completed trips per request.
- **Guardrails:** I use driver idle time, pricing loss, support contacts and service latency.
- **A caution:** An honest and longer ETA can reduce requests in the short term. I decide before the test how to weigh that against fewer cancellations and better retention.

### 6. Feedback loops and safety

- **Behavior loop:** The displayed ETA changes who requests and who cancels, and this changes the next training set. I log the shown value and keep a small stable holdout on an older model.
- **Routing loop:** If many vehicles are sent to the same fast road, the road slows down. Live speeds correct this with a delay, and the router can spread load over near-equal routes.
- **Road safety:** The baseline caps speeds at the legal limit. An ETA must never become a target that penalizes a driver, because that rewards speeding.
- **Fairness:** I check error and bias by neighborhood and for accessible vehicles, where boarding and pickup take longer.
- **Privacy:** Raw traces have short retention and strict access. Training tables hold segment-level data without identities.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Residual on a routing engine | Accurate early, safe fallback | Depends on engine changes | No engine exists |
| One global model | Shares data across cities, simple to run | A city can regress | One city differs strongly and has enough data |
| Trees first | Quick to build and explain | Weak on large ID features | The network wins by a clear margin |
| Model in the service process | No extra network hop | Model and service deploy together | The model needs special hardware |
| Route per request | Fresh result | Highest compute cost | Peak load, then short caching of popular routes |
| Quantiles and a mean | Each consumer gets the right number | More heads to monitor | Only one consumer exists |

A routing engine release changes `b`, so it can break the residual model without any model change. I version the pair together and retrain or recalibrate before the engine ships.

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Model times out | Timeout rate | Return `b` times the correction table |
| Routing engine down | Error rate | Use distance and historical speed between the two areas |
| Live traffic stale | Traffic age above 5 minutes | Use the weekly profile and mark the source |
| Road closed or stadium event | Recent area error jumps | Recent-error feature reacts, and an operator can close the segment |
| Online and offline features differ | Compare logged and recomputed values | Block the release and fix the pipeline |
| Slow drift | Weekly error and coverage by segment | Retrain daily or weekly, and recalibrate daily |
| Bad model release | Error and cancellation alarms in the ramp | Roll back to the earlier version within minutes |

Labels arrive minutes after a trip, so error monitoring is almost live. I alert on signed bias as well as on absolute error, because bias shifts first when a whole city slows down. Alerts compare against the same hour of earlier weeks.

## **Follow-ups:**

1. **Why a residual?** It uses the map knowledge that the engine already has. It needs less data and gives a safe fallback. The cost is the coupling to engine releases.
2. **Why different numbers?** The app has unequal costs for late and early, so it wants a quantile. Pricing and matching want a mean.
3. **Can P90 values be added?** No. Only means add. If the two legs are not perfectly dependent, the sum of the two P90 values usually overstates the P90 of the total. I train a separate head on the total time, or I sample both legs jointly.
4. **What about cancellations?** They are not random, because long waits cause them. I treat them as censored labels or reweight the completed trips, then check the bias on long pickups.
5. **What does picking the lowest ETA do?** It selects optimistic errors. Deep dive 3 gives the size and the fixes.
6. **Offline is better but online is flat. Why?** I check feature mismatch first, then selection bias, then whether rounding to minutes hides the gain. I also check whether the improved segments carry any traffic and whether the test had enough power.
7. **How do you test with shared drivers?** I use a switchback over city and time windows. Window length must exceed the time that a supply effect lasts.
8. **What about sudden events?** Live speeds see the slowdown within minutes. The recent-error feature raises nearby ETAs. The P90 should widen, and the app can show a range.
9. **How do you launch a new city?** I start with the routing engine plus the global model. Unknown cells fall back to larger cells, road class and time features. I widen the P90 until local coverage is known, and I recalibrate as trips arrive.
10. **What fails first at ten times the load?** Routing does. I use a precomputed road hierarchy with a fast traffic update, and one-to-many searches for matching. I also cache by origin cell, destination cell and minute. Matching can filter candidates by a cheap estimate and send only the best few to the full path.
11. **How do you handle live trips?** I predict the remaining time from the current position. I smooth small changes so the number does not jump, and I show large changes at once.
12. **How do you extend it to food delivery?** The courier travels while the kitchen cooks. The handover happens at the later of food ready and courier arrival, so I model both distributions and take the maximum of joint samples. Then I add travel and door handoff.

## **What a strong answer shows at each level:**

- **Mid level (L4):** The candidate defines pickup and trip time clearly. They start from a routing baseline, choose sensible features, avoid leakage and use a time-based split.
- **Senior (L5):** The candidate also ties the loss to each consumer and handles cancelled trips. They give a latency budget with fallbacks and explain why a switchback test is needed.
- **Senior with wider scope (L5a):** The candidate also finds the selection bias in matching, versions the router with the model and plans calibration, drift alerts and a staged launch.
- **Staff (L6):** The candidate treats ETA as a platform with several consumers. They set ownership and contracts between maps, matching and pricing, and they order the investments by business effect. They also raise the behavior loops and road safety without a prompt.

The source does not give a grading guide for this topic, so these levels are a coaching estimate.
