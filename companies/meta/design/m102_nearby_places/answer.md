# m102 answer: Recommend nearby places

**Short version:** Define success as a useful action or a visit, and use clicks only as a supporting signal. Fetch candidates from a spatial index, score them for the user, rank about 200 with a multi-task model, and re-rank for open status, variety and safety. The client refetches when the user has moved a meaningful distance, and the server recomputes distance on every request.

**Plan for 45 minutes:** Spend 5 minutes on scope and 8 on metrics and labels. Spend 8 on features, 5 on scale and the API, and 8 on the serving path. Use the last 11 for freshness, the A/B test and questions. Reports say that metrics and features get the most probing, so they come before the model.

**How to read the numbers:** The source gives no scale. Every traffic, hardware and latency figure below is an assumption or follows from one.

**Clarify:**

| Question for the interviewer | Default if there is no preference |
|---|---|
| Are the items shops, venues or both? | Both share one pipeline, and venues are the main case. |
| What does the user express as intent? | A category chip, a short text or nothing. |
| What is the business goal? | Useful trips and contacts per user, with few complaints. |
| May we use location history? | Only for users who opted in. |
| Is paid placement included? | It is not, because ads need their own auction. |
| How fast must it be? | 250 ms of server time at p95. |

One fact shapes this design. The places mostly stay still while the query point moves, so the freshness problem sits mainly in the client and the cache. A feed recommender does not have this problem in the same form.

**Framing:** For a user, a context and a candidate place, predict the probability of several outcomes. Combine them into one value, sort by it, and then apply list-level rules.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests per day | 100M users x 2 sessions x 3 requests | 600M |
| Average load | 600M / 86,400 s | about 6,900 QPS |
| Peak load | 6,900 x 3 | about 21,000 QPS, so provision 25,000 |
| Spatial index | 200M x 32 bytes (id, position, category, flags) | 6.4 GB |
| Place embeddings | 200M x 64 dimensions x 1 byte | 12.8 GB |
| Place records | 200M x 2 KB | 400 GB |
| Light scoring | 25,000 QPS x 1,000 candidates | 25M scores per second |
| Heavy scoring | 25,000 QPS x 200 candidates | 5M scores per second |
| Heavy ranker GPUs | 5M / 100,000 per GPU / 0.6 use | about 84 GPUs |
| Impressions | 600M x 20 places | 12B rows per day |
| Impression log | 12B x 200 bytes compressed | 2.4 TB per day |

The figure of 100,000 scores per second per GPU is a placeholder that I would replace with a load test.

The index and the embeddings need about 19 GB, so one machine could hold them. I still shard by region, because query load and failure isolation need it.

**The cost of constant polling:** Suppose a session lasts 3 minutes and the app sends its position every 5 seconds. That is 36 calls per session and 7.2B per day, or about 83,000 QPS on average. It is 12 times our planned load. The client should therefore decide when a refresh is useful.

**API:**

```
POST /v1/nearby:list
{
  "request_id": "uuid",
  "location": {"lat": 44.97, "lng": -93.26, "accuracy_m": 25, "age_ms": 1200},
  "motion": "walking",
  "intent": {"category": "lunch", "text": null},
  "radius_m": null,          // null lets the server choose
  "cursor": null
}

200 OK
{
  "list_id": "uuid",
  "places": [{"place_id": 7, "lat": 0.0, "lng": 0.0, "distance_m": 250,
              "open_state": "open", "closes_at": "21:00",
              "reason": "You often save noodle places"}],
  "refresh": {"max_age_s": 60, "min_move_m": 200},
  "next_cursor": "opaque"
}

POST /v1/nearby:events       // batched impressions, clicks, saves, hides, reports
```

The location travels in the request body, because URLs often end up in access logs. The server returns the refresh rule, so we can tune it without an app release. The cursor points at a saved ranked list, so page 2 does not repeat places after the user moves. Event ids make retries safe.

**Data model:**

| Store | Key | Main fields | Notes |
|---|---|---|---|
| Place record | place_id | name, position, categories, hours, time zone, status, version | Source of truth |
| Spatial index | cell id | place_id, position, category bits, status | In memory and rebuilt from the change log |
| Place features | place_id | smoothed rates, rating counts, hourly popularity, complaint rate, embedding | Batch plus streaming updates |
| User features | user_id | category affinity, usual travel distance, embedding, recent actions | Recent actions update in seconds |
| Friend signal | user_id | place_id and friend count | Only visits shared with this viewer |
| Ranked list | list_id | ordered ids and scores | Lives for 10 minutes |
| Training log | list_id, place_id | feature values, position, propensity, model version | Holds a coarse cell in place of exact position |
| Outcome log | list_id, place_id | event type and time | Joined to the training log |

**Architecture:**

```
 Phone: location filter + refresh rule + last list on disk
   |
   v
 Gateway --> Nearby service ----> User features + friend signal
                 |
                 | 1. retrieve (about 1,000)
                 +--> Spatial index shards (cells, category bits, embeddings)
                 | 2. pre-rank (1,000 -> 200)  small model on CPU
                 | 3. rank     (200)           multi-task model on GPU
                 | 4. re-rank  (200 -> 20)     open check, variety, safety
                 v
              Response --> impression and feature log
                                    |
 Place edits --> change log --> index + feature updates
                                    |
 Client events --> stream --> outcome join --> training --> model registry
                                                               |
                                              shadow -> canary -> serving
```

**Latency budget at p95:**

| Step | Time |
|---|---|
| Gateway and checks | 10 ms |
| User features and friend signal, in parallel | 25 ms |
| Spatial retrieval | 30 ms |
| Pre-rank | 15 ms |
| Rank | 50 ms |
| Re-rank | 10 ms |
| Load display fields | 30 ms |
| Total | 170 ms, which leaves 80 ms of slack |

Step percentiles do not add exactly. The sum is a planning guide, and the whole path needs its own measurement.

**Deep dives:**

**1. Metrics:** I would present these first.

- **Primary online metric:** Successful sessions per user per week. A session succeeds when the user asks for directions, calls, messages, saves a place, or makes an attributed visit.
- **Visit coverage:** Attributed visits exist only for users who opted in. I also report the metric without visits, so a change in the opt-in rate cannot look like a product gain.
- **Supporting metrics:** Click-through rate, visit conversion, time to first useful action, and repeat use after 4 weeks.
- **Guardrails:** Complaint and hide rate, arrivals at closed places, p95 latency, battery use, and the share of exposure given to new places.
- **Reason for the primary metric:** Click-through rate can rise because of attractive photos while trips get worse. It is also a ratio, so it can rise when the product simply shows fewer items.
- **Session length:** This metric has no clear good direction. A shorter session can mean that the user found lunch faster.
- **Offline retrieval metric:** Recall at 1,000, which is the share of later useful actions whose place was in the candidate set.
- **Offline ranking metrics:** NDCG at 10 with graded gains, AUC for each task, and calibration error for each task.
- **Slices:** Dense and sparse areas, distance bands, new places, new users, walking and driving, and users without location history.
- **Data split:** Train on earlier weeks and test on later weeks. A separate set of held-out cities tests how well the model moves to new areas.

**2. Labels:** Each shown place gives one training row with four labels.

| Task | Positive label | Problem | Treatment |
|---|---|---|---|
| Click | The user opens the place page | Position and photos affect it | Position correction |
| Action | Directions, call, message or save | It is rarer | Shared layers with the click task |
| Visit | A stop at the place within 24 hours | It is late, noisy and seen for few users | Mask the loss when it cannot be observed |
| Complaint | Hide, report, or "wrong information" | It is very rare | Higher sample weight, then calibration |

- **Visit detection:** A stop lasts at least 5 minutes and matches the place outline. In a mall several places can match, so the label stores a probability for each one.
- **Missing visits:** A user without location history has an unknown label, and unknown must never become a negative. I mask that loss. Users who opted in may differ from others, so I reweight by the estimated chance of opting in and check each slice.
- **Visits without a click:** A person can read the list and simply walk there. I therefore predict visits for each impression, and I do not require a click first.
- **Cause and effect:** A visit after an impression might have happened anyway. The model learns prediction, and the A/B test measures the added visits.
- **Delay:** Training rows wait 24 hours for the visit task. Click and action heads can refresh sooner.
- **Negative sampling:** If we keep 10 percent of negatives, the raw prediction q is too high. The corrected value is p = q / (q + (1 - q) / 0.1). A q of 0.1695 maps back to 0.02.

**3. Features:**

| Group | Features | Why they help |
|---|---|---|
| Distance | log distance, travel time by mode, distance divided by the local median distance to that category | 2 km is far downtown and near in the country |
| User | category affinity, usual travel distance, price range, past dwell time by category | People differ in taste and in how far they go |
| Place | smoothed action rate, rating with count, complaint rate, age of the listing | These describe quality and trust |
| Context | local hour, weekday, minutes until closing, weather, motion mode | Coffee fits the morning, and a place closing in 5 minutes fits nobody |
| Social | number of friends who shared a visit, and how recent it was | A known person is a strong hint |
| Device | screen size, network type, location accuracy | Accuracy tells the model how far to trust distance |
| Shop | items in stock, reply time, seller trust | Marketplace shops need these |
| Crosses | intent x category, distance x motion mode, hour x category | The effect of one input depends on another |

- **Smoothing:** A place with 1 click in 2 views is not a 50 percent place. With a prior of 5 clicks in 100 views, its rate becomes (1 + 5) / (2 + 100) = 5.9 percent.
- **Matching training and serving:** I log the feature values that serving used. Recomputing them later would leak future counts into training.
- **Distance bias:** People visit close places even without our help. Distance has to be a feature, or the model will credit close places with quality they do not have.
- **Location error:** If accuracy is 500 m, exact order by distance means little. I widen the search and round the displayed distance.

**4. Retrieval and spatial index:**

| Index | Strength | Weakness | Use |
|---|---|---|---|
| Geohash grid | A prefix is a simple key for storage, caching and sharding. Updates are cheap. | Cells have a fixed size, neighbors can have different prefixes, and cells narrow toward the poles. | Moving objects and cache keys |
| Quadtree | Cells split where places are dense, so each leaf holds a similar number. | Moving points cause splits and merges, and the tree is harder to share across machines. | Mostly static places with uneven density |
| R-tree | It stores shapes such as malls and parks. | Updates cost more, and boxes can overlap. | Outlines and visit matching |

I choose a geohash grid for the first version. The places are static enough for a quadtree, but simple keys help sharding and caching. Dense cells use a finer level, which gives most of the quadtree's benefit.

A geohash of length 5 is about 4.9 km by 4.9 km at the equator. Length 6 is about 1.2 km by 0.6 km. For a 2 km radius, the options are:

- **Length 5:** A 3 x 3 block has 9 cells and covers about 216 square km. The circle covers only 12.6, so most fetched places are wasted.
- **Length 6:** The block needs 2 cells on each side horizontally and 4 vertically. That is 5 x 9 = 45 cells and about 34 square km, so far fewer places are wasted.
- **Other latitudes:** Cell width shrinks with the cosine of latitude. At 45 degrees the same circle needs 7 x 9 = 63 cells.

The service always reads the neighbor cells and then filters by true distance. A single prefix lookup would miss a place across the street when a cell edge runs along that street.

**Adaptive radius:** Start from the intent and motion mode, for example 1 km for lunch on foot. Grow the radius until at least 300 eligible places are found or a cap of 50 km is reached. Retrieval then keeps at most 1,000 places, so the scale table uses 1,000 as an upper bound. This handles sparse areas without a separate system.

**Personalized candidates:** A two-tower model gives one vector to the user with the intent and one to each place. The usual approach is approximate nearest neighbor search over all places, but a location filter then removes nearly every result. I reverse the order. The spatial filter runs first, and the vectors are compared exactly inside it. Even 50,000 local places need only 3.2M multiply-adds at 64 dimensions, which is cheap on one CPU core.

The 1,000 candidates come from a few quotas: closest, best vector match, best local quality, shared by friends, and new places. The quotas stop one source from filling the list.

**5. Model and baseline:**

1. **Baseline without learning:** Sort open places by smoothed quality x exp(-distance / d0), where d0 depends on motion mode. This ships first and stays as the fallback.
2. **Baseline with learning:** Train boosted trees on the features above. They work well on tabular data and give a fair bar for the deep model.
3. **Main ranker:** Use a multi-task network with embeddings for user, place and category. A mixture-of-experts layer lets clicks and visits share what helps and keep the rest separate.
4. **Pre-ranker:** Train a small model to copy the main ranker's order on 1,000 candidates.

I ship the deep model only if it beats the trees online by enough to pay for its GPUs.

The final value is a weighted sum. Suppose the weights are 1 for a click, 3 for an action, 10 for a visit and -20 for a complaint.

| Place | Click | Action | Visit | Complaint | Value |
|---|---|---|---|---|---|
| X | 0.12 | 0.04 | 0.03 | 0.001 | 0.12 + 0.12 + 0.30 - 0.02 = 0.52 |
| Y | 0.18 | 0.02 | 0.005 | 0.010 | 0.18 + 0.06 + 0.05 - 0.20 = 0.09 |

Y wins on clicks and loses on value. The sum is meaningful only when each probability is calibrated. The weights are a product choice, and I tune them with online tests.

**Re-ranking:** Remove closed, blocked and duplicate places. Limit repeats of one chain and category in the top 10. Keep a small number of slots for exploration, and show a reason that the data supports.

**6. Freshness on a moving phone:** Different data ages at different speeds, so each part gets its own rule.

| Data | Rule |
|---|---|
| Distance and open state | Computed on every response, and distance also on the phone |
| Closure, removal and policy blocks | Pushed to the index within 1 minute and checked again in re-rank |
| Cell candidates | Shared cache for 5 minutes, keyed by cell, category, radius band and index version |
| Ranked list | Private to the user, with a 10 minute life for paging |
| List on the phone | Good for 60 seconds or until the user has moved far enough |

**Movement rule:** Refetch when the user has moved more than the larger of 100 m and 10 percent of the search radius.

- With a 2 km radius the limit is 200 m. A walker at 1.4 m/s reaches it in about 143 seconds.
- A car at 14 m/s reaches it in about 14 seconds, which is too often. In driving mode the radius grows to 10 km, so the limit becomes 1 km and the time becomes about 71 seconds.
- The 60 second limit still applies on an open screen. It comes first for the walker and for the car in driving mode, so a 3 minute session makes about 3 requests. This matches the load estimate. The movement rule matters most for fast movement at a small radius.
- The app waits for two consistent location readings, so a GPS jump does not cause a refresh.
- The app does not reorder the list while the user is reading it. It shows a "new places here" button.

**Safe cell caching:** One cached entry serves every user in a cell, so it must cover a user at the corner. For a length 6 cell the half diagonal is about 0.7 km at the equator. A 2 km request therefore caches places within 2.7 km of the cell center, and the service trims by exact distance. The cached entry holds no personal data.

**7. A/B test:**

- **Unit:** Randomize by user. If sessions were the unit, one person could see both versions, and a visit on the next day would belong to neither.
- **Session length:** One source note suggests it as the unit. It is measured after exposure and the treatment can change it, so it is a secondary metric here.
- **Analysis:** Session metrics need the delta method or a bootstrap over users, because sessions from one user are related.
- **Size:** Assume 10 percent of users succeed and we want to detect a 1 percent relative change, which is 0.001. The rule 16 x p x (1 - p) / change^2 gives 16 x 0.09 / 0.000001 = 1.44M users per arm.
- **Length:** Run at least 2 full weeks to cover weekdays, weekends and novelty effects.
- **Interference:** If both arms compete for the same small shops, one arm can affect the other. I add a test that randomizes whole areas when capacity matters.
- **Order of rollout:** Replay on logs, shadow traffic, 1 percent, then the full test. A small long-term holdout measures the total effect.

**8. Feedback loops:** The model learns only from places it chose to show.

- Position affects clicks. I train with position as an input and fix it to one value at serving time. Map pins need their own exposure model.
- About 2 percent of traffic gets a small random change in order, and the log stores its probability. This gives cleaner data for offline replay.
- A new place borrows its first scores from its category, area and content vector. It also gets limited exploration traffic.
- I track how exposure is spread across places, so that a few winners do not take everything.

**9. Safety and privacy:**

- **Raw location:** It is used for the request and then dropped. Logs keep a coarse cell, and access is limited and audited.
- **Sensitive places:** Clinics, shelters and places of worship produce no visit labels, no friend signal and no personal reason text.
- **Friends:** A visit counts only if the friend chose to share it with this viewer. The list never shows that a friend is at a place now.
- **Minors:** Age-restricted places are removed before ranking.
- **Fraud:** Fake shops and bought reviews are handled by trust checks before ranking. New sellers start with limited exposure.
- **Fair exposure:** I compare quality and exposure across neighborhoods, because sparse data can hide good places in poorer areas.
- **Consent changes:** When a user turns off location history, their visit labels and derived features are deleted. The list still works from the current position.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Geohash grid | Simple keys and caching | Uneven load per cell | Move to a quadtree or another hierarchical grid if density hurts |
| Spatial filter before vectors | No candidates lost to filtering | It reads many places in dense areas | Use a vector index inside very dense cells |
| Shared cell cache | Less index load | Up to 5 minutes of staleness | Shorten it for events and pop-up shops |
| Movement-based refresh | Lower load and battery use | The list can lag a little | Use smaller limits in dense areas |
| Visits in the objective | Closer to real value | Late, sparse and sensitive labels | Rely on actions if visit data is too biased |
| Deep multi-task model | Learns complex patterns | GPU cost and harder debugging | Keep boosted trees if the online gain is small |

**Failure modes and monitoring:**

| Failure | How we notice | Response |
|---|---|---|
| Ranker is slow or down | p95 latency and error rate | Serve pre-rank order, then the simple baseline |
| Feature store is down | Missing-feature rate | Use defaults and place-only scores |
| Index shard is lost | Empty results by region | Read a replica, then a cached cell |
| One city overloads a shard | QPS per cell | Add replicas and split the cell |
| Location is missing or poor | Accuracy distribution | Ask for an area or use a coarse city list |
| Hours are wrong | Arrivals at closed places and reports | Lower trust in the hours and ask the owner to confirm |
| Visit labels drop after an app update | Label rate by app version | Pause visit training and keep the last good model |
| Training and serving values differ | Compare logged and recomputed features | Block the model release |
| Predictions drift | Calibration by city and hour | Recalibrate, retrain or roll back |
| Holiday or large event | Traffic and category shift | Shorten the cache life and use special hours |

I page on empty results, latency and policy failures. Slow changes such as calibration, exposure spread and complaint rate go to a daily review.

**Follow-ups:**

1. **Which metrics?** Lead with successful sessions per user. Clicks and visits explain the movement, and complaints act as a guardrail.
2. **Which features?** Begin with distance relative to the local area, intent match, open state and category affinity. Then add quality, time and friends. Run ablations to show which groups matter.
3. **Refresh or cache?** Use movement and time together. Recompute the cheap facts every time, and cache the expensive shared ones.
4. **Geohash or quadtree?** Static places with uneven density suit a quadtree. Moving points suit a hash grid, because an update removes one key and adds another. This system has static places and a moving query, so either works.
5. **A/B design?** Randomize by user, analyze by user, and add an area-level test if shops have limited capacity.
6. **Few visit labels?** Mask unknown labels, reweight the opted-in group, and lean on directions and calls for everyone else.
7. **A new place?** Use content, category and area averages, and give it a bounded number of exploration views.
8. **Crowding?** Add an occupancy feature and a cap on repeated exposure. Spread equal options across users.
9. **Rural user or moving car?** The radius grows until there are enough results. For a car, distance becomes extra travel time along the route, and places behind the car lose value.
10. **Sensitive places?** Search can still return them when the user asks. They never create labels, friend signals or personal suggestions.

**What a strong answer shows at each level:**

No level was reported for this question. The bars below are this bank's judgment.

| Level | What to show |
|---|---|
| E4 | The candidate draws a complete pipeline from cells to a ranked list. The answer has sensible features, a simple baseline, and correct offline and online metrics. It also reads neighbor cells. |
| E5 | The candidate leads the discussion and starts with metrics. Labels cover delay, position and missing visits. The refresh rule comes with arithmetic, and the A/B unit is defended. |
| E6 and above | The candidate connects the objective to product value and names what could go wrong with it. The answer covers added visits, interference, exposure across businesses, privacy limits and a staged launch. It also says what not to build first. |

For a Research Scientist, go deeper on causal effects, selection bias and evaluation from logged data. For an MLE, go deeper on feature consistency, serving cost and rollback.

**Common mistakes:**

- The candidate starts with a neural network before saying what success means.
- The candidate treats an unknown visit as a negative label.
- The candidate looks up one geohash prefix and forgets the neighbors.
- The candidate caches a personalized list under a cell key, which can leak one user's results to another.
