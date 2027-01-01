# m108: Rank notifications from several sources, design answer

This is a model answer written for the bank. The source gives the task, the pipeline stages, the metrics and the stressed subjects. It gives no numbers, so every number here is an assumption, an illustration or arithmetic from one of them.

**Main idea:** Collect candidates from each source into one pool, and give every candidate a value in one unit. The unit value orders the inbox. For sending, subtract the cost of interruption, and send only when the result beats the value of saving the slot. Then choose the channel.

**The pipeline to draw first:** source retrievers, one shared pool, a ranker with several objectives, a filter for caps and variety, and the choice of the channel. The source expects these five stages.

**Plan for 45 minutes:** Spend 4 minutes on scope, 3 on scale, 8 on the pipeline, 10 on the objective and comparable values, 10 on caps and channels, 6 on labels, models and feedback loops, and 4 on metrics and experiments.

**Clarify:**

I would ask these questions first and state my default for each.

| Question | Default |
|---|---|
| Is this push, the inbox, or both? | Both. One set of predictions orders the inbox and decides what to send. |
| Which channels exist? | Push, the in-app inbox, email and SMS. |
| What does the company want to maximize? | It wants long-term user value plus revenue, with firm limits on opt-outs. |
| May we send nothing? | Yes. Sending nothing is always an option with value 0. |
| Do all system events compete? | Critical ones skip ranking. Tips and suggestions compete. |
| Is there a cap today? | The hard cap is 5 per 24 hours, with at most 1 ad. |
| Can a candidate wait? | Non-critical ones can wait for 15 minutes or until expiry. |

**Framing:** The inbox needs an order, which is a ranking problem. Sending needs a choice. For each user and time, choose one candidate or none. This is a sequential decision, because a push now uses budget and affects how the user reacts later. I would start with calibrated predictions plus a threshold policy, and consider a full reinforcement learning policy only after that works.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Candidates per day | 500M users x 40 | 20B |
| Average arrival rate | 20B / 86,400 s | about 231K per second |
| Peak arrival rate | 231K x 4 | about 926K per second |
| Peak scoring rate | 926K x 2 scorings per candidate | about 1.85M per second |
| Pushes per day | 500M x 4 on average | 2B |
| Peak push rate | 2B / 86,400 x 4 | about 93K per second |
| Inbox opens at peak | 500M x 5 / 86,400 x 4 | about 116K per second |
| CPU cores for scoring | 1.85M / 2,000 per core / 50% utilization | about 1,850 |
| User state | 500M x 1 KB x 3 replicas | 1.5 TB |
| Waiting candidates, upper bound | 20B x 500 B x 3 replicas | 30 TB |
| Training log per day | (2B sent + 1% of 18B unsent) x 2 KB | about 4.4 TB |
| Training log for 90 days | 4.36 TB x 90 | about 392 TB |

The rate of 2,000 candidates per core per second must be measured on the real model. The main lesson is that about 9 in 10 candidates are never pushed, so cheap filters should run before the model. Scoring 50 candidates again at every inbox open would need about 5.8M scorings per second at peak, which is three times the send path. So each candidate keeps its stored predictions, and the inbox only combines them again with the current age.

**API:**

```text
POST /v1/candidates                    producers call this
  candidate_id, user_id, source, type, object_id, created_at, expires_at
  bid_usd, ad_id                       ads only
  -> 202 accepted                      a repeated candidate_id has no effect

Decide(user_id, now)                   internal
  -> send(candidate_id) | wait(until) | none
     plus decision_id, policy_version, propensity, reason

POST /v1/feedback                      clients and the delivery platform
  decision_id, event, event_time       delivered, opened, dismissed, type_off, push_off

GET /v1/inbox?user_id=&cursor=         the ordered inbox, with an ad label where needed
```

A producer cannot send its own priority score. It supplies facts, and the ranker computes the value. This rule stops teams from raising their numbers to win. Critical status comes from an allowlist that the platform owns.

**Data model:**

| Data | Key | Main fields | Store |
|---|---|---|---|
| Candidate pool | user_id, candidate_id | source, type, object, expiry | Sharded key-value store with TTL |
| User budget | user_id | send times in 24 hours, token buckets per source and type, active reservations | Strongly consistent key-value store |
| Settings | user_id | consent, per-type switches, quiet hours, time zone | Database with a cache, updated by events |
| Online features | user_id, or user_id and type | recent opens, dismissals, sends | Low-latency feature store |
| Decision log | decision_id | features used, predictions, propensity, versions, choice | Stream, then a columnar warehouse |
| Outcomes | decision_id, event | event time | Stream, joined with the decision log |

The decision log stores the exact feature values used at serving time. Training reads these values, which prevents training and serving skew.

**Architecture:**

```text
social retriever --+
ad retriever ------+--> intake --> hard filters --> aggregate --> shared pool --> inbox order
product retriever -+   |        consent, safety    duplicates        |            (on open)
system events -----+   |                                             |
                       |                                       trigger: new item,
              critical |                                       good hour, expiry
                       |                                             |
                       |        feature store ------------> scoring service
                       |                                    shared model + heads
                       |                                             |
                       |                                    calibration per type
                       |                                             |
                       |                                    value in one unit
                       |                                             |
                       |                                    policy: slot price,
                       |                                    variety, best or none
                       |                                             |
                       |                                    caps, then channel: push,
                       |                                    email, SMS, inbox only
                       |                                             |
                       |        budget store <--reserve--> final checks
                       v                                             |
                  delivery platform (m096) <-------------------------+
                       |
                       v
      opens, dismissals, opt-outs --> join with decision log --> training,
                                                        calibration, experiments
```

1. The retriever of each source adds candidates. Critical items go directly to delivery.
2. Filters remove candidates that break consent, block or safety rules.
3. Similar items merge, so ten likes on one photo become one candidate.
4. A trigger wakes the user's queue. All waiting candidates are scored together.
5. The policy compares the best candidate with the price of a slot.
6. The service reads the caps and chooses the channel. An item that is not sent stays in the pool, so the inbox can still show it.
7. For push and SMS, the service reserves budget atomically. It checks consent and content again and hands the item to delivery.

**Deep dives:**

### 1. Retrievers, the shared pool and the inbox order

Each source has its own retriever, because the sources find candidates in different ways.

| Source | How candidates are found | Limit per user |
|---|---|---|
| Social | Events from friends and groups, merged by object | 20 |
| Ads | Eligible ads from the ad index, with bids | 20 |
| Product | Templates and rules, such as a new feature or an unfinished task | 20 |
| System | Events on the account, such as a security alert | 20 |

A retriever may use its own light score to fill its limit. That score never leaves the source, because it means something different in each one. The pool therefore holds at most 80 candidates, and a cheap filter keeps 50 for the ranker.

**Inbox order:** The inbox uses the value of section 2 without the interruption cost, because the user has already opened it. Three rules change the plain order:

- The value falls with age, and the speed of the fall depends on the type. A live event loses value within hours, and a friend request keeps its value for days.
- The filter for variety lowers the second item of one type or about one object, so five likes cannot fill the first screen.
- An ad keeps its label, and at most one ad stands among the first five items.

### 2. One objective for several goals

For candidate i, user state x and value weights w, the net value is:

```text
U(i, x) = w_visit  * extra valuable visits
        + w_action * extra meaningful actions
        + w_rev    * extra revenue in dollars
        - w_off    * extra probability of turning push off
        - w_annoy  * extra dismissals and complaints
```

Each "extra" term is the difference between sending and not sending. The weights turn each effect into one value unit. I would define the unit as one extra valuable visit.

This example uses illustrative weights of 1 per visit, 4 per action, 100 per dollar and 200 per opt-out. It leaves out the dismissal term.

| Candidate | Extra visits | Extra actions | Extra revenue | Extra opt-out probability | Net value |
|---|---|---|---|---|---|
| A, friend comment | 0.10 | 0.08 | $0 | 0.0005 | 0.10 + 0.32 - 0.10 = 0.32 |
| B, ad | 0.03 | 0 | $0.004 | 0.002 | 0.03 + 0.40 - 0.40 = 0.03 |
| C, profile tip | 0.02 | 0.01 | $0 | 0.0004 | 0.02 + 0.04 - 0.08 = -0.02 |

If the slot price is 0.05, the system sends A. If A is absent, it sends nothing.

The example also shows a risk. If B earned $0.010, its value would be 0.03 + 1.00 - 0.40 = 0.63, and it would beat the friend comment. A weighted sum lets money buy annoyance. I would therefore add hard limits, such as an ad cap and a maximum opt-out probability of 0.001 for ads. The opt-out limit blocks B at any price, because its predicted value is 0.002.

**Choosing weights:** I would write the business goal as a constrained problem. Maximize long-term user value, subject to a revenue floor and a ceiling on opt-outs. The multipliers of these constraints give the relative weights. Offline replay finds a few good points on the Pareto frontier, and long online tests choose between them. A named owner approves each change of weights.

### 3. Making values comparable across sources

Raw scores cannot be compared. An ad score may be dollars, while a friend score may be a click probability from a different model. I would normalize in four steps:

1. **Same events:** All sources use the same outcome definitions and time windows. A "valuable visit" means the same thing for an ad and a comment.
2. **Calibration:** Among predictions near 0.10, about 10% should happen. I fit a calibration map on recent data for each head and each (source, type) pair. Small types borrow strength from their source.
3. **Same baseline:** Every value is the change compared with sending nothing.
4. **Same unit:** The central weights convert calibrated effects into value units.

I would avoid z-scores or percentiles within each source. They discard magnitude, so the best item of a bad source looks equal to the best item of a good source.

**The dollar question:** The interviewer may ask how an ad bid in dollars compares with the click rate of a friend event. The short answer in the source is a calibrated probability times a value weight, with a limit on the value of each source. Here is the arithmetic with the weights of section 2, before any user cost:

| Candidate | Calibrated effect | Weight | Value |
|---|---|---|---|
| Friend comment | 0.10 extra visits | 1 per visit | 0.10 |
| Ad with a charge of $0.40 per click | 0.01 extra clicks, so $0.004 | 100 per dollar | 0.40 |
| Ad with a charge of $50 per click | 0.01 extra clicks, so $0.50 | 100 per dollar | 50, limited to 0.50 |

**Clipping per source:** The last row shows why a limit is needed. One extreme bid, or one wrong probability, would beat every other candidate for every user.

- I clip the calibrated probability to the range that the calibration data covers for that source and type. The model has no evidence outside that range.
- I clip the value of each source at a ceiling in the shared unit, such as the 99th percentile of its values last week. The ceiling is set centrally, and the source cannot change it.
- I clip before I subtract the user costs, so clipping never hides a high opt-out risk.
- Two clipped ads have the same value. The unclipped value breaks the tie inside the ad source only.
- I watch the share of clipped candidates. A share far above 1% means that the calibration or the bids changed.

Clipping is different from rescaling each source to the same range. It touches only the extreme values, so the size of normal values still counts.

**Two-minute version for the room:** "I never compare raw scores. Each source predicts the same events, and I calibrate each prediction, so 0.1 means 10% for an ad and for a comment. I multiply by one table of value weights that one owner controls, so a dollar and a visit become the same unit. I clip each source, so one extreme bid cannot win everywhere. Then I subtract the predicted user cost, and limits on ads and opt-outs stay outside the sum."

**Sampling correction:** Suppose training keeps every positive and a fraction r of the negatives. A model output p then becomes q = p / (p + (1 - p) / r). With p = 0.5 and r = 0.1, q = 0.5 / 5.5, which is about 0.091. Without this step, sources with different sampling rates are not comparable.

**Ad value:** Ad value is the expected charge per paid event, multiplied by the extra calibrated probability of that event compared with sending nothing. The charge comes from the auction, and the bid is only its upper limit. The ads team owns the bid and the ranker owns the user cost.

### 4. Frequency caps and the price of a slot

The source compares three kinds of cap, and each one fails alone:

| Cap | Good at | Weakness |
|---|---|---|
| One global cap per user | It protects the user from the total load, whatever the sources do. | One busy source can use every place. |
| One cap per source | It stops one source from taking all places, and it is easy to explain to teams. | The caps add up, so four fair limits can still be too many. Unused places go to waste. |
| An adaptive cap | It follows the user, so an active user can get more than a quiet one. | It can lock in a mistake. A user with a low cap produces little data, so the cap stays low. |

My answer uses all three in order: a global hard cap, a token bucket per user, source and type, and a slot price that adapts to the user.

**Hard cap:** The budget store enforces 5 pushes per rolling 24 hours and 1 ad. This layer protects users when a model is wrong.

**Token buckets:** Each (user, source, type) has a bucket with a capacity and a refill rate. A send takes one token, and an empty bucket blocks that type.

| Bucket | Capacity | Refill |
|---|---|---|
| Social, comments | 3 | 3 per day |
| Ads, promotions | 1 | 1 per day |
| Product, tips | 1 | 1 per 3 days |

- The store keeps the token count and the time of the last change, and it computes the refill when it reads. With 12 buckets of 16 bytes, one user needs 192 bytes, which fits into the 1 KB of user state above.
- A bucket allows a burst, which suits social activity. It is not a daily limit. A full comment bucket allows 3 sends at once and then one every 8 hours, so 5 sends can fall within 24 hours. The global rolling count therefore stays as the hard limit.
- **Adaptive refill:** The refill rate is multiplied by a factor between 0.25 and 1.5, based on how the user reacted to that type recently. The lower end is never 0, so the system keeps learning. A type that the user turned off is blocked by consent and not by the bucket.

**Soft cap:** The policy sends only if U is above a slot price. With b slots and t future opportunities left, the price is V(t, b) - V(t, b - 1), where V is the expected value of the rest of the day. The day is a planning approximation, and the rolling 24-hour cap is still checked on every send. The price rises when slots are scarce and falls as the day ends.

For a small example, let one slot remain and let future values be independent and uniform between 0 and 1. The expected value with one opportunity is 0.5. With two it is (1 + 0.5^2) / 2 = 0.625, and with three it is (1 + 0.625^2) / 2 = 0.695. A candidate that arrives with three opportunities left should be sent only if its value is above 0.695.

In production, I would estimate V from logged days by user segment, hour and remaining budget. The first version can use a fixed threshold for each segment.

**Fatigue:** Recent sends and dismissals are model inputs, so predicted value falls after several pushes. The cap may also be lower for a user who rarely opens anything. Critical messages do not consume the cap, but they do count in the fatigue features.

**Concurrency:** All budget changes for a user go to one shard. A conditional write checks the global count and the bucket, and it takes a token and adds a reservation in one step. A confirmed failure releases it. An unknown result counts as sent, because one push too few is safer than one too many.

### 5. Choosing the channel

The channel is chosen after the ranker and a first look at the caps, because a cap can turn a push into an inbox item. Budget is reserved only when the choice is push or SMS.

1. **Rules first:** Consent is checked per channel. A security alert uses push, and SMS is the fallback when push is not delivered within a set time. Quiet hours allow only the inbox and email.
2. **Context:** When the user is in the app now, the item appears there and no push is sent.
3. **Value per channel:** For the remaining channels, the model predicts the extra visit probability for each one. The policy subtracts the cost of that channel, which is the interruption for push and SMS, and the price of a message for SMS. It takes the channel with the best result, or only the inbox when no result is positive.
4. **Digest:** Several items of low value can be merged into one daily email.

One notification uses one channel at a time. All channels share the notification id, so an item that was opened in one place is marked as read in the others. Push and SMS share the global cap, and email has its own.

### 6. Labels and causality

| Head | Label | Window |
|---|---|---|
| Valuable visit | A session of useful length starts | 24 hours |
| Meaningful action | The user replies, comments or completes the task | 24 hours |
| Revenue | A paid ad event occurs | 7 days |
| Opt-out | The user turns off push or that type, or uninstalls | 7 days |
| Dismissal or complaint | The user swipes away or reports it | 24 hours |

Opens alone are a poor target. Clickbait gets opens, and some people would have visited without a push. A user can also read a message on the lock screen and get value without opening it.

The system therefore needs randomized data. In a small exploration group, it withholds an eligible candidate with a known probability and logs that probability. I would compare the visits of both groups in the same window. This gives an unbiased estimate of the extra effect, provided that the logged probabilities are right. Critical messages never take part.

Labels that need 7 days arrive late. The training job marks unfinished windows as censored, because an unfinished window is not a negative. A fast head with a 1-hour window can track sudden changes.

### 7. Features and model

| Group | Examples |
|---|---|
| User | Active hours, historical open rate by type, push tenure |
| Candidate | Source, type, age, text embedding, aggregation count |
| Relation | Closeness to the friend, past interest in the advertiser or topic |
| Context | Local hour, day, device, time since last visit |
| Fatigue | Sends in 1, 24 and 168 hours, recent dismissals, sends by source |
| Missing data | A mask that says when a feature does not apply to a source |

**Baselines:** The first baseline uses a fixed priority by type, recency and the hard cap. The second trains gradient-boosted trees per outcome and applies calibration. A complex model must beat both.

**Main model:** I would use a shared multi-task network. Embeddings and dense features enter a mixture-of-experts layer with a gate for each task. Small source-specific layers handle fields that exist only for ads or friends. Each outcome has a head for "not sent" and a head for the effect of sending.

**Training:** Observational logs train the shared layers. Randomized data trains or corrects the effect heads, with inverse propensity weights or a doubly robust loss. Loss weights balance the tasks, and calibration runs afterward on a later time slice. I retrain daily and refresh calibration more often for fast-changing types.

**Variety:** After scoring, a second candidate of the same type or about the same object gets a lower value. This matters most for the inbox.

### 8. Offline and online evaluation

**Offline:** I split by time and keep a user's near-duplicate events on one side. I report normalized entropy and calibration error for each head and source. I also report AUC within each source, because a pooled AUC can look good by only separating types. Uplift curves on randomized data test the effect heads. Doubly robust replay estimates policy value, and I check the effective sample size before trusting it.

**Metrics that the source names:**

| Metric | How I use it |
|---|---|
| Click rate by source | I read it per source, because a mixed average moves when the mix changes. It is a diagnostic and not the goal. |
| Daily active notifications | I count the notifications per day that led to a useful action. It can rise only because more were sent, so I also show it per send. |
| Unsubscribe and complaint rate | This is a guardrail with a fixed limit, by source and by type. |

**Online:** The unit of randomization is the user. The primary metric is extra valuable days over several weeks. Guardrails are push opt-outs, uninstalls, complaints, revenue, sends per user and critical-message latency. I count users who opt out in their assigned group, because dropping them would hide harm.

**Sample size:** Suppose 1% of users opt out in a week and I must detect a 2% relative change, or 0.0002. The usual rule for 80% power and a 5% two-sided test gives 16 x 0.01 x 0.99 / 0.0002^2, which is about 4M users per group.

**Long-term holdout:** A small group stays on a simple low-frequency policy for months. It shows whether short-term gains become fatigue. Friends affect each other, so a cluster test can check for spillover. Ad tests need split advertiser budgets, because both groups otherwise draw on the same money.

### 9. Serving

The scoring call has a 100 ms p99 target: 25 ms for features, 40 ms for the model, 10 ms for policy, 15 ms for the budget write and 10 ms of slack. These parts are a planning budget, since percentiles do not add exactly. The service scores one user's candidates in one batch. A cheap filter keeps at most 50 per user.

New models run in shadow mode first, then on 1% of users, and then in steps. The model, its calibration maps and its weights ship as one version, because a new model with old calibration can produce wrong values.

### 10. Bias, feedback loops and safety

The system learns only from what it sent, and the source expects this discussion. Suppose friend comments have the highest click rate. They win the slots, so they produce nearly all the new data. The estimates for product tips become old and uncertain, and the tips lose even when they have improved. Without exploration, the loop has no way to correct itself.

- **Exploration:** A small share of sends, such as 1%, goes to candidates that did not win. The choice is random with known probabilities, and the log stores them for training. Types with little recent data get a larger part of this share.
- **Uncertainty:** A type with few observations gets a small bonus for its uncertainty. The bonus shrinks as data arrives.
- **Position bias:** The first item in the inbox gets more clicks because it is first. I train with the position as an input and set it to a fixed value when I score. Small random swaps in the inbox show how large the effect is.
- **Selection bias:** Training weights each example by the inverse of its logged probability, with a limit on the largest weight.
- **Early warning:** I watch the share of sends per source and the age of the newest training data per type. A type whose share keeps falling without a change in its click rate is a sign of the loop.

Exploration uses only candidates that pass every safety and consent rule. The other safety rules are these:

- **Consent:** Consent and quiet hours are checked again just before sending.
- **Privacy:** Sensitive text stays off the lock screen, and sensitive traits are not used for targeting.
- **Honesty:** An ad is labeled as an ad and cannot copy the style of a friend message.
- **Integrity:** Deleted posts, blocked users and suspected spam remove a candidate at once.
- **Vulnerable users:** Younger users get stricter caps and no promotional push by default.
- **Fairness:** I track send rates and calibration by region, language and activity level.

**Trade-offs:**

| Choice | Benefit | Cost | My decision |
|---|---|---|---|
| One cap or several | One cap is simple | Several caps interact and need tests | Global count, token buckets and an adaptive price |
| Clip values or leave them | Clipping stops extreme bids | It loses the order among clipped ads | Clip per source, and break ties inside the source |
| One shared model or one per source | Shared learning helps small sources | A change can affect every source | Shared base with source layers and separate calibration |
| Send now or wait | Sending now is fresh | Waiting allows a better choice and merging | Wait up to 15 minutes, except for critical items |
| Soft price or hard cap | A price adapts to each user | A wrong price can flood users | Use both |
| Predict opens or effects | Opens are plentiful | Effects need randomized data and have more noise | Start with outcomes, then move to effects |
| Reserved slots per source or open competition | Quotas are easy to explain | Quotas waste slots on weak items | Open competition with an ad ceiling |
| Threshold policy or reinforcement learning | A threshold is easy to inspect | It handles long effects only roughly | Threshold first |

**Failure modes and monitoring:**

| Failure | Response | Signal |
|---|---|---|
| Scoring service is down | Use type priority with a lower cap | Fallback rate |
| Feature store is slow | Use cached or default features, and send less | Missing-feature rate by source |
| Budget store is unavailable | Hold non-critical items and let critical ones pass | Reservation errors |
| One source sends a flood | Apply a quota per producer and merge items | Candidates by source |
| A source changes its fields | Reject bad schemas and pause that source | Calibration by source |
| Calibration drifts | Return to the last good version | Predicted and observed rate by type |
| Delivery is delayed | Drop expired items and check again before sending | Age at delivery |
| Feedback stops arriving | Pause training and keep the last model | Join rate, event delay |

The main dashboard shows sends per user, the share of each source, the slot price, opt-outs and the share of "send nothing" decisions. An automatic rollback starts when opt-outs or cap violations pass a set limit. Every decision stores a reason, so an engineer can explain why a user received it.

**Follow-ups:**

1. **How do you compare a bid in dollars with a friend click rate?** I calibrate both probabilities, multiply each by a central value weight, clip each source, and subtract the user cost. I do not rescale scores within each source. Section 3 has the arithmetic.
2. **How do you design the cap?** A global cap protects the user from the total, token buckets per source and type stop one source from taking everything, and a slot price adapts to the user. All checks happen in one atomic step. Section 4 compares the three caps.
3. **What happens when high click rates keep winning?** The winners collect all the data, and the others are never tested again. I reserve a small random share of sends, log the probabilities, and correct for position. Section 10 has the details.
4. **What does a new user receive?** The source gives the rule: default product notifications plus a fallback based on content. I send a short onboarding set with a low cap. I match items to the topics, accounts and language chosen at signup, using text embeddings of the item. Averages for the type replace the missing personal features. Personal features gain weight as evidence arrives.
5. **How do you rank with several objectives?** I predict each outcome separately, combine calibrated effects with central weights, and keep hard limits outside the sum.
6. **How do you know that the push caused the visit?** I compare randomized send and withhold decisions with logged probabilities.
7. **Do you send at 9 a.m. or wait?** I send if the value now is above the expected value of keeping the slot. Expiry lowers the value of waiting.
8. **How do you add a new source?** It starts with the shared model, content features and conservative calibration from similar types. It gets a small exploration budget and a low cap until its own calibration is stable.
9. **What if the ads team wants a higher weight?** I show the frontier between revenue and opt-outs, run a long test, and let the metric owner decide. The consent rule and the ad ceiling do not move.
10. **Do you launch with 3% more opens and more opt-outs?** I would not launch on opens alone. An opt-out can remove all future value, so I check net long-term value and the guardrail limit first.

**What a strong answer shows at each level:**

These levels are coaching guidance for this bank. The source does not state a level or a rubric.

- **E4:** The candidate builds a working pipeline with sensible labels, features, a baseline, a multi-task model and a simple cap. They separate critical messages from the rest.
- **E5:** The candidate leads the discussion and explains why raw scores cannot be compared. They cover calibration, clipping, opt-out cost, atomic caps, exploration, delayed labels and an experiment with guardrails.
- **E6:** The candidate treats the problem as a causal, sequential decision under constraints. They define who owns the weights, prevent teams from gaming scores, measure long-term harm and plan a staged rollout across teams.
