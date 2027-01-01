# h064: Estimate the lifetime value of a listing, full design answer

**Answer in brief:** I treat this as a regression in dollars, because the users need calibrated amounts. I predict each listing's completed booking value for the next 12 months, and I convert it to company revenue with a fee rate. The first model has two parts. A classifier gives the chance of any revenue, and a regression gives the expected amount when there is some. Labels take a year to complete, so I add shorter horizon models that learn from recent months. A new listing gets the average of its market segment, a range and a low confidence flag. The three users need different numbers. Ranking needs a small, capped boost, outreach needs the effect of contact, and acquisition needs the value that a new listing adds after it takes some bookings from its neighbors.

**Plan for 60 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 10 | Scope, target and the three decisions |
| 10 to 15 | Scale and the baseline |
| 15 to 30 | Labels, features and the model |
| 30 to 40 | Offline evaluation and calibration |
| 40 to 50 | Use in each decision, experiments and feedback loops |
| 50 to 60 | Serving, monitoring and questions |

All sizes, prices and rates below are planning assumptions that I would confirm with the interviewer.

## **Clarify:**

I would ask these questions first, and I state the answer that I assume.

| Question | Assumed answer | Why it matters |
|---|---|---|
| Is it the next 12 months or a calendar year? | The next 12 months from the scoring date | A calendar year would give a smaller target every month, so two scores from different dates could not be compared. |
| Is revenue the booking value or our fees? | Predict booking value, then apply a fee rate | Fee rules can change without any change in demand. |
| Do cancelled stays count? | No, only completed stays count, net of refunds | A gross target rewards listings that cancel often. |
| Which listings are in scope? | All listings active on the scoring date, plus prospects | Prospects have no platform features. |
| What decision does each team make? | Rank, contact, or spend | Each decision needs a different number. |
| How fresh must it be? | Daily in a batch (source), and minutes for a new listing | A 12-month value moves slowly. |
| Is an average enough? | No, also give a range | A spending decision depends on risk. |

**Framing:** The input is everything known about a listing at time T. The output is the expected completed booking value from T to T plus 12 months, with a P10 to P90 range. This is a regression with many zeros and a long right tail.

**Regression or classification, in one minute:** "The users of this value need dollars. Finance adds the values up, and outreach compares them with a cost. So I predict an amount. If I cut revenue into bands and predict the band, I lose the differences inside a band, and two listings on both sides of a border look very different. I also have to choose the borders, and they move with prices. Bands have real strengths. They resist a few extreme homes, and a three-level priority is easy to act on. I keep those strengths in two ways. A classifier inside my model handles the zeros, and I can cut the predicted dollars into bands at the end for a team that wants levels."

The source reports that a bands-only answer was accepted and that the regression answer scores higher. If I had to start from bands, I would turn them back into dollars by adding up the chance of each band times its average value.

**Two kinds of value:** I separate these at the start, because mixing them is the most expensive mistake here.

- **Baseline value:** This is what the listing will earn under current policy. It is a prediction problem.
- **Incremental value:** This is how much more the company earns because the listing exists or because we acted. It is a causal problem, and it needs experiments.

**Goals:** The amounts should be calibrated in dollars, in total and in each market, the order should be useful within a market, and new listings should get sensible values.

**Out of scope:** I leave out setting the price of a night, fraud detection, and value beyond 12 months.

## **Scale:**

**Feature snapshot:** 8 million listings x 300 features x 4 bytes = 9.6 GB per snapshot.

**Training history:** Four years of history gives about 36 monthly snapshots whose 12-month labels are complete.

- 36 x 8 million = 288 million rows.
- 36 x 9.6 GB = 346 GB.
- A sample of 10% of listings gives 28.8 million rows and about 35 GB. That fits on one large machine, so the first model needs no distributed training.

**Daily scoring:** I assume that one core scores 5,000 rows per second through all the models.

- 8 million / 5,000 = 1,600 core-seconds.
- 32 cores finish in about 50 seconds. The feature joins will take longer than the model.

**Serving size:** 8 million rows x 40 bytes = 320 MB, so the current scores fit in memory.

**Ranking reads:** Suppose search handles 10,000 queries per second with 500 candidates each. That is 5 million score reads per second. I therefore copy the score into the search index as a field, and ranking makes no network call.

**Score history:** 8 million x 365 days x 100 bytes = 292 GB per year. That is cheap, and it is needed for later evaluation.

## **API:**

The main product is a daily table. Two small endpoints cover the other cases.

```text
Table listing_value_daily
  key: (listing_id, as_of_date, model_version)

GET /v1/listings/{listing_id}/value
  -> {
       "listing_id": "123",
       "as_of_date": "2026-12-01",
       "horizon_days": 365,
       "p_any_revenue": 0.80,
       "expected_booking_value_usd": 12000,
       "expected_company_revenue_usd": 1800,
       "p10_booking_value_usd": 0,
       "p90_booking_value_usd": 26000,
       "history_tier": "warm",
       "confidence": "normal",
       "model_version": "v7"
     }

POST /v1/prospects:value
  body: {location, home_type, bedrooms, capacity, amenities}
  -> the same value fields, with history_tier = "prospect"
```

**Check on the example:** The chance of revenue is 0.80 and the expected amount when active is 15,000. The product is 12,000, and a 15% fee gives 1,800. The P10 is zero because 20% of the outcomes are zero.

**Contract:** The response always carries the scoring date, the version, the history tier and a confidence field. The field is `"low"` when the value rests mainly on the segment average, as for a new listing. Ranking then skips the boost, and the host-success team sees the range beside the amount.

## **Data model:**

| Table | Key | Main columns |
|---|---|---|
| `listing_snapshot` | listing, as-of date | status, home type, capacity, amenities, rules, price settings |
| `booking_event` | booking, event time | listing, created, check-in, checkout, amount, cancelled, refunded |
| `calendar_snapshot` | listing, as-of date, night | open, blocked or booked, listed price |
| `exposure_daily` | listing, day | impressions, average position, views, ranking version |
| `market_daily` | market, day | searches, active supply, occupancy, average price |
| `training_example` | listing, as-of date | features, label, label completion date |
| `listing_value_daily` | listing, as-of date, version | the outputs in the API section |
| `treatment_log` | listing, campaign | assigned group, contact time, outcome |

**Point-in-time rule:** Every feature row stores when the fact became known. A join for date T reads only facts known by T. Current tables are not enough, because a listing's status, price and rating are overwritten over time.

**Label rule:** The label is the sum of completed booking value with checkout after T and up to T plus 12 months. The source describes the target as the number of future bookings times an average nightly price. Adding up the real booking values is more exact, because stays differ in length and price. I wait 30 more days for late refunds, and then I mark the label complete.

**Closed listings stay in:** A listing that closes after T keeps its row, often with a low or zero label. If I dropped these rows, the model would learn only from survivors and would predict too high.

## **Architecture:**

```text
 bookings  calendars  search logs  listing edits  market data
     \         |           |            |            /
      v        v           v            v           v
   +------------------------------------------------------+
   |        event store with "known at" timestamps        |
   +------------------------------------------------------+
            |                                |
   as-of joins, monthly               as-of joins, daily
            v                                v
   +-----------------+               +-----------------+
   | training table  |               | scoring table   |
   | + 12-month label|               | (same code)     |
   +-----------------+               +-----------------+
            v                                |
   +-----------------+    approved           v
   | train, backtest |-----model----> +---------------+
   | calibrate, gate |                | batch scorer  |<-- new listing event
   +-----------------+                +---------------+
            ^                                |
            |                                v
            |                      +---------------------+
            |                      | value table + API   |
            |                      +---------------------+
            |                        |        |        |
            |                        v        v        v
            |                     search   outreach  acquisition
            |                     index    + uplift  + incremental
            |                        |        |        value layer
            +------ outcomes, exposure and treatment logs
```

One feature library builds both tables, so training and scoring use the same definitions.

## **Deep dives:**

### 1. Labels that take a year

A 12-month label has a real cost. On 1 December 2026, the newest snapshot with a complete label is from about 1 November 2025. A model trained only on such labels misses the last year of behavior.

I handle this in three steps:

1. **Version one:** Train on complete 12-month labels. This is simple and honest.
2. **Version two:** Train separate models for months 1 to 3, 4 to 6 and 7 to 12. The first model can use snapshots that are only about four months old. Expected values add up, so the sum is the 12-month mean.
3. **Market correction:** Compare actual and predicted totals for the last three months in each market. Apply part of that ratio, and shrink it toward 1 when the market is small.

Quantiles do not add up across horizons. I therefore fit the range on the 12-month total.

Revenue already on the books is a strong feature. A listing scored in May may already hold its summer bookings, and the model mainly needs to estimate what is still to come.

**Censoring, the most subtle part:** A label is censored when part of its 12 months is still in the future, so we do not know it yet. A closed listing is a different case. Its revenue after closing is known, and it is zero. The source accepts two treatments, and I compare them with mine.

| Option | How it works | Strength | Weakness |
|---|---|---|---|
| Train only on listings that are at least one year old | Drop every younger listing | Very simple, and no label is missing | The model never sees how new listings behave. If early closers are dropped too, it learns from survivors and predicts too high. |
| Survival analysis | Model the chance that a listing is still active in month m, and learn it from partial histories as well | Uses recent and young listings correctly | A second model, and a pause is not a true end |
| Complete windows plus horizon models (my choice) | Keep every listing that was active at T. Use each horizon as soon as its own months are over | Uses recent data and keeps closed listings with their zeros | More models to run |

**Why survivors mislead:** Suppose that an active listing earns 1,000 a month and that 3% of listings close each month. The expected value is 1,000 x (0.97 + 0.97^2 + ... + 0.97^12), which is about 9,900. A model trained only on listings that stayed open would say 12,000, or 21% too much.

**Host pauses:** A paused listing is still a listing, so I keep it. The blocked nights in its calendar are a feature, and its zero months are true zeros. I would use the survival version when the product also needs the date on which a listing is likely to leave.

### 2. Features

| Group | Examples |
|---|---|
| Listing | home type, capacity, bedrooms, amenities, cancellation rule, instant booking |
| Own history | booked nights and value over 30, 90 and 365 days, same season last year, conversion rate from view to booking, cancellation rate |
| Future calendar | value already booked, open nights, blocked nights, listed prices |
| Host | time on platform, response rate, number of listings, share of requests accepted |
| Quality | rating, review count, recent review trend, photo and text embeddings later |
| Demand | searches per open listing, area occupancy, distance to points of interest |
| Price position | price compared with similar homes nearby |
| Exposure | impressions and average search position, with the ranking version |
| Rules | local night limits and registration status |
| Time | month of the scoring date, holidays, listing age |

**Leakage checks:** I exclude any field that was updated after T, such as the current rating or a final status. I also test the single best feature alone. A score that looks too good usually points to a leak.

**Missing history:** A new listing has no 365-day total. I keep the value missing and add the listing age. The model must not read "no data yet" as "no demand".

### 3. Baseline

I would build two baselines before any model.

- **Established listing:** Use the value of the last 12 months, times the growth of its market.
- **New listing:** Use the average for the same market, home type and size. Return it with a P10 to P90 range from the actual results of past new listings in that segment, and set the confidence to low.

For listings in between, I blend the two. Suppose a listing has 2 months of history at 900 per month after a seasonal adjustment. Its segment earns 1,500 per month, and the prior counts as 4 months. The estimate is (2 x 900 + 4 x 1,500) / 6 = 1,300 per month, or 15,600 per year.

This baseline is easy to explain, and it is the fallback when the model fails. The model must beat it on established and new listings separately.

### 4. Model

I use gradient boosted trees, which the source calls the standard answer. The inputs are tables with mixed types, missing values and interactions. Most features are filled for most listings, so a deep network has little hidden structure to find. Trees are also easier to explain to the teams that spend money on the result.

- **Part one:** A classifier predicts P(value > 0), trained with log loss.
- **Part two:** A regression predicts the mean amount for rows with a positive label, trained with a gamma loss.
- **Output:** The expected value is the product of the two parts.
- **Range:** Quantile models are trained on the full label, zeros included. A held-out set then adjusts their coverage.

**Why not one regression on log revenue:** Zeros need a special case, and the usual way back gives the wrong number. If log value has mean 9.0 and standard deviation 1.2, then exp(9.0) = 8,103 is the median. Under a lognormal shape the mean is exp(9.0 + 1.2^2 / 2) = 16,647. The simple transform is therefore about half the true mean, and budgets need the mean.

**Alternative:** One tree model with a Tweedie loss handles zeros and a long tail together. It is simpler to run, so I would test it as a strong rival. I prefer two parts because outreach also needs the chance that a listing goes inactive.

**Later model:** A neural network with several outputs could share photo, text and location embeddings across nights, price and survival. I would build it only if the gain on new listings pays for the extra cost.

**Prospects:** These homes have no host, exposure or booking history. I train a separate model on data from listings at their first day, and I use only fields that exist for a prospect. Homes that joined are not a random sample of all homes, so I check this model against prospects who join later.

### 5. Offline evaluation

**Split:** I split by time and leave a full label window between training and test. With a test snapshot of November 2025, the newest training snapshot is from about October 2024, once the 30-day refund wait is counted. After the gate, I retrain on all complete labels.

**Why a random split is wrong:** It puts the future into the training data. The snapshot of May and the snapshot of June of one listing share eleven months of their label. If one sits in training and the other in the test, the model has nearly seen the answer. Other listings also reveal how the whole market developed in the test months. In production the model never has this knowledge, so the test result would be too good.

| Question | Metric |
|---|---|
| Are the totals right? | Predicted total / actual total, by market and by decile |
| Is each dollar level right? | A calibration plot, which shows the average actual value against the average prediction in ten groups |
| How large are the errors? | Mean absolute error and root mean squared error (both from the source), Tweedie deviance and weighted absolute percentage error |
| Is the order right? | Spearman correlation and normalized Gini within a market |
| Is the activity model right? | Log loss, AUC and a calibration curve |
| Is the range honest? | Share of actuals inside P10 to P90, and the pinball loss |
| Would decisions improve? | Actual value captured in the top 10% that the model picks |

I do not use plain percentage error, because many actual values are zero. Absolute error has its own trap, because a median forecast minimizes it, and the median sits below the mean here. Root mean squared error rewards the mean, but a few luxury homes can decide it. I therefore also report Tweedie deviance, which rewards the correct mean with less weight on the largest homes.

**Slices:** The source names two, which are new against mature listings and low against high value. I also report prospects, small markets, seasonal markets and large hosts. A good average can hide a poor result for new listings, and acquisition depends on them.

**Gate:** The new model must beat the baseline and the live model on Tweedie deviance, and its absolute error must not get worse by more than an agreed margin. Its totals must stay within 5% overall and within 10% in each large market. I would agree on these limits with finance.

### 6. Using the value for acquisition

A new listing may take bookings from its neighbors. Suppose supply in a market grows by 10% and booked value grows by 6%. The elasticity is about 0.6, so the added listing brings about 60% of the average listing's revenue.

- The listing earns 1,800 in fees.
- About 1,800 x 0.6 = 1,080 is new to the company.

The campaign also gets credit only for homes that would not have joined alone. Suppose 8% join after contact and 3% join without it.

- The effect of contact is 5 points.
- The value per contact is 0.05 x 1,080 = 54.
- A contact cost of 20 leaves 34, so the campaign is worth running.

The elasticity differs by market and season. I estimate it from market-level experiments where possible, and I pool small markets toward a regional value. New supply also goes where demand is already growing, so a plain comparison of markets would be biased.

### 7. Using the value for outreach

The listing with the highest value may need no help. I want the listings where contact changes the outcome.

- I start with a randomized campaign and keep a group that gets no contact.
- I train an uplift model on the difference between the groups.
- I rank listings by predicted uplift in value minus the contact cost.

**Sample size:** Suppose 10% of idle listings reactivate, and I want to detect a gain of 1 point. The usual rule gives 16 x 0.10 x 0.90 / 0.01^2 = 14,400 listings per group.

Revenue is noisier. If its standard deviation is three times its mean, detecting a 5% change needs 16 x 9 / 0.05^2 = 57,600 per group. I therefore use reactivation or booked nights as the early metric, and I confirm revenue later.

### 8. Using the value for ranking

The source says that ranking boosts listings with a high value, so I design for that and limit its size. I would not multiply the search score by the 12-month value. The value does not depend on the guest's query, and it already includes past exposure. Popular listings would get more exposure, more bookings and a still higher value.

I propose three safer uses:

1. Add a small, capped boost for high-value listings, after relevance to the guest. It decides near ties and never lifts a poor match. A value with low confidence gets no boost.
2. Give promising new listings a small, fixed exploration budget.
3. Use the value for reports on supply health, outside the live ranker.

For one search, the right economic term is the chance of booking times the value of that booking. That belongs to the ranker in h061.

**Test:** I randomize guests to measure guest conversion, cancellations and ratings. Listings compete for the same guests, so listing results need a test that assigns whole markets.

### 9. Serving

- A daily job builds features, scores every listing and writes a new dated partition.
- Checks run on the row count, missing features and total value. The pointer to the current partition moves only after they pass.
- A publish event triggers a score for a new listing within minutes.
- The job also writes the value and its confidence to the feature store, and the search index receives the field in its regular update.
- Outreach and acquisition read the table, because they work in batches.

### 10. Feedback loops, fairness and safety

- **Exposure loop:** The score can cause the revenue that it predicts. I log exposure and policy versions, and I keep a small share of traffic, such as 1%, without this signal.
- **Outreach loop:** Contacted listings earn more because of the contact. I store the treatment, and I train the baseline model with that flag set to "not contacted" at scoring time.
- **Fairness:** I use no personal traits of the host. Location can stand in for them, so I audit errors and contact rates by area. I never use the value to penalize a host.
- **Gaming:** I use completed stays and refunds, so fake or cancelled bookings add nothing.
- **Communication:** The value is an internal estimate. It must not be shown to a host as a promise of earnings.

## **Trade-offs:**

| Choice | What I gain | What I give up | When I would change it |
|---|---|---|---|
| Booking value first, then fees | Stable when fees change | One more table to maintain | Fees depend strongly on each listing |
| Two-part model | Clear reason for a low value | Two models to calibrate | A Tweedie model matches it |
| Trees before a neural network | Fast, simple, good on tables | Weak use of photos and text | New listings gain clearly from embeddings |
| Horizon models | Learn from recent months | More models and a sum to check | Markets are stable |
| Daily batch | Cheap and easy to rerun | Scores up to a day old | A decision needs fresher values |
| Separate prospect model | No false reliance on missing history | A smaller feature set | One model proves equal on prospects |
| Global model with market features | Small markets borrow strength | Can miss local rules | A large market shows steady bias |

## **Failure modes and monitoring:**

| Failure | How I notice | What I do |
|---|---|---|
| Travel demand drops suddenly | Booked nights over 28 days fall against the prediction | Apply the market correction, widen ranges, pause spending there |
| A feature feed breaks | Missing rate or distribution changes | Keep yesterday's partition and alert the owner |
| Leakage in training | Offline results are far better than early live results | Audit as-of joins and retrain |
| New listings are overvalued | 30 and 90-day actuals fall below the horizon model | Raise the weight of the segment prior |
| A local rule limits nights | Actual nights fall below the prediction in one city | Cap nights with the rule table |
| A few luxury homes drive the error | Error by decile | Report them separately and review by hand |
| Popular listings gain too much exposure | Exposure share of the top 1% rises | Lower the cap or remove the signal |

**Early warning:** I do not wait 12 months. I compare the 1 to 3 month model with actual results every week, and I track new bookings against the expected pace.

**Launch steps:** The model first runs beside the baseline with no effect on decisions. Outreach uses it next in a randomized campaign. Acquisition follows with a spending limit. Ranking comes last, because it carries the largest feedback risk.

**Rollback:** Each partition carries a version, so a rollback only moves the pointer to the previous one.

## **Follow-ups:**

1. **Regression or classification?** I choose regression, because the users need calibrated dollars. The one-minute version is in the framing section. I would defend bands only for a team that acts on levels, and I can always cut the dollars into bands later.
2. **Why is a random split wrong?** Snapshots of one listing share most of their label months, and other listings reveal the market of the test period. The future leaks into training, and the test looks too good. I split by time and leave a full label window between the two parts.
3. **What does a listing with no history get?** It gets the average of its market segment, adjusted by location, home type, capacity and price position. It comes with a P10 to P90 range and a low confidence flag. The estimate moves toward the listing's own results as nights accumulate.
4. **How do you train when months are missing?** I separate closed listings, whose zeros are known, from windows that are not over yet. Horizon models use each part of the year as soon as it is complete. Survival analysis is the other good choice. Training only on listings that are at least a year old is the quick version, and it predicts too high if early closers are missing.
5. **Booking value or fees?** I predict booking value because guests' demand drives it. I multiply by the fee rate for that host type and country. Finance owns the fee table.
6. **How do you train on recent behavior?** I add horizon models whose first labels complete in about four months, with the refund wait included. I also apply a market correction that is shrunk for small markets.
7. **Why not regress on log revenue?** Zeros break it, and the simple transform back returns the median. In the example above, that is 8,103 against a mean of 16,647.
8. **Did the company gain the full 1,800?** Probably not. At an elasticity of 0.6, about 1,080 is new, and the rest moved from other listings.
9. **Should search multiply by this value?** No. It would double count exposure and hurt relevance. I allow a small, capped boost and a separate exploration budget.
10. **Should outreach target the highest values?** No. I target the largest expected change from contact, net of cost. A randomized group without contact is needed to learn that.
11. **How do you catch a bad model early?** I watch calibration on 30 and 90-day results, booking pace, and score changes between versions.
12. **What happens in a shock?** The 12-month labels cannot show it yet. I use recent booking pace, planners' scenarios and wider ranges. I also pause automatic spending in the affected region.
13. **How would you use photos and text?** I compute embeddings once when a listing changes and add them as features. I measure the gain on new listings, where history is missing.

**Classification version (reported):** If the interviewer wants classes, I would predict zero, low, medium and high bands that are set within each market. The bands are ordered, so I would use an ordinal loss. I would still keep the expected amount, because a spending limit needs a number.

**Host version:** I add up the expected values of the host's listings. I also add a model for the chance that the host leaves, because one departure removes all of them together.

## **What a strong answer shows at each level:**

The source adds one hint: the regression version is the senior answer.

- **Mid-level:** The candidate defines the 12-month target, lists sensible features, trains a tree model and names an error metric. The candidate needs prompts on label delay and new listings.
- **Senior:** The candidate asks what revenue means, defends regression against bands, handles zeros and the long tail, builds as-of features and splits by time with a gap. The design has a baseline, calibration checks and a fallback.
- **Staff:** The candidate starts from the three decisions and separates baseline value from incremental value. The candidate prices an acquisition, explains why ranking should use the score with care, and plans experiments that allow for listings competing with each other.

**Common mistakes:** Weak answers start with a neural network, use a random split, drop closed listings, or hand one number to all three teams.
