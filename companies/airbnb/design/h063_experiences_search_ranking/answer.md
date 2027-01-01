# h063: Design search ranking for Experiences, full design answer

**Answer in brief:** The standard design is a two-tower model for retrieval and a boosted-tree or deep cross network ranker on top. I start from it and adapt it to a small catalog. I filter by place, dates and seats first, because a guest cannot book anything else. One model then scores every remaining candidate for click, booking and a good outcome. Cancellations count as negatives. A gradient-boosted tree ranker is the baseline, and a multi-task network replaces it only if it wins. The two-tower model finds candidates for broad searches. A guest-level A/B test on booking conversion decides the launch. Cancellations, clicks and dwell time are guard metrics, and a further check covers arms that compete for the same seats.

**Plan for 60 minutes:**

| Minutes | Content |
|---|---|
| 0 to 8 | Clarify the goal, frame the problem, state the scale |
| 8 to 15 | Draw the online path and the logging loop |
| 15 to 30 | Labels, bias, features, baseline and model |
| 30 to 40 | Retrieval, serving budget and fallback |
| 40 to 52 | Offline evaluation and the A/B test |
| 52 to 60 | New experiences, seat competition and the home listing variant |

The source says that the interviewer pushes on evaluation and the A/B test, so protect those 12 minutes. As practice, say the outline of problem, data, features, model, evaluation and serving aloud in 8 minutes.

Reports say that Airbnb design interviewers steer the talk. Follow their lead when they pick a topic, even if it breaks this plan.

## **Clarify:**

| Question | Default used here |
|---|---|
| What does the guest enter? | A place, dates and a party size, with optional text |
| What does success mean? | Booking conversion is the primary metric (source). I count a booking only if it is not cancelled early |
| What do clicks and dwell time mean here? | They are guard metrics (source), so they must not fall, but they do not decide |
| Do we rank experiences or sessions? | Experiences, each with its best eligible session |
| How large is the catalog? | 100,000 active experiences |
| How much traffic is there? | 10 million searches a day, with a peak of 4 times the average |
| What is the latency limit? | Ranking takes under 100 ms at p99 for a list of 100 (source). I plan 250 ms at p99 for the whole search |
| How often do we retrain? | Every day. The source also accepts a weekly batch |
| May I personalize? | Yes, with consent, from the trip and past activity on the site |
| May I randomize a little? | Yes, on 1% of traffic |

**Framing:** This is listwise learning to rank within one search. The input is a guest, a trip and a set of eligible experiences. The output is an order.

**Objective:** I score each candidate with expected good bookings:

```
score = P(click) x P(book | click) x P(good outcome | book)
```

In example 2, experience A wins on clicks, but B wins on this score with 0.06 x 0.10 x 0.95 = 0.0057. A gets 0.10 x 0.05 x 0.70 = 0.0035.

**What makes Experiences special:**

- **Inventory expires:** An empty seat has no value after the session starts.
- **Supply is local and small:** A city has hundreds of options, while the world has 100,000.
- **Seats are shared:** Several parties can join one session, so availability is a count.
- **Data is thin:** 40,000 bookings a day over 100,000 experiences is 0.4 bookings per experience per day.
- **The trip gives context:** Many guests already have dates, a place and a party from a home booking.

## **Scale:**

All inputs are assumptions from question.md. Speeds per core are planning values that a load test must confirm.

**Request rate:**

- 10M / 86,400 = about 116 searches a second on average.
- The peak is 4 x 116 = 464, so I plan for 500 a second.

**Scoring cost:**

- Suppose filters leave 500 candidates in a busy city. Then 500 x 500 = 250,000 rows a second at peak.
- A tree model at 10 microseconds a row needs 2.5 busy cores, or 5 cores at 50% use.
- A small network at 50 microseconds a row needs 12.5 busy cores, or 25 cores at 50% use.
- One search through the network takes 500 x 50 microseconds = 25 ms on one core. I split the batch over 2 cores, which gives about 13 ms and fits the 30 ms budget below. The source's list of 100 takes 5 ms on one core.
- Both are cheap, so I score every candidate with the full model. A light first ranker is not needed here.

**Memory:**

- Features need 100,000 x 200 x 4 bytes = 80 MB.
- Embeddings need 100,000 x 64 x 4 bytes = 25.6 MB.
- Seat counts need 100,000 x 90 days x 4 slots x 1 byte = 36 MB.
- All three fit in the memory of each ranking server.

**Training data:**

- 60 days x 40,000 = 2.4M bookings. If each booking has its own search with 20 shown results, that gives 48M rows.
- The tree model also learns from searches with a long click and no booking. I sample as many of those, which doubles the set to 96M rows.
- With 100 features of 4 bytes, this is 38.4 GB, so one large machine can train the tree model each day.
- All searches over 60 days would give 10M x 20 x 60 = 12B shown rows. For the network I keep 1% of the searches with no booking, about 120M rows, and give each one a weight of 100.

**Logging:**

- Shown results need 10M x 20 x 500 bytes = 100 GB a day, or 9 TB for 90 days.
- Full candidate lists for 1% of searches need 100,000 x 500 x 500 bytes = 25 GB a day.

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Parse the request and load trip context | 15 ms |
| Place, date, seat and age filters | 25 ms |
| Ranking: fetch and compute features | 40 ms |
| Ranking: score up to 500 candidates | 30 ms |
| Ranking: reorder for variety and new supply | 10 ms |
| Ranking: reserve | 20 ms |
| Live check of seats and price for the page | 40 ms |
| **Total in the backend** | **180 ms** |

The four ranking rows add up to 100 ms, which is the source's limit for a list of 100. Scoring up to 500 candidates fits into the same budget. The network gets the other 70 ms of the 250 ms. Percentiles do not add exactly, so I would confirm the full path with traces.

## **API:**

```
POST /v1/experiences/search
{
  "request_id": "r-42",
  "guest_id": "g-7",
  "place_id": "lisbon",
  "dates": {"from": "2027-05-10", "to": "2027-05-13"},
  "party": {"adults": 2, "child_ages": [8]},
  "text": null,
  "limit": 20,
  "cursor": null
}

200 OK
{
  "request_id": "r-42",
  "results": [
    {"experience_id": "e-310", "session_id": "s-9", "seats_left": 4,
     "price": {"amount": 45, "currency": "EUR"}, "position": 1}
  ],
  "next_cursor": "c-1",
  "model_version": "exp-rank-2026-12-20",
  "degraded": false
}
```

- The cursor points to a stored order for the session, so page 2 does not repeat page 1.
- `model_version` and `degraded` go into the log, so analysis can separate fallback traffic.
- A repeated `request_id` returns the same page and creates one log record.

## **Data model:**

| Record | Key | Main fields |
|---|---|---|
| Experience | experience_id | host, category, place, languages, minimum age, duration, text, photos, status |
| Session | session_id | experience_id, start time, capacity, seats left, price, version |
| Experience features | experience_id | smoothed rates, rating, review count, embedding, updated_at |
| Guest features | guest_id | trip dates, trip area, party, recent categories viewed |
| Search log | request_id | query, shown items, positions, feature values, scores, model version, experiment arm, swap probability |
| Outcome log | request_id, experience_id | seen, click, checkout, booking, cancellation, completion, rating, time |
| Model registry | model_version | data snapshot, feature list, code version, metrics, approval |

The feature store is keyed by guest id and by experience id, and the request joins the two. Popular experiences stay in a warm cache on the ranking servers. The booking database owns the true seat count. The ranking servers hold a copy that change events update within seconds. The search log stores the feature values used at serving time, so training reads exactly what the model saw.

## **Architecture:**

```
 guest search
     |
     v
 [Search service] ---> [Trip context: dates, area, party]
     |
     v
 [Eligibility filter: place, dates, seats, age, status] <--- seat change events
     |                      \
     | place is known        \ broad or text search
     |                        v
     |              [Two-tower retrieval + keyword match]
     v                        |
 [Candidates, about 500] <----+
     |
     v
 [Feature assembly] <--- [Feature store: daily batch + stream]
     |
     v
 [Multi-task ranker] --- timeout ---> [tree baseline, then smoothed rate order]
     |
     v
 [Reorder: variety, host cap, slot for new supply]
     |
     v
 [Live seat and price check] ---> page of 20
     |
     v
 [Search log] + [Outcome log]
     |
     v
 [Join, wait 7 days] -> [Data checks] -> [Train] -> [Offline gate] -> [Registry]
                                                                        |
                                      shadow -> canary -> A/B test -> full traffic
```

## **Deep dives:**

### 1. Labels and training data

I build one group per search. Each shown and seen experience becomes a row.

| Grade | Evidence |
|---|---|
| 3 | Booked, completed and rated 4 or 5, or completed with no complaint |
| 2 | Booked, with no final outcome yet |
| 1 | Opened for at least 20 seconds with no booking, or booked and completed with a poor rating or a complaint |
| 0 | Seen on screen and passed over, or booked and then cancelled by the guest |

- **Unseen results:** A result that never entered the screen gives no evidence, so I leave it out.
- **Sold-out results:** An experience that had no seats was never a choice. It is not a negative.
- **Attribution:** A guest may search five times before booking. I credit the last search that showed the item within 7 days, and I test other rules for sensitivity.
- **Late outcomes:** Click and booking labels close after 7 days. The good outcome label closes only after the session date, which can be weeks later. The outcome head therefore trains on older data.
- **Cancellations:** I say this aloud, because the source looks for it: a cancelled booking is a negative. A guest cancellation moves the row from grade 2 to grade 0, and the good outcome head gets a 0. Some guests cancel because the whole trip ended, so I use the cancellation reason where it exists. A host cancellation counts against the experience as a reliability feature, and it does not mean that the guest disliked the match.
- **Searches with no booking:** The baseline trains on searches with a booking or a long click, because these show a preference. The multi-task model uses all searches with a seen result, because its click and booking heads need true rates.

### 2. Position bias

This is usually the first deep dive. The source names two fixes, which are inverse propensity weights and position dropout.

**In one paragraph:** "Guests look at the top of the page more often, so a click there says less about quality than a click lower down. If I train on raw clicks, the model learns to copy the old ranker. I estimate how likely each position is to be seen, which is its propensity. Then I give a click at a rarely seen position a larger weight, equal to one divided by its propensity. On average the weighted clicks look as if every position had been seen equally often. I cap the weights, because a few huge ones would make training noisy."

**How I do it:**

1. On 1% of searches, swap one nearby pair at random and log the swap probability.
2. Compare click rates for the same positions across swaps. This gives the relative chance that each position is seen.
3. For the ranking loss, weight clicked and booked rows by 1 / propensity, with a cap of 10 to limit variance.
4. Estimate the propensities by layout. A mobile carousel and a desktop grid are seen in different patterns.

**On-screen rows only:** I estimate propensity among results that reached the screen, because unseen results are already dropped. Otherwise I would correct for scrolling twice.

**Click and booking heads:** For a clicked row with weight w, the loss is w x (-log p) + (1 - w) x (-log(1 - p)). Rows with no click keep weight 1. The booking head uses the same rule for booked rows. Weighting only the positives would inflate the probabilities.

**Example:** Among results on screen, position 8 gets a guest's attention 0.25 times as often as position 1. A booking there gets weight 4.

**The other fix, position dropout:** Feed the position into the model as a feature during training, and replace it with an "unknown" value on a random share of the rows, for example 30%. The model then learns to explain part of a click by the position, and it also learns to work without it. At serving time the position is always "unknown".

| | Inverse propensity weights | Position dropout |
|---|---|---|
| Needs | A small randomized test to estimate propensities | No experiment |
| Strength | Unbiased if the propensities are right, apart from the cap | Simple, and it adds no variance from large weights |
| Weakness | Noisy when propensities are small | No guarantee, because position and relevance stay mixed in the logs |

I choose the weights, because the 1% randomization already exists. I would use dropout when nobody allows a randomized test. I never use both, because they would correct the same bias twice.

### 3. Features

The source groups the features into guest, listing and context, and I keep that order.

| Group | Examples | Freshness |
|---|---|---|
| Guest | recent searches, price band of the viewed items, travel intent such as family or adventure | minutes |
| Trip | days until the trip, trip length, party size, children in the party | per request |
| Listing quality | rating, review count, smoothed click and booking rates, completion rate | daily |
| Listing content | category, duration, languages, photo and text embeddings | on edit |
| Listing price | price per person, price percentile among similar activities in the city | minutes |
| Listing availability | eligible sessions in the dates, seats left, days until the first session | seconds |
| Host quality | response time, cancellations, years of hosting on the platform | daily |
| Context | device, hour, day of the week, season, place | per request |
| Match | distance to the trip area, language match, category affinity, text similarity | per request |

- **Smoothed rates:** I use (bookings + m x p0) / (page opens + m), with m = 200. The prior p0 is the average rate of similar experiences in the same city and category, here 2%. A page open is a click into the experience, so this rate is much higher than a rate per shown card. An experience with 3 bookings in 40 opens has a raw rate of 7.5%. Its smoothed rate is (3 + 4) / 240 = 2.9%. An established one with 300 in 10,000 scores 304 / 10,200 = 3.0%, so the lucky newcomer no longer wins by a wide margin.
- **Leakage:** Every feature is joined as of the search time. A booking count that includes the labeled booking would leak the answer.
- **Location privacy:** Distance uses the neighborhood of the guest's stay, and the exact address stays out of the logs.
- **Position:** It is not a model input, because the propensity weights already correct for it.

### 4. Baseline

1. **Rule baseline:** Sort eligible experiences by smoothed booking rate times average rating. It works on the first day and starts the logs.
2. **Learned baseline:** Train gradient-boosted trees with the LambdaMART loss on about 100 features. It learns from pairs within a search and weights each pair by its effect on NDCG.

The tree model is a strong choice here. The data is mostly tabular, the training set is modest, and feature importance helps the team find errors. I would ship it before any network.

### 5. Final model

**The standard answer:** The source expects a two-tower model for retrieval and a boosted-tree model or a deep cross network for ranking. The defense is latency. The two towers never see each other's features, so the experience vectors are computed ahead of time and a lookup is fast. The ranker sees guest and experience together, which is more accurate and slower, so it runs only on the short list. A deep cross network is a neural network with extra layers that multiply features with each other, such as party size times minimum age.

My second model is a multi-task network with shared lower layers and three heads. The shared part can include the cross layers.

```
 guest + trip      experience       match + context
      \                |                 /
       +------ shared dense layers -----+
          |              |             |
       P(click)   P(book | click)   P(good | book)
```

- **Loss for click and booking:** I train P(click) and the product P(click) x P(book | click) on all seen results. The booking head then does not learn only from clicked items, which would be a biased sample.
- **Loss for good outcome:** This head trains on booked rows only. It has the least data, so it uses a small network, strong regularization and weight decay.
- **Ranking loss:** I add a listwise softmax term over each search, because log loss alone does not target the order. This term can disturb the probabilities, so I recalibrate each head on held-out data.
- **Inputs:** Embeddings for category, city and content sit beside the tabular features. I avoid a raw experience id embedding at first, because most ids have too few bookings.
- **When it replaces the trees:** It must beat them offline and in an A/B test. If the gain is small, the simpler model stays.

### 6. Retrieval and the two-tower model

**When the place is known:** Filters leave a few hundred candidates, and I score them all. Retrieval by embedding would only lose good results.

**When the search is broad:** A guest may give no place, or may type "learn to make pasta". Here the two-tower model helps.

- One tower encodes the guest, the trip and the text. The other encodes the experience's content and quality features.
- The dot product of the two vectors is the retrieval score.
- Training pairs are booked or long-clicked results. Other items in the batch act as negatives, with a correction for popular items that appear too often.
- I add hard negatives from the same city and dates, because random items from other countries are too easy.
- Search over 100,000 vectors of 64 values takes 6.4M multiply-adds, so exact search is enough. An approximate index is not needed at this size.
- Eligibility filters run before the vector search. If they ran after it, the top 500 could hold mostly sold-out items.
- Keyword match runs beside it, and I merge both lists. Exact words such as "fado" matter to guests.

### 7. Reordering the page

The model scores each item alone, so a short last step looks at the whole page.

- **Variety:** I subtract a penalty for similarity to items already placed. The weight comes from an A/B test.
- **Host cap:** At most 2 results from one host appear in the first 10.
- **New supply:** One slot between positions 6 and 10 goes to a new experience on 10% of searches.
- **Logging:** The log keeps the model score and the final position, so the effect of each rule can be measured.

### 8. New experiences and new guests

- **New experience:** Content, category, price and host features work from the first minute. The smoothed rate starts at the average of its cluster, which means similar experiences in the same city and category.
- **Exploration slot:** 10% of 10M searches gives 1M views a day. If 5,000 new experiences each need 500 views, the need is 2.5M views, or about 2.5 days of slots. Real demand is uneven, so small cities will take much longer.
- **Quality floor:** Only experiences that passed the safety and listing review enter the slot. Among them, Thompson sampling picks those with uncertain and promising rates.
- **New guest:** The source expects popularity ranking until the first interaction. The place, dates and party already say a lot, so I rank by popularity among the eligible experiences for that trip. After the first click, personal features start to count, and a missing flag marks the ones that are still empty.

### 9. Offline evaluation

I split by time. Training uses 60 days, validation uses the next 3 days, and the test uses the 7 days after that. Every day must already be past the 7 day label window.

| Metric | Purpose |
|---|---|
| NDCG@10 | Main measure of the order |
| MAP | Mean average precision over searches, with a booking as the only relevant result. It is easy to explain, but it ignores the grades. |
| AUC | How often the model scores a booked result above an unbooked one. I compute it inside each search, because a global value mixes easy and hard searches. |
| Booking recall@10 | Share of bookings that the model would place in the first 10 |
| Calibration error by head | Needed because the score multiplies probabilities |
| Recall@500 | Quality of two-tower retrieval for broad searches |
| Share of views for new experiences | Early warning that the model buries new supply |

**Worked example:** The shown order has grades 1, 0 and 3. The gain is 2^grade - 1, so the gains are 1, 0 and 7.

- DCG = 1/log2(2) + 0/log2(3) + 7/log2(4) = 1 + 0 + 3.5 = 4.5.
- The ideal order has gains 7, 1 and 0, so its DCG = 7 + 1/1.585 = 7.631.
- NDCG@3 = 4.5 / 7.631 = 0.590.

I report each metric by segment. The source names two slices, which are new against returning guests and low against high price bands. I add city size, lead time, category, device, and new against established experiences. I weight the test by propensity, because the logs come from the old ranker.

### 10. A/B test plan

- **Hypothesis:** The new ranker raises the share of searching guests who book an experience, without harm to quality or homes.
- **Unit:** I randomize by guest, because one guest searches many times. A stable device id covers guests who are signed out.
- **Primary metric:** Booking conversion, which is the share of searching guests with an experience booking. I count a booking only if it is not cancelled within 7 days.
- **Secondary metrics:** Completed bookings with a good rating, bookings per guest, value booked, and time from first search to booking.
- **Guard metrics from the source:** The cancellation rate must not rise, and clicks and dwell time must not fall.
- **More guardrails:** Latency, errors, empty pages, home bookings, host cancellations, complaints, and the share of views for new hosts.

**Sample size:** The base rate is 2%, and I want to detect a relative change of 2%, which is 0.04 points.

- n = 16 x 0.02 x 0.98 / 0.0004^2 = 1.96M guests per arm, for 80% power at the 5% level.
- About 25M guests search in two weeks. With 10% in each arm, each arm gets about 2.5M guests, so two weeks are enough.

**The 30-second answer on guard metrics:** "Booking conversion decides the launch. I watch four groups of guards. The cancellation rate shows whether we push guests into bookings that they regret. Clicks and dwell time show whether the page became less interesting, even if bookings have not moved yet. Latency and errors show whether the model is too slow. Home bookings and the share of views for new hosts show whether we hurt another part of the marketplace. Each guard has a limit that I write down before the test, and crossing one stops the launch."

**Several arms:** The platform supports more than one treatment, for example the tree ranker, the network and the network with the variety step. Each extra comparison adds a chance of a false win, so I divide the 5% level by the number of comparisons with the control. With three treatments, the factor 16 grows to about 21, and each arm needs 21 x 0.0196 / 0.0004^2 = 2.6M guests. Four arms then need 10.3M guests, or about 41% of the two-week traffic.

**Duration:** I fix two full weeks before the start, because weekends differ from weekdays. I then wait 7 more days for cancellations. Ratings arrive after the sessions, so I keep a small holdout for the long-term reading.

**Checks before reading results:** I test the split for a sample ratio mismatch, confirm that logging works in both arms, and look at latency first.

**Launch rule:** I launch if the primary metric rises with a 95% interval above zero and no guardrail crosses its preset limit. If the metric is flat, I keep the old model unless the new one has another proven benefit.

**Seat competition between arms:** If treatment guests take the last seats, control guests lose bookings. The test then overstates the gain.

1. I measure how many viewed sessions sell out. If the share is tiny, the bias is small.
2. If it matters, I randomize by city or by city and week, so both arms no longer share most seats.
3. City tests have far fewer units, so they need matched pairs and longer runs. I use one as a check on the guest-level result.

### 11. Feedback loops and safety

- **Feedback loop:** The ranker decides what is seen, and seen items become training data. Random swaps, the slot for new supply and full candidate logs weaken this loop.
- **Physical safety:** Some activities carry real risk. License, insurance and incident checks are hard filters. A high score never overrides them.
- **Fair exposure:** I do not infer traits of hosts from names or photos. With approval from legal and privacy teams, I compare exposure for host groups at equal quality, using aggregated data.
- **Price fairness:** The model may use the price range that a guest browsed. It must not raise prices or guess income.
- **Abuse:** Fake reviews and self-bookings can lift an item. An integrity service removes them before features are computed.
- **Privacy:** Trip dates and places are sensitive. Logs have a retention limit, and deletion requests reach the training data.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Score every candidate | No good item is lost early | Cost grows with the candidate count | When candidates reach several thousand per search |
| Trees before a network | Fast to ship and easy to debug | Weaker on text and photos | When broad and text searches trail in the slices |
| Rank by good bookings | Matches what guests value | The outcome label is slow and rare | When the outcome head adds no gain in a test |
| Two-tower for broad searches only | Finds matches in meaning | One more model to keep in step | When keyword match gives the same recall |
| One slot for new supply | New hosts get data | A small short-term loss in bookings | When a holdout shows no long-term benefit |
| Guest-level test | Strong power in two weeks | Bias from shared seats | When many viewed sessions sell out |
| Copy of seat counts in memory | Fast filters | The copy can be seconds old | Never alone, because a live check protects the page |

## **Failure modes and monitoring:**

| Failure | How I notice | Response |
|---|---|---|
| Ranker is slow, down or returns an error | Timeouts, p99 latency, share of degraded pages | Serve the tree order, then the popularity order by smoothed rate |
| Seat events lag | Age of the last event, items removed by the live check | Fetch extra candidates and repair the stream |
| A feature stops updating | Age and missing rate per feature | Use defaults and block new model launches |
| Training and serving disagree | Daily recomputation of a log sample | Block the launch and fix the shared definition |
| Season changes behavior | Calibration by week and city | Retrain daily and watch holiday weeks |
| Empty pages in small cities | Empty rate by city | Widen the area or offer nearby dates, with a clear label |
| New supply is buried | Share of views for items under 30 days old | Raise the exploration share or fix cold features |
| Bad model launch | Canary guardrails | Return to the previous version, which stays loaded |

**Launch steps:** The model runs in shadow first, then takes 1% as a canary, then enters the A/B test. The canary looks for breakage only, because 1% has too little power for bookings.

## **Follow-ups:**

1. **Guard metrics (reported as the most common follow-up):** Use the 30-second answer in deep dive 10. Name the cancellation rate first, because the source expects it beside booking conversion.

2. **Position bias (reported):** Use the paragraph in deep dive 2. Then name position dropout as the second option and say when you would choose it.

3. **Two-tower for a small city:** It is not needed there. Filters leave a few hundred items, and the full ranker scores them within the 100 ms limit. I still name the two-tower model as the standard answer, because the source expects it. It helps when the place is missing or the text is vague.

4. **New experience with no bookings:** Content and host features give it a first score, and smoothing gives it an average rate. The exploration slot then collects its first views, behind a quality floor.

5. **NDCG up and bookings flat:** I check these causes in order.
   - Live features may differ from the logged ones.
   - The new model may be slower or may fall back more often.
   - The offline labels may still favor the old ranker's exposure.
   - The changes may sit below the part of the page that guests see.
   - The test may lack the power to detect a gain this small.

6. **Shared seats:** Treatment can take seats that control guests would have booked, so the measured gain is too high. I measure the sell-out rate and confirm with a test by city.

7. **Clicks up and bookings flat:** I do not launch. The new order probably favors attractive photos over a good fit. I inspect the booking head's calibration and the price shown on the card.

8. **One host or category fills the page:** The reordering step caps results per host and penalizes similar items. If the problem persists, I check whether the city has enough supply in other categories.

9. **Rank by revenue:** I would multiply the score by value^a and test small values of a. At a = 0 the ranker ignores value, and at a = 1 it ranks by expected value. High values push expensive items up and can reduce total bookings. I would keep completed bookings and guest ratings as guardrails.

10. **Ranking service is down:** The search service keeps a precomputed order by smoothed rate for each city. The eligibility filter and the live seat check still run, so guests see a plain but valid page.

**Variant, main listing search:** The loop stays the same, but these parts change. The home numbers are again assumptions.

| Part | Experiences | Homes |
|---|---|---|
| Catalog | 100,000 items | 8 million items |
| Availability | Seats in a session, 36 MB | Every night of the stay must be free. One bit a night for 365 nights is 365 MB. |
| Search type | Place and dates, often after a home is booked | Map area, dates and price range |
| Candidates | Hundreds, all scored | Up to tens of thousands in a large map area |
| Stages | One full ranker | A light ranker keeps about 500, then the heavy ranker orders them |
| Two-tower | Broad searches only | Also useful as a cheap first-stage score |
| Seat or night competition | Moderate, because a session has several seats | Strong, because one booking removes the home for those nights |
| Booking decision | Quick and low cost | Slow and expensive, so attribution needs a longer window |
| Host side | Host confirms a session in advance | The model may add P(host accepts) where hosts approve requests |

**Variant, no typed query:** After a home booking, the trip gives the place, dates and party. The same ranker works with the text features set to missing. The page needs more variety because the guest has not stated an intent, and the best metric is extra bookings against a holdout with no module.

**Variant, typed query:** I add keyword match, a text embedding and a cross-encoder over the top 50 results. Constraints such as "with kids" become filters only when the parser is confident. Otherwise they stay features.

## **What a strong answer shows at each level:**

The source gives one signal: strong candidates spend their time on the metrics and the test, and weak ones spend it on the model.

- **Mid-level:** The candidate covers all seven areas, picks a sensible model, uses NDCG and proposes an A/B test. The candidate needs prompts on bias and seat availability.
- **Senior:** The candidate filters on availability first, treats unseen and sold-out items correctly, corrects position bias and sizes the test with arithmetic. The design has a latency budget and a fallback.
- **Staff:** The candidate notices that the catalog is small and removes parts that it does not need. The candidate raises seat competition between arms, delayed quality labels and new supply without a prompt. The answer explains which evidence would change each choice.
- **Common weak spot:** A candidate recites a large two-stage template with an approximate index for a city that has 300 options. Reports about the process say that memorized templates score worse.
