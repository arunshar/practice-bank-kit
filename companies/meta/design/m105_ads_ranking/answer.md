# m105 answer: Ads ranking system

**Short version:** Use a funnel that cuts 10M ads to about 300, and then score those with one multi-task model. Turn each calibrated probability into expected dollars, add a user-quality term, and run an auction. Spend most of the interview on the data loop, the features and calibration, because the reports say that interviewers press there.

**Plan for 45 minutes:** Spend 5 minutes on scope and the objective, 5 on scale, 5 on the pipeline, 10 on data and features, 5 on the model, 8 on calibration and the auction, and 7 on metrics and failures. If the interviewer asks about data early, stay there and shorten the model part.

All traffic and capacity numbers below are assumptions for sizing. They are not Meta figures.

**Clarify:**

I would ask these questions and state my default for each one.

| Question | Default |
|---|---|
| What does the advertiser pay for? | Bids can be per impression, per click or per conversion. |
| What do we optimize? | We maximize total value, which is advertiser value plus a user-quality term. |
| Which surface? | One feed surface comes first. The surface is a feature, so others can follow. |
| How many slots? | About 3 ads are shown per request. |
| How fast? | The whole request takes at most 150 ms at p99. |
| Which limits are hard? | Policy, targeting, budget, frequency caps and user ad settings are hard limits. |
| What is out of scope? | Ad creation, billing details and campaign screens are out of scope. |

**Framing:** For each (user, ad, context), predict P(click), P(conversion given click) and signals of a bad experience. The machine learning task is probability estimation, because the auction multiplies the outputs by money. A model that only sorts ads well is not enough.

**Objective:** The score for one ad, in dollars per 1,000 impressions, is:

```text
eCPM  = bid_per_1000                              impression bid
eCPM  = 1000 * bid * pCTR                         click bid
eCPM  = 1000 * bid * pCTR * pCVR                  conversion bid

total_value = pacing * eCPM + quality
quality     = w1 * value(good dwell) - w2 * P(hide or report)
```

The weights w1 and w2 convert user signals to dollars. I set them with long-running holdouts that measure retention, because short click tests hide the harm of bad ads.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Ad requests per day | 2B users x 20 | 40B |
| Average request rate | 40B / 86,400 s | about 463K per second |
| Peak request rate | 463K x 2.5 | about 1.16M per second |
| Impressions per day | 40B x 3 | 120B |
| Clicks per day | 120B x 1.5% | 1.8B |
| Conversions per day | 1.8B x 2% | 36M |
| Heavy-ranker scores at peak | 1.16M x 300 ads | about 348M per second |
| Pre-ranker scores at peak | 1.16M x 2,000 ads | about 2.3B per second |

**Accelerators:** Suppose that one accelerator scores 500K (user, ad) pairs per second. The peak then needs 348M / 500K = 696 accelerators. At 60% target utilization, that is about 1,160. I would measure the real rate, because this one number sets the cost.

**Training data:** At 2 KB per example, raw impressions take 120B x 2 KB = 240 TB per day. If I keep all 1.8B clicks and 5% of the 118.2B negatives, I keep 1.8B + 5.9B = 7.7B rows. That is about 15.4 TB per day. The sampling changes the base rate, so I must correct it later.

**Embeddings:** A table with 2B hashed rows, 64 dimensions and 4 bytes per value takes 512 GB. It does not fit on one accelerator, so I shard it. Storing it as int8 cuts it to about 128 GB.

**Conversion sparsity:** Clicks outnumber conversions by 50 to 1. This is why the conversion head shares lower layers with the click head, and why calibration by small segment is hard.

**API:**

```text
POST /v1/ads:select
  request:  request_id, user_id, surface, slots[], device, locale, client_time
  response: request_id, ads[ {ad_id, creative_id, slot, tracking_token} ], ttl_s

POST /v1/ad-events                     (batched by the client)
  events[ {event_id, tracking_token, type, client_time, dwell_ms} ]
  type is one of: impression, click, hide, report

POST /v1/conversions                   (sent by the advertiser's site, app or server)
  {event_id, advertiser_id, event_name, value, event_time, match_keys}
```

- The tracking token is signed. It ties an event to the request, the ad, the slot and the price, so a client cannot change them.
- Event writes are idempotent on event_id, because clients retry.
- An impression counts only when the ad was visible on the screen. A served ad that nobody saw is not a negative example.
- If the call fails or times out, the surface shows organic content and no ad.

**Data model:**

| Store | Key | Content | Notes |
|---|---|---|---|
| Ad index | targeting terms to ad ids | Active ads, bid type, bid, status | Kept in memory and updated from a change stream |
| Ad embeddings | ad_id | Two-tower vector, model version | Rebuilt when the tower changes |
| Online features | user_id, ad_id, advertiser_id | Counters and recent event sequences | Read in one batch per request |
| Frequency counters | (user_id, campaign_id) | Impressions in a rolling window | Updated within seconds |
| Budget state | campaign_id | Spend and pacing multiplier | Owned by the pacing service |
| Auction log | request_id | Candidates, features, raw and calibrated scores, bids, prices, versions | Append only, full for winners and sampled for losers |
| Event log | event_id | Impressions, clicks, hides, conversions | Append only and deduplicated |
| Training table | (request_id, ad_id) | Logged features and labels | Partitioned by impression time |

**Architecture:**

```text
 client --> Ad service --> feature fetch (user, context, sequences)
                |
                v
        1. Retrieval        10M ads -> 2,000
           targeting index + two-tower search + exploration pool
                |
                v
        2. Filters          policy, budget, frequency cap, user settings
                |
                v
        3. Pre-ranker       up to 2,000 -> 300   (small distilled model)
                |
                v
        4. Heavy ranker     300 -> pCTR, pCVR, dwell, hide/report
                |
                v
        5. Calibration      raw score -> probability
                |
                v
        6. Auction          total value, diversity rule, price
                |
                v
            3 ads -----------------> client
                |                       |
                v                       v
           auction log             event log  <-- advertiser conversions
                 \                    /
                  v                  v
              stream join on request_id and ad_id
                        |
                        v
        training table -> trainer -> checks -> model registry
                                                   |
                                                   v
                                       ranker and calibrator
```

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Feature fetch | 20 ms |
| Retrieval and filters | 25 ms |
| Pre-ranker | 15 ms |
| Heavy ranker with calibration | 50 ms |
| Auction | 10 ms |
| Network and slack | 30 ms |
| Total | 150 ms |

**Where the frequency cap goes:** The reported pipeline applies diversity and frequency caps in a re-rank step after the auction. I move the hard cap before the ranker, because scoring an ad that cannot be shown wastes compute. I place the diversity rule inside the auction. If a later step changes the winner, the price from the auction no longer matches the ad that is shown.

**Deep dives:**

**1. Data collection and labels:**

I would lead with this part when the interviewer asks where the data comes from.

- **Log features at serving time:** The ranker writes the exact feature values that it used. Rebuilding them later can leak future information, such as a click count that already includes this click. It also causes training and serving values to differ.
- **Join:** A stream job joins auction rows with events by request_id and ad_id. Late events go to a correction path that updates the training table.
- **Click label:** A visible impression with a click inside a short window, such as 30 minutes, is positive. Very short accidental clicks can be marked as low quality with the dwell signal.
- **Conversion label:** A conversion is matched to the last click within 7 days. The advertiser reports it, so it can be late, repeated or missing. I remove repeats with event_id and track the match rate for each advertiser.
- **Negative signals:** Hides and reports are rare, but they are clear signs of harm. They get their own head.
- **Invalid traffic:** Bot and fraud clicks are filtered before training and billing. The same filter version must feed both.
- **Data checks before training:** The job checks schema, value ranges, null rates, row counts, label rates and time order. A failed check stops the model push, and the old model stays live.

**Delayed conversions:** A row that is one hour old may still convert on day 5. If I call it negative now, the model learns a rate that is too low. If I wait 7 days, the model misses new ads. I use this plan:

1. The base model trains on rows whose 7-day window is closed.
2. A fresher model trains on recent rows. It learns the delay between click and conversion along with the conversion rate, so an open row counts as "not yet known" in part.
3. The evaluation always uses closed windows, so a delay mistake cannot hide.

**Sample selection:** P(conversion given click) is trained only on clicked rows, but it is used on every candidate. I train the product P(click and conversion) on all impressions with one shared network, and I obtain the conversion head from that product. This is the ESMM idea. It uses the full impression space and helps with sparse labels.

**Exploration:** The log holds results only for ads that won. I reserve a small share of traffic, such as 1%, where the choice is partly random and the probability of each choice is logged. That slice supports unbiased checks and helps new ads.

**2. Features:**

The source suggests practicing these five groups until you can list them in one minute.

| Group | Examples |
|---|---|
| User | Allowed profile fields, recent activity, interest embedding, past ad click rate |
| Ad | Creative embedding from image and text, advertiser, vertical, landing page type, ad age |
| Context | Slot, surface, device, connection, hour, day of week |
| Cross | User with vertical, user with advertiser, slot with creative type |
| Sequence | Last 100 engagements or conversions with item, action and time gap |

- **Counters:** I use click and conversion rates over several windows, such as 1 hour, 1 day and 30 days. I smooth each rate as (clicks + a) / (impressions + a + b), so an ad with 2 impressions does not get an extreme value.
- **Large ids:** User, ad and advertiser ids are hashed into embedding rows. Rare ids share rows. Content embeddings carry most of the signal for new ads.
- **Sequence:** The candidate ad attends over the user's recent events. This gives a different summary for each ad, which a fixed average cannot do.
- **Position:** The slot affects clicks even when the ad is equally relevant. I give position to a small side network during training. At serving time I score all ads at one reference position, and I apply a slot factor in the auction.
- **Freshness:** Streaming counters matter most for new ads and for frequency. I would confirm this with an ablation before I pay for more streaming features.
- **Sensitive data:** I exclude sensitive traits. Housing, employment and credit ads need tighter rules for targeting and delivery, so I use a restricted feature set for them.

**3. Model and baseline:**

- **Baseline 1:** The smoothed historical click rate of the ad, times the bid, sets the floor.
- **Baseline 2:** Logistic regression with crossed and hashed features is well understood. It is fast and often close to calibrated on its training distribution.
- **Retrieval:** A two-tower model encodes the user and the ad. Ad vectors are computed ahead of time. Targeting must hold during the search, because filtering afterward can leave too few ads.
- **Pre-ranker:** A small model learns to copy the heavy ranker's scores. I measure how often the heavy ranker's best ads survive this step.
- **Heavy ranker:** Embeddings and dense features go into a DCN-V2 cross network beside a deep network. Each cross layer computes `x_next = x0 * (W x + b) + x`, where `*` is elementwise. This builds feature crosses directly. DLRM is a good alternative, and it uses dot products between embeddings.
- **Multi-task heads:** MMoE has several shared expert networks, and each task has its own gate over them. Clicks and hides can conflict, and separate gates reduce that conflict.
- **Loss:** I use a weighted sum of binary cross-entropy losses. Cross-entropy is a proper scoring rule, so it rewards correct probabilities. A pure pairwise ranking loss would not fix the probability scale.

I would add a larger architecture only after features and data stop giving gains. That order also matches what candidates report about the interviewer's interest.

**4. Calibration:**

**Three-sentence pitch:** The auction multiplies our probability by a bid, so an error in the probability becomes an error in dollars. I measure it with a reliability diagram, expected calibration error (ECE) and the ratio of predicted to actual events in each segment. I repair it with Platt scaling or isotonic regression on recent held-out data, and I add per-segment correction when the traffic mix shifts.

**Worked example:** These are the three ads from the question.

| Ad | eCPM arithmetic | eCPM | Quality | Total value |
|---|---|---|---|---|
| A | 1000 x $2.00 x 0.010 | $20 | +$1 | $21 |
| B | 1000 x $40.00 x 0.015 x 0.03 | $18 | $0 | $18 |
| C | impression bid | $12 | +$1 | $13 |

A wins. Now suppose that the model overestimates B by 1.5 times. B's value becomes $27, so B wins over A at $21. The slot then creates $18 of total value when it could create $21. The second-price rule sets B's price at $21 per 1,000 impressions, and the billing event decides who loses money:

- **B is billed per impression:** B bids for conversions but pays $21 per 1,000 impressions, and it truly receives $18 of value. The advertiser loses $3.
- **B is billed per conversion:** The model expects 0.675 conversions per 1,000 impressions, so the price is $21 / 0.675 = $31.11 per conversion. Only 0.45 conversions happen, so the platform collects $14. It would have collected $17 from A.

**Why AUC misses this:** Multiplying every score by 1.5 leaves AUC unchanged. If all ads were click bids with no quality term, the winner would also be unchanged. The real auction mixes bid types, a quality term and a price floor, so even a uniform error changes winners and prices. An error in only one segment is worse, because it shifts spend toward that segment.

**Correcting for sampled negatives:** I kept a share w = 0.05 of the negatives. A raw model output q must be mapped back:

```text
p = q / (q + (1 - q) / w)

q = 0.20, w = 0.05
p = 0.20 / (0.20 + 0.80 / 0.05) = 0.20 / 16.20 = 0.0123
```

Without this step, the model would report 20% when the true rate is about 1.2%.

**Choosing the method:**

| Method | Strength | Weakness |
|---|---|---|
| Platt scaling | It has two parameters, so it works on little data. | It assumes a sigmoid-shaped error. |
| Isotonic regression | It fits any increasing curve. | It needs much more data, and it creates flat steps with ties. |
| Per-segment factor | It fixes a bias in one vertical or surface. | Small segments are noisy. |

- I fit Platt scaling globally on the most recent held-out hours, and I refresh it often. I use isotonic regression where a head has millions of events.
- Segment factors shrink toward the global value. A segment with n conversions has a relative error of about 1 / sqrt(n), so 400 conversions give about 5%. Below that count, I trust the global value more.
- ECE groups predictions into bins and averages the gap between the predicted and the observed rate, weighted by bin size. I use bins with equal counts, because most click predictions are close to zero.
- **Winner's curse:** The auction picks the highest score, so it favors ads whose score is too high by chance. I check calibration on winning impressions and also on exploration traffic. A model can look calibrated on average and still overestimate its winners.

**5. Auction and pricing:**

- **Ranking:** Sort by total value, subject to the diversity rule and a price floor.
- **Price for one slot:** The winner pays the smallest amount that would still win. In the example, A needs a total value of $18 to match B. A already has $1 of quality, so it needs an eCPM of $17. A is expected to give 10 clicks per 1,000 impressions, so the price is $1.70 per click. This is below A's $2.00 bid.
- **Several slots:** A generalized second-price rule is simple, but truthful bidding is not always best for the advertiser. A VCG auction charges each winner for the value that it takes from others. It supports truthful bids in theory, and it is harder to explain and compute. I would choose VCG, because slots vary in value and a quality term is present.
- **Pacing:** A multiplier between 0 and 1 lowers the effective bid when a campaign spends too fast. This spreads the budget over the day. It is better than stopping the campaign at noon.

**Offline metrics:**

- **Ranker:** I report normalized entropy, which is the log loss divided by the log loss of always predicting the average rate. I also report AUC within a request and the calibration ratio per segment.
- **Retrieval and pre-ranker:** I report the share of the heavy ranker's top ads that survive.
- **Auction replay:** I rerun logged auctions with new scores to estimate changes in winners and prices. This estimate is limited, because the log has no outcome for an ad that was never shown.
- **Split:** I split by time. A random split would leak later behavior into training.

**Online metrics:**

- **Main:** Total value per 1,000 impressions is the main metric. I also show revenue per 1,000 impressions and the click rate.
- **Advertiser:** I track advertiser return on investment (ROI), usually through return on ad spend, and conversion lift. Lift compares users who could see the ad with a random holdout that could not. It measures conversions that the ad caused, and attributed conversions do not show that.
- **Guardrails:** I track long-term retention, hide and report rates, ad load, latency and calibration.
- **Shared budgets:** In a user-split test, both arms spend the same campaign budgets, so one arm can take money from the other. I split each budget between arms in proportion to traffic. This is called a budget-split test.

**Serving:** The user part of the network runs once per request, and its result is reused for all 300 ads. Ads are scored in one batch. Embedding shards sit near the accelerators, and hot rows are cached. Weights use lower precision after a check of both normalized entropy and calibration.

**Model updates:** The dense network retrains daily, and embeddings and calibration update more often from the stream. A new model passes offline gates, then shadow traffic, then a small share of live traffic. The model and its calibrator ship as one version, because the calibrator is only valid for the model that it was fitted on.

**Feedback loops:** Ads with early good luck win more, collect more data and keep winning. The exploration share, content embeddings and uncertainty bonuses for new ads reduce this effect. A long-running holdout that keeps an older model shows whether many small launches add up.

**Safety:** Policy checks come before ranking, and the serving path checks the status again. Users can hide ads and change their ad settings, and those choices are hard limits. I audit delivery for housing, employment and credit ads, since a ranker can skew delivery even when targeting is broad. Personal data has a retention limit, and deletion requests reach the logs and the training table.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Funnel with four stages | The heavy model sees only 300 ads. | Early stages can drop the best ad. | I would raise the 300 limit if survival is low. |
| One multi-task model | Sparse tasks share signal, and serving is cheaper. | Tasks can conflict. | I would split a head out if it hurts pCTR. |
| Separate calibration layer | It can update within an hour, and it is easy to inspect. | It is one more part to version. | I would drop it only if the raw model stays calibrated. |
| Sampled negatives | Training data falls from 240 TB to about 15 TB per day. | It needs the correction formula. | I would keep more negatives if rare segments suffer. |
| Random exploration | It gives less biased data and helps new ads. | It costs some revenue now. | I would tune the share by its long-term value. |
| Quality term in the auction | It protects retention. | It lowers short-term revenue. | Long holdouts set the weight. |
| 7-day attribution window | It captures slow purchases. | Labels are late. | I would use a shorter window for fast purchases. |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Miscalibration in one segment | The predicted-to-actual ratio leaves the band of 0.95 to 1.05 with enough events. | Refit the calibrator, or return to the last good version. |
| Advertiser conversion feed stops | The conversion count for one advertiser falls sharply while clicks stay flat. | Exclude the rows from training. Do not label them negative. |
| Feature store outage | The null rate or fetch latency rises. | Use default values that also appeared in training, and shed optional features. |
| Training and serving values differ | Logged values do not match recomputed values. | Block the model push and fix the feature. |
| Heavy ranker overload | p99 latency exceeds 50 ms. | Cut 300 ads to 150, and then use calibrated pre-ranker scores. |
| Budget overspend | Spend passes the pacing plan because counters are late. | Lower the multiplier early, and keep a safety margin near the end of the budget. |
| Traffic mix shift, such as a holiday | Score distributions and segment shares move. | Refresh calibration more often and widen alerts. |
| Click fraud | The click rate rises with no conversions from a small set of sources. | Filter the events, refund the advertiser and remove the rows from training. |

**Alert design:** Conversion calibration cannot be read in real time, because labels are late. I alert on click calibration within the hour. For conversions, I compare rows of the same age, such as the rate at 24 hours after a click against the usual rate at 24 hours.

**Fallback order:** The service tries the heavy ranker first, then the pre-ranker with its own calibrator, and then smoothed historical rates. If all three fail, it shows no ad. An ad that ignores policy or budget is worse than an empty slot.

**Follow-ups:**

1. **Why does the auction need calibration?** A recommender needs only the order. The auction compares money across bid types and sets prices, so the size of each probability matters. The worked example shows a 1.5 times error that changes the winner. It costs the advertiser $3 per 1,000 impressions under impression billing, and it costs the platform revenue under conversion billing.
2. **Where does training data come from?** The ranker logs its features at serving time. A stream job joins them with visible impressions, clicks and advertiser conversions. Labels close after a fixed window, and quality checks run before training.
3. **How do you measure and repair calibration?** Use the reliability diagram, ECE with equal-count bins and the ratio per segment. Undo the negative sampling first, then fit Platt scaling or isotonic regression on recent held-out data. Shrink small segments toward the global value.
4. **How do you train on late conversions?** Train a base model on closed windows and a fresher model that includes the delay. Evaluate both on closed windows only.
5. **How do you treat a new ad?** Start from its content embedding and the average rate of its advertiser and vertical. Give it a small exploration budget, and let its own data take over as impressions grow.
6. **How do you run a fair test with shared budgets?** Split each campaign budget between the arms in proportion to traffic. Each arm then spends only its own money.
7. **What changes when conversion data is incomplete?** Some conversions arrive only as delayed totals for a campaign. I train row-level models on the users who allow it, and I use the campaign totals to correct the predicted level. Lift tests with holdouts check the result. I do not try to identify users who opted out.

**What a strong answer shows at each level:**

- **E4:** The candidate draws the funnel, names sensible features and labels, and writes the eCPM formula correctly for each bid type. The candidate explains that calibration matters because probabilities are multiplied by bids.
- **E5:** The candidate also drives the round. The answer logs features at serving time, corrects sampled negatives, treats late conversions and checks calibration per segment. It names a baseline and connects offline gains to a sound online test.
- **E6:** The candidate also reasons about the whole market. The answer covers the winner's curse, pricing that matches the final ranking, budget interference between test arms and long-term user cost. It explains which investment comes first and what evidence would change that choice.

**Common mistakes:**

- The candidate spends 20 minutes on model layers and never explains the labels.
- The candidate uses bid x pCTR x pCVR for a click bid.
- The candidate reports only AUC.
- The candidate treats an open conversion window as a negative label.
