# j056: Account takeover prediction system, full answer

**Short version:** Score each login and each sensitive action with a calibrated gradient-boosted tree model over point-in-time identity, device, velocity and session features. A separate policy layer turns the probability and the money at risk into allow, step-up, hold or revoke. The hard parts are rare and late labels, outcomes that our own challenges change, and attackers who adapt.

**Plan for the 50 minutes:** The report gives three blocks of about 20, 15 and 15 minutes, and it has no separate slot for clarification. I fit the clarification into the first block.

| Block | Minutes | Content |
|---|---|---|
| Model | 20 | 5 for clarification and framing, 3 for labels, 5 for features and preparation, 4 for the model and its metrics, 3 for the split and the class imbalance |
| System | 15 | 3 for scale and the API, 5 for the architecture, 4 for latency and late data, 3 for live model updates and monitoring |
| Business value | 15 | 5 for proof of impact, 5 for the cost of blocking a real user, 3 for later improvements, 2 for questions |

The serving part carries a lot of weight, so I do not let the model block run long.

All volumes, costs and rates below are assumptions for the exercise. Say so aloud.

## **Clarify:**

I would ask these questions first, because each answer changes the design.

1. **Whose account is it?** I assume a merchant dashboard account. The attacker wants to change the payout bank account, issue refunds or copy an API key.
2. **What is a takeover?** An unauthorized party used valid access. That covers phishing, reused passwords, stolen session cookies, SIM swaps, support impersonation and former employees who kept access.
3. **When do we decide?** We decide at login and again before each sensitive action. A stolen cookie skips login, so a login-only design misses it.
4. **What can we do with a score?** We can allow, ask for step-up, hold the action, or revoke sessions. Without an action, a score has no value.
5. **Which error costs more?** A missed takeover can lose a merchant's payouts. A false hold can stop an honest business from getting paid. The cost depends on the action and the balance.
6. **What are the limits?** I assume p99 of 100 ms at login, 150 ms at sensitive actions, and 200 human reviews per day.

**Framing:** This is a rare-event binary classification problem at the decision-event level. The output is `P(session is controlled by an unauthorized party | everything known at time t)`. The word "predict" could also mean a forecast of which accounts will be attacked next month. I would confirm the meaning, and I would offer that forecast as a second, daily batch model that drives passkey enrollment.

**Functional requirements:**

- Return a score, an action and reason codes for each decision event.
- Let analysts review holds, record a verdict and undo a decision.
- Replay any past decision with the exact features, model and policy used.

**Non-functional requirements:**

- Meet the latency targets with 99.99% availability on the decision path.
- Keep good-user challenges at login under 0.5%. Mandatory step-up on sensitive actions has its own budget, because the user expects a check there.
- Limit who can read sensitive signals, and how long we store them.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Decision events per day | 3.0M logins + 0.5M sensitive actions | 3.5M |
| Average rate | 3.5M / 86,400 s | about 41 per second |
| Normal peak | 41 x 10 | about 410 per second |
| Attack peak | planning target for credential stuffing | 5,000 per second |
| Raw session events | 3M sessions x 200 events | 600M per day, about 6,900 per second |
| Raw storage | 600M x 1 KB | 600 GB per day, or 54 TB for 90 days before compression |
| Online user profiles | 7.5M x 4 KB | 30 GB |
| Online device profiles | 30M x 0.5 KB | 15 GB |
| Replicated online store | (30 + 15) GB x 2 copies | 90 GB |
| Confirmed takeovers | 500 per month / 30 | about 17 per day |
| Positive decision events | 16.7 takeovers x about 4 events | about 67 per day |
| Event base rate | 67 / 3.5M | about 1 in 52,000 |
| Two years of positives | 500 x 24 | 12,000 takeovers |
| Two years of events | 3.5M x 730 | 2.6 billion |
| Training negatives at a 1% sample | 2.6B x 0.01 | about 26 million |

**What the numbers mean:** Compute is easy, because 5,000 small tree-model calls per second fit on a modest fleet. The base rate is the real difficulty. A model that always says "safe" is right 99.998% of the time, so accuracy is useless here.

A 0.5% challenge rate on 3M logins means 15,000 challenges per day. If those challenges catch 80% of 17 takeovers, we challenge about 1,100 sessions for each takeover we catch. That is fine for a two-second passkey prompt. It would be unacceptable for an account freeze. This is why the policy needs several actions of different strength.

## **API:**

```text
POST /v1/risk/decisions
  idempotency_key, event_type, event_time
  account_id, user_id, session_id, device_id
  context: {ip, user_agent, auth_method}
  action:  {type, amount, currency, destination_token}
->
  decision_id
  action: ALLOW | STEP_UP | HOLD | REVOKE
  allowed_factors: [passkey, totp]
  expires_at
  model_version, policy_version
  degraded: true | false

POST /v1/risk/decisions/{decision_id}/outcome
  {type: step_up_passed | step_up_failed | abandoned | action_completed}

POST /v1/risk/labels
  {account_id, takeover_start, takeover_end, verdict, source, reviewer_id}
```

- The caller enforces the decision on the server. A browser must never be trusted to skip a challenge.
- A decision is bound to one session and one exact action, and it expires in a few minutes. An attacker cannot reuse an approval for a different bank account.
- A retry with the same idempotency key returns the first decision.
- The score and detailed reasons go to internal users only. The end user sees a plain message, because precise reasons would teach attackers.

## **Data model:**

| Table | Key | Main fields |
|---|---|---|
| `events` | event_id | account, user, session, device, type, event_time, ingest_time, payload |
| `decisions` | decision_id | feature snapshot, score, model and policy version, action, action probability, degraded flag |
| `outcomes` | decision_id, type | step-up result, completion, time |
| `cases` | case_id | account, priority, status, analyst, verdict, notes |
| `labels` | label_id | account, takeover interval, verdict, source, confidence, label_time, superseded_by |
| `online_features` | entity, feature group | values, last update, time to live |
| `edges` | entity pair | shared device, IP range or payout destination, first and last seen |

- `decisions` is append-only. It stores the features that were served, so training does not need to guess them later.
- `labels` is also append-only. A corrected verdict adds a new row that supersedes the old one.
- Each label has a takeover interval. All events of the attacker inside that interval are positive, and the owner's own events in the same period are excluded or marked separately.
- `action probability` records how likely the policy was to choose this action. Off-policy evaluation needs it.
- Personal fields are tokenized. Raw IP addresses and device details get a short retention period.

## **Architecture:**

```text
 Dashboard / API gateway
     |  login or sensitive action
     v
 +------------------+   parallel reads   +---------------------+
 | Risk decision    |------------------->| Online feature store|
 | service          |                    | user, device, graph |
 |  1 hard rules    |                    +----------^----------+
 |  2 GBDT score    |                               |
 |  3 calibration   |                    +----------+----------+
 |  4 cost policy   |                    | Stream processor    |
 +---+---------+----+                    | windows, velocity   |
     |         |                         +----------^----------+
     |         | decision + feature snapshot        |
     |         v                                    |
     |    +--------------------- event log ---------+
     |    |                                         ^
     v    v                                         | session events
 allow / step-up / hold / revoke                    |
     |    |                                   web, auth, payouts
     |    v
     |  Warehouse --> point-in-time join --> train --> evaluate
     |    ^                                              |
     |    | labels                                       v
     +->Review queue + recovery team          registry, shadow, canary
```

**Decision path:** The service loads features in parallel, runs hard rules, scores the model, calibrates the score and applies the policy. It then returns the action and writes the decision to a durable local log that feeds the event log.

**Latency plan at login:** I give 10 ms to the network, 30 ms to parallel feature reads, 5 ms to the model, 5 ms to the policy and 10 ms to logging. That totals 60 ms and leaves 40 ms of slack under the 100 ms target. Feature reads time out at 30 ms, and a late feature is marked missing.

**Learning path:** Labels arrive over days and weeks. A daily job joins them to the logged feature snapshots. A new model passes offline checks, runs in shadow, takes a small share of traffic and then rolls out.

## **Deep dives:**

### 1. Labels

| Signal | Use | Weakness |
|---|---|---|
| Recovery team confirms a takeover | strong positive | arrives late and misses silent cases |
| Analyst confirms during a hold | strong positive or negative | covers only cases we chose to review |
| Payout reversal tied to a changed bank account | strong positive after review | mixes with merchant fraud |
| Failed or abandoned step-up | weak signal | honest users also fail and give up |
| Passed step-up with a passkey | weak negative | a stolen live session may follow |
| 90 days with no report | mature negative | some takeovers are never reported |

- **Delay:** I train on events that are at least 90 days old for final negatives. Confirmed positives enter as soon as they arrive. For recent weeks, I use a delay model or lower weights, because "no report yet" does not mean "safe".
- **Wrong claims:** A merchant may claim a takeover to escape a loss. The recovery team needs evidence such as device history before a claim becomes a strong label.
- **Unit of counting:** One takeover creates many events. I weight events so that each takeover has equal total weight, and I report recall per takeover.
- **Audit sample:** Analysts also review a small random sample of allowed sensitive actions. At this base rate, the sample finds few takeovers. It mainly checks label quality and exposes blind spots, so I would stratify it toward middle scores and weight it back.

### 2. Features

| Group | Examples |
|---|---|
| Identity history | new device for this user, days since last login, usual hours and countries, factor type used |
| Network | hosting provider or proxy flag, impossible travel speed, ASN never seen for this account |
| Velocity | failed logins per user, IP range, device and ASN over 1 minute, 1 hour and 1 day |
| Attack context | distinct users tried per IP range, login success ratio, password found in a known breach list |
| Account changes | recent change of email, phone, password or factor, and minutes since that change |
| Session behavior | first page visited, time from login to bank settings, API key page views, action order |
| Money at risk | balance, next payout amount, size of the refund compared with history |
| Graph | device or payout destination shared with a confirmed takeover, as known at time t |

- **Best signal:** Combinations carry most of the value. A new device is common. A new device, then an email change, then a bank change within ten minutes is rare.
- **Point-in-time rule:** Every feature uses only data that had arrived by the decision time. A graph edge to a confirmed takeover counts only after that confirmation existed.
- **Leakage check:** Fields such as "account locked" or "case opened" come from our own response. I remove them from the features or freeze them at decision time.
- **Money at risk:** I keep the amount mostly in the policy. The model may use an amount relative to history, because an unusual size is evidence.

### 3. Data preparation

- **Missing values:** I separate three cases, because they mean different things. The user has no history, the field does not apply to this event, or the feature read failed. Gradient-boosted trees accept missing values, so I keep them missing and add a flag for the reason. For logistic regression I fill in the median of the training data and keep the same flag.
- **Scaling:** Trees do not need it. Logistic regression does, and so does any method that measures distance, such as SMOTE. I take the logarithm of amounts and counts, because they have long tails.
- **Relative values:** A refund of $5,000 means little alone. I divide it by the account's own typical refund, and I add the number of logins per hour compared with the account's usual rate.
- **Time of day:** I use the local hour and its distance from the user's usual hours. Hour 23 and hour 0 are neighbors, so a plain number would be wrong for a linear model.
- **Categories:** Login method and event type have few values, so one column per value works. ASN and device model have thousands of values. I replace each one with a smoothed takeover rate that uses earlier data only, and I group rare values together.
- **One package:** Medians, scales and encodings are fitted on the training fold only. They ship with the model as one versioned package, so training and serving apply the same steps.
- **Duplicates:** I remove repeated events that share an event id, because client retries create them. Duplicate features are a second problem. Failed logins over 1 hour and over 24 hours carry almost the same signal. They make linear weights unstable, split the importance between them in trees, and add cost to every online read. I group features by correlation, keep one or two per group, and remove a group when recall does not change without it.

### 4. Model and baseline

1. **Baseline A:** Hard rules, for example "new device and new bank account within one hour". Rules are easy to explain and give the number to beat.
2. **Baseline B:** Logistic regression on about 30 features. It is quick to debug.
3. **Main model:** Gradient-boosted trees. They suit mixed tabular data, handle missing values, train quickly and score in a few milliseconds on a CPU.
4. **Later addition:** A small sequence encoder over session events. It produces an embedding that the tree model reads. I would add it only if it raises recall at the same challenge rate.
5. **Unsupervised signal:** An anomaly score against the account's own history and its peer group. It feeds the main model and the review queue. It never blocks on its own, because unusual behavior is often honest.

**Overfitting:** Two years hold only 12,000 takeovers, and many belong to the same campaigns. I limit tree depth, require a minimum number of takeovers in each leaf, and stop training when a later time window stops improving. I also require that risk never falls when a count such as failed logins rises. A model that looks good only on campaigns that it has seen is overfitted, so I test it on campaigns that I held out.

**Calibration:** I fit isotonic or Platt calibration on a later, unsampled time window, for logins and sensitive actions separately. The policy multiplies probability by dollars, so a well-ranked but badly calibrated score would choose wrong actions.

### 5. Splitting and sampling when takeovers are rare

This is the reported follow-up, so I prepare it as its own answer.

**The split comes first:**

1. **Time split:** The model trains on older events and is tested on newer ones, as in production. A gap between them lets labels mature.
2. **Account groups:** Each account stays on one side of the split. Otherwise the model can memorize an account, its devices and its attacker. I assign accounts to five groups by a hash of the account id. For each group, I train on the earlier events of the other four groups and score the later events of this group. Every account in the test window then gets a score from a model that never saw it.
3. **Real class ratio:** Validation and test keep the ratio that production sees. Precision, challenge rate and calibration depend on it. A test set with equal classes would give numbers that production never reaches.

**Sampling of the training data:** This comes second. Two years hold about 48,000 positive events (12,000 takeovers x 4) and 2.6 billion negatives.

| Technique | What it does | When I use it | Weakness |
|---|---|---|---|
| Stratified sampling of negatives | Keeps every positive and a sample of negatives from each stratum, such as event type, country and login method | Default. It reduces 2.6 billion negatives to about 26 million and keeps rare kinds of honest behavior | Scores are no longer probabilities until they are corrected |
| Stratified split | Gives each fold a similar share of takeovers and attack types | When I assign account groups to folds | Time order limits it, because I cannot move a takeover to another month |
| Class weights | Makes each positive count more in the loss | Default together with sampling | Large weights make a few positives dominate |
| Random oversampling | Repeats positives | When the training tool has no weights | Close to class weights in effect, and it can overfit to the copied rows |
| SMOTE | Creates a new positive on the line between a positive and one of its nearest positive neighbors | As an experiment on numeric features, kept only if recall on real data improves | A point between two attack campaigns may describe a session that cannot exist. It needs scaled numbers and no missing values, and categories need a special version |

I start with stratified sampling of negatives and class weights. The ratio in the sample is still about 540 negatives for each positive, and boosted trees can work with that when positives carry more weight.

**Why I resample after the split, and only on the training fold:** Suppose that I copy each positive until it appears 10 times, and then split the rows at random into 80% and 20%. A copy in the validation part has nine siblings. The chance that none of them is in the training part is 0.2^9, which is about 1 in 2 million. So nearly every validation positive was already seen in training, and recall looks far too good. SMOTE leaks in the same way, because a synthetic row is a mix of two real ones. The validation and test data must also keep the real class ratio, so I never resample them.

**Correct the scores afterwards:** Keeping 1% of the negatives multiplies the odds by 100. For example, a sampled score of 0.90 has odds of 9. The corrected odds are 9 x 0.01 = 0.09, and the true probability is 0.09 / 1.09 = 0.083. A class weight or a repeat count of 5 multiplies the odds by 5 more, so the corrected odds would be 9 x 0.01 / 5 = 0.018. When strata have different sampling rates, I give each kept negative a weight of 1 divided by its rate. SMOTE changes the shape of the positive class, so no simple formula undoes it. In every case I fit the calibration on real, unsampled data as the last step.

### 6. Policy from expected cost

Let `p` be the calibrated probability and `L` the money at risk. These costs are assumed for a bank account change with `L = $20,000`.

| Action | Fixed cost to a good user | Chance the attacker still wins | Expected cost |
|---|---|---|---|
| Allow | $0 | 1.00 | p x L |
| Step-up | $2 | 0.30 | 2 + 0.30 x p x L |
| Hold for review | $60 | 0.05 | 60 + 0.05 x p x L |

- Step-up beats allow when `p > 2 / (0.70 x 20,000)`, which is about 0.00014.
- Hold beats step-up when `p > 58 / (0.25 x 20,000)`, which is 0.0116.

Suppose there are 30,000 bank changes per day and 10 come from takeovers. The base rate is 10 / 30,000 = 0.00033, which is already above the first threshold. So step-up on every bank change at this size costs less than allowing them all, even with no model. A model could exempt the changes that it scores below 0.00014. I would still keep the step-up mandatory, because a probability that small is hard to calibrate and the saving is only $2 per exempted change. The model then decides who also gets a hold. A strong answer finds this kind of fixed control, because it does not depend on model quality.

**Step-up quality:**

- A passkey resists phishing. An SMS code does not, and a SIM swap defeats it.
- The challenge never goes to an email or phone that changed in the last 7 days.
- Every bank change sends a notice to both the old and the new contact.
- A new payout destination also gets a cooling period. Time is a strong defense, because a payout that has not left can be stopped.

**Policy constraints:** The review queue is ranked by expected loss avoided per analyst minute, up to 200 cases per day. The policy lives in versioned configuration, so an operator can tighten it without shipping a model.

### 7. Offline evaluation

- **Split:** I use the time split with account groups from deep dive 5. I also hold out attack campaigns, because one campaign hits many accounts and could appear in both sets.
- **Main metrics:** Takeover recall at a 0.5% login challenge rate, dollars saved at 200 reviews per day, and precision of holds. The first one is recall at a nearly fixed false-positive rate, because almost all challenged logins are honest.
- **Supporting metrics:** Area under the precision-recall curve on unsampled data, calibration error by score band, and time from first attacker event to detection. ROC AUC looks high even for weak models at this base rate, so I do not use it to decide.
- **Slices:** I compare country, account age, account size, login method, attack type, and users on shared networks.
- **Uncertainty:** Two months of test data hold 1,000 takeovers. With that many, a recall of 0.80 has a 95% interval of about plus or minus 2.5 points. A slice with 50 takeovers has about plus or minus 11 points, so I would not claim a win there.

### 8. Online evaluation

1. **Shadow:** The new model scores live traffic with no effect. I check latency, missing features and score agreement.
2. **Canary:** It controls 1%, then 5%, then 25% of accounts. The unit is the account, so one merchant never sees two policies.
3. **Experiment:** The two arms are the old policy and the new policy. I never run an arm without protection.

**Primary metric:** Dollars lost to takeover per active account are the goal, but they have a heavy tail. The share of takeovers that end in a loss is less noisy, so I use it as the main test metric. It has one weakness. A policy that finds more takeovers also changes the number it divides by. I therefore also compare the count of takeovers with a loss per 100,000 accounts in each arm, and I want both to fall.

**Sample size:** Assume the loss share falls from 40% to 30%, with 80% power and 5% significance. Each arm needs about `7.84 x (0.24 + 0.21) / 0.01`, which is 353 takeovers. With 250 per arm each month, that takes about 1.4 months plus label maturity. Attacks come in campaigns, so outcomes are correlated and the real test takes longer.

**Guardrails:** Challenge rate, step-up abandonment, failed good logins, delayed honest payouts, support contacts and p99 latency.

### 9. Serving under load, late data and live updates

- **Real time or batch:** The decision must be made in real time, because the attacker acts within minutes. Slow facts such as the usual countries and hours of a user are computed in a daily batch and stored online. Velocity counts come from a stream.
- **Capacity:** One score takes about 5 ms of CPU, so one core handles about 200 scores per second. The attack peak of 5,000 per second needs 25 cores. I plan for 50% use and run about 50 cores over at least three zones, so the loss of one zone is not an outage.
- **Fast under load:** Feature reads run in parallel with a strict timeout. The service sheds optional work first, such as the sequence embedding. The model never sees attempts that the edge has already refused.
- **Late data:** Each event carries the time at which it happened and the time at which it arrived. Velocity windows use the first one and accept late events for a few minutes. Every online feature stores its last update time. The age of a feature is an input to the model, and a feature that is too old is treated as missing. Training uses only values that had arrived by the decision time, so it sees the same delays as serving.
- **Update of the live model:** The new model loads beside the old one in every server and scores a set of saved requests. The server compares the scores with the expected ones. Then a configuration change moves a share of accounts to the new version. Model, data preparation and calibration move together as one release. The policy keeps its own version, and each decision record stores both. The old version stays loaded, so a rollback is also only a configuration change.
- **Quality and speed together:** Every release dashboard shows p99 latency, timeouts and missing features beside challenge rate, precision of holds and matured recall. A slow feature store lowers recall with no error in the model, so I read the two groups side by side.

### 10. Business value

**Proof of impact:** I tie each claim to a number that a leader already follows.

| Claim | Measure | Caution |
|---|---|---|
| Fewer hacked accounts hurt merchants | Takeovers with a loss per 100,000 accounts, and dollars lost | Attacks come in waves, so I compare with a control arm and not with last month |
| Users trust the platform more | Support contacts about security, retention of merchants after an incident, share of users who enroll a passkey, and a short survey | Each one moves slowly and has other causes |
| Honest users are not disturbed | Challenges per good login, abandonment, delay of honest payouts | An average can hide one group that is challenged every day |

**Missed takeover against blocked real user:** I use the assumed costs from deep dive 6 with $20,000 at risk.

- A missed takeover costs up to $20,000. It also brings recovery work and may end the relationship with the merchant.
- A wrong hold costs $60 in review time and delay. A hold stops about 95% of the loss, so one correct hold saves $19,000. That pays for about 316 wrong holds.
- Holding beats allowing when `p > 60 / 19,000`, which is about 0.0032.
- A harsher action needs a higher score. Suppose that freezing a real merchant costs $2,000 in lost sales and lost goodwill. Freezing with the same effect then beats allowing only when `p > 2,000 / 19,000`, which is about 0.105.
- The threshold is therefore the cost of a wrong action divided by the loss that a right action prevents. When a cost changes, the threshold moves, and the model stays the same.

A blocked real user also has costs that are hard to price. A shop cannot pay its staff, a traveler is locked out far from home, and people learn to ignore security messages. For this reason I prefer a passkey prompt to a block, and I give every user a quick way back in.

**Later improvements:** First, I move users to passkeys, because that removes most password attacks. Second, I share the risk signal with payouts, refunds and support tools, which all face the same attacker. Third, I offer merchants a security page with their recent sessions and alerts. Fourth, I extend the system to API keys and consumer accounts. Fifth, I add the graph and sequence features if their measured gain supports the cost.

### 11. Feedback loops

- **Our actions hide outcomes:** When a hold stops a takeover, no loss follows. If nobody confirms the case, training may record it as safe. Each hold therefore needs a verdict, and stopped cases with no verdict are marked unknown.
- **Selective labels:** We learn most about the sessions we challenge. I log action probabilities and randomize only between safe choices. Near the step-up threshold, a small share is randomly challenged or allowed on low-value actions. At high risk, I randomize between step-up and hold, and never allow.
- **Analyst bias:** Some audit cases are shown without the score, so analysts do not simply agree with the model.
- **Attackers adapt:** I retrain weekly, keep fast rules for new attack patterns, and favor signals that cost attackers money to fake, such as a passkey or a long device history.

### 12. Safety, privacy and fairness

- Travelers, users behind shared networks, and people with assistive technology can look unusual. I track false challenge rates for these groups where we have lawful signals, and each one gets a quick way to pass.
- No model score closes an account permanently. A person reviews strong actions, and the owner has an appeal path that does not depend on the stolen contact details.
- An attacker could trigger locks on purpose to hurt a merchant. Failed attempts therefore slow down the source and never lock out a known good device.
- Behavioral and device data serve security only. Access is logged, and legal review covers retention and automated decisions in each region.

## **Trade-offs:**

| Choice | Alternative | Why I choose it | What I give up |
|---|---|---|---|
| Score at login and at sensitive actions | Login only | Stolen cookies skip login | More calls and more integration work |
| Trees first | Deep sequence model first | Few positives, fast serving, easier debugging | Some signal in raw event order |
| Step-up as the default response | Block | Most flagged sessions are honest | A phished user may help the attacker pass |
| Synchronous decision | Score after the action | Money may leave before a late score | Latency and an availability dependency |
| Global model with account features | One model per account | Most accounts have little history | Some fit for very large merchants |
| Policy separate from the model | Model outputs an action | Costs and budgets change often | Two versions to track |
| 90-day label maturity | 30 days | Fewer hidden positives among negatives | Slower view of new attacks |

## **Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Feature store is slow or down | Score with request features and mark the decision as degraded. The model is trained with randomly missing groups, so it can handle this. |
| Model service is down | Run local rules. Login continues, and bank changes always need step-up. |
| Step-up provider is down | Offer another strong factor. Hold a bank change until one works. |
| Event stream is late | Velocity counts go stale. Watch lag, and use counters at the edge for login attempts. |
| Bad model release | Roll back to the previous version by configuration within minutes. |
| Label pipeline breaks | Stop automatic retraining and alert the owner. |
| Review queue is full | Rank by expected loss, keep the riskiest holds, and send the rest to step-up. |

**What I monitor:**

- **Within minutes:** Latency, errors, missing feature rate, score distribution, action rates, login failure ratio and attempts per network.
- **Within days:** Step-up pass rate, abandonment, analyst precision, feature drift, and differences between served and recomputed features.
- **Within months:** Recall, calibration and dollars lost by weekly cohort, using matured labels only.

A drop in alerts is ambiguous. It can mean fewer attacks or a blind model. I compare it with recovery cases, simulated attacks from the security team, and the audit sample.

## **Follow-ups:**

The numbers match the list in question.md.

1. **How do you split and sample when takeovers are rare?** I split by time, and no account appears on both sides. The validation and test sets have the class ratio of production. In the training fold, I keep all positives, take a stratified sample of negatives and use class weights. Oversampling is close to class weights, and SMOTE is an experiment that must win on real data. I correct the odds and calibrate at the end.
2. **Why resample only after the split?** Copies or mixtures of one takeover would land on both sides, so the model would be tested on rows it has seen. Resampling the test data would also change the class ratio, and then precision and calibration would describe a world that does not exist.
3. **What does a missed takeover cost against a blocked real user?** With $20,000 at risk, one correct hold pays for about 316 wrong ones at $60 each. The threshold is the cost of a wrong action divided by the loss that a right action prevents, so a harsh action needs a much higher score.
4. **How do you handle labels that arrive weeks later?** I store a takeover interval and a label time. Positives enter at once, and negatives wait 90 days. Reports on recent weeks are marked provisional.
5. **How do you train when challenges changed the outcomes?** I log the action and its probability, get verdicts on holds, treat unverified stops as unknown, and randomize between safe actions. Importance weights then correct for selection, but only where both actions had a real chance.
6. **How do you score a new account?** I use device, network and peer-group features, and I mark history as missing. The policy also starts strict on payout destination changes for the first weeks.
7. **What happens in the first ten minutes of credential stuffing?** The edge limits attempts per network and device. Velocity features rise within seconds, and the challenge rate goes up for affected traffic. An alert on the login failure ratio pages the on-call engineer. Any successful login from the attacking networks gets its sessions revoked and a password reset. The model needs no retraining for this.
8. **What works when attackers know the signals?** Phishing-resistant factors, binding a session to its device, cooling periods and notices to old contacts still work, because they do not depend on secrecy.
9. **How do you prove that losses fell?** I run an account-level experiment against the old policy, and I use the loss share per takeover as the main metric. I check it against the count of loss-making takeovers per account, because better detection alone can lower the share. I report dollars with an interval beside it.
10. **What if the feature store or the model is down?** Login falls back to rules. Bank changes keep mandatory step-up. Each such decision is marked as degraded and reviewed later.
11. **How do you protect unusual but honest users?** I measure false challenges per group, accept passkeys as a quick pass, and remember a device after a strong step-up. A known device never skips step-up for a bank change.

**Practice variants:**

1. **Consumer variant:** The action is a purchase, so the budget is tighter and the loss per event is smaller. The model shares features with card fraud detection, but the label stays separate.
2. **API key variant:** There is no person to challenge. I model each key's normal networks, endpoints and call rate. The actions are to limit the key, restrict its permissions, or alert the owner and rotate it.
3. **Thirty-day forecast variant:** A daily batch model ranks accounts by weak factors, breached passwords, dormant admins and value. Its output is a hardening list. I measure it with recall in the top 1% of accounts and by a randomized prompt to enroll a passkey.

## **What a strong answer shows at each level:**

The report states no level, so these bars are coaching estimates.

- **Mid level:** The candidate defines the label and the decision point, prepares numeric and categorical features, and picks a sensible tree model. The candidate avoids accuracy as a metric, explains oversampling, SMOTE and stratified sampling, resamples only the training fold, and draws both the online and the training path.
- **Senior:** The candidate also handles late labels, point-in-time features, account-level splits, sampling correction, calibration and a safe update of the live model. Thresholds come from costs and the review budget, and the fallback differs by action.
- **Staff:** The candidate leads the scoping of a vague prompt and finds controls that beat any model, such as mandatory step-up and cooling periods. The candidate also covers selective labels, safe experiments, attacker response, ownership across teams and a staged plan.

**Staged plan:** In the first month, ship mandatory step-up, notices, logging and rules. In the second and third months, run the tree model in shadow and then as a canary. After that, add graph features and the sequence encoder if the measured gain supports them.
