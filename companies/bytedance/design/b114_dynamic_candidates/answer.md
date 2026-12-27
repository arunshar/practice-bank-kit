# b114 answer: Dynamic candidate count between retrieval and ranking

**Short version:** I treat K as a budget allocation problem. The first design predicts, for each candidate, the chance that it survives into the ranker's top N, and counts the candidates above a threshold. The stronger design predicts how page value grows with K, and picks the best K after paying a price for each candidate. A controller raises the price (or threshold) when the ranking cluster is busy and lowers it when the cluster is idle. Labels come from ranking a small traffic sample at full depth, and randomized K on live traffic checks that those labels match real user behavior.

**Clarify:**

I would ask these questions first and state a default for each one.

| Question | Default |
|---|---|
| Do we want more quality or less compute? | More quality at a fixed compute budget |
| How do we judge that a K is right? | Recall@N of the full-depth top 100, read together with compute cost |
| What does K count? | The candidates that the heavy ranker scores |
| Is there a pre-ranking stage? | No, but retrieval gives one calibrated score for ordering |
| What range of K is safe? | 200 to 2,400, with 1,000 as today's fixed value |
| Is compute shared with other surfaces? | No, the feed has its own ranking pool |
| What is the main user metric? | Watch time per user per day, with retention as a guardrail |
| How much time may the decision take? | 3 ms at most |

The first question decides the whole design. A goal of quality at fixed cost and a goal of cost at fixed quality give the same model, but they need different experiments.

**Scale:**

*Ranking compute:*

```text
fixed policy       = 100K requests/s x 1,000   = 100M scores/s
GPUs at 100% use   = 100M / 100K per GPU       = 1,000
GPUs at 60% use    = 1,000 / 0.6               = 1,667

target mean K      = 700
dynamic policy     = 100K x 700                = 70M scores/s
GPUs at 60% use    = 700 / 0.6                 = 1,167
possible saving    = 1,667 - 1,167             = 500 GPUs, or 30%
```

The 30% is a target. We can take it as saved hardware, or we can spend it on harder requests.

*Tail latency:* The ranker splits a request into batches of 200, and the batches run in parallel. Assume that 1% of batches are slow and that batches are independent. The chance that a request waits for a slow batch grows with K:

| K | Batches | Chance of at least one slow batch |
|---|---|---|
| 400 | 2 | 1 - 0.99^2 = 2.0% |
| 1,000 | 5 | 1 - 0.99^5 = 4.9% |
| 2,400 | 12 | 1 - 0.99^12 = 11.4% |

A large K therefore costs latency as well as GPU time, even with perfect parallelism.

*Decision service:* At 0.2 ms of CPU per request, 100K requests per second need 20 busy cores, or 40 cores at 50% use. This is tiny next to the ranker, so the decision can afford a small neural network.

*Full-depth sample for labels:*

```text
requests per day   = 50K x 86,400              = 4.32B
sample at 0.2%     = 4.32B x 0.002             = 8.64M requests/day
extra peak load    = 200 requests/s x 2,400    = 480K scores/s
GPUs at 60% use    = 480K / 100K / 0.6         = 8
stored scores      = 8.64M x 2,400 x 16 bytes  = 332 GB/day
```

*Decision log:* 4.32B rows of about 300 bytes make 1.3 TB per day, or 39 TB for 30 days.

*Light scorer for the threshold design:* It scores every candidate in the pool. Assume 2 microseconds of CPU per candidate.

```text
evaluations        = 100K requests/s x 2,400   = 240M per second
CPU per request    = 2,400 x 2 us              = 4.8 ms, or 1.2 ms on 4 threads
busy cores         = 100K x 0.0048             = 480, or 960 cores at 50% use
```

This fits the 3 ms decision limit only with parallel threads. It is far more CPU than the curve policy needs, and it is still small next to 1,667 GPUs.

**API:**

The decision runs as a library inside the feed orchestrator, so it adds no network hop. Its interface is small:

```text
choose_k(
  request_id, user_id, surface,
  pool_stats,          # sizes, score quantiles, source overlap
  remaining_ms,        # time left for ranking
  ranker_version
) -> {
  k: 600,
  eligible_k: [200, 400, 600, 800, 1200],
  propensity: 0.992,
  price: 0.0006,
  policy_version: "k-policy-31",
  reason: "model"      # or "explore", "deadline_cap", "fallback"
}

# threshold design: one extra input and two extra outputs
  candidates          # ids and light features for the whole pool
  -> { candidate_ids, expected_recall_at_n }
```

- The price arrives through a config stream every five seconds. The library never calls the controller during a request.
- The ranker call then takes the first K candidates. Its own interface does not change.
- An operator call sets a global cap on K or turns the policy off. It takes effect within seconds, and it is logged.

**Data model:**

| Data | Store | Key | Main fields | Kept for |
|---|---|---|---|---|
| Decision log | Columnar table, by hour | request ID | K, eligible values, propensity, price or threshold, features, versions, reason, expected recall@N | 30 days |
| Full-depth sample | Columnar table, by day | request ID | item ID, pool position, ranker score and top N flag for the whole pool | 14 days |
| Outcomes | Event log, joined offline | request ID and item ID | shown position, watch time, like, skip, report | 90 days |
| User summary | Online feature store | user ID | activity level, tenure, interest entropy | Refreshed hourly |
| Price | Config stream | ranking pool | price, time, utilization | Latest value online, history offline |
| Policy | Model registry | policy version | weights, calibration map, threshold, ranker version, fallback table | All versions |

The decision log stores the features exactly as the model saw them. This prevents a mismatch between training and serving. It also stores the eligible values of K, because a deadline cap changes which choices were possible.

**Architecture:**

```text
 request
    |
    v
 orchestrator --> retrieval sources --> merge, dedupe, safety filter
                                               |
                               ordered pool (up to 2,400) + pool stats
                                               |
                                               v
 user summary ----------------------> K policy library <--- price (every 5 s)
                                               |                    ^
                                    first K candidates              |
                                               v                    |
                                         heavy ranker ---> price controller
                                               |            (utilization, queue delay)
                                               v
                                  re-rank, final safety check --> 10 items
                                               |
                                               v
                                    decision log + outcomes
                                               |
 0.2% sample ranked at full depth ---> label builder --> trainer --> gates --> registry
```

The value model and the price are separate on purpose. The model answers how much this request gains from more candidates. The price answers how expensive a candidate is right now. The model does not need retraining when load changes, and the controller does not need to know anything about users.

**Deep dives:**

*0. Three ways to produce K.* I name all three in the first ten minutes, and then I choose.

| Approach | What the model outputs | Strength | Weakness |
|---|---|---|---|
| 1. Regress K | One number per request | It is the simplest to serve | No clean label for the best K exists |
| 2. Survival and threshold | P(candidate enters the top N) | Labels are clear, and one threshold is easy to tune online | K is only as stable as the calibration |
| 3. Joint training with a router | A candidate set and a budget | It is the most integrated | It couples two teams and is the hardest to deploy |

**Approach 1:** A label can be built from full-depth replay, for example "the smallest K that keeps 95% of the top 100". That label has the recall target fixed inside it, so every change of budget needs new labels and a new model. The error is also lopsided, because a K that is too small hurts users more than a K that is too large. I would need a quantile loss, and I would have no per-item signal to debug.

**Approach 2:** I ship this first, and it is also the direction that the report prefers. The deep dive below gives the details. The share of retrieved items that survive is precision@K. That share tends to fall as K grows, so it cannot be the goal by itself. The ranking budget is a listed feature, and I apply it through the threshold or price. I keep it out of the learned model.

**Approach 3:** A shared model learns the retrieval scores and a routing head together. The loss adds a term that distills the ranker's order and a penalty on the expected number of candidates, which must be a smooth (differentiable) estimate of the count. The routing head outputs the set and a budget, and a less confident request gets a larger budget. I would hold this back because a release of either stage then forces a release of both. A regression is also hard to assign to one stage.

*Approach 2 in detail.*

- **Label:** y = 1 if the candidate is in the ranker's top N = 100 when the whole pool is ranked. The label comes from the full-depth sample, so it does not depend on the K that was served. Labels taken only from served requests would call every unranked candidate a negative.
- **Model:** A light scorer (a small network or gradient boosted trees) reads request features, candidate features and pool features. The loss is log loss. The baseline is the merged retrieval score alone, put through the same calibration.
- **Base rate:** 100 of 2,400 candidates are positive, or 4.2%. If training keeps only a share w of the negatives, the raw output q must be corrected to p = qw / (qw + 1 - q).
- **Rule:** Sort by p, keep the candidates with p above the threshold t, round the count up to a multiple of 200 and clip it to [K_min, K_max].
- **Reading the output:** The sum of p over the kept candidates, divided by N, is the expected recall@N of this request. It is valid only when p is calibrated.
- **Tuning t:** Replay gives a starting t that meets the mean K target. Online A/B tests then compare a few values of t around it, and the load controller may move t within a tested band.

The threshold is a special case of the price rule. Assume that each surviving candidate is worth the same amount and that candidates are sorted by p. Then the best K for "expected survivors minus t times K" is the number of candidates with p above t. The curve design below drops the equal-worth assumption, because a candidate at rank 3 matters more than one at rank 90.

*Calibration.* A threshold reads p as a real probability, so calibration decides how stable K is. I fit the calibration map on a later time window of the full-depth sample that training never saw.

| Method | Form | Use it when |
|---|---|---|
| Platt scaling | sigmoid(a x score + b) | Data is limited and the error looks like a shift and a stretch |
| Isotonic regression | A non-decreasing step function | Data is plentiful and the error has an irregular shape |
| Temperature scaling | sigmoid(logit / T) | A deep model is over-confident by a similar factor everywhere |

Temperature scaling has no shift term, so it cannot repair the error that negative sampling causes. I apply the sampling correction first. I check reliability by decile near the threshold and by segment, because a good average can hide a bad segment.

This invented curve shows how much K can swing. Let p at sorted position i be 0.25 x exp(-i / 400). The pool's probabilities then add up to about 100. The threshold t = 0.0434 gives K = 700 before rounding, and an expected recall of 83%.

| Error in p | K that the same t produces |
|---|---|
| Every p is half of the truth | 423 |
| Correct | 700 |
| Every p is double the truth | 977 |

In this shape, a factor of c moves K by 400 x ln(c). A flatter curve has a larger constant than 400, so ambiguous requests swing the most.

*1. Framing of the value curve.* Let V(x, K) be the expected page value for request x when the ranker sees K candidates, and let C(K) be the cost. We want the best total value within a budget B:

```text
maximize   sum over x of V(x, K_x)
subject to sum over x of C(K_x) <= B

per request:  K* = argmax over K of [ V(x, K) - price * C(K) ]
```

The price is the Lagrange multiplier of the budget. This turns one large problem into an independent choice for each request. Two invented requests show the effect with a price of 0.0006 and C(K) = K. The table uses four round values of K to keep the arithmetic short, while the real system uses the seven values from the assumptions:

| K | V for A | A after price | V for B | B after price |
|---|---|---|---|---|
| 250 | 9.00 | 8.85 | 6.00 | 5.85 |
| 500 | 9.60 | **9.30** | 7.00 | 6.70 |
| 1,000 | 9.80 | 9.20 | 7.80 | 7.20 |
| 1,500 | 9.85 | 8.95 | 8.20 | **7.30** |

Request A gets 500 and request B gets 1,500. The total value is 9.60 + 8.20 = 17.80 for 2,000 candidates. The fixed policy gives 9.80 + 7.80 = 17.60 for the same 2,000 candidates.

*2. Labels.* We see only one K per request, so the other outcomes are missing. I use two sources together.

- **Full-depth replay:** We serve a sampled request normally. In the background, the same ranker version scores all 2,400 candidates with the same features. For each K, we take the first K candidates, build the page that the ranker would have chosen, and add up its predicted value with position weights. One request then gives the whole curve.
- **Randomized K:** On 1% of live traffic, K is drawn uniformly from the eligible values. These requests give real user outcomes with known probabilities.

Replay needs nested candidate sets. The pool order must be the same for every K, so that K = 400 is always the start of K = 800. I fix the merge rule and version it.

*3. The replay label is biased.* The curve can only rise with K, because the page takes the highest ranker scores from a growing set. Part of that rise is false. A maximum over more noisy scores is larger even when the items are no better. The ranker has also seen few deep candidates in training, so its scores there are less reliable.

The randomized traffic corrects this. I fit a shrinkage factor per segment and per step of K, so that the predicted gain matches the measured gain. I keep the factors coarse for a reason that the arithmetic shows:

```text
rule of thumb      n per arm = 16 x CV^2 / d^2
assume CV = 3 and a relative effect d = 0.1%
n per arm          = 16 x 9 / 0.000001          = 144M requests
randomized traffic = 4.32B x 1%                 = 43.2M per day
per value of K     = 43.2M / 7                  = 6.2M per day
days needed        = 144M / 6.2M                = about 23
```

Live outcomes are too noisy to teach a curve for each user. They are good enough to correct an average curve. Replay gives the shape, and randomized traffic gives the scale. Requests from one user are correlated, so the real need is larger than 144M.

*4. Features.* All of them must exist before ranking starts.

- **Query and user:** intent uncertainty (the entropy of the topics that the recent history points to), user state, activity level, tenure and length of history.
- **Session:** items seen so far, watch time, likes and skips in this session, and the time since the last engagement.
- **Request:** surface, page depth, time of day, device class and network type.
- **Pool:** number of unique items, topic diversity, retrieval score quantiles, the margin of the top score, score gaps near each cutoff and overlap between sources.
- **System:** the current ranking budget enters through the price or threshold. Cluster load stays out of the learned model. Past policies chose K partly by load, so a load feature would teach the model that old habit.

I expect the pool features to matter most. A steep drop in scores after position 300 suggests that deeper candidates add little. A flat curve suggests that retrieval could not tell the candidates apart, so the ranker has more to do.

*5. Baselines and model.* I would build these in order, and each step must beat the previous one at equal mean K.

1. The first baseline is a fixed K. I tune it first, because the current 1,000 may simply be the wrong constant. The value 1,000 is not one of the seven values, so replay scores it directly from the same full-depth ranking.
2. The second baseline is a table of K by user segment and surface.
3. The third baseline is a rule that keeps candidates whose retrieval score passes a threshold.
4. The first learned model is the survival scorer with a threshold (approach 2).
5. The next model is a set of gradient boosted trees that predicts the gain of each step in K.
6. The main curve model is a small multilayer perceptron with six outputs, one for each step between the seven values.

Each output passes through a softplus, so a predicted gain is never negative. That matches the replay label, but real quality can fall when deep, badly scored items win places on the page. If the randomized traffic shows a real loss at a step, I cap K below that step for the segment. The curve is the running sum of the gains. The target is the relative loss against full depth, for example "K = 400 loses 1.2% of this page's value". The loss function is a Huber loss, because a few pages have extreme gains.

The relative target matters for fairness. With raw watch time, a heavy user's page is worth more minutes, so the policy would spend most compute on heavy users and starve the others. A relative target gives each request the same weight before any product decision changes it.

*6. Uncertainty.* An underestimate of the gain hurts a user, while an overestimate wastes a little compute. I train a second head for an upper quantile of the loss. When the median and the upper quantile are far apart, the policy uses the upper quantile, which leads to a larger K. New users and new surfaces therefore start near the old default.

*7. Price controller.* The controller compares utilization u with the target of 0.60 every five seconds:

```text
price = clip(price x exp(0.5 x (u - 0.60)), price_min, price_max)

at u = 0.80:  one step multiplies the price by exp(0.1) = 1.105
              one minute is 12 steps, and exp(1.2)      = 3.3 times
```

- The starting price for each hour comes from yesterday's logs. An offline search finds the price that would have met the budget.
- The lower limit keeps a small price at night. Idle GPUs still use power, and a large K still adds latency.
- The five-second loop is too slow for a sudden spike. Each orchestrator also caps K from its own view of the ranker's queue delay.
- Every orchestrator reads the same price, so I change it in small steps. Large steps would make all servers move together and cause load to swing.

*8. Deadline cap.* The policy looks up the largest K whose measured p99 ranking time fits in `remaining_ms`. A slow retrieval call therefore leads to a smaller K, and the request does not time out. This cap is applied before the price rule.

*9. Offline metrics.* No single number says that a K is right, so I read these together at equal mean K.

| Metric | Definition | What it catches |
|---|---|---|
| Downstream recall@N | Full-depth top N found among the K, divided by N | Good items that the cut removed. It never falls as K grows, so it needs a cost beside it |
| Precision@K | Full-depth top N found among the K, divided by K | Wasted ranking work. It tends to favor a small K |
| Session hit rate | Share of sessions with at least one positive action | Whether users found something they wanted. It is read online |

- **Value against cost:** I plot the kept share of full-depth value against mean K for every policy. The learned policy must lie above the tuned fixed policy across the useful range.
- **Regret:** I measure the gap to an oracle that sees the true replay curve at the same budget. It shows how much room is left.
- **Page overlap:** I measure how many of the 10 full-depth items also appear at the chosen K.
- **Calibration:** I compare predicted gain with measured gain by decile and by segment.
- **Off-policy estimate:** I use a doubly robust estimator on the randomized traffic. A deterministic policy matches a uniform random K about one time in seven, so one day gives about 6.2M matching requests.

I split the data by time and by user, so that the same user's habits do not leak across the split.

*10. Online experiment.* I would run two tests, both randomized by user.

- **Equal compute:** Both arms have the same mean K. The question is whether watch time and retention rise.
- **Equal quality:** The treatment arm has a lower mean K. The question is whether quality stays within an agreed margin, such as 0.1%, while GPU time falls.

Both tests report CTR, watch time, session hit rate, p99 latency and ranking-stage cost. CTR alone can reward clickbait, so it does not decide the launch by itself.

The guardrails are p99 latency, timeout rate, skips, reports, content diversity, exposure of new items, and results for less active users and low-end devices. I would use pre-experiment data to reduce variance, because the expected effects are small.

The two arms must not share one ranking pool. If the treatment frees GPUs, the price drops and the control arm also gets faster. I give each arm its own pool in proportion to its traffic, and its own price controller.

*11. Serving.* One request follows this time budget at p99:

| Step | Budget |
|---|---|
| Retrieval, merge and first safety filter | 60 ms |
| Choice of K (includes the light scorer in the threshold design) | 3 ms |
| Feature fetch for K candidates | 30 ms |
| Ranking | 70 ms |
| Re-ranking and final safety check | 12 ms |
| Network and slack | 25 ms |
| Total | 200 ms |

If the model misses its 3 ms limit, the library returns the value from the segment table.

K_max = 2,400 is a hard cap inside the library, and no model output or config push can exceed it. Capacity tests run at K_max, so the worst case is measured before launch.

*12. Feedback loops.* The policy changes the data that later models learn from.

- A small K shows fewer deep items, so the ranker gets fewer labels for them. The ranker then scores them poorly, and the next K model sees even less value in depth.
- The randomized 1% breaks this loop, because every request in it has an equal chance of a large K. I mark this traffic, and the ranker team can weight it more in training.
- Its cost is small. The mean of the seven values is 7,200 / 7 = 1,029, so it adds 1% x (1,029 - 700) = 3.3 candidates per average request. That is 0.5% of the target mean.

*13. Safety and fairness.*

- Eligibility and policy filters run before the cutoff and again before the page is shown. No load level turns them off.
- Every request gets at least 200 candidates, even in an emergency.
- New items get a small reserved share of the first positions in the pool. Otherwise a low K would remove them first, because their retrieval scores are weak.
- The features exclude sensitive attributes such as health or religion. I still audit K and quality by region, language and device class.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Dynamic K over a fixed K | It saves compute on confident requests and spends more on ambiguous ones | It adds complexity, and a regression can spread to later stages | I would keep a tuned fixed K if the dynamic policy gained little over it |
| Survival threshold as the first model | Labels are clear and one knob is tuned online | It treats all top N places as equal and depends on calibration | I move to the curve when rank position inside the top N matters |
| Predict a curve and apply a price | Load changes need no retraining | It needs full-depth labels | I would predict K directly if load never changed |
| One decision before ranking | It adds only 3 ms | It cannot use ranker scores | I would use two steps if the ranker's first scores are very informative |
| Seven values of K | Labels, tests and capacity plans stay simple | It loses a little precision | I would add values where many requests sit at one edge |
| Replay labels with live correction | The labels have low noise and a full curve | The ranker's bias remains in part | I would use only live data if traffic were far larger |
| In-process library | It has no network hop and no new service to fail | Each rollout touches the orchestrator | I would use a service if many products shared the policy |

The main alternative is early stopping. The ranker scores a first chunk, and the system then decides whether another chunk is worth its price. This uses better evidence, but the chunks run one after another. Five chunks of 15 ms each already take 75 ms, which is more than the ranking budget. A two-step version is a fair compromise: score 200 candidates, and then choose the size of one more parallel call.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The model times out or crashes | No K is chosen | The library uses the segment table and records the reason `fallback` |
| The price stream stops | Decisions use an old price | Servers keep the last price for 60 seconds, then use the segment table with the local queue cap |
| Traffic spikes | Ranking queues grow | The local cap acts at once, and the price follows |
| The price swings up and down | K and latency oscillate | The controller uses smaller steps, and an alert fires on repeated reversals |
| A new ranker ships | The curves are wrong | The policy is tied to a ranker version and returns to the table until it is retrained |
| One retrieval source fails | The pool shrinks and its scores shift | The policy uses the default K when pool statistics leave the training range |
| Calibration drifts | K swings widely although the traffic did not change | Refit the calibration map daily, and alert on a jump in mean K or in expected against measured recall@N |
| A cut hurts a later stage | Re-ranking gets fewer diverse items | Guardrails on diversity and new-item exposure trigger a rollback |
| A bug sends every request to K = 200 | Quality drops quietly | An alert watches the share of requests at each K |

The floor of 200 also shows how much load the design can absorb. The 1,167 GPUs score 116.7M candidates per second at full use. At 80% use and K = 200, they serve 116.7M x 0.8 / 200 = 467K requests per second, which is about 4.7 times the assumed peak.

I would watch these signals on one dashboard:

- The distribution of K by segment, surface and reason.
- Ranking utilization, queue delay, price and p99 latency.
- The predicted loss against the loss measured on the daily full-depth sample.
- The gap in watch time between the policy and a permanent 1% of users who keep the fixed K.
- Drift in the pool statistics and in the share of fallback decisions.

*Rollout:* The policy first runs in shadow mode and only logs its choice. It then serves 1%, 10% and 50% of users, with an automatic rollback on latency or quality alerts. The loop logs the request features, the chosen K and the downstream metric. The models retrain weekly and the calibration map is refit daily. A new version ships only if it beats the live one on the latest held-out day at equal mean K. I would retrain daily if drift alerts fired within the week.

**Follow-ups:**

1. **Why is a score threshold not enough?** Retrieval scores come from different sources and are often not comparable. A threshold also ignores the ranker, because it measures candidate quality and not the gain from ranking more of them. It gives no direct control over total compute. I still keep it as a baseline.

2. **How do you label a K that was never served?** I rank a 0.2% sample at full depth in the background and rebuild the page for each K. I then use randomized live traffic to correct the size of the gains.

3. **Do you trust the ranker when it always prefers a larger K?** I trust the shape of the curve more than its height. The maximum of noisy scores rises with K by itself. The live correction shrinks the gain, and it can shrink a deep step to nearly zero.

4. **What happens during a spike?** The local queue cap lowers K at once. The price then rises within seconds, so requests with small predicted gains give up candidates first. If K reaches 200 everywhere and the queue still grows, the system moves to a lighter ranker and then to a cached feed. Safety filters stay on.

5. **How do you run a fair A/B test on a shared cluster?** I split the cluster by arm and run one price controller for each arm. If a split is impossible, I fix the price in both arms, so that one arm cannot change the other arm's compute.

6. **Does a smaller K hurt new items or less active users?** It can. I reserve pool positions for new items, train on relative loss and set a floor for K. I also require that no major segment loses more than the agreed margin, even when the average improves.

7. **What changes when a new ranker ships?** Both the gain curve and the cost per candidate change. The new ranker runs on the full-depth sample for several days before launch, and a matching K policy is trained on those scores. The two models ship and roll back together.

8. **Would you use reinforcement learning?** I would not start with it. One choice of K has a small effect on the session, and the signal is weak, as the sample size shows. The priced curve already solves the one-step problem, and it is easy to debug. I would revisit this if tests show that K changes how long users stay over many pages.

9. **Can you save retrieval cost too?** Yes. A first model that uses only user and request features could choose how deep each source searches. It would run before retrieval, so it cannot see the pool. Retrieval is much cheaper per item in this design, so I would do it second.

10. **What is your fallback if direct prediction of K fails?** I predict each candidate's chance of entering the top N and count the candidates above a threshold. The labels exist, and the threshold is one value that an A/B test can tune.

11. **How do you know that the chosen K is right?** K is right when one more batch of candidates would not be worth its cost. Offline, I read recall@N and precision@K against mean K. Online, I read the session hit rate, CTR, latency and ranking cost.

12. **What if the probabilities are badly calibrated?** K swings widely, even though the order of candidates is unchanged. I fit Platt scaling or isotonic regression on a holdout, and temperature scaling is an option for a deep model. I then monitor expected against measured recall@N.

13. **How do you protect the latency SLA?** A hard K_max bounds the worst case. The deadline cap lowers K when little time remains, and the queue cap lowers it under load.

14. **What do you log, retrain and roll out?** I log request features, chosen K, the price or threshold, and the downstream metric. I retrain weekly. A new policy runs in shadow first, then takes 1%, 10% and 50% of users behind guardrail metrics.

15. **What is your A/B plan?** I bucket by user, so that one person always sees one policy. I compare the dynamic policy with a tuned fixed K on CTR, watch time, session hit rate, p99 latency and ranking-stage cost. Each arm gets its own ranking pool and controller. I run one test at equal compute and one at equal quality, with a margin and a duration fixed in advance.

16. **Which stage owns which trade-off?** Retrieval trades recall against cheap compute over a very large corpus. Ranking trades accuracy against GPU time and latency on the K candidates. Re-ranking trades the pure score order against diversity, freshness, policy rules and page layout. K sits on the boundary between the first two stages, so both teams own its guardrails.

**Variants:**

- **Lower cost at equal quality:** The model and price stay the same. The controller tracks the mean predicted loss, and it raises the price until that loss reaches the allowed level.
- **Separate counts per source:** The model predicts the gain of the next block from each source. A greedy step takes the block with the best gain per unit of cost until the gain falls below the price. Sources overlap, so the gain must be recomputed after each block.
- **Two cutoffs:** With a pre-ranker, I choose a pair of values from a small grid of about 12 pairs. The cost is the sum of both stages, and the same price rule applies.
- **Ads:** The value must include revenue and user cost. A missing bidder can lower the price that the winner pays, so replay must rerun the auction for each K.

**What a strong answer shows at each level:**

- **Mid level:** The candidate explains the stages, names useful features and proposes a model that predicts K. The candidate has a fixed K as a baseline and mentions latency, K_max and an A/B test.
- **Senior:** The candidate frames the task as value against cost, sees why direct regression of K lacks a label, and proposes a calibrated survival threshold or a value curve. The candidate sees that only one K is observed, and solves it with full-depth replay and randomized traffic. The answer includes a deadline cap, a fallback, and a comparison at equal compute.
- **Staff:** The candidate compares all three approaches and shows that a threshold is a price on each candidate. The candidate separates the value model from the price and explains how the controller stays stable. The candidate finds the bias in ranker-based labels, the interference between test arms and the feedback loop into ranker training. The candidate also plans joint releases with the ranking team, and asks whether tuning the fixed K would capture most of the gain.
