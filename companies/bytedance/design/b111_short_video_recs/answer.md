# b111 answer: Short-video recommendation system

**Core idea:** The feed is a funnel. Cheap methods look at many videos, and expensive models look at few. About 2,800 candidates become 2,000, then 300, then a page of 8. The features used at serving time are logged and reused for training, so the model learns from exactly what it saw.

**Plan for 60 minutes:** Spend 5 minutes on scope and the objective, and 5 on numbers. Spend 10 on the diagram and the path of one request. Spend 25 on ranking, fresh features and cold start. Use the last 15 for evaluation, failures and questions.

**Plan for 10 to 15 minutes:** Draw the funnel with counts and latencies in 4 minutes. Explain the fine ranker and its score in 4 minutes. Use the rest for time-correct features and the A/B scorecard.

**Order of topics:** State the objective before any model. A common weak answer starts with a neural network and never says what it predicts or how success is measured.

All capacity, hardware and model numbers below are planning assumptions. Say so in the interview, because a load test must confirm them.

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| What is the business goal? | We want long-term retention. Satisfied viewing time is the daily signal for it. |
| How large is the product? | It has 100 million daily users who view 120 videos each. |
| How large is the active catalog? | It holds 100 million videos, and 10 million new ones arrive per day. |
| What latency do we promise? | The server answers within 200 ms at p99. |
| How fresh must behavior be? | It must reach the online features within 5 seconds at p95. |
| Is there a click in this feed? | Videos play automatically, so a play of at least 2 seconds is the closest signal. |
| Who decides that a video is unsafe? | A moderation system decides, and we enforce its decision. |
| Are ads and live streams included? | They are out of scope. |

**Framing:** For user `u`, video `v` and context `c`, the model predicts several outcomes of showing `v` now. The system then picks an ordered page that maximizes total expected value under rules for safety, variety and exploration. The ranker scores single videos, and the reranker handles the page as a whole.

The design keeps five invariants:

1. A video that fails policy is never returned, even when a cache or a fallback serves the page.
2. A training row holds only values that the online system could have read at prediction time.
3. The user vector and the video index always come from the same model version.
4. A served video and a viewed video are two different facts, and only a view creates a training label.
5. Every stage has a cheaper fallback, so the user always gets a page.

**Scale:** The arithmetic below drives the choice of a funnel.

| Quantity | Arithmetic | Result |
|---|---|---|
| Views per day | 100 million users x 120 | 12 billion |
| Feed requests per day | 12 billion / 8 per page | 1.5 billion |
| Average request rate | 1.5 billion / 86,400 s | about 17,400/s |
| Peak request rate | 17,400/s x 3 | about 52,000/s, sized for 60,000/s |
| Events per day | 12 billion views x 4 events | 48 billion |
| Event volume per day | 48 billion x 200 B | 9.6 TB |
| Event rate | 48 billion / 86,400 s | about 556,000/s, and 1.67 million/s at peak |
| Coarse ranking load | 60,000/s x 2,000 videos | 120 million scores/s |
| Fine ranking load | 60,000/s x 300 videos | 18 million scores/s |
| Action history | 300 million users x 500 actions x 16 B | 2.4 TB per copy |
| Video vectors | 100 million x 128 B (128 dimensions, int8) | 12.8 GB |
| Vectors with graph links | 100 million x (128 B + 256 B) | 38.4 GB |
| Logged features for viewed videos | 12 billion x 2 KB | 24 TB per day before compression |

**Why two ranking stages are needed:** Assume one GPU scores 100,000 video candidates per second with the heavy model, and we run it at 60% load. Ranking 300 videos needs 18 million / 100,000 / 0.6 = 300 GPUs. Ranking all 2,000 needs 120 million / 100,000 / 0.6 = 2,000 GPUs. The coarse stage saves about 1,700 GPUs, and we must measure how much quality that saving costs.

**Vector search capacity:** Two sources use nearest-neighbor search, so the peak is 120,000 searches per second. The index is split into 4 shards of 25 million vectors, and each search visits all 4. If one node answers 4,000 shard searches per second at our recall target, we need 120,000 x 4 / 4,000 = 120 nodes. At 60% load that becomes 200 nodes. Traffic sets this number, because the data itself fits in the memory of one machine. The small fresh index adds some load that this estimate leaves out.

**Memory of seen videos:** A user views 3,600 videos in 30 days. Exact 8-byte IDs need 28.8 KB per user, or 8.64 TB for 300 million users. A Bloom filter cannot delete one entry, so we keep one filter per 10-day group and drop a whole group when it expires. A check may read 4 groups, which hold up to 4,800 videos. At 13 bits per video this needs 7.8 KB per user, or 2.34 TB. Each group is wrong about 0.2% of the time, so 4 groups together wrongly hide about 0.8% of unseen videos. That error is acceptable here, and a video never disappears from the filter before its group expires. These totals are upper bounds, because many monthly users do not watch every day.

**Latency budget:** The stages add up to 185 ms, which leaves 15 ms of the 200 ms target.

| Stage | Candidates in and out | Budget (ms) | Owner of duplicate removal |
|---|---|---|---|
| Gateway and request checks | none | 10 | Request ID stops repeated requests |
| User state and features | none | 20 | Event ID merges inline and streamed actions |
| Parallel retrieval | 0 to 2,800 | 40 | Each source removes its own duplicates |
| Merge and filters | 2,800 to about 2,000 | 10 | **The merger owns this step for the whole path** |
| Coarse ranking | 2,000 to 300 | 15 | It trusts the merger |
| Fetch of heavy features | 300 | 25 | none |
| Fine ranking | 300 | 45 | none |
| Rerank and final policy check | 300 to 8 | 10 | It removes near-copies of the same clip |
| Response and network inside the region | 8 | 10 | none |

Stage budgets are deadlines. The p99 values of the stages do not add up exactly to the p99 of the whole, so we also measure the end-to-end value.

**API:** The public surface is small.

```text
POST /v1/feed
  auth token -> user_id
  body: { request_id, session_id, count: 8,
          context: { app_version, language, network, local_time },
          recent_events: [ { event_id, video_id, type, watch_ms, event_time } ] }
  200:  { request_id, items: [ { video_id, impression_id, position, play_ref } ],
          degraded: false }

POST /v1/events                      (batched, at-least-once, deduplicated on event_id)
  body: { events: [ { event_id, impression_id, video_id, type,
                      watch_ms, duration_ms, event_time } ] }
  202:  { accepted: n }

POST /v1/preferences                 (not interested, mute creator, reset my feed)
```

- **Safe retries:** The server keeps the page for a `request_id` for 60 seconds. A repeated request gets the same page, so it does not create a second set of impressions.
- **Inline actions:** `recent_events` carries the newest swipes. The next page can therefore react even when the streaming path is late.
- **Join key:** `impression_id` connects the prediction, the logged features and every later label.
- **Private fields:** The response holds no scores. The server records the source and the model version in its own log.

Internal calls are `Retrieve(user_vector, filters, k)`, `CoarseRank(user, ids[])`, `FineRank(user, ids[])` and `Rerank(scored[], rules)`. Every call carries a deadline.

**Data model:** Each store fits one access pattern.

| Data | Key | Main fields | Store |
|---|---|---|---|
| Video metadata | `video_id` | creator, duration, language, topics, upload time, policy state, region rules | Replicated key-value store with a cache |
| Video vectors | `video_id`, `model_version` | content vector, behavior vector | Nearest-neighbor index in memory |
| Video counters | `video_id`, window | views, finishes, likes, reports for 5 minutes, 1 hour, 1 day | Online feature store, written by the stream |
| User profile | `user_id` | language, region, age group, long-term interests | Key-value store in the home region |
| Action history | `user_id` | last 500 actions with type, watch time and event time | Online feature store |
| Seen filter | `user_id`, 10-day group | Bloom filters that cover at least 30 days, plus videos served in the last 30 minutes | In-memory key-value store |
| Follow graph | `user_id` | followed creators, and recent uploads per creator | Key-value store |
| Prediction log | `impression_id` | feature snapshot, model version, scores, source, position, exploration probability | Event log, then columnar files |
| Labels | `impression_id`, label | value, event time, final flag | Columnar files |

A served video goes into the 30-minute set. It moves into the 30-day filter only when the client reports a view. This rule lets an unviewed video appear again later.

**Architecture:** The upper path answers requests, and the lower path learns from them.

```text
 phone --- /v1/feed ---> gateway ---> feed orchestrator (owns deadlines and fallbacks)
   |                                        |
   |                +-----------+-----------+-----------+-----------+-----------+
   |                v           v           v           v           v           |
   |            two-tower   item-to-item  content    followed    popular     explore
   |              1,000        600          400        300         300         200
   |                +-----------+-----------+-----------+-----------+-----------+
   |                                        v
   |                    merge, deduplicate, seen + policy filter   2,800 -> 2,000
   |                                        v
   |                    coarse ranker (two-tower + small features) 2,000 -> 300
   |                                        v
   |                    fine ranker (multi-task model on GPU)      300 scored
   |                                        v
   |                    reranker (rules, variety, exploration)     300 -> 8
   |                                        v
   |<------------- page of 8 ---------- final policy check ---> prediction log
   |                                                                  |
   +--- /v1/events ---> event log ---+---> stream job ---> online feature store
                                     |                       (read by the orchestrator)
                                     v
                          label join on impression_id <--- prediction log
                                     v
                          training data ---> trainer ---> offline gate ---> registry
                                                                              |
                          vector index builder <---- same model version ------+
                                                                              v
                                                             shadow -> canary -> A/B test

 upload ---> moderation ---> content encoder ---> small fresh index ---> explore source
```

**One request, step by step:**

1. The client has 3 unplayed videos left and asks for a page. It attaches its latest actions.
2. The orchestrator loads the user state and merges the inline actions with the stored ones by `event_id`.
3. Six sources run in parallel with a shared 40 ms deadline. The orchestrator continues with the sources that answered.
4. The merger removes duplicates, seen videos, blocked creators and videos that fail policy. It keeps the list of all sources that found each video.
5. The coarse ranker keeps 300 videos. The fine ranker predicts the outcomes for each of them.
6. The reranker builds the page, and a last policy check runs on the 8 results.
7. The server returns the page and logs the features, scores and versions that it really used.

**Deep dives:** The interviewer will choose two or three of these, so know each one well.

### 1. Retrieval

| Source | Quota | What it adds | How it works |
|---|---|---|---|
| Two-tower | 1,000 | Personal taste learned from behavior | User vector searches the video vectors |
| Item-to-item | 600 | Videos often watched after recent favorites | Lookup lists for the last 20 liked or finished videos |
| Content | 400 | Topic match, which also works with few views | Nearest neighbors in the content vector space |
| Followed creators | 300 | Explicit choice by the user | Recent uploads of followed creators |
| Popular | 300 | Safe fallback | Precomputed list per region and language |
| Exploration | 200 | New videos and new creators | Fresh index, selected by the exploration policy |

- **Quotas:** Set each quota by its marginal value. Remove one source at a time in an experiment and measure the lost viewing time and the lost unique candidates. A source that adds only duplicates gets a smaller quota.
- **Two-tower training:** The positive pairs are finished or liked videos. The negatives are other videos in the batch plus random videos from the catalog. In-batch negatives over-represent popular videos, so we subtract the log of the sampling probability from each score.
- **Hard negatives:** We add a small share of videos that were retrieved and ranked low. Too many hard negatives damage recall, because retrieval must separate the relevant from the whole catalog.
- **Merging scores:** Scores from different sources are not comparable, so the merger ignores them. It uses quotas, and it passes the source flags to the ranker as features.
- **Index freshness:** The two-tower model and its full index are released together every night. A small fresh index takes new videos within minutes and uses the same model version. A search reads both. The fine ranker has no index, so it can update every hour.

### 2. Coarse ranking

The coarse ranker is a two-tower model with a few cheap extra features. The user vector is computed once per request, and video vectors are read from memory. One score is then close to a dot product, so 2,000 videos fit in 15 ms.

The model learns to imitate the fine ranker (distillation), so both stages agree on what is good. It must also train on videos that it would normally reject. For this we sample 1% of requests, score a wider set with the fine ranker offline, and add those rows.

**Reserved places:** New videos have weak behavior signals, so this stage could reject all of them. We reserve 20 of the 300 places for the exploration source, and the reranker decides which of them to show.

**Metric:** We send all 2,000 candidates to the fine ranker offline. We then measure how many of its top 8 videos survive the cut to 300. A target such as 95% makes the cost trade visible.

### 3. Labels

| Head | Label | When it is final | Known problem |
|---|---|---|---|
| Play | watched at least 2 s | when the video is left | Rewards strong openings |
| Finish | watched at least 95% of the length | when the video is left | Favors short videos |
| Relative watch time | percentile of watch time among videos of similar length | when the video is left | Needs stable length groups |
| Like | like within 1 hour | 1 hour | Rare |
| Comment | comment within 1 hour | 1 hour | Angry comments also count |
| Follow | follow of the creator within 24 hours | 24 hours | Very rare |
| Share | share within 24 hours | 24 hours | Rare |
| Negative | not interested, report, or a skip in under 1 s | 24 hours | Skips are noisy |

- **Which rows count:** Only viewed videos become rows. A video that was served and never reached is unknown, and it is not a negative.
- **Late labels:** The streaming join waits 1 hour and then writes the row. A daily job corrects the follow, share and negative labels after 24 hours. Calling a late follow a negative forever would push the follow estimate too low.
- **Length bias:** Finish rate favors a 7-second clip over a 3-minute lesson. The relative watch time head corrects this, because it compares videos of similar length.

### 4. Features

- **User:** language, region, account age, long-term topic interests and activity level.
- **Behavior sequence:** the last 100 actions, with video vector, action type, watch ratio and age of the action.
- **Video:** content vector from frames, audio and text, topic, length, age and smoothed counters in several windows.
- **Creator:** smoothed past finish rate, upload rate and policy history.
- **Cross features:** user affinity to this topic and this creator, and time since the last video of the same topic.
- **Context:** local hour, network type, position in the session and the retrieval sources that found the video.

Position in the session affects behavior, because tired users skip more. The model receives position in training. Serving uses one fixed value for all candidates, so no candidate gains an advantage from its position.

### 5. The model and its baseline

**Baseline 0:** Rank by smoothed regional finish rate, with a limit per creator. This needs no personalization, and it also becomes the fallback.

**Baseline 1:** Use item-to-item retrieval and gradient-boosted trees that predict finish. This is quick to build, and every later model must beat it on the same time split.

**Main model:** It has three parts.

1. **Attention over history:** Each candidate attends to the user's last 100 actions. A cooking video therefore reads mostly the cooking part of the history.
2. **Shared experts with one gate per task:** This multi-task structure (MMoE) lets tasks share signal. Each task can choose its own mix, which reduces harm between finish and comment.
3. **One output head per label:** Each binary head uses cross-entropy. Rare heads get a larger loss weight so that their gradients are not lost.

**Calibration:** Each head must produce a real probability, because the score adds the heads together. We check calibration per head, per region and per video age group.

**From predictions to one score:** I choose a weighted sum of calibrated values, because each weight has a clear meaning.

```text
score = sum over heads of  weight[h] * p[h]

example weights:  finish 1, like 3, comment 5, follow 10, negative -20

video A: .60*1 + .020*3 + .002*5 + .001*10 - .010*20 = 0.48
video B: .45*1 + .050*3 + .008*5 + .006*10 - .002*20 = 0.66
```

Video A is more likely to be finished, and video B still wins. B earns more explicit approval and fewer negative reactions. The full system also adds the relative watch time, share and play heads.

**Where the weights come from:** The answer has three layers. Product leaders decide which outcomes matter and which ones are limits. Long experiments then tune the weights inside those limits. The training loss weights are a separate choice, because they only control how well each head learns. A team that lets the model learn the final weights needs a long-term target such as 7-day return, and that signal is slow and noisy.

### 6. Reranking

The reranker fills the 8 positions from top to bottom. At each step it takes the video with the best value of `score - lambda * similarity to videos already chosen`. This is maximal marginal relevance, a simple greedy method. Fixed rules apply on top:

- A page holds at most 2 videos from one creator, and they are never neighbors.
- A page holds at most 3 videos from one topic group, unless the user is clearly browsing that topic.
- Near-copies of one clip count as one video.
- Sensitive themes have a stricter limit per session.
- Exploration uses 5% of positions on average. This equals 0.4 positions per page, so about 40% of pages hold one exploration video.

The rules must also look at the end of the previous page. Otherwise the same creator can appear on both sides of a page boundary.

### 7. Cold start for videos and creators

**The budget comes first:** Giving 300 impressions to each of 10 million new videos costs 3 billion impressions. That is 25% of all traffic, which is too much. A 5% budget is 600 million impressions, so exposure needs stages.

| Stage | Videos | Impressions each | Total |
|---|---|---|---|
| Seed | 10 million | 30 | 300 million |
| Second look | best 10%, 1 million | 300 more | 300 million |
| Normal ranking | winners | no reserve | 0 |

- **Before any view:** The content encoder places the video near similar videos. The predicted finish rate starts from those neighbors and from the creator's history.
- **Updating the estimate:** Treat the first estimate as 20 imaginary views. A prior of 0.40 equals 8 finishes in 20. After 18 finishes in 30 real views, the estimate is (8 + 18) / (20 + 30) = 0.52. After 165 finishes in 330 views, it is (8 + 165) / (20 + 330) = 0.49.
- **How certain we are:** With a true rate of 0.40, the standard error is 0.089 after 30 views and 0.027 after 330 views. The seed stage can therefore remove clearly weak videos only. Rare signals such as likes are too noisy even after 330 views, so finish and skip decide the early stages.
- **Choice inside the budget:** Thompson sampling draws one value from each video's estimated range and picks the highest. Uncertain videos win sometimes, and weak ones fade out.
- **Relevant audience:** The seed goes to users whose taste matches the content vector. Random users would make a good niche video look bad.
- **New creators:** When the budget is short, we cut seeds for prolific creators first. The first 5 videos of a new creator keep their seed if they pass moderation. We measure how many creators return to upload again within 7 days.
- **Cost:** If exploration views are 30% less satisfying, the total loss is 5% x 30% = 1.5% of viewing time. We accept this loss for a healthy catalog, and we track it.

### 8. Cold start for users

1. **First page:** We use region, language, device type and local time. The page mixes popular, high-quality videos from about 8 different topic groups.
2. **Videos 1 to 30:** Each action has a large effect. A bandit over topic groups starts from the regional average and updates after every swipe. About 25% of positions explore, and this share falls toward 5%. This exploration learns about the user, so we count it apart from the budget for new videos.
3. **Videos 30 to 100:** The sequence model takes over, because it needs no trained user ID. It reads the actions directly.
4. **Later:** Long-term interest features and the user ID embedding become reliable.

The user can also choose interests at sign-up. This step stays optional, because extra screens lose users. A new account of a minor starts with the stricter video pool from the first page.

### 9. Fresh behavior: the path of one swipe

1. The user leaves video v12 after 1.2 seconds. The phone creates an event with an ID, an event time and the watch time.
2. The phone sends the event in a small batch within 1 second, and it also keeps the event for the next feed request.
3. The collector checks the event and writes it to the event log. The log is partitioned by `user_id`, so the actions of one user stay in order.
4. The stream job drops repeated event IDs. It updates the action history, the seen filter and the short-window counters. The checkpointed state and idempotent writes prevent double counting after a restart.
5. The online feature store shows the change within 5 seconds at p95.
6. The next feed request merges the store with its inline events by `event_id`. The new swipe therefore counts even if step 4 is late.
7. The user vector is recomputed on every request, so retrieval also moves away from dance videos.

**Limit of this design:** Videos already on the phone were chosen before the swipe. If the swipe happens just before a page request, 3 older videos still play first. If it happens just after a request, about 10 older videos can come first (2 left from the old page and 8 on the new one). After a strong negative action, the client can drop the unplayed videos and ask for a new page. A smaller page reacts faster, and it costs more requests.

Video counters have hot keys, because one viral video gets a huge number of events. We count in 64 sub-keys per hot video and add them every few seconds.

### 10. Time-correct training features

**Preferred method:** The server logs the feature values that the model read. The training job joins labels to this log by `impression_id`. No value is computed again, so training and serving cannot disagree about these features.

**New features need history:** A feature that did not exist last month has no log. We rebuild it from raw events with a join that respects time. The join must check two times:

```text
event_time   <= prediction_time      the action had happened
available_at <= prediction_time      the online store could already see it
```

**Worked case:** The ranker scores v20 at 10:00:00. The user liked v11 at 09:59:58, and the like reached the store at 10:00:07. A join on event time alone counts the like. The online model could not see it there, so the training row must leave it out. If the feed request carried the like inline, the model did see it, and the row must include it. The logged snapshot gets both situations right without extra rules.

**Why results look too good:** A feature such as "finish rate of v20 today" can include the very view we want to predict. Offline metrics rise, and production does not improve. Three checks catch this problem:

- Compare logged values with rebuilt values on a sample, and stop training when they differ by more than a set limit.
- Train on past days and test on a later day. A random split mixes the future into training.
- Investigate any single feature that produces a very large offline gain.

### 11. Offline evaluation

| Stage | Metric |
|---|---|
| Retrieval | Recall at the quota on later finished or liked videos, coverage of the catalog, share of new videos |
| Coarse ranking | Share of the fine ranker's top 8 that survives |
| Fine ranking | AUC computed inside each user and averaged, NDCG per session, log loss and calibration per head |
| Reranking | Topics per page, creators per page, repeated near-copies |
| All | Every metric split by new users, new videos, language, region and age group |

Logged data covers only what the old system showed. A new model that prefers other videos cannot be judged fairly on it. We therefore randomize a small slice of traffic among safe candidates and store the probability of each choice. This slice supports inverse propensity weighting, which gives more weight to choices that were unlikely. It has high variance, so an offline win only earns the right to an online test.

### 12. Online evaluation

Users are assigned to groups by a hash of `user_id`, and they stay in one group. A change runs in shadow mode first, then on 1% of users for safety, and then in a full test for at least two weeks. Two weeks cover weekly habits and part of the novelty effect.

| Metric | Role | Reason |
|---|---|---|
| Satisfied viewing time per user | Objective | It moves daily and excludes quick skips |
| Users who return on day 7 | Objective | It is closest to the long-term goal |
| Finish, like, follow and share rates | Diagnostic | They explain why the objective moved |
| Play rate of at least 2 s | Diagnostic | Used alone, it rewards bait |
| Not-interested and report rate | Guardrail | More viewing must not come from harmful content |
| Topics per user per week | Guardrail | It detects a narrowing feed |
| Views that go to small creators, and creator return rate | Guardrail | It protects future supply |
| Views of videos later removed | Guardrail | It measures safety directly |
| p99 latency, error rate and share of degraded pages | Guardrail | A better model must not slow the app |

**Sample size:** The usual formula is 16 x variance / effect squared per group. A day-7 return rate of 60% and a change of 0.1 points need 16 x 0.24 / 0.001^2 = 3.84 million users. Viewing time with a mean of 60 minutes, a deviation of 50 and a change of 0.3 minutes needs about 444,000 users. Retention needs the larger group, so it is often the reason that a test runs long.

**Creator effects:** A user split cannot measure a change that helps new videos, because both groups share the same videos. We split users and videos together. Each user group then sees only its own video group, so exposure in one side cannot help the other.

**Long view:** We keep 1% of users on an older stable system for several months. This holdback shows whether many small wins really add up.

### 13. Feedback loops and safety

**Feedback loops:** The model trains on videos that it chose itself. Popular videos gain more data and then more traffic. The exploration share, the source quotas and the random slice break this loop. We also watch how concentrated views become among the top 1% of videos.

**Narrow interests:** A user who pauses on one sad video can receive many more. Limits per theme, a slow decay of old interests and a "reset my feed" control reduce this risk. Pausing on a sensitive theme never counts as a positive signal.

**Policy checks in four places:**

1. Moderation runs before a video enters any index.
2. The merge step filters by policy state, region and age group.
3. A last check runs on the 8 results, and it reads a removal list that updates within 1 minute.
4. Videos get a stronger review before they pass set view levels, because reach multiplies harm.

**Manipulation:** Fake likes and scripted views can win early exposure. Events carry a trust score, and untrusted events never reach counters or training data.

**Trade-offs:** Each choice has a cost, so name it before the interviewer does.

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Two ranking stages | About 1,700 fewer GPUs in our estimate | The first cut can lose good videos | The survival metric falls below target |
| Weighted sum of heads | Weights are clear and quick to tune | It assumes a fixed value for each action | Long-term data can support a learned value |
| Page of 8 with prefetch | Smooth playback and fewer requests | Between 3 and about 10 queued videos ignore the newest swipe | Users show fast changes of interest |
| Logged features | Training matches serving | 24 TB per day before compression, and no history for new features | Storage cost forces sampling of easy rows |
| 5% exploration | Supply stays healthy and data is less biased | About 1.5% of viewing time | The value of new videos changes |
| Nightly full index plus fresh index | Simple and stable build | Two indexes to search | Behavior vectors must update hourly |
| Fine ranker training every hour from the stream | Follows trends quickly | A bad batch can spread fast | Quality checks reject too many versions |

**Clicks as the only target:** This choice is simple and fast to measure. It rewards shocking openings and misleading covers. Users then skip more, report more and return less, so clicks stay a diagnostic signal here.

**Failure modes and monitoring:** The user should always get a safe page, even when it is less personal.

| Failure | What the user sees | Response |
|---|---|---|
| One retrieval source is slow | Slightly less variety | Continue without it at the 40 ms deadline |
| The fine ranker is down or slow | Weaker order | Serve the coarse order and set `degraded` |
| The feature store is down | Less personal page | Use inline actions and cached profile values |
| All ranking fails | Regional popular list | Serve the precomputed list after the policy check |
| The stream is late | Slower reaction | Inline actions cover the gap, and an alert fires on lag |
| User tower and index versions differ | Random-looking results | Deploy both as one versioned pair and refuse a mismatch |
| A bad model is released | Viewing time falls | Canary limits trigger an automatic return to the last version |
| A feature becomes empty or shifts | Slow quality loss | Alert on null rate and distribution change per feature |
| A removed video is still cached | Unsafe content | Each server checks a local copy of the removal list. If the copy is too old, it serves only a small list that people reviewed in advance |
| A region is lost | Requests move to another region | Popular lists are ready there, and private data follows residency rules |

**System alerts:** Watch p50 and p99 per stage, timeout rate per source, degraded share, stream lag and age of the index.

**Model alerts:** Watch predicted against actual rate for each head every 10 minutes. A ratio far from 1 is the fastest sign of a broken feature. Also watch candidate counts after each stage, because a silent filter bug first appears there.

**Release gate:** A new version must beat the current one on the time split, stay calibrated in every main group, and pass a shadow test on latency. It then moves to a canary.

**Follow-ups:** These are short answers to the questions in `question.md`.

1. **How is cold start handled?** New videos start from content vectors and receive staged exposure inside a 5% budget. New users start with a varied page and a bandit that learns from every swipe. New creators keep their seed for the first 5 videos even when the budget is short.
2. **How do you prove that features are correct in time?** We log what the model read and join labels by `impression_id`. We also compare logged and rebuilt values on a daily sample.
3. **How does an action reach the next request?** It travels through the event log and the stream job within 5 seconds at p95. The next request also carries it inline.
4. **How do you evaluate online?** We test by user, with viewing time and day-7 return as objectives. Safety, variety, creators and latency are guardrails.
5. **How many candidates come from each source?** The quotas are 1,000, 600, 400, 300, 300 and 200, for a total of 2,800. The merger alone owns duplicate removal across sources.
6. **Why use two ranking stages?** The heavy model on all 2,000 candidates would need about 2,000 GPUs, and 300 candidates need about 300. We check the loss with the survival metric.
7. **Where do the weights come from?** Product leaders set the outcomes and limits, and experiments tune the values. The model learns the probabilities.
8. **Who pays for exploration?** All established users share the cost, at about 1.5% of viewing time in our estimate. New users get more exploration because it also serves them.
9. **Why can offline results mislead?** A join on event time can include actions that the online store had not received. Counters can also include the outcome itself.
10. **What is wrong with clicks alone?** The system learns to win the first 2 seconds, and long-term satisfaction falls.
11. **What does the whole funnel look like?** The counts are 2,800, 2,000, 300 and 8, inside 185 ms. The latency table above names the owner at each boundary, and deep dive 9 follows one swipe.
12. **How do you launch one new user and one new creator?**
    - The new user starts with 25% exploration. Success means that they finish more videos by video 30 and return the next day. The guardrails are the skip rate, the report rate and the age-appropriate pool.
    - The new creator gets 30 seed impressions per video from a matching audience, and 300 more when the video ranks in the best 10%. Success means a fair estimate and a second upload within 7 days. The guardrails are moderation and the total exploration budget.
13. **What is on the scorecard?** The online evaluation table lists the metrics and marks each one as an objective, a diagnostic or a guardrail.

**Answers to the two example cases:**

- **Case 1:** The merger removes v13, because the user has seen it. It keeps v20 once and credits both the co-watch and the content source. Ten candidates remain. The creator rule allows at most two of v30, v31 and v32, and they cannot be neighbors. Video v50 has 12 of its 30 seed views, so it competes for the exploration position. The skip of v12 lowers dance videos for this page through the action history. At 1.2 seconds it is a failed play, and it is too long to count as a negative label (under 1 second).
- **Case 2:** The feature must exclude the like of v11 if the model read only the online store. It must include the like if the request carried it inline.

**Common mistakes to avoid:**

- The candidate describes a model and gives no counts, latency or cost.
- The candidate promises 300 impressions to every new video and does not check the budget.
- The candidate treats videos that were never viewed as negatives.
- The candidate checks event time and forgets when the value became available.
- The candidate updates the user model and leaves the old video index in place.
- The candidate runs the policy filter once, early, and never again.

**What a strong answer shows at each level:** The reports carry no level tag, so use this map to choose your depth. The level names follow a rough map.

| Level | What the interviewer should hear |
|---|---|
| 1-1 and 1-2, new graduate | The candidate draws the four stages and explains why each exists. They name sensible labels and features, a simple baseline and one offline metric. |
| 2-1 and 2-2, mid-level | They add counts, latency per stage and fallbacks. They explain two-tower training, multi-task heads, calibration, and logged features. They design a basic A/B test. |
| 3-1 and 3-2, senior | They start from the long-term goal and defend the score. They compute the exploration budget and the GPU cost. They separate event time from availability, and they handle selection bias, version mismatch and creator effects without a prompt. |
| 4-1 and above | They decide what to build first and what to leave out. They connect the feed to creator supply, safety and long-term trust. They plan long holdbacks, team ownership of each stage and a release process that others can follow. |
