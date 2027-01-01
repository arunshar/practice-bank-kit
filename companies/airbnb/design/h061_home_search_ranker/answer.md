# h061: Design a ranker for home search results with no text query, full design answer

**Answer in brief:** The page load sends up to 2,000 eligible homes. A light pre-ranker keeps 200, and gradient-boosted trees order those 200. A re-ranker then adds variety, limits repeats and holds one exploration slot. The goal is completed stays without problems, so a likely cancellation lowers a score. A model launches only when completed bookings rise in an A/B test and the guardrails hold.

**Plan for the round:** The candidate advised a quick overview of every module first, and then depth where the interviewer shows interest. Evaluation and deployment must not be squeezed out. Reports about the process also say that a memorized template scores worse, so tie each step to the page in the picture. The minutes assume a 60 minute round.

| Minutes | Content |
|---|---|
| 0 to 7 | Goal, trigger, known context, scale |
| 7 to 15 | Draw the full path, from page load to logs to training |
| 15 to 30 | Labels, features, version 1 model |
| 30 to 40 | Serving budget, re-ranking, fallback |
| 40 to 52 | Offline checks, A/B test, rollout, debugging |
| 52 to 60 | Trade-offs that the interviewer picks |

## **Clarify:**

| Question | Default used here |
|---|---|
| What triggers the ranking? | The page load, and later a changed filter or a refresh |
| What do we know at that moment? | Locale, device, rough location and time, and perhaps dates, guests and a map area |
| Who supplies the candidates? | Earlier filters send up to 2,000 eligible homes |
| What is success? | A completed stay without a serious problem |
| How fast must it be? | 100 ms at p95 for ranking |
| May we personalize? | Yes, with consented activity data |
| May we randomize a little? | Yes, on 1% of traffic and in one slot |

**Framing:** This is learning to rank with a structured query. One request is one group. The input is the user, the context and the candidate list, and the output is an order. Only comparisons inside a group matter for the order.

**Two kinds of request:** A guest with dates and a map area has a clear trip in mind. A guest on a blank page may only be browsing. In the second case the ranker must also spread its bets across likely destinations. I report every metric separately for these two groups.

**Objective:** I rank by the expected value of showing a listing:

```
U = P(book) * [ V * (1 - P(cancel | book))
                - C_cancel * P(cancel | book)
                - C_bad    * P(bad stay | book) ]
    + w_save * P(save) + w_click * P(click)
```

- `V` is the value of a completed stay. I start with `V` = 1 for every booking, so the ranker does not simply push expensive homes.
- `w_save` and `w_click` are small. They break ties and help when bookings are rare.
- Product owners agree on the costs first, and online tests then tune them.

**Worked example:** Set `V` = 1, `C_cancel` = 1, `C_bad` = 3, and ignore saves and clicks.

| Listing | P(book) | P(cancel given book) | P(bad stay given book) | U |
|---|---|---|---|---|
| A | 0.020 | 0.30 | 0.05 | 0.020 x (0.70 - 0.30 - 0.15) = 0.0050 |
| B | 0.017 | 0.05 | 0.02 | 0.017 x (0.95 - 0.05 - 0.06) = 0.0143 |

A has the higher booking rate, but B ranks first.

## **Scale:**

All inputs are assumptions from question.md. The time for each row is a planning value that a load test must confirm.

**Request rate:**

- 50M / 86,400 = about 580 requests a second on average.
- The peak is 3 x 580 = about 1,750 a second.

**Pre-ranker:**

- 1,750 x 2,000 = 3.5M rows a second at peak.
- At 2 microseconds a row, that is 7 busy cores. At 50% use I need 14.

**Main ranker:**

- 1,750 x 200 = 350,000 rows a second at peak.
- At 50 microseconds a row for all tree models together, that is 17.5 busy cores. At 50% use I need 35.
- One request takes 200 x 50 microseconds = 10 ms on one core.

**Listing data in memory:**

- Static features need 8M x 500 bytes = 4 GB.
- Nightly price and availability need 8M x 365 x 5 bytes = 14.6 GB.
- The total is under 20 GB, so every ranking server can hold a full copy. The service then sends no listing features over the network at request time.

**Label sparsity:**

- The page shows 50M x 20 = 1B listing impressions a day.
- 100,000 credited bookings a day is 0.01% of impressions. This is why clicks and saves must help the model learn.

**Logging:**

- Shown listings need 1B x 800 bytes = 0.8 TB a day.
- Full candidate lists for 1% of requests need 0.5M x 2,000 x 800 bytes = 0.8 TB a day.
- The total is 1.6 TB a day, or 144 TB for 90 days before compression.

**Latency budget:**

| Step | p95 budget |
|---|---|
| Read user and session features, in one batch | 15 ms |
| Build context and pair features | 15 ms |
| Pre-ranker over 2,000 | 10 ms |
| Main ranker over 200 | 30 ms |
| Re-ranker and availability recheck | 10 ms |
| Handoff to the log | 5 ms |
| Reserve | 15 ms |
| **Total** | **100 ms** |

Percentiles do not add exactly, so I would check the full path with traces.

## **API:**

```
POST /v1/homes/rank
{
  "request_id": "r-42",
  "user_id": "u-7",                  // absent for a logged-out visitor
  "session_id": "s-3",
  "trigger": "page_load",            // or filter_change, refresh
  "context": {
    "locale": "en-US", "device": "mobile", "coarse_geo": "US-MN",
    "check_in": null, "check_out": null, "guests": 2, "map_area": null
  },
  "candidate_set_id": "c-99",        // up to 2,000 listing IDs
  "page_size": 20,
  "deadline_ms": 100
}

200 OK
{
  "request_id": "r-42",
  "results": [{"listing_id": "l-501", "position": 1, "slot_type": "ranked"}],
  "next_cursor": "...",
  "model_version": "gbdt-2026-12-01",
  "ranker_used": "main",             // or pre_ranker, popularity
  "degraded": false
}
```

- The next page reads a stored order for the session, so a listing neither repeats nor disappears while the guest scrolls.
- `ranker_used` goes into the log, so training can drop fallback traffic.
- A second endpoint, `POST /v1/homes/events`, takes impressions, clicks and saves with the `request_id`.

## **Data model:**

| Record | Key | Main fields |
|---|---|---|
| Listing features | listing_id | place, type, capacity, amenities, review scores, photo quality, cancellation policy, embedding, version |
| Listing calendar | listing_id, night | price, available, updated_at |
| Host features | host_id | response rate, host cancellation rate, tenure, listing count |
| User features | user_id | past trips, price range, preferred types, embedding, consent flags |
| Session state | session_id | last 50 events, viewed places, dates and guests used, last_event_at |
| Rank log | request_id | context, candidates, features used, scores, positions, model version, test arm, randomization probability |
| Event log | request_id, listing_id, event | seen, click, dwell time, save, contact, time |
| Booking outcome | booking_id | listing, dates, status, who canceled, refund, support contact, rating |
| Model registry | model_version | data snapshot, embedding version, feature list, metrics, approval |

The rank log stores the feature values that the model used. Training reads those values, so training and serving cannot disagree about them.

## **Architecture:**

```
 page load / filter change
          |
          v
 [Home page service] --> [Inventory, eligibility, policy filters]  (given)
          |  up to 2,000 listing IDs
          v
 [Ranking service] <--- user + session features --- [Online feature store]
   |  listing data is in local memory                      ^
   |                                                       | stream
   +--> [Pre-ranker]     2,000 -> 200                      |
   +--> [Main ranker: trees]  200 scored                   |
   |        | timeout -> keep the pre-ranker order         |
   +--> [Re-ranker: variety, host caps, new-listing slot]  |
   +--> [Availability recheck]                             |
          |  20 listings                                   |
          v                                                |
      guest's screen ---- seen, click, save, book ---------+
          |                                                |
          v                                                v
     [Rank log] ------------ join by request_id ----- [Event + booking logs]
                                  |
                                  v
      [Label builder, waits for late outcomes] -> [Train] -> [Offline gate]
                                                                  |
                    full traffic <- A/B test <- canary <- shadow <+
```

## **Deep dives:**

### 1. Labels

One training group is one page request. Each listing that was seen gets a grade.

| Grade | Evidence |
|---|---|
| 4 | Booked within 7 days, and not canceled so far |
| 2 | Saved, or the guest contacted the host |
| 1 | Opened for at least 15 seconds |
| 0 | Seen on screen and passed over |

- **Canceled booking:** It drops to grade 1 when the cancellation arrives. The guest wanted the home, but the stay did not happen.
- **Seen, not sent:** The client reports a listing as seen when half of its card is on screen for one second. Listings below the screen have no label.
- **Groups with no action:** They cannot teach the order, so I leave them out of the ranking loss. I keep a sample for the probability models.
- **Negatives:** A guest often opens many homes before booking one. The homes that were opened but not booked are the hardest and most useful comparisons.

### 2. Position bias

Guests look at the top of the page more. A simple model is P(click) = P(seen at the position) x P(liked). On this page, a position is a row, a column and a device type.

1. On 1% of traffic I swap neighboring listings at random and log the probability.
2. The click rates across swaps show how often each position is looked at. I use only listings that were on screen, because the seen event already removes the rest. Otherwise I would correct for scrolling twice.
3. I weight each positive example by 1 / propensity. A position with relative propensity 0.25 gets weight 4.
4. I cap weights at 10 to limit variance.

This weighting fits the ranking loss. The separate click and booking models of version 2 need one more change. For a clicked row with weight w, the loss is w x (-log p) + (1 - w) x (-log(1 - p)). Rows with no click keep weight 1. The probabilities then describe a home that the guest really looked at.

Using position as a training input with one fixed value at serving time is the alternative. I use one method only, because both together would correct the same bias twice.

### 3. Selection bias

Logged data covers only listings that the old ranker showed. Weights cannot repair a listing with zero chance of being shown. I therefore keep one exploration slot on each page, chosen at random from candidates above a quality floor, and I log its probability. A doubly robust estimate combines those weights with a model of the outcome, and it usually has lower variance.

### 4. Late outcomes

| Outcome | Typical delay | How I use it |
|---|---|---|
| Click, save | Minutes to hours | Fresh label for daily checks |
| Booking | Up to 7 days | Training waits until the window closes |
| Cancellation | Until check-in, perhaps months | Separate model |
| Bad stay | Days after checkout | Separate model with slow updates |

The cancellation model treats a booking that is still open as unfinished, and never as a success. A model of the cancellation rate by days since booking and days until check-in uses such data correctly.

### 5. Features

| Group | Examples | Freshness |
|---|---|---|
| User | past trips, usual price range, party size, preferred home types, loyalty, embedding | daily |
| Listing | place, price, capacity, amenities, review score and count, photo quality, policy, age | daily, with price and calendar streamed |
| Host | response rate, host cancellation rate, tenure | daily |
| Session | places viewed, average price opened, last dates used, homes skipped | seconds |
| Context, the structured query | dates, nights, guests, lead time, season, locale, device, entry surface, local supply and demand | each request |
| User x listing | distance to places viewed, price against usual price, match with preferred amenities, past views of this home | each request |
| Listing x session | similarity to homes opened, saved and skipped in this session | each request |
| Listing x context | capacity against guests, total price for these nights, price against similar homes | each request |
| Host x context | host acceptance for this lead time and stay length | each request |

- **Price:** Price against similar homes on the same nights is more useful than raw price.
- **Rates:** I smooth them as (bookings + a) / (views + b), so one early booking does not send a new home to the top.
- **Missing dates:** I pass a missing flag. I fill in likely dates only from the guest's own recent session.
- **Leakage:** Every feature is joined as of the request time. A review score that includes this stay would leak the label.
- **Sensitive traits:** I do not use protected traits of guests or hosts. Location and language can stand in for them, so I audit the results too.

### 6. Defining a session

I use two units.

- **Session:** It holds the events of one user or device until 30 minutes pass without activity. I would plot the gaps between events and set the cutoff where the short gaps end. Session features capture what the guest wants now.
- **Trip journey:** It joins sessions about the same trip, using overlapping dates and nearby places. It ends at a booking or after 30 quiet days. Trip planning often takes many sessions, so one session alone would miss most bookings.

A login joins a guest's devices. Session features use only events before the current request. A booking ends the journey, because the guest may next plan a different trip.

### 7. Building embeddings

**Listing embedding:** I treat the homes opened in one session as a sequence, and I train a skip-gram model on these sequences.

- Homes opened near each other become close in the vector space.
- The booked home is added as context for every step of its sequence, so the space reflects bookings as well as clicks.
- Some negatives come from the same market. Without them, the model learns mostly geography.
- I start with 32 values for each home. Airbnb researchers published a method of this kind at KDD 2018, so the team probably knows it well.

**User embedding:** The simple version is a time-weighted average of the homes the guest opened, saved or booked. I keep separate averages for each action, and one for skipped homes. Most guests book rarely, so a long-term vector for each user would be poorly trained. An embedding for user types, such as locale by price band by trip count, handles that case.

**New listing:** It gets the average embedding of a few nearby homes with the same type and price band. A second model that predicts the embedding from photos, text and amenities can replace this later.

### 8. Embeddings in a tree model

They work together when I turn vectors into a few meaningful numbers.

- **The problem:** A tree splits on one value at a time. One embedding dimension has little meaning alone, so the tree needs many splits to learn a similarity.
- **The fix:** I feed scalars. Examples are cosine similarity to opened homes, to saved homes and to skipped homes, and the similarity rank inside the page.
- **Other options:** A cluster ID can be a categorical feature. The output score of a two-tower neural model can also be one feature.
- **Versions:** A retrained embedding space can rotate, so raw values change meaning. Similarities computed within one version stay comparable, but their distribution can still shift. The registry therefore ties each tree model to one embedding version.

### 9. Models in order of launch

1. **Baseline:** Order by smoothed booking rate, review quality, price fit and distance to viewed places. It needs no training, and it starts the logs.
2. **Version 1:** LambdaMART trees with about 100 features and the grades above. LambdaMART compares pairs and weights each pair by the change in NDCG. Trees handle mixed features and little data, train quickly, and are easy to inspect.
3. **Version 2:** Separate tree classifiers for booking, cancellation, bad stay, save and click. Each one is calibrated, and the utility formula combines them. I need this step because LambdaMART scores are not probabilities.
4. **Version 3:** A neural multi-task model with shared lower layers and one head for each outcome. It reads listing and session sequences directly. Dense click data helps the sparse booking head.

I move to version 3 only when learning curves show that more data no longer helps the trees.

**Pre-ranker:** It is a dot product of embeddings plus a small linear model. It learns to copy the main ranker on the 1% of logged full lists. I track how many of the main ranker's true top 20 survive in its 200, and I aim for 99%.

### 10. Re-ranking

The main ranker scores each home alone, but guests see a set. I fill the page one slot at a time:

```
next = the home with the highest  U_scaled - lambda * (max similarity to homes already placed)
```

- One host may hold at most 2 of the first 10 places and at most 3 of the 20 places on the first page.
- Duplicate listings of one home appear once.
- On a blank page, at least 3 likely destinations appear in the first 20.
- One slot goes to exploration, and new homes get priority in it.
- Business rules live here in versioned settings, and never inside the training labels.

### 11. Training data and schedule

- All groups with a booking are kept: 100,000 a day x 28 days = 2.8M groups.
- Suppose 20% of requests have a click. I sample 10% of those: 50M x 0.2 x 0.1 x 28 = 28M groups, with weights that undo the sampling.
- The total is about 31M groups, or 620M rows with 20 homes each.
- I split by time: 28 days to train, the next 3 to validate and the next 4 to test. All of them must be past the 7-day window.
- I remove bots, staff traffic and degraded requests.
- Retraining is weekly at first. I also test against the same season last year, because 28 recent days cannot show a holiday.

### 12. Offline evaluation

| Metric | Purpose |
|---|---|
| NDCG@20 on grades, with propensity weights | Main measure of order |
| NDCG on booked groups only | Keeps clicks from hiding a booking loss |
| PR-AUC and calibration for each head | Checks the probabilities in the utility |
| Estimated utility on randomized traffic | Closest offline guess of the online effect |
| Survival of the top 20 | Quality of the pre-ranker |
| Places, hosts and new homes shown | Variety and supply health |

**Worked example:** The first three homes have grades 1, 0 and 4. The gain is 2^grade - 1, so the gains are 1, 0 and 15.

- DCG = 1/log2(2) + 0/log2(3) + 15/log2(4) = 1 + 0 + 7.5 = 8.5.
- The ideal order gives 15 + 1/1.585 + 0 = 15.631.
- NDCG@3 = 8.5 / 15.631 = 0.544.

I cut every metric by blank or structured request, new or returning guest, device, market, and new or established listing. Offline results decide only whether a model may enter an online test.

### 13. Online test

- **Primary metric:** Bookings per visitor that are not canceled within 14 days.
- **Supporting metrics:** Clicks, saves, time to booking, and bookings through any path on the site.
- **Guardrails:** Cancellations, refunds, support contacts, guest ratings, p95 latency, errors, share of views for new hosts, and concentration of bookings among top hosts.
- **Unit:** I randomize by user, or by device for logged-out visitors.

**Sample size:** Suppose 3% of visitors book within two weeks, and I want to detect a 1% relative change, which is 0.0003.

- n = 16 x 0.03 x 0.97 / 0.0003^2 = about 5.2M visitors in each arm, for 80% power at the 5% level.
- If 60M visitors come in two weeks, 10% in each arm gives 6M, which is enough.
- I read clicks and bookings after two weeks, and cancellations after two more. I follow the same cohort for stay quality later.

**Shared supply:** Both arms book the same homes. A treatment guest who books a home removes it from the control arm, so the measured gain can be too large. For big changes I confirm with a test that randomizes whole markets, which has less power.

**Faster screening:** Interleaving mixes two rankers in one page and counts whose homes get booked. It needs less traffic. It measures only preference between orders, so the A/B test still decides.

### 14. Serving

- Listing data sits in local memory and is updated from a stream. User and session features come from one batched read.
- Scoring all candidates of one request in one batch keeps the trees fast.
- If the feature store is late, the ranker uses defaults and missing flags.
- **Fallback order:** main ranker, pre-ranker, then a stored popular list by region. The eligibility filters and the availability recheck run in every case.
- Personal orders are kept only for the session.

### 15. Feedback loops, cold start and safety

- **Feedback loop:** Homes that are shown gain bookings and reviews, and then rank higher. Exploration, smoothed rates and exposure caps weaken this loop.
- **New guest:** The ranker uses rough location, season, locale and device, and the page shows more variety. Session features take over after a few clicks.
- **New home:** Content features and the borrowed embedding work on the first day. Its smoothed rate starts at the average for its market.
- **Host fairness:** I compare exposure across host groups at equal predicted quality, with aggregated data that legal and privacy teams approve.
- **Price fairness:** Device type may change the layout. I check that it does not steer some guests to higher prices.
- **Abuse:** Fake reviews and copied photos can raise a score. An integrity service removes clear cases before ranking.
- **Privacy:** I use coarse location, limit log retention, and respect consent flags and deletion requests in training data.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Trees first | Fast launch, works with little data | Weak on sequences, photos and text | When more data stops helping |
| LambdaMART before separate heads | Optimizes the order directly | Scores are not probabilities | When the utility needs cancellation risk |
| Completed stays as the goal | Matches real value | Rare and late labels | I add clicks and saves with small weights |
| Equal value for each booking | Does not favor expensive homes | Ignores revenue differences | When a test shows revenue can rise without hurting guests |
| Pre-ranker | Cuts the main ranker's work by 10 times | Can drop a good home | When there are few candidates, skip it |
| Listing data in local memory | No network read for each home | Each server needs 20 GB and a stream | When features outgrow memory, shard them |
| Exploration slot | Learns about new homes | Small loss of bookings now | Reduce it where the market has little new supply |
| Variety rules | Covers unclear intent | Can push down the best match | Lower lambda when dates and area are known |

## **Failure modes and monitoring:**

| Failure | How I notice | Response |
|---|---|---|
| Main ranker is slow | p95 latency, fallback rate | Serve the pre-ranker order, then add capacity |
| A feature stops updating | Age of the newest value, missing rate | Use the default, repair the stream, pause launches |
| Training and serving disagree | Daily recomputation of a sample of logged rows | Block the launch and fix the shared definition |
| Inputs drift | Population stability index above 0.2 for a feature | Check the season and the pipeline before retraining |
| Probabilities drift | Score distribution each day, and predicted against actual bookings by market | Recalibrate, then retrain |
| One segment gets worse | Bookings and cancellations by market, device and guest type | Follow the steps for a quality drop below |
| Tree and embedding versions do not match | Version check at load time | Refuse to load the model |
| Client stops sending seen events | Ratio of seen events to page loads | Exclude those days from training |
| Sold home appears | Rate of failed bookings after a click | Repair the calendar stream, and keep the recheck |
| Bookings concentrate on few hosts | Share of the top 1% of hosts | Tighten caps and review the rates |

**Launch steps:** A new model first scores copied traffic in shadow. It then takes 1% as a canary, and it moves to the A/B test. Full launch keeps a 1% holdback on the old model for some months, so I can see slow effects. The old model stays loaded for a fast rollback.

**Finding the cause of a quality drop:**

1. Check whether the drop is real. Look at logging, event counts and the metric definition.
2. Compare with the holdback. If both groups fell, the cause is probably outside the model.
3. Cut by market, device, app version, new or returning guest, and request type.
4. Check recent changes in features, models, page layout, filters and policy.
5. Check supply, prices, season and traffic mix.
6. Replay logged requests through the old and new models and compare the orders.
7. Roll back if the model or a feature is the cause. Retrain only after the data is known to be good.

## **Follow-ups:**

1. **Defining a session:** A session ends after 30 quiet minutes, and I would set this number from the measured gaps. A trip journey joins sessions about the same trip and carries the booking label. Deep dive 6 has the details.

2. **Building embeddings:** I train listing vectors from sequences of opened homes, with the booked home as extra context and negatives from the same market. The user vector is a recent average of those listing vectors. Deep dive 7 covers new homes and rare users.

3. **Embeddings with trees:** I give the tree similarities and cluster IDs, and I avoid raw dimensions. The tree model and the embedding version ship together. Deep dive 8 gives the reasons.

4. **The trigger with no query:** The page load is the trigger, and the structured context acts as the query. For a blank page, I infer likely places from the last session, past trips, rough location and season. The page then mixes several of them. A click or a filter changes the session state, and the next request uses it.

5. **Clicks and saves up, bookings flat:** I do not launch on clicks alone. I first check the confidence interval, because bookings are rarer and the test may lack power. I then check whether the gain comes from browsers who would book later, and I extend the test if so. If the interval rules out a useful gain, the model is probably promoting attractive homes that do not fit, and I lower the click weight.

6. **Offline gain, no online gain:** I check these causes in order:
   - Logged features and live features may differ.
   - The new model may have been slower or may have used the fallback often.
   - Offline labels may favor homes that the old ranker showed.
   - The re-ranker may have undone the changes at the top of the page.
   - The gain may come from clicks and not from bookings.

7. **Shared supply:** The arms affect each other, because a booked home leaves the market. The user-level result can overstate the gain. I confirm important launches with market-level randomization, and I watch total bookings by market after launch.

8. **Bookings fell by 5%:** I follow the seven steps above. The holdback is the fastest clue, because it separates a model problem from a market problem.

9. **When to go neural:** I need three signs. The tree learning curve is flat, sequences or photos show value in an offline test, and the serving budget allows the new model. The neural model must beat the trees in an A/B test, because an offline gain alone is not enough.

10. **Optimizing revenue:** I would not start there. Booking value times probability pushes expensive homes up, and guests may leave. If the business wants it, I add a capped value term with a small weight. I then watch repeat bookings and the price of homes shown.

## **What a strong answer shows at each level:**

The report is for G8. The descriptions below are this bank's own guide, and the source gives no scoring rubric.

- **Early career:** The candidate lists sensible features, picks a tree ranker, uses NDCG and proposes an A/B test. Bias, delay and fallback appear only after prompts.
- **Senior:** The candidate defines the goal before the model. The answer handles position bias and late cancellations, sets a latency budget with numbers, and includes a fallback and a rollback.
- **G8 and above:** The candidate reads the product from the picture and separates blank requests from structured ones. The answer covers the full path from logs to online testing, raises shared supply in the A/B test, and gives an ordered plan for a quality drop. The candidate also says what evidence would justify each more complex model.
