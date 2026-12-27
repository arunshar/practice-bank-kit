# a161 answer: Science application round on a vague business problem

**Short version:** I treat the sentence as a decision problem. The decision is which delivery date to show. I first measure why orders are late, because the fix may be operational. If the dates themselves are wrong, I predict the full distribution of delivery time, calibrate it, and choose the date with the best expected value above an on-time floor. I test the change by region, and I report the late rate together with the promise length.

The source reports no single business problem. This answer solves the practice prompt in question.md, and then covers the source's drill prompts. Every number is an assumption unless it is shown as arithmetic.

**What is scored:** The source says that the way you clarify the problem matters more than the final answer. Stay in problem framing longer than feels natural, and define the metric before you name any model.

**A method for any vague prompt:** These five steps follow the playbook in the source.

1. **Customer:** Ask who the user is and what decision that user makes.
2. **Success:** Name one primary metric and one guardrail metric, and say how you measure both.
3. **Hypotheses:** Give two or three causes that data could prove wrong.
4. **Plan:** Name the smallest experiment that separates the causes, the data it needs and the baseline. Offer two or three approaches and pick one with its trade-offs.
5. **Validation:** Name the offline metric, the online A/B test and the result that would make you roll back.

**Five things to probe first:** Ask about the exact customer, the current baseline, the cost of a false positive against a false negative, the timeline and budget, and the data that exists.

**Plan for a 35 minute case:** Spend 6 minutes on questions, 4 on diagnosis, 3 on numbers, 10 on data and the model, 5 on the decision, 5 on the experiment and 2 on risks. Say this plan aloud and ask the interviewer which part matters most.

**Clarify:**

I ask a few questions, and I offer a default with each one so that the case keeps moving.

1. "What made this a problem now?" Complaints, late orders and lost sales need different fixes. My default is a late rate of 8% and rising contacts about late orders.
2. "Which decision can we change?" My default is the date shown on the product page and at checkout.
3. "What is worse, a late order or a slow promise?" My default is a late cost of 12 dollars and a margin of 5 dollars.
4. "Does untrusted mean late, or also early, vague or changing?" My default is late first. I track early arrivals and date changes as well.
5. "What has already been tried?" My default is a fixed table of shipping days by lane. A lane is an origin warehouse, a destination area and a shipping service.
6. "Are there limits that I must respect?" My defaults are 50 ms at p99 and no use of personal traits.

**If I could ask only one question:** I would ask which decision will change because of this work. The answer fixes the label, the metric and the latency.

**Problem statement that I read back:** "We will choose the date shown to each shopper. We want the late rate to fall from 8% to 6%. The average promise may grow by at most 0.1 days, and contribution per view must not fall. Is that the right goal?" I wait for a yes before I continue.

**The other two probes:** For this case, a false positive is a fast date that turns out late, and it costs 12 dollars. A false negative is a needlessly slow date, and it costs some sales. I would also ask for the deadline and the team size. My default is one quarter and two engineers, with a lane-table release in the first two weeks.

**Success:** The primary metric is contribution per view after late costs. The guardrail is conversion. I always show the late rate beside the average promise length.

**Diagnosis before modeling:**

I take four weeks of finished orders and find the first milestone that each late order missed.

| First cause | Illustrative share | Best fix |
|---|---|---|
| The date was not realistic when we showed it | 35% | A better promise |
| Warehouse finished late | 25% | Staffing or cutoff times |
| Transport between sites ran late | 20% | Carrier planning |
| Last delivery leg failed | 15% | Routes, address quality |
| Scan or data error | 5% | Data repair |

The shares are invented to show the reasoning. I call a date unrealistic when the past on-time rate for that lane and side of the cutoff hour was below 90% at the time of the order.

**Hypotheses and the smallest test for each:**

| Hypothesis | It is wrong if | Smallest test |
|---|---|---|
| Dates are unrealistic on some lanes | Late orders are rarely below 90% likely when shown | Replay four weeks against the recent lane rates |
| A few sites miss their cutoffs | Late orders spread across sites in line with volume | Count the first missed milestone by site |
| Scan errors make orders look late | Sampled scans agree with customer contacts | Audit a sample of late orders by hand |

All three tests use past data, so they cost little. They come before any model.

**Approaches that I would offer:**

| Approach | Strength | Weakness |
|---|---|---|
| Fix the failing sites | It removes the cause of real delays | It does not help if the date was wrong |
| Recent lane table with a 90% rule | It can ship in two weeks | It ignores backlog and weather |
| Calibrated delivery-time model with a policy | It uses conditions at order time | It needs more work and monitoring |

I pick the lane table first. I move to the model only if unrealistic dates remain a large share after that release.

**When I would not use ML:** If a few sites cause most late orders, I recommend an operational fix and a simple rule for those sites. I continue with a model only if unrealistic dates are a large share and vary with conditions that a table cannot capture.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average promise requests | 300,000,000 / 86,400 s | about 3,470 per second |
| Peak requests | 3,472 x 5 | about 17,400 per second |
| Rows scored at peak, 4 shipping options x 7 possible days | 17,361 x 28 | about 486,000 per second |
| CPU at 100 microseconds per row | 486,111 x 0.0001 s | about 49 busy cores |
| Finished orders per year | 10,000,000 x 365 | 3.65 billion |
| Training data at 400 bytes per row | 3.65B x 400 B | about 1.46 TB |
| Lane table | 500 origins x 30,000 areas x 4 services | 60 million rows |
| Lane table at 100 bytes per row | 60M x 100 B | 6 GB |
| Late orders per day at 8% | 10,000,000 x 0.08 | 800,000 |
| Late cost avoided at 6% | 200,000 x 12 dollars | 2.4 million dollars per day |

**Main lessons from the numbers:** One request needs 28 rows, or about 2.8 ms of model time. Scoring is therefore cheap, and feature lookup sets the latency. The lane table fits in memory, so it can serve as both a feature source and a fallback. The possible saving is large enough to pay for a careful experiment, although 2.4 million dollars ignores any sales lost to slower promises.

**API:**

```
POST /v1/promises
{
  "requestId": "r-81",
  "destinationArea": "55414",
  "items": [{"sku": "S1", "qty": 1}],
  "options": ["standard", "fast"]
}

200 OK
{
  "promiseId": "p-9f2",
  "choices": [
    {"option": "standard", "date": "2026-03-05", "pOnTime": 0.93},
    {"option": "fast", "date": "2026-03-04", "pOnTime": 0.91}
  ],
  "policyVersion": "v12",
  "modelVersion": "m7",
  "fallback": "none"
}
```

- **Promise ID:** Checkout sends the ID back, so the order keeps the date that the shopper saw. If stock moved, checkout asks again and shows any change before payment.
- **Probability:** `pOnTime` is for internal callers only. The page shows a date.
- **Fallback:** This field says whether the answer came from the model, the lane table or the fixed shipping table.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| promise_log | promiseId | time, features used, all candidate dates, shown date, probability of showing it, versions |
| shipment_event | shipmentId, eventTime | milestone, site, time received |
| delivery_outcome | shipmentId | promiseId, delivered time, open or closed, late flag |
| lane_stats | origin, area, service | counts per delivery day, split into orders before and after the cutoff, window, updated time |
| site_state | site, time | backlog, capacity, cutoff time |

The promise log is the most valuable table. It stores what we knew at decision time, so training never uses information from the future.

**Architecture:**

```
 product page / checkout
          |
          v
  +----------------+     +-------------------+
  | promise service|<----| online features   |<-- stream: scans,
  |  1 candidates  |     | lanes, backlog,   |    backlog, weather
  |  2 model       |     | weather           |
  |  3 calibration |     +-------------------+
  |  4 policy      |
  +-------+--------+
          | log every promise
          v
   +-------------+      +-------------+      +------------------+
   | promise log |----->| join with   |----->| train, calibrate,|
   +-------------+      | outcomes    |      | evaluate, gate   |
                        +------^------+      +--------+---------+
                               |                      |
                        delivery scans         model registry
                                                      |
                                    shadow -> region test -> rollout
```

**Deep dives:**

**1. Framing:** I predict the time from order to delivery as a distribution over days. A yes or no late classifier is weaker here, because its label depends on the old promise. A distribution lets the policy compare any date.

**2. Labels:**

- The label is the local delivery day minus the order day.
- Some orders are still open when I build the data. I keep them as censored rows, which means that I know only that they took at least this long. Dropping them would remove the slowest orders and make the model too hopeful.
- A canceled order ends its row as censored. This assumes that cancellation does not depend on the delay, which is often false, so I check the canceled orders separately.
- Scan errors create wrong labels. I compare scans with customer contacts on a sample.

**3. Features:** All of them must be available when the date is shown.

| Group | Examples |
|---|---|
| Order | hour, weekday, distance to cutoff, item size |
| Lane | recent share delivered by each day, carrier, distance |
| Site | backlog, planned capacity, stock position |
| Outside | weather forecast, holidays, local events |

I leave out customer traits. I also test the data for leaks, such as a backlog value written after the order.

**4. Baselines:** The first baseline is the current table. The second is the earliest day by which 90% of recent orders on the lane arrived. The second is strong and could ship in two weeks.

**Sparse lanes:** Small lanes need shrinkage toward the average. With a Beta(4, 46) prior, the prior late rate is 4 / 50 = 8%. A lane with 3 late orders out of 10 has a raw rate of 30%. The posterior mean is (4 + 3) / (50 + 10) = 11.7%. Being able to write this Bayesian step in code is useful, because a related round asked for a Bayesian classifier (entry a082).

**5. Model:** I use gradient boosted trees with a discrete-time hazard. For each day, the model predicts the chance that the order arrives on that day, given that it has not arrived yet. The chance of arriving by day d is 1 minus the product of (1 minus hazard) up to day d.

- This handles censored rows in a direct way.
- The probabilities by day can never decrease, so the dates stay consistent.
- Trees work well on mixed tabular data and are quick to serve.
- I would try a neural sequence model on scan events only if the trees leave a clear error pattern in multi-leg shipments.

**6. Calibration:** The policy uses the probabilities as real frequencies, so 0.93 must mean 93%. I fit isotonic regression on a later time window. I use one shared map for all days, because a separate map for each day could make the chance fall from one day to the next. I use it on the chance of arriving by each day, and I check it by region, service and season. Conformal prediction can add coverage bounds, but its standard guarantee assumes exchangeable data. Peak season breaks that assumption, so I would use recent windows and track coverage every day.

The policy also picks the earliest date that looks good, so it tends to pick dates where the model is too hopeful. I therefore check calibration on the chosen dates as well as on all dates.

**7. Decision policy:** For each day, the value of one view is

```
value(day) = P(buy | day) x (margin - late_cost x (1 - P(on time | day)))
```

| Day | Late cost 12 dollars | Late cost 4 dollars |
|---|---|---|
| 2 | 0.100 x (5 - 2.40) = 0.260 | 0.100 x (5 - 0.80) = 0.420 |
| 3 | 0.085 x (5 - 0.84) = 0.354 | 0.085 x (5 - 0.28) = 0.401 |
| 4 | 0.070 x (5 - 0.24) = 0.333 | 0.070 x (5 - 0.08) = 0.344 |

Day 3 wins when a late order costs 12 dollars, and day 2 wins when it costs 4 dollars. The business cost therefore changes the answer while the model stays the same. I also set a floor of 90% on time, which rules out day 2 here. The floor protects trust when the cost estimate is wrong. A 90% floor alone still allows up to 10% late orders, so I raise the late cost or the floor until a replay reaches the 6% goal.

**8. Effect of the date on sales:** Past data misleads us here. Items with fast dates are often popular and stocked nearby, so they would sell well anyway. I learn this curve from a small randomized test. About 1% of traffic gets a date one day later than the policy choice. That date is still honest, because the order is more likely to arrive by it. Until the test finishes, I use only the 90% rule.

**9. Offline metrics:**

- I split by time: train on older weeks, calibrate on the next ones and test on the latest ones. I keep one peak season as a separate test.
- I report the log loss by day, the calibration error and the ranked probability score.
- The main comparison is the late rate at an equal average promise length. This shows whether the model is better or only more cautious.
- A replay assumes that the delivery time does not depend on the date shown. That is only partly true, because warehouses rush orders with close dates.

**10. Online test:** Orders share trucks and warehouse labor, so one shopper's date can delay another shopper's order. A customer-level split can therefore give a biased result. I randomize groups of areas that share few resources, and I switch them between policies over time with a gap between periods.

| Quantity | Arithmetic | Result |
|---|---|---|
| Orders per arm to see 8.0% against 7.8% | 16 x 0.08 x 0.92 / 0.002^2 | about 294,000 |
| Design effect, 5,000 orders per cluster, correlation 0.002 | 1 + 4,999 x 0.002 | about 11 |
| Orders per arm after clustering | 294,400 x 11 | about 3.2 million |

This uses the usual rule for 80% power at a 5% level. The correlation is a guess that I would measure first. The number of clusters matters too, because a few huge clusters give weak evidence.

- **Primary metric:** contribution per view after late costs.
- **Paired metrics:** late rate and average promise length, always shown together.
- **Guardrails:** conversion, contacts per order, cancellations, page latency and results by area.
- **Long-term check:** a small holdout measures repeat purchases, because trust changes slowly.

**Rollback condition (assumed limits):** I switch back to the lane table if any of these holds. The treatment late rate is more than 0.2 points above control for three days of finished orders. Conversion is more than 1% lower in relative terms, with a confidence interval below zero. The p99 latency stays above 50 ms.

**11. Feedback loops:** A later date may cause a site to give the order lower priority. The order then arrives later, and the model learns to promise even later dates. I log the slack between the promise and the forecast, watch how site priority depends on it, and keep the randomized slice so that the loop is visible.

**12. Safety and fairness:** Two shoppers at the same address with the same cart should see the same date, apart from random tests. The model may give rural areas later dates when delivery is slower there. I report calibration and promise length by area type. If a poorer area gets later dates than its real delivery times support, I treat that as a defect. I never show a date that the system does not believe.

**Serving budget:**

| Step | p99 budget |
|---|---|
| Find stock and shipping options | 15 ms |
| Read features | 15 ms |
| Score, calibrate and choose | 10 ms |
| Network and slack | 10 ms |
| Total | 50 ms |

The p99 values do not strictly add, so I also measure the total. Search pages can use a cached date for each lane, and checkout always computes a fresh one.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Distribution over a late classifier | It can score any date | Training and checks are harder | The dates are fixed by contract |
| Trees over a deep model | They are fast and easy to debug | They may miss scan sequences | Multi-leg errors stay high |
| Value policy with a floor | It balances sales and trust | It needs cost and sales estimates | The costs are unknown, so I use only the floor |
| Region test over a customer test | It limits shared-resource bias | It needs more orders and time | Capacity is clearly not shared |
| One date over a date range | It is easy to understand | It hides uncertainty | Bulky items or severe weather |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Storm or strike | Scans fall behind forecast within hours | Add a buffer for those lanes by rule |
| Feature stream stops | Feature age passes its limit | Use the lane table, then the fixed table |
| Model becomes too hopeful | Late rate exceeds the predicted rate by area | Recalibrate, then roll back |
| Team pads the dates | Promise length grows while the late rate falls | Block the launch with the paired metric |
| Fresh late labels are missing | Share of open orders by age | Use early milestones as warning signals |
| Peak season shift | Coverage falls on recent windows | Shorten the training window and raise the floor |

I roll out in steps: shadow mode, a few regions, then wider. The owner can switch back to the lane table with one setting. Labels take days to mature, so the first alarms come from missed milestones.

**Follow-ups:**

1. **One question only:** I ask which decision will change, as explained above.
2. **Wrong promise or wrong process:** I look at the first missed milestone. If the date was below 90% likely when shown, the promise was wrong. If it was likely and a site missed its step, the process failed.
3. **Padding the dates:** I compare late rates at the same average promise length, and contribution per view falls when dates get too slow.
4. **Speed and sales from past data:** I use a randomized slice. If that is not allowed, I compare orders just before and just after a cutoff hour. Shoppers may react to the cutoff itself, so I treat this as weaker evidence.
5. **Shared trucks:** Shared capacity breaks the assumption that one unit does not affect another. I use region groups with switching periods.
6. **Peak season:** I use last year's peak as a stress test, weight recent data and add a manual buffer. I do not trust normal-season calibration there.
7. **Two weeks and one engineer:** I ship the 90% lane table with shrinkage, log every promise and build the milestone report. The log makes the later model possible.
8. **Better offline, flat online:** I check that the served features match the training features. Then I check how often the date really changed, whether the test had enough power and whether sites reacted to the new dates.

9. **Customer and decision:** The customer is the shopper who plans around the date. The shopper decides whether to buy, and we decide which date to show.
10. **False positive against false negative:** A date that proves late costs 12 dollars here. A padded date loses sales, and the randomized slice measures how many.
11. **Baseline, data, timeline and budget:** I ask for them. My defaults are the fixed shipping table, finished order history, one quarter and two engineers.
12. **Two metrics:** Contribution per view after late costs is primary, and conversion is the guardrail. Both come from order and delivery logs.
13. **Hypotheses:** I test unrealistic dates, failing sites and scan errors on past data, as in the table above.
14. **Rollback:** I use the limits under the online test, and I agree on them before launch.
15. **No NLP background:** I say so in one sentence, and then I run the five steps.
16. **Two stories:** See the record notes below.

**No-ML version:** I show the leader the share of late orders by site and the cost of each fix. I recommend the operational change, and I keep the logging work because it is cheap.

**Cold-start version:** I start with carrier schedules and a cautious buffer. I borrow strength from similar lanes through the prior, and I shorten dates as evidence arrives.

**Generative version:** I ask what result the leader wants. An LLM could sort complaint text for the diagnosis, and I would check it against a labeled sample. It is a poor choice for date prediction, because the inputs are numeric and the output must be calibrated.

**Drill prompts from the source:** The source names these prompts and areas. The plans below are mine. Each one can serve as the reference experiment that you quote in the round.

**Improve search relevance:**

- **Customer and decision:** A shopper picks a product from the results, and our system picks the order of the results.
- **Metrics:** NDCG@10 offline, which rewards relevant results near the top. MRR, CTR and conversion help. Conversion is the primary online metric, and latency and zero-result rate are guardrails.
- **Hypotheses:** The right product is not retrieved, or it is retrieved and ranked low, or the query is misread.
- **Smallest experiment:** Judge the top results for a sample of failed queries. This shows which of the three causes is most common.
- **Baseline and model:** Keep the current ranker as the baseline. Try a reranker on the top results only if ranking is the main cause.
- **Sample:** If the paired NDCG difference has a standard deviation of 0.1, a gain of 0.01 needs about (2.8 x 0.1 / 0.01)^2 = 784 queries.
- **Bias:** Click logs favor results that were already on top. I use human judgments or a small randomized slice to correct this.

**Detect unsafe generations, or score brand safety:**

- **Customer and decision:** A shopper or an advertiser is harmed, and the system decides to show, block or send to review.
- **Metrics:** PR-AUC, precision@k for the review queue, recall at the blocking threshold and calibration. Accuracy misleads when unsafe cases are rare.
- **Hypotheses:** Harm comes from hostile prompts, from retrieved content or from ordinary requests that the model mishandles.
- **Smallest experiment:** Label a sample that mixes random traffic with flagged traffic, and record the sampling rates so that the results can be reweighted.
- **Baseline:** A word list and an off-the-shelf safety classifier.
- **Threshold:** With calibrated probabilities, I block when p is above cost_FP / (cost_FP + cost_FN). If a miss costs 20 times a false block, the threshold is 1/21, or about 0.048.
- **Sample:** To measure a harm rate near 0.5% within 0.1 points at 95% confidence, I need 1.96^2 x 0.005 x 0.995 / 0.001^2 = about 19,100 random samples.
- **Rollback:** The harm rate on the audited sample rises, or false blocks pass an agreed limit.

**Assess generation quality:**

- **Customer and decision:** A user reads the output, and the team decides whether a new model replaces the old one.
- **Metrics:** Pairwise win rate, harm rate and the cost of human evaluation. The harm rate is the guardrail.
- **Smallest experiment:** Raters compare old and new outputs for the same inputs without knowing which is which.
- **Sample:** To tell a 55% win rate from 50% with 80% power at a two-sided 5% level, I need about 783 comparisons without ties.
- **Cost:** At 3 raters and 1 minute per rating, 783 x 3 = 2,349 minutes, or about 39 hours.
- **LLM judge:** It can lower the cost. I first check its agreement with human raters on a held-out set, and I test whether it prefers longer answers or the first answer.

**Reduce returns, and the two other practice prompts:**

| Prompt | Decision to change | Hypotheses to test | Primary metric and guardrail |
|---|---|---|---|
| Reduce returns | Size advice and product page content | Poor fit, misleading page, damage in transit | Return rate per delivered item, and conversion |
| Advertisers leave after a month | Which accounts get help, and what help | Low spend, poor results, setup trouble | Month-two retention, and ad quality |
| Robots are slower than hoped | Task assignment or path rules | Congestion, waiting at stations, faults | Completed tasks per hour, and safety stops |

**If the prompt is outside your background:** The source says that candidates with an NLP background tend to do better on language prompts. If you lack it, say so early and lead with the five steps. State in one sentence what you have worked with and what you have not built.

**Behavioral signals in this round:** The tags include behavioral, so the way I work also counts. Customer Obsession shows when I start from the shopper's complaint. Dive Deep shows in the milestone split. Are Right, A Lot shows when I say what evidence would change my mind.

**How to drill this before the round:**

- Ask a friend for one-sentence problems, and ask five clarifying questions before you say anything else.
- Run the five steps aloud in under 10 minutes for each one.
- Record yourself, and check that you defined the metric before you named a model.
- The source advises rereading the module description in question.md every week and using its words, such as "ambiguity" and "goals". It believes that the interviewer's rubric follows that text.
- Prepare two true stories about unclear problems. The source says that the one you got wrong and then fixed is especially valued.

**What a strong answer shows at each level:**

- **All levels:** The candidate asks before answering, and treats the vague prompt as the work to be done.
- **L4:** The candidate asks about the goal, defines the label correctly, starts with a baseline and picks sensible metrics. Some prompting is fine.
- **L5:** The candidate leads the case. They separate prediction from decision, handle open orders and leaks, set up a paired metric and notice that orders share capacity.
- **L6:** The candidate questions whether ML is the right fix and ties the work to money. They plan for feedback loops and the causal effect of speed, choose what to skip, and set a rule for stopping. They also name the teams that must agree, such as operations and finance.

**Common mistakes:**

- The candidate names a model in the first two minutes.
- The candidate asks ten questions and offers no default.
- The candidate reports a lower late rate without the promise length.
- The candidate states an assumption as if it were an Amazon fact.
