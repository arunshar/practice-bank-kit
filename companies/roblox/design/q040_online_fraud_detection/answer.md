# q040: Online fraud detection pipeline, answer

**Short version:** Use two lanes that share the same features, rules and model. A synchronous lane gives risky actions, such as trades and payouts, a verdict within 100 ms. An asynchronous lane reads every action from a log and scores the interesting ones within 5 seconds. Suspicious events merge into one case per account or ring. Automatic steps handle most cases, and a ranked queue gives reviewers the ones where their time prevents the most loss.

**Plan for a 60 minute round:** Spend 5 minutes on scope, 5 on scale, 10 on the API and data, 15 on the architecture, 20 on two deep dives, and 5 on failures. The report names no deep dive. The tags suggest streaming features and ranking.

## **Clarify:**

I would ask these questions and state a default for each one.

| Question | Default |
|---|---|
| Which kinds of fraud matter? | Account takeover, stolen payment methods, and laundering through trades and payouts |
| Must an action wait for the verdict? | Only for actions that are hard to undo, about 1% of traffic |
| What does "near real time" mean? | 100 ms at p99 for waiting actions, and 5 seconds at p99 for the rest |
| What does "escalate" mean? | A challenge, a hold, or a human review case |
| Which mistake costs more? | It depends on the action, so each action type gets its own thresholds |
| How many reviewers exist? | 200 people who each close 80 cases a day |

**Functional requirements:** ingest actions, compute fresh features, score, decide, act, open and rank cases, collect outcomes, and support appeals.

**Non-functional requirements:**

- No accepted event is lost, and a duplicate never counts twice.
- A failure in fraud scoring must not stop people from playing.
- Every decision can be explained later from stored evidence.
- Rules can change within minutes, without a deploy.

## **Scale:**

All inputs are practice assumptions, not Roblox figures.

**Events:** 100M users x 50 actions = 5 billion events a day. That is 5,000,000,000 / 86,400 = about 57,900 per second on average. The 4x peak is about 231,000 per second, so I size for 250,000.

**Log:** At 1 KB per event, the peak is 250 MB/s in. One day is 5 TB. Seven days with 3 copies is 5 x 7 x 3 = 105 TB.

**Partitions:** At 10 MB/s per partition, bandwidth needs 25 partitions. Processing is the tighter limit. If one task handles 2,000 events per second, I need 250,000 / 2,000 = 125 tasks. I create 256 partitions to leave room.

**Synchronous lane:** 1% of 5 billion is 50 million a day, or about 580 per second. The 4x peak is about 2,300. A popular item release can burst far higher, so I size for 10,000 per second.

**Asynchronous scoring:** A cheap filter passes about 5% of events to the full scorer. That is 250,000 x 5% = 12,500 per second.

**Feature store load:** Each event updates about 4 entities (account, device, IP address, counterparty), which is up to 1,000,000 writes per second. Scoring reads 4 entities for 22,500 requests per second, which is 90,000 reads. The total is about 1.09 million operations per second. With 20 primary shards, each one handles about 55,000. A load test must confirm that a shard can do this.

**Feature memory:** 100M accounts x 2 KB = 200 GB, and 50M devices and IPs x 1 KB = 50 GB. That is 250 GB, or 500 GB with one replica. Each of the 40 nodes holds 12.5 GB of data.

**Duplicate check:** Remembering 5 billion event ids for a day at about 40 bytes each takes 200 GB. Spread over 125 stream tasks, that is 1.6 GB per task, which fits in local disk-backed state.

**Model compute:** At 1 ms of CPU per score, 22,500 scores per second need 22.5 cores. At 50% use, that is 45 cores. The model is cheap, and the features are the expensive part.

**Review:** 200 x 80 = 16,000 cases a day. If 0.1% of 100M accounts look suspicious each day, there are 100,000 candidates. Automatic steps must therefore resolve at least 84,000 of them. **This gap is the reason that ranking matters.**

## **API:**

**Synchronous check, called by the trade, payment, payout and login services:**

```text
POST /v1/decisions
{ action_id, type: "trade", account_id, counterparty_id, device_id,
  value_robux, occurred_at, context: {...} }

200 { decision: "ALLOW" | "CHALLENGE" | "HOLD" | "BLOCK",
      decision_id, reason_codes: ["NEW_DEVICE_HIGH_VALUE"], expires_at }
```

`action_id` is the idempotency key. A retry with the same `action_id` and body returns the stored decision. A retry with a different body returns 409. The caller sets a 100 ms deadline and has a written fallback for each action type.

**Asynchronous events:** Services publish to the `user-actions` topic through a transactional outbox, so a committed action always produces its event.

**Case and enforcement APIs, for internal tools only:**

```text
POST /v1/cases/lease                       { queue: "payouts" }, leases the top case to one reviewer
POST /v1/cases/{id}/verdict                { verdict, reason, case_version }
POST /v1/enforcements                      { enforcement_id, target, type, ttl, evidence_ref }
POST /v1/enforcements/{id}/reverse         { reason }
POST /v1/appeals                           { enforcement_id, message }
```

The user sees a general message. Detailed reason codes stay internal because they would teach attackers which rule fired.

## **Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| Action event | `event_id`, partitioned by `account_id` | type, device, IP token, counterparty, value, event time, schema version | Partitioned log for 7 days, then object storage |
| Online feature | `f:{entity_type}:{entity_id}` | window counts and sums, known devices, updated time | In-memory key-value store with replicas |
| Decision | `action_id` | score, decision, rule ids, model version, feature snapshot | Durable key-value store |
| Case | `case_id` | subject, status, priority, amount at stake, version, lease | Relational database |
| Case evidence | `(case_id, event_id)` | score, reasons | Relational database |
| Enforcement | `enforcement_id` | target, type, start, expiry, actor, reversal | Relational database plus an audit log |
| Label | `(subject_id, source, observed_at)` | outcome, event time, confidence | Data lake |

**One open case per subject:** A partial unique index on `subject_id` where the status is open stops two workers from opening two cases. A second signal adds evidence to the open case.

**Feature snapshot:** The decision record stores the feature values that the model saw. This gives reviewers their evidence, and it gives training the exact serving values.

**Privacy:** IP addresses and device ids become keyed hashes. Raw payment data stays with the payment system. Access to cases is logged.

## **Architecture:**

```text
 trade / payment / payout / login            all other services
        |  sync, 100 ms                              |
        v                                            |
 +------------------+   features   +--------------+  |
 | Decision service |<------------>| Online       |  |
 | rules + model    |              | feature store|  |
 +------------------+              +--------------+  |
   |  |  decision stored                 ^           |
   |  +-----------------+                | writes    |
   | verdict to caller  |                |           v
   v                    v         +-------------------------+
 caller acts     [decisions log]  | Event log, by account   |
                        |         +-------------------------+
                        |            |            |
                        |            v            v
                        |     stream features   filter -> async scorer
                        |                                 |
                        +---------------+-----------------+
                                        v
                               Case builder (merge, link)
                                |                  |
                       auto step (challenge,   ranked review queue
                       hold, expiry)               |
                                |                  v
                                +-------->  verdicts, appeals
                                                   |
 event log -> data lake -> point-in-time join <----+---- chargebacks
                                |
                       train -> evaluate -> shadow -> canary -> registry
                                                                  |
                                      decision service and async scorer
```

**Synchronous path:**

1. The trade service calls the decision service before it commits the trade.
2. The service reads up to four entities in one batch and applies the hard rules.
3. The model scores the request, and the policy turns the score into a decision.
4. The service stores the decision under `action_id` and replies.
5. On `HOLD`, the trade stays pending. The items do not move until a challenge or a review clears it.

**Latency budget:** I plan 10 ms for the network, 10 for features, 5 for rules, 10 for the model and 15 for the decision write. That is 50 ms, which leaves 50 ms for slow tails.

**Asynchronous path:** The stream job updates the features. A cheap filter selects events that touch money, credentials, new devices or unusual counts. The full scorer handles those. An action that already has a synchronous verdict is not scored again, and its stored decision reaches the case builder through the decisions log. A random 0.1% of the skipped events is also scored, which shows how much fraud the filter misses.

## **Deep dives:**

### 1. Streaming features

**Windows:** I keep counts and sums over 1 minute, 1 hour, 24 hours and 30 days. Each window is a ring of small buckets, so old data drops out without a scan.

**Several keys per event:** The log is partitioned by account, but device and IP counts need another grouping. The stream job sends a small record to each entity key and aggregates there.

**Duplicates:** The job remembers each `event_id` for 24 hours in its keyed state. This check runs first, on the account key, before the event fans out to the other keys.

**Correct after a crash:** State and log offsets are saved in the same checkpoint. The job writes the full value of a counter, such as `count_1h = 7`, and never sends "add 1". After a restart, a value may move back for a moment, and then it catches up. A blind increment would count the replay twice.

**Late events:** Windows use event time and accept events up to 10 minutes late. Later events go only to the data lake.

**The lag gap:** An attacker can empty an account in the seconds before the stream catches up. For a few hard limits, the synchronous lane updates its own counter atomically during the request:

```text
reserve(account, action_id, amount):          # one atomic script on one shard
    if action_id already reserved: return the earlier result
    if used_24h + amount > limit:  return HOLD
    used_24h += amount
    remember action_id with its expiry
    return OK
```

Here `used_24h` is the sum of 24 hourly buckets, so old spending drops out as time passes. If the action is cancelled, the caller releases the reservation. This counter is a risk limit. The wallet ledger remains the source of truth for money.

### 2. Rules, the model and the decision

**Framing:** The task is binary classification for each action. The model predicts the chance that the action is later confirmed as fraud. I train one model per fraud family, because a takeover and a stolen card leave different signals.

**Labels:** They come from chargebacks, confirmed account recoveries, reviewer verdicts and successful appeals.

- **Delay:** Chargebacks can arrive weeks later. I treat an action as clean only after a 60 day wait.
- **Bias:** A blocked action never shows its true outcome. I let a small random share of low-value blocked actions through under a loss cap, and I weight them by one over their release chance.
- **Noise:** Each label stores its source and confidence. Two reviewers judge a small sample, and I track how often they agree.

**Features:**

- **Account:** The account's age, its recent changes to credentials, and its usual spending.
- **Velocity:** Actions, distinct recipients and failed payments in each window.
- **Device and network:** The number of accounts on the device, and whether the device is new for this account.
- **Relationship:** Past contact between the two sides, and how one-sided the trade is.
- **Content of the action:** The value compared with this account's own history.

Training joins use only values known at the time of the action. The stored snapshots make this simple, and new features are rebuilt from the event log.

**Baseline and model:** The baseline is a set of rules, followed by logistic regression. The main model is gradient boosted trees, because the features are tabular, the scores are fast, and the feature effects can be explained. A sequence model over recent actions is a later step. It ships only if it adds enough recall to pay for its latency.

**Rare positives:** I keep every fraud row and a share `b` of the clean rows. This inflates the scores, so I correct them with `p = b*s / (b*s + 1 - s)`. With `b = 0.01` and `s = 0.5`, the true estimate is about 0.0099. I then check calibration on data that was not sampled.

**From score to decision:** Let `L` be the loss from allowing fraud and `C` the cost of stopping an honest user. Stopping is better when `p*L > (1-p)*C`, which means `p > C / (C + L)`.

| Action | L | C | Act above |
|---|---:|---:|---:|
| Card purchase | $35 | $5 | 0.125 |
| Payout | $500 | $20 | 0.038 |

The dollar values are examples. A challenge costs an honest user less than a block, so it gets a lower threshold than a block does.

**Why a challenge comes before a block:** Suppose 0.1% of the 50M risky actions are fraud, which is 50,000 a day. With 80% recall, we catch 40,000. With a false positive rate of 0.2%, we also flag 49.95M x 0.002 = 99,900 honest actions. Precision is 40,000 / 139,900, or about 29%. Most flagged actions are honest, so a direct block would hurt many people.

**Rules still matter:** Rules handle known attacks within minutes, and they enforce legal or policy limits. Each rule has an owner, a version and an expiry date.

### 3. Escalation and ranking

**Merge first:** The case builder adds each suspicious event to the open case for that account. Without this step, one attack would fill the queue with hundreds of rows.

**Priority:** I rank by the expected loss that one reviewer minute can prevent.

```text
priority = p_fraud * preventable_loss / expected_review_minutes
```

| Case | p | Preventable loss | Minutes | Priority |
|---|---:|---:|---:|---:|
| Trade ring | 0.35 | $3,000 | 20 | 52.5 |
| Payout | 0.60 | $400 | 8 | 30.0 |
| Small purchase | 0.95 | $10 | 4 | 2.4 |

The small purchase has the highest score and the lowest priority. An automatic step should handle it.

**Limits on the formula:** Cases that involve harm to a person go to a separate urgent queue, because money does not measure that harm. A held honest user is waiting, so each hold has a deadline and rises in the queue as it approaches. I reserve about 5% of review time for random cases, which gives unbiased labels.

**Leases:** `POST /v1/cases/lease` gives a reviewer the case for 15 minutes. It is a POST because a lease changes state, and a cache or a prefetch must never take a case. The verdict carries `case_version`, so an old tab cannot overwrite a newer verdict.

**Enforcement:** Each step has its own id, so a retry applies it once. Holds expire by themselves. The strongest penalties need a person, and every step can be reversed.

### 4. Rings of accounts

One account may look normal while twenty accounts share a device and send items to one collector. An hourly job builds a graph with edges for shared devices, shared payment tokens and one-sided trades. It finds connected groups and writes `ring_id`, group size and group risk to the feature store.

A school IP address could join thousands of honest accounts. I ignore nodes with very high degree, I use IP only as weak evidence, and I require two kinds of links before a group counts. For urgent cases, a small online lookup checks one hop from the current account.

### 5. Hot keys

A shared IP or a popular item can receive a large share of the events. I split a hot entity into 16 sub-keys, count in each one, and merge the partial counts every second. Exact counts are not needed there, because "over 10,000" already carries the signal. Distinct counts use a HyperLogLog sketch, which has a small known error.

### 6. Evaluation

**Offline:** I split by time and also keep linked accounts on one side of the split. The metrics are precision-recall AUC, recall at a fixed false positive rate, value-weighted recall and calibration. Accuracy is useless here, because a model that always says "clean" would score 99.9%.

**Online:** The main metric is fraud loss per unit of transaction value. Guardrails are the challenge rate, the challenge pass rate, appeals won, completed purchases and latency.

**Rollout:** A new model first runs in shadow and its decisions are only logged. It then takes 1%, 10% and 50% of accounts. I assign whole linked groups to one arm, because attackers move toward the weaker arm. Final loss numbers wait for mature labels.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Two lanes | Only 1% of actions wait | Two paths to operate | One lane is enough if every action is a payment |
| Shared rules and model package | Both lanes agree | Releases are coupled | Split them if the lanes need very different models |
| Trees before deep models | Fast, cheap and explainable | Weaker on long sequences | Add a sequence model when shadow tests show clear gains |
| Hold instead of block | Honest users can recover | Pending state in every caller | Block when a hard rule or law requires it |
| At-least-once with idempotent writes | Simple and safe to replay | Values may move back briefly | Money ledgers need stricter transactions |
| Filter before the full scorer | Cuts scoring load by 95% | Misses some fraud | Raise the share if the 0.1% sample finds misses |
| Rank by loss per minute | Best use of reviewers | Small victims may wait | Add quotas per fraud type |

## **Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Decision service is down or slow | Low-value purchases pass under a strict local cap. Payouts and large trades are held. |
| Feature store shard is lost | A replica takes over. The model gets explicit "missing" values, and risky actions use tighter rules. |
| Stream job falls behind | The feature age is sent with each read. Above 60 seconds, the policy uses the synchronous limits and tighter thresholds. |
| A bad rule blocks many honest users | Each rule has a limit on actions per minute. Crossing it disables the rule and pages its owner. A bulk reversal uses the rule id. |
| Bad model | The registry keeps the last good version in memory, so a rollback is a pointer change. |
| Poison event | After three failures, it goes to a dead-letter topic and the partition continues. |
| Review queue overflows | Low-priority holds get an automatic challenge or expire under policy. |
| Region is lost | Traffic moves to another region. Limits are temporarily tighter there, because counters may be a few seconds old. |

**Metrics:** I watch the delay from event to decision, feature age, log lag, error and fallback rates, decisions by type, score drift, missing features, queue age, and appeals won.

**Alerts:** I page when payouts use the fallback, when p99 delay passes 5 seconds, when the block rate doubles against the same hour last week, or when a rule reaches its limit. Drift alone opens a ticket, because it may have a harmless cause.

**Feedback loops:** The model shapes its own labels, because reviewers mostly see what it flags. The random review sample and the capped release of blocked actions both correct for this.

**Safety and fairness:** I compare false positive rates by region, language, account age and device type. I do not use protected traits as features. Younger users get plain messages and an easy recovery path.

## **Follow-ups:**

1. **Fraud finishes before the counters update:** The synchronous lane reserves against a few hard limits with an atomic update. Large trades and payouts also have a settlement delay, so a late signal can still stop them.
2. **Scoring is down:** Each caller has a written fallback. Small purchases continue under a cap, and actions that cannot be undone are held.
3. **Labels arrive late:** I train on mature data and use fast signals, such as reviewer verdicts, for monitoring and recent examples. Rules cover new attacks until labels exist.
4. **Hot key:** I split the key into sub-keys, merge every second, and use approximate counts.
5. **Rings:** The hourly graph job links accounts through devices, payment tokens and trades. It ignores very common nodes.
6. **Safe rollout:** I backtest on last month, run in shadow, and then ramp by linked group. A rule needs an expected action count before it can go live.
7. **Queue is ten times too long:** I first check for one new attack or one bad rule, since either can cause most of the growth. Then I merge cases, automate the low-stake tier and raise the review threshold. I hire last.
8. **Replay last week:** A second job reads the 7 day log, or object storage for older data, and writes to a separate feature version. I compare it and then switch. Enforcement is off during a replay, so old events cannot punish anyone twice.
9. **Several regions:** Each account has a home region that owns its limits and synchronous decisions. Events copy to a central lake for training and graph work. Data residency rules decide which fields may leave.
10. **Attackers adapt:** I watch score mass just below each threshold, falling rule hit rates and new clusters in the random sample. I keep some thresholds private and slightly random, and I retrain weekly or after a drift alarm.

## **What a strong answer shows at each level:**

- **Mid level (about IC3):** The candidate draws a working event log, feature store, scorer and case queue. They handle duplicates and explain why some actions must wait.
- **Senior (about IC4):** The candidate does the arithmetic, separates the two lanes, and defines a fallback for each action. They explain delayed labels, the base-rate problem and the ranking formula without hints.
- **Staff (about IC5 and above):** The candidate starts from loss and honest-user harm. They see that review capacity limits the system, close the feedback loop, plan for adapting attackers, and give key layouts and partition choices. They also say what to build first.

The level names come from the reports, and this mapping is my own estimate.

**First version to build:** Start with the event log, ten rules, the synchronous check for payouts and one review queue. It produces the labels that the model needs.

**Common mistakes:** Some candidates block every action on a heavy model. Others stop at the score and never design the escalation, which is half of the prompt. Many report accuracy on a rare class.
