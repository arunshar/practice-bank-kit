# i045 answer: ML design: ranking model for ads launched in the last 7 days

**Short version:** Predict from what is known at launch, which is the creative, the advertiser and the context. Correct that prediction with the ad's own results as they arrive, and trust those results only as much as their volume deserves. Explore with a capped budget that the platform pays for. Hand the ad to the main ranker as evidence grows.

**Plan for 45 minutes:** Spend 5 minutes on scope and the objective, 4 on scale, 5 on the architecture, 8 on training data, 8 on features and the model, 7 on exploration, 5 on evaluation and 3 on the handover. Check the round length with the interviewer first.

All traffic, cost and capacity numbers below are assumptions for sizing. They are not Pinterest figures.

**Clarify:**

| Question | Default |
|---|---|
| What counts as new? | The ad first became able to serve at most 7 days ago. |
| What do advertisers pay for? | Bids can be per click or per conversion. |
| What do we optimize? | We maximize expected advertiser value minus a cost for bad user experience. |
| What does the main ranker return? | It returns calibrated click, conversion and hide probabilities. |
| Do new ads reach the ranker at all? | Retrieval must reserve places for them, or this model has nothing to score. |
| May we spend revenue on learning? | Yes, up to a fixed budget that the business approves. |

**Framing:** For each (user, new ad, context), predict P(click), P(conversion given click), P(hide) and conversion value. Also report how uncertain the ad-level part of each prediction is. The auction multiplies probabilities by money, so the size of each probability matters as well as the order.

**Objective:** The score is in dollars per 1,000 impressions.

```text
click bid        value = 1000 * bid * pCTR
conversion bid   value = 1000 * bid * pCTR * pCVR
value-based bid  value = 1000 * pCTR * pCVR * E[order value] / target_ROAS

score = value - 1000 * hide_cost * pHide
```

`target_ROAS` is the return on ad spend that the advertiser asks for. At a target of 4, a $40 order justifies a bid of $10.

CTR alone rewards clickbait. GMV alone starves advertisers who sell cheap goods or want visits. Revenue alone hides the damage that bad ads do to retention. I set `hide_cost` from long-running holdouts that measure retention.

**Why new ads are hard:**

- **Labels are sparse:** A new ad may have no click at all, and even a good ad often looks bad early. An ad with a true click rate of 1% has a 37% chance of zero clicks in its first 100 impressions.
- **Calibration is unstable:** The main ranker relies on ad ids and ad counters. These inputs are empty for a new ad, so its probabilities can be far off.
- **Selection bias exists:** Only ads that win impressions produce labels. An ad that is scored too low at launch may never get the chance to prove the score wrong.
- **Conversions are late:** A click from today may convert next week, after the ad has left this model.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Ad requests per day | 100M x 20 | 2B |
| Request rate | 2B / 86,400 s | about 23K per second on average, and 58K at a 2.5x peak |
| Impressions per day | 2B x 4 | 8B |
| New ads live at one time | 200K x 7 days | 1.4M |
| New-ad impressions per day | 8B x 10% | 800M |
| Impressions per new ad per day | 800M / 1.4M | about 571 |
| Clicks per new ad in 7 days | 571 x 7 x 1% | about 40 |
| Conversions per new ad in 7 days | 40 x 2% | about 0.8 |
| New-ad scores at peak | 58K x 200 candidates x 20% | about 2.3M per second |

These are averages, and most new ads get less because a few ads take a large share.

**Impressions needed to measure one ad:** For a rate p and a relative error r, the count is n = (1 - p) / (p r^2).

| Goal | Arithmetic | Impressions |
|---|---|---|
| CTR of 1% within 20% | 0.99 / (0.01 x 0.04) | 2,475 |
| CTR of 1% within 10% | 0.99 / (0.01 x 0.01) | 9,900 |
| Conversion per impression of 0.02% within 20% | 0.9998 / (0.0002 x 0.04) | about 125,000 |

**What the numbers decide:** An average ad can teach us its click rate within a week. It cannot teach us its conversion rate. So clicks can be corrected per ad, while conversions must borrow strength from the campaign, the advertiser and the category.

**Exploration cost:** I give each launched ad 500 protected impressions. That is 200K x 500 = 100M per day, or 1.25% of traffic. Suppose that an explored impression loses $1.50 per 1,000 against an average of $5.00. The cost is then $150K per day against $40M, which is 0.375% of revenue. Giving every ad 2,475 impressions would use 6.2% of traffic. That is too much, so the launch prediction must do most of the work.

**Compute:** All candidates need 58K x 200 = 11.6M scores per second at peak. If one accelerator scores 500K pairs per second, that takes 23 of them, or 39 at 60% use. The new-ad head shares the main network, so it adds little to this.

**Storage:** Evidence for 1.4M ads at 200 bytes each is 280 MB. Content vectors for 10M ads with 256 floats take 10.2 GB. Both fit in memory.

**API:**

```text
RPC ScoreNewAds                         (called inside the ad request)
  request:  request_id, user_context, candidates[ {ad_id, age_hours} ]
  response: per ad: p_click, p_conv, p_hide, exp_value,
            multiplier_shape, multiplier_rate, weight_new, versions

EVENT ad.launched                       (from the campaign system)
  {ad_id, advertiser_id, campaign_id, creative_id, bid_type, launch_time}

EVENT ad.outcome                        (joined stream)
  {event_id, request_id, ad_id, type, p_click_at_serve, was_explored, event_time}

GET /v1/ads/{ad_id}/learning-status     (shown to the advertiser)
  {phase, impressions, protected_impressions_left}
```

- Outcome events carry the probability from serving time. The system needs it to count expected clicks.
- Event writes are idempotent on `event_id`, because clients retry.
- If the call fails, the caller falls back to the launch prior for each ad.

**Data model:**

| Store | Key | Content | Notes |
|---|---|---|---|
| Launch profile | ad_id | Content vectors, landing page signals, category, duplicate group | Built before the ad can serve |
| Group priors | advertiser, campaign, category | Smoothed click, conversion and hide levels with counts | Kept as daily snapshots for training |
| Evidence | (ad_id, task) | Expected events E, actual events C, last update | Updated within a few minutes |
| Exploration ledger | ad_id, user_id, day | Protected impressions used, subsidy spent | Enforces every cap |
| Decision log | request_id | Candidates, features, base and final probabilities, draw, versions | Full for shown ads and sampled for others |
| Training table | (ad_id, snapshot_age, impression_id) | Inputs as known at that age, and later outcomes | Partitioned by launch date |

**Architecture:**

```text
 ad.launched --> content encoders --> launch profile, group priors
                                              |
 request --> retrieval --> filters --> pre-ranker --> shared backbone
             (new-ad quota) (policy,                   |          |
                             budget, caps)        new-ad head   main head
                                                       |          |
                                                  calibration  calibration
                                                       |          |
                         evidence store ------> ad multiplier     |
                             ^                         |          |
                             |                         +-- blend -+
                             |                              |
                             |                        final check
                             |                              |
                             |                auction with capped exploration
                             |                              |
                             +--- outcome stream <--- shown ads
                                        |
                                        v
                        training table (snapshots by ad age)
                                        |
                                        v
                       trainer --> gates by age --> registry
```

**Why retrieval appears here:** A ranker cannot help an ad that never becomes a candidate. I reserve a quota for new ads in retrieval and in the pre-ranker, and I find them with content vectors because they have no id vector.

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Feature and evidence fetch | 15 ms |
| Retrieval and filters | 20 ms |
| Pre-ranker | 10 ms |
| Backbone, both heads and calibration | 35 ms |
| Multiplier, blend and auction | 5 ms |
| Network and slack | 15 ms |
| Total | 100 ms |

**Deep dives:**

**1. Features, sorted by trust:**

| Trust at launch | Features | Reason |
|---|---|---|
| High | Image, video and text vectors, title, category, format, landing page quality, domain reputation | They exist before the first impression. |
| High | User interests, recent activity, search query, surface, device, time | They do not depend on the ad's age. |
| Medium | Advertiser and campaign history, targeting settings, audience match | They are strong for known advertisers and empty for first-time ones. |
| Medium | Bid, budget, objective, pacing state | They are always present, but advertisers can change them in response to delivery. |
| Low | The ad's own live clicks and conversions | They are noisy, so they enter only through the smoothed multiplier. |
| Not used | The learned vector of the ad id | It is close to random for a new ad. |

- **Matching:** The most useful cross feature compares the ad's content vector with the vectors of pins that the user recently saved or clicked.
- **Age:** I use the age buckets 0 to 1 hour, 1 to 24 hours, 1 to 3 days and 3 to 7 days.
- **Missing history:** Each group prior comes with its count. The model can then tell "no history" apart from "bad history".
- **Bid and budget:** I test them with an ablation. If the click head depends on the bid, an advertiser could change the predicted click rate by changing the bid.

**2. Training data:**

I would train on older ads, because a week of new ads holds too few labels. The rule is that an old ad must look exactly as it looked when it was new.

1. **Take snapshots:** For each past ad, I rebuild its state at launch and at ages of 1 hour, 1 day and 3 days. Each row holds only what was known at that age, and its labels come from later impressions. A snapshot at 7 days checks the handover to the main ranker.
2. **Keep every launch:** I include ads that failed or were paused early. If I sample only ads that survived to maturity, the model learns from winners and its predictions are too high.
3. **Hide the id:** The new-ad path never sees the ad-id vector. The shared backbone also trains with random id dropout, so it learns to work without one.
4. **Cap large ads:** A few ads hold most impressions. I cap the weight of each ad so that the model learns across ads.
5. **Follow recent launches:** Recent cohorts get more weight. I also train a small classifier to tell current launches from old ones, and I use its clipped odds as weights.

| Mismatch | Fix |
|---|---|
| Old ads have counters that new ads lack. | Build snapshots from values as they were at that age. |
| Mature ads are the survivors. | Sample from all launches. |
| Labels exist only for ads that the old policy chose. | Use the randomized slice with logged probabilities for correction and checks. |
| Creatives and seasons change. | Weight by recency and by the domain classifier. |

**Labels:** A visible impression with a click within 30 minutes is a positive example. Conversions use a 7-day window. I train conversions on all impressions through the product P(click) x P(conversion given click). This avoids learning from clicked rows only.

**Late conversions:** An open window is not a negative label. I train the main conversion model on closed windows. For evidence, I count expected conversions only to the degree that they should have arrived already. Suppose that an ad has 20 clicks with a predicted CVR of 5%, and that 40% of conversions usually arrive by now. The expected count is 20 x 0.05 x 0.4 = 0.4, and not 1.0.

**Volume:** Launches from 180 days give 800M x 180 = 144B impressions. I keep the 1.44B clicks and 5% of the negatives, which is 7.13B. The total of 8.57B rows takes about 8.6 TB at 1 KB per row. Sampled negatives inflate the output q, so I map it back with w = 0.05:

```text
p = q / (q + (1 - q) / w)
```

**Split:** I split by launch date, and no ad appears on both sides. I also report a separate slice for advertisers that never appear in training. A random split by impression would leak each ad's click rate.

**3. Model and baselines:**

- **Baseline 1:** Use the smoothed click rate of the advertiser and category, times the bid.
- **Baseline 2:** Use the current main ranker with missing ad features. This is the system that we must beat.
- **Baseline 3:** Train gradient-boosted trees on the launch features. They are quick to build, and they show how much the content features help.

The proposed model has five parts:

1. **Shared backbone:** It is trained on all ads, so it learns user and context behavior from far more data than new ads can give.
2. **Content tower:** Frozen image and text encoders feed small trained layers. The tower also learns to predict the id vector that a similar mature ad ended up with. That predicted vector fills the empty id slot.
3. **New-ad head:** A small head handles ages 0 to 7 days. It has gated experts for clicks, conversions, hides and order value, since these tasks can conflict.
4. **Calibration:** Platt scaling is fitted on recent new-ad traffic after the sampling correction. It has one global fit plus a correction for each age bucket, and small buckets shrink toward the global fit.
5. **Ad multiplier:** A Bayesian layer corrects each ad with its own results.

I train the head with cross-entropy, because that loss rewards correct probabilities.

**The ad multiplier:** Raw click rates are unfair, because one ad may have been shown to better users or in better slots. I compare actual clicks C with expected clicks E, which is the sum of the calibrated probabilities at serving time.

```text
m ~ Gamma(shape = a, rate = a)              before launch, mean 1
m | data ~ Gamma(shape = a + C, rate = a + E)
mean of m = (a + C) / (a + E)
pCTR = p_base(user, ad, context) * mean of m      (clipped to at most 1)
```

The value `a` says how many expected clicks the launch prediction is worth. I fit it on past launches by maximum likelihood. First-time advertisers should get a smaller `a`, because their launch prediction is less reliable. This table uses a = 10 and a base rate of 1%, except that N4 has a base rate of 0.9%.

| Ad | E | C | Raw click rate | Multiplier | Corrected pCTR |
|---|---|---|---|---|---|
| N1 | 0 | 0 | none | 10 / 10 = 1.00 | 1.00% |
| N2 | 0.5 | 2 | 4.00% | 12 / 10.5 = 1.14 | 1.14% |
| N3 | 30 | 60 | 2.00% | 70 / 40 = 1.75 | 1.75% |
| N4 | 18 | 9 | 0.45% | 19 / 28 = 0.68 | 0.61% |

- **No double counting:** The ad's own counts enter only through this layer. The head does not read them as features.
- **E uses the base probability:** I sum the probability before the multiplier. If I summed the corrected value, the evidence would cancel itself.
- **Conversions:** The same layer runs at the campaign and advertiser level. An ad multiplier for conversions stays close to its group value, because 0.8 conversions say almost nothing.
- **Example with late labels:** The ad above has 0.4 expected conversions and none so far. With a = 5, its multiplier is 5 / 5.4 = 0.93. Counting the full 1.0 would give 0.83 and punish the ad for being recent.

**4. Exploration:**

I choose Thompson sampling. For each request, the system draws m from its Gamma distribution and ranks the ad with the draw. An uncertain ad sometimes draws a high value and wins. A UCB bonus is also valid, but its result is fixed until the counters update. Every request in that gap would favor the same ads. Random draws spread the traffic when feedback arrives in batches.

**Worked example:** The mature ad M is worth 1000 x $2.00 x 0.010 = $20. The new ad N has a mean of 1000 x $2.00 x 0.009 = $18. N wins when its draw exceeds 20 / 18 = 1.11.

| Evidence on N | Mean of m | Chance that N outranks M |
|---|---|---|
| None | 1.00 | about 33% |
| 2,000 impressions, 18 clicks | 1.00 | about 26% |
| 2,000 impressions, 9 clicks | 0.68 | about 1% |
| 2,000 impressions, 27 clicks | 1.32 | about 83% |

The system stops showing a weak ad without a special rule, and a strong ad gains traffic. These chances come from simulation with a = 10.

**Limits on exploration:**

- **Per ad:** Each eligible new ad gets 500 protected impressions. After that, it competes with the normal Thompson draw.
- **Per user:** A user sees at most one protected ad per session.
- **Per day:** Protected impressions stay below 1.5% of traffic, and the subsidy has a daily dollar cap.
- **Quality gate:** An ad with a high predicted hide rate or a weak landing page gets no protected traffic.
- **Early stop:** The ad leaves exploration when P(value above the slot floor) falls below 5%.
- **Segment guardrail:** Exploration pauses in a country or surface when hides there rise above the control group.

**Who pays:** Ranking uses the draw, while the price uses the mean. Suppose that N wins over M by a lucky draw. Matching M would need a price of $20 / (1000 x 0.009) = $2.22 per click, which is above N's bid. N pays its bid of $2.00, and the platform absorbs the $2 per 1,000 impressions. The ledger records that amount.

**Randomized slice:** A further 0.1% of requests picks among eligible new ads with a known probability. This slice gives clean data for offline checks. Thompson probabilities depend on every candidate, so they are harder to compute.

**5. Integration with the main ranker:**

I blend calibrated probabilities, and then I apply the bid once. Blending final scores would be unsafe if the two scores had different scales.

```text
logit(p_final) = w * logit(p_new) + (1 - w) * logit(p_main)
w = k / (k + E) * ramp(age)
ramp = 1 up to day 5, then falls in a straight line to 0 at day 7
```

- **Evidence sets the pace:** A popular ad may leave this model on day 1, and a slow ad keeps more weight for longer. A weight based only on age would treat them the same.
- **Example:** Take k = 20, E = 30 and an age of 3 days. The weight is 20 / 50 = 0.4. If the new model says 1.75% and the main ranker says 1.20%, the blend is 1.40%.
- **The ramp avoids a jump:** Without it, an ad could gain or lose much of its traffic at the moment it turns 7 days old.
- **Uncertainty fades too:** The Thompson draw changes only the new-model part, so exploration shrinks as w falls.
- **Final check:** A blend of two calibrated models can still be miscalibrated. I check the ratio of predicted to actual clicks after the blend, and I fit one last small correction if needed.
- **One auction:** New and mature ads compete in the same auction in the same dollar units. A separate slot for new ads would show weak ads when no good new ad exists.

**6. Serving, updates and feedback loops:**

- The content encoders run once per launch. At 200K launches per day, that is about 2.3 per second.
- The user part of the backbone runs once per request and is reused for all candidates.
- Evidence updates every few minutes from the outcome stream. New-ad impressions arrive at about 9.3K per second on average.
- The backbone and head retrain daily, and calibration refreshes hourly. The model, the calibrator and `a` ship as one version.
- When the base model changes, old evidence was measured against old probabilities. I replay recent logs with the new model to rebuild E before the switch.
- **Feedback loop:** Early luck brings traffic, and traffic brings more data. Protected impressions, the shrinkage in the multiplier and the randomized slice all reduce this effect.

**Offline metrics:**

- **By age and evidence:** I report AUC, log loss and the ratio of predicted to actual events for every age bucket. A global average would hide a failure at 0 to 1 hour.
- **Cohort ranking:** Within each launch cohort, I rank ads by predicted value at launch and compare with later value. I report NDCG and the recall of the top 10%.
- **Revenue weighting:** I weight log loss by bid, because an error on a $40 bid costs more than an error on a $1 bid.
- **Whole-system replay:** I run the head, the multiplier and the blend together in time order. Testing the head alone misses errors in how evidence is used.
- **Policy estimate:** I use inverse propensity weighting on the randomized slice. Normal logs cannot say what an unshown ad would have done.
- **Launch gate:** The new system must beat the main ranker on log loss at every age bucket. The calibration ratio must stay between 0.95 and 1.05 in buckets with enough clicks. A bucket needs about 1,600 clicks for that band to equal two standard errors.

**Online metrics:**

| Group | Metrics |
|---|---|
| Main | Total value per 1,000 impressions, over all ads and not only new ads |
| New ads | CTR, CVR, return on ad spend, share of ads that reach 500 impressions in 48 hours |
| Advertisers | Time to first conversion, share of new advertisers still spending after 30 days |
| Users | Hide and report rates, session length, retention in a long holdout |
| Fairness | Exposure among new ads by advertiser size, value displaced from mature ads |
| System | p99 latency, calibration ratio, exploration spend |

**Experiment design:** Exploration pays off later, so a one-week test shows its cost and misses most of its benefit. I run the test for several launch cohorts, and I keep a long holdout. The follow-up on A/B tests explains how I separate the arms.

**Protecting users, advertisers and revenue:**

- **Users:** The hide cost is in the score, and the quality gate runs before exploration. Hide settings and policy rules are hard limits.
- **Advertisers:** Every eligible new ad gets the same protected impressions, whatever the budget or company size. After that, results decide. Fairness here means an equal chance to be measured, and it does not mean equal traffic.
- **Mature advertisers:** I measure the value that exploration takes from them, because they carry part of the cost.
- **Revenue:** The subsidy cap limits the loss, and a switch can turn exploration off within minutes.
- **Sensitive ads:** Housing, employment and credit ads use a restricted feature set, and I audit their delivery.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| New head on a shared backbone | It uses all the data and adds little compute. | Its releases are tied to the main ranker. | I would split it if the two teams block each other. |
| Multiplier outside the network | It updates in minutes and gives an uncertainty for exploration. | It ignores how the ad's strength varies by user. | I would add segment multipliers for ads with many clicks. |
| Thompson sampling | It handles batched feedback and fades by itself. | Results vary between requests, and debugging needs the logged draw. | I would use UCB if repeatable results are required. |
| 500 protected impressions | It costs about 0.4% of revenue. | It cannot measure a CTR well by itself. | I would raise it if the launch prediction ranks cohorts poorly. |
| Weight based on evidence | Each ad moves at its own pace. | It is harder to explain than a weight based on age. | I would use age alone for a first version. |
| Mature ads in training | It gives far more labels. | It needs careful snapshots. | I would drop old cohorts if recent ones suffice. |

**First version:** I would ship the launch-feature head with calibration, the ad multiplier and fixed protected impressions. Thompson sampling and the predicted id vector come next, after the first version proves its value.

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| New-ad CTR is too high at launch. | The predicted-to-actual ratio leaves its band in the 0 to 1 hour bucket. | Refit the bucket correction, or return to the last good version. |
| The evidence stream stops. | The age of the last update rises. | Freeze the multipliers and pause protected traffic, because the caps cannot be checked. |
| Snapshots leak future data. | Offline gains are large and online gains are absent. | Compare snapshot values with values logged at serving time. |
| Content vectors are missing. | The share of ads without a profile rises. | Delay the launch for a short time, and then use the group prior. |
| Exploration costs too much. | The ledger passes its daily plan. | Lower the cap automatically. |
| An advertiser games the system. | One creative appears under many new ad ids. | Group duplicates and share their evidence. |
| Click fraud lifts a new ad. | Clicks rise with no conversions from few sources. | Filter the events before they reach the evidence store. |
| Traffic jumps at day 7. | Impressions per ad change sharply between day 6 and day 8. | Lengthen the ramp and check the calibration of both models. |

**Alert design:** One new ad has too few events for an alert, so I alert on groups by age bucket, surface and bid type. Hides are rarer than clicks, so I pool them over longer windows.

**Fallback order:** The service uses the full path first. It then uses the launch prediction without evidence, and then the advertiser and category prior. If all of these fail, new ads are scored by the main ranker with exploration turned off.

**Follow-ups:**

1. **Why not add an age feature to the main ranker?** That is a fair first experiment. It may not be enough, because mature ads dominate the loss and the network leans on id vectors and counters. A separate head gives new ads their own loss, calibration and release gate. If id dropout plus an age feature closes the gap in the early buckets, I would keep one model.
2. **How do you treat a first-time advertiser?** The prior falls back to category, landing page and content. I use a smaller `a`, so the ad's own results count sooner. The wider uncertainty also brings more exploration, inside the same caps. A stricter quality check runs first, because an unknown account carries more risk.
3. **How do you learn conversions with 0.8 per ad?** I share the backbone with clicks and pool evidence at the campaign and advertiser level. Earlier signals such as saves, long visits and add-to-cart events become extra tasks. I check that they predict conversions before I rely on them.
4. **What if an advertiser relaunches the same creative?** I match creatives with an image hash, a content vector and the landing page. A match by the same advertiser inherits the old evidence at a discount and gets no new protected impressions. A real change in the offer lowers the match.
5. **How do you run the A/B test?** A plain user split has two leaks. The arms spend the same budgets, and what the treatment learns about an ad also helps the control. I split each campaign budget between arms and keep a separate evidence store for each arm. Each arm then learns from half the traffic, so the test understates the benefit of learning.
6. **Who pays for exploration?** The platform pays. The price uses the mean prediction and never exceeds the bid. The difference goes into the ledger and counts against the daily cap.
7. **What about a slow ad at day 7?** The stated scope ends there, so the main ranker takes over. I pass it the multiplier and its evidence count as features, so the learning is not lost. If slow ads drop sharply after day 7, I would propose a boundary based on evidence.

**What a strong answer shows at each level:**

- **E4:** The candidate states a clear objective, separates trusted features from noisy ones and trains on older ads as they looked when new. The answer includes smoothing, calibration by age, a capped exploration method and a blend with the main ranker.
- **E5:** The candidate also shows with arithmetic that conversions cannot be learned per ad. The answer handles survivor bias, late conversions, evidence relative to expected clicks and the leak between test arms. It names a small first version.
- **E6:** The candidate also reasons about the market. The answer covers who pays for exploration, relaunched copies, the effect on mature advertisers and the long-term value of keeping new advertisers. It says what evidence would justify a single model.

**Common mistakes:**

- The candidate feeds mature counters from old ads into training and creates a leak.
- The candidate trusts a click rate from 50 impressions.
- The candidate multiplies by CVR for a click bid.
- The candidate explores without a cap or a named payer.
- The candidate reports one global AUC and never splits it by ad age.
