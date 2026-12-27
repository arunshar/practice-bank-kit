# x041: Online sentiment analysis service, model answer

**Short version:** Serve a small distilled transformer on GPUs with short dynamic batches. Put a release-aware cache in front of it, and keep a linear model on CPUs as the fallback. Ship the model, tokenizer, preprocessing and calibration as one immutable release, then move traffic to it through shadow, canary and A/B stages. Label a small random sample of traffic every day, because no other signal measures quality directly.

**Time plan for 60 minutes (assumed length):** Spend 5 minutes on questions, 5 on scale, 10 on the API and the diagram, 25 on two or three deep dives, and 10 on monitoring and privacy. Keep the last 5 for your own questions. This round is a discussion, so pause after each block and ask which part the interviewer wants to open.

## **Clarify:**

Ask these questions first, and say why each one matters.

1. **Who calls the service, and what do they do with the label?** A dashboard accepts some noise. An automatic action needs high precision and a way to abstain.
2. **What are the peak rate and the p99 target?** They decide between CPU and GPU serving, and they set the batch size.
3. **How long is the text, and which languages appear?** Cost grows with token count, and each language needs its own evaluation.
4. **What does neutral mean?** It could mean "no opinion", "mixed opinion" or "the model is unsure". I use the first two, and low confidence carries the third.
5. **May we store the text?** The answer shapes logging, labeling and the cache key.
6. **Is a degraded answer better than an error?** I assume yes, as long as the response says so.

**Framing:** This is single-label classification with three classes. The input is a text, and the output is a calibrated probability for each class. The order negative, neutral, positive matters, because calling a negative text positive is worse than calling it neutral. I report that severe error separately.

**Non-goals:** Aspect-level sentiment, emotion detection and moderation are separate products. The same serving platform could host them later.

## **Scale:**

These are planning numbers. A load test must confirm every throughput figure before launch.

**Traffic:**

- The average of 10,000 requests per second gives 10,000 x 86,400 = 864 million requests per day.
- The peak is 30,000 requests per second. At about 1 KB per request, that is 30 MB/s of input.

**GPU count:**

- Assume that a small encoder finishes a batch of 32 short texts in 10 ms. The ceiling is 32 / 0.010 = 3,200 texts per second per GPU.
- I plan for 1,500 per GPU, about 47 percent of that ceiling, so that queues stay short at p99.
- Assume a cache hit rate of 30 percent. The model then sees 30,000 x 0.7 = 21,000 texts per second, which needs 14 GPUs.
- I size for an empty cache, because a new release or a cache failure empties it. That needs 30,000 / 1,500 = 20 GPUs.
- I run three regions, and any two must carry the peak. Each region gets 15,000 / 1,500 = 10 GPUs, so the total is 30.

**Fallback on CPU:** Assume that a linear model handles 1,000 texts per second per core. The full peak needs 30 cores. With 15 cores in each of three regions, any two regions can carry it, so the fallback costs little to keep running.

**Cache memory:** Entries live for 24 hours. A region sees 864M / 3 = 288 million requests per day, and 70 percent of them are misses that add an entry. That is about 200 million entries. At about 150 bytes each with overhead, a region needs 200M x 150 B = 30 GB.

**Logs:** A metadata record is about 500 bytes. That gives 864M x 500 B = 432 GB per day, or about 39 TB over 90 days before compression.

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Gateway, authentication and rate limit | 5 ms |
| Preprocessing and cache lookup | 7 ms |
| Wait to fill a batch | 5 ms |
| Queue in front of the GPU | 20 ms |
| Model run | 15 ms |
| Response and log hand-off | 3 ms |
| Reserve | 25 ms |
| **Total** | **80 ms** |

## **API:**

```text
POST /v1/sentiment
  { "text": "...", "language": "en", "return_confidence": true,
    "unit_id": "opaque id used for a sticky A/B assignment" }
  200 { "request_id": "...", "label": "positive", "confidence": 0.97,
        "model_version": "s-12", "degraded": false }

POST /v1/sentiment:batch
  up to 64 texts, with a result or an error for each item

POST /v1/feedback
  { "request_id": "...", "correct_label": "negative", "source": "analyst" }

Errors: 400 empty text or unsupported language, 413 text too long,
        429 over quota with Retry-After, 503 overloaded with Retry-After
```

- The label call changes nothing, so a client may retry it safely. Clients should add jitter and stop after a small number of retries.
- The response always names the model version, so a caller can explain a change in its own numbers.
- The `degraded` flag tells the caller that the fallback model answered.
- Large offline jobs use a separate queue and a separate worker pool. They must not compete with live traffic.

## **Data model:**

| Store | Key | Main fields | Retention |
|---|---|---|---|
| Prediction cache (in memory) | HMAC of tenant, release id, language and masked text | class probabilities | 24 hours |
| Prediction log (object storage, columnar) | `request_id` | time, tenant, hashed `unit_id`, release id, experiment arm, language, token count, probabilities, latency, `cache_hit`, `degraded` | 90 days |
| Text sample (restricted store) | `request_id` | masked text, sampling reason, sampling probability, deletion key | 30 days |
| Label store | `request_id`, annotator | label, guideline version, time | 1 year, then review |
| Dataset snapshots (restricted store) | `snapshot_id` | masked text, label, sampling probability, deletion key | 1 year |
| Release registry | `release_id` | weights hash, tokenizer, preprocessing version, temperature, evaluation report, status | kept |
| Traffic policy | tenant, version | share of traffic per release, salt, kill switch | kept with history |

**The release is one unit:** A release holds the weights, the tokenizer, the preprocessing code version, the calibration temperature and the label schema. Nobody can deploy one of these without the others, which prevents many silent mismatches.

## **Architecture:**

```text
 caller
   |
   v
[API gateway]  auth, size check, token bucket per tenant
   |
   v
[Sentiment service]  (stateless, CPU)
   |  1 pick release from traffic policy (sticky hash)
   |  2 normalize and mask the text
   |  3 look in cache ---------------> [Cache, one per region]
   |  4 on a miss, call the model
   |        |
   |        +--> [Model server, release s-12]  GPU, dynamic batching
   |        +--> [Model server, release s-13]  GPU, canary or shadow
   |        +--> [Linear fallback]             CPU, always warm
   |  5 calibrate, build response
   |
   +--(async, never blocks)--> [Durable queue]
                                  |
                 +----------------+----------------+
                 v                                 v
        [Prediction log]                 [Sampler and text store]
                 |                                 |
                 v                                 v
        [Metrics, drift, alerts]          [Human labeling tool]
                                                   |
                                                   v
 [Release registry] <-- gates <-- [Evaluate] <-- [Train] <-- [Dataset snapshots]
        |
        +--> model servers and traffic policy
```

**Request path:** The gateway rejects bad or excess traffic early. The service chooses a release, prepares the text and checks the cache. A miss goes to the model server, which groups requests for up to 5 ms. The response returns before any log is written to storage.

**Why the CPU and GPU tiers are separate:** Preprocessing scales with request count, and inference scales with tokens. Separate tiers scale on their own signals. A tokenizer bug also cannot occupy the GPUs.

## **Deep dives:**

### 1. Labels and training data

- **Gold labels:** Annotators follow a written guideline with rules for mixed text, sarcasm, quoted text and questions. Three people label each item. I track their agreement, because it limits how well any model can score.
- **Weak labels:** Star ratings on reviews and labels from a large language model give volume. A three-star review often mixes strong opinions, so I do not treat it as neutral without a check.
- **Volume:** I start with about 50,000 gold labels and a few million weak labels. A learning curve then shows if more gold labels would help.
- **Splits:** The test set comes from a later time period. Near-duplicate texts and texts from one author stay in one split, because copies would inflate the score.
- **Slices:** I report results per language, tenant, text length, and for emoji, negation and sarcasm.

### 2. Features and preprocessing

- The feature is the text itself. Language and tenant are kept for slicing, and they are not model inputs at launch.
- Normalization fixes Unicode form and repeated spaces. It keeps case, emoji and punctuation, because `GREAT!!!` and `great.` carry different signals.
- The service replaces emails, phone numbers, links and handles with placeholder tokens **before** the model sees them. Training uses the same masked form. This removes training and serving skew, protects privacy and raises the cache hit rate.
- One versioned library performs these steps offline and online. A release test runs a fixed set of texts through both paths and compares the token ids exactly.
- Text over 256 tokens is split into overlapping windows. The service averages the class probabilities, weighted by window length. Averaging can hide one strong passage, so long text gets its own evaluation slice.

### 3. Model and baseline

- **Baseline:** Logistic regression on word and character n-grams trains in minutes. It sets the score that a larger model must beat, and it becomes the production fallback.
- **Main model:** I fine-tune a large encoder as the teacher and distill it into a student with about six layers. The student runs at reduced precision.
- **Loss:** `L = a * CE(gold, p) + (1 - a) * T^2 * KL(teacher_T || student_T)`. The first term follows the human label, and it applies only to items with gold labels. The second term follows the teacher's full distribution, which carries information about borderline cases.
- **Why I do not call a large language model for each request:** It would cost more, add latency variance and make the score harder to calibrate. It is useful offline as a labeler, and its labels are checked against people.

### 4. Confidence

- Softmax scores of neural models are often too high. I fit one temperature on a held-out gold set, separate from the test set.
- Temperature scaling never changes the predicted label of a single model pass. For long text it can change the label, because the service averages several windows after the softmax. I therefore run the accuracy gate on the final calibrated output.
- I check calibration per language as well as overall. A good overall number can hide an overconfident slice.
- The caller chooses a cutoff for its own use. I provide the curve of accuracy against coverage, so the caller can see what each cutoff costs.

### 5. Offline and online metrics

| Stage | Primary | Guardrails |
|---|---|---|
| Offline | macro F1 on the gold test set | negative-to-positive error rate, expected calibration error, worst slice, latency |
| Canary | error rate and p99 latency | class shares against the control, degraded share |
| A/B test | the caller's product metric | human agreement on sampled traffic, correction rate |

Macro F1 gives each class equal weight, so a model cannot win by predicting the most common class.

**Cheap comparison of two models:** Run both on the same traffic in shadow mode, and send only the disagreements to annotators. Suppose the new model wins 55 percent of the items where exactly one model is right. About 780 such items detect that win at 5 percent significance and 80 percent power. If those items are 8 percent of traffic, 780 / 0.08 = 9,750 shadow requests are enough. The gain in accuracy would be 0.08 x (0.55 - 0.45) = 0.8 points.

### 6. Versions and gradual rollout

1. **Gate:** The release must pass the offline metrics, every slice limit, the parity test and a load test.
2. **Shadow:** The new release receives a copy of real traffic, and callers never see its answers.
3. **Canary:** It serves 1 percent, then 5 percent. This stage answers one question, which is whether the release is safe to run.
4. **A/B test:** It serves 50 percent for one or two weeks. This stage asks if the release is better for the caller.
5. **Full traffic:** The old release stays warm for a week, so a rollback is only a policy change.

- Assignment uses `hash(salt, unit_id) mod 10,000`. The unit is an end user or a campaign, so one unit always sees one version. When `unit_id` is missing, the tenant id is used.
- A tenant can pin a version for a fixed period, because a label shift in the middle of a report looks like a real change.
- Rollback is automatic on error rate and latency. A person decides on quality, because labels arrive later and carry noise.

### 7. Caching

- The key contains the release id, so a new release can never return old answers.
- The key contains the tenant. A shared cache would let one tenant learn from response time that another tenant sent the same text.
- The key uses an HMAC with a secret. A plain hash of a short text can be guessed by trying common phrases.
- Identical requests that arrive together share one model call. This matters when a popular comment is copied many times.
- A cache failure must not become a service failure. The lookup has a 5 ms timeout, and the GPUs are sized for an empty cache.
- I measure the hit rate before I buy memory. The 30 percent figure is a guess, and long unique texts could make it much lower.

### 8. Rate limits and graceful degradation

Each tenant has a token bucket that counts **text tokens**, because a long text costs more than a short one. Live and batch traffic have separate quotas. Each gateway node holds a local share of the bucket and syncs it often, so a shared store is not on every request.

The service then steps down in a fixed order when the load rises:

1. It pauses offline batch work and shadow traffic.
2. It shortens the batch wait and drops requests whose deadline has already passed.
3. It sends overflow to the linear model and sets `degraded` to true.
4. It returns 503 with `Retry-After` for low-priority tenants, and then for others.

The service never returns "neutral" as a default for a failure. That answer looks valid, and it would corrupt every report that uses it.

### 9. Disaster recovery

- All three regions serve live traffic. When one fails, routing moves its share, and the other two can carry the full peak.
- The online path keeps no state that must survive. Release files are immutable and copied to every region, and the cache can start empty.
- The recovery targets are 5 minutes to move traffic and at most 5 minutes of lost logs. No release data may be lost.
- Model servers keep the current release on local disk. They can restart when the registry is down.
- The team rehearses a region failover on a schedule, because an untested plan often fails.

### 10. From offline data to online serving

1. The sampler picks requests in two ways. A **random** sample measures quality, and a **targeted** sample finds hard cases such as low confidence and model disagreement.
2. Each sampled row stores its sampling probability. Metrics on targeted rows are reweighted, or they would make the model look worse than it is.
3. Annotators label the masked text, and the labels join the prediction log by `request_id`.
4. A daily job checks the schema, class shares, duplicates and leakage. It then writes a dataset snapshot that never changes, except when a deletion request removes a row.
5. Training runs once a month and also when drift crosses a limit. The new release goes through the gates in section 6.

**Feedback loops:** The model must not learn from its own predictions as if they were labels. Caller corrections are also biased, because people mostly report errors they notice. The random sample stays the only source for headline quality.

### 11. Privacy, security and safety

- Raw text is not written to the general log. Only a masked sample is stored, only for tenants that allow it, and access to it is recorded.
- Masking tools miss some personal data. Short retention and narrow access cover what they miss.
- A deletion request uses the deletion key to remove samples and their labels. It also erases the matching rows in every stored dataset snapshot, which is the only change that a snapshot allows. The next training run then uses data without them.
- All traffic and storage are encrypted, and each tenant can read only its own data.
- **Fairness:** I swap names, dialect forms and identity terms in fixed sentences. The label should not change when only the group changes. A release that fails this test is blocked.
- **Abuse:** Input size limits stop oversized requests. The model only classifies, so instructions inside the text have no tool or action to reach.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Distilled encoder instead of a linear model | It handles negation and context. | It needs GPUs. | The linear model is within a point on every key slice. |
| GPU with dynamic batches instead of CPU | The cost per text is lower at high load. | Each request waits up to 5 ms. | Traffic is low enough that GPUs sit idle. |
| Cache per tenant instead of shared | It leaks nothing between tenants. | The hit rate is lower. | All input text is public. |
| Sizing for an empty cache | A cache failure is harmless. | It costs 20 GPUs of capacity, not 14. | The peak has a safe fallback that callers accept. |
| Degraded answer instead of an error | Callers keep working. | Quality drops for a while. | A wrong label would trigger an automatic action. |
| Asynchronous logs instead of synchronous | Logging cannot slow a request. | A crash can lose a few records. | The log becomes a legal record. |
| Three classes instead of a numeric score | People can label it reliably. | It loses intensity. | Callers need to rank texts by strength. |

## **Failure modes and monitoring:**

**System signals:** I track requests per second, p50 and p99 latency per stage, error rate, queue depth, batch size, GPU use, cache hit rate, throttled requests and the degraded share. Each signal is split by region, tenant and release.

**Model signals:**

- **Input drift:** I compare language mix, text length and unknown-token rate with a reference week, using the population stability index.
- **Output drift:** I compare class shares and the confidence histogram for each tenant. A real event can also move them, so an alert starts a check and does not start a rollback.
- **Quality:** People label 2,000 random texts per day. At 85 percent accuracy, the standard error is sqrt(0.85 x 0.15 / 2,000) = 0.8 points, so one day has a 95 percent margin of about 1.6 points. A week of 14,000 labels narrows that margin to about 0.6 points. A comparison of two such periods has a margin about 1.4 times wider.
- **Calibration:** I compute the expected calibration error each week on the same labels.

| Failure | How it shows | Response |
|---|---|---|
| Tokenizer and model do not match | Class shares jump right after a release. | The parity test blocks it, and the policy rolls back. |
| Cache goes down | The hit rate falls to zero and GPU load rises. | The GPUs have room for it. Lookups time out quickly. |
| One tenant sends a flood | Throttles rise for that tenant. | Its token bucket limits it, and others keep their share. |
| Retry storm after a short outage | Requests rise while successes stay flat. | Clients use jitter and a retry budget, and the gateway sheds load. |
| New slang or a new show title changes meaning | Human agreement falls slowly on recent text. | Targeted sampling finds it, and a retrain follows. |
| Log queue is full | Queue lag and the dropped-record count rise. | The service drops logs and keeps answering. An alert fires. |
| Labels drift between annotators | Agreement on repeated test items falls. | The guideline is updated and the items are labeled again. |

**Alert policy:** Latency, errors and the degraded share page an engineer. Drift and calibration open a ticket for the model owner.

## **Follow-ups:**

1. **How do you split the system into components?** There are six main parts. They are the gateway, the stateless service, the cache, the model servers, the asynchronous log path, and the offline training path. The release registry connects the last part to the servers.
2. **How do you collect logs, features and labels?** The service sends one record per request to a durable queue. Metadata goes to the log, and a small masked sample goes to the labeling tool. All of them join on `request_id`. The input text is the feature, so storing the preprocessing version makes the features reproducible.
3. **How do you know the model is good without labels?** You do not know it directly. Drift and confidence only show that something changed. The daily random label sample gives the real number.
4. **How do you handle personal data and retention?** Mask before inference, store a small sample, limit access and delete on a schedule. The data model table lists the period for each store.
5. **The p99 is twice the target. What do you check?** Compare the time in each stage first. Queue time points to too few GPUs or batches that are too large. Model time points to long texts, so group texts of similar length to reduce padding.
6. **What changes at ten times the load?** The GPU count grows about ten times, to 300, so cost becomes the main issue. I would send easy texts to the linear model and only uncertain ones to the encoder. A test must show that this cascade keeps quality on the hard slices.
7. **How do you add a language?** Collect a gold test set for it first. Check the current multilingual model on that set, and enable the language only when it passes the same gates.
8. **What if a caller wants the sentiment of a whole campaign?** Aggregate the class probabilities over many texts. Use the measured confusion matrix to correct the shares, because classifier errors bias a simple count.
9. **How would the Ads team use this?** It could summarize comments about a campaign or help judge if an ad fits the mood of nearby text. The second use affects delivery, so it needs its own labels and its own A/B test.

## **What a strong answer shows at each level:**

The report states no level, so these are general expectations.

- **Mid level (about L4):** The candidate draws a working request path with a gateway, a cache, a model server and logs. They pick a sensible model and baseline, and they can explain a canary.
- **Senior (about L5):** The candidate does the capacity arithmetic, includes the release in the cache key and separates a canary from an A/B test. They design the fallback order, and they raise skew, calibration and privacy without being asked.
- **Staff (about L6):** The candidate starts from the callers' decisions and defines what an error costs. They treat the release as a contract between teams, plan for the loss of a region, and explain how labels stay unbiased for years. They also say what they would leave out of the first version.

**Common mistakes:** Weak answers talk only about the model, or only about boxes. Others treat a high softmax score as a true probability, or return "neutral" when the system fails.
