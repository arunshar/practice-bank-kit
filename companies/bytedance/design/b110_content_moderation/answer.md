# b110 answer: Content moderation for short video, live and shopping

**Core idea:** Cheap checks run on every item, and expensive models and people see only the unclear items. A fast check decides within one second, and view limits stay in place until the full scan agrees. Every stage writes an immutable result, and one pure function turns the results into the effective verdict. Duplicates, late messages and replays then cannot corrupt the outcome.

**Plan for 60 minutes:** Spend 5 minutes on scope, 5 on numbers, and 10 on the data flow and diagram. Spend 10 on the models and thresholds, and 20 on the areas that the interviewer picks. Use the last 10 for metrics, failures and questions.

**Order of topics:** Draw the data flow first, and add the models second. The source names the opposite order as a common mistake, because candidates then forget the queue, the storage and the replay path.

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Must every item be checked before others see it? | Yes. An undecided item is visible only to its creator. |
| When does the one-second clock start? | It starts when the creator presses publish and the last chunk is stored. |
| May the first verdict change later? | Yes. The full scan, a reviewer or an appeal can change it. |
| Which error is worse? | It depends on the rule. A missed severe violation is far worse than a short delay. |
| What precision does automatic removal need? | It needs at least 98% per rule, and the policy team confirms this. |
| How many reviewers exist? | The number is unknown, so capacity is an input to the thresholds. |
| Do live streams need the same path? | No. Live uses a continuous asynchronous path that can be reversed. |
| Where may content and reviewers be? | They stay in the region that the law or the business requires. |

**Scope:** The system owns verdicts, evidence, review and the audit log. The publishing service owns visibility, and the recommender respects the view limits that a verdict carries.

**Scale:** The upload volume comes from the prompt. Every other input is a planning assumption, and a load test must replace the GPU rates.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average uploads | 100M / 86,400 s | 1,157 per second |
| Peak uploads | about 4.3 x average | 5,000 per second |
| Violations at a 1% rate | 100M x 1% | 1M per day |
| Kafka traffic at peak | 5,000 x 6 events x 2 KB | 60 MB/s |
| Full scans in flight at peak | 5,000 per second x 10 s each | 50,000 |
| Evidence frames | 100M x 8 frames x 30 KB | 24 TB per day, 720 TB for 30 days |
| Embeddings | 100M x 10 vectors x 512 values x 2 bytes, rounded to 10 KB per video | 1 TB per day, 180 TB for 180 days |
| Decision records | 100M x 3 results x 2 KB | 600 GB per day, 438 TB for 2 years |

The storage figures are before replication and compression. The original videos stay in the media store, and that store takes in about 1 PB per day at 10 MB per video.

**GPU plan at peak:** The assumed rates per GPU are 2,000 frames/s for vision, 200 images/s for OCR, 200 audio seconds per second for speech recognition, 500 clips/s for the audio classifier, 2,000 texts/s for text, and 2 requests/s for the multimodal LLM. The fast pools and live vision run at 50% use to protect latency. The other pools run at 70%.

| Pool | Arithmetic | GPUs |
|---|---|---|
| Fast vision | 5,000 x 8 frames / 2,000 / 0.5 | 40 |
| Fast OCR | 5,000 x 2 frames / 200 / 0.5 | 100 |
| Fast text and audio | 5,000 / 2,000 / 0.5, plus 5,000 / 500 / 0.5 | 25 |
| Full-scan vision | 5,000 x 30 frames / 2,000 / 0.7 | 108 |
| Full-scan speech | 5,000 x 30 s x 60% with speech / 200 / 0.7 | 643 |
| Full-scan OCR | 5,000 x 5 changed frames / 200 / 0.7 | 179 |
| Multimodal LLM on 2% of items | 100 / 2 / 0.7 | 72 |
| Live vision | 300,000 streams / 5 s / 2,000 / 0.5 | 60 |
| Live audio classifier | 300,000 / 10 s / 500 / 0.7 | 86 |
| Live speech on 20% of streams | 60,000 x 60% / 200 / 0.7 | 258 |

The total is about 1,571 GPUs, and speech recognition uses more than half of them. The first cost saving is therefore a good speech detector and a cheap audio classifier in front of it.

**The value of the cascade:** Sending every upload to the multimodal LLM needs 5,000 / 2 / 0.7, which is about 3,571 GPUs. Sending 2% needs 72. The cheap stages also settle most items in time for the one-second target.

**Review staff:** The LLM receives 2M items per day and settles 75% of them, so 500,000 go to people.

- The queue also receives 50,000 live cases, 50,000 appeals and 20,000 random audit items, which gives 620,000 per day.
- A blind second review of 10% raises the load to 682,000.
- One reviewer finishes 6.5 x 3,600 / 45 = 520 items per day.
- The plan therefore needs 682,000 / 520, or about 1,312 reviewers on duty each day.

If the real team is half this size, the thresholds must change. This is why review capacity is an input to the design.

**API:** Writes are idempotent. The publishing service calls the first endpoint and listens to the event.

```text
POST /v1/moderation/checks
  body: content_id, revision, surface(video|live|listing), region,
        media_refs, text, creator_id, deadline_ms
  200:  verdict(ALLOW|LIMIT|HOLD|BLOCK), view_cap, policies[],
        state_version, decision_id
  Repeating the same (content_id, revision) returns the same check.

GET  /v1/moderation/contents/{content_id}/revisions/{revision}

EVENT moderation.enforcement
  content_id, revision, state_version, verdict, view_cap, policies[]

POST /v1/review/leases            body: skills[], languages[], count
POST /v1/review/tasks/{id}/decision
  body: lease_fence, policy_id, verdict, segment, note
POST /v1/appeals                  body: decision_id, reason

POST /v1/policies/{id}/versions   body: definition, thresholds
POST /v1/replays
  body: filter, policy_version, mode(shadow|enforce), max_jobs_per_sec

RPC  Score(model_bundle, inputs[], deadline) -> scores[], embeddings[]
```

The four verdicts have clear meanings.

- **ALLOW:** The item is public with no moderation limit.
- **LIMIT:** The item is public with a view cap, or it is kept out of recommendations.
- **HOLD:** Only the creator can see the item while the system finishes the decision.
- **BLOCK:** The item is not shown, and the creator gets the rule and an appeal link.

**Data model:** Results are append-only. Only `content_state` and the work tables are updated in place.

| Table | Key | Main fields |
|---|---|---|
| `content_revision` | content_id, revision | media refs, text ref, surface, region, creator_id, content hash |
| `stage_result` | dedupe_key | content_id, revision, stage, mode (shadow or enforce), findings[] (policy, segment, score, calibrated p), rule_version, model_bundle, evidence refs |
| `content_state` | content_id, revision | effective verdict, view_cap, state_version |
| `outbox` | event_id | content_id, state_version, payload, sent_at |
| `job` | job_id, unique dedupe_key | class, priority, run_at, state, lease_until, fence, attempts |
| `review_task` | task_id | finding, language, priority, due_at, lease, decisions |
| `strike` | content_id, revision, policy | creator_id, status (active or reversed) |
| `policy_version` | policy_id, version | definition, thresholds, start time, approver |
| `audit_log` | content_id, sequence | actor, action, inputs hash, versions, previous record hash |

- The state tables are sharded by `content_id`, so one item's results, state and outbox row commit in one local transaction.
- Embeddings and features go to a columnar store that is partitioned by day and model bundle.
- Evidence frames go to an object store with strict access control and automatic expiry.
- The audit log is copied to write-once storage, and each record carries the hash of the one before it.
- A listing edit creates a new revision, so a seller cannot pass the check and then swap the photo.

**Architecture:** The design has three planes, and each plane can fail or scale without stopping the others.

```text
 creator --chunks--> media store ---------------------+
    |                                                 | frames, audio
    | publish                                         v
    v            INGESTION PLANE               feature workers
 publishing --> intake API --> content DB      (start during upload)
 service            |             | outbox            |
    ^               |             v                   |
    |               |        Kafka: intake            |
    |               v             |                   v
    |        DECISION PLANE       |            feature store
    |   +-----------------------+ |                   |
    |   | fast path (RPC, <1 s) |<+-------------------+
    |   | hash > rules > small  | |                   |
    |   | models > fusion       | v                   |
    |   +-----------+-----------+ job scheduler       |
    |               |             | leases            |
    |               |             v                   |
    |               |      full-scan workers <--------+
    |               |        |  1 fps, ASR, OCR
    |               v        v
    |           results --> reducer --unclear--> multimodal LLM
    |                         |   ^                   |
    |                         |   +---- result -------+
    |  outbox: enforcement    |   |
    +-------------------------+   |        REVIEW PLANE
                              |   +---- review queue --> people
                              v                            |
                          audit log          labels, appeals, audits
                              |                            v
                              +----> data lake --> training --> registry
                                         |
                              replay (shadow, then enforce)

 live: transcoder edge --samples--> live scorers --> stream state --> action
```

**Path of one short video:**

1. Chunks arrive, and feature workers hash them, decode frames and extract audio before the creator presses publish.
2. The publish call stores the revision and an outbox row in one transaction. The fast path then runs as a direct call, because a queue wait would consume the latency budget.
3. The fast path stores a result, and the reducer sets the effective verdict. A clean video gets LIMIT with a cap of 500 views, so it is public at once.
4. The intake event creates a full-scan job. The scan reads one frame per second, the full transcript and the text in changed frames.
5. A clean scan changes the verdict to ALLOW and removes the cap. An unclear scan goes to the multimodal LLM, and then to a person if it is still unclear.
6. If the fast path crashed after step 2, a sweeper finds the revision without a result and runs it again.

**Latency budget:** This table shows the fast path after the publish call. Branches in the same row run in parallel.

| Step | Budget at p99 |
|---|---|
| Accept the call and store the revision | 40 ms |
| Fetch and decode 8 frames, check hashes and text rules | 200 ms |
| Wait for a batch | 40 ms |
| Run vision, text, audio and OCR in parallel | 250 ms |
| Fuse the scores and apply the policy | 30 ms |
| Commit the result and answer | 50 ms |
| Total | 610 ms |

The remaining 390 ms cover network variation and one retry of a slow model call. Early work during upload usually removes most of the decode step.

**Deep dives:**

**D1, ML framing:** The task is multi-label classification for each rule, with a severity and a time segment. The product needs an action, so the model predicts a calibrated probability and a separate policy layer chooses the action. This split lets the policy team change a threshold without a new model.

Let `p` be the probability of a violation. Let `M` be the cost of a miss, `B` the cost of a wrong block, and `R` the cost of a review.

```text
cost(allow)  = p * M
cost(block)  = (1 - p) * B
cost(review) = R

allow  if p < R / M
block  if p > 1 - R / B
review otherwise

M = 100, B = 20, R = 0.5  ->  review when 0.005 <= p <= 0.975
```

- `M` grows with severity and expected views, so a viral video needs a lower score to reach a reviewer.
- `R` rises when the review queue is full, so the allow limit also rises.
- The block limit never falls below the point that gives 98% precision on held-out data. A staff shortage must not cause more wrong removals.
- Severe rules never use the relaxed allow limit. Their unclear items stay in HOLD until a decision exists.

**One threshold is not enough:** Suppose that one model has 90% recall and a 1% false positive rate. It flags 900,000 of the 1M violations and also 990,000 of the 99M clean items. Its precision is only 47.6%, so automatic removal on this flag would mostly punish innocent creators.

**D2, labels:**

- **Expert labels:** Trained reviewers label with a written guide. Two people label each gold item, and a third person settles disagreements.
- **Operational labels:** Review decisions and overturned appeals arrive every day. User reports are noisy, so they raise priority and do not count as truth.
- **Weak labels:** The multimodal LLM can label extra data for training. People check a sample, and LLM labels never enter the test set.
- **Policy version:** Every label stores the rule version. A rule change can turn an old label wrong.
- **Selection bias:** People mostly see items that the model already found unclear. The system therefore sends 20,000 random allowed items to review each day and keeps each item's sampling probability.

**D3, features:**

| Group | Examples |
|---|---|
| Vision | frame embeddings, detected objects, near-duplicate hash |
| Speech and sound | transcript with times, audio class, audio fingerprint |
| Text | caption, OCR text, language, matches against rule terms |
| Context | past confirmed violations, account age, upload rate, surface |
| Shopping | category, price against the category median, brand, seller history |
| After publishing | reports per view, view speed, comment signals |

- Frame choice matters. A 2-second violation in a 30-second video meets 8 evenly spaced frames with probability 2 / 3.75, or about 53%. One frame per second always meets it, which explains the full scan.
- The same library computes features for training and serving. The service logs the features that it used, so training reads the exact values.
- Creator history can lower a view cap or raise priority. It must not decide alone that a video breaks a rule, because this would punish people for identity and past mistakes.

**D4, models and the baseline:**

1. **Baseline:** The first version uses hash matching, term rules, and one logistic regression per rule on frozen embeddings. It is quick to build, and every later model must beat it at the same review budget.
2. **Fast models:** Small distilled encoders score frames, text and audio. A small fusion network reads all the embeddings, because a harmless image and a harmless caption can break a rule together. Training drops random modalities, so the network still works when audio or text is missing.
3. **Full-scan models:** Larger encoders read the full sequence, and attention pooling marks the segment that caused the score.
4. **Multimodal LLM:** It receives the evidence, the transcript and the exact rule text. It returns a fixed JSON object with a rule, a verdict and a segment. Its raw confidence is not trusted, so a small calibrator maps its output to a probability.

The classifiers use a weighted loss and hard negatives, because violations are rare. Sampling changes the base rate, so calibration runs afterward on data with the natural rate.

**D5, offline evaluation:**

- The main metric is recall for each rule at 98% precision. The second is recall at the available review budget. PR-AUC helps to compare models, and ROC-AUC looks too good on rare classes.
- Calibration error matters because the thresholds use probabilities.
- The split is by time. Near-duplicate videos and videos from one creator stay on one side of the split.
- Results are reported for each language, region, surface and content type. A good average can hide a dialect that is removed far too often.
- A fixed set of evasion cases covers mirrored video, small text, changed pitch and coded words.

**D6, online metrics:**

| Metric | Meaning |
|---|---|
| Violating view rate | Share of all views that landed on violating content, estimated from the random audit |
| Time to action | Time and views from publishing to enforcement, for each severity |
| Wrong removal rate | Share of removals that a blind second review finds wrong |
| Appeal overturn rate | Share of appeals that succeed, which is biased because few people appeal |
| Review yield | Share of reviewed items that needed action |
| Creator guardrails | Publish delay, upload retention and complaints |

The audit needs careful sampling. If 0.1% of allowed items are violations, 20,000 random items contain about 20. The relative standard error is about 1 / sqrt(20), or 22%. Sampling by views and by score, followed by inverse probability weights, gives a tighter estimate at the same cost.

New models run in shadow first. An A/B test then changes only the unclear band. The test never withholds protection from severe content in order to measure harm.

**D7, model serving:**

- **Pools:** Each model has its own autoscaled pool. Speech load then cannot slow vision, and each pool has its own batch size.
- **Dynamic batching:** The fast pool waits at most 40 ms to form a batch. The full-scan pool waits longer and fills larger batches.
- **Deadlines:** Every request carries a deadline, and a worker drops a request that has already expired.
- **Cost per item:** The pools use INT8 weights, decode on the GPU, and skip near-identical frames. Quantized models must pass the same offline gate.
- **Exact duplicates:** A repost with the same content hash reuses stored media scores. The caption and context are still scored again.
- **Model bundle:** Preprocessing, weights, calibrator and thresholds share one bundle version. A rollback changes the whole bundle at once.
- **LLM pool:** The rule text is a shared prompt prefix, so prefix caching saves work. Output length is capped, and the output must match a schema.

**D8, delivery and correct state:** Delivery is at least once, so each stage must be safe to repeat.

```text
dedupe_key = content_id : revision : stage : rule_version
             : model_bundle : trigger_id : mode

BEGIN
  INSERT stage_result(dedupe_key, ...) ON CONFLICT DO NOTHING
  if no row was inserted: COMMIT and acknowledge the message
  lock content_state(content_id, revision)
  write the audit row for this result, even if the state stays the same
  new = reduce(all enforce-mode results for this revision)
  if new differs from the current state:
     state_version += 1
     write content_state and the outbox row
COMMIT
acknowledge the message
```

The source suggests `content_id + rule_version` as the key. That key has a gap, because a trending video is scored again under the same rule. The second job would look like a duplicate and disappear. The `trigger_id` field, such as `views_100k`, solves this. The revision and model bundle fields solve the same problem for edits and new models. The `mode` field keeps a shadow result from blocking the enforce result of the same replay.

The reducer works on findings, and a finding is one rule in one segment. Each result also names its rule version. A clearance counts only for its own rule version, so an old human clearance cannot protect an item that a newer version bans. An old block stands until a result of the same or higher rank clears the item under the newer version.

- For one finding, an appeal beats a reviewer, a reviewer beats the LLM, the LLM beats the full scan, and the full scan beats the fast path. Inside one stage, the result of the job that was created later wins.
- Severe rules have one exception. The LLM cannot clear a hash match or a severe classifier hit, and only a person can.
- Across findings, the strictest action wins.
- A clearance covers only the evidence that was seen. A new segment from the full scan opens a new finding, even if a person cleared the first one.
- The function depends on the set of results and ignores arrival order. A late fast result therefore cannot replace a human decision.

The publishing service stores the last applied `state_version` for each revision of an item, and it ignores an equal or lower one. The count starts again for a new revision, so one counter for the whole item would drop the first verdict on an edited listing. A strike is keyed by item, revision and rule, so a repeated event cannot punish the creator twice.

**D9, replay after a rule change:** Kafka keeps 7 days for recovery. Older replays read the stored scores, embeddings and frames from the data lake.

| What changed | What runs again | Cost for 30 days, or 3B videos |
|---|---|---|
| A threshold or a rule on existing scores | Policy function on stored scores | 3B / 5,000 per core per second = 167 core-hours |
| A new label that a small classifier can learn | New head on stored embeddings | 3B / 100,000 per GPU per second = 8.3 GPU-hours |
| A new vision model | Model on 8 stored frames | 24B / 2,000 per second = 3,333 GPU-hours |

The table shows why the system stores scores and embeddings. The last row takes about 17 hours on 200 spare GPUs, which is about two nights of spare capacity.

A replay follows these steps:

1. It runs in shadow mode, and the reducer ignores shadow results.
2. People review a sample of the items whose verdict would change.
3. An approver switches the mode to enforce, and the most viewed items run first.
4. The replay has its own topics, workers and rate limit. It pauses when live-traffic lag passes a limit.
5. A breaker stops it if removals go far beyond the shadow estimate.

Creators are not given strikes for content that was allowed when they posted it. The item is removed, and the notice explains the new rule.

**D10, job scheduler:** Long tasks do not fit well in plain Kafka consumers. A partition is read in order, so one slow video delays the ones behind it. The plan has 50,000 scans in flight, and Kafka has no priority inside a partition. Kafka therefore carries the events, and a scheduler hands out the work.

```sql
-- One claim on one shard. Workers pull a small batch.
UPDATE job
SET state = 'LEASED', worker = :worker, fence = fence + 1,
    attempts = attempts + 1, lease_until = now() + interval '60 seconds'
WHERE job_id IN (
  SELECT job_id FROM job
  WHERE class = :class
    AND attempts < 5
    AND ((state = 'READY'  AND run_at <= now())
      OR (state = 'LEASED' AND lease_until < now()))
  ORDER BY priority DESC, run_at
  LIMIT 16
  FOR UPDATE SKIP LOCKED)
RETURNING job_id, fence, payload;
```

- **Classes:** P0 holds severe and live follow-up work and always runs first. P1 holds first full scans, P2 holds trending items, and P3 holds replays. P1, P2 and P3 share the rest at 70%, 20% and 10%, so none of these three starves another. A flood of P0 work can still delay all three, so an alert watches the P0 share.
- **Priority inside a class:** The score is severity x probability x expected views in the next hour, divided by the cost in seconds. A small bonus grows with waiting time.
- **Triggers:** A stream counter emits a job at 1K, 10K, 100K, 1M and 10M views, and also when reports per view jump.
- **At-least-once:** A worker renews its 60-second lease every 20 seconds. If it dies, the job is claimable again after at most 60 seconds. The result is stored under the dedupe key before the job is marked done.
- **Fencing:** Marking a job done requires the current fence number, so a worker that lost its lease cannot close the job.
- **Retries:** A failed job waits with exponential delay and jitter. After 5 attempts it goes to a dead-letter queue, and its content keeps the view cap. A crashed worker reports no failure, so the claim query also checks `attempts`. A sweeper moves a job to the dead-letter queue when its fifth lease expires.
- **Shards:** At 5,000 scans plus 3,000 replay jobs per second, 64 shards handle 125 jobs per second each. One insert, one claim and one completion give about 375 writes per second for a shard.

**Load from trending content:** If 1% of daily uploads reach the first trigger, and each passes at most 5 triggers, the load is at most 5M jobs per day. This is about 58 per second. Repeating the same model on the same frames gives the same score, so a trigger runs only what is new. It uses new rules, a new model, comments and reports, and it sends an item with 100K views to the LLM or a person.

**D11, review queue:** The queue orders items by the harm that one second of review time can prevent.

```text
priority = p * severity * expected_views_next_hour / expected_review_seconds
```

- Severe categories have their own queue and a time limit, so the formula cannot bury them.
- Items are routed by language and skill. Items with the same content hash are grouped, so one decision covers all copies.
- The reviewer sees the marked segment, the transcript and the exact rule. In audit and second-review tasks the model score is hidden, because it would influence the person.
- A lease with a fence stops two people from deciding the same task by accident.
- The random audit has reserved capacity. A busy day must not remove the only unbiased measurement.
- Reviewers see blurred and gray images by default. The most disturbing queues have time limits, rotation and support.

**D12, live streams:** A stream cannot wait for each decision, so the content is shown while the system watches it.

1. The transcoder edge sends one frame every 5 seconds and audio in 10-second windows. Raw video never leaves the media path.
2. A cheap model scores every stream. Risky or popular streams get more frames and full speech recognition.
3. Stream state is keyed by `stream_id` and keeps the recent scores. Mild rules need two hits in three windows. One strong severe hit acts at once and opens a P0 review.
4. The action ladder is a warning, a hidden or muted segment, removal from recommendations, a pause, and an end.
5. The time to act is at most 5 s for sampling, plus about 2 s for scoring and 1 s for the action. This is 8 s, which is inside the 10 s target.
6. Audio signals can take up to 10 s to fill a window, so severe audio terms use a small detector on overlapping 2-second windows.

Risky streams can also run with a short broadcast delay, which gives the system time to hide a segment before viewers see it.

**Rollback:** Every action has a stored opposite. If a later verdict clears the stream, the system restores the stream and its recommendation status, reverses the strike, tells the creator, and adds the case to training data. A pause is easy to undo, and an ended stream loses its audience. Automatic decisions therefore prefer a pause, and a person confirms the end except in the most severe cases.

**D13, shopping and fraud:** Listing checks reuse the same pipeline with image, text and price models. Fraud also needs the relations between accounts.

- **Graph:** Nodes are buyers, sellers, items, devices and payment tokens. Edges are orders, shared devices, shared addresses, reviews and refunds, and each edge has a time.
- **Stage 1:** A GNN learns embeddings from the neighborhood. It proposes accounts and orders that look close to known fraud rings, and it aims for high recall.
- **Stage 2:** An XGBoost model re-ranks the candidates. It reads the embedding score and tabular features such as order speed, refund rate, price gap and account age.
- **Reason for two stages:** The GNN finds hidden rings. The tree model is fast, handles tabular data well and is easier to explain to a reviewer.
- **Leakage:** Training features use only edges that existed at the decision time. Chargebacks arrive weeks later, so recent orders count as unlabeled.
- **Freshness:** A batch job refreshes embeddings each day. A new seller gets an embedding from its first edges, and the tabular rules cover sellers with no edges.
- **Baseline:** XGBoost with simple graph counts comes first. The GNN must beat it at the same review budget.

**D14, retraining and feedback loops:**

- Small heads retrain daily on new labels, and encoders retrain on a slower schedule. Active learning picks unclear and new items for labeling.
- A release passes the offline gate for every slice, then runs in shadow, and then ramps through 1%, 5%, 25% and 100%.
- The system changes its own data. Blocked items get no views or reports, and creators change their behavior to pass the check. The random audit and a sample of reviewed blocks give data that the model did not choose.
- Sudden growth in one embedding cluster points to a new trend or attack. People label a sample, and a hash or term rule can cover the gap within hours while the model trains.

**D15, safety and privacy:**

- Confirmed illegal material goes to a separate path with very few authorized staff. The path preserves evidence and reports it as the law requires. Its frames never enter normal training or review tools.
- Text inside a video can try to instruct the LLM, for example by saying that the clip is approved. The prompt marks all content as data, the LLM has no tools, and it cannot override a hash match or a severe classifier.
- Thresholds and exact rule terms are not shown to creators, because this would help evasion. The notice still names the rule and offers an appeal.
- Access to evidence is logged. When a user deletes content, the system deletes its media and embeddings unless a legal hold applies. It keeps a small decision record.

**Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| First check | Synchronous, under 1 s | Fully asynchronous | Creators expect a fast result, and a verdict exists before anyone sees the video. |
| Live | Asynchronous with rollback | Delay every stream | Delay hurts live chat and shopping, so only risky streams get it. |
| After the fast pass | View cap until the full scan | Full reach at once | The cap limits harm from the 53% case in D3, and most videos lose little in 5 minutes. |
| Timeout | HOLD | Publish anyway | A short delay costs less than an unchecked severe violation. |
| Model layout | Small models, then an LLM | One LLM for everything | The LLM alone needs about 3,571 GPUs and misses the latency target. |
| Fusion | Fusion on embeddings | Maximum of single scores | Meaning often depends on the image and text together. The maximum stays as a fallback. |
| Work queue | Kafka for events, leased jobs for tasks | Kafka only | Long tasks need priority, retries for each task and many tasks in flight. |
| State | Immutable results and a reducer | Overwrite one status field | The reducer handles late and repeated messages, and the results form an audit trail. |
| Storage | Keep scores and embeddings | Recompute from video | One more TB per day saves thousands of GPU-hours in a replay. |

**Failure modes and monitoring:**

| Failure | Behavior | Signal |
|---|---|---|
| One fast model is down | The fusion network uses the other inputs, and the item gets a lower view cap. Severe rules move to HOLD if their main model is missing. | Error rate and missing-modality rate |
| Fast path is overloaded | The system sheds optional OCR first, then returns HOLD. It never returns ALLOW by default. | p99 latency, HOLD rate |
| Full-scan lag grows | View caps stay. P2 and P3 pause, and P1 orders by expected views. | Age of the oldest P1 job |
| A message arrives twice | The dedupe key makes the second one a no-op. | Duplicate rate |
| A bad file crashes workers | The job reaches the dead-letter queue after 5 attempts and keeps its cap. | Dead-letter count |
| A new rule removes too much | A breaker for each rule sends its hits to review when the block rate passes 3 times the baseline. A real attack keeps severe rules active. | Block rate for each rule version |
| The review queue is too long | The allow limit rises for mild rules, more items stay limited, and severe queues borrow staff. | Queue age for each severity |
| The database shard fails | A replica takes over. Items without a stored result stay in HOLD, and the sweeper runs them again. | Failover time, sweeper count |
| An enforcement event is lost or late | The outbox sends it again. A daily job compares verdicts with real visibility. | Mismatch count, target zero |
| The model drifts | Alerts watch score distributions, calibration and audit misses for each slice. | Drift score, audit miss rate |

**Alerts that wake a person:** Publishing without a verdict, a severe queue past its time limit, a mismatch between verdict and visibility, and a sudden change in the block rate all need immediate action.

**Follow-ups:**

1. **Job scheduler:** D10 gives the design. State the four parts in one breath: priority classes, leased pulls, idempotent results, and a dead-letter queue. Then explain why the dedupe key needs a trigger field.
2. **Synchronous and asynchronous work:** The intake write, hash check, small models and first verdict are synchronous. The full scan, LLM, human review, replay and all live scoring are asynchronous. The rule is simple: work is synchronous only if someone is waiting and it fits in one second.
3. **Replay without harm to live traffic:** D9 gives the steps. Separate topics, workers and a rate limit protect live traffic, and shadow mode protects creators.
4. **Cheap filter first:** Most items are easy, so a cheap stage can settle them. The LLM then runs on 2% of items and needs 72 GPUs in place of 3,571. The cheap stage must have very high recall, because an item that it clears by mistake never reaches the better model. The full scan and the random audit check this risk.
5. **Reversing an action:** The new result enters the same reducer and raises `state_version`. The event then restores visibility, and a second record reverses the strike. Nothing is deleted from the audit log.

**What a strong answer shows at each level:** The level map comes from the reported guide and is approximate.

- **Levels 1-1 and 1-2 (new grad):** The candidate draws upload, queue, models, review and publish in the right order. The candidate explains why duplicates occur and how a unique key handles them.
- **Levels 2-1 and 2-2 (near L4):** The candidate adds the fast and full scans, a latency budget, two thresholds, and recall at a fixed precision. The candidate can design the scheduler with leases and retries.
- **Levels 3-1 and 3-2 (near L5):** The candidate drives the round, does the GPU and reviewer arithmetic, and ties thresholds to review capacity. The candidate also covers replay, calibration, selection bias, live rollback and safe rollout without prompts.
- **Level 4-1 and above:** The candidate treats policy, people and models as one system. The answer covers mass-removal risk, fairness across languages, regional rules, cost priorities, and a staged plan that starts with the baseline.

**Common mistakes:** These errors lose the most credit.

- The candidate starts with model names and never draws the queue, the storage or the replay path.
- The candidate uses one threshold and ignores the 1% base rate.
- The candidate puts the multimodal LLM in the one-second path for every upload.
- The candidate promises exactly-once delivery and does not explain idempotent writes.
- The candidate publishes on timeout, or lets a late machine result replace a human decision.
- The candidate trains only on reviewed items and calls the result unbiased.
