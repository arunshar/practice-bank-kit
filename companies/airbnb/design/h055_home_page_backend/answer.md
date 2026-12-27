# h055 answer: Home page backend with search, availability and ranking

The design separates two jobs. A read path finds, filters and ranks homes from an in-memory search index that may be a few seconds old. A booking service owns the true calendar and is the only system that can sell a night. Calendar changes flow from the second to the first as versioned events. Ranking is a funnel, so an expensive model scores only a few hundred homes per request.

All traffic numbers are the assumptions in `question.md`. Figures marked "assumed" need a load test before anyone relies on them.

**Plan for 60 minutes:** Spend 6 minutes on scope, 5 on scale, 6 on the API and data, 10 on the main diagram, 10 on availability, 15 on recommendation and ranking, and 8 on failures and trade-offs. Follow the interviewer when they steer elsewhere.

## **Clarify:**

Ask these questions first, and state a default for each one.

1. **Which page is this?** The default covers both the page before a search and the results after one.
2. **What does the guest give us?** The home page may have no place and no dates. A search has a place, and usually dates and a party size.
3. **How fresh must availability be?** The default is 10 seconds at p99 in search, with strict correctness at booking.
4. **What should ranking improve?** The default is completed stays that guests are happy with. Clicks are only an early signal.
5. **How deep should the model discussion go?** The default is features, labels, serving and evaluation, without a derivation of the network.
6. **What are the limits?** The default is 300 ms at p95 on the server.

**Functional requirements:** Show personal shelves, search by place, dates, guests and filters, hide homes that cannot be booked, rank the rest, and page through results.

**Non-functional requirements:** The read path must stay up even when models or user features fail. It may be slightly stale. It must never cause a double booking.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Home page loads | 40M x 2 = 80M per day / 86,400 | 926 per second, and 3,704 at peak |
| Search requests | 40M x 3 = 120M per day / 86,400 | 1,389 per second, and 5,556 at peak |
| New result lists | one third of searches, since the rest are later pages | 1,852 per second at peak |
| Index queries at peak | 3,704 x 4 destinations + 1,852 | about 16,700 per second |
| Listing documents | 8M x 2 KB | 16 GB per copy |
| Availability bits | 8M x 384 bits (48 bytes) | 384 MB per copy |
| Nightly prices | 8M x 365 x 4 bytes | 11.7 GB per copy |
| Model scores at peak | 3,704 x 400 + 1,852 x 300 | about 2.0M per second |
| Ranker accelerators | 2.04M / 100K per device (assumed) / 0.6 target load | about 34 |
| Listings rechecked at peak | 3,704 x 48 + 5,556 x 20 | about 289K per second, read in batches |
| Cards returned per day | 80M x 48 + 120M x 20 | 6.24B |
| Cards seen per day | 6.24B x 0.6 (assumed) | 3.74B |
| Impression log | 3.74B x 500 bytes | about 1.9 TB per day |

**Search compute:** Each index query touches about 2 shards, which gives 33,300 shard queries per second. At 4 ms of CPU each (assumed), that needs 133 cores of work. At 50% load it needs about 270 cores per serving region that takes the full peak.

**Conclusions from the numbers:**

- One full copy of the index is about 28 GB, so it fits in memory. I shard to split CPU work and limit the damage of a failure. Storage size does not force the choice.
- A year of availability takes 48 bytes per listing. That makes an exact date filter inside the index practical.
- Only 500,000 of 3.74 billion seen cards lead to a booking each day, which is 0.013%. The label is very sparse, and this shapes the model.

## **API:**

```
GET /v1/home?locale=..&currency=..&cursor=..
  response: request_id, degraded,
            shelves[{shelf_id, title, check_in, check_out, items[card]}],
            next_cursor

GET /v1/search?place_id=.. | bbox=..&check_in=..&check_out=..
              &guests=..&filters=..&sort=..&cursor=..
  response: request_id, items[card], total_estimate, next_cursor, degraded

card: listing_id, title, photo_url, rating, total_price, price_is_exact,
      tracking_token

POST /v1/events
  request: events[{event_id, tracking_token, type, client_ts}]
```

- The user id comes from the session, never from a parameter.
- The tracking token is signed. It ties a click or booking to the request, position and model version.
- The cursor is opaque. It names a stored result list and a position in it.
- `degraded` is for monitoring and lets the client avoid caching a fallback page.

**Internal calls:** The page service calls `retrieve(query, k)`, `rank(user, items, context)` and `check(listing_ids, dates, guests)`.

## **Data model:**

| Store | Key | Main fields | Notes |
|---|---|---|---|
| Listings (relational) | listing_id | host, location, capacity, amenities, state | This is the source of truth for listing content. |
| Calendar (relational) | (listing_id, night) | status, booking_id, price, min_stay | Its primary key prevents two owners for one night. |
| Calendar version | listing_id | version | Each calendar transaction raises it by one. |
| Outbox (relational) | event_id | listing_id, version, payload | It is written in the same transaction as the calendar. |
| Search index (memory) | listing_id in a geographic shard | cell, filters, availability bits, prices, version, static score | It is derived data and can be rebuilt. |
| Live calendar cache | listing_id | bits, active holds with expiry, version | The final check reads it. |
| Result list cache | result_list_id | ranked ids, query hash, model version | It expires after 15 minutes. |
| Feature store | user_id, listing_id | long-term and recent features | It serves online reads and logs values for training. |
| Impression log | request_id, listing_id | features, scores, position, shelf, versions | It is append-only and partitioned by day. |

**Result list cache size:** Forty million new lists per day with a 15 minute life means 417,000 live lists on average. At a peak of 4 times that, 1.67 million lists of 2.4 KB (300 ids of 8 bytes) take about 4 GB.

## **Architecture:**

```
                            client
                              |
                       gateway and edge
                              |
                        page service ------> user features, session events
                   /          |          \
        no place given   place given      later page
              |               |               |
     destination and     query parser    result list cache
     shelf generator          |               |
              \              /                |
               v            v                 |
        search index (geographic shards)      |
        place + filters + availability bits   |
        light score keeps the best            |
                    |                         |
                    v                         |
        ranker (heavy model) <-- feature store|
                    |                         |
        page builder: variety, no repeats,    |
        exploration                           |
                    |                         |
                    v                         v
        final check: live calendar and exact price
                    |
                    v
               response  ---> impression log ---> training ---> model registry
                                                                    |
                                                     shadow, canary, A/B test

WRITE SIDE
 guest books / host edits / outside calendar import
        |
        v
 booking and calendar service (one transaction: nights + version + outbox)
        |
        v
 event log, partitioned by listing_id
        |                       |
        v                       v
 index updater            live calendar cache
```

**One search, step by step:**

1. The query parser turns "Lisbon" into a set of map cells and turns the dates into a bit mask.
2. The page service sends the query to the shards that own those cells.
3. Each shard applies the place, availability, capacity and filter conditions, and then computes a light score. The page service keeps 300 candidates.
4. The ranker reads features and scores the 300 homes.
5. The page builder produces the ordered list and stores it under a result list id.
6. The final check confirms the first 20 homes and fetches exact prices. Dropped homes are replaced from the next positions.

**Latency budget at p95:**

| Step | Budget |
|---|---|
| Gateway and session | 10 ms |
| User features and intent | 20 ms |
| Retrieval, filters and light score | 60 ms |
| Listing feature read | 25 ms |
| Heavy ranker | 50 ms |
| Page builder | 10 ms |
| Final check and price | 50 ms |
| Assembly and response | 25 ms |
| **Sum** | **250 ms, which leaves 50 ms** |

Percentiles do not add exactly, so the total must be measured. Each step has its own deadline and its own fallback.

## **Deep dives:**

### 1. Availability

**First version:** Start from the relational query, because it is simple and correct.

```sql
SELECT l.listing_id
FROM listing l
WHERE l.cell_id IN (:cells) AND l.capacity >= :guests AND l.state = 'active'
  AND NOT EXISTS (
    SELECT 1 FROM calendar_night c
    WHERE c.listing_id = l.listing_id
      AND c.night >= :check_in AND c.night < :check_out
      AND c.status <> 'open');
```

This assumes a missing night means open, so nights beyond the host's window need explicit closed rows or a separate limit. The query probes the calendar once per candidate home. A large city has tens of thousands of candidates, so the cost is too high at thousands of queries per second.

**Chosen version:** Store the calendar as bits inside each index document. Bit i is 1 when night i is open. Counting from night 0:

```
mask = ((1 << nights) - 1) << check_in
available = (calendar & mask) == mask
```

With the example calendar, check-in on day 3 and check-out on day 6 needs bits 3, 4 and 5, and all are set. The test is a few machine operations per candidate.

**Other booking rules:** Open nights are necessary but not sufficient. The index also stores minimum and maximum stay, allowed check-in days, advance notice and cleaning gaps. These checks run after the bit test, because fewer homes remain by then.

**Flexible dates:** To find every start of a 3 night stay, compute `calendar & (calendar >> 1) & (calendar >> 2)`. A set bit marks a valid start. The example calendar gives starts 3 and 4. For "a weekend in June", AND the result with a mask of allowed start days.

**Moving the window:** Bit 0 refers to a fixed base date that is stored with the index build. The query subtracts the base date, so no document needs a rewrite at midnight. The 384 bits leave 19 spare days, and a rolling rebuild moves the base date each week. Nights are local dates at the listing, and time zones matter only when deciding what "tonight" means.

### 2. Keeping search in step with booking

1. The booking service changes the nights, raises the listing version and writes an outbox row in one transaction.
2. A relay publishes the row to a log that is partitioned by listing id, so events for one listing stay in order.
3. Each event carries the full calendar bits, the base date of bit 0 and the version. It does not carry a small change. The updater shifts the bits when its own index build uses another base date. A price change sends the full list of nightly prices, about 1.5 KB, in the same way.
4. A consumer applies an event only when its version is higher than the stored one. Repeated and late events therefore do no harm.
5. A slow scan compares the index with the calendar store every day and repairs differences.

Sending the full calendar bits costs about 48 bytes per event, and it makes recovery from a lost event simple.

**Volume:** Assume 20 million calendar changes per day, including imports from other calendars. That is 231 per second on average, and about 1,200 at 5 times the average. The updater handles this easily, but a bulk import must use a separate low-priority queue.

**Three levels of truth:**

| Level | Typical age | Purpose |
|---|---|---|
| Search index | seconds | It removes almost all homes that are not open. |
| Live calendar cache | under a second | It rechecks only the cards about to be shown, and it also hides homes on hold. |
| Booking transaction | none | It decides who gets the nights. |

Checkout holds last about 10 minutes and often expire. I keep them out of the index and apply them in the final check, which avoids two index writes per checkout.

**Measure of success:** Track the share of booking attempts that fail because the night was already gone. That number tells us whether the freshness target is good enough.

### 3. Index layout and paging

**Geographic shards:** Divide the world into map cells, and pack neighboring cells into shards of similar load. A city search then touches one or two shards. With hash sharding, every query goes to every shard. If one shard call in 100 is slow, a query over 16 shards meets at least one slow call 1 - 0.99^16 = 15% of the time. Over 2 shards that is 2%.

The cost of this choice is uneven load. Paris in summer is far busier than a rural cell. Give hot shards more replicas, and split a cell group when its load passes a limit.

**Dense places:** A shard should not fully score 50,000 homes. It walks the matching cells, applies the cheap filters and keeps a bounded heap by light score. The light score is a small model over stored listing features plus price and distance.

**Paging:** Offset paging repeats or skips homes when scores change between pages. I store the ranked ids for 15 minutes, and the cursor holds the list id and position. Each later page needs only a list read and a final check. When the list has expired, the service reruns the query and removes the homes that the client says it already received.

**Sort by price:** This path uses keyset paging on (total_price, listing_id), because the order is a stable rule and needs no model.

**Map moves:** A new map area is a new query. The client waits briefly after the last movement before it sends one, and the server returns a limited number of pins.

### 4. The recommendation layer for a page with no query

The home page has to guess the place, the dates and the homes. I treat them as three steps.

**Step 1, destinations:** Propose up to 4 places per visitor from these sources:

- The first source is the guest's recent searches and saved homes.
- The second source is places that guests from the same origin area book in this season.
- The third source is places similar to earlier trips.
- The fourth source is a regional popular list, which also serves visitors with no history.

**Step 2, shelves:** Each shelf has a purpose, a place and a date window. Examples are "Continue your search in Lisbon" and "Homes near you next weekend". The shelf states its dates, so availability and price have a clear meaning.

**Step 3, homes in each shelf:** The index returns homes for the place and window. A second source uses embeddings to find homes similar to those the guest viewed. Both sources pass through the same availability filter.

Approximate vector search returns the nearest homes before the filter runs, and many of them may be booked. The shard therefore checks the calendar bits during the vector search, or asks for several times more neighbors than it needs. For a single city, an exact scan over the filtered homes is often fast enough.

**Shared work:** The candidate set for a popular shelf depends only on place, dates and guests. Cache it for 60 seconds across all visitors, and personalize only the ranking.

**Page assembly:** The order of shelves is itself a ranking problem. Start with fixed rules, and later score each shelf by its expected bookings. A home appears once per page. At least one shelf explores outside the guest's recent interest.

### 5. Ranking model

**Framing:** For guest u, home l and context c, estimate the chance that showing the home leads to a completed stay:

```
score = P(click) x P(book | click) x P(not cancelled | book)
```

| Home | P(click) | P(book given click) | P(not cancelled given book) | Score |
|---|---|---|---|---|
| A | 0.05 | 0.040 | 0.95 | 0.00190 |
| B | 0.08 | 0.015 | 0.90 | 0.00108 |

Home B gets more clicks, but home A ranks first because it leads to more completed stays. The three parts share one network, which helps the rare booking task learn from many clicks. I do not multiply by price in the first version, because that would push expensive homes at guests. If the business wants it, it should be a separate and visible weight.

**Labels:**

- Only cards that were on screen count as examples. An unseen card is unknown, so it is not a negative.
- A booking is credited to impressions of the same home by the same guest in the previous 7 days, with more weight on the last search.
- Cancellation arrives weeks later. Train that part on older bookings whose stay dates have passed.
- Keep all impressions from journeys that ended in a booking. Sample the others, and store the sampling weight so that probabilities can be corrected.

**Features:**

| Group | Examples | Freshness |
|---|---|---|
| Guest | past price range, home types, party size, trips | daily |
| Session | homes viewed in the last hour, filters used | seconds |
| Listing | rating, review count, photos, host response rate, cancellation history | daily, with counts by the hour |
| Offer | total price for these dates, price against similar open homes, stay rules | request |
| Context | days until check-in, season, device, origin | request |
| Cross | distance to viewed homes, amenity match, embedding similarity | request |

**Models, in order:**

1. The baseline is a hand-tuned score from rating, booking rate, price and distance. It stays as the fallback forever.
2. The first learned model is gradient-boosted trees with a pairwise ranking loss. It works well with tables of numbers and moderate data.
3. The next model is a multi-task neural network with listing and guest embeddings and attention over recent views. It must beat the trees by enough to pay for its cost.

A pairwise loss learns order, but its output is not a probability. The formula above needs calibrated parts, so the neural version trains each part with a probability loss and is checked for calibration.

**Position bias:** Higher cards get more clicks at equal quality. Give the model the position in training with dropout, and set it to a fixed value at serving. A small slice of randomly swapped results measures whether this works.

**New listings:** A new home has no history. Use the averages of similar homes in the same area as its starting values, along with content features from photos and text. Reserve a small, logged share of positions for homes with uncertain scores.

### 6. Serving the models

- The light model runs inside the index shard, so no data leaves the node for homes that will be dropped.
- The heavy model runs in its own service. It receives up to 400 homes in one batch per request.
- Listing features change slowly, so the ranker keeps them in local memory. Only session features need a fresh read.
- The service logs the exact feature values that it used, and training reads that log. This prevents most differences between training and serving.
- Every model carries a hash of its feature schema, and the service refuses a mismatch.

### 7. Evaluation, feedback loops and safety

**Offline:** Split by time. Measure NDCG on searches that ended in a booking, recall of the booked home after each stage, and calibration. Report slices for new listings, new guests, regions and lead time.

**Online:** The primary metric is completed bookings per visitor. Guardrails are cancellations, support contacts, latency, failed booking attempts and the share of bookings that go to new or small hosts.

**Sample size:** Assume 5% of visitors book during a two week test, and we want to detect a 1% relative lift, which is 0.0005. Then n = 16 x 0.05 x 0.95 / 0.0005^2, which is about 3.04 million visitors per arm.

**Marketplace interference:** Both arms compete for the same homes. If the new ranker books a home, the control arm loses it, so the measured lift can be too large. For large changes, randomize by market or by market and week, and compare the result with the visitor test.

**Feedback loop:** The model learns from homes that earlier models showed. Exploration traffic with logged probabilities keeps some unbiased data.

**Safety and fairness:** Removed or suspended homes are filtered in the index and again in the final check. Sensitive traits of guests and hosts are not used as features. Audit location features and names in text, because they can stand in for those traits. A high score never overrides a policy removal.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Search consistency | seconds of delay with a final check | read the booking database directly | Reads are far more frequent than bookings, and the booking step still protects correctness. |
| Availability in the index | bits per listing | one document per listing and night | Nights as documents would mean 2.9 billion entries and a join at query time. |
| Sharding | by map cell groups | by listing hash | Fewer shards per query lowers tail latency, and replicas absorb hot places. |
| Filter order | availability before ranking | rank first and filter later | Filtering late can empty a page in peak season. |
| Home page | candidates cached, ranking live | the whole page computed ahead | Live ranking uses the current session, and most precomputed pages would never be seen. |
| Event content | full calendar state with a version | small changes | Full state survives loss and repetition. |
| Ranking objective | completed stays | clicks | Clicks are plentiful, but they reward attractive photos over good stays. |
| Index engine | start with a standard search engine, move to custom code only if needed | custom index on day one | A standard engine is quicker to run. The bit filter can be a plugin or script filter. |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Heavy ranker is slow or down | p95 latency, timeout rate | Return the light score order and set `degraded`. |
| Feature store is down | read errors, missing rate | Use default guest values, which gives a popular but still available list. |
| Index updates fall behind | age of the newest applied event per shard | Widen the final check to more candidates, and pause bulk imports. |
| One shard is lost | errors per shard | Use another replica. If none is left, show other shelves and tell the search user that results are partial. |
| Live calendar cache is down | final check errors | Show index results with a note that availability will be confirmed, since booking still checks. |
| Bad model release | calibration, bookings per visitor, canary metrics | Return to the previous version, which stays loaded. |
| Bad index build | count of open listings by market against the last build | Block the release, and keep the old build. |
| A whole region fails | health checks | Send reads to another region. Each listing has one home region for calendar writes, and failover for writes is slower and deliberate. |

**Main alerts:** Alert on p95 latency by page, empty result rate by market, index lag, failed booking attempts due to stale availability, fallback rate and missing features.

**Fallback order:** The order is full pipeline, light score, hand-tuned score, and then a cached popular list for the region. The availability rule still applies at each level.

**Release path:** A model passes the offline gate, runs in shadow, takes 1% of traffic, and then enters the A/B test.

## **Follow-ups:**

1. **How does the read path scale?** Add replicas per shard, since the index is a derived copy. Cache shared shelf candidates and result lists. Serve reads from the nearest region.
2. **How do you page efficiently?** Store the ranked ids and use a cursor for ranked results. Use keyset paging for price order. Deep dive 3 explains why offsets fail.
3. **Which relational indexes help?**
   - The calendar uses the primary key (listing_id, night), which turns a stay into one short range scan.
   - Listings use (cell_id, state, capacity). The two equality columns come first, and the range column comes last.
   - An index that starts with night helps only reports by date, because it would match millions of homes.
4. **What does a new visitor see?** They see popular places for their approximate origin and season, with dates for the next weekend. The first few clicks update the session features and change the next page.
5. **How do flexible dates work?** Shift and AND the calendar bits to find all valid starts. Then price the cheapest few starts for each home that will be shown.
6. **How much stale availability is acceptable?** I would propose that fewer than 0.5% of booking attempts fail for this reason, and agree on the number with product. Lower it with the final check first and with faster index updates second.
7. **What happens when one city gets ten times its traffic?** Shared candidate caching absorbs most repeated queries. Hot shard replicas scale by load. If load still exceeds capacity, reduce the candidates sent to the heavy model from 300 to 100.
8. **How does a new listing get bookings?** It starts with area averages and content features, and it receives a limited exploration share. Its own data replaces the averages as it grows.
9. **Why can an A/B test mislead?** The two arms share inventory, so a gain in one arm can be a loss in the other. Randomizing by market reduces this, but it needs more time.
10. **How do you release a model safely?** Use the release path above, keep the old model loaded, and set the rollback limits before the test starts.

## **What a strong answer shows at each level:**

- **Below the bar:** The answer lists a database, a cache and a "recommendation service" without connecting them. It filters availability after ranking, or it lets search decide who gets a booking.
- **Senior:** The answer separates the search index from the booking authority and explains how events keep them in step. It shows the arithmetic, stores availability in a compact form, uses a cursor for paging, and describes a ranking funnel with a fallback.
- **Staff:** The answer also designs the page with no query, including places, dates and shelves. It ties the ranking objective to completed stays, handles sparse and late labels, and names marketplace interference in experiments. It states what to build first, how to measure stale availability, and which choices can be changed later at low cost.

The report says that this version gives more weight to recommendation, so a candidate who spends the hour on booking locks will miss the main signal.

**Build order:** Ship search with exact availability and the hand-tuned score first. Add impression logging at the same time, because the first learned model needs that data. Add trees next, then personal shelves, and then the neural model.
