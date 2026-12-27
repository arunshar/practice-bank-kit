# i046 answer: User model for histories of up to 160,000 events

The design never feeds 160,000 events to an online model. Background jobs turn the history into a fixed bundle of 400 tokens. The bundle holds 256 recent events, 64 session vectors, 64 long-term interest vectors and 16 negative interest vectors. A small encoder reads those tokens once per request, and each candidate ad then attends over them. The work per request is therefore the same for a new user and for the heaviest user.

All traffic figures come from the assumptions in `question.md`. A figure marked "assumed" needs a load test before anyone relies on it.

**Plan for 45 minutes:** Spend 4 minutes on scope, 5 on scale, 7 on the drawing, 12 on history compression and the encoder, 7 on training and evaluation, 5 on serving and 5 on failures. The interviewer cares most about the 12-minute block.

**Clarify:**

1. **What uses the output?** The default is ads retrieval and ads ranking on the home feed.
2. **How long is a typical history?** The maximum is 160,000. The median and the 99th percentile decide who benefits.
3. **What fills the history?** The default is 90% impressions with no action. This matters because impressions and actions deserve different treatment.
4. **What are the limits on latency and freshness?** The default is 30 ms at p95 for the user model and 5 seconds for a new action.
5. **What does the business want?** The default is more advertiser value at the same or better user experience. Hides and retention are guardrails.
6. **Which data may ads use?** The default excludes sensitive topics and respects the user's choices about personalization.

**ML framing:** There are two linked tasks.

- **Retrieval:** Given user u and context c at time t, place the ads that u will act on near one of the user's vectors.
- **Ranking:** Given u, c and ad a, predict P(click) and P(conversion | click), plus P(save) and P(hide). The auction needs calibrated probabilities, because expected value multiplies them by a bid.

The hypothesis to test is narrow. Old events carry information about today's action that recent events do not carry. If the data rejects it, we ship the short model.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests | 200M x 10 / 86,400 s | about 23,100 per second |
| Peak requests | 23,100 x 3 | about 69,400 per second |
| Events per day | 200M x 80 | 16B, or about 185,000 per second |
| Events in two years | 16B x 730 | 11.7 trillion |
| Mean history | 11.7T / 500M profiles | about 23,400 events |
| Raw log | 11.7T x 32 bytes | about 374 TB before compression and copies |
| Heaviest user | 160,000 x 32 bytes | 5.12 MB of raw events |

**Why the direct approach fails:** I compare a model with 2 layers and width 128. Attention costs about 4 x n^2 x d operations per layer.

| Input | Attention cost per request | Note |
|---|---|---|
| 160,000 events | 4 x (160,000)^2 x 128 x 2 = 26.2 TFLOP | One score matrix has 25.6B entries. It takes 51 GB at 2 bytes each if it is stored. |
| 400 tokens | 4 x 400^2 x 128 x 2 = 0.16 GFLOP | This is 160,000 times less, because (160,000 / 400)^2 = 160,000. |

**The data read is a second limit:** Even a free encoder would have to read the events. Reading the mean raw history on every request moves 23,360 x 32 bytes x 69,400 = 52 GB per second. It also needs about 1.6 billion Pin embedding lookups per second. Linear attention fixes the arithmetic and leaves this read in place.

**Size of the bundle:**

| Part | Arithmetic | Bytes |
|---|---|---|
| Short term | 256 events x (32 + 64) | 24,576 |
| Mid term | 64 sessions x (64 + 16) | 5,120 |
| Long term | 64 interests x (64 + 32) | 6,144 |
| Negative interests | 16 x 96 | 1,536 |
| Total | | 37,376, or about 37 KB |

- **Online store:** 500M x 37,376 bytes is about 18.7 TB, and three copies take about 56 TB. This is an upper bound, because most users do not fill every slot.
- **Read traffic at peak:** 69,400 x 37,376 bytes is about 2.6 GB per second. This is 20 times less than the raw read.
- **Encoder load:** The full cost of 2 layers over 400 tokens is about 0.48 GFLOP. At peak that is about 33 TFLOP per second for the fleet.
- **Candidate load:** Each ad attends over 400 tokens, which costs 4 x 400 x 128 = 0.2 MFLOP. For 500 ads and peak traffic, this adds about 7 TFLOP per second.

**Main conclusion:** Data movement costs more than arithmetic here. The design should move the long history rarely, and only in background jobs.

**API:**

```
POST /v1/user-representation
request:  user_id (from auth), surface, context{query, device, time, region},
          purpose (ads_retrieval | ads_ranking | organic), model_version
response: retrieval_vectors[{vector, weight, source}],   up to 8
          tokens_ref, bundle_version, short_term_age_ms, long_term_age_s,
          degraded (bool)

POST /v1/events
request:  events[{event_id, pin_id, type, surface, client_ts, dwell_ms, query_id}]
response: accepted count

DELETE /v1/users/{id}/history?range=...&topic=...
response: job_id
```

- The `purpose` field lets the server drop data that ads may not use.
- The two age fields let the caller see stale memory, and they also become model features.
- The `event_id` makes retries safe, because the pipeline removes duplicates.

**Data model:**

One raw event takes 32 bytes: pin_id (8), time (4), type (1), surface (1), dwell (2), query or topic id (4), Pin cluster id (4), flags (2), advertiser or category id (4) and spare space (2).

| Store | Key | Content | Notes |
|---|---|---|---|
| Event log | user_id, day | raw events | It is the source of truth in columnar files. It keeps two years. |
| Action log | user_id, cluster_id, time | the 10% of rows with an action | A 160,000-event user has 16,000 rows, or about 1.5 MB with vectors. |
| Exposure counts | user_id, cluster_id, month | impressions, clicks, saves, hides | Raw impressions older than 90 days live on only in these counts and in the cold log. |
| Short-term list | user_id | last 256 useful events with vectors | It sits in memory and is written by the stream. |
| Interest memory | user_id, slot | medoid Pin id, vector, action counts, first and last time, two decayed weights | It holds 64 positive and 16 negative slots. |
| Pin embedding | pin_id, encoder_version | 64 int8 values | It comes from the Pin tower. |
| Training snapshot | request_id | the exact bundle that was served | It is stored once per request, never once per ad. |

A medoid is the real Pin closest to the center of its cluster. Storing its id has two benefits. We can look up the same Pin under a new encoder version, and a person can see what an interest means.

**Architecture:**

```
WRITE PATH
 app events -> collector -> durable stream -> dedupe by event_id
                               |                    |
                               v                    v
                          event log          stream job (seconds)
                          (2 years)            - short-term list
                               |               - instant hide rule
                               |               - close a session (minutes)
                               v                    |
                       batch jobs                   v
                        - daily merge of new -> USER BUNDLE STORE (37 KB)
                          actions into slots    short | mid | long | negative
                        - monthly full rebuild      |
                                                    |
READ PATH                                           v
 ad request ----------------------------> read bundle + context
                                                    |
                                                    v
                                      user encoder, once per request
                                      400 tokens, 2 layers
                                         |                    |
                            up to 8 interest vectors     400 encoded tokens
                                         |                    |
                                         v                    v
                                  ANN index of ads       ranking model
                                  merge, dedupe    ->    candidate attends to
                                  early ranker (500)     tokens, then heads for
                                                         click, conversion,
                                                         save, hide
                                                              |
                                                              v
                                              calibration -> auction -> page
                                                              |
                                      served bundle + features logged once
                                                              |
                                                              v
                                 label join -> training -> offline gate -> A/B
```

**Latency for the user model at p95:**

| Step | Budget |
|---|---|
| Read the bundle and the newest events in parallel | 10 ms |
| Apply hides and privacy filters | 2 ms |
| Run the encoder with small batches | 12 ms |
| Network and spare time | 6 ms |
| Total | 30 ms |

**What the source suggests:** Its notes use a window of 50 to 500 high-value recent events for the short term. They rank a save or conversion above a click, and a click above an impression. They refresh the long-term vectors daily or hourly. The choices below stay inside these ranges.

**Deep dives:**

**1. How the history is cut and compressed:**

Impressions and actions follow different paths, because 90% of the log is weak evidence.

1. **Clean:** Remove duplicate event ids, bot traffic and accidental clicks with very short dwell. Merge repeated actions on the same Pin into one row with a count.
2. **Reduce impressions:** Keep the last 64 impressions as tokens. Turn older ones into counts per cluster and month. The save rate of a cluster needs these counts as its denominator.
3. **Keep all actions:** The 16,000 action rows of the heaviest user stay available to background jobs.
4. **Group by meaning:** Each Pin already has a cluster id from a shared codebook. Merge a user's close clusters until at most 64 remain.
5. **Summarize:** For each interest, keep the medoid, counts by action type, first and last action time, and two decayed weights.

The four parts of the bundle then look like this:

| Part | Covers | Content | Freshness |
|---|---|---|---|
| Short term | last 256 useful events | 192 actions and 64 impressions, in order | seconds |
| Mid term | the last 30 days | one vector per session, up to 64 | minutes after a session ends |
| Long term | two years | 64 interests | daily |
| Negative | two years | 16 disliked interests from hides and reports | instant for the rule, daily for the vector |

A plain sample is the simple alternative. Uniform sampling keeps mostly impressions, and it drops small but stable interests by chance. Sampling by cluster is better, and it is a good baseline.

**2. How long-term interests survive:**

One decay rate cannot serve two horizons. The example in `question.md` shows it. Forty old saves about woodworking weigh 0.04 with a 30-day half-life and 100 with a 365-day half-life.

Each interest therefore keeps two weights, and the 64 slots have quotas:

- 32 slots go to the highest weight with a 365-day half-life.
- 16 slots go to the highest weight with a 30-day half-life.
- 16 slots go to interests that return at the same time each year, or that show strong commercial intent.

The update is cheap and needs no old events:

```
weight_new = weight_old * 2 ** (-(t_now - t_last) / half_life) + action_weight
```

Each weight is only correct at its own `t_last`. Decay all weights to the same current time before you compare slots or evict one. Without this step, an interest that was last touched long ago looks too strong.

A burst of cake Pins can fill the 16 recent slots, but it cannot push woodworking out of the first group. Duplicates across groups are removed, and the free slot goes to the next candidate.

**3. Event types, time gaps and action strength:**

The token of one event is the sum of several learned parts:

```
token = W * pin_vector + E_action[type] + E_dwell[bucket]
        + E_surface[surface] + E_age[log bucket of now - t]
        + E_gap[log bucket of t - t_previous]
```

- **Type:** Each action has its own embedding, so the model learns the strength of a save against a click.
- **Start values:** Compression needs weights before any model exists. Start with impression 0, click 1, save 5 and conversion 10. Then refit them from how well each action predicts a future action.
- **Age and gap:** Both use log-spaced buckets, because the difference between 1 minute and 1 hour matters more than the difference between 400 and 401 days. A gap of more than 30 minutes starts a new session.
- **Search:** The query text uses a text encoder that maps into the Pin space, so a search is a token like the others.
- **Hide:** A hide never adds positive weight. It feeds the negative slots and an instant filter.
- **Rate as well as count:** The system chose the impressions, so a raw count of clicks partly measures exposure. Each slot also stores a smoothed rate, (saves + a) / (impressions + b).

**4. The encoder and the fusion:**

- **User side:** The 400 tokens carry a segment embedding for their part. Two Transformer layers with width 128 mix them. The encoder does not see the candidate, so it runs once per request.
- **Retrieval output:** Eight learned queries attend over the tokens and produce up to 8 vectors. A gate that sees the surface, the search text and the time sets the weight of each vector.
- **Ranking output:** The candidate ad is the query in a cross-attention layer over the 400 encoded tokens. A recipe ad can then find the cooking slot even when the current session is about shoes.
- **Pin and ad tower:** It joins image and text vectors, a hashed id embedding, category, advertiser features and age. The content part supports new ads (i045).
- **Final ranker:** The attended vector joins context, ad features and crossing features. Shared layers feed separate heads for click, conversion, save and hide.

A gated sum of a short vector and a long vector is the simplest fusion. It mixes the interests before the candidate is known, so I use it only for the baseline.

**Models in order of effort:**

| Step | Model | Purpose |
|---|---|---|
| B0 | mean of the last 100 action vectors, plus popular ads | It is a floor and a fallback. |
| B1 | Transformer over the last 100 events | It is the fair short-history baseline. |
| M1 | B1 plus 64 interest slots | It is the first release and the direct test of long history. |
| M2 | M1 plus sessions, negative slots and candidate attention | It is the full design above. |
| M3 | learned memory, or a search over raw actions | We build it only if M2 leaves a measured gap. |

**5. Training data, labels and cost:**

- **Labels for ranking:** A click has a short window. A conversion counts within an assumed 7 days after the click, and it often arrives late. Train the conversion head on closed windows, or correct for delay with a model of the waiting time.
- **Labels for retrieval:** Positives are clicks, saves, long views and conversions. Predict actions over the next 28 days as well as the next action. The longer target rewards stable interests.
- **Loss for retrieval:** Use sampled softmax with in-batch negatives and random negatives from the catalog. Subtract log Q from each score, where Q is the chance of sampling that item. This stops the loss from punishing popular Pins too much.
- **Loss for ranking:** Use a weighted sum of binary cross-entropy losses. Correct the scores after any downsampling of negatives.
- **No leakage:** An example at time t may use only events that the server had at time t. The safest source is the bundle logged at serving. For old data, rebuild the bundle from the log as of time t.
- **Random length:** Cut the history at a random point in some examples, and drop whole segments in others. One model then works for 20 events, for 160,000 events and for a missing segment.
- **Balance:** Cap the number of examples per user per day. Without a cap, heavy users dominate the loss.
- **Splits:** Train on past days, validate on the next day and test on the week after.

The traffic assumption gives 2 billion requests per day. Assume that training samples 10% of them, or 200 million, and that each has 5 ad impressions. That makes 1 billion training examples per day.

| Layout | Arithmetic | Data per day |
|---|---|---|
| Raw mean history per request | 200M x 23,360 x 32 bytes | 150 TB |
| Bundle repeated for each ad | 1B x 37,376 bytes | 37 TB |
| Bundle stored once per request | 200M x 37,376 bytes | 7.5 TB |

Grouping also saves computation, because the user encoder runs once for the 5 ads of a request.

**6. Updating the memory:**

- **Daily merge:** Assign each new action to the nearest slot. Create a new slot when the similarity is below a threshold, and evict by quota.
- **Safe repeats:** Each slot set stores the last log position that it includes. A repeated job skips events before that position, so no event counts twice.
- **Monthly rebuild:** Small merge errors add up, and old centers drift. A rebuild over 1.17 trillion action rows with 10 rounds of clustering needs about 1.17T x 64 x 128 x 10 = 9.6 x 10^16 operations. At an assumed 50 GFLOP per second per core, that is about 530 core-hours. Reading and sorting the rows will cost more than this arithmetic.

**7. Learned memory, or a search over the raw history:**

Two upgrades address the information that clusters lose.

- **Learned memory:** Let 64 learned queries attend over the full history in a background job. For 160,000 events this costs 4 x 160,000 x 64 x 128 = 5.2 GFLOP, which is easy. Reading the mean history of every active user each day moves about 150 TB, which is the real cost. The memory is also hard to explain and hard to correct after a deletion.
- **Candidate search:** The ad's cluster id selects the matching rows of the action log, and the model attends to the best 64. It recovers exact old events. It adds up to 1.5 MB of reads per request for the heaviest user, so I would cache the index near the ranker and limit it to the last ranking stage.

I would test candidate search first on heavy users, because its gain is easy to measure against M2.

**8. Proof that the long history helps:**

Compare lengths of 100, 1,000, 10,000 and 160,000 after compression. The 10,000 arm uses a slow model offline, and it can also act as a teacher for the small model.

A longer input alone proves little. These controls separate the causes:

| Control | Question it answers |
|---|---|
| Same 400 tokens, filled with the 400 most recent events | Does the gain come from old events or from more tokens? |
| Same model with the long part taken from a random other user | Does the gain come from this user's history or from more parameters? |
| Long part masked at test time | How much does the trained model rely on it? |
| Users grouped by history length | Do heavy users gain, and do light users stay level? |
| Targets whose cluster did not appear in the last 30 days | Does the model recover a dormant interest? |

The last test matters most, because an average over all targets is mostly about recent interests.

**Offline metrics:** Use Recall@K and NDCG@K for retrieval. Use AUC within a user, log loss and calibration error for ranking. Add topic diversity and coverage of rare Pins. Report every metric by history length.

**Online metrics:** The primary metric is advertiser value per user, which rests on conversions. The secondary metrics are click rate, save rate and conversion rate. Guardrails are hides, session depth, retention, latency and cost.

**Size of the test:** The rule n = 16 x CV^2 / lift^2 gives the users per arm for 80% power. CV is the standard deviation divided by the mean, and I assume 5.

- With 20 million users per arm, the test can find a lift of about 0.45%.
- Assume that heavy users are 1% of the arm, or 200,000 people. The test can then find only a lift of about 4.5% among them.
- The heavy segment therefore needs a longer test, a larger share of traffic or a variance reduction method such as CUPED. Name this segment before the test starts.

A long holdout group should stay on the short model for some months. Effects on retention and on repeated interests take time.

**9. Integration into retrieval and ranking:**

- **Retrieval:** Send up to 8 vectors to the ANN index. This gives 69,400 x 8 = 556,000 index queries per second at peak. Give each vector a share of the 1,000 results through the gate, and give every active interest a small minimum. If capacity is short, send 3 vectors chosen by weight.
- **One space:** The user vectors and the ad index must use the same encoder version. The caller sends the version, and the index refuses a mismatch.
- **Early ranking:** Use the largest dot product between the ad and the 8 vectors.
- **Final ranking:** Use the cross-attention described above. A cheaper step is to add only similarity features from the short, mid and long parts.
- **Auction:** Recalibrate after each new model by segment and surface. A new user model changes the scores, and wrong probabilities mean wrong prices.

**10. Feedback loops and safety:**

- **Loop:** The system shows woodworking, the user clicks woodworking, and the slot grows. Use rates per impression, keep about 1% of traffic for exploration with logged probabilities, and cap one interest per page.
- **Sensitive topics:** Never create an ads interest for health, religion, sexuality or money trouble. The filter runs when slots are built and again when they are read.
- **Painful old interests:** A wedding or a pregnancy can end badly. Let the user see and remove interests, and let life-event slots expire sooner.
- **Minors:** Apply the product's rules for young users before any ads use of the history.

**Trade-offs:**

| Choice | Selected | Cost of the choice | When I would change it |
|---|---|---|---|
| Long history | 64 clustered interests | Order and detail inside a cluster are lost | Search over raw actions, if dormant targets still fail |
| Memory type | clusters with medoids | It is less accurate than an end-to-end memory may be | Learned memory, if M2 stops improving |
| Number of vectors | up to 8 for retrieval | 8 times the index queries | 3 vectors, if the recall loss is small |
| Encoder | one run per request, then candidate attention | The deep layers do not see the candidate | Candidate inside the encoder for the last 50 ads |
| Update of long part | daily | A new hobby waits for a slot, and the short part covers it until then | Stream merge, if tests show a loss from delay |
| Old impressions | counts only | We cannot replay each one online | More detail, if skipped Pins prove useful |
| Precision | int8 vectors | A small loss of similarity accuracy | 16-bit values for the short part only |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The stream is late | The model misses this session | Alert on the age of the short part. The client can also send its newest events with the request. |
| The daily merge fails | Long-term interests go stale | Serve the last good version. The age feature tells the model. Page the owner after 48 hours. |
| The bundle read times out | No history for this request | Use the popular and context vector (B0) and set `degraded`. |
| A new Pin encoder ships | Old vectors live in another space | Rebuild both sides from Pin ids, run both versions side by side, and switch them together. |
| A user deletes history | The slot still reflects deleted events | A mean cannot be undone safely, so rebuild that user's slots from the remaining log. Block the old bundle until then. |
| Training and serving disagree | Good offline results and poor online results | Train on logged bundles, and compare a sample with a rebuild each day. |
| One slot absorbs everything | Results lose variety | Watch the share of the largest slot and the number of active slots. |
| Calibration moves after release | Wrong auction prices | Watch predicted over observed rate by segment, and roll back on a set limit. |
| Bots create huge histories | Wasted compute and false interests | Cap events per day and drop flagged accounts before clustering. |

**Dashboards:** Track p50, p95 and p99 latency, age of each part, share of empty slots, ANN recall against exact search, input drift, and online metrics by history length. Release in the order shadow, 1% canary, A/B test and holdout.

**Follow-ups:**

1. **Why not linear attention over everything?** It removes the quadratic term. It still reads megabytes for each heavy user and looks up every Pin vector. Most of those tokens are impressions with no action. I would use it offline, as a teacher or as the 10,000-event arm.
2. **How do you prove that old events help?** Use the equal-token control and the random-user control from deep dive 8. Then check the targets with a dormant interest.
3. **What happens after a hide?** A rule removes the Pin and reduces its cluster on the next request. The daily job then updates the negative slots. One hide lowers a topic, and repeated hides remove it.
4. **What happens after a partial deletion?** Remove the rows from the log, then rebuild the user's bundle. Training snapshots follow the same deletion list, and later model versions train without them.
5. **What happens with a new Pin encoder?** The medoid ids allow a fast re-embedding of slots. The monthly rebuild then recomputes the clusters in the new space.
6. **How does one model serve 20 and 160,000 events?** Empty slots are masked, and training cuts histories at random. The gate moves weight to context and content for new users. I report results by length so that a loss for light users is visible.
7. **When does the candidate search raw history?** I use it in the last ranking stage for heavy users, when M2 still misses dormant interests. It costs up to 1.5 MB of reads per heavy request.
8. **How do you learn the memory?** Replace clustering with learned queries over the action log. Train them on actions over the next 28 days, and keep the clusters for explanations and for user controls.
9. **How does the system bias the history?** Users can act only on what they saw. Store impressions as denominators, log the display probability, keep exploration traffic, and prefer searches as evidence because the user started them.
10. **How do you halve the cost?** Send fewer retrieval vectors first, then cut the short part from 256 to 128 events, which removes 12 KB of the 37 KB bundle. Next, cache the encoder output within a session until a new action arrives. I would measure each cut against the dormant-interest test.

**What a strong answer shows at each level:**

- **E4 (the reported level):** You reject full attention with arithmetic. You split short and long interests, keep a fixed online budget, and explain one compression method in detail. You name a baseline, time-based splits and a comparison by history length.
- **E5:** You also find that data reads are the larger limit. You use two decay rates or quotas, logged bundles against leakage, candidate attention, calibration for ads and the equal-token control. You explain deletion and encoder changes without a prompt.
- **E6 and above:** You question whether the long history is worth its cost, and you set the evidence that would stop the project. You plan shared use across ads and organic teams, the migration of encoder versions, power for the heavy segment, a long holdout, and rules for sensitive interests.

**Common mistakes:** Weak answers say "use a Transformer" without a length limit, or "take the last 500 events" without a plan for old interests. Others average everything into one vector, which places the user between hobbies where no Pin exists. Another frequent gap is an evaluation that reports only one average.
