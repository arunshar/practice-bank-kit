# l072 answer: Ads bidding and pacing with an ML forecasting pipeline

**The answer in four sentences:** Two model families feed one small controller. The value models predict CTR and CVR, and they set the bid for one impression. The forecast models predict eligible traffic and the bid landscape, and together they give expected spend at any bid multiplier. The controller picks the multiplier that spends the remaining budget by the end of the day, and a separate ledger enforces the hard cap.

**Plan for a 20-minute slot:** The reported feedback was that the ML forecasting pipeline was missing, so reach it early.

| Minutes | Topic |
|---|---|
| 0 to 2 | Clarify the auction, the billing and the goal. |
| 2 to 5 | Draw the online path and give the rule-based pacer as the baseline. |
| 5 to 14 | Design the forecasting pipeline: targets, labels, features, models, training, evaluation and serving. |
| 14 to 17 | Show how the controller uses the forecasts, with one numeric example. |
| 17 to 20 | Cover delayed labels, fallbacks and the A/B test. |

All scale and dollar numbers below are assumptions for the interview. They are not LinkedIn figures.

## **Clarify:**

I would ask these questions and continue with the stated default.

| Question | Default used here |
|---|---|
| Do we run the auction, or do we bid in an outside exchange? | We run it, so we can log the price that each entrant needed to win. |
| What does the winner pay? | The winner pays the lowest price that would still have won. |
| What is the advertiser buying? | They pay per click. Some want clicks, and some want conversions within a budget. |
| What does good pacing mean? | The campaign spends its budget, stays in the auction all day, and gets the most value for the money. |
| Which period matters? | One day, with a hard daily cap. |
| May we go above the advertiser's own bid? | No. A manual bid is a maximum, so the multiplier stays at or below 1. |

**Framing:** The business problem is to maximize advertiser value under a budget, while the marketplace stays healthy for members. It splits into four predictions and one decision.

| Output | Type of task | Unit | Used by |
|---|---|---|---|
| pCTR | Binary classification with calibrated output | (request, ad) | Bid and auction rank |
| pCVR | Binary classification with delayed labels | (click, ad) | Bid for conversion goals |
| Eligible traffic | Count forecast with quantiles | (campaign, hour) | Target spend curve |
| Bid landscape | Distribution of the price needed to win | (campaign segment, hour) | Spend at each multiplier |
| Multiplier | Constrained optimization, with no learned policy | (campaign, minute) | Bidder |

## **Scale:**

- **Requests:** 1,000,000,000 / 86,400 = about 11,600 per second on average. A peak of three times that is about 35,000 per second.
- **Scoring:** Retrieval leaves about 300 ads per request. The peak is 34,700 x 300 = about 10.4 million scores per second.
- **Scoring fleet:** I assume 20,000 scores per second per core for a compact network with batching. That needs about 520 cores, or about 1,040 at 50% load. Three regions where any two can carry the peak need 1.5 times that, which is about 1,560 cores or 49 hosts of 32 cores.
- **Outcomes:** I assume 1 billion impressions per day, a CTR of 0.5% and a CVR of 5%. That gives 5 million clicks and 250,000 conversions per day.
- **Money:** At $5 per click, spend is $25 million per day. The mean campaign spends 25,000,000 / 200,000 = $125 per day, which is 25 clicks.
- **Training rows:** 28 days hold 28 billion impressions with 140 million clicks. Keeping every click and 10% of the other impressions leaves about 2.9 billion rows.
- **Forecast rows:** 200,000 campaigns x 24 hours = 4.8 million rows per refresh for one day ahead.
- **Pacing work:** Each minute, 200,000 campaigns x 20 search steps x 24 hourly buckets = 96 million simple evaluations. A few cores can do this.
- **Logs:** One 1 KB record per request is 1 TB per day. Ten losing candidates per request, drawn at random, add 2 TB per day at 200 bytes each.

**What the arithmetic teaches:** A mean campaign gets about one click per hour, so its realized spend is very noisy. The standard deviation of 25 random clicks is 5, which is 20%. The controller must therefore react to expected spend, meaning impressions x pCTR x price per click. The models must also share strength across campaigns, because one campaign has too few clicks to train on.

## **API:**

```text
Bidder, called inside the ad server for each request
  ScoreAndBid(request_id, member_ctx, placement, candidate_ad_ids[])
    -> [{ad_id, p_ctr, p_cvr, bid, multiplier, model_versions, fallback_flags}]

Pacing state, pushed to every bidder and read from local memory
  PacingUpdate{campaign_id, multiplier, participation_rate, epoch, expires_at}

Forecast service, called by the pacing controller and by the advertiser UI
  GetSupplyForecast(campaign_id, from_hour, to_hour)
    -> [{hour, eligible_p10, eligible_p50, eligible_p90}]
  GetSpendCurve(campaign_id, from_hour, to_hour, multipliers[])
    -> [{multiplier, expected_spend, expected_clicks}]

Budget ledger
  AcquireLease(campaign_id, server_group, amount, lease_id) -> {granted, expires_at}
  RecordCharge(charge_id, campaign_id, amount)   # safe to repeat with the same charge_id
```

## **Data model:**

| Table or stream | Key | Main fields |
|---|---|---|
| campaign | campaign_id | goal, daily_budget, max_bid, target_cost, targeting, time_zone |
| decision_log | request_id, ad_id | event time, feature snapshot, p_ctr, p_cvr, bid, multiplier, participation probability, model versions, won, price_to_win |
| impression, click | event_id | request_id, ad_id, position, event time |
| conversion | conversion_id | click_id, value, event time, arrival time |
| training_example | request_id, ad_id | feature snapshot, label, label age, sample weight |
| supply_forecast | campaign_id, hour, run_id | p10, p50, p90 of eligible requests |
| landscape | segment_id, hour, run_id | quantiles of the price needed to win |
| pacing_state | campaign_id | spend, expected spend, multiplier, epoch |
| budget_ledger | campaign_id, day | budget, charged, leased |
| model_registry | model_id, version | training range, feature schema, metrics, code hash, stage |

**Two times on each conversion:** The event time decides whether the conversion falls inside the attribution window. The arrival time decides when a feature or label could have been known. Mixing them up leaks the future into training.

## **Architecture:**

```text
ONLINE, 50 ms at p99
 ad request -> retrieval and -> feature -> value models -> calibrate -> bid -> auction -> ad
               eligibility      lookup     pCTR, pCVR                    ^        |
                                                                         |        |
                                    multipliers in local memory ---------+        |
                                               ^                                  |
CONTROL, every minute                          |                                  v
 budget ledger <--- charges ---- stream job <--+-------- impressions, clicks, decision log
      |                              |         |                                  |
      | hard cap and leases          v         |                                  v
      +--------------------> pacing controller-+                          immutable event store
                                     ^                                            |
FORECAST, every hour                 |                                            v
                        spend curves by multiplier                    example builder with
                                     ^                                as-of joins and label ages
                    +----------------+----------------+                           |
                    |                                 |                           v
             supply forecast                    bid landscape <------- training, evaluation gates,
             (eligible requests)                (price to win)         registry, shadow, canary
                                                                                  |
                                              value models to the bidder <--------+
```

**Online path:**

1. Retrieval returns about 300 ads that match the targeting and still have budget.
2. The bidder reads member features once per request. Ad features sit in local memory.
3. The value models score all candidates in one batch.
4. A calibration table corrects the scores.
5. The bidder reads each campaign's multiplier from local memory and computes the bid.
6. The auction ranks ads by bid x pCTR plus a member quality term, and it sets the price per click.
7. The decision log is written asynchronously, so logging never blocks the request.

**Latency budget:** Retrieval gets 10 ms, features 8 ms, scoring 15 ms, calibration and bids 1 ms, the auction 2 ms and network calls 5 ms. The total is 41 ms, which leaves 9 ms of margin.

## **Deep dives:**

### 1. From prediction to bid

For a conversion goal, the value of one click is pCVR x conversion value. The advertiser usually supplies the conversion value. If order sizes vary, a third model predicts the expected value given a conversion. The value of one impression also multiplies by pCTR.

Take Case 2. The value per click is 0.05 x $200 = $10. The value per impression is 0.008 x $10 = $0.08, which is $80 per thousand impressions. With a multiplier of 0.6, the bid is $6 per click or $48 per thousand impressions.

**Why one multiplier is enough:** Suppose the campaign buys a set of impressions with values v and prices p. It wants the largest total of (v - p) while the sum of p stays within budget B. Put a price λ on the budget. Then the campaign should win an impression exactly when v - p - λp > 0, which means p < v / (1 + λ). In an auction where the bid does not set the price, the best bid is therefore:

```text
bid = value x m,   where m = 1 / (1 + λ) and 0 < m <= 1
```

A campaign with plenty of budget has λ = 0 and m = 1. A tight budget raises λ and lowers m. If the advertiser wants the most value and does not subtract cost, the same steps give bid = v / λ. The controller logic does not change, but the cap then comes from the target cost.

This result also says that one constant multiplier for the whole day is best when the forecasts are right. Spend then rises and falls with traffic, so a perfectly flat spend rate is the wrong goal.

The derivation treats the price as independent of the campaign's own bid. That holds in a second-price auction for one slot. It is an approximation when several slots are sold together.

### 2. The rule-based pacer, which is the baseline

Each minute, the pacer compares expected spend with a target curve and nudges the multiplier:

```text
error = (target_spend(t) - expected_spend(t)) / daily_budget
m     = clip(m x exp(k x error), m_min, 1.0)
```

The step size k is small, and the change per minute is limited to about 10%. When m reaches m_min, the pacer lowers the participation rate and enters a random share of auctions.

The first target curve is a straight line over the day. Case 1 shows why that fails. At 12:00 the straight line wants $600, the campaign has spent $600, and the pacer does nothing. However, 60% of the traffic is still to come. Suppose a multiplier of 0.8 would spend $900 on that remaining traffic. The 12:00 to 18:00 block alone would then take 900 x 40 / 60 = $600, and the budget would run out at 18:00.

The pacer does react later. The error turns negative just after noon, but it starts near zero and the step size k is small, so the multiplier falls slowly at first. Without a correction, the campaign would have spent about $900 by 15:00 against a line of $750, so the correction builds up during the peak. The correction is late and sharp. The campaign pays more early in the afternoon and then bids too low for the traffic that remains.

A curve that follows forecast traffic has a target of 1,200 x 40% = $480 at noon. It shows at once that the campaign is $120 ahead. This is the first real use of an ML forecast, and the rule stays unchanged.

### 3. The ML forecasting pipeline, which is the core of the question

**What it predicts:** The controller needs one function, which is expected spend for campaign c in hour h at multiplier m.

```text
spend(c, h, m) = eligible(c, h) x participation x E[price x I(bid(m) wins)]
```

Here the price is the expected payment for one impression. I forecast the two unknown parts separately, because they have different data and different errors.

**Part A, eligible traffic:**

- **Label:** The label is the number of requests per hour that match the campaign's targeting. It counts all matching requests, including those the campaign skipped or lost, so past pacing does not bias it.
- **New campaigns:** I replay the targeting rules against a random 0.1% sample of the last seven days of requests. This gives a volume and an hourly shape with no campaign history. At about 1,000 matching campaigns per request, the job makes 7 million x 1,000 = 7 billion matches. That takes about two core-hours at 1 million matches per second. Narrow campaigns need a larger sample.
- **Baseline:** The count for the same hour one week earlier is the baseline, and any model must beat it.
- **Model:** A gradient boosted tree model forecasts the ratio between the coming hour and the replayed count. It trains across all segments, and it outputs the 10%, 50% and 90% quantiles.
- **Features:** They are hour, weekday, local holidays, country, device, placement, the last few hours against the same hours last week, product launches and the ad load setting.

**Part B, bid landscape:**

- **Label:** The label is the price per thousand impressions that an entrant needed to win. We run the auction, so we know this value for losers too. The log keeps the winner and ten random losers with their sampling probability, and training weights each row by the inverse of that probability. In an outside exchange, a loser learns only that the price was above its bid. That case needs a survival model for censored data.
- **Baseline:** The baseline is a histogram of the price to win by country, placement, audience segment and hour.
- **Model:** A quantile model predicts the distribution of the log price for the segment and hour. Sparse segments shrink toward their parent segment.
- **Output:** With price density f, the win rate at bid b is the integral of f up to b. The expected payment per auction entered is the integral of p x f(p) up to b. Both grow with b, so spend is monotone in the multiplier. The model must preserve this property.

**Joining the parts:** The forecast service applies the curve to each campaign's own values, using a stored sample of its recent pCTR and pCVR scores. It then writes expected spend and clicks for a grid of about 20 multipliers per hour.

**How the pipeline runs:**

1. Every hour, a job closes the last full hour of events and checks row counts, null rates and the match with billing totals.
2. The example builder creates labels and takes features as they were known when the forecast would have been made. For a forecast made at 09:00 for 15:00, no input may arrive after 09:00.
3. Training runs daily on eight weeks of data. The hourly run refreshes the inputs and corrects recent bias, and it does not retrain the trees.
4. Evaluation uses rolling origins. It trains up to day d, forecasts day d + 1, moves forward one day and repeats.
5. The gates compare the new model with the live model and with last week's value. A model that loses to either one is not released.
6. The registry stores the data range, the feature schema, the code hash and the metrics.
7. The new forecast runs in shadow for one day before controllers read it.

**Forecast metrics:** I use weighted absolute percentage error (WAPE) for volume, pinball loss for the quantiles, and coverage of the 10% to 90% band, which should be near 80%. The final offline test replays the controller on past days and compares the end-of-day spend error. A forecast helps only if the controller gets better.

### 4. The ML-driven controller

Every minute the controller solves one equation for each campaign:

```text
find m such that  sum over remaining hours h of spend(c, h, m) = remaining budget - pending cost
```

The left side is monotone in m, so bisection finds the answer in about 20 steps. If the full multiplier of 1 cannot spend the budget, m stays at 1 and the system warns the advertiser that the audience or the bid is too small.

For Case 1 at noon, suppose the forecast for the rest of the day is:

| Multiplier | Expected remaining spend |
|---|---|
| 0.5 | $400 |
| 0.6 | $600 |
| 0.8 | $900 |
| 1.0 | $1,100 |

The remaining budget is $600, so the controller moves the multiplier from 0.8 toward 0.6. It repeats this each minute with fresh spend and forecasts. That loop is a simple form of model predictive control.

**Feedback still matters:** The forecast can be wrong by a steady factor. The controller therefore keeps a correction ratio per campaign, which is recent expected spend at the served multiplier divided by the forecast for the same period. The ratio is smoothed and held between 0.5 and 2.

**Market effects:** All campaigns pace at the same time, so prices move when many multipliers move. Limited step sizes and an hourly refresh of the landscape keep the loop stable. I would check this in a simulator that replays auctions with all controllers running.

**Why not a learned policy:** Reinforcement learning could choose the multiplier directly. It is harder to explain to an advertiser, harder to bound, and risky to explore with real budgets. I would try it only after the forecast controller reaches its limit.

### 5. Value models: labels, features, model and calibration

**Labels:** The CTR label is 1 when a valid click follows the impression within a short window, such as 30 minutes. The CVR label is 1 when an attributed conversion happens within seven days after the click. Clicks marked as invalid by the fraud team are removed.

**Features:**

| Group | Examples |
|---|---|
| Member | Industry, seniority, coarse location, recent ad activity, where consent allows |
| Ad and advertiser | Creative type, text embedding, landing page type, smoothed past CTR |
| Context | Placement, device, hour, position in the page |
| Pair | Match between member industry and ad audience, past views of this ad by this member |
| Delivery | Frequency count for this member and campaign age |

**Leakage prevention:** The server logs the exact feature values used for each decision, and training reads those logged values. A new feature that was never logged needs an as-of join on arrival time. All splits are by time. End-of-day totals and later conversion counts are banned from the feature list.

**Baseline and model:** The first model is logistic regression with hashed features. The next is a compact neural network with embeddings and one shared lower part. It has a CTR output and a CVR output. Boosted trees are a fair middle step, but very large ID features suit embeddings better.

**Selection bias in CVR:** Conversions are seen only after clicks, while the bidder scores every impression. One remedy trains on all impressions with two losses, one for click and one for click followed by conversion. The product pCTR x pCVR fits the second label, so CVR is learned over the whole impression space.

**Sampling correction:** Keeping a share w of the negatives inflates the output q. The corrected value is p = q / (q + (1 - q) / w). For example, with w = 0.1 a raw score of 4.785% becomes 0.5%.

**Calibration:** A bid uses the absolute probability, so a score that is 20% too high makes the bid 20% too high. I fit isotonic regression on the most recent held-out hours, with Platt scaling for small slices. I then track observed clicks divided by predicted clicks by placement, country and campaign age. A slice needs about 10,000 clicks for a 1% error on this ratio, because the relative error is about 1 / sqrt(clicks).

**Winner effect:** The auction picks the highest of 300 noisy scores, so winners tend to be overestimated. Calibration must therefore be measured on won impressions as well as on exploration traffic.

### 6. Delayed conversions

Case 3 is the typical trap. Suppose the true CVR is 5% and 60% of conversions arrive within one day. If every one-day-old click without a conversion counts as a negative, the observed rate is 0.05 x 0.6 = 3%. The bid is then 40% too low.

I would use this order of solutions:

1. **Mature labels:** Train CVR only on clicks that are at least seven days old. This is unbiased but slow to notice change.
2. **Delay model:** Estimate F(e), the share of conversions that have arrived by age e. A click of age e without a conversion contributes log(1 - p x F(e)) to the likelihood. A conversion with delay d contributes log p + log f(d). Fresh clicks then help without acting as full negatives.
3. **Fast correction:** Compare fresh cohorts with the expected share at the same age, and adjust the calibration for large advertisers.

Conversions that advertisers upload in batches have their own delay curve. I would fit F by advertiser group and by reporting method.

### 7. Budget cap and the ledger

The cap lives outside every model. A replicated ledger holds the budget, and each server group takes small leases that expire. A server group without a valid lease stops bidding for that campaign.

Pay-per-click billing creates pending cost. A served impression may still turn into a click later, so the ledger subtracts served impressions x pCTR x price from the free budget. If 10,000 recent impressions are open at a pCTR of 0.5% and a price of $5, the pending cost is $250. The platform does not charge the advertiser for clicks that pass the cap.

## **Trade-offs:**

| Choice | Benefit | Cost | My decision |
|---|---|---|---|
| Rule pacer or forecast controller | The rule is simple and easy to debug. The forecast sees the evening peak in advance. | The forecast adds a pipeline that can fail. | Ship the rule first, add the traffic curve, then add the landscape. |
| Bid multiplier or random throttling | The multiplier drops the least valuable auctions first. Throttling keeps bids unchanged. | A very low bid can lose every auction. | Use the multiplier first and throttle below m_min. |
| Two forecasts or one direct spend model | Separate parts are easy to inspect and work for new campaigns. | Errors multiply. | Use separate parts, with a correction ratio at the end. |
| Fresh labels or mature labels | Fresh labels follow change. | They are biased low. | Use the delay model for CVR, and hourly calibration for CTR. |
| Large network or compact network | A large network ranks better. | It costs latency and hardware at 10.4 million scores per second. | Serve the compact model, and train it from a larger one if needed. |
| Central budget or leases | A central check is exact. | It adds a remote call to each request. | Use leases, which shrink as the budget runs down. |

## **Failure modes and monitoring:**

| Failure | What the system does |
|---|---|
| Pacing service is down. | Bidders keep the last multiplier until it expires after 10 minutes. They then use a conservative rule on local spend. Leases still bound the total. |
| Traffic forecast is late or fails its checks. | The controller uses the same hour from last week. |
| Value model times out. | The bidder uses the smoothed CTR of the ad and placement, with a lower multiplier. |
| Features are missing. | The model receives a trained missing value, and an alert fires when the missing rate rises. |
| Click stream is delayed. | Spend looks too low, which would raise bids. The controller freezes increases when the stream lag passes two minutes. |
| Conversion feed breaks for one advertiser. | Zero conversions would look like a bad campaign. The system pauses CVR updates for that advertiser and alerts the account team. |
| One region fails. | Its leases expire, and the other two regions carry the traffic. |
| New model is badly calibrated. | The canary stops automatically, and the registry restores the previous version. |

**Offline metrics:** The value models use log loss, AUC and calibration by slice. The forecasts use WAPE, pinball loss and band coverage. Controller replay reports the end-of-day spend error.

**Online metrics:**

- Advertiser value is conversions or clicks per dollar, and cost per result against the target.
- Delivery is the share of campaigns that spend 95% to 100% of budget, the share that run out early, and the hour when they do.
- Marketplace health is revenue, win rate and price per thousand impressions.
- Member guardrails are ad hides, ad reports and session length.
- System health is p99 latency, fallback rate, feature freshness and stream lag.

**A/B test:** A simple split by member is biased, because both arms spend the same campaign budget. If the new arm bids more, it takes money from the control arm. I split members into two halves and also split each campaign's budget into two halves, so each arm paces its own money. The remaining interference comes from prices and is checked with a ramp of whole markets. The release order is offline gates, shadow, 1% canary, the budget-split test and a slow ramp.

**Feedback loops:** The model trains on impressions that earlier versions chose, so an ad with a low early score may never get data again. I reserve about 1% of traffic for randomized choices among eligible ads that pass quality checks, and I log the probability of each choice. That traffic measures calibration without selection, and inverse propensity weights can correct training. Position is a training feature and is fixed to one value at serving time.

**Drift:** Alerts watch score distributions, calibration, win rate and price by slice. The largest risks are holidays, a new placement and a change in ad load. A planned ad load change must be sent to the forecast service in advance, because history cannot show it.

**Safety and fairness:** Ads for jobs, housing and credit need special limits. Protected attributes and close substitutes stay out of targeting and features, and delivery is audited by group. The system honors member consent and deletion requests in both the feature store and the training data. Hard caps, maximum bids and rate limits stay outside the models.

## **Follow-ups:**

**Can the pacer or the forecast use ML?** Yes. ML forecasts eligible traffic and the bid landscape, and the two give a spend curve per multiplier. The controller solves for the multiplier that matches the remaining budget. Deep dives 3 and 4 give the full pipeline.

**What exactly does ML forecast?** It forecasts the traffic, the price needed to win and, from those, spend at each multiplier. CTR and CVR are separate predictions about one impression.

**Is the controller normally built without ML?** I keep it as explicit control or optimization, because it must be predictable and bounded. The learning goes into its inputs. This also gives a clear fallback, since the same controller runs on last week's traffic curve.

**What if a campaign has a target cost per conversion as well as a budget?** Add a second constraint with its own multiplier. The bid must satisfy both limits, so a simple version computes one bid for each limit and uses the lower one. The cost loop is slower because conversions arrive late, and it should use predicted conversions.

**What if we bid in an outside first-price exchange?** The bid now sets the price, so the bid must be shaded. Choose b to maximize (v x m - b) x win(b), and learn win(b) from censored data.

**What changes for a one-month budget?** Add an outer loop that assigns a budget to each day from a daily traffic forecast. The daily controller stays the same.

## **What a strong answer shows at each level:**

- **Mid level:** The candidate separates CTR and CVR prediction from pacing. They write bid = value x multiplier and give a working rule-based pacer with a hard cap. They name reasonable features, a baseline, log loss and an A/B test.
- **Senior level:** The candidate designs the forecasting pipeline without being pushed. They define labels for traffic and price, evaluate by time, explain calibration, handle late conversions with numbers, and show how a forecast changes the multiplier. They have a fallback for each dependency.
- **Staff level:** The candidate derives the multiplier from the budget constraint and explains why spend should follow traffic. They see that click noise forces control on expected spend. They address shared budgets in experiments, price effects between campaigns, and the ownership lines between the auction, forecast, billing and advertiser teams.

**Common mistakes:**

- The candidate says that ML is possible for pacing and then gives no pipeline. This matches the feedback in the report.
- The candidate reports only AUC. AUC does not notice a score that is twice too high.
- The candidate treats fresh clicks without conversions as negatives.
- The candidate lets the model enforce the budget cap.
