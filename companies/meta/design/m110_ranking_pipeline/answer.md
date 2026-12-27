# m110 answer: Ranking and recommendation pipeline

The design uses a funnel. Several cheap retrievers find about 3,000 posts, a small model keeps 400, and a large multi-task model scores those 400. A list-level step then builds the page of 20. The score combines predicted actions, and the serving path logs the exact features that later train the model.

All traffic numbers are the assumptions in `question.md`. Throughput and cost figures marked "assumed" need a load test before anyone relies on them.

**Plan for 45 minutes:** Spend 5 minutes on scope, 4 on scale, 8 on the end-to-end drawing, 10 on labels, features and the model, 12 on deep dives, and 6 on experiments and failures.

## **Clarify:**

Ask these questions first, and state a default for each one.

1. **Which surface is this?** The default is recommended posts from accounts that the user does not follow.
2. **What does the business want?** The default is long-term retention. Engagement is a short-term proxy for it.
3. **How large is the catalog, and how quickly does it change?** The default is 60 million new eligible posts per day with a 7-day life.
4. **What is the latency limit?** The default is 250 ms at p95 on the server.
5. **Which actions are logged?** The default is view, dwell, like, comment, share, hide and report.
6. **Which rules are hard limits?** Blocks, deletions, age limits and policy removals are always enforced.

**ML framing:** For user u, post i and context c, predict the probability of each action, P(action k | u, i, c, viewed). Then order posts by a weighted sum of those probabilities. This is pointwise multi-task prediction followed by list construction.

I choose pointwise prediction because calibrated probabilities can be combined, monitored and reweighted without retraining. A pairwise or listwise loss optimizes order directly, but its scores are harder to combine across actions.

**Out of scope:** Ads, the creation flow and training the integrity classifiers are out of scope.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests per day | 500M users x 10 | 5B |
| Average request rate | 5B / 86,400 s | about 58K per second |
| Peak request rate | 58K x 3 | about 174K per second |
| Posts served per day | 5B x 20 | 100B |
| Posts viewed per day | 100B x 0.6 | 60B |
| Eligible catalog | 300M x 0.2 x 7 days | 420M posts |
| Embedding index | 420M x (128 bytes for int8 values + 32 bytes for id and metadata) | about 67 GB per copy, before graph or list overhead |
| Pre-ranker scores at peak | 174K x 3,000 | about 520M per second |
| Heavy ranker scores at peak | 174K x 400 | about 70M per second |
| Heavy ranker accelerators | 70M / 200K per device (assumed) / 0.6 target load | about 580 |
| Scoring all 3,000 with the heavy ranker | 580 x 3,000 / 400 | about 4,350, so the pre-ranker saves most of the cost |

**Training data:** Assume 5% of viewed posts have an explicit action or a long view. That gives 3B positive rows per day and 57B rows with no action. Keep 10% of the second group, which is 5.7B rows. The daily set has 8.7B rows, and at 1 KB each it takes 8.7 TB. Thirty days take about 261 TB before compression.

**Feature snapshots:** The labels arrive after serving, so snapshots of viewed posts wait for the join. Holding 60B rows of 1 KB for one day needs about 60 TB. Shared user features should be stored once per request to reduce this.

**Main conclusion:** The expensive resource is heavy ranker scoring together with its item feature reads. Candidate count is therefore the main cost control.

## **API:**

```
POST /v1/recommendations
request:  user_id (from auth), surface, page_size=20, cursor, device, locale,
          session_events[] (recent actions not yet in the feature store)
response: request_id, items[{post_id, position, reason_code, tracking_token}],
          next_cursor, degraded (bool)

POST /v1/events
request:  events[{event_id, tracking_token, type, dwell_ms, client_ts}]
response: accepted count
```

- The tracking token is signed. It ties an event to the request, post, position and model version.
- The `event_id` makes retries safe, because the event pipeline removes duplicates.
- The cursor refers to a short-lived list of posts already served in this session, so pages do not repeat posts.
- Internal services expose `retrieve(user, context, k)`, `score(user, items, model_version)` and `rerank(items, policy_version)`.

## **Data model:**

| Store | Key | Main fields | Notes |
|---|---|---|---|
| Post metadata | post_id | author, created_at, topic, language, state | This is the source of truth for deletion and eligibility. |
| Item features | post_id | content embedding, counts by time window, quality scores | 420M x 1 KB is about 420 GB per copy. |
| User features | user_id | long-term interests, activity counts, last 100 actions | It is read once per request. |
| ANN index | post_id | item embedding, language, region, index version | Fresh posts go to a small second index. |
| Seen posts | user_id | recent post ids or a Bloom filter | A false positive only hides one unseen post. |
| Impression log | request_id, post_id | features, scores, position, model versions, exploration probability | Rows are append-only and partitioned by day. |
| Label table | request_id, post_id | actions, dwell, label close time | It is joined to the impression log. |
| Model registry | model_id, version | weights, feature schema hash, training range, metrics | Serving refuses a schema mismatch. |

## **Architecture:**

```
ONLINE PATH
 client
   |
   v
 recommendation service ---> user features + session events
   |
   | parallel calls, each with its own deadline
   +--> two-tower ANN search ....... 1,200
   +--> social graph ...............   600
   +--> topic and similar items ....   500
   +--> fresh posts and exploration    400
   +--> regional popular ...........   300
   |
   v
 merge, dedupe, eligibility filter      up to 3,000
   v
 pre-ranker (small model)               3,000 -> 400
   v
 item feature read -> heavy ranker        400 scored
   v
 re-ranker (variety, policy, explore)     400 -> 20
   v
 final eligibility check -> response
   |
   +--> served features, scores and versions --+
                                                |
OFFLINE AND NEARLINE PATH                       v
 client events -> dedupe -> label join <- impression log
      |                         |
      v                         v
 streaming counts          training table -> train -> offline gate
      |                                                  |
      v                                                  v
 feature store                    registry -> shadow -> canary -> A/B test
```

**Latency budget at p95:**

| Step | Budget |
|---|---|
| User features and session events | 25 ms |
| Parallel retrieval | 40 ms |
| Merge and filter | 10 ms |
| Pre-ranker | 25 ms |
| Item feature read | 30 ms |
| Heavy ranker | 60 ms |
| Re-ranker | 15 ms |
| Final check and response | 25 ms |
| **Sum** | **230 ms, which leaves 20 ms** |

Percentiles do not add exactly, so the total must be measured. The sum is still a useful planning limit. A retriever that misses its deadline is skipped, and the request continues with the others.

## **Deep dives:**

### 1. Labels

- **Viewed only:** A post counts as an example only if it was on screen long enough to be seen. Unviewed posts are unknown, so they are not negatives.
- **Positive tasks:** The tasks are like, comment, share, and long view. Long view is defined relative to posts of similar length, because raw watch time favors long videos.
- **Negative tasks:** Hide and report are separate tasks. They are rare, but they carry a strong signal.
- **Label window:** Most actions arrive within minutes. I close labels after 24 hours for the daily set. The frequent update uses a short window, so it corrects for late positives.
- **Sampling:** Kept rows with no action receive weight 10, because 10% were kept. This restores the original base rates for every task, so the probabilities stay calibrated.
- **Survey signal:** A small survey asks whether the post was worth the user's time. It checks whether the engagement proxy matches what users value.

### 2. Features (reported deep dive)

| Group | Examples | Computed by | Target freshness |
|---|---|---|---|
| User, long term | topic affinities, language, active days | daily batch | 1 day |
| User, short term | last 100 actions, topics in this session | stream and request | seconds |
| Item, content | image, video and text embeddings, topic, length | at upload | once |
| Item, activity | views, like rate, hide rate over 1 hour, 1 day and 7 days | stream | 1 to 5 minutes |
| Author | quality history, posting rate | daily batch | 1 day |
| Cross | user's past rate with this topic, format and author | batch and stream | hours |
| Context | device, network, local hour, surface | request | live |

Five rules make these features safe to use:

1. **Smooth the rates:** Use (likes + a x m) / (views + a), where m is the category mean and a is the prior strength. With m = 0.05 and a = 100, a post with 1 like in 2 views gets 6 / 102 = 0.059, and its raw rate is 0.50.
2. **Transform heavy tails:** Apply a log or quantile transform to counts.
3. **Hash large id spaces:** Hashing 500 million ids into 100 million rows of 64 floats takes 25.6 GB. Collisions are the cost, and two hash functions reduce them.
4. **Mark missing values:** Use an explicit missing flag. Zero must keep its real meaning.
5. **Prove the value:** Run an ablation for each new feature group. Remove a group whose gain does not pay for its storage and latency.

### 3. Candidate generation

**Baseline:** Start with regional popular posts and item-to-item similarity from co-engagement. Both are cheap, and they remain as fallbacks.

**Main retriever:** A two-tower model maps the user and the post to 128-dimensional vectors. The score is their dot product, so approximate nearest neighbor search can run over the full catalog. The post vectors are computed ahead of time, and the user vector is computed for each request.

**Training:** Use sampled softmax with other posts in the batch as negatives. Popular posts appear in batches more often, so subtract log Q(i), where Q(i) is the sampling probability of post i. Add some uniform random posts, because served posts alone do not look like the full catalog. Add a few hard negatives after the model learns the easy cases.

**Reason for several sources:** One embedding cannot represent every reason to show a post. Each source has a quota, so a large source cannot crowd out fresh posts. Set each quota by the marginal gain it gives after ranking.

**Metric:** Measure recall@K against later positive actions on held-out days. Also measure how many of the heavy ranker's best posts survive retrieval on a sampled set. Logged positives alone favor the old system, because they exist only for posts that it showed.

**Index updates:** New posts enter a small fresh index within 5 minutes, and a full index is rebuilt daily. The user tower and the index must share one version, so they are switched together.

### 4. Pre-ranker

The pre-ranker is a small network over cached user and item vectors plus a few cheap features. It learns from the heavy ranker's scores through distillation. Its training set includes posts that it would have dropped, because impressions alone would hide its own errors.

Its main metric is agreement with the next stage. For a sampled request, score all 3,000 posts with the heavy ranker offline. Then measure how many of the true top 20 are among the 400 that the pre-ranker kept.

### 5. Heavy ranker

**Baselines, in order:** The first baseline is a popularity and recency rule. The second is logistic regression or gradient-boosted trees on dense features. A neural model must beat the tree model by enough to pay for its cost.

**Model:**

- Embedding tables encode sparse ids, and a small network encodes dense features.
- An attention layer reads the last 100 user actions, with the candidate post as the query.
- Cross layers in the style of DCN-V2 learn feature interactions.
- A mixture-of-experts layer with one gate per task feeds one output per action. It reduces conflict between tasks with different patterns.

**Loss:** Sum a weighted binary cross-entropy over the tasks. Tune the task weights on validation data, and check each task separately. An average can hide damage to rare tasks such as report.

**Position bias:** Users see the top position more often, so its action rates are higher for equal quality. Add a small side network that takes position and device, and set position to a fixed value when serving. A small randomized slice of traffic estimates the position effect and tests this correction.

**Value function:** score = sum over k of w_k x p_k, with negative weights for hide and report.

| Post | like (1) | comment (5) | share (8) | long view (0.5) | hide (-20) | Score |
|---|---|---|---|---|---|---|
| P | 0.10 | 0.010 | 0.020 | 0.40 | 0.005 | 0.10 + 0.05 + 0.16 + 0.20 - 0.10 = 0.41 |
| Q | 0.12 | 0.005 | 0.005 | 0.50 | 0.020 | 0.12 + 0.025 + 0.04 + 0.25 - 0.40 = 0.035 |

Q has more likes and long views, but P wins because fewer people hide it. The weights are product decisions. Tune them with online tests against retention, and keep them outside the model so that they can change without retraining.

**Calibration:** The sum has meaning only if each probability is accurate. Check predicted against observed rates by task, country, surface and post age. Fit a small calibration layer on recent data after each training run.

### 6. Re-ranking

The ranker scores each post alone, so it cannot see that the page has five similar posts. The re-ranker builds the page greedily. At each slot it picks the post with the best score after penalties for a repeated author, topic or near-duplicate.

It also applies these rules:

- An author can hold at most 2 of the 20 posts.
- Borderline content is demoted according to the policy label.
- About 1% of viewed slots go to exploration, and the selection probability is logged.

A learned list model can replace the greedy rule later. The greedy rule is a sound first version because it is fast and easy to explain.

### 7. Training and serving skew (reported deep dive)

Skew means that the inputs or their meaning differ between training and serving. The offline metric then describes a model that users never receive.

| Cause | Example | Prevention |
|---|---|---|
| Two code paths | SQL counts a 7-day window by calendar day, and the service uses a rolling window | Define each feature once, and generate both versions from it. |
| Leakage from the future | A training row at 10:00 uses the like count at 24:00 | Log features when serving, or join on values known at that time. |
| Stale values | The stream is 3 hours late, but training used fresh counts | Log the value actually served, and monitor its age. |
| Different defaults | Offline uses null, and online uses 0 | Store defaults in the feature definition. |
| Mixed versions | A new user tower searches an old item index | Release the pair together, and check versions on every call. |
| Different population | The pre-ranker trains on impressions but scores all candidates | Sample its training rows from all candidates. |

**Main decision:** The service logs the features that the model used, and training reads that log. This removes most feature skew by design. The cost is storage, along with a wait before a new feature has history.

**New features:** Log the feature in shadow for about two weeks before training on it. A backfill with point-in-time joins is faster, but it needs event timestamps and must be compared with a sample of shadow logs.

**Detection:**

1. Replay a sample of logged requests through the offline model. Scores must match the online scores within a small tolerance.
2. Compare each feature's online and training distributions daily. Alert on the missing rate, mean and quantiles.
3. Compare predicted and observed action rates each hour.
4. Block a model when its feature schema hash differs from the serving schema.

### 8. Offline evaluation

- **Split by time:** Train on days 1 to 28, validate on day 29 and test on day 30. A random split leaks future behavior.
- **Metrics by stage:** Use recall@K for retrieval and top-20 survival for the pre-ranker. For the ranker, use normalized entropy, AUC grouped by user and calibration. Use NDCG@20 for the final list.
- **Slices:** Report new users, new posts, small languages, countries and creator size.
- **Counterfactual check:** The exploration traffic has known probabilities, so inverse propensity scoring can estimate a new policy. The variance is high when the policies differ a lot, so use it only to screen ideas.

### 9. A/B test design (reported deep dive)

1. **Hypothesis:** State one change and one expected effect. For example, the new ranker raises valued engagement per user without raising hides.
2. **Unit:** Randomize by user. Randomizing by request would show one person both systems and would hide long-term effects.
3. **Primary metric:** Use weekly valued engagement per user. It counts long views, comments and shares, and it subtracts hides.
4. **Guardrails:** Track hides, reports, policy-violating views, retention, latency, crashes, creator reach and serving cost.
5. **Sample size:** Use n = 16 x variance / effect squared per arm, for about 80% power at the 5% level.
   - Assume a weekly mean of 20, a standard deviation of 40 and a target lift of 0.5%, which is 0.1.
   - Then n = 16 x 1,600 / 0.01 = 2.56 million users per arm.
   - Adjusting for each user's earlier behavior (CUPED) with correlation 0.6 multiplies variance by 1 - 0.36 = 0.64. That gives about 1.64 million.
   - A 1% arm has about 5 million daily users, so it is large enough for this metric.
   - Retention needs more. A change of 0.05 points from 80% needs 16 x 0.16 / 0.0005 squared, which is about 10.2 million users per arm. A 2% arm is just short of that daily count, so use 3%.
6. **Duration:** Run for at least two full weeks. This covers weekday patterns and lets some novelty fade.
7. **Validity checks:** Run an A/A test first. Check for sample ratio mismatch before reading any metric. Fix the end date, or use a sequential test if people will look early.
8. **Interference:** Both arms share creators and train on shared logs, so the arms affect each other. Train each arm's model on its own logs when that question matters. Use a creator-side or cluster test to measure creator effects.
9. **Decision:** Ship when the primary metric improves and no guardrail crosses its limit. Write the limits before the test starts.
10. **After launch:** Keep a small long-term holdout for several months. It measures the total effect of many launches.

Interleaving mixes two rankers in one page and needs less traffic to compare them. I use it to choose finalists. It cannot measure retention, so the A/B test still makes the decision.

### 10. Feedback loops and exploration

The model trains on posts that earlier models chose. A post that is never shown never earns data, and popular posts gain more exposure.

Exploration gives new posts a fair first test. One percent of 60B views is 600M views per day. At 100 views per post, that budget tests 6 million posts, which is 10% of the 60 million new eligible posts. A content-based prior must therefore choose which posts to test, and the remaining posts depend on content retrieval.

Thompson sampling is a good second step, because it spends more views on uncertain posts with high potential. Logged probabilities allow later correction.

### 11. Safety and privacy

- **Hard filters run twice:** They run after retrieval and again before the response. A post can be deleted between the two checks.
- **Failure rule:** If eligibility cannot be confirmed, the post is not shown.
- **Integrity stays separate:** A high engagement score can never cancel a policy removal. Borderline posts are demoted, because engagement can rise as content approaches the policy limit.
- **Teens:** Apply stricter content rules and limit repeated sensitive topics.
- **User control:** Hide, "not interested" and history reset affect the next request.
- **Privacy:** Use only data allowed for this purpose. Set retention limits, propagate deletions to training data, and exclude sensitive traits from features. Check proxies for those traits as well.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Number of stages | retrieval, pre-ranker, ranker, re-ranker | one model over all candidates | The large model would need about 7.5 times more accelerators for 3,000 posts. |
| Retrieval model | two towers with ANN search | a model with user-item crosses | The dot product allows a search over 420M posts, and the ranker adds the crosses later. |
| Objective | several actions and a value function | one label, such as click | One label is easy to game and ignores negative feedback. |
| Loss | pointwise and calibrated | pairwise or listwise | Calibrated outputs can be combined, and the re-ranker handles the list. |
| Features for training | logged at serving | recomputed offline | Logging costs storage, but training sees the real inputs. |
| Model update | daily training with updates every few hours | full online learning | Frequent updates capture new trends, and a gate still blocks bad models. |
| Page scoring | at request time | computed ahead for all users | Request-time scoring uses session actions. Precomputed lists serve as a fallback. |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Heavy ranker is slow or down | p95 latency, timeout rate | Cut candidates from 400 to 200, then use pre-ranker order. |
| A retriever fails | candidates per source | Continue with other sources, and raise their quotas. |
| Feature stream is late | feature age, missing rate | Use the last batch value and its age. Pause model updates. |
| Bad model release | calibration, hides, canary metrics | Roll back to the last version, which stays loaded. |
| Index and tower versions differ | version check, sudden recall drop | Reject the pair, and return to the last matching pair. |
| Event loss or duplication | events per impression, duplicate rate | Stop training on that partition, repair it and replay. |
| Traffic exceeds capacity | queue time, load | Shed optional work first, and serve cached regional lists last. |
| Slow drift | normalized entropy by day, slice metrics | Retrain, and review the features that moved most. |

The fallback order is full pipeline, fewer candidates, pre-ranker only, cached personal list, and then regional popular posts. Eligibility filters run at every level of this order.

**Release path:** A model passes the offline gate, then runs in shadow with no user effect. It next moves to a small canary, and then to the A/B test.

## **Follow-ups:**

1. **Which features matter, and how are they built?** Recent user actions, post activity rates and user-topic history usually matter most. That is an expectation, so an ablation must confirm it. Deep dive 2 gives the table and the rules.
2. **How do you prevent skew?** Define features once, log them at serving, replay scores for parity and block schema mismatches. Deep dive 7 covers each cause.
3. **How do you design the A/B test?** Randomize by user, choose one primary metric, size the test before launch, check the sample ratio and set guardrail limits. Deep dive 9 shows the arithmetic.
4. **What about new users and new posts?**
   - A new user gets regional popular posts across varied topics, plus any interests chosen at sign-up. Session actions update the user vector quickly.
   - A new post uses content embeddings and author features, and it can win exploration views.
5. **How do you correct position bias?** Use the position side network in training and a fixed position at serving. Check the correction on randomized traffic.
6. **Offline metrics improved, but the online test is flat. What do you check?** I check these causes in order:
   - The experiment may lack power, or the sample ratio may be wrong.
   - Online scores may not match offline scores for the same requests.
   - The offline data may favor the old system, because it holds only posts that the old system showed.
   - The re-ranker or value weights may cancel the change, so compare the final pages.
   - The offline metric may not track the online goal. Compare past launches on both metrics.
7. **How do you combine several actions?** Use calibrated probabilities with explicit weights, as in deep dive 5. Search the weights with online tests under guardrails.
8. **How do you cut serving cost in half?** I would try these steps in order, and measure quality after each one:
   - Reduce the 400 candidates to 250, which removes 37.5% of heavy ranker scoring.
   - Encode the user history once per request, and reuse it for all posts.
   - Quantize the model to int8 or FP8, and check calibration again.
   - Distill the model into a smaller one.
   - Use fewer candidates for users whose rankings barely change.

## **What a strong answer shows at each level:**

The source states no level for this question. The descriptions below are coaching guidance written for this bank, and they are not an official rubric.

- **E4:** The candidate draws the stages correctly and chooses sensible labels, features and a baseline. The candidate names AUC, NDCG and an A/B test, and can explain two-tower retrieval with some help.
- **E5:** The candidate leads the conversation and sizes the funnel. The answer covers calibration, position bias, delayed labels and skew without prompting. The A/B test has a unit, a primary metric, guardrails and a sample size.
- **E6:** The candidate starts from the product goal and questions the engagement proxy. The answer finds the main cost, shows how stages limit each other, and covers feedback loops, creator effects and interference. It also gives a staged delivery plan and says which parts to skip at first.
- **E7 and above:** The candidate treats the pipeline as a shared platform for many surfaces. The answer covers common feature definitions, experiment rules, long-term holdouts and ownership between teams. It also names the evidence that would change the direction.

**Common mistakes:**

- The candidate spends most of the time on network layers and never defines a label.
- The candidate treats unviewed posts as negatives.
- The candidate names skew but cannot describe a test that finds it.
- The candidate lists many metrics and does not choose the one that decides the launch.
