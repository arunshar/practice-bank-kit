# m111 answer: Ads for a sensitive vertical, focused on data collection

**Short version:** I treat policy as the first requirement, because an ad for a banned weapon must not run at all. I log every decision with its policy version and consent state. I keep raw events immutable, and I derive billing, attribution and training tables from them. The main model finds policy-breaking ads, and its labels come from human review and random audits. A second model predicts conversions for the few permitted ads.

All traffic numbers below are assumptions for the interview. They are not published figures.

## **Clarify:**

I would ask these questions in the first five minutes:

1. **Reading of the prompt:** Do you want delivery of permitted ads, detection of banned ads, or both? I assume both, with detection first.
2. **Policy:** Which products are banned, restricted or allowed? I assume firearms, ammunition and explosives are banned. Some accessories and safety training are allowed for adults in certain regions.
3. **Goal:** What does success mean? I assume low exposure to violating ads comes first, few wrongly blocked lawful advertisers comes second, and revenue comes third.
4. **Data limits:** Which user data may we use? I assume that we never infer an interest in weapons for targeting, and that we never build lookalike audiences for this category.
5. **Scale and freshness:** I assume 40 billion impressions per day, 5 minutes for a policy change to reach serving, and one day for final reports.

**Plan for 45 minutes:**

| Time | Topic |
|---|---|
| 0 to 5 | Clarify the policy, the goal and the reading of the prompt |
| 5 to 10 | Scale, and the event list with its fields |
| 10 to 18 | Architecture and data flow |
| 18 to 30 | Training data for the policy classifier: sampling, labels and bias |
| 30 to 37 | Attribution, late data and invalid traffic |
| 37 to 42 | Privacy, audits and monitoring |
| 42 to 45 | Trade-offs and summary |

If only 30 minutes remain, I keep the policy gate, the event contract, label collection and data quality. I would cover multi-touch attribution and the conversion model in one sentence each.

## **Scale:**

**Events:**
- 40 billion impressions per day divided by 86,400 seconds is about 463,000 per second. A peak of three times the average is about 1.4 million per second.
- At 1 KB per event, raw impressions take 40 TB per day before compression and replication.
- The permitted sensitive group is 0.1%, so it has 40 million impressions per day, or about 463 per second and 40 GB per day.
- A 1% click rate gives 400,000 clicks per day. A 2% conversion rate per click gives 8,000 conversions per day.
- If 5% of conversions are refunded, that is 400 refunds per day. Positive labels are scarce, so losing even a small share matters.

**Eligibility decisions:**
- Assume 10 billion ad requests per day, and assume 1% of them have a sensitive ad among the candidates. Five such candidates per request give 500 million decisions per day.
- At 200 bytes each, the decision log is 100 GB per day.

**Duplicate removal:**
- One hour of impression ids is 463,000 x 3,600, or about 1.67 billion ids. At 16 bytes each, that is about 27 GB of raw keys across the stream shards, before index overhead.
- One full day would need 640 GB. I therefore remove duplicates within one hour in the stream, and I do the exact daily pass in batch.

**Ad review:**
- 20 million new or edited ads per day is about 231 per second. About 20,000 of them break the weapons policy at a rate of 0.1%.
- 30,000 human labels per day at one minute each is 500 hours. At six productive hours per reviewer, that is about 84 reviewers. Second opinions add to this number.

## **API:**

```text
POST /ads/{ad_id}/review
  body: creative_refs, landing_url, advertiser_id, target_regions, min_age, idempotency_key
  returns: decision_id, status = approved | rejected | restricted | pending_human,
           policy_version, reason_codes

CheckEligibility(request_id, ad_ids[], user_key, region, placement)     internal, p99 5 ms
  returns per ad: allow | deny, reason_code, policy_version, decision_id

POST /events:batch                 client and server logging
  body: events[] with event_id, event_type, schema_version, required fields

POST /conversions                  advertiser server
  body: event_id, click_token (if present), match_key (hashed email or phone, only with consent), event_time, event_name, value_bucket, consent_state

POST /reports                      a person reports an ad
POST /consent                      a person changes a privacy choice
POST /decisions/{decision_id}/appeal

BuildDataset(name, label_spec_version, time_range, policy_version, purpose)   internal
```

- `event_id` makes every write safe to retry.
- `click_token` is signed and short-lived. It lets a conversion join to a click without sending the person's identity to the advertiser.
- The conversion endpoint accepts only an allowed list of fields. It rejects free text, because a product name could reveal a weapon purchase.
- `BuildDataset` requires a declared purpose, and the access layer checks it.

## **Data model:**

**Common event fields:** Every event carries the same envelope.

| Field | Notes |
|---|---|
| `event_id`, `event_type`, `schema_version` | They support duplicate removal and schema changes |
| `request_id`, `decision_id`, `ad_id`, `creative_version` | They join the event to what was decided and shown. `decision_id` is empty for ads outside the sensitive category |
| `user_key` | A pseudonymous key. The mapping to `user_id` sits in a separate vault |
| `event_time`, `ingest_time` | Two clocks make late data visible |
| `placement`, `position`, `device_class` | Device data is coarse and is not a fingerprint |
| `region` | Region only, with no coordinates |
| `consent_version`, `consent_flags` | The choices in force when the event happened |
| `policy_version`, `age_eligible` | The rule version and a yes or no value. The birth date is not logged |

**Event types:**

| Event | Extra fields | Definition to fix early |
|---|---|---|
| Decision | reason code, rule ids, model score and version | Every allow and every deny for a sensitive ad is logged |
| Impression | visible time, share of pixels in view, selection probability | At least half of the ad is visible for one second, or two seconds for video |
| Click | landing status, time since impression | Accidental fast clicks are marked and kept |
| Conversion | event name, value bucket, click token | One per advertiser order |
| Refund | original conversion `event_id`, amount bucket | It is a new row and never an edit |
| Report | reason, reporter reliability bucket | It is a weak label for review |
| Review | reviewer pool, label, policy version, time spent, sampling probability | It is the main training label |
| Appeal | outcome, evidence type | It corrects an earlier label with a new row |

**Tables:**
- `raw_events` is append-only and partitioned by event type and ingest hour.
- `clean_events` has duplicates removed, consent applied and a validity verdict joined.
- `validity_verdicts(event_id, verdict, rule_version, decided_at)` keeps verdicts apart from events, so a verdict can change later.
- `attribution_results(conversion_id, touch_id, credit, model_version)` can be rebuilt for each model version.
- `policy_rules(policy_version, region, category, min_age, allowed, valid_from)` is the source for serving and for replay.
- `label_store(ad_id, creative_version, label, label_source, policy_version, sampling_prob)` keeps every label. It never keeps only the latest one.
- `consent_log(user_key, version, flags, effective_at)` is used in every user-level join.

## **Architecture:**

```text
 Advertiser                                      People using the apps
     |                                                    |
     v                                                    v
 Ad submit --> Rules + policy model            Ad request --> Candidate ads
     |            |        |      |                            |
     |         reject   unsure  approve                        v
     |            |        |      |               Eligibility gate (fails closed)
     |            |        v      |               policy rules, age, region
     |            |   Human review|                            |
     |            |        |      +--> Ad index --> Ranking and auction
     |            v        v                                   |
     |        Decision and review log                    Ad shown, event SDK
     |                     |                                   |
     +-- conversions --> Ingest gateway: schema, consent, field allowlist
                           |
                           v
                  Durable log (at least once)
                    |                    |
              Stream path            Batch path
        1 h duplicate removal     exact daily duplicate removal
        fast fraud checks         full fraud graph, late data
        live dashboards           final billing and attribution
                    |                    |
                    +-----> Clean tables <----- backfills (versioned)
                                  |
              +-------------------+--------------------+
              v                   v                    v
        Label store        Reports with noise     Audit store
              |            and minimum counts     (append-only)
              v
     Dataset builder (time-correct joins, purpose check)
              |
              v
     Train --> evaluate --> shadow --> canary --> policy model
```

1. **At submission:** Rules and the model check the ad text, images, video frames and landing page. Clear violations are rejected. Uncertain ads wait for a person. No uncertain ad runs while it waits.
2. **At serving:** The gate runs before ranking, so ranking scores can never override policy. A final check runs just before the ad is returned.
3. **After serving:** The client and the server both log events. The stream path gives fast numbers, and the batch path gives the official numbers.
4. **Landing page changes:** A crawler checks active ads again at random times, because an advertiser can swap the page after approval.

## **Deep dives:**

### 1. Framing and labels for the policy model

**Framing:** The input is one ad version with its creative, landing page and advertiser history. The output is a set of probabilities, one per policy class. The classes are firearm, ammunition, explosive, other weapon, permitted accessory, safety training, and lookalike content such as toys, games, films and news. Clear classes help reviewers and reduce mistakes on toys.

**Baseline:** I start with keyword and domain rules plus logistic regression on text embeddings. It is quick to ship, and it gives a score for sampling.

**Main model:** Pretrained encoders read the text, the images, the text inside images and the landing page. A small fusion network combines them with advertiser features. It has one output per class. I train it with weighted cross-entropy, and I calibrate it on data that follows the true class mix.

**Features:** The model uses content embeddings, text found in images, landing page similarity, image match to known violations, domain age, payment risk and past advertiser violations. It uses no data about the people who see the ad.

**Decision:** Two thresholds split the ads into reject, human review and approve. I set the reject threshold to meet a precision target. I set the approve threshold so that the expected number of missed violations stays under a limit. Reviewer capacity decides the size of the middle band.

### 2. Collecting labels when violations are rare

This is the center of the question. I use four separate streams, and each label stores the stream and the sampling probability.

| Stream | Purpose | Example share of 30,000 labels per day |
|---|---|---|
| Random audit, stratified by score | Unbiased measurement | 6,600 |
| Uncertain scores | Improve the decision boundary | 15,000 |
| Targeted search for new patterns and languages | Find blind spots | 5,400 |
| Second opinions and known-answer checks | Measure reviewer quality | 3,000 |

**Why stratified sampling matters:** A simple random sample must be very large at a rate of 0.1%. For a 95% interval of plus or minus 10% of the rate, the size is 1.96^2 x 0.999 / (0.001 x 0.01), or about 384,000 labels.

Now split one day of ads by model score:

| Score group | Ads | Assumed violation rate | Violations |
|---|---|---|---|
| High | 40,000 | 40% | 16,000 |
| Middle | 960,000 | 0.3% | 2,880 |
| Low | 19,000,000 | 0.006% | 1,140 |

The best allocation puts samples in proportion to group size times standard deviation. It needs about 46,000 labels for the same precision, which is about 8 times fewer. Over one week that is about 6,600 labels per day. The weekly estimate uses the week's ads, and I assume that the group rates stay similar. The low group still gets about 31,000 of the 46,000 labels, because a miss there is costly to the estimate.

**Limit of this arithmetic:** At a rate of 0.006%, those 31,000 labels hold only about two violations. The normal interval is weak at such a small count. In a quick simulation of this plan, the nominal 95% interval covered the true rate about 91% of the time. I would treat 46,000 as a minimum, use an exact or bootstrap interval for the low group, and pool several weeks before I report small changes.

**Score groups are not decision bands:** The three groups only set the sampling plan. The human review band is much narrower, because it must fit the 15,000 uncertain labels per day. Most of the middle group is therefore approved without a person, and the audit measures what that choice misses.

**Safe collection:** I never show a suspected violation to people to gather a label. Reviewers label it before launch. I also use past rejected ads, expert-written examples and permitted lookalikes as hard examples.

**Reviewer quality:** I mix in items with known answers, measure agreement for each class, and send disagreements to a policy expert. A low agreement often means that the policy text is unclear, so I send that finding to the policy team.

**Policy changes:** A label is valid only for its policy version. I store facts such as "shows a real firearm" and "links to a sale page" along with the verdict. When the rule changes, I can recompute many verdicts from the facts, and I send only the unclear ones back to people.

### 3. Training data for conversion prediction on permitted ads

**Unit and label:** One row is one valid impression or click. The label is a conversion within 7 days of the click. A refund inside 30 days creates a second label called net conversion. That label can arrive up to 37 days after the click, so it joins to the pseudonymous training row, which lives longer than the raw event.

**Negatives:** An impression without a click is a negative for the click model only when the ad was visible. A click without a conversion becomes a final negative only after the window closes. If I keep a share `w` of negatives, I correct the score `q` with `p = q / (q + (1 - q) / w)`. For example, `q = 0.5` and `w = 0.01` give `p` of about 0.0099.

**Late labels:** I start with a model that waits 7 days, because it is simple and correct. If freshness matters, I train on each click as a negative at once and add a positive row when the conversion arrives. The observed rate `b` then equals `p / (1 + p)`, so I recover `p = b / (1 - b)`. A third choice is a model of the conversion delay.

**Bias and its correction:**
- **Position bias:** A higher slot gets more clicks. I log the position, use it in training, and set it to one fixed value when scoring.
- **Selection bias:** I only see results for ads that ranking chose. A small random slice among eligible ads logs the selection probability. I then use clipped inverse probability weights. The slice never bypasses the policy gate.
- **Click-only bias:** Conversions are seen only after clicks. I train click and click-then-convert together over all impressions, so the conversion model learns from the full space.
- **Consent bias:** People who share data differ from people who do not. I report calibration for each consent group with aggregate data, and I do not fill in missing personal data by guessing.

**Baseline and model:** Gradient-boosted trees on context and ad features are the baseline. I would move to a small shared network only if it wins offline and online. With only 8,000 conversions per day, I would share strength with general ad conversion data. That transfer must exclude any feature that signals an interest in weapons.

**Correct joins in time:** Each feature uses the value known at request time. Logging features at serving is the safest way to avoid leakage and mismatch between training and serving.

### 4. Attribution under privacy limits

1. **Join:** I join the conversion to the signed click token first. If no token exists, I use a view inside the 1-day window, and only when consent allows it. To find that view, the key vault maps the advertiser's hashed `match_key` to a `user_key`, and ingest then drops the hash. If there is no match, the conversion gets no view credit.
2. **Duplicates:** Browser and server may send the same order. They share an advertiser `event_id`, so the key is advertiser, event name and `event_id`. If the id is missing, I mark the row and do not merge it by guesswork.
3. **Official credit:** The last valid click wins, and the last valid view is the fallback. The rule is simple enough for an advertiser to check.
4. **Several touches:** Multi-touch credit is a separate analysis table. It never changes billing. Randomized holdout tests estimate the real lift, because credit rules do not prove cause.
5. **Several devices:** I join devices only through a signed-in account with consent. I do not use device fingerprints. Other conversions appear only in aggregate reports.
6. **Small groups:** Reports hide groups below a minimum count and add calibrated noise. A privacy budget limits repeated queries, because many small queries can reveal one person.

### 5. Invalid traffic

**Signals:** I look at data center addresses, known crawlers, click rates per device, very short time from impression to click, clicks without a visible impression, repeated order patterns, new accounts that act together, and conversion times that look scripted.

**Three layers:**
1. The gateway rejects malformed and unsigned events.
2. The stream marks likely fraud within minutes and holds the charge.
3. The daily batch finds groups of linked accounts and issues credits for charges already made.

**Rules for data:** I never delete a suspected event. I store a verdict with a rule version. Billing and training read only valid events, while the fraud team reads all of them. Suspect rows stay out of both positives and negatives until they are resolved.

**False reports:** A burst of reports can be an attack on a lawful advertiser. Reports only raise review priority. They are weighted by past reporter accuracy, and they never block an ad by count alone. One exception is a severe match to a known banned item, which pauses the ad until a fast human check.

### 6. Pipelines and data quality

**Delivery:** The log delivers each event at least once. Consumers use `event_id` and idempotent writes, so each event counts once in the final tables. This is cheaper than an exactly-once protocol across all systems.

**Late data:** The stream closes an hourly window after a 15-minute allowance. Later events go to the batch path, which reopens the affected day. Reports carry a status of preliminary or final.

**Backfills:** A backfill reads immutable raw data, uses pinned code and rule versions, and writes to a new partition version. I compare counts with the old version and then switch a pointer. The backfill applies today's consent and deletion state, so it cannot bring deleted data back. Raw user-level data lasts 30 days, so a full backfill can reach back only that far.

**Quality gates before any table is published:**
- Required fields are present in at least 99.9% of rows, and unknown enum values are counted.
- Every click has an impression, and every sensitive impression has an allow decision.
- Client and server impression counts differ by less than 1% for each app version and region.
- Row counts and rates stay near the forecast for that hour and region.
- Test events from synthetic requests arrive end to end.

A failed gate stops training and billing from reading the partition. The last good version stays in use.

### 7. Privacy, access and audits

**Collect less:** The system stores an age-eligible flag, a region and value buckets. It stores no weapon model, no exact address and no landing page query string.

**Retention, as a proposal for legal review:**

| Data | Time kept |
|---|---|
| Raw user-level events | 30 days |
| Pseudonymous training rows | 90 days |
| Aggregates above the minimum group size | 2 years |
| Policy decisions without user data | 2 years |
| Charges and credits | As financial rules require |

**Access:** Roles limit who can read each table, and each query declares a purpose. The key vault has separate owners. Fraud, training and reporting use different views. The access log itself is append-only.

**Deletion and withdrawn consent:** The change goes to the consent log and reaches ingest within minutes. A delete job uses lineage to remove rows from derived tables. Models trained on user rows are rebuilt on a fixed schedule from the cleaned data.

**Audit question to answer in minutes:** "Why was this ad shown to this account at this time?" The decision row gives the policy version, the rules, the model score and the eligibility result.

### 8. Metrics and serving

| Kind | Metrics |
|---|---|
| Policy model, offline | Recall at a fixed precision, area under the precision-recall curve, calibration, results by language and region |
| Policy model, online | Share of impressions that violate policy, time to removal, wrongful rejection rate, appeal overturn rate |
| Conversion model, offline | Normalized log loss, calibration, results by placement |
| Conversion model, online | Lift from randomized holdouts, net conversions after refunds |
| Data | Completeness, freshness, duplicate rate, match rate, audit coverage |

- I split evaluation data by time and by advertiser. Near-copies of one creative stay in the same split, because otherwise the test leaks.
- The rate of violating impressions weights each ad by its views. An ad with a million views matters more than an ad with ten.
- The policy model runs at submission, so a few seconds are acceptable. The serving gate reads cached rules and stored decisions in a few milliseconds.
- A new model first runs in shadow mode. It then handles a small share of ads while a fresh random audit compares both versions.

### 9. Feedback loops

- The model decides which ads people review, so its blind spots would never be labeled. The stratified random audit prevents this.
- Appeals come only from advertisers who bother to appeal. I use them as extra labels and never as an estimate of the overall error rate.
- Advertisers change their wording after a rejection. I return a clear policy reason but not the score or the matched pattern. Weekly retraining and image matching help with evasion.
- A strict advertiser history feature can punish a new or corrected business forever. I let old violations lose weight and check wrongful rejections for small advertisers.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Block uncertain ads until review | No exposure while waiting | Slower launch for lawful advertisers | A category with low harm |
| Fail closed at the gate | A fault cannot show a banned ad | Lost revenue during a fault | I would keep it for this category |
| Stream plus batch | Fast alerts and correct bills | Two paths to maintain | One engine can run both with shared code |
| At least once with duplicate removal | Simple and strong under retries | Needs stable ids and state | I would keep it |
| Last-touch official credit | Easy to check | Ignores earlier touches | Holdout tests guide budgets |
| Wait 7 days for labels | Clean labels | Older model | Freshness shows a measured gain |
| Pseudonymous, coarse data | Lower harm from a leak | Lower match rate | I would not trade this for accuracy |
| 6,600 audit labels per day | Honest measurement | Less capacity for hard cases | The violation rate becomes easier to measure |

## **Failure modes and monitoring:**

| Failure | How I detect it | What the system does |
|---|---|---|
| Eligibility service is down | Error rate and timeouts | It serves no sensitive ads, and other ads continue |
| Old policy rules on some servers | Policy version age per server | Servers with rules older than 5 minutes deny sensitive ads |
| An app release drops click events | Client and server counts by app version | Pause publishing, restore from server logs, then backfill |
| Decision log is not writable | Write failures and buffer size | Deny sensitive ads, because the audit trail is required |
| Consent flag is missing | Null rate alert | Treat it as no consent and quarantine the rows |
| Duplicate conversions rise | Duplicate rate per advertiser | Hold billing for that source |
| New slang avoids the model | Random audit finds misses in low scores | Start targeted sampling and add temporary rules |
| Reviewers drift from the policy | Known-answer accuracy | Retrain reviewers and label the affected items again |
| Landing page changes after approval | Repeat crawls and content hash | Pause the ad and review it again |

**Alerts that page a person:** Any sensitive impression without an allow decision pages the on-call engineer. Any sensitive impression to an account that is not age-eligible also pages. Both counts should be zero.

## **Follow-ups:**

The source reports no follow-ups. These answers match the practice list in `question.md`.

1. **How do you estimate the violation rate?** I use a stratified random audit and weight each label by one over its sampling probability. I report an interval, and I also weight by impressions.
2. **How do you collect data without showing banned ads?** I label ads before launch, reuse rejected ads and add expert-written examples. Shadow scoring needs no exposure.
3. **What happens when policy changes?** Labels keep their policy version and the observed facts. I recompute what the facts decide and review the rest. The serving rules change first, because rules are faster than a new model.
4. **What happens when consent is withdrawn?** New use stops within minutes. Lineage drives deletion from derived tables, and the next scheduled rebuild removes the rows from training. Billing keeps only what the law requires.
5. **What happens in a false report attack?** Reports raise review priority but do not block by count. I look for linked reporters and lower their weight. The advertiser keeps running unless a reviewer finds a violation.
6. **How do you repair the lost clicks?** Client and server counts by app version show the gap. Server redirect logs restore many clicks. I mark the two days as incomplete, exclude them from training until the backfill passes, and never invent missing clicks.
7. **How do you support another category?** The event envelope, consent, fraud and audit parts stay the same. The new category adds policy rules, label classes, review guidance and thresholds. Its own random audit must pass before launch.

## **What a strong answer shows at each level:**

- **E4:** The candidate lists the events and required fields, draws a working pipeline, removes duplicates, and proposes a sensible baseline classifier. The candidate knows that rare classes need more than accuracy.
- **E5:** The candidate also handles late labels, position bias, consent, invalid traffic and backfills. Offline metrics connect to online ones, and the policy gate sits before ranking.
- **E6 (the reported target):** The candidate resolves the unclear prompt early and narrows the scope. The answer centers on the label strategy and shows the sampling arithmetic. It names feedback loops, versions labels with policy, and explains who owns each decision across policy, legal, review and ads teams. It also gives an order of delivery: gate and logs first, audit second, model third.
- **E7:** The candidate turns the design into a shared platform for all sensitive categories. The answer covers migration, reviewer cost, and how the company would prove compliance to an outside auditor.

**Common mistakes:** A weak answer spends most of the time on the ranking model. Another weak answer trains on engagement from ads that the policy bans, or treats user reports as true labels.
