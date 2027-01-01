# g089 answer: a 50-minute ML system design walkthrough

The answer below designs the video feed recommender in full. A section near the end adapts the same skeleton to the leaf classifier, the grounded chatbot, short-video dedup and NLP clustering. The round runs about 60 minutes, and the reports advise planning for about 50 minutes of design. Suggested timing is 5 minutes to clarify, 5 for scale and API, 15 for the architecture and model, 15 for deep dives, and 10 for monitoring, follow-ups and the interviewer's questions.

## Clarify

**Clarify:** I would confirm the product goal first and then lock down the requirements.

**Problem framing:** The business goal is long-term user satisfaction, which we measure as 7-day retention. Retention is too slow and sparse to train on directly. So the ML task is to rank candidate items by the expected value of showing them to this user now. The value is a weighted sum of predicted probabilities: P(click), P(satisfied watch), expected watch time, P(like or share), and P(skip, dislike or "not interested") with a negative weight.

**Functional requirements:**

- The service returns 20 to 50 ranked items for a (user, surface, context) request.
- It reflects the user's last few actions within the same session.
- A new item can appear in feeds within 15 minutes of upload.
- It supports explanations ("because you watched X") and user controls such as "not interested".

**Non-functional requirements:**

- The p99 latency is 200 ms at the server, at about 350K peak QPS.
- Availability target is 99.95 percent, and the service degrades to a cached or popular feed before it fails.
- Model retraining runs daily, and some components update near-line every few minutes.

**Non-goals:** I will not design the video upload pipeline, the content moderation classifier, or the ads auction. I treat trust and safety removal as an upstream system and only apply a safety filter in re-ranking.

## Scale

**Scale:** These are back-of-envelope numbers, and each line shows the arithmetic.

- Requests: 500M DAU times 20 feed loads equals 10B requests per day. 10B divided by 86,400 seconds is about 116K QPS on average. A 3x peak factor gives about 350K QPS.
- Impressions: 10B requests times 20 visible items equals 200B impressions per day. At about 100 bytes per logged impression, that is 20 TB of raw logs per day.
- Item embeddings: 100M items times 256 dimensions times 4 bytes equals 102.4 GB in fp32. int8 cuts this to 25.6 GB. Product quantization to 32 bytes per item cuts it to 3.2 GB, which fits in RAM on every ANN replica.
- User embeddings: we compute the user tower online per request, so we do not store 500M user vectors in the serving path. A cache of 50M active-user vectors at 256 int8 bytes is about 12.8 GB.
- Ranking compute: the heavy ranker scores 500 candidates per request. 350K QPS times 500 equals 175M item scorings per second at peak. A ranker of about 10 MFLOPs per item needs about 1.75 PFLOP/s, which is a large but normal accelerator fleet. This number is why we add a light ranker in front.
- Training data: we sample 10 percent of negative impressions and keep all positives. That gives roughly 20B to 30B training rows per day for the ranker. Sampling alone would inflate the predicted probabilities, so I give each kept negative row a weight of 10 in the loss to undo that bias.

**Latency budget (200 ms p99):** feature fetch 20 ms, retrieval in parallel 30 ms, light ranker 20 ms, feature fetch for 500 candidates 20 ms, heavy ranker 60 ms, re-ranking 10 ms, and about 40 ms for network and slack.

## API

**API:**

```
POST /v1/feed
request:  { user_id, surface, device, locale, ts, session_id, page_token? }
response: { request_id, items: [ { item_id, score, reason_code } ], next_page_token }

POST /v1/events        (client logging, batched)
body: [ { request_id, item_id, position, event_type, watch_ms, ts } ]

POST /v1/feedback      (explicit user control)
body: { user_id, item_id, action: "not_interested" | "dislike" | "report" }
```

The `request_id` joins every impression to its features and model version. That join is how we build labels without training-serving skew.

## Data model

**Data model:**

- `impressions` (append-only log, partitioned by date): request_id, user_id, item_id, position, surface, model_version, feature_snapshot_ref, ts.
- `events` (append-only log): request_id, item_id, event_type, watch_ms, ts.
- `labels` (batch-joined table): impression key plus click, satisfied_watch, watch_ms, like, share, skip, dislike. It is written after a label window closes (see delayed feedback below).
- `items` (metadata store): item_id, creator_id, upload_ts, duration, language, topic ids, content embedding, safety status.
- `user_features` (feature store, online and offline copies): long-term topic affinities, recent watch history as item ids, counts over 1 hour, 1 day and 28 days.
- `item_features` (feature store): CTR and watch-time rates over several windows with smoothing, freshness, creator stats.
- `ann_index` (serving): item_id to quantized embedding, sharded by item id.

## Architecture

**Architecture:** The system is a four-stage funnel with offline, near-line and online paths.

```
            ONLINE REQUEST PATH (200 ms p99)
client -> API gateway -> Feed service
                           |
                           |-- fetch user + context features (online feature store)
                           |
                           |-- candidate generation (parallel, ~2,000 total)
                           |     two-tower ANN   (1,000)
                           |     co-watch / item-to-item from recent history (500)
                           |     fresh + trending by locale (300)
                           |     subscriptions / followed creators (200)
                           |
                           |-- light ranker (small DNN or GBDT) -> top 500
                           |-- fetch item + cross features (feature store)
                           |-- heavy ranker (multi-task DNN) -> scores
                           |-- re-ranker: safety filter, diversity, freshness,
                           |              creator caps, business rules -> top 50
                           v
                        response + impression log (request_id, features, model_version)

NEAR-LINE (minutes)                      OFFLINE (daily)
stream of events -> real-time counters   logs + labels -> training data (point-in-time join)
new uploads -> content encoder           train two-tower, light ranker, heavy ranker
            -> insert into ANN index      offline eval gate -> model registry
session events -> user state cache        rebuild full ANN index, push to serving
```

**Request path:** The feed service reads the user's features and recent session history. It fans out to four candidate sources in parallel and merges about 2,000 deduplicated candidates. A light ranker trims them to 500. The service fetches richer item and cross features and runs the heavy ranker. The re-ranker applies hard filters and list-level goals and returns the top 50. The service logs the impression with its feature snapshot and model version.

**Labels:** Click and satisfied watch come from the event log. Explicit dislikes and "not interested" clicks are strong negatives. Shown-but-ignored impressions are weak negatives, and we weight them lower for items shown far down the list because the user may never have seen them. A small human-rated set scores quality and safety and serves as a guardrail evaluation set.

**Features:**

- User features include long-term topic affinity vectors, the last 50 watched item ids, the device, the locale and the time of day.
- Item features include the content embedding (from video frames, audio, title and description), duration, age, smoothed engagement rates and creator statistics.
- Cross features include the user's past engagement with this creator and with this topic, and the similarity between the user embedding and the item embedding.
- Position is a training-time input for debiasing. It feeds only a small side tower, which is dropped at serving time (see deep dive 2).

**Model choice and baseline:**

- Baseline retrieval is a popularity list per locale plus item-to-item co-watch. Baseline ranking is logistic regression or a GBDT on hand-built counts and cross features. The GBDT is a strong, cheap baseline, and it tells us how much a neural model really adds.
- Retrieval moves to a two-tower model. The user tower encodes features and history, and the item tower encodes item features and the content embedding. The score is the dot product, so we can precompute item vectors and serve with ANN.
- The heavy ranker is a multi-task DNN with a shared bottom and one head per objective (a multi-gate mixture-of-experts if tasks conflict). It uses feature crosses (for example a DCN-style cross layer) and a sequence encoder over recent history.

**Offline metrics:** For retrieval I use recall@K against held-out next watches. For ranking I use AUC and log loss per head, NDCG@20 on the final list, and calibration (predicted against observed rates by bucket). I also slice every metric by new users, new items, locale and device.

**Online metrics:** The primary metric is 7-day retention in a long-running holdback. Short-term metrics are satisfied watch time per user, CTR, and session length. Guardrails are dislike and "not interested" rate, report rate, latency p99, diversity of topics and creators per session, and the share of impressions given to new creators.

## Deep dives

### Deep dive 1: Candidate generation and the two-tower model

**Options:** The options are (a) matrix factorization, (b) item-to-item co-watch, (c) a two-tower DNN with ANN, and (d) generative retrieval over item id tokens. Matrix factorization cannot use content or context features and cannot score new items. Co-watch is strong for "more like this" but fails for users with little history. Generative retrieval is promising but harder to update hourly.

**Choice:** I use the two-tower model as the main source, with co-watch, fresh and subscription sources beside it. Multiple sources protect recall and diversity.

**Training loss:** I train with in-batch sampled softmax and a log-Q correction, because popular items appear as in-batch negatives far more often than rare items. For user u, positive item i and batch items j:

```
s(u, j) = <f(u), g(j)> / tau
L = - log(  exp(s(u, i) - log Q(i))  /  sum_j exp(s(u, j) - log Q(j))  )
```

Here Q(j) is the estimated sampling probability of item j (its frequency in the training stream), and tau is a temperature. Without the correction the model learns to push down popular items too hard.

**Serving:** Item vectors are recomputed daily and inserted near-line for new uploads. The ANN index uses an IVF or graph index with product quantization. It is sharded by item id across replicas and returns the top 1,000 by dot product within about 10 ms per shard.

### Deep dive 2: The heavy ranker, its loss and its updates

**Loss:** Each head uses a loss that matches its label. Click and satisfied watch use binary cross-entropy. Watch time uses weighted logistic regression, where positive examples are weighted by watch time so the odds approximate expected watch time. The total loss is a weighted sum:

```
L_click = - [ y log p + (1 - y) log(1 - p) ]
L_watch = - [ w_i * y log q + (1 - y) log(1 - q) ],   w_i = watch seconds of impression i
L_total = a1 * L_click + a2 * L_watch + a3 * L_like + a4 * L_dislike + lambda * ||theta||^2
```

**Position bias:** Users click high positions more because they see them first. I add a shallow tower that takes position and device as input and adds its logit to the main logit during training. At serving time I drop that tower, so the main model learns relevance with less position bias.

**Optimizer:** I would use Adam (or AdamW) for dense layers, and Adagrad or a sparse Adam variant for the very large embedding tables. The Adam update for parameter theta with gradient g at step t is:

```
m_t     = b1 * m_{t-1} + (1 - b1) * g_t
v_t     = b2 * v_{t-1} + (1 - b2) * g_t^2
m_hat   = m_t / (1 - b1^t)
v_hat   = v_t / (1 - b2^t)
theta_t = theta_{t-1} - lr * m_hat / (sqrt(v_hat) + eps)
```

AdamW subtracts `lr * wd * theta` separately from the adaptive step, so weight decay does not scale with the gradient history.

**Combining heads:** The final ranking score is `sum_k w_k * p_k`, with a negative weight on dislike. We tune the weights w_k with online experiments against retention, because offline metrics cannot set them.

### Deep dive 3: Cold start, freshness and feedback loops

**New items (three strategies):**

1. Content embeddings: The item tower uses the content embedding, so a new video gets a usable vector at upload time. This works on day zero but misses quality signals.
2. Exploration with a contextual bandit: We reserve a small slot budget (for example 2 percent of impressions) for new items. A Thompson sampling or UCB policy picks among them using the content-based score as a prior. This collects real engagement quickly at a controlled cost.
3. Collaborative signals as they arrive: Once an item has a few hundred impressions, near-line counters and co-watch edges take over. Smoothed rates (a Beta prior shrinking toward the topic average) prevent a few lucky clicks from inflating a score.

**New users (three strategies):** We use context features (locale, device, time, referral source) with a popularity-by-segment baseline. We offer an optional onboarding topic picker. We let in-session behavior drive the user tower within the first few actions, and we explore more aggressively for this group.

**Combining them:** The content score is the prior, the bandit spends a fixed exploration budget, and collaborative signals replace the prior as data accumulates.

**Feedback loops:** The model only learns from what it showed, so it can narrow over time. I keep a small random exploration slice for unbiased data, use inverse propensity weighting when training on logged data, and track topic and creator diversity as guardrails.

**Delayed feedback:** Watch time and shares arrive minutes to hours later. I close a label window (for example 2 hours) before writing a row. For the near-line counters I accept early partial labels and correct them later.

## Trade-offs

**Trade-offs:**

- Funnel depth against latency: Four stages add hops, but they let a large model run on 500 items rather than 2,000. Each stage has its own budget and timeout.
- Freshness against stability: Near-line updates improve freshness but can carry noisy signals. I smooth counters and retrain the big models daily with a validation gate.
- Short-term engagement against long-term satisfaction: Pure CTR rewards clickbait. Satisfied watch, explicit negatives and retention holdbacks push the other way.
- Exploration against immediate quality: Exploration costs a little engagement today and buys better data and creator fairness later.
- Model size against cost: Distillation from the heavy ranker into the light ranker keeps the funnel consistent while cutting compute.
- Precomputation against personalization: Caching whole feeds is cheap but stale. I cache candidate sets per user for a few minutes and always re-rank online.

## Failure modes and monitoring

**Failure modes and monitoring:**

- Training-serving skew: The same feature can be computed differently offline and online. I log the served feature values and train on them, and I compare online and offline feature distributions daily.
- Stale features: A broken streaming job leaves counters frozen. Each feature carries a timestamp, and alerts fire on freshness lag. The model falls back to default values that it saw during training.
- Prediction drift: Score distributions and calibration shift after a product change or a holiday. I monitor the mean prediction, calibration by bucket and the input feature distributions, using PSI or KL divergence against a reference window.
- Bad model push: Every model passes an offline gate, then a shadow run, then a canary at 1 percent, and automatic rollback triggers on guardrail breaches.
- Dependency failure: If the ANN service or the heavy ranker times out, the service serves the light ranker's order. If more fails, it serves a cached feed or a locale popularity list.
- Data quality: Schema checks, null rates, duplicate event rates and bot traffic filters run before data enters training.
- Fairness and safety: I track exposure for new and small creators, quality metrics sliced by locale and language, and policy-violation rates in served feeds. Items that a human appeal restores get their safety scores recalibrated, and the appeal outcomes feed the safety label set.
- System health: QPS, p50 and p99 latency per stage, error and timeout rates, cache hit rate and accelerator utilization.

## Follow-ups

**Traffic, SLO and freshness:** I would state 350K peak QPS, a 200 ms p99 server budget split by stage, and 15-minute item freshness. I would also say which parts are near-line (counters, new item vectors) and which are daily (model weights, full index rebuild).

**Data, labels and cold start:** Labels come from logged impressions joined to events by request_id, with a closed label window for delayed signals. Hard negatives are explicit dislikes, and weak negatives are ignored impressions. Cold start uses the three-part plan in deep dive 3.

**Pipeline:** The feature store has an offline copy for point-in-time training joins and an online copy for serving, both fed from the same feature definitions. Offline training is daily. Near-line jobs update counters, session state and new item embeddings within minutes.

**Baseline then neural:** I start with popularity plus co-watch for retrieval and a GBDT ranker. I move to a two-tower model and a multi-task DNN only if the offline gain holds up in an A/B test. The GBDT stays as a fallback and a sanity check.

**Scaling:** I shard the ANN index by item id and the feature store by key. Embeddings shrink with int8 or product quantization (102.4 GB to 3.2 GB in the estimate above). Very large id embedding tables use hashing with collision handling, or a lower dimension for rare ids. LSH is a simpler ANN option, but graph or IVF-PQ indexes give better recall at the same latency.

**Online evaluation:** I run A/B tests with user-level randomization and enough power for the retention metric. A long-term holdback (for example 1 percent of users on last quarter's model) measures cumulative effects. Counterfactual evaluation with inverse propensity scoring on the exploration slice screens candidate models before an A/B test.

**Cold start options:** I give content embeddings, contextual bandits and collaborative signals, and I say when each wins. Content wins on day zero, bandits win while data is thin, and collaborative signals win once an item has history.

**Failure modes:** Stale features, skew, drift and appeal-driven recalibration are covered in the monitoring section. The key habit is to log served features and model versions so every incident can be replayed.

**Latency against accuracy:** I cache user embeddings and candidate sets for a few minutes. I distill the heavy ranker into the light ranker. I move expensive work, such as long-history encoding, to near-line jobs that write a compact user state. I keep only cheap cross features in the online path.

**Watch-next loss and optimizer:** Deep dive 1 gives the sampled softmax with log-Q correction for retrieval. Deep dive 2 gives the multi-task cross-entropy and weighted logistic loss for ranking, and the Adam update rule. The interviewer is checking that you can justify each term.

### Adapting the skeleton to the other variants

**Leaf classifier:** I would run a vision encoder (a ViT or a CNN fine-tuned with a metric-learning loss) on the device or the server and produce an embedding. ANN retrieval over reference embeddings for all K species returns the top 50 candidate species. A re-ranker uses the photo plus location, season and image quality to pick the final top 5 with calibrated confidence. Retrieval wins over a K-way softmax because new species only need new reference images and no head retraining. It also handles a long tail with few examples, and it scales to large K. I would add an "unknown or not a leaf" option using a distance threshold, and I would collect user confirmations as new labels.

**Grounded chatbot:** A router classifies each question. Questions about numbers and records go to a text-to-SQL path over approved views with row-level permissions. Questions about policies or prose go to hybrid retrieval (BM25 plus dense vectors) with a cross-encoder re-ranker. The generator must cite retrieved passages, and a check rejects answers whose claims do not match a cited passage. The fallback policy is to say it does not know, show the top documents, or hand off to a human. For cost and latency at 100,000 users, I would cache answers to repeated questions, use a small model for routing and a larger one only for synthesis, and cap the number of agent steps.

**Short-video dedup:** I would compute a perceptual fingerprint and a learned video embedding per upload. A first pass uses exact hashes for byte-level copies. A second pass uses ANN over embeddings with a similarity threshold, and a third verifies candidates with frame-level alignment. Larger embeddings raise recall but cost memory and latency, so I would pick the smallest dimension that meets a recall target on a labeled pair set. Hot keys, such as a viral clip with thousands of copies, get a cluster representative so each new copy compares against one centroid.

**NLP clustering and category expansion:** I would embed text with a sentence encoder and cluster with HDBSCAN or k-means at scale. Human labelers name and audit clusters, which creates a seed label set. A classifier trained on those labels assigns new items to categories. New categories come from clusters of items the classifier assigns with low confidence, which an analyst reviews and promotes. Evaluation uses cluster purity against labels, classifier precision and recall per category, and the downstream effect on recommendation metrics. Serving runs the encoder and classifier in batch for the catalog and online for new items.

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:**

- It frames the problem as a measurable ML objective tied to a business goal, and it separates the training proxy from the north-star metric.
- It draws the funnel (retrieval, light ranker, heavy ranker, re-ranker) with numbers for candidates per stage and a latency budget per stage.
- It starts from a cheap baseline and states what evidence would justify the bigger model.
- It writes the actual loss functions and the optimizer update when asked, and it explains each term.
- It gives at least three cold-start strategies and says when each one wins.
- It covers the unhappy path with skew, staleness, drift, rollback and fallback, plus fairness and safety slices.
- An L5 answer also drives the conversation, picks the deep dives itself, and quantifies trade-offs instead of listing them.
