# u084 answer: Food delivery search for restaurants and dishes

**Short version:** Start from the restaurants that can deliver to the user's cell, because geography cuts 100 million documents to a few hundred thousand. Find candidates there with lexical and embedding search, and check open state and availability from a live overlay. Rank about 300 candidates with boosted trees that predict clicks, orders and problem orders. Log what the user really saw, and train the next model from those logs.

**Plan for 50 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on data and 5 on the API. Spend 15 on the diagram and the query path, and 15 on two or three deep dives.

**Clarify:**

| Question | Default used here |
|---|---|
| What is searched? | Restaurants and dishes together |
| What is success? | A completed order from the search, with clicks and carts as weaker signals |
| How personal is it? | Modestly, below relevance and hard constraints |
| How fresh is it? | Seconds for open state and availability, and under 5 minutes for menu text |
| Is semantic search needed? | Yes, next to lexical search |
| What is out of scope? | Autocomplete, ads and several languages |

**Framing as machine learning:** The task is learning to rank inside one search. The input is a query, a user, a place, a time and a candidate list. The output is an order that maximizes expected good orders. Two parts are learned before that step, namely query understanding and embedding retrieval. Hard constraints stay as rules, because a high score must never show a closed restaurant.

**Scale:**

The first inputs come from the report. The per-row speeds and record sizes are planning values that a load test must confirm.

**Requests and scoring:**

- The peak is 20,000 searches a second. An average of 5,000 a second gives 5,000 x 86,400 = 432 million searches a day.
- Retrieval returns 3 x 200 = 600 candidates. After merging and filtering, 300 reach the ranker.
- Scoring needs 20,000 x 300 = 6 million candidates a second.
- I use three small tree models at 5 microseconds each, so one candidate takes 15 microseconds. That is 6M x 15 us = 90 busy cores, or 180 cores at 50% use. Ranking compute is not the hard part.

**Index:**

- 100M documents x 1 KB of text and postings = 100 GB.
- One embedding has 128 int8 values, which is 128 bytes. All of them need 12.8 GB.
- Three replicas need about 3 x 113 GB = 339 GB. This fits in memory across a small fleet.

**What one user can reach:**

- 100M / 1M gives 100 dishes per restaurant on average.
- A dense city might have 3,000 restaurants in reach, so 3,000 x 100 = 300,000 dishes.
- Their vectors take 300,000 x 128 bytes = 38.4 MB. At 10 GB/s, one core scans them in about 4 ms.
- If every query were that large, 20,000 x 4 ms = 80 busy cores. An exact scan inside the reachable set is therefore practical.

**Live state:**

- One availability bit for each of 100M dishes is 12.5 MB, so every serving node can hold the bits for its region.
- If each restaurant changes 10 dishes a day, that is 10M / 86,400 = 116 updates a second. A meal peak of 10 times that is about 1,200 a second.

**Logs:**

- The report's figure of 5 events a search gives 20,000 x 5 = 100,000 events a second at peak. It works only if one page of impressions is one event, because 20 separate impressions would break the estimate.
- A snapshot of 100 features x 4 bytes x 20 results = 8 KB a search. That is 432M x 8 KB = 3.5 TB a day before compression.

**Latency budget at P95:**

| Stage | Budget |
|---|---|
| Network and gateway | 40 ms |
| Query understanding | 20 ms |
| Retrieval | 60 ms |
| Hard filters | 20 ms |
| Feature fetch | 50 ms |
| Ranking and re-ranking | 60 ms |
| Response and reserve | 50 ms |
| **Total** | **300 ms** |

Stage percentiles do not add exactly, so I would confirm the total with traces.

**API:**

```text
POST /v1/eats/search
{ "q": "cheap sushi near me", "lat": 37.77, "lng": -122.42,
  "filters": {"dietary": ["vegetarian"]}, "limit": 20, "cursor": null }

200 OK
{ "request_id": "srch_123",
  "query_understanding": {"normalized_query": "sushi", "intent": "cuisine",
                          "price_preference": "low"},
  "results": [ {"entity_type": "merchant", "entity_id": "m_101",
                "matched_items": ["i_77"], "eta_minutes": 24,
                "delivery_fee_cents": 199} ],
  "next_cursor": "c_9", "degraded": false }

POST /v1/eats/events      batch of impression, click, add_to_cart, order
```

- **POST instead of GET:** The sample uses GET. I would send the location in the body, because URLs often end up in access logs.
- **Paging:** The cursor points to a ranked list that is stored for 5 minutes. Page 2 then has no repeats, and availability is checked again.
- **Scores:** The raw score stays in the log. The client does not need it.
- **Updates:** Restaurant systems publish menu events to a queue, keyed by `merchant_id` so that one restaurant's events stay in order.
- **Repeats:** Each event has an ID, so a retry is counted once.
- **Protocols:** The app calls search over HTTP, and internal services can use gRPC. Kafka or a similar queue carries menu updates and interaction logs. Batch and stream jobs build the training data.

**Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Merchant | merchant_id | name, cuisines, location, delivery radius, weekly hours, rating, prep time | relational source of truth |
| MenuItem | item_id | merchant_id, name, description, price, available | relational source of truth |
| SearchDocument | doc_id | entity type, entity ID, text fields, terms, embedding, embedding version, geo cell, last indexed time | search index |
| Reach list | cell | restaurants that may deliver to the cell | memory on search nodes |
| Live overlay | merchant_id or item_id | open override, available bit, price, version | memory on search nodes, fed by the queue |
| User features | user_id | cuisine shares, price level, reorders | online feature store |
| SearchRequest | request_id | user or empty, query, coarse location, filters, time | log and data lake |
| RankedSet | request_id | ordered results, scores, features used, model version | log and data lake |
| SearchImpression | request_id, result_id | rank on screen, time shown | log and data lake |
| FeedbackEvent | event_id | request_id, result_id, event type, time | log and data lake |

- **Search index products:** Elasticsearch, OpenSearch or Vespa can hold the lexical index and the filters. The vectors can live in the same engine or in a separate vector service.
- **Reach list:** I cover each delivery area with H3 cells at resolution 8, which are about 0.74 square km each. A 5 km radius covers 78.5 / 0.74 = about 106 cells. One million restaurants need about 106 million entries, or 850 MB at 8 bytes each.
- **Edge cells:** A border cell is only partly inside the area, so an exact distance check follows the lookup.
- **Opening hours:** I store the weekly schedule and compute the open state at query time. Events carry only exceptions, such as a paused kitchen. This avoids a burst of updates at 11:00.

**Architecture:**

```text
 Client
   |  query, location
   v
 [Gateway] --> [Query understanding] -- normalized text, intents, embedding
                        |
                        v
        [Reach list: cell -> restaurants that can deliver]
                        |
        +---------------+----------------+
        v               v                v
   [Lexical 200]  [Embedding 200]  [Popular and reorder 200]
        +---------------+----------------+
                        v
        [Merge] -> [Hard filters] <---- [Live overlay: open, available, price]
                        |  about 300              ^
                        v                         |  seconds
        [Feature fetch: user, restaurant, ETA, fee]
                        v                         |
        [Ranker] -> [Re-ranker] -> [Final check] -> page of 20
                        |                         |
                        v                         |
        [RankedSet log]   [Client events]     [Menu and status queue]
                 \            /                   |  minutes
                  v          v                    v
              [Join by request_id]          [Index builder: text, embedding]
                        |                         |
                        v                         v
        [Training data] -> [Train] -> [Offline gate] -> [Model registry]
                                                             |
                                 shadow -> canary -> A/B test -> all traffic
```

**Two update paths:** Fast facts go to the overlay in seconds. Slow facts, such as names, descriptions and embeddings, go through the index builder in minutes.

**Sharding:** I shard by region and then by city group. A restaurant near a border is copied to each shard whose cells it can reach, so one search needs one shard. A very busy city gets more replicas.

**Deep dives:**

**1. Query understanding:**

| Input | Handling |
|---|---|
| `shwarma` | Correct the spelling when confidence is high. Check local restaurant names first, because an odd spelling can be a brand. |
| `boba` | Expand with `bubble tea` from a synonym table mined from logs and reviewed by people. |
| `chipotle` | Keep both readings with probabilities, such as brand 0.8 and flavor 0.2, and retrieve for both. |
| `cheap sushi near me` | Match on `sushi`. Turn `cheap` into a price preference, and drop `near me` because every search is local. |
| `healthy lunch` | Send it to embedding search, and use item tags as a soft signal. |

- **Method:** Rules and dictionaries answer common and critical cases. A small text classifier predicts intent for the rest.
- **Labels:** I train the classifier on what people ordered after a query, plus a set labeled by hand.
- **Soft and hard limits:** Words in the query create preferences. Only a filter that the user selects becomes a hard rule.
- **Caching:** Common queries repeat, so the result is cached by normalized text and language.

**2. Retrieval:**

- **Lexical:** BM25 over restaurant name, cuisine, dish name and description, with a higher weight on names. It is exact, and it is easy to debug.
- **Embedding:** A two-tower model maps the query and the document into one space. It finds a grain salad for `healthy bowl`, even when no word matches.
- **Popular and reorder:** This source holds local favorites and the user's past restaurants. It helps with vague queries. For a clear query, its results must still match the detected intent.
- **Merge:** I combine the lists with reciprocal rank fusion, which adds 1 / (60 + rank) from each list. The raw BM25 and vector scores have different scales, so I do not add them.
- **Geography first:** A global approximate index would return the best pizza in the world and then lose it to the radius filter. I pick the reachable restaurants first, and then I scan their vectors exactly.
- **When to use an approximate index:** If the reachable set grows past about 1 million documents, I use one with filtering inside the search. I then measure its recall against the exact scan.

**Training the two towers:** Positives are query and dish pairs that led to carts and orders. Negatives are other items in the batch, with a correction for popular items. I add hard negatives, which are similar dishes nearby that were seen and skipped. Each new model version needs a full set of document vectors before its query tower goes live, because vectors from two versions cannot be compared.

**3. Hard filters:**

- The filters check delivery area, open state, availability, the user's selected filters, and local rules such as limits on alcohol sales.
- **Filter before the cut:** At night, 90% of nearby restaurants may be closed. Filtering 600 candidates after retrieval would leave about 60. I pass the open and available bits into retrieval, so each source returns 200 usable results where that many exist.
- **Filter again at the end:** State can change during the request, so a last check runs on the page. Checkout checks once more, and it is the final authority.

**4. Labels:**

| Event | Use |
|---|---|
| Shown on screen, no action (the `skip` event in the report) | Negative for click |
| Never on screen | No label |
| Click | Positive for click |
| Add to cart | Extra signal for a separate output or for retrieval training |
| Order placed | Positive for order |
| Order later canceled, fully refunded or very late | Positive for the problem model, which trains only on placed orders |

- **Two logs:** I log the list that the server ranked and the results that the screen showed. A dropped connection or an unread page would otherwise create false negatives.
- **Attribution:** The `request_id` travels from the click to the cart and the order. An order counts for the last search click within 24 hours.
- **Waiting:** Refunds arrive late, so training rows close after 3 days.

**5. Features:**

| Group | Examples | Freshness |
|---|---|---|
| Query | tokens, intent probabilities, spelling confidence | per request |
| User | cuisine shares, price level, reorder history, stated diet choices | daily, plus the current session |
| Restaurant and dish | rating, reliability (cancel and delay rates), smoothed order rate, price, photo present, age | hourly to daily |
| Match | BM25 by field, embedding similarity, brand match | per request |
| Query with result | smoothed click, cart and order rates for the pair | daily |
| Marketplace | ETA, delivery fee, surge, kitchen load | seconds to minutes |
| Context | hour, weekday, weather, device | per request |

- **ETA cost:** An exact route for 300 candidates is too slow. I use a table of travel time between cells plus the restaurant's prep time. The ETA service computes exact values for the final 20.
- **Smoothing:** The rate is (orders + a) / (impressions + b). A new restaurant starts at the local average for its cuisine.
- **Skew:** The ranker logs the feature values it used, and training reads those values. This keeps training and serving equal, and it prevents leakage from later events.

**6. Baseline and ranking model:**

1. **Rules:** Order by text match, then ETA and rating. This needs no data, and it starts the logs.
2. **Boosted trees:** Train separate models for click, for order after a click, and for a problem after an order. Trees handle mixed features well and are quick to debug. This is the version I would launch.
3. **Compact neural ranker:** One network predicts click, cart, order and problem together, and it reads the user's recent actions. I would move to it only when it beats the trees in an A/B test.

**Score:** score = P(click) x P(order given click) x (1 - L x P(problem given order)), with L = 2 here.

| Restaurant | P(click) | P(order given click) | P(problem given order) | Score |
|---|---|---|---|---|
| A | 0.30 | 0.10 | 0.02 | 0.030 x 0.96 = 0.0288 |
| B | 0.20 | 0.25 | 0.05 | 0.050 x 0.90 = 0.0450 |

A click ranker puts A first. This score puts B first, because B earns more orders even after its higher problem rate. I would choose L with the product team and test it.

**Why the order label is placement:** The problem model needs canceled orders as examples. If the order model counted only completed orders, a cancellation would lower the score twice. The two models together aim at completed orders, and the offline and online metrics count only completed orders.

**A known bias:** The order model trains only on clicked results, yet it scores every candidate. The neural version can fix this by training P(click and order) on all impressions.

**7. Position bias:** People look at the top first, so clicks partly measure position.

- I give the click model the shown position during training, and I set it to 1 for every candidate at serving time.
- On 1% of traffic, I swap random neighbors and log the swap. This measures how much position matters and checks the correction.
- I use the measured propensities to weight offline metrics. I do not also weight the training rows, because that would correct the same bias twice.

**8. Re-ranking:**

- One restaurant appears once, with its best matching dishes on the card.
- Branches of one chain collapse to the best branch for this user.
- A broad query such as `pizza` gets some variety in price and style. A brand query does not need it.
- A small exploration slot gives new restaurants a chance.

**9. Offline evaluation:**

- **Retrieval:** Recall@200 for each source against later orders, plus human judgments. Orders alone favor results that the old system found.
- **Ranking:** NDCG@10 with grades 0 for no action, 1 for click, 2 for cart and 3 for completed order.
- **Calibration:** Predicted order rates should match observed rates in each bucket, because the score multiplies probabilities.
- **Slices:** Rare queries, vague queries, new users, new restaurants, city size and hour of day.
- **Split:** I train on past days and test on later days, with the 3-day label wait between them.

**10. Online evaluation:**

- **Primary metric:** Completed orders per search session.
- **Supporting metrics:** Search success rate, time to order, query rewrites and repeat orders in 28 days.
- **Guardrails:** P95 latency, empty pages, cancellations, refunds, late deliveries and share of exposure for new restaurants.
- **Sample size:** Assume 20% of sessions convert and I want to detect 0.2 points. Then n = 16 x 0.2 x 0.8 / 0.002^2 = 640,000 sessions in each arm, for 80% power at the 5% level. I still run two full weeks to cover weekday and weekend habits.
- **Interference:** Both arms share the same kitchens and couriers. A better arm can fill them and slow the other arm. For a large ranking change, I confirm the result with a switchback test by city and time block.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Live overlay beside the index | Fresh state in seconds | Two sources can disagree | If the index could take every update within seconds at low cost |
| Hybrid retrieval | Exact names and vague wishes both work | Two systems to run and merge | If embedding search adds no orders in a test |
| Exact scan in the reachable set | No recall loss, simple filters | Cost grows with city density | Past about 1 million reachable documents |
| Boosted trees first | Fast, clear and cheap | Weak on text and action sequences | When a neural ranker wins online |
| Clicks and orders together | Plenty of data and the right goal | Several models to calibrate | If orders alone give enough data |
| Modest personalization | Better order for vague queries | Privacy cost and narrower results | Raise it only with a proven gain |
| Geographic shards | One shard for each search | Uneven load between cities | Split a city when replicas are not enough |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Embedding search is down | Source timeout rate | Use lexical and popular results |
| User features are missing | Missing rate | Use location, time and local popularity |
| Feature store is slow | P95 of the fetch stage | Use cached or last known values after a short timeout |
| Ranker fails | Error rate | Order by text match, ETA and rating |
| Overlay is stale | Age of the newest event by region | Alert after 2 minutes, and replay the queue |
| Old event arrives late | Version check | Ignore an event with a lower version than the stored one |
| Region is down | Health checks | Send traffic to a second region that holds a copy |
| Client logs break after an app release | Ratio of shown to ranked results | Leave that app version out of training |
| Bad model | Canary guardrails | Return to the last approved version |

- **Rule in every mode:** Degraded search may rank worse, but it still applies the hard filters. If open state is unknown and old, the card says that hours may have changed, and checkout decides.
- **Availability:** 99.9% allows about 43 minutes of downtime in a 30-day month. A degraded answer counts as available, and I track the degraded share separately.
- **Tracing:** One trace shows the parsed query, the count from each source, the reason for each removal, and the final scores. This answers the common question of why a restaurant is missing.
- **Stale result rate:** I measure how often a user taps a result that is closed or sold out. It is the best single measure of freshness.

**Feedback loops, fairness and safety:**

- **Rich get richer:** Popular restaurants are shown more, so they collect more orders and rank higher again. I track the exposure share of the top 1% and of restaurants younger than 30 days.
- **Exploration:** On a small share of searches, one middle slot goes to a relevant restaurant with little data. It must pass a quality floor, and its probability is logged.
- **Allergies:** Menu text can be wrong. Search must never claim that a dish is safe for an allergy, and it points the user to the restaurant's own information.
- **Diet and religion:** Past orders can hint at health or belief. I use only choices that the user stated, and I do not show a guess about them.
- **Manipulation:** A restaurant can stuff its menu with popular words or place fake orders. I cap the effect of repeated terms and remove suspicious orders from training.
- **Location privacy:** Training logs keep the cell and drop the exact point. Logs have a retention limit.

**Follow-ups:**

1. **Search scope:** I search both, and I group dishes under their restaurant because an order goes to one restaurant. Intent decides the card. A brand query shows the restaurant first, and a dish query shows the matching dish first.

2. **Success:** I use completed orders. Placement alone would reward restaurants that cancel. Clicks and carts add training signal, because orders are rare.

3. **Personalization:** I keep it as a set of ranking features. It moves results most for vague queries and very little for brand queries. A user can turn it off, and the generic path already exists for signed-out users.

4. **Index freshness:** Availability and open state use the overlay and appear within seconds. New text and vectors appear within 5 minutes. The ranker retrains daily, and the embedding model retrains about weekly.

5. **Semantic search:** Lexical search alone fails on `healthy bowl`. Embedding search alone can miss an exact brand name. I need both, and lexical search is the fallback.

6. **Fresh availability without rebuilding:** The index stores a stable integer ID for each dish. The overlay stores one bit for each ID, and an event flips that bit. Each event carries a version, so an old one cannot undo a new one. A nightly job compares the overlay with the source database.

7. **Lexical, semantic or hybrid:** Lexical search is precise and clear. Semantic search improves recall for paraphrases and can drift, for example from `vegan burger` to a beef burger. Hybrid search gets both strengths, and the ranker then has to order mixed evidence.

8. **Clicks or orders:** I use both in separate outputs. Clicks teach interest, and orders teach value. A click-only model favors nice photos with a long ETA. An order-only model learns slowly for rare queries.

9. **Cold start:** For a new user, I use place, time and local popularity, and I learn from the session. For a new restaurant, I use its text, cuisine, price and embedding, with the smoothed local average as its rate. A new dish also borrows from its restaurant. The exploration slot collects the first real data.

10. **Partial failure:** The user still gets a filtered page in each case. Without vectors, vague queries get weaker. Without user features, the order is generic. With a slow feature store, the ETA may be a few minutes old. The response is marked `degraded`, and those rows stay out of training.

11. **Exposure concentration:** I correct position bias, smooth the rates, add exploration and limit repeats of one chain. I report exposure at equal predicted quality, so a relevant new restaurant with no exposure becomes visible. If a rule costs orders, I show that cost to the product team.

12. **Extensions:** Autocomplete is a separate prefix service with its own budget of about 50 ms, and it suggests only queries with local results. Ads enter in the re-ranker with labels, a relevance floor and an auction that needs calibrated probabilities. For several languages, I add a multilingual text encoder, language-specific tokenizers and synonym tables, and I evaluate each language separately.

13. **Most restaurants are closed:** The open bit is applied inside retrieval, so the sources fill up with open restaurants. If few exist, I widen the meaning of the query and say so. I can list closed matches in a separate group with their opening time. I never mix them into the main list.

14. **Shared kitchens in the test:** A user-level test can give a wrong effect size, because the arms compete for the same capacity. I check kitchen load and ETA in both arms. I then run a switchback test, where a whole city uses one ranker for a block of time, and I analyze by block.

**What a strong answer shows at each level:** The report states no level. These bands are this bank's own reading.

- **Mid-level:** The candidate draws retrieval, filters and ranking, picks a sensible model and lists good features. The candidate needs prompts on position bias, freshness and fallback.
- **Senior:** The candidate splits fast facts from slow facts, shows a latency budget, and logs what was shown. The candidate defines labels carefully and gives a fallback for each stage.
- **Staff:** The candidate starts from completed orders and marketplace health. The candidate uses geography to simplify retrieval, sees that kitchens and couriers break a simple A/B test, and prices each choice. The plan also has an order of launch, from rules to trees to a neural ranker.
- **Common mistakes:** Weak answers treat the task as only an inverted index, optimize click rate alone, or forget to design the logs.
