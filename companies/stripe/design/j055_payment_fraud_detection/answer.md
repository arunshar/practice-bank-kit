# j055: Design a payment fraud detection system, design answer

**Short version:** I put a risk service on the payment path, before authorization. It reads fresh features, runs a calibrated tree model, applies rules and picks the action with the lowest expected cost. Every decision is stored once and logged with the exact features it used. Disputes come back weeks later, join that log and train the next model. A small random control group keeps the labels honest.

**Plan for 60 minutes:** I would spend 6 minutes on questions, 5 on scale, 14 on the architecture and request path, 15 on the model and labels, 12 on deep dives, and 8 on failures and follow-ups. The report stresses architecture and scaling, so I draw the full diagram before I discuss model types.

**How to run the whiteboard part:** The reported interviewer guides this part, so I treat the diagram as shared work. I say one assumption, draw one box and name the store behind it. After each path I stop and ask which part the interviewer wants to open. I follow that choice, even when it changes my plan. Silence for ten minutes followed by a finished drawing would waste the help.

All traffic, cost and rate numbers below are interview assumptions. I would say so aloud and ask for the real ones.

**Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Which fraud do we target? | Payments made without the cardholder's permission | Merchant fraud and account takeover have other labels and other actions. |
| When do we decide? | Before authorization | A blocked payment then never reaches the issuer. |
| What can we do? | Allow, challenge, review or block | A yes or no model wastes the challenge option. |
| How fast must we answer? | p99 of 100 ms on the server | This limits feature reads and model size. |
| Who pays for a mistake? | The merchant usually loses the goods, the refund and a dispute fee | This cost sets the threshold. |
| When do we learn the truth? | Mostly within 60 days, sometimes about 120 | This shapes training, tests and monitoring. |
| What happens if we are down? | Payments continue under a simpler policy | Blocking all payments would hurt every merchant at once. |

**Success in one line:** Reduce fraud loss in dollars, subject to limits on good payments blocked, latency and merchant harm.

**Scale:**

**Traffic:**

- 500,000,000 attempts / 86,400 seconds = 5,787 attempts per second on average.
- 5,787 x 5 = 28,935 at peak, so I design for 30,000 per second.

**Feature reads and writes at peak:**

- Each attempt reads 8 keys: card, email, device, IP address, customer, merchant, card and merchant pair, and issuer range.
- 30,000 x 8 = 240,000 key reads per second.
- Each attempt creates two events, the attempt and its outcome, and each event updates 8 keys. That is 30,000 x 2 x 8 = 480,000 writes per second.
- Four urgent counters are also updated inside the request. That is 30,000 x 4 = 120,000 writes per second.
- The total is 840,000 operations per second. With 16 primary shards, each handles 52,500. I assume a shard can do about 100,000 simple operations, so this leaves headroom.

**Feature memory:**

- 1.2 billion live keys x 300 bytes = 360 GB.
- 360 GB / 16 shards = 22.5 GB per primary. One replica each gives 32 nodes and 720 GB in total.
- Writes set the shard count here, and memory does not.

**Model compute:**

- I budget 3 ms of CPU per attempt for feature assembly, trees and rules.
- 30,000 x 0.003 = 90 busy cores. At 50% use that is 180 cores.
- The service must survive the loss of one zone in three, so I deploy 180 x 3 / 2 = 270 cores. No GPU is needed.

**Event stream:**

- Payment events are 60,000 per second x 2 KB = 120 MB per second.
- Decision logs are 30,000 per second x 3 KB = 90 MB per second.
- The total is 210 MB per second. At 5 MB per second per partition I need 42 partitions, and I create 64 across the topics.

**Decision log storage:**

- 500 million x 3 KB = 1.5 TB per day before compression, or about 548 TB per year.
- If columnar compression gives 4 to 1, one year is about 137 TB in object storage.

**Training data:**

- 90 days hold 45 billion attempts. At 0.1% fraud, at most 45 million are positive. Fewer carry a label, because blocked payments have no outcome and recent disputes have not arrived. I size for the upper limit.
- I keep all positives and 1% of the negatives, which is about 450 million rows. The set has at most about 495 million rows.
- 300 features x 4 bytes = 1.2 KB per row, so the set is about 594 GB. That fits a modest distributed training job.

**Why accuracy is useless here:**

- Suppose recall is 70% and the false positive rate is 0.1%.
- There are 500,000 frauds per day, so 350,000 are caught.
- There are 499.5 million good attempts, so 499,500 are flagged by mistake.
- Precision is 350,000 / 849,500 = 41%. A tiny false positive rate still harms more good customers than the number of thieves it stops.

**Review capacity:**

- If staff reviewed 0.02% of attempts, that would be 100,000 cases per day. At 5 minutes each it needs 8,333 hours per day, which is over 1,000 people.
- The platform team therefore reviews a sample of 2,000 cases, which takes about 167 hours per day. Merchants work their own review queues.

**API:**

The payment service calls one internal endpoint.

```text
POST /v1/risk_evaluations
Idempotency-Key: <payment_attempt_id>
{
  "payment_attempt_id": "pa_1",
  "merchant_id": "m_1",
  "amount_minor": 10000, "currency": "usd",
  "card_fingerprint": "fp_1", "issuer_range": "r_1",
  "email_hash": "e_1", "device_id": "d_1", "ip": "192.0.2.10",
  "occurred_at": "2026-01-05T10:00:00Z"
}

200
{
  "evaluation_id": "re_1",
  "action": "challenge",
  "score": 0.12,
  "reason_codes": ["card_velocity_high", "country_mismatch"],
  "model_version": "gbdt_41", "policy_version": "pol_88",
  "degraded": false
}
```

Merchants get a smaller public surface.

| Call | Purpose |
|---|---|
| `GET /v1/risk_evaluations/{id}` | Read the action and the reason codes that merchants may see. |
| `GET /v1/reviews?limit=50&starting_after=rv_9` | List open reviews with a cursor, so new rows do not shift pages. |
| `POST /v1/reviews/{id}/resolve` | Approve or refund, with an idempotency key. |
| `POST /v1/risk_rules` | Create a merchant rule. It starts in test mode and shows how many past payments it would hit. |

**Errors and versions:** The same key with a different body returns 409. A bad field returns 400 with the field name. Rate limits return 429. The API version is pinned per merchant, and new fields are only added. The public response hides exact feature values, because a thief can also open a merchant account.

**Data model:**

| Store | Key | Main fields | Consistency |
|---|---|---|---|
| Decisions (replicated key-value store) | payment_attempt_id | request hash, action, score, model and policy versions | Conditional insert, so the first decision wins |
| Decision log (object storage, append-only) | evaluation_id, date | full feature values, raw score, rule hits, group assignment, action probability | Eventual, at least once, deduplicated by id |
| Online features (in-memory store) | entity type and id | time buckets, counts, sums, last seen | Seconds of lag, except urgent counters |
| Outcomes (append-only) | payment id, event id | authorization result, refund, early fraud warning, dispute, dispute result, event time and arrival time | Append-only |
| Rules and policies | merchant id, version | expression, action, author, state | Strong, and cached in each server |
| Model registry | model version | artifact hash, feature list, training data version, metrics, approval | Strong |

**Money stays elsewhere:** The payment service owns the payment state and the ledger owns the balances. The risk service only gives advice about an attempt, so its own failure can never move money twice.

**Currencies:** I keep the original amount in minor units with its currency. I also store a normalized amount with the exchange rate that was used. Some currencies have no minor unit, so the code must not divide by 100 everywhere.

**Architecture:**

```text
 merchant checkout
        |
        v
 +-----------------+  1 evaluate   +---------------------------------+
 | payment service |-------------->| risk service (stateless)        |
 | owns the state  |<--------------| features > model > rules > act  |
 +-----------------+  4 action     +---------------------------------+
   |         |                        | 2 read       | 3 insert    | log
   | 5 auth  | events                 v              v             v
   v         |                 +------------+  +-----------+  +----------+
 issuer      |                 | online     |  | decisions |  | decision |
             v                 | features   |  | store     |  | log      |
      +--------------+  update +------------+  +-----------+  +----------+
      | event stream |-------------->^                             |
      +--------------+   stream job                                |
             |                                                     |
             v                                                     v
      +--------------+   outcomes, disputes, warnings     +---------------+
      | object store |<-----------------------------------| label joiner  |
      +--------------+                                    +---------------+
             |  point-in-time training set
             v
      +-----------+   +-------------+   +--------+   +--------+   +------+
      | training  |-->| offline gate|-->| shadow |-->| canary |-->| live |
      +-----------+   +-------------+   +--------+   +--------+   +------+
```

**Two stores that the drawing leaves out:** The rules and policies store and the model registry would crowd the picture. The risk service loads both at startup and after each change, and it keeps them in memory. I name them aloud when I draw the risk service.

**The three paths to draw from memory:** Practice these in 10 minutes, and label every store.

1. **Request path:** payment service, then risk service, then [online features], then model, rules and action, then [decisions store], then back to the payment service. A copy goes to the [decision log].
2. **Streaming path:** payment events, then [event stream], then the stream job that updates the counters in [online features]. The same stream also fills the [object store], so training and serving start from one record of events.
3. **Training path:** the label joiner combines the [decision log] with outcomes and late disputes in the [object store]. The result is a point-in-time training set, then training, the offline gate, the [model registry], shadow, canary and live.

**The path of one payment:**

1. The payment service creates the attempt and calls the risk service with the attempt id.
2. The risk service looks for an earlier decision and reads the features at the same time.
3. It scores the attempt, applies the rules and picks an action.
4. It inserts the decision only if none exists. If another request won, it returns the winner's decision.
5. It sends the full feature snapshot to the log in the background. A disk buffer holds the snapshot if the stream is down.
6. The payment service saves the action with the attempt and then authorizes, challenges or stops.
7. The outcome event updates the counters. Disputes arrive later and become labels.

**Latency budget at p99:**

| Step | Budget |
|---|---|
| Network and authentication | 10 ms |
| Decision lookup and feature read, in parallel | 20 ms |
| Feature assembly | 5 ms |
| Model | 10 ms |
| Rules and policy | 5 ms |
| Decision insert | 15 ms |
| Total | 65 ms, which leaves 35 ms of headroom |

Adding p99 values is a cautious estimate, because the slow cases rarely all happen in one request.

**Walk one payment through two timeouts:**

- **The feature store does not answer:** The risk service stops waiting at 20 ms. It keeps the fields of the request and marks the stored features as missing. The model was trained with missing features, so it still gives a usable score. The urgent counters live in the same store, so velocity checks are blind for this payment. The policy therefore applies tighter amount limits and challenges more often. The answer says `degraded: true`, and the log records which features were missing. After the outage, the stream job catches up from its last saved position and repairs the counters that it owns. The urgent counters have missed the attempts of the outage, and they are right again when their time window has passed.
- **The model does not answer:** The risk service gives the model 10 ms. A late score is useless, and there is no time to try a second model, so the decision uses rules only. The rules hold the block lists, the velocity limits, the amount limits and the merchant's own rules. The decision is stored with the policy version and the degraded flag, so a retry returns the same answer. If the degraded rate stays high after a release, the servers go back to the previous bundle.
- **The whole risk service does not answer:** The payment service stops waiting after its own limit and applies local amount and velocity limits. It saves that action with the attempt.

**The three infrastructure questions, in short:**

| Question | Answer |
|---|---|
| Scalability | The risk service holds no state, so more servers behind the load balancer add capacity. Features are sharded by entity key. The stream and the log grow by partitions. |
| Reliability | Every tier runs in three zones and survives the loss of one. Each feature shard has a replica. Each dependency has a timeout and a simpler fallback, and a bad model rolls back by configuration. |
| Throughput | The peak is 30,000 attempts per second, which needs 840,000 feature operations per second on 16 shards and about 270 cores. All slow work, such as logging, aggregates and training, leaves the request path through the stream. |

**Deep dives:**

**Framing:** This is a binary classification problem with a cost-based decision on top. The model estimates the chance of fraud for one attempt at the moment of decision. The policy layer turns that chance into an action. I keep the two apart, so a merchant can change its risk tolerance without a new model.

**Gathering and cleaning the data:**

- **Sources:** I join payment attempts, authorization results, refunds, early fraud warnings, disputes, merchant records and device signals. Each record keeps the time when it happened and the time when it arrived.
- **One row per attempt:** A retry has the same attempt id, and the stream can repeat an event. I remove duplicates by event id and then check that the attempt id is unique.
- **Same meaning everywhere:** Times are in UTC, amounts are in minor units with a currency, and emails are lowercase before hashing. Test payments and the platform's own checks are removed.
- **Missing values:** A missing device id or postal code can itself be a signal. I keep a flag for it and do not drop the row.
- **Extreme values:** A huge amount is often the fraud, so I keep it. I fix only values that are impossible, such as an amount below zero on a payment.
- **Checks before training:** Each run compares the row count, the missing rate per feature, the value ranges and the share of positives with earlier runs. Training stops when a check fails.
- **Split by time:** The training rows come first, then a gap, then the validation and test rows. Sampling of the negatives happens in the training rows only.

**Labels:**

- **Positive:** A fraud dispute or an issuer's early fraud warning marks the payment as fraud. Other dispute reasons, such as a missing parcel, do not.
- **Negative:** A payment counts as good once 60 days pass with no fraud signal. Later disputes correct the label.
- **Unknown:** A blocked payment has no outcome, and it is never labeled as fraud by default. An authorization that the issuer declined is also unknown.
- **Noise:** Some cardholders dispute payments that they made. I keep the dispute result and give such rows less weight.
- **Versions:** Outcomes are append-only with an arrival time. I can rebuild what we knew on any past day.

**Features:**

| Group | Examples | Freshness |
|---|---|---|
| Payment | normalized amount, currency, hour, product type | In the request |
| Velocity | attempts per card in 1 minute, 1 hour and 1 day, and declines per IP address | Inside the request for four counters, seconds for the rest |
| Mismatch | card country against IP country, new device for a known email | In the request with stored state |
| History | card age on the platform, past disputes, normal amount for this customer | Seconds to hours |
| Merchant | category, age, dispute rate, normal basket size | Daily |
| Network | number of cards that share a device, number of merchants that saw a card today | Seconds to daily |

A platform with many merchants sees the same card in many places. A single merchant lacks that view, so these network features are likely to be among the strongest.

**Training and serving skew:** The training set uses the feature values that were logged at decision time. New features are computed by replaying events with the rule that only events that arrived before the decision may count. A daily job recomputes a sample and compares it with the log.

**Leakage traps:** The authorization result is not known at decision time, so it cannot be a feature of the same attempt. The past dispute rate must use the arrival time of each dispute and not the payment date.

**Model and baseline:**

1. **Rules:** A small set of velocity limits and block lists is the first baseline. It is also the fallback.
2. **Logistic regression:** This shows how much simple learning adds. It is fast and easy to explain.
3. **Gradient boosted trees:** This is my first production choice. The data is tabular, has missing values and holds many interactions. I would start with about 500 trees of depth 6.
4. **Neural model:** I would try embeddings for merchants and issuers, plus a sequence of recent card events. It ships only if it beats the trees on the same time split and fits the budget.

**Imbalance and calibration:** I keep 1% of the negatives, so raw scores are far too high. If `s` is the score on sampled data and `b` is the keep rate, the corrected chance is `p = b*s / (b*s + 1 - s)`. With `s = 0.5` and `b = 0.01`, the result is 0.0099. I then fit a calibration curve on an unsampled, later time window and check it for each large segment.

**A two-minute answer on class imbalance and accuracy:** "About one attempt in a thousand is fraud here. A model that allows everything is 99.9% accurate and stops nothing, so accuracy tells us nothing. The errors also have different prices. A missed fraud costs the goods and a fee, and a false block costs a sale and a customer. I therefore report precision and recall at the threshold that we would use, and I report the whole precision-recall curve when I compare models. I weigh both by amount, because one missed payment of $5,000 hurts more than a hundred payments of $10. For training, I keep every fraud and sample the good payments, because most good rows teach the model little. I do this in the training data only. Validation and test keep the real rate, or the precision would look far too high. Sampling inflates the scores, so I correct them with the keep rate and check the calibration. After that, I do not need a balanced dataset to get a good decision, because the threshold comes from the two costs."

**Choosing the action:** Take a $100 payment. The merchant's margin is $20, the goods cost $80, the dispute fee is $15, and I value the lost goodwill of a blocked good customer at $10.

- Allowing a fraud costs 80 + 15 = $95. Allowing a good payment costs nothing.
- Blocking a good payment costs 20 + 10 = $30. Blocking a fraud costs nothing.
- With only these two actions, block when `95p > 30(1 - p)`, so the threshold is 30 / 125 = 0.24.
- Now add a challenge. Assume 10% of good customers give up, and 10% of thieves pass. Its cost is `3(1 - p) + 9.5p`, which is `3 + 6.5p`.
- A challenge beats allowing when `95p > 3 + 6.5p`, so p is above 0.034.
- Blocking beats a challenge when `30(1 - p) < 3 + 6.5p`, so p is above 0.74.

The final policy allows below 0.034, challenges up to 0.74 and blocks above that. Every number changes with the amount and the merchant, so the policy computes these limits per payment. In many places a successful challenge also moves fraud liability to the issuer. I would confirm the exact rule for each market.

**Rules around the model:** Legal blocks and platform limits come first. Merchant block rules come next, then merchant allow rules, then the model policy. A merchant allow rule cannot override a legal block or a platform limit. All rules that match are logged, even when an earlier one decides.

**Offline metrics:**

- I split by time. I train on older data, leave a gap so that labels mature, and test on a later window.
- The main metrics are the area under the precision-recall curve, recall at a fixed false positive rate, and dollars of fraud caught at a fixed block rate.
- I also weigh precision and recall by amount. Suppose the window has two frauds, one of $10 and one of $990, and we catch only the small one. Recall is 50% by count and 1% by amount, and the second number is the one that the merchant feels.
- I check calibration by country, merchant size, currency and new or known card.
- I replay the full policy and report net cost, since the model score is only a part of the decision.
- Past data only shows outcomes for payments we allowed. I therefore weight the control group and state how uncertain the estimate is.

**Online metrics:**

| Type | Metrics |
|---|---|
| Goal | Fraud loss per dollar processed, after disputes mature |
| Guardrails | False block estimate, checkout conversion, issuer approval rate, challenge completion, p99 latency |
| Early signals | Early fraud warnings, action rates, score distribution, repeat attempts after a block |

**Experiment design:** I assign by a hash of the card fingerprint, so one card does not switch between models. Suppose fraud among allowed attempts is 150,000 / 499 million = 0.03%. To detect a 5% relative change, one arm needs about 16 x 0.0003 / 0.000015^2 = 21 million attempts. A 5% arm collects 25 million in a day, but attempts on one card are related, so I run it for two weeks. The labels then need about 60 more days. I decide on rollout with early signals and confirm with mature disputes.

**Feedback loop:** The system hides its own mistakes, because it never sees the outcome of a blocked payment. I send a random 0.2% of would-be interventions through. With 850,000 interventions per day that is at most 1,700 payments per day, or about 51,000 per month. The limits below make the real number smaller. Each gets a training weight of 1 / 0.002 = 500, and I cap extreme weights. I limit each to $50, and the platform covers the loss. If 41% are fraud, about 700 are fraud. The payments cost at most 700 x $50 = $35,000 per day, and dispute fees of $15 add up to $10,500. The sample only speaks for payments under $50, and I exclude legal blocks and active attacks.

**Card testing attack:** A thief tries thousands of stolen cards with tiny payments. Stream features lag by a second or two, and the attack can finish in that time.

- Four counters are updated inside the request. They count attempts per card, per IP address, per device and per merchant.
- The update script remembers each attempt id for ten minutes, so a retry does not count twice.
- A sudden rise in declines at one merchant raises that merchant's risk state. All its unusual traffic then gets a challenge.
- A popular merchant would overload one counter key. I split that key into 16 parts and accept a slightly old sum.

**Idempotency and retries:** The payment service may time out and ask again. The attempt id is the key, and the first stored decision wins, so a retry never gets a softer answer. A new attempt by the customer has a new id and gets a new score. If the decision store is down, the risk service still answers and marks the result as degraded. The payment service then saves the first answer that it receives, and its own transaction makes that answer final.

**Consistency:** The decision record and the payment state need strong consistency for one attempt. Features do not, because a count that is one second old rarely changes the answer. This split keeps the expensive guarantee on one small write.

**Serving and release:**

1. The registry holds the model, its feature list, its calibration curve and its data version as one bundle.
2. The offline gate checks cost, calibration, segments and latency. It also replays saved requests and compares the scores.
3. The model runs in shadow on live traffic for a few days, and its scores change nothing.
4. The canary takes 1%, then 5%, 25% and 100%. An alert on action rates or latency rolls back at once.
5. Servers keep the previous bundle in memory, so rollback is a configuration change.

**Retraining:** I train a new candidate each week and release only if it passes the gate. New attack patterns move faster than that, so rules and counters cover the first hours.

**Problems after launch and their fixes:**

| Problem | How it shows | Fix |
|---|---|---|
| Thieves change their method | Early fraud warnings rise in one segment while the scores stay low | A temporary rule on the same day, then new features and a retrained model |
| The model ages slowly | Recall on mature weeks falls, and feature distributions move | The weekly candidate, with the same gate as every release |
| A source field changes its meaning | One feature jumps in value or in missing rate | A schema check at the event stream, and the old feature value until the field is fixed |
| Scores no longer match real rates | The reliability curve bends, although the order of the scores is still good | A new calibration curve on a recent window, without a new model |
| One merchant group is blocked too often | The false block estimate differs between segments | A check of that segment in the gate, and a threshold for the group |
| The system trains on its own decisions | Offline results improve, and online results do not | The random control group and its training weights |

**Growth:** The risk service has no local state, so it grows with more servers. Features shard by entity key. The stream and the log add partitions. At ten times the traffic, I would first batch the feature reads, cache merchant features in each server and drop features that add little.

**More regions:** Each payment is scored in its home region with local features. Card and device summaries are copied between regions with a few seconds of delay. Where the law limits data movement, I share only what is allowed and accept a weaker network signal.

**Safety, privacy and compliance:**

- **Card data:** A separate vault holds card numbers. The risk system receives a fingerprint made with a secret key, because a plain hash of a card number can be guessed. This design aims to reduce PCI scope, and the assessor decides the final scope.
- **Merchant checks:** Identity checks at onboarding (KYC) feed merchant features. They do not replace payment scoring.
- **Fairness:** Country and issuer can stand in for protected groups. I compare false block rates by region and look for features that add harm without catching fraud.
- **Appeals:** Merchants and customers need a way to contest a block. The legal team should confirm the rules on automated decisions in each market.
- **Access:** Every read of raw signals is logged. Personal fields expire under a retention rule, and the audit record keeps only what is required.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Score before authorization | Blocks fraud early and protects the issuer relationship | Adds latency, and the issuer's answer is not yet known |
| Boosted trees first | Fast, strong on tabular data, explainable | Weaker on raw event sequences |
| One global model with merchant features | New merchants benefit from shared patterns | A few unusual merchants need their own threshold |
| Logged features for training | No skew between training and serving | New features need a replay job and storage |
| Four counters in the request | Sees an attack within one request | Adds 120,000 writes per second at peak |
| Random control group | Honest labels and honest metrics | A known and capped fraud cost |
| Degrade to simple rules | Payments continue in an outage | More fraud passes for a short time |

**Failure modes and monitoring:**

| Failure | What the system does | Signal |
|---|---|---|
| Feature store is slow | Stops waiting at 20 ms, uses default values and a model that was trained with missing features | Missing feature rate |
| Model cannot load or score | Uses the previous bundle, then the rules | Degraded decision rate |
| Whole risk service is down | Payment service applies local amount and velocity limits, and challenges risky payments | Timeout rate by caller |
| Stream lags | Request counters still work, and the lag is a visible feature | Consumer lag and feature age |
| Events are repeated | The stream job drops event ids it has seen | Duplicate rate |
| A bad rule blocks good payments | Test mode, a limit on the block share, and one-click disable | Block rate by rule and merchant |
| Fraud pattern changes | Alert, temporary rule, then retraining | Score drift, early warnings, dispute rate by payment week |
| Label feed breaks | Training stops, and the last good model stays | Dispute count against forecast |

**A trap in monitoring:** The dispute rate of the last two weeks always looks low, because the disputes have not arrived. I plot disputes by payment week and compare each week with older weeks at the same age.

**Paging:** I page on availability, latency, the degraded rate and sudden moves in the block rate. I send slow drift to a daily review.

**Follow-ups:**

The guide reports the first three topics for Stripe design rounds in general. The rest are practice questions that this bank adds.

- **How would you move the feature store without downtime?** I write to both stores, backfill the old keys and read the new store in shadow. I compare values and scores until the difference stays under a set limit. I then move reads by percentage and keep the old store for rollback.
- **How do you keep an audit trail?** The decision log is append-only and holds the inputs, versions, rules and action. A correction is a new record that points to the old one. I can replay any decision with the stored bundle.
- **Where does the ledger fit?** A refund or a dispute posts to the ledger through the payment service. The risk system reads those events and never writes balances.
- **What about a new merchant?** The global model uses the category, country and onboarding signals. The merchant starts with default thresholds and a volume limit, and both relax as good history grows.
- **How do you explain a block?** I compute the top feature contributions for blocked and reviewed payments. I map them to a fixed list of reason codes. Support staff see more detail than merchants do.
- **How would account takeover differ?** The unit becomes a login or a session. The features cover device change, password reset and unusual actions. The action is a new login check or a hold on payouts. The feature platform, decision log and release process stay the same.
- **When would you use a graph model?** I first add simple counts, such as cards per device. I would train a graph model offline and serve its embeddings daily if rings of linked accounts still escape.

**What a strong answer shows at each level:**

The report gives no level, so these bars are coaching judgments.

- **Mid level:** The candidate draws a working path from payment to decision. The candidate picks a sensible model, avoids accuracy as a metric and knows that labels are late.
- **Senior:** The candidate also names every data store, explains what happens on a timeout, does the capacity arithmetic, prevents training and serving skew, sets thresholds from cost and handles retries. The candidate names the bias from blocked payments without a hint.
- **Staff:** The candidate also sets the order of delivery, the cost of the control group, the failure policy and the ownership lines between risk, payments and ledger. The candidate says which numbers would change the design.
