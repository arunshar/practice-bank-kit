# p075 answer: Choose a storage tier for user files with ML

**Short version:** Predict the expected number of reads per file over the next 90 days, with calibrated values. Put that number into a cost formula, drop every tier that breaks the latency limit, and take the cheapest tier left. Move a file only when the saving clearly beats the cost of the move. The model only supplies one input, and the policy makes the decision.

All prices and volumes below are assumptions for practice. They come from the table in `question.md` or are stated here.

**Clarify:**

I would ask these questions first, and I state the default that I use if the interviewer leaves it open.

| Question | Default |
|---|---|
| Can a user open an archived file at once? | Yes, so user files need a tier with a first byte in milliseconds. |
| What is the aim? | Cut total storage cost, with no measurable harm to file opens. |
| Is there a minimum stay or an early exit fee? | Yes, 90 days in both archive tiers. |
| Do we choose per file or per account? | Per file, but experiments randomize by account. |
| Which signals does privacy policy allow? | Metadata and access logs only. Some fields may be missing under end-to-end encryption. |
| Do background jobs count as reads? | They count if they fetch bytes from the tier, because they cost money. They get their own label. |

**Framing:** This is a prediction problem followed by a decision problem. A classifier with a 0.5 cutoff is the wrong design, because the right cutoff depends on file size, prices and latency. A 2 GB video and a 100 KB note can have the same access probability and deserve different tiers.

**Scale:**

- **Files:** 1 billion accounts times 1,000 files gives 10^12 files. At 3 MB each, that is 3 EB, or 3 x 10^9 GB.
- **Hot bill:** 3 x 10^9 GB x $0.023 = $69 million per month if everything is hot.
- **Candidates:** Assume 70% of files and bytes are past probation and look cold. That is 7 x 10^11 files and 2.1 x 10^9 GB.
- **Gross saving:** 2.1 x 10^9 GB x ($0.023 - $0.004) = $39.9 million per month.
- **Read cost:** Assume 2% of those files are read once per month. That is 1.4 x 10^10 reads at about $0.0001 each, or $1.4 million per month.
- **One-time move:** 7 x 10^11 files x $0.00002 = $14 million. The first months therefore look worse than the steady state.
- **Access log:** 20 reads per account per day gives 2 x 10^10 events per day, or about 231,000 per second. At 100 bytes each, that is 2 TB per day.
- **Scoring:** A weekly pass over 10^12 files is about 1.65 million files per second. At 200 bytes of features per file, it reads 200 TB, or about 331 MB per second. A batch job can do this, but most files do not need a weekly score.
- **Moving:** Shifting 2.1 x 10^9 GB in 180 days needs about 135 GB per second and 45,000 files per second. Migration bandwidth is therefore a real constraint, so the policy must rank files.

The mean hides the size distribution. I would ask for bytes by size bucket, because large files carry most of the saving.

**API:**

```text
GET  /v1/files/{file_id}/tier
     -> {tier, since, min_stay_until, policy_version, reason}

POST /v1/tier-decisions:batch          (internal, called by the scoring job)
     {policy_version, decisions: [{file_id, file_version, target_tier,
      expected_saving, idempotency_key}]}

POST /v1/files/{file_id}:promote       (internal, called after a read)
     {reason, idempotency_key}

POST /v1/policy/{version}:pause        (kill switch, stops all new demotions)
POST /v1/policy/{version}:rollback     {cohort, bandwidth_limit}
```

The client read path does not change. A client asks for a file, and the metadata service finds the right tier.

**Data model:**

| Table | Key | Main fields |
|---|---|---|
| file_meta | file_id | owner bucket, size, coarse type, created_at, version, tier, tier_since, min_stay_until |
| access_event | file_id, event_time | event_id, reader class (user, sync, system), bytes, tier, first_byte_ms, status |
| feature_snapshot | file_id, as_of_time | aggregates cut off at as_of_time, feature_version |
| prediction | file_id, as_of_time | p_any_30, p_any_90, mean_reads_90, model_version |
| decision | file_id, decided_at | cost per tier, chosen tier, reason, policy_version, price_version |
| migration | idempotency_key | state, source, target, checksum, attempts |
| price_table | tier, region, valid_from | storage, retrieval, request, move and early exit prices |

I store the features, prices and versions behind every decision. An audit can then replay any decision later.

**Architecture:**

```text
 clients --> file API --> metadata service --> hot tier / archive tiers
                |                ^    ^
                | access events  |    | pointer flip
                v                |    |
          durable event log      |  migration workers <-- rate limiter
             |         |         |    ^
             |         v         |    | ranked decisions
             |   fast counters   |    |
             |   (last read)     |  policy engine <-- price table, SLA gates
             v                   |    ^
      event lake --> point-in-time    |
             |       feature job --> batch scorer <-- model registry
             v                                           ^
      label job (after 30 and 90 days) --> trainer --> calibrator
             |
             v
      replay simulator, monitors, kill switch
```

1. The file API writes one access event per read of the original.
2. A daily job builds features as of a fixed cutoff time.
3. A scorer handles only files that are due. A file is due when probation ends, when its review date arrives, or after a read of an archived file.
4. The policy engine turns predictions into costs, applies the gates and ranks the moves.
5. Migration workers move files under a rate limit.

**Serving:** Decisions run in batch because a tier choice can wait a day. The only online step is a small rule after an archived file is read, which decides whether to promote it. The read path never waits for the model.

**Labels:** One training example is a pair of a file and a decision date t.

- **Count label:** This is the number of billable reads in [t, t + 90 days).
- **Binary label:** This is 1 if the count is at least one. I also keep a 30-day version, because it arrives sooner.
- **Complete windows:** I use a decision date only when its full window has passed. An unfinished window would mark a file as unread too early.
- **Deleted files:** A deletion ends the storage cost and can trigger an early exit fee. I record the deletion time and fit a simple deletion model.
- **Reader class:** User reads, device sync and system jobs get separate counts. All of them cost money, but only user reads count toward user latency.
- **Repeats:** A file can appear at several dates, so I cap examples per file and weight them back to the real population.

**Features:**

- **Access history:** Time since last read, reads in the last 7, 30, 90 and 365 days, trend, and the mean and spread of gaps between reads.
- **File:** Age, size, coarse type, how it was created, and shared or not.
- **Account:** Active days, number of devices, new device in the last week, and share of old files that get read.
- **Calendar:** Month, holidays, and whether the same date last year had reads. Photo anniversaries and tax season are good examples.
- **Tier state:** Current tier and time in the tier. I use these mostly in the policy, because a tier feature can teach the model its own past choices.

**Temporal leakage:** Every aggregate uses events with a time strictly before t that had also arrived by t. I compute training features with the same point-in-time code that serves them. Three leaks are common:

- A lifetime read count taken from today's table includes future reads.
- Current file metadata, such as a new name or share state, may reflect events after t.
- A random split puts the same future week in both train and test.

I split by decision date. Each training window must end before the validation dates start, so I leave a gap of 90 days between blocks. A second check holds out some accounts, because files of one account behave alike.

**Model and baseline:**

1. **Rule baseline:** Keep a file hot if it was read in the last N days, and tune N on replayed cost. This rule is often strong, so I ship the model only if it lowers replayed cost by more than its upkeep.
2. **Cohort baseline:** Use the mean read rate by type, size and age bucket.
3. **Main model:** Use gradient-boosted trees in two parts. The first part predicts the chance of any read. The second predicts the number of reads given at least one. Their product is the expected count.
4. **Alternative:** One tree model with a Poisson loss is simpler. Read counts vary more than Poisson allows, so a negative binomial loss or the two-part model fits better. If rare bursts matter for capacity or the SLA, I also predict a high quantile of the count.
5. **Later option:** A sequence model over access events is worth a test only if it lowers replayed cost by more than its serving cost.

**Deep dives:**

**1. The decision formula:**

For file f with size s, months H and tier k:

```text
cost(k) = s * storage(k) * H
        + E[retrievals] * (s * retrieval(k) + request(k))
        + move(current -> k)
        + E[early exit fee(k)]
        + slow_read_penalty * E[slow user reads in k]
```

The formula in the report's notes has both a read term and a retrieval term. It works only if they are different charges. In an instant tier, every read pays for retrieval, so I multiply by expected reads. In an offline tier, one restore may serve several reads, so I multiply by the expected number of restores. I never bill the same bytes in both terms.

The costs over 90 days (three months) for the four example files are below. The archive columns include the move, and they leave out the early exit fee and the slow-read penalty. The offline column assumes one restore for each read, which is the most expensive case.

| File | Hot | Instant archive | Offline archive | Decision |
|---|---|---|---|---|
| A, 3 MB, 0.1 reads | $0.000207 | $0.000066 | $0.000070 | Move to instant archive |
| B, 40 MB, 3 reads | $0.002761 | $0.004130 | $0.001812 | Stay hot |
| C, 100 KB, 0.01 reads | $0.0000069 | $0.0000213 | $0.0000316 | Stay hot |
| D, 2 GB, 0.02 reads | $0.1380 | $0.0252 | $0.0220 | Move to instant archive |

Offline archive is cheapest for B and D, but its first byte takes hours, so the latency gate removes it. File C is cold and still stays hot, because the move costs more than it saves.

**2. The break-even point:**

For hot against instant archive over three months, a file saves 0.057 x s dollars of storage. It pays $0.00002 to move and about 0.03 x s + $0.0000096 extra for each read.

- A 3 MB file breaks even at about 1.52 expected reads in 90 days.
- A very large file breaks even near 0.057 / 0.03 = 1.9 reads.
- With zero reads, a file must be larger than about 351 KB to repay the move in 90 days.

A file can therefore have a high chance of one read and still belong in the instant archive. This is why the expected count matters more than the class label. Small files can stay hot, or a packing job can bundle them first.

**3. Hysteresis and migration budget:**

I move a file only if the net saving exceeds a margin, such as 20% of the gross storage saving. With that margin, a 3 MB file must fall below about 1.17 expected reads. A 3 MB file at 1.4 reads would save a tiny amount and stays put, which stops files from moving back and forth.

Bandwidth is limited, so this becomes a knapsack problem. The aim is to maximize total saving, subject to a budget of bytes and requests per day. A good greedy method sorts by net saving per unit of the scarce resource. With two scarce resources, I add a price for each one and tune the prices until both budgets hold.

**4. The latency gate:**

A tier must pass two checks before cost is compared. Its normal first byte time must fit the product limit, and the expected share of slow user reads must fit an error budget.

Offline archive rarely passes for files that a user can open. Suppose at most 1 in 100,000 reads may be slow, out of 6 x 10^11 reads per month. That allows 6 million slow reads. If 10^11 files sit offline, the mean monthly read chance must stay below 0.00006. The extra saving over instant archive is only 3 x 10^8 GB x $0.0004 = $120,000 per month, or 2 cents per slow read. I would reject that trade for user files.

If only hot and offline tiers exist, a 3 MB file saves about $0.000058 per month before retrieval and the move. With a slow read valued at $0.50 of harm, the file must have a monthly read chance below about 0.00012. Old versions and deleted files that await expiry are better candidates.

**5. Class imbalance and calibration:**

About 2% of cold files are read in a month. Accuracy is useless, because "never read" scores 98%. I downsample unread files to save compute, and then correct the output.

If I keep a share b of the negatives, and the model returns q, the true probability is:

```text
p = b*q / (b*q + 1 - q)
```

With b = 0.05, a raw score of 0.50 means a true probability of about 0.048. Class weights distort probabilities in a similar way, so they also need a correction. I then fit isotonic or Platt calibration on a later block of time at the natural class rate. I check calibration by size and age bucket, because an error on large files costs the most.

**6. New files and changing habits:**

- A new file stays hot for 30 days. Its early reads are frequent, and probation also collects history.
- After probation, a file with little history leans on its cohort rate. The estimate moves toward its own history as reads arrive.
- Training uses recent dates with higher weight, and retraining runs monthly or when drift alarms fire.
- A new device can trigger thousands of reads in one account at once. I pause demotions for that account, limit the retrieval rate, and serve previews from the hot tier.
- If features are stale or missing, the file keeps its current tier and new files stay hot.

Reads within one account are correlated. The expected cost still adds up, but the peak load does not average out. I plan retrieval capacity from the replayed 99th percentile hour.

**7. Safe migration:**

1. Copy the bytes to the target tier.
2. Verify the checksum.
3. Flip the pointer in the metadata service with a compare-and-swap on the file version.
4. Delete the old copy after a grace period.

An edit during the copy changes the version, so the flip fails and the worker drops its copy. The idempotency key makes retries safe. Shared or deduplicated content is scored on the reads of all its owners together.

**Offline metrics:**

- **Model:** Report log loss, calibration error, precision-recall AUC and Poisson deviance. Weight them by bytes as well as by file.
- **Policy:** Replay the access log against each policy, and add up storage, retrieval, moves and early exit fees. Report slow reads, bytes moved, the share of files that return within 90 days, and regret against an oracle that knows the future.
- **Comparison:** Always show the all-hot policy, the tuned N-day rule, the model policy and the oracle side by side.

Replay works well here because reads mostly do not depend on the tier. That assumption can fail if a slow open makes a user give up, so the online test must check it. A better AUC with no drop in replayed cost is not a reason to ship.

**Online metrics:**

1. **Shadow mode:** Score files and log decisions without moving anything. Compare predicted and observed reads after 30 days.
2. **Canary:** Move files for 0.1% of accounts, and test rollback for real.
3. **Experiment:** Randomize by account, because the files of one account share a user and arrive in bursts. Keep a long-term holdout of about 1%.
4. **Ramp:** Grow in steps, and require the guardrails to pass at each step.

The main metric is billed cost per account, adjusted for the cost before the test. Guardrails are p99 first byte time on old files, failed opens, abandoned opens and support contacts.

The guardrail is a noninferiority test, so I choose the margin first. Assume a 0.1% failure rate and a margin of 0.005 percentage points, with 5% one-sided error and 80% power. The test needs about 4.9 million old-file reads per arm if reads are independent. A design effect of 10 for account clusters raises that to about 49 million. At 14 old-file reads per account per month, one arm needs about 3.5 million accounts for a month.

Cost needs at least 90 days, because moves are paid at the start and the saving arrives slowly. I report the projected break-even date along with the cost to date.

**Feedback loops:**

- The policy changes what later data looks like. If slow opens reduce reads, the model learns that archived files are cold and keeps them there.
- A small random holdout stays hot whatever the score says. It gives clean labels and a steady measure of savings.
- Every example logs its tier and policy version, so training can control for them.
- One read of an archived file should not always promote it. The file is scored again with the new read included, and it moves only if the usual margin is met.

**Safety and privacy:**

- The model uses permitted metadata and never opens file content. It uses coarse groups in place of exact location.
- Raw access events have a short retention period, and long-term features are aggregates.
- Deleting an account also deletes its events and features.
- I compare slow reads across regions, device ages and account sizes. A gain in the average must not hide harm to one group.
- No model output can delete a user file. It can only suggest a tier.

**Trade-offs:**

| Choice | What I pick | What I give up |
|---|---|---|
| Target | Expected reads, plus the chance of any read | A plain classifier is easier to explain. |
| Model | Boosted trees with calibration | A sequence model may catch complex rhythms. |
| Horizon | 90 days for decisions | Labels arrive slowly, so a 30-day target covers monitoring. |
| Scoring | Batch, only for files that are due | Decisions can be a day old. |
| Unit | One file | One account is simpler, but it mixes hot and cold files. |
| Archive tier | Instant archive for user files | Offline storage is slightly cheaper. |
| Buy or build | Compare with the provider's automatic tiering | Automatic tiering charges a fee per object but needs no model. |

I would raise the last row myself. If a provider feature or the tuned rule gets most of the oracle saving, the model may not be worth its upkeep.

**Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Access habits drift | Observed over predicted reads, by cohort | Retrain, and raise the margin until the ratio recovers |
| Missing access events | Event count against storage request count | Pause demotions, because silence looks like cold data |
| Retrieval cost jumps | Actual against forecast cost, hourly by region | Pause demotions and find the cohort or job behind it |
| A system job scans archived files | Reads by reader class | Throttle the job, and make it use a manifest |
| Files bounce between tiers | Share that returns within 90 days | Raise the margin, and lock files for the minimum stay |
| First byte time grows | p99 on archive reads, error budget burn | Pause, serve previews, and promote affected files |
| Price table is wrong | Forecast against the invoice | Reject price changes above a set limit without review |
| Migration stalls | Queue age and checksum failures | Retry with the same key, and keep the source copy |

Labels take 30 to 90 days, so I need earlier signals. Observed reads in the first 7 days after demotion can be compared with the 7-day prediction, and that catches trouble in a week.

**Rollback:** It has three levels, and each one costs more than the last.

1. Pause new demotions. This takes effect at once and costs almost nothing.
2. Return to the previous model or to the N-day rule.
3. Move the affected files back to hot.

The third level is slow. A cohort of 10 million accounts with 700 archived files each holds 21 PB. At 135 GB per second, the move takes about 43 hours. Retrieval costs about $630,000, plus request charges and early exit fees. This is why the ramp is gradual, and why the archive tier must be fast enough to serve reads while we recover.

**Follow-ups:**

1. **Why is a 0.5 cutoff wrong?** The two mistakes have different costs, and those costs depend on size. The cutoff comes from the break-even formula for each file.
2. **When does the count matter more than the chance?** It matters when every read is billed, as in an instant tier. The chance of any read matters when one restore serves all reads, or when one slow read breaks a promise.
3. **How do you undo downsampling?** Use p = b*q / (b*q + 1 - q), and then calibrate on later data at the natural rate.
4. **What happens with a new phone?** The reads come in one burst for one account. Previews come from the hot tier, originals arrive under a rate limit, and demotions pause for that account.
5. **The bill rose in week one. Is the policy broken?** It may be fine, because moves are paid first. I compare the bill with the forecast curve, and I worry only if retrieval or move cost is above that curve.
6. **How do you go to five tiers?** The prediction stays the same. The policy computes one cost per tier, applies the gates and takes the minimum. Only the price table and the gates grow.
7. **How long is a rollback?** Pausing is immediate. Moving 21 PB back takes about 43 hours at the assumed bandwidth and costs about $630,000 in retrieval.

**What a strong answer shows at each level:**

- **Mid level:** The candidate defines a label with a clear window, splits by time, and trains a boosted tree. They compare against a recency rule and mention imbalance and monitoring.
- **Senior (the reported level):** The candidate separates prediction from decision and writes the cost formula without counting retrieval twice. They derive a break-even point, explain calibration, and handle new files. They judge the policy by replayed cost, and they give a rollout with guardrails.
- **Staff:** The candidate questions the premise first, with the tuned rule and provider tiering as real options. They treat migration bandwidth as a budgeted optimization and price the rollback. They also spot correlated reads, feedback from slow opens, and minimum stay fees.

**Plan for a 45-minute round:** Spend 5 minutes on questions, 5 on scale, 10 on labels and features, 10 on the policy, 10 on evaluation and rollout, and 5 on failures. This question came up inside a resume deep dive, so have a two-minute version ready as well.
