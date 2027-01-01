# u142 answer: Fraud detection for a payments platform

**Short version:** A risk service answers before the bank is asked. It reads fresh features, scores the payment with calibrated boosted trees, and applies hard rules around the score. It then picks the action with the lowest expected cost. Each transaction gets one stored decision. Disputes arrive weeks later, join the log of served features, and train the next model. A small random group of payments passes without action, so that the labels stay honest.

**Opening point:** "I first want to fix the actions and the time limit. A model that only says yes or no wastes the option of an extra check."

**Plan for 60 minutes:** I would use 6 minutes for questions, 5 for arithmetic, and 5 for one diagram with both paths. I would use 14 for data and labels, 12 for the model and its metrics, 12 for serving and reliability, and 6 for life after the launch.

All traffic, rates and money values are assumptions. I say so aloud and ask for the real ones.

**Clarify:**

| Question | Default | Why it matters |
|---|---|---|
| Which fraud is the target? | Payments that the cardholder did not permit | Fake trips and stolen accounts have other labels and other actions. |
| Which actions exist? | Approve, extra check, review, block | The costs of these actions set the limits on the score. |
| When do we decide? | At the request, before a driver is sent | After the trip, the driver must be paid even if the payment fails. |
| How much time do we have? | 100 ms at p99 | It limits feature reads and model size. |
| Who loses money? | The platform loses the payout and a dispute fee | This is the cost of missed fraud. |
| When do we know the truth? | Most disputes arrive within 75 days | It shapes training, tests and monitoring. |
| What happens when the model is down? | Payments continue under simple limits | Blocking every trip would hurt all customers at once. |

**Problem framing:** This is a binary classification with a decision step on top. The model estimates the chance of fraud for one attempt at one moment. A separate policy turns the chance into an action. I keep the two apart, so that the business can change the policy without a new model.

**Goal in one line:** Lower the money lost to fraud, within limits on blocked good customers, delay and complaints.

**Scale:**

**Traffic:** 40,000,000 / 86,400 = 463 attempts per second. Five times that is 2,315, so I design for 3,000.

**Feature store:**

- Each attempt reads 7 keys: account, card, device, IP address, phone or email, pickup area, and the pair of account and card. That is 3,000 x 7 = 21,000 reads per second.
- Each attempt creates two events, which are the attempt and its result. They update 2 x 7 x 3,000 = 42,000 keys per second.
- Four urgent counters are updated inside the request, which adds 12,000 per second. The total is 75,000 operations per second.
- 400 million live keys x 300 bytes = 120 GB. Six primary nodes hold 20 GB each and handle 12,500 operations per second each. Memory sets the node count here.

**Model servers:** I budget 3 ms of CPU for each attempt. That is 3,000 x 0.003 = 9 busy cores, or 18 at 50% use. To survive the loss of one zone in three, I run 27. No GPU is needed.

**Event stream:** 6,000 payment events x 2 KB = 12 MB per second. Decision records are 3,000 x 3 KB = 9 MB per second. Sixteen partitions are enough for 21 MB per second.

**Decision log:** 40 million x 3 KB = 120 GB per day, or about 44 TB per year before compression.

**Training data:** 90 days hold 3.6 billion attempts. At most 3.6 million of them are fraud. I keep all of those and 1% of the rest, which gives about 40 million rows. With 300 features of 4 bytes, this is about 48 GB, so one large machine can train on it.

**Why accuracy misleads:**

- There are 40,000 frauds per day. Suppose the model finds 70% of them, which is 28,000.
- Suppose it also flags 0.1% of the 39.96 million good attempts, which is 39,960.
- Its accuracy is 99.87%. A system that never flags anything has 99.90%.
- Its precision is 28,000 / 67,960 = 41%. More good customers than fraudsters are flagged.

**API:**

```
POST /v1/risk_decisions
  { "transaction_id": "tx-1", "account_id": "a-1", "amount_minor": 3000,
    "currency": "USD", "card_token": "c-1", "device_id": "d-1", "ip": "192.0.2.10",
    "pickup_area": "z-9", "occurred_at": "2026-05-09T10:00:00Z" }
  200 { "decision_id": "dec-1", "action": "extra_check", "score": 0.12,
        "reasons": ["new_device", "many_cards_on_device"],
        "model_version": "gbdt-41", "policy_version": "pol-88", "degraded": false }

GET  /v1/risk_decisions/{decision_id}       support staff and auditors
POST /v1/reviews/{decision_id}/resolve      { "result": "fraud" | "good" }
POST /v1/rules                              new rules start in test mode
```

The `transaction_id` is the idempotency key. A repeated call gets the stored decision. The same ID with different content returns 409.

**Data model:**

| Store | Key | Main fields |
|---|---|---|
| Decisions (replicated key-value store) | transaction_id | content hash, action, score, versions |
| Decision log (object storage, append-only) | decision_id, day | all served feature values, raw score, rule hits, group, chance of the action |
| Online features (in-memory store) | entity type and ID | counts in time buckets, sums, last seen |
| Outcomes (append-only) | transaction_id, event_id | bank result, refund, early fraud notice, dispute, event time, arrival time |
| Rules and policies (relational) | version | expression, limits, author, state |
| Model registry | model version | model file, feature list, calibration, training data version, test results |

The payment service owns the state of the payment, and the ledger owns the balances. The risk service only gives advice, so its failure cannot move money.

**Architecture:**

```
ONLINE PATH
 [Customer app] --> [Payment service] ---6 approved payments---> [Bank]
                       |        ^
                 1 ask |        | 5 action
                       v        |
                 +----------------------------------------+
                 | Risk service (stateless servers)       |
                 | features > model > rules > action      |
                 +----------------------------------------+
                   ^ 2 read          | 4 insert         | log
                   |                 v                  |
     [Online feature store]    [Decisions store]        |
                   ^                                    |
                   | counts                             |
             [Stream job]                               |
                   ^                                    |
                   | payment, trip, login, dispute      |
             [Event stream]                             |
                   |                                    |
-------------------|------------------------------------|-------
OFFLINE LOOP       v                                    v
     [Object storage: raw events, outcomes, decisions with features]
                   |
                   v
     [Label job] --> [Training] --> [Test gate] --> [Model registry]
                                                          |
     [Risk service] <-- all traffic <-- small share <-- shadow
```

**The path of one payment:**

1. The payment service sends the attempt to the risk service.
2. The service looks for an earlier decision and reads the features at the same time.
3. It computes the score, applies the rules and picks an action.
4. It inserts the decision only if none exists. If another call was faster, it returns that decision.
5. The payment service saves the action and carries it out.
6. An approved payment goes to the bank, and only then is a driver sent.

**Time budget at p99:**

| Step | Budget |
|---|---|
| Network and login | 10 ms |
| Earlier decision and features, in parallel | 20 ms |
| Building the features | 5 ms |
| Model | 10 ms |
| Rules and policy | 5 ms |
| Insert of the decision | 15 ms |
| Reserve | 35 ms |
| **Total** | **100 ms** |

**Deep dives:**

**1. Data: collect, clean and prepare**

| Stage | What I do |
|---|---|
| Collect | Take events from payments, trips and orders, logins, devices, refunds and disputes. Each event has an ID, an event time and an arrival time. |
| Remove repeats | Drop an event ID that was already seen. Join several tries for the same trip into one payment, or one angry customer looks like an attack. |
| Check | Test types, ranges and allowed values. Send bad rows to a side table, and stop training when their share jumps. |
| Normalize | Store UTC times, and keep the amount with its currency. Add an amount in one common currency with the rate that was used. |
| Missing values | Keep "missing" apart from zero. A new card with no history differs from a card with zero declines. |
| Extreme values | Use logarithms or ranges for amounts. Do not delete rare large payments, because they can be the fraud. |
| Filter | Remove test accounts and internal trips. |
| Protect | Replace card numbers, emails and phones with tokens before they reach this system. |
| Join | For each decision, use only values that were known at that moment. |

**2. Labels**

- **Fraud:** A fraud dispute or an early fraud notice from the card network marks the payment.
- **Good:** A payment counts as good when 75 days have passed without a fraud signal. A later dispute corrects it.
- **Unknown:** A blocked payment has no result, so I never call it fraud by default. A payment that the bank refused is also unknown.
- **Noise:** Some customers dispute payments that they made. Disputes about quality, such as cold food, do not count as fraud.

**3. The late-label answer**

- **How long to wait:** The assumed curve says 80% of disputes at 45 days and 95% at 75 days. I use payments older than 75 days for calibration and for the final test.
- **The price of waiting:** A model that sees only old data misses new attacks. I therefore add recent payments in training. Early fraud notices and confirmed reviews supply the positives there. A recent payment without a signal gets a lower weight, because its label can still change.
- **What to watch meanwhile:** I watch the score distribution, early fraud notices, the results of extra checks, bank refusals, appeals and a daily review sample.
- **How to avoid leakage:** The bank's answer arrives after the decision, so it cannot be a feature. A count of past disputes must use their arrival dates. The test period starts after the training period, and training uses only the labels that had arrived by the cut-off.

**4. Features**

| Group | Examples | Freshness |
|---|---|---|
| Payment | amount, currency, hour, product | In the request |
| Speed | tries by card, device and IP address in 1 minute, 1 hour and 1 day | In the request for four counters, seconds for the rest |
| Sharing | cards on this device, accounts on this card | Seconds |
| History | amount against the customer's usual amount, account age, past disputes | Seconds to hours |
| Place | distance from usual pickup areas, card country against pickup country | In the request with stored history |
| Trip or order | airport, long trip, high-value goods in an order | In the request |

**Same values in training and serving:** One definition produces the feature in the stream job and in the batch job. Training uses the values that were logged at the decision. For a new feature, I replay old events with their arrival times. A daily job recomputes a sample and reports differences.

**5. Model and baseline**

1. **Rules:** Limits on tries and lists of known bad devices come first. They also serve as the fallback.
2. **Logistic regression:** It shows how much a simple model adds.
3. **Boosted trees:** This is my first production model. The data is a table with missing values and many interactions, and trees handle both well. They also run fast on a CPU.
4. **Later models:** A sequence model can read the last actions of an account. Links between cards and devices can feed a graph model. I add either one only if it beats the trees on the same later time period.

**6. Rare fraud and honest probabilities**

I keep all fraud rows and a share $b$ of the good rows. The model then predicts values that are too high. If $s$ is its output, the corrected value is

$$p = \frac{b s}{b s + 1 - s}$$

With $b = 0.01$ and $s = 0.5$, the result is $p = 0.0099$. Class weights have the same effect. If each fraud row has weight $w$ and I drop no rows, I divide the odds by $w$.

After that, I fit a calibration curve on a later period that was not sampled. I do not start with artificial fraud rows, because they can sit in places where real fraud does not occur.

**7. From a score to an action**

Take a $30 trip. The platform pays the driver $22, so its margin is $8. A dispute costs a fee of $15. I value the lost goodwill of a blocked good customer at $10. All four values are examples.

| Action | Payment is good | Payment is fraud |
|---|---|---|
| Approve | $0 | 22 + 15 = $37 |
| Block | 8 + 10 = $18 | $0 |
| Extra check, if 10% of good customers give up and 10% of fraudsters pass | 0.1 x 18 = $1.80 | 0.1 x 37 = $3.70 |

Let $p$ be the calibrated chance of fraud.

- **Only approve or block:** Block when $37p > 18(1 - p)$, so the limit is $18 / 55 = 0.33$.
- **Extra check against approve:** Its cost is $1.8(1 - p) + 3.7p = 1.8 + 1.9p$. It is cheaper than approving when $p > 1.8 / 35.1 = 0.051$.
- **Block against extra check:** Blocking is cheaper when $18(1 - p) < 1.8 + 1.9p$, so $p > 16.2 / 19.9 = 0.81$.

The policy approves below 0.051, asks for a check up to 0.81 and blocks above that. It computes these limits for each payment, because the amounts change.

**What this saves in the example above:** The model finds 28,000 frauds and flags 39,960 good payments each day.

| Policy for flagged payments | Missed fraud | Cost on flagged payments | Total per day |
|---|---|---|---|
| No system | 40,000 x 37 | $0 | $1,480,000 |
| Block all of them | 12,000 x 37 = $444,000 | 39,960 x 18 = $719,280 | $1,163,280 |
| Extra check for all of them | $444,000 | 39,960 x 1.8 + 28,000 x 3.7 = $175,528 | $619,528 |

With the same model, the extra check costs 47% less than a simple block. I would say this in the interview, because it shows that the action matters as much as the score.

**Manual review:** A person cannot answer while a rider waits at the curb. I use review for large orders that can wait, for linked groups of accounts and for a daily sample.

**Rules around the model:** Legal blocks come first, then limits on tries, then the model policy. Every rule that matches is logged, even when an earlier one decides.

**A human cost:** A blocked rider can be left alone at night. In doubtful cases I prefer an extra check or another payment method over a block.

**8. Learning from blocked payments**

The system hides its own mistakes, because nobody sees the result of a blocked payment. I let a random 2% of would-be actions pass with no action.

- At 67,960 actions per day, that is at most 1,359 payments per day, or about 41,000 per month.
- Each row gets a weight of 1 / 0.02 = 50 in training and in the metrics.
- If 41% of them are fraud, 560 payments lose about $37 each. That costs about $20,720 per day.
- I leave out legal blocks, active attacks and amounts above $40. The sample therefore says nothing about large payments.

The finance team must agree to this cost in advance.

**Offline metrics:**

- **Ranking quality:** The area under the precision-recall curve, and recall at a fixed false positive rate. The curve of true and false positive rates looks good too easily when fraud is rare.
- **Money:** Expected cost under the full policy, and the money value of the fraud that was found.
- **Calibration:** Predicted and real rates by country, product, amount and new or known account.
- **Split:** I train on older payments and test on later ones.

**Online metrics:**

| Type | Metrics |
|---|---|
| Goal | Fraud loss as a share of the money processed, once disputes are complete |
| Limits | Share of good customers who were stopped, completed payments, appeals, p99 delay |
| Early signals | Early fraud notices, action shares, repeat tries after a block |

**Experiment:** I split by account, so that one person does not switch between models. About 0.03% of approved payments are missed fraud. To detect a 5% relative change, one arm needs about 16 x 0.0003 / 0.000015^2 = 21 million payments. An arm with 10% of traffic collects 4 million per day, so it needs more than 5 days. I run it for two weeks to cover weekly patterns. Payments of one account are related, so I compute errors by account. The final answer waits for the disputes.

**Deployment:**

1. The registry stores the model, the feature list, the calibration and the data version as one bundle.
2. The test gate checks cost, calibration, weak segments and speed. It also replays saved requests.
3. In shadow mode, the new model scores live traffic, and its scores change nothing.
4. The new model then takes 1%, 5%, 25% and 100% of traffic. A sudden change in the action shares or in the delay stops it.
5. The old bundle stays in memory, so the way back is one setting.

**Feedback loops and life after the launch:**

| Problem | How I see it | What I do |
|---|---|---|
| Fraudsters adapt | Early notices rise while scores stay low | Add a rule in hours, then train again |
| Input drift, such as a new market | Feature and score distributions move | Find the segment and calibrate again |
| Labels are late | The last weeks look too good | Compare payment weeks at the same age |
| Only approved payments have labels | Estimates differ from the random group | Use the weighted random group |
| Good customers are blocked on a holiday | Appeals and travel features rise | Raise the limit for known accounts |
| A feature breaks without an error | The share of missing or constant values jumps | Turn the feature off, and use a model that was trained with gaps |
| A model gets old | Cost rises at a fixed action share | Train each week, and release only through the gate |

**Scalability and throughput:**

- **Stateless servers:** The risk service keeps no local state, so I add servers for more traffic.
- **Split by key:** Features are spread by entity ID. The stream is split by account.
- **Hot keys:** One IP address of an airport network can be very busy. I split such a counter into 16 parts and add them on read.
- **Fast path:** All feature reads of one attempt go out in one batch. Work that can wait, such as the log, happens after the answer.
- **Too much load:** I drop the optional features first, then use the smaller model, and then the rules. I never queue a payment behind others for seconds.

**Reliability:**

- **Two or more copies:** Servers run in three zones, and each feature node has a replica.
- **Short limits on time:** A feature read stops at 20 ms, and the model continues with missing values.
- **Levels of fallback:** They are the full model, the model with gaps, the rules in the risk service, and local limits inside the payment service.
- **One decision for each transaction:** The stored decision wins, so a retry never gets a softer answer. If the decision store is down, the payment service keeps the first answer that it receives.
- **Saved logs:** A server writes its log to a local disk buffer when the stream is down.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Decide before the bank is asked | No driver is sent for a stopped payment | The bank's answer is not yet known |
| Boosted trees first | Fast, strong on tables, easy to explain | Weaker on raw sequences of actions |
| Extra check as the main action | Most good customers can prove who they are | Some of them give up |
| Logged features for training | Training and serving match | New features need a replay |
| Four counters inside the request | They see an attack within one request | 12,000 more writes per second |
| Random group without action | Honest labels | A known cost in fraud |
| Payments continue in an outage | Customers are not stranded | More fraud passes for a short time |

**Failure modes and monitoring:**

| Failure | Response | Signal |
|---|---|---|
| The feature store is slow | Score with missing values after 20 ms | Share of missing features |
| The model fails to load | Keep the old bundle, then use the rules | Share of degraded decisions |
| The risk service is down | The payment service applies amount and speed limits and asks for checks | Timeouts by caller |
| The stream is late | Counters in the request still work | Age of the newest event |
| A bad rule blocks good customers | Test mode, a cap on the block share and a quick off switch | Block share by rule |
| The dispute feed stops | Stop training and keep the last model | Number of disputes against the forecast |

I page a person for availability, delay, degraded decisions and sudden jumps in the block share. Slow drift goes to a daily review.

**Safety, privacy and fairness:**

- Country, language and area can stand in for protected groups. I compare the share of wrongly stopped customers between groups.
- A customer needs a way to appeal, and the legal team should confirm the rules on automated decisions in each market.
- The public message stays general, because exact reasons teach fraudsters. Support staff see more.
- Raw signals have a time limit for storage, and each read of them is logged.

**Follow-ups:**

1. **Choice of the limit:** I use the cost table in section 7. I then check the result against limits on stopped customers, because goodwill is hard to price.
2. **Late truth:** I wait 75 days for calibration and the final test, use early signals for recent data, and watch fast indicators in the meantime. Section 3 has the full answer.
3. **Blocked payments:** Training only on approved payments teaches the model about the easy cases. The random 2% corrects this, with a weight of 50.
4. **Accuracy of 99.87%:** It is worse than doing nothing, which scores 99.90%. I would report precision, recall at a fixed false positive rate and money.
5. **Equal feature values:** I log what was served and train on it. One definition feeds both paths, and a daily job compares them.
6. **Slow feature store:** Each read stops at 20 ms. The model was trained with gaps, so it still gives a score. The policy asks for more extra checks while the decisions are degraded.
7. **New behavior of fraudsters:** Counters and rules react in minutes to hours. The model follows with the next training run. I keep the exact rule reasons private.
8. **Ten times the traffic:** The feature store then needs 750,000 operations per second. I would split it into more nodes, cache slow features in the servers and remove features that add little. The servers grow in proportion, to about 270 cores.
9. **Explaining a block:** I compute the features that raised the score most and map them to a fixed list of reasons. An auditor can replay the decision, because the log holds the inputs and all versions.

**Answers to the variants:**

- **Many outside merchants:** The model stays shared, and the category, age and dispute rate of a merchant become features. Each merchant sets its own costs, so the policy gives different limits. Outside merchants also need reasons, reviews and rules of their own.
- **Driver and rider who work together:** The unit becomes a pair or a group of accounts. Useful signals are repeated pairs, trips without movement and shared devices. The action is a hold on the payout, which leaves time for a manual review.
- **Stolen account:** The unit becomes a login or a session. Signals are a new device, a changed password and a changed payout method. The action is a new login check.

**Practice tasks that the source names:**

1. Put the online path and the offline loop into one picture, and finish it within 5 minutes.
2. Write the cost function for both kinds of error, and use it to defend a limit.
3. Give the late-label answer aloud: the waiting time, the signals in the meantime and the leakage risks.

**What a strong answer shows at each level:**

The report gives no level, so these rows are coaching judgments.

| Level | What the interviewer should hear |
|---|---|
| L4 | You draw a working path from payment to decision. You choose a sensible model, avoid accuracy as a metric and know that labels arrive late. |
| L5 (Senior) | You do the arithmetic, keep training and serving equal, derive the limits from cost and handle retries. You name the bias from blocked payments without a hint. |
| L6 (Staff) | You compare actions as well as models, price the random group, set the order of fallbacks and draw the line between risk, payments and ledger. |

**Common mistakes:**

- The candidate spends the round on model types and never draws the servers and databases.
- The candidate labels blocked payments as fraud.
- The candidate balances the classes and then uses the raw score as a probability.
- The candidate splits the data at random, so the test contains the same attacks as the training set.
