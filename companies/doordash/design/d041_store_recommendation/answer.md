# d041: Restaurant and store recommendation (answer)

**Main idea:** Filter by location and availability first, retrieve a few hundred stores, score them with a calibrated ranker, and then apply page rules. Predict each outcome separately and combine the predictions in a scoring step, so the business can change the trade-off without retraining.

**Suggested pacing for 60 minutes:** Spend 6 minutes on questions, 4 on scale, 5 on the pipeline drawing, 10 on data and models, 20 on serving infrastructure, 10 on evaluation and 5 on failures. The source says that interviewers steer toward infrastructure, so lead that part yourself.

**Clarify:**

- Ask which surface is in scope. This answer covers the home page and explains the changes for search and items.
- Ask for the primary goal. This answer uses completed orders per user, with delivery time and marketplace health as guardrails.
- Ask who owns the ETA. This answer reads it from an ETA service.
- Ask whether ads are in scope. This answer reserves slots and leaves the auction to the ads team.
- Ask for the peak QPS and the number of stores in range. State the assumptions below if there is no answer.
- Ask which limits are hard. Open status, delivery range, stock and legal age rules are hard. Variety and exposure are soft.

**Problem framing:** This is a ranking problem over a set that changes with place and time. For each user, context and store, the models estimate the chance of an order, the order value and the chance of cancellation. The page shows the list with the best combined utility that obeys the rules.

CTR alone is a poor goal, because it rewards attractive photos that do not lead to orders. GMV alone favors expensive stores. Retention matters most in the long run, but it is slow to measure, so check it with a long-running holdout.

**Scale:**

Only the latency range, the millions of items and the candidate count come from the prompt. All other inputs are assumptions, and compute speeds must be measured.

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests | 10M users x 4 = 40M a day, / 86,400 | 463/s average |
| Peak | 463 x 10 | 4,630/s, so design for 5,000/s |
| Stores scored | 5,000 x 500 candidates | 2.5M/s |
| Store vectors | 1M x 64 dims x 4 bytes | 256 MB |
| Item vectors | 20M x 64 x 4 bytes | 5.12 GB, or 1.28 GB in int8 |
| Remote store features | 500 x 1 KB = 500 KB a request, x 5,000/s | 2.5 GB/s, or 20 Gbit/s |
| Store features in local memory | 1M x 1 KB | 1 GB per ranker host |
| GBDT compute | 500 rows x 5 us = 2.5 ms, x 5,000/s | 12.5 busy cores, or about 31 at 40% use |
| Neural ranker compute | 500 rows x 20 us = 10 ms, x 5,000/s | 50 busy cores, or 125 at 40% use |
| Impressions | 40M x 30 stores shown | 1.2B a day |
| Feature log for shown stores | 1.2B x 1 KB | 1.2 TB a day before compression |

These numbers lead to three decisions:

1. **Keep store features inside the ranker host:** Fetching 500 remote records for every request wastes network and time, and 1 GB fits in memory.
2. **Skip ANN for stores after the location filter:** Scoring 2,000 vectors of 64 numbers takes 128,000 multiply-adds, which should take well under a millisecond. Exact search also has no recall loss. Items are different. The average is 20 items per store, so 2,000 stores hold about 40,000 items, and exact search could still work there. A large grocery store can list tens of thousands of items, so some areas hold hundreds of thousands. Plan ANN for those areas.
3. **Focus on features before the model:** Model compute is modest. Feature access and tail latency are the harder problems.

**API:**

```
POST /v1/recommendations
  {surface: "home" | "nearby" | "search", address_id | {lat, lng},
   query?, filters?, page_size, cursor?}
  -> {request_id, list_id, model_version, degraded: false,
      results: [{store_id, position, eta_range, fee, reason, is_ad, tracking_token}],
      next_cursor}

POST /v1/events        # batched, each event has a client event_id
  {events: [{event_id, type: impression|click|cart|order, tracking_token, ts}]}
```

- The user ID comes from the session and never from the body.
- The request is a POST so that a precise location stays out of URLs and access logs.
- The cursor points to a saved ordered list with a short lifetime. Page two then does not repeat stores from page one. Open status is checked again on each page.
- The signed tracking token carries the request, position and model version. This lets an order join back to its impression.

**Data model:**

| Data | Key | Store | Freshness |
|---|---|---|---|
| Store catalog | store_id | relational database, with a change stream | seconds |
| Delivery area index | geographic cell to store_ids | memory of the retrieval hosts | about 1 minute |
| Store live state (open, ETA, fee, load) | store_id | online key-value store, pushed to rankers | up to 1 minute |
| Store slow features (90-day conversion, price, rating) | store_id | offline table, copied online | daily |
| User slow features and embedding | user_id | offline table, copied online | daily |
| Session features (clicks in the last 5 minutes) | user_id | stream to key-value store | seconds |
| User and store history | user_id to map of store_id | one online record per user | minutes |
| Vectors | store_id or item_id, embedding_version | vector index | full build per model, small updates daily |
| Impression log | request_id, store_id | append-only log, then a partitioned table | minutes |

The impression log holds the position, scores, features used, model version and the probability of an exploration choice. The user and store history sits in one user record, so the cross features need no extra network calls.

**Architecture:**

```
 client
   |
   v
 gateway --> recommendation service ----------------------> fallback list
                |                                           (popular by cell)
   1. context   |--> user + session features (1 batch read)
   2. filter    |--> geo cell + open + deliverable: 1M -> ~2,000
   3. retrieve  |--> parallel channels: embedding | past stores | cuisine
                |                       popular nearby | new stores
   4. merge     |    remove repeats: -> ~500
   5. rank      |--> ranker host (store features in memory, model)
   6. re-rank   |    utility, variety, exposure, exploration
   7. ads       |--> auction runs in parallel, fills reserved slots
   v
 response + impression log
                |
                v
        event stream ----> stream jobs ----> online feature store --> rankers
                |                                   ^
                v                                   | same definitions
        warehouse --> point-in-time join --> training --> registry
                                               |             |
                                  offline checks, shadow, canary, rollout
```

**Latency budget at p99:**

| Stage | Budget |
|---|---|
| Gateway and session | 10 ms |
| User and session features | 10 ms |
| Location filter and retrieval, in parallel channels | 25 ms |
| Merge and hard filters | 5 ms |
| Feature assembly | 20 ms |
| Model scoring | 30 ms |
| Re-ranking and ads merge | 10 ms |
| Names, photos and fees | 15 ms |
| Reserve | 25 ms |
| **Total** | **150 ms** |

Adding the p99 of every stage is a planning rule and not a guarantee. It is usually cautious, because the stages are rarely slow at the same time, but a load test must confirm the total. Each call has its own deadline. If a channel is late, the service continues without it.

**Labels:**

- **Order:** The label is 1 if the user places an order with the store within 24 hours of the impression. If several impressions qualify, credit the last one.
- **Click, cart and cancellation:** These are extra tasks. Clicks are common and help the model learn from users with few orders. The cancellation task uses placed orders only, so its output is the chance of cancellation given an order. The chance of a completed order is then `p_order * (1 - p_cancel)`.
- **Real impressions only:** A store counts as shown only if it was visible on the screen. Unseen stores are not negatives.
- **Late labels:** Train on impressions that are at least 24 hours old. Cancellations and refunds can arrive later, so correct those rows afterward.
- **Rare positives:** Suppose there are 2M orders a day, which is 20% of the 10M daily users. The order rate per impression is then 2M / 1.2B = 0.17%. Keep all orders and 1% of the negatives. This gives about 2M + 12M = 14M rows a day, or 392M rows for 28 days.
- **Fix the sampling:** The model trained on sampled data predicts too high. With negative rate `w = 0.01`, convert its output `p` with `p / (p + (1 - p) / w)`.

**Features:**

- **User:** cuisine tastes, order frequency, basket size, price sensitivity and the user embedding.
- **Store:** cuisine, price range, rating with its count, conversion, popularity, preparation time and cancellation rate.
- **Context:** hour, weekday, current ETA, fee, weather, events nearby and the intent shown in this session.
- **Crosses:** affinity for this cuisine, past orders at this store, time since the last one, distance, embedding similarity, and ETA compared with nearby stores.
- **Small counts:** Smooth every rate toward a prior for the area and cuisine. One order from two views does not mean a 50% conversion rate.
- **No leakage:** Each training row uses the feature values from the moment of the request. Logging the served values is the safest method, and a point-in-time join fills in new features.

**The model and its baseline:**

1. **Baseline with no learning:** Rank open stores by smoothed local popularity for the time of day, less a distance penalty. This is also the fallback.
2. **First learned model:** Use LightGBM on tabular features, with one model for orders and one for cancellations. It trains daily, runs fast on CPUs and is easy to inspect. Logistic regression is a simpler first step if the team has no training pipeline yet.
3. **Next model:** Use a DLRM or Wide and Deep network with several outputs for click, cart, order and cancellation. Adopt it only if large ID features and sequences beat the GBDT in an online test.
4. **Learning to rank:** LambdaMART suits a case where only the order matters. This design multiplies probabilities by values and gives them to ads, so it needs calibrated outputs. A pairwise loss does not supply them by itself.

A two-tower model is a retrieval model here. Its towers meet only at the dot product, so it cannot use a cross feature such as past orders at this store. That limit makes it quick and also makes it weaker as a final ranker.

**Deep dives:**

**1. Retrieval:**

- The user tower reads history and context. The store tower reads ID, cuisine, menu text, price and area. Store vectors are computed offline, and the user vector is computed per request.
- Train with in-batch negatives. Popular stores appear in batches too often as negatives, so subtract the log of each store's sampling probability from its score.
- Add hard negatives from the same area. Without them, the model learns to separate cities, which the location filter already does.
- Give each channel a quota, for example 250 from embeddings, 50 from past stores, 100 from cuisine, 150 from popular nearby and 50 from new stores. These 600 become about 500 after repeats are removed.
- Collaborative filtering is covered in two places. The towers learn from the orders of similar users, and the past-stores channel can also return stores that the same customers tend to order from.
- For items in large areas, use an ANN index such as ScaNN, FAISS or Vespa. Split it by region and apply availability inside the search. Filtering only after the search can leave too few results. Add an exact scan for small filtered sets.
- Version the towers and the index together. A new user tower with an old store index gives meaningless scores. Build the new index beside the old one and switch both at once.

**2. Combining conversion and delivery time:**

The simple formula is `score = p_convert - lambda * etd`. Lambda is the conversion that the business gives up to save one minute.

| Store | p(order) | ETA | lambda = 0.0003 | lambda = 0.001 |
|---|---|---|---|---|
| A | 0.120 | 45 min | 0.1065 | 0.0750 |
| B | 0.110 | 25 min | 0.1025 | 0.0850 |

A wins with the small lambda and B wins with the large one. The scores are equal at 0.010 / 20 = 0.0005. These probabilities are far above the 0.17% average so that the arithmetic is easy to follow. Real values of lambda would be much smaller.

The simple formula has a weakness. The user pays the cost of a slow delivery only after ordering, but the formula charges it to every store. A nearby store that nobody wants can then win. At lambda 0.004, a store with p 0.01 and ETA 10 scores -0.03, and store A scores -0.06. A better form puts the cost inside the expected value:

```
utility = p_order * (value - c_eta * max(0, eta - target) - c_cancel * p_cancel)
```

Here `c_cancel` includes the order value that a cancellation loses. The July write-up also subtracts a penalty for the fee. In this design the fee is a feature of the order model, so a high fee already lowers `p_order`.

- **Avoid double counting:** The order model already sees the ETA and knows that slow stores convert less. The extra penalty covers only later costs, such as lower retention and courier time.
- **Choose the weights:** Replay logged traffic for a grid of weights and plot conversion against delivery time. Remove the settings that are worse on both. Test two or three of the rest online.
- **Offline replay has limits:** It only knows results for stores that were shown. Treat it as a filter before the A/B test.

**3. Feature store and freshness:**

- One definition produces the offline and online values. A daily job compares logged online values with recomputed offline values and reports differences.
- A stream job reads order events and keeps a rolling 15-minute window of preparation time per store. It publishes every minute.
- A quiet store has few recent orders, so blend the window with a prior: `(n * recent + k * prior) / (n + k)`. With n = 5, k = 5, recent = 30 and prior = 20, the estimate is 25 minutes.
- The stream pushes changes to every ranker host. If all 1M stores changed each minute, that is 16,700 updates/s. At 50 bytes each, it is about 0.8 MB/s per host.
- Every value carries a timestamp. When a value is too old, the ranker uses the prior and sets a "missing" flag that also existed in training.
- The checkout page asks the ETA service again. The list may be a minute old, but the promise at checkout should not be.

**4. Serving:**

- Score all 500 stores in one or a few batches. Spread batches over cores only if the measurements show a gain.
- Load the store table and model before a host accepts traffic. A cold host otherwise damages p99.
- Quantize the item vectors to int8 before they are loaded, and check that recall stays close to the full-precision index. Compute the user vector while the other channels run.
- Read all user keys in one batched call. Send a second copy of a slow read to another replica after a short delay, and cap the number of such copies.
- Scale before the lunch and dinner peaks, because the pattern is predictable.
- Under overload, reduce candidates from 500 to 200, then use the GBDT, and then use the fallback list. This order protects the page.
- Cache popular stores by geographic cell and time of day. Cache a personal list only briefly, because the open status and ETA change.

**5. Re-ranking and marketplace rules:**

- Apply hard filters again just before the response, since a store may have closed.
- Limit runs of one cuisine or chain with a greedy pass that lowers the score of stores similar to those already placed.
- Watch how exposure is divided among stores of similar quality. Correct a large gap with a small bounded boost.
- A store with a full kitchen gets a load penalty through its rising ETA. Without this, one popular store receives every order and all of its deliveries slow down.
- Label every ad, keep ads out of the organic training labels or mark them with a feature, and require a minimum relevance.

**6. Cold start and exploration:**

- **New user:** Use popular stores for the area and hour, the device context and any onboarding answers. Session clicks begin to personalize the list within minutes.
- **New store:** Build its embedding from the menu, cuisine, price and area through the same store tower. Hide the store ID at random during training so the tower learns to work without it.
- **Exploration budget:** Reserve about 1% of impressions, or 12M of 1.2B a day. If 5,000 stores join a week and each needs 1,000 views, that is 5M a week. The global budget is large enough, but a small market may still lack views, so track it by market.
- **What 1,000 views tell you:** At a 5% click rate, the standard error is sqrt(0.05 x 0.95 / 1000) = 0.7 points. This is enough to find very weak stores, but it cannot separate similar ones.
- **Method:** Epsilon-greedy is the simplest choice, but it spends views on stores that are already known to be weak. UCB adds a bonus for uncertainty, and its fixed choices give no selection probability to log. This design uses Thompson sampling, which draws from the uncertainty of each store. Place the chosen store in the middle of the page, require a quality floor, and log the selection probability. Thompson sampling does not output that probability, so estimate it by repeating the draw many times.

**7. Feedback loops:**

- Users click high positions more often, so logs overstate the stores that were already ranked high. Include position as a training input and fix it to one value when serving. Check the size of the effect with a small randomized slice.
- The model trains on lists that the last model made. The exploration traffic supplies data outside that loop.
- Use the logged selection probabilities to reweight data when estimating a new policy offline.

**8. Search mode:** Add keyword and semantic retrieval for the query, and add a relevance model. Relevance acts as a gate, so a favorite burger store cannot appear for "pho". Utility then orders the results that pass.

**Offline metrics:**

- **Retrieval:** Use recall@500 against stores the user later ordered from. Report it for new users, sparse users and new stores.
- **Ranking:** Use NDCG@10 and MAP@K for order, AUC grouped by request, and log loss and calibration for the probabilities.
- **Split by time:** Train on 28 days and test on the next day. A random split leaks future information.
- **Gate:** A new model must beat the live model overall and must not fall below a set limit in any large segment.

**Online metrics and experiments:**

- **Primary:** completed orders per user.
- **Secondary:** conversion, CTR, revenue per order, GMV and 28-day retention.
- **Guardrails:** delivery time, cancellations, refunds, complaints, p99 latency, store exposure, order volume and dasher utilization.
- **User-level A/B:** Use this for a change that barely moves shared supply, such as a new card layout. To detect a move from 20.0% to 20.1%, each arm needs about 16 x 0.2 x 0.8 / 0.001^2 = 2.56M users. This assumes one result per user, 5% significance and 80% power.
- **Switchback:** Use this when the ranker shifts demand between stores and couriers. Users in both arms share the same couriers, so a user-level test is biased. Assign each market and time window to one ranker at random.
- **Switchback details:** 100 markets x 14 days x 8 windows of 3 hours gives 11,200 units. Drop about the first 30 minutes of each window, because old orders are still in progress. Compute errors clustered by market, since nearby windows are not independent. Balance the weekday and mealtime.

**Trade-offs:**

| Choice | Gain | Cost | When to change it |
|---|---|---|---|
| Separate outputs and a scoring formula | Weights change without retraining, and each part can be inspected | It may lose a little on the combined metric | Test a joint loss when the weights are stable |
| GBDT first | It is fast, simple and strong on tables | It handles large ID features poorly | Move to a neural ranker after an online gain |
| Exact search for stores | It has full recall and no index to tune | Cost grows with stores in range | Use ANN for areas with very many items or stores |
| Store features in ranker memory | It removes the largest fetch | Hosts start slowly, and data can be a minute old | Split the table by region if it outgrows memory |
| Scoring per request | It uses live ETA and session data | It costs more than a nightly list | Precompute for email and push messages |
| Daily ranker training | It is simple to check and roll back | It reacts slowly to sudden change | Rely on live features first, then train more often |

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| Ranker times out | A list of popular open stores nearby | Open a circuit breaker and mark the response as degraded |
| User features are missing | A less personal list | Use defaults that also existed in training |
| ETA stream stops | Estimates from the prior | Alert when the age passes 3 minutes |
| Embedding and index versions differ | Poor discovery results | Refuse the mismatch at startup and turn that channel off |
| Bad model release | Lower conversion | Stop the canary automatically and return to the last model |
| Logs are lost | No visible change | Stop training if impressions or label rates leave their normal range |
| Store closes after ranking | A store that cannot take the order | Check again on each page and at checkout |

- **System signals:** Track p50 and p99 per stage, error rate, fallback rate and cache hit rate.
- **Data signals:** Track feature age, missing rate, online and offline differences, and drift for each important feature.
- **Model signals:** Compare predicted and actual order rates each hour, by market and segment. Labels take a day, so watch clicks and score distributions for early warnings.
- **Marketplace signals:** Track exposure by store age and size, courier use and cancellations.

**Safety, privacy and fairness:**

- Treat allergy and diet information as a strict filter based on store data. Never infer it from behavior and present it as safe.
- Apply age and local rules to alcohol before retrieval.
- Do not infer or use sensitive traits, such as religion or health, from food orders. Test neighborhoods for large quality gaps, since location can stand in for income or race.
- Price sensitivity may change the order of stores. It must not change the price that a user is shown.
- Keep precise locations for a short time, use coarse cells in training data, and honor deletion requests.

**Follow-ups:**

1. **How do you raise conversion and lower delivery time together?** Predict each one separately and combine them with a weight. Tune the weight on logged data and confirm it online. Then explain the expected-value form above, because it charges for slow delivery only when an order happens.
2. **Why not a joint loss?** A joint loss fixes the trade-off inside the trained weights. A change in business priority then needs a new training run, and nobody can see which part caused a change in rank. Its score is usually not a probability, which ads and monitoring need. It can win on the combined metric, so keep it as a later experiment. A related point concerns the ETA output itself. Actual delivery times exist only for completed orders, so an ETA output trained inside the ranker learns from a selected sample. A dedicated ETA model sees more operational data.
3. **How do you treat new restaurants?** Start with an embedding from metadata, reserve a retrieval channel, and spend a fixed exploration budget with a quality floor. A store leaves the program once its estimate is precise enough.
4. **How does the delivery time stay current?** A stream job keeps a rolling window per store, blends it with a prior and publishes each minute. Rankers check the age of every value.
5. **How do you test a new ranker safely?** Run it in shadow, then as a small canary, and then in a switchback by market and time. Set stop limits for order volume, delivery time and dasher utilization before the test begins.
6. **How do you debug a drop in quality?** Work in this order:
   - Confirm that the drop is real. Check logging, holidays, outages and the mix of traffic.
   - Split the change by market, platform, user age, store age and model version.
   - Find the stage. Compare retrieval recall, ranker calibration and re-ranking changes separately.
   - Check feature age, missing rates and online and offline differences.
   - Replay the same requests through the old and new models. Use SHAP-style attribution on the requests where the lists differ most.
   - Roll back first if users are being harmed, and continue the search afterward.

**What a strong answer shows at each level:**

The source states no level. This scale is the bank author's judgment.

- **Mid-level:** The candidate draws filter, retrieval, ranking and re-ranking without help. They name sensible labels, features and metrics, and they give a fallback.
- **Senior:** The candidate sets the latency budget, finds that feature access is the main cost, and prevents differences between training and serving. They handle position bias, explain the two-output choice with numbers, and choose a switchback with a reason.
- **Staff:** The candidate questions the goal, prices a minute of delivery, and explains how the ranker moves demand across couriers and stores. They plan the rollout from the simple baseline, define ownership with the ETA and ads teams, and say what they would not build yet.
