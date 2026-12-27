# p076 answer: Forecast data center storage demand

This is one reasonable design. It is not a confirmed Apple method, and every size below is illustrative.

**Five-minute spoken version:** "I would first define demand as occupied physical bytes per site per day, because written bytes and installed capacity are different quantities. I would forecast the change in occupancy over the next 1 to 30 days, and I would add it to today's level. For one site, I start with last value, recent average growth and a weekly pattern, and I keep a richer model only if it wins a rolling backtest. For 100 sites, I train one pooled quantile model on growth that is scaled per site, and I blend it with a local model as history builds up. For a new site, I use its migration plan plus the ramp of similar sites, with wide intervals, and I update as each day arrives. Planning uses a high quantile that comes from the cost of a shortage. I check pinball loss, coverage and bias by horizon, site age and site size."

**Time plan for 45 minutes:** Spend 5 minutes on scope, 10 on one site, 10 on 100 sites, 8 on cold start and 7 on uncertainty and monitoring. Keep the last 5 for your own questions. The reported candidate ran long and lost that time.

## Clarify:

Ask these questions first, and state a default for each one.

| Question | Default | Reason it matters |
|---|---|---|
| Is demand occupied bytes, bytes written per day, or installed capacity? | Occupied physical bytes at day end | Deletions and retention change occupancy, and they do not change written bytes. |
| Which decision uses the forecast? | Placing data and activating racks | The decision sets the horizon and the quantile. |
| How long does it take to add space? | Days for racks on site, months for new hardware | A 30-day forecast cannot support a purchase that takes months. |
| What does a shortage cost against idle disks? | Shortage costs 99 times more | The cost ratio sets the planning quantile. |
| What is known at forecast time? | Yesterday's totals, the calendar and planned migrations | This rule prevents leakage. |
| Can load move between sites? | Yes, within a region and with a delay | Shared reserve is possible only when data can move. |

**Framing:** This is probabilistic forecasting on a panel of related series, followed by an optimization step. For site i, origin t and horizon h, the model predicts the distribution of `y[i, t+h] - y[i, t]`.

**Why forecast the change:** Occupancy is a slowly growing level, so its raw error looks small even for a poor model. Tree models also cannot predict a level above the levels in their training data. The change is steadier across time and easier to compare across sites. Direct occupancy forecasts can still be more stable at a 1-day horizon, so I keep one in the backtest.

## Scale:

**Training data:** The panel is small.

- 100 sites x 1,095 days = 109,500 site-days for three years.
- 109,500 rows x 200 features x 8 bytes = about 175 MB.
- One row per origin and horizon gives 109,500 x 30 = about 3.3 million rows before trimming. That is about 5.3 GB with 200 features in 8-byte floats, and half of that in 4-byte floats. One machine can train it.

**Forecast output:** 100 sites x 30 days x 7 quantiles = 21,000 values per daily run. With 10 regions and 1 fleet total there are 111 nodes, which gives 23,310 values.

**Raw telemetry:** Assume 10,000 storage hosts per site and one usage report every 5 minutes.

- 100 x 10,000 x 288 = 288 million reports per day, or about 3,333 per second.
- At 200 bytes each, that is about 57.6 GB per day.

The heavy work is collecting and aggregating telemetry. The model itself is cheap, so model count and compute are weak reasons to choose a global model. Short histories and shared patterns are the strong reasons.

**Size of an error:** Take a site with 500 PB occupied that grows 0.1% per day.

- Daily growth is 0.5 PB, so growth over 30 days is about 15 PB.
- A last-value forecast misses by 15 PB on a level of 515 PB, which is an error of only 2.9%.
- A model with 1% occupancy error misses by about 5 PB, and that is one third of the whole month's growth.

I therefore report error against growth as well as against the level.

## API:

```text
GET  /v1/forecasts?node=site-17&origin=2026-09-10&horizons=1,7,30&quantiles=0.5,0.9,0.99
     -> level now, quantiles per horizon, model version, data cutoff,
        calibration status, fallback flag

GET  /v1/capacity-risk?node=site-17&within_days=30
     -> probability of crossing the safe limit on any day in the window

POST /v1/planned-events
     {site, type, start, end, expected_bytes, confidence, owner, request_id}

POST /v1/scenarios
     {base_origin, changes: [{site, migration_bytes, shift_days}]}
     -> forecast under the changed plan, stored apart from the official forecast

GET  /v1/accuracy?group_by=horizon,site_age,region
```

Forecasts never change after publication. A rerun creates a new version, so planners can always see which numbers they used. Writes to planned events carry a request id, which makes retries safe.

## Data model:

| Table | Key | Main fields |
|---|---|---|
| `site` | site_id, valid_from | region, launch date, planned capacity, hardware generation, workload class |
| `storage_daily` | site_id, date, recorded_at | occupied, ingested, deleted, expired, replicated, migrated in and out, diverted writes, completeness |
| `capacity_daily` | site_id, date, recorded_at | installed, usable, safe utilization limit |
| `planned_event` | event_id, recorded_at | site, type, dates, expected bytes, confidence, status |
| `forecast` | run_id, node_id, target_date, quantile | value, origin, horizon, model version, fallback flag |
| `forecast_error` | run_id, node_id, target_date | actual, pinball loss, covered or missed |

**Two dates per record:** `date` says when the value applies, and `recorded_at` says when we learned it. A backtest at origin t reads only rows with `recorded_at` at or before t. This matters most for planned events, because the final migration dates would leak the future into training.

**Balance check:** Occupancy today should equal yesterday's occupancy plus ingestion, replication and inbound migration, minus deletion, expiry and outbound migration. A gap above a set tolerance marks the day as suspect. All terms must use the same physical units after replication or erasure coding.

**Labels:** The label is the later occupancy minus the occupancy at the origin. There are two corrections.

- **Hidden demand:** A site near its limit may send writes elsewhere. Its observed growth then understates its demand. I add diverted bytes back to the site that would have taken them, and I mark the period as limited if those bytes were not logged. Limited periods leave the ordinary training loss, or they enter as lower bounds.
- **Planned moves:** A migration is a decision and not organic demand. I model organic growth and planned moves separately, then I add them.

**Features at the origin:**

- **History:** This group has growth lags of 1, 2, 7, 14 and 28 days, rolling mean and spread over 7, 28 and 90 days, and recent ingestion and deletion rates.
- **Calendar:** This group has the weekday, month position, holidays by region and days since launch, all computed for the target date.
- **Site:** This group has the region, customer mix, workload mix, hardware generation, launch cohort and planned capacity.
- **Known future:** This group has scheduled migrations, launches, promotions and retention changes, as they were known at the origin.
- **Unusual events:** Past incidents get a flag so that they do not teach a false pattern. A future incident is unknown, so it belongs in a stress scenario.
- **Fleet signals:** This group has recent growth in the region and fleet. They give a new site useful context.

A forecast for day 30 cannot use demand from day 29. Business growth must enter as a plan or a forecast made at the origin. The final growth figure is not known then.

## Architecture:

```text
 storage hosts        migration planner        site registry
      |                      |                       |
      v                      v                       v
 +-----------+        +---------------+       +-------------+
 | telemetry |        | planned events|       | site facts  |
 | aggregate |        | (versioned)   |       | (versioned) |
 +-----+-----+        +-------+-------+       +------+------+
       |                      |                      |
       v                      v                      v
 +--------------------------------------------------------+
 | quality gate: completeness, balance check, as-of join  |
 +---------------+--------------------------+-------------+
                 | weekly                   | daily
                 v                          v
        +------------------+       +--------------------+
        | train + backtest | ----> | batch forecast     |
        | release gate     | model | local/global blend |
        +------------------+       +---------+----------+
                                             v
                                   +--------------------+
                                   | calibrate, then    |
                                   | reconcile totals   |
                                   +---------+----------+
                                             v
                   +-------------------------+--------------+
                   v                         v              v
            forecast store           capacity optimizer   monitors
                   |                         |              |
                   v                         v              |
              planner view           approved actions       |
                                             |              |
                    actuals and actions return to the data <+
```

**Serving:** The daily batch starts at 06:00 UTC after the quality gate and should publish by 07:00 UTC. A request reads stored results, so no model runs online. Only the scenario endpoint runs a model on demand.

## Deep dives:

### 1. One data center

**Baselines:** I would build four baselines before any learned model.

1. The last value stays flat.
2. The last value grows by the average daily growth of the last 28 days.
3. The growth on each future day repeats the growth on the same weekday of last week.
4. Local trend plus weekly season uses exponential smoothing or a small state-space model.

The second and fourth are hard to beat at 30 days, so the last value alone is too weak a comparison.

**First model:** With one site and three years of data, I would use dynamic regression or a state-space model with trend, weekly season, holidays and planned events. It handles small data, gives intervals and is easy to explain. Boosted trees join the comparison only if they win the backtest.

**Direct or recursive:** A recursive forecast feeds each prediction into the next step, so errors build up. I prefer a direct forecast that takes the horizon as an input. Quantiles of daily growth cannot be summed to get a 30-day quantile, so I model the total growth over each horizon.

### 2. From 1 to 100 data centers

**Three choices:**

| Design | Strength | Weakness |
|---|---|---|
| One model per site | It captures local behavior and isolates failures. | It is weak on short histories and learns nothing from other sites. |
| One global model | It shares seasonality, event effects and growth shapes. | It can blur unusual sites. |
| Global model plus local correction | It shares patterns and keeps local behavior. | It has more parts to test. |

I choose the third design.

**Global model:** I train boosted trees with quantile loss on all sites. Each target is divided by the site's own scale, which is its trailing 28-day mean of daily ingestion with a small floor. A new site has no such mean, so its scale is the daily ingestion in its launch plan. Without that step, the largest sites would control the loss. The features carry size as a separate input. I train 7 quantiles and sort them so that they never cross. I also train a mean forecast, because the totals step below needs one.

**Local correction:** The final forecast blends the two models with weight `w = n / (n + k)` on the local model. Here n is the number of usable days, and k is tuned in the backtest. With k = 60, the local weight is 0 on day 0, 0.33 on day 30 and 0.75 on day 180. I would average the matching quantiles of the two models and calibrate after the blend.

**Site identity:** An identity feature helps mature sites, but it means nothing for a new one. I hide the identity at random in training so that the model learns to work from site attributes.

**Check that sharing helps:** I compare pooled and separate models at the same time cutoffs, site by site. If one group gets worse, such as archive-heavy sites, I give that group its own model or a larger local weight.

**Totals:** Site forecasts should add up to region and fleet forecasts. I reconcile the mean forecasts with a minimum-trace method, which weights each level by its error covariance. With only 111 nodes the matrix is small, but I would still shrink it because the history is limited.

**Quantiles do not add:** Suppose 100 sites each have a forecast error with a standard deviation of 1 PB, and the errors are normal.

- The P99 margin of each site is 2.33 PB, so the sum of the margins is 233 PB.
- If the errors are independent, the fleet margin is 2.33 x sqrt(100) = 23.3 PB.
- If each pair has a correlation of 0.2, the fleet margin is 2.33 x sqrt(100 + 9,900 x 0.2) = about 106 PB.

I therefore draw joint sample paths. I pick a past forecast origin at random and take its scaled residuals for all sites and all 30 horizons together. This keeps the correlation between sites and between days. I add up the paths and read the quantiles at each level. Site plans use site quantiles, and a reserve that can move uses the region quantile.

### 3. Cold start

**Before launch:** The first month of a new site depends mostly on routing and migration plans. History from other sites tells us how such plans usually turn out.

1. Take the planned migration for each day.
2. Multiply it by the completion ratio that similar launches reached at the same age.
3. Add organic growth from a prior built on similar sites.
4. Widen the interval with the spread between those sites and the spread in launch delay.

**Similar sites:** I match on region, workload mix, service setup, planned capacity and launch stage. I weight several donors, because one donor can mislead. Scaling a donor by capacity is a guess that needs testing, since capacity is what we built and demand is what users send. Planned traffic share is usually a better scale.

**Worked example:** A site plans to receive 60 PB over 30 days. Donors completed a median of 80% by day 30, and their organic growth had a median of 0.05 PB per day.

- The central plan is 60 x 0.8 + 30 x 0.05 = 49.5 PB.
- A high scenario assumes full completion and 0.08 PB per day, so it gives 60 + 2.4 = 62.4 PB.

The high scenario is a planning case. It is not a P99, because a few donors cannot support that claim.

**After launch:** I update the growth rate each day. Suppose the prior for organic growth is 0.05 with a standard deviation of 0.03 PB per day. The first 14 days average 0.09, and daily noise is 0.08.

- The standard error of the new mean is 0.08 / sqrt(14) = 0.021.
- The updated mean is about 0.077, and its standard deviation is about 0.017.

The estimate moves most of the way to the new data and keeps some of the prior. Daily growth is often correlated in time, so I would use a smaller effective sample than 14 in practice.

**Cold-start backtest:** I hide one whole site from training, its scaling statistics included. I also cut the other sites at the same calendar date, so that no future data leaks in. The model gets only the facts and plans known before launch. I score it at ages 0, 7, 14, 30 and 60 days, then repeat for every past launch.

### 4. Uncertainty and the capacity decision

**Choosing the quantile:** If one unit of shortage costs Cu and one idle unit costs Co, the best quantile is `Cu / (Cu + Co)`. A ratio of 99 to 1 gives P99. If the business cannot give a cost, I show the plan at P90, P95 and P99 and let the owner choose.

**Calibration:** I adjust the upper quantiles with recent out-of-sample errors, which is a conformal step. The usual guarantee assumes exchangeable data. Time series can break that assumption, so I watch coverage over time and update the adjustment.

**Limits of P99:** A one-sided conformal P99 needs at least 99 calibration errors. One site gives only 12 separate 30-day windows in a year, which supports at most 12/13, or about 92%. Pooling 100 sites gives 1,200 windows, but sites share shocks, so the effective number is smaller. I would pool scaled errors, model the tail and add stress cases. I would also tell planners that the 30-day P99 is less certain than the 1-day P99.

**The right event:** The planner cares about crossing the limit on any day in the window. That probability comes from the maximum of each sample path. The day-30 quantile alone can miss a peak on day 20.

**Decision example:** The P99 of the 30-day maximum is 522 PB, and the safe utilization is 85%.

- The site needs 522 / 0.85 = about 614 PB of usable space.
- It has 600 PB, so it can activate about 14 PB of racks.
- It could also move 522 - 600 x 0.85 = 12 PB of data to another site.

The 85% limit covers disk failures and rebuild work, while the P99 covers demand uncertainty. Planners should not add a third margin for the same risk.

**Optimization:** With 100 sites, a small linear or mixed-integer program chooses moves and rack activations. It minimizes activation, transfer and shortage cost over sampled demand paths. Its constraints cover data location rules, network bandwidth, safe utilization and lead time.

### 5. Offline evaluation

**Rolling origins:** I use weekly origins over the last 52 weeks and score every horizon. Each origin issues one forecast for all 30 days. That is a harder task than issuing a fresh 1-day forecast every morning, so I report the two separately. Training rows are kept only if their target date is at or before the origin, so the newest 30 days lose their longer-horizon rows. Preprocessing and scaling are fitted inside each training window. I pick settings on earlier origins and keep the last 12 weeks for one final check.

| Metric | Use |
|---|---|
| Pinball loss | This is the main metric for quantile forecasts. |
| Growth WAPE | This is total absolute error divided by total absolute growth. |
| MASE | This compares error with a naive forecast and works across site sizes. |
| Coverage and interval width | Coverage tests honesty, and width stops a model from passing with huge intervals. |
| Bias | Steady under-forecasting leads to a shortage even when absolute error is low. |
| Replayed cost | This runs past decisions and counts shortages, idle space and moved bytes. |

I add RMSE when one large miss costs much more than several small ones. I avoid plain MAPE because growth can be zero or negative. I report each metric by horizon, region, site age and size. I show the fleet total next to the median and the worst tenth of sites, so large sites cannot hide weak small ones.

**Release gate:** The new model must beat the growth-plus-weekly baseline on pinball loss. The confidence interval comes from resampling blocks of time. Coverage must stay within an agreed band, and no major site group may get clearly worse.

### 6. Online evaluation and feedback loops

**Rollout:** The model first runs in shadow beside the current plan. It then supports a few sites with human approval, and later it covers whole regions. Four weeks of shadow running gives almost no evidence about 30-day forecasts, so the long-horizon case rests mainly on the backtest.

**Online metrics:** I track days above safe utilization, emergency moves, idle space, planner overrides and time to approve a plan. A simple A/B test is weak here, because there are few sites and moves affect both groups. A staggered rollout across regions gives a better comparison.

**Feedback loop:** A forecast of high demand can cause data to move away, and then demand looks lower than forecast. That is a good result and not a model error. I log every action, add the moved bytes back when I score the forecast, and learn from demand before the move.

**Safety:** The optimizer proposes actions, and a person approves large ones. Limits cap how many bytes can move per day. The system never deletes user data to make space, and it respects data location rules.

## Trade-offs:

| Choice | Gain | Cost |
|---|---|---|
| Growth over raw level | It handles trend and exposes weak models. | An error in the current level carries into every horizon. |
| Total over components | It has fewer parts and works with poor logs. | It cannot explain a jump in deletions or replication. |
| Trees over deep models | They train fast and suit about 110,000 site-days. | They need hand-made lags and give no joint paths. |
| Direct over recursive | Errors do not build up step by step. | Horizons can disagree, so the output needs smoothing. |
| Global plus local over separate | Short histories improve. | A bad global release can affect every site. |
| Weekly retraining over daily | Releases are stable and reviewed. | Reaction is slower, so daily calibration must help. |
| P99 over P90 | Shortages are rarer. | More disks stay idle, and the tail is harder to check. |

**When I would use a deep model:** I would try one if the panel grew to thousands of series, for example by splitting by service and storage class. It must still beat the trees in the same backtest.

## Failure modes and monitoring:

| Failure | Signal | Response |
|---|---|---|
| Telemetry is late or partial | Completeness falls or the balance check fails | Hold the new run, serve the last good forecast rolled forward and widen the interval. |
| A migration slips | Actual moved bytes leave the planned range | Update the event and rerun the affected sites. |
| Growth changes suddenly | Scaled errors keep one sign or a change test fires | Raise the weight on recent data, widen the interval and alert the owner. |
| Drift affects one site | Its error rises while the fleet stays stable | Raise its local weight and check its workload mix. |
| Drift affects the fleet | Many sites miss in the same direction | Retrain and check for a product or retention change. |
| Coverage falls | Misses exceed the expected rate | Recalibrate, and use the conservative baseline until it recovers. |
| Units change | Occupancy jumps by a fixed ratio | Block the data at the quality gate. |
| A bad model ships | The release check or shadow comparison fails | Roll back to the previous version. |

**Alert timing:** One-day errors arrive the next day, so they give the first warning. The 30-day errors arrive a month later and confirm slower problems. A P99 miss should happen about once in 100 forecasts, so one miss is weak evidence. I test groups of sites and allow for their correlation.

**Fallback:** The fallback is the last good level plus 28-day average growth, with an interval from past errors of that same rule. New sites fall back to the migration plan at full completion.

## Follow-ups:

1. **How does the method scale from 1 to 100?** I move from one local model to a global quantile model with a local correction. I also add per-site scaling, reconciled totals and error reports by site group. Compute stays small.
2. **How do you handle cold start?** I combine the migration plan, the completion ratios of similar launches and a prior on organic growth. I update daily and test by hiding whole sites.
3. **Is 1% occupancy error good?** It depends on growth. For a 500 PB site that adds 15 PB per month, 1% is about 5 PB, or one third of the growth. I would compare it with the simple growth baseline.
4. **Can you add site P99 values?** No. The sum assumes that every site has its bad day together. I add joint sample paths and then take the quantile.
5. **What if a site was nearly full?** Its history shows limited demand. I add diverted bytes back, or I treat the period as a lower bound.
6. **How do you check P99 at 30 days with one year of data?** One site has only 12 separate windows, so it cannot prove P99. I pool scaled errors, model the tail, add stress cases and state the remaining doubt.
7. **How does the forecast become a decision?** The cost ratio gives the quantile, and the safe utilization converts bytes to needed space. The optimizer then picks between activating racks and moving data.
8. **When would you use a deep model?** I would use one with many more series, rich known-future inputs and a clear backtest win.
9. **What happens when a launch doubles uploads overnight?** If the launch was planned, its event feature and scenario already widen the forecast. If it was not, the one-day error alert fires the next morning. The system then uses short-window growth, widens the interval and asks a person to review sites near the limit. Normal retraining waits until we know whether the change will last.

## What a strong answer shows at each level:

- **Mid-level:** The candidate defines the target, starts from simple baselines, splits data by time and avoids future lags. The candidate also names a sensible pooled model for many sites.
- **Senior, the reported level:** The candidate links the forecast to a capacity decision and uses quantiles from the cost of error. The candidate scales each site, blends global and local models, and tests cold start by hiding whole sites. The answers stay short enough to leave time for questions.
- **Staff:** The candidate also raises hidden demand, feedback from the plan, non-additive quantiles and weak evidence for a 30-day P99. The candidate sees that purchase lead time needs another horizon and sets a safe rollout with clear owners.

**Common mistakes:** Weak answers start with a deep model, or they mix up written bytes and occupied bytes. Others report only MAPE, shuffle the dates, or scale a donor site by capacity without a test.
