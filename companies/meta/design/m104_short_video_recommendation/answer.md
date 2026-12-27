# m104 answer: Short video recommendation

**Short version:** Start from retention and define the metric tree. Then narrow about 100M eligible videos to 10 with four stages: retrieval, pre-ranking, ranking and re-ranking. A multi-task ranker predicts several viewer actions, and a value model combines them. Reserve a small, measured share of traffic for exploration. Launch only through a user-level A/B test with guardrails.

**Plan for 45 minutes:** Spend 5 minutes on scope and metrics, 3 on the four-stage diagram, 4 on arithmetic, 8 on features and labels, 10 on models, 10 on evaluation and A/B design, and 5 on cold start, bias and failures. The reports expect the four stages from the start, so name them in the first minute and draw them after the metrics. The reports also say that metrics, features and experiments separate candidates, so protect that time.

Traffic, hardware rates and baseline rates below are assumptions for this bank. Only the funnel sizes, the objective and the topic list come from the report.

**Clarify:**

- **Goal:** I ask whether the team wants more minutes today or more people who return next week. I choose retention as the top goal.
- **Surface:** I assume one full-screen video with autoplay, and the viewer swipes to move on. This matters because the viewer sees every video that starts.
- **Content:** I assume that most videos come from accounts the viewer does not follow. The social graph is therefore a signal and does not limit the pool.
- **Freshness:** I ask how fast a swipe should change the feed. I assume about 10 seconds.
- **Scope:** I leave out upload, transcoding, delivery and ads. I consume safety labels from another system.

**Metric tree:**

| Layer | Metric | Purpose |
|---|---|---|
| Top goal | daily active users and 7-day retention | It decides whether the product got better. |
| Online proxy | watch time per user, completion rate, shares per user | It moves within days, so an experiment can read it. |
| Model objective | long view, completion, expected watch, like, comment, share, follow, negative feedback | The model trains on these for each impression. |
| Guardrails | sessions per user, complaints, reports, "not interested" rate, crash rate, latency, creator reach | A launch stops when one of these gets clearly worse. |

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Views per user per day | 30 min x 60 s / 15 s | 120 |
| Impressions per day | 500M x 120 | 60B |
| Average impressions per second | 60B / 86,400 | about 694k |
| Page requests per day | 60B / 10 | 6B |
| Page requests per second | 6B / 86,400 | about 69k average, 140k peak |
| Pre-ranker scores at peak | 140k x 10,000 | 1.4B per second |
| Ranker scores at peak | 140k x 400 | 56M per second |
| Uploads per second | 20M / 86,400 | about 231 |

- **Ranker hardware:** Assume that one accelerator scores 200k candidates per second. The peak needs 56M / 200k = 280 accelerators, and 560 at 50% utilization.
- **Pre-ranker hardware:** Assume 10M light scores per second per accelerator. The peak needs 140, and 280 at 50% utilization.
- **Vector index:** One video vector has 128 dimensions at 1 byte each, which is 128 B. Graph links add about 256 B. The index is 100M x 384 B = 38.4 GB, so one replica fits in the memory of one host.
- **Training log:** Features take about 2 KB per impression, so a full log is 60B x 2 KB = 120 TB per day. I keep all rows with an explicit action (assume 10%) and a 10% sample of the others. That keeps 6B + 5.4B = 11.4B rows, or about 23 TB per day.

The arithmetic shows why the funnel exists. Running the heavy ranker on 10,000 candidates would cost 25 times as much as running it on 400.

**API:**

```
POST /v1/reels/feed
  body: { session_id, page_token, page_size: 10, device, network, recent_events[] }
  resp: { request_id, items: [ { video_id, slot, tracking_token } ], next_page_token }

POST /v1/reels/events
  body: { events: [ { event_id, tracking_token, type, watch_ms, video_ms,
                      loops, client_ts, foreground } ] }
  resp: 202 Accepted

internal: Rank(user_id, candidate_ids[], context) -> scores per task
```

The user id comes from the login session. The tracking token links each event to its request, slot, model version and exploration probability. The client may retry events, so the server removes duplicates by `event_id`.

**Data model:**

| Store | Key | Contents | Technology |
|---|---|---|---|
| Video metadata | video_id | creator, topics, language, length, safety state, created time | replicated key-value store |
| Video features | video_id | content vector, counters over 1 hour, 1 day and 7 days | online feature store, in memory |
| User features | user_id | long-term interests, language, vectors | online feature store |
| User sequence | user_id | last 500 events with video, watch ratio and time | in-memory store with a write-through log |
| Seen set | user_id | ids shown in the last 30 days, as a Bloom filter | in-memory store |
| Block list | user_id | videos and creators that the viewer rejected, with no expiry | replicated key-value store |
| Vector index | video vector | approximate nearest neighbor graph plus filter tags | index service with replicas |
| Impression log | request_id, slot | served features, scores, propensity, model version | stream, then columnar files |
| Label table | request_id, slot | joined outcomes for each task | columnar files, partitioned by hour |

A Bloom filter can wrongly say that a video was seen. That error only hides one good video, so it is acceptable.

**Architecture:**

```
 client --feed--> gateway --> feed service
   |                            |
   |     1. RETRIEVAL  100M -> 10,000    two-tower ANN, item-to-item,
   |                            |        follows and friends, trending, fresh pool
   |                            v
   |     hard filters: safety, seen, blocked, region, age
   |                            v
   |     2. PRE-RANK   10,000 -> 400     light DCN-V2 or DLRM
   |                            v
   |     3. RANK       400 scored        DCN-V2 trunk + MMoE heads
   |                            v
   |     4. RE-RANK    400 -> 10         value model, diversity, exploration, rules
   |                            |
   |<------- 10 videos ---------+------> impression log (features, propensity)
   |                                              |
   +--events--> stream --> online counters        v
                   |        and user sequence   label join --> training --> eval gate
                   +-----------------------------^                             |
                                                      model registry <---------+
                                                      shadow -> canary -> A/B
```

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Gateway and user feature fetch | 40 ms |
| Retrieval sources in parallel, then filters | 60 ms |
| Pre-ranking | 40 ms |
| Feature fetch for 400 videos | 40 ms |
| Ranking | 90 ms |
| Re-ranking and logging handoff | 30 ms |
| Total | 300 ms |

The client requests the next page when about 3 videos remain, so the viewer rarely waits. A short page also limits how stale the prepared videos become.

**Framing:** For a viewer u, a video v and a context c, the ranker predicts a set of outcomes. A value model turns them into one score. The re-ranker then chooses an ordered page, because the value of a video depends on the videos around it.

**Labels:**

| Task | Label | Loss | Caution |
|---|---|---|---|
| Long view | 1 if watch time passes a threshold for that length bucket | cross-entropy | A fixed threshold in seconds would favor long videos. |
| Completion | 1 if at least 95% was played | cross-entropy | Short videos complete easily, so length must be an input. |
| Expected watch | watch-time quantile inside the length bucket | regression | The raw number of seconds mixes interest with length. |
| Like, comment, share, follow | 1 if it happens within the join window | cross-entropy | These events are rare, so their heads share a trunk. |
| Negative | 1 for a report or "not interested" | cross-entropy | It is very rare and very informative. |

- **What CTR means here:** The report lists click-through rate as one ranker output. Autoplay has no click on most views, so I replace it with the long-view label. I keep CTR for entry points that show a thumbnail.
- **Missing labels:** A video that was sent but never started gets no label. Treating it as a negative would teach the model a false lesson.
- **Join window:** The label job waits 30 minutes for most events. Late shares and follows arrive as corrections in the daily training run.

**Features:**

| Group | Examples | Freshness |
|---|---|---|
| User | language, region, long-term topic interests, activity level, allowed demographics | hours |
| User sequence | last 500 videos with watch ratio, topic, creator and time gap | seconds |
| Video | creator, topic, audio, length, age, visual and text vectors | fixed at upload |
| Video counters | long-view, share and report rates over 1 hour, 1 day and 7 days, smoothed | seconds to minutes |
| Cross | user and topic affinity, user and creator affinity, target attention over the sequence | request time |
| Context | hour, day, device, network, session depth, last action | request time |
| Social | friends who shared it, friend-graph vector from GraphSAGE | hours |

Rates need smoothing, because one long view out of one impression does not mean 100%. I use (positives + a) / (impressions + a + b), where a and b come from the creator or topic average.

**Model and baselines:**

1. **First baseline:** Show the most popular fresh videos per region and language. It needs no personal data, and it later serves as the fallback.
2. **Second baseline:** Use item-to-item collaborative filtering for candidates and gradient boosted trees for the long-view label. This baseline shows how much the deep model really adds.
3. **Retrieval:** A two-tower model embeds the user and the video, and the score is their dot product. It trains with softmax over the other videos in the batch. Popular videos appear too often as negatives, so training subtracts log q(v) from each logit, where q(v) is the sampling probability of the video. I add hard negatives from videos that reached the pre-ranker and lost.
4. **Other sources:** Separate sources cover similar items, follows and friends, trends, and fresh videos. Each one has a quota, so one source cannot fill the pool.
5. **Pre-ranker:** A small DCN-V2 or DLRM model learns from labels and also from the scores of the heavy ranker. I judge it by how many of the ranker's top videos survive the cut.
6. **Ranker:** A DCN-V2 trunk learns explicit feature crosses. Target attention over the user sequence compares each candidate with past videos. MMoE (multi-gate mixture of experts) gives each task its own mix of shared experts, which reduces harm between tasks that conflict.
7. **Value model:** The final score is a weighted sum of the calibrated predictions.

**Value model example:** The weights are made up: long view 1, like 2, comment 4, share 10, negative -20.

| Video | Long view | Like | Comment | Share | Negative | Score |
|---|---|---|---|---|---|---|
| A | 0.50 | 0.08 | 0.005 | 0.010 | 0.01 | 0.50 + 0.16 + 0.02 + 0.10 - 0.20 = 0.58 |
| B | 0.62 | 0.05 | 0.002 | 0.004 | 0.02 | 0.62 + 0.10 + 0.008 + 0.04 - 0.40 = 0.368 |

Video B holds attention better, but A wins because B annoys more people. I tune the weights with online experiments against retention, because no offline label contains the right weights.

**Deep dives:**

**1. Feature collection:** One reported session stayed on this topic and on A/B testing, so I prepare the full path.

- **Client events:** The client logs video start, watch time every few seconds, pause, loop, swipe, sound, like, comment, share, follow, report and app background. Watch time counts only while the video is visible and playing.
- **Event quality:** Every event has an id, a client time and a server time. The stream job removes duplicates, rejects impossible values such as negative watch time, and corrects clock drift.
- **Two paths:** The stream path updates counters and the user sequence within seconds. The batch path recomputes long-window features each day and repairs late data.
- **Point-in-time truth:** The feed service logs the exact feature values that it used. Training reads those values, so a counter from the future cannot leak into a row.
- **New features:** A new feature has no served history. I log it in shadow for about two weeks, or I backfill it with a strict point-in-time join.
- **Skew check:** A job recomputes a sample of logged features offline and compares them. It alerts on the mismatch rate, the missing rate and the shift in distribution for each feature.
- **Selection:** I keep a feature when it lifts normalized entropy or a user-level metric enough to pay for its latency and storage. I also need an allowed purpose for it.

**2. Offline evaluation:** I split by time, so I train on past days and test on the next day. A random split would leak future popularity.

| Stage | Offline metric | Reason |
|---|---|---|
| Retrieval | recall@k against later long views, per source | This stage must not lose good videos. |
| Pre-ranking | overlap with the ranker's top 50 | It should agree with the heavy model. |
| Ranking | AUC per task and per user, normalized entropy, calibration | The value model needs correct probabilities as well as order. |
| Whole page | NDCG on the value label, topic coverage | The viewer experiences the page. |

Logged data covers only what the old policy showed. I therefore treat offline metrics as a gate and never as proof. Traffic with random exploration allows an off-policy estimate, and I report its variance.

**3. Calibration:** I sampled ordinary rows at 10%, so I give each kept one a weight of 10. This corrects every task head at once. If one head trains without weights and its negatives were kept at rate r, the fix is p = q / (q + (1 - q) / r). For q = 0.30 and r = 0.10, p = 0.30 / 7.30 = 0.041. I check predicted over observed rates by task, length bucket, country and user age, and I fit a small calibration layer when they drift.

**4. A/B test design:** I use one concrete launch as the example, which is a new ranker.

- **Hypothesis:** The new ranker raises watch time per user by at least 0.5% and does not lower 7-day retention.
- **Unit:** I randomize by user, because a person must see one consistent system. Per-impression metrics then need user-level variance, through the delta method or a bootstrap over users.
- **Sample for watch time:** Assume a mean of 30 minutes and a standard deviation of 40. The effect is 0.15 minutes. With 80% power and a 5% two-sided test, n is about 16 x 40^2 / 0.15^2 = 1.14M users per arm.
- **Variance reduction:** CUPED uses the watch time of each user before the test. With a correlation of 0.7, the variance falls to 1 - 0.49 = 0.51 of its value, and n falls to about 0.58M.
- **Sample for retention:** Assume a 60% baseline and a detectable change of 0.1 percentage points. Then n is about 16 x 0.24 / 0.001^2 = 3.84M per arm. One percent of 500M daily users is 5M, so 1% per arm is enough.
- **Duration:** I run at least two full weeks to cover weekly cycles. I fix the end date in advance, or I use a sequential test if people will look early.
- **Validity:** I run an A/A test first. During the test I check the sample ratio, because a broken split makes every other number useless.
- **Segments:** I read new and returning users, heavy and light users, region, language, device and creator size. I name these before launch and correct for multiple comparisons.
- **Novelty:** I plot the effect by days since first exposure. A lift that fades is a novelty effect. A 1% holdout that stays on the old system for months measures the lasting effect.
- **Interference:** User arms share one pool of videos and creators, so treatment can use up the exploration budget of control. For cold-start and creator changes, I split both users and videos so that each arm has its own pool.
- **Decision:** I launch when the main metric wins and no guardrail crosses its limit. Higher watch time with lower retention or more complaints is a rejection.

**5. Bias in the logs:**

- **Position:** In a list, people examine the top more often. I estimate the examination probability by randomly swapping slots for a small share of traffic, and I weight each click by its inverse. A click in a slot with propensity 0.5 gets a weight of 2. A row without a click is ambiguous, because the viewer may never have looked at it, so it needs the matching correction in the loss. I clip large weights, because a tiny propensity gives a huge variance.
- **Position in autoplay:** Here every started video is seen, so the slot effect comes mostly from fatigue and from people who leave. I use slot and session depth as inputs in a small side tower. At serving, I fix them to one constant value for all candidates.
- **Length:** Longer videos collect more seconds. The length buckets in the labels remove most of this effect.
- **Popularity:** The log q correction and the smoothed counters reduce it in retrieval.
- **Selection:** The model sees outcomes only for videos that were chosen. Exploration traffic with logged probabilities is the main remedy.

**6. Cold start:**

- **New video:** Vectors from the frames, audio and text give it a place in the index before any view. A fresh source then gives it a test audience. Assume that 60% of uploads qualify and each gets 100 impressions. That costs 12M x 100 = 1.2B impressions, which is 2% of traffic.
- **Graduation:** At a true long-view rate of 0.30, 100 views give a standard error of about 0.046. This is enough to stop weak videos and promote strong ones to a larger test. Thompson sampling handles the middle, because it draws from each video's posterior and explores uncertain videos more.
- **New user:** The first page mixes popular, safe videos from several topics in the right language and region. I use an optional interest picker. The sequence features react after a few swipes, so the feed adapts within the session.
- **New creator:** Creator features fall back to the topic average, and a small reach guarantee keeps new creators in the system.

**7. Re-ranking:** The page is built one slot at a time. MMR picks the video with the highest lambda x score - (1 - lambda) x (largest similarity to the videos already picked). Rules limit repeats of a creator, topic or audio track. One slot in some pages is an exploration slot. Epsilon-greedy is the simple first version, and its logged probability supports later off-policy work.

**Serving:** User features are fetched once per request and shared across all 400 candidates. Item vectors are computed ahead of time, and the user vector is computed at request time. The user tower and the item index must share one version, so I deploy them as a pair. The ranker updates from the stream about every hour, and a full retrain runs daily. A new model passes the offline gate, then shadow traffic, then 1% canary, and then the A/B test.

**Feedback loops:** The model trains on data that it caused, so early luck can become permanent. I keep an exploration share, log propensities, cap topic share per page, and watch the spread of topics per user over time. Two arms that train on each other's data also blur an experiment, so important tests train each arm only on its own traffic.

**Safety:** Content that breaks policy is removed before retrieval, and the check repeats just before the response. Playback checks once more, because a prepared page can be minutes old. Borderline content can stay up, but it is demoted and never enters exploration. Accounts of minors use a stricter pool. I also watch for runs of similar harmful topics in one feed, because a sequence can be harmful when each video is allowed alone. Viewers can reset their interests and see why a video was shown.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Four stages over two | The heavy model runs on few videos. | More models must stay consistent. | For a corpus of 100k videos, I would drop the pre-ranker. |
| Two-tower over a cross model in retrieval | Dot products allow a fast index search. | It misses fine user and video crosses. | I would add a better pre-ranker first. |
| MMoE over one model per task | Rare tasks borrow strength, and serving costs less. | Tasks can still hurt each other. | I would split off a task if its AUC falls after joining. |
| Weighted sum over one learned reward | Teams can read and tune it. | The weights need many experiments. | With enough long-term data, I would learn a retention model. |
| Hourly updates over daily | Trends reach the ranker fast. | Bad data also reaches it fast. | I would slow down if the data checks are weak. |
| Exploration at about 2% | New videos and unbiased data survive. | Some viewers see weaker videos. | I would tune the share against creator and viewer metrics. |
| Page of 10 over a page of 30 | The feed adapts sooner. | The server gets 3 times the requests. | On poor networks, I would prepare more videos. |

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Ranker is slow or down | p99 latency and timeout rate | Serve the pre-ranker order, and then the regional popular list. |
| Feature store returns blanks | missing rate per feature | Use trained default values, and shed optional features. |
| Training and serving skew | mismatch rate on the logged sample | Block the model push and roll back the feature change. |
| Event stream lags | consumer lag and age of the newest event | Pause hourly updates and keep the last good model. |
| Client release breaks watch time | jump in watch time by app version | Exclude that version from training and alert the client team. |
| Tower and index versions differ | sudden drop in recall and long-view rate | Deploy as a pair and reject a mismatched version. |
| Score drift | predicted over observed rate per task | Refit the calibration layer and look for the cause. |
| Feed narrows | topic entropy per user falls over weeks | Raise the diversity weight and the exploration share. |
| Safety service is down | error rate on the final check | Fail closed to a list of videos that were already approved. |
| Coordinated fake engagement | bursts from linked accounts | Remove those events from counters and labels. |

I alert on product metrics by region and app version, because a global average hides a local failure.

**Follow-ups:**

1. **Offline and online evaluation:** Offline checks are recall@k, AUC, normalized entropy, NDCG and calibration on a time split. A user-level A/B test makes the decision.
2. **Metric design:** Retention sits at the top. Watch time, completion and shares are proxies. The task heads are the training objective, and sessions and complaints are guardrails.
3. **Cold start:** Content vectors place new videos, a bounded test audience measures them, and Thompson sampling spends the remaining budget. New users get a varied popular page that adapts within the session.
4. **Bias:** Random slot swaps give propensities for inverse weighting. Length buckets fix the watch-time label. Autoplay weakens the classic position effect, and I say so.
5. **Skew:** I log features at serving, recompute a sample offline, and block a push when the mismatch passes a limit.
6. **Feedback loop:** Exploration traffic, topic caps, separate training data per arm and a long-term holdout keep it visible and bounded.
7. **A/B test:** The test uses users as the unit, 1% per arm, two weeks or more, pre-registered segments, a sample ratio check and a long holdout for novelty.
8. **If offline AUC rises and the online result is flat:** I check skew first, then calibration, then whether the gain sits in videos that the re-ranker drops. The new model may also be better only on the old policy's data.
9. **If watch time rises and retention falls:** I do not launch. I look at negative feedback and topic narrowing, and then I change the value weights.

**What a strong answer shows at each level:**

The source gives no level for this question, so these bars are my guidance.

- **E4:** The candidate draws the four stages, picks sensible features and labels, trains a reasonable ranker, and names recall@k, AUC and an A/B test. The interviewer may lead the deep dives.
- **E5:** The candidate opens with the metric tree and drives the session. The answer sizes the funnel, designs labels that handle video length, explains calibration, computes a sample size, and gives a tested plan for cold start and skew.
- **E6:** The candidate also questions the objective itself. The answer covers interference between arms, long-term holdouts, creator health, learning from biased logs, and how several teams own the stages. It names what to build first and what to leave out.

**Common mistakes:** Candidates spend 20 minutes on model layers, treat unseen videos as negatives, optimize raw seconds, or say "run an A/B test" without a unit, an effect size or a duration.
