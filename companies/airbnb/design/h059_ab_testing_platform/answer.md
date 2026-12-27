# h059: Design an A/B testing platform, design answer

The traffic numbers in this answer are assumptions made for practice. The source gives no scale. Say your own numbers aloud and confirm them before you use them.

**Main idea:** Assignment is a pure function of a fixed salt and the user ID, so every client computes it locally from a cached configuration. The platform logs an exposure only when the user reaches the change. A separate pipeline joins outcomes to first exposures and runs the statistics.

**Clarify:**

| Question | Choice here |
|---|---|
| Who creates experiments? | Internal product teams create them, and a reviewer approves each one. |
| Where do decisions happen? | They happen in backend services, web pages and mobile apps. |
| What is the unit of randomization? | It is the logged-in user, or the device on logged-out pages. |
| How fast must a decision be? | It takes under 1 ms inside a process and under 20 ms at p99 through the remote API. |
| How fresh are results? | Health checks take minutes, and official results are daily. |
| How fast must a kill switch work? | It reaches servers within 60 seconds. Open apps get it within about 5 minutes. |
| What happens when the platform is down? | Pages keep working on the last known configuration or on the default. |

The scope is setup, assignment, exposure logging, metrics and stopping. Automatic traffic shifting (bandits) is out of scope. The two most important properties are correct results and no harm to the product when the platform fails.

**Scale:**

The peak factor is 5 times the average, and one day has 86,400 seconds.

| Quantity | Arithmetic | Average | Peak |
|---|---|---|---|
| Page requests | 100M users x 20 = 2B per day | 23k/s | 116k/s |
| Decisions | 2B x 30 checks = 60B per day | 694k/s | 3.47M/s |
| Exposures | 100M x 2 sessions x 10 experiments seen = 2B per day | 23k/s | 116k/s |
| Outcome events | 100M x 30 = 3B per day | 35k/s | 174k/s |
| App configuration checks | 100M x 2 sessions = 200M per day | 2.3k/s | 11.6k/s |

| Data | Arithmetic | Size |
|---|---|---|
| Exposure events | 2B x 500 bytes | 1 TB per day |
| Outcome events | 3B x 300 bytes | 0.9 TB per day |
| Events for 400 days | 1.9 TB / 5 (assumed columnar compression) x 400 | 152 TB for one copy |
| First-exposure table | 1,000 experiments x 5M subjects x 50 bytes | 250 GB |
| Full configuration | 1,000 experiments x 2 KB | 2 MB before compression |

The numbers lead to three choices:

- **Decide locally:** A remote call per decision would mean 3.47M calls per second at peak. A local hash that takes about 2 microseconds uses only 3.47M x 2 µs = 7 CPU cores across the whole fleet.
- **Cache the whole configuration:** It is 2 MB, so every server can hold it in memory. A phone receives only the experiments for its platform. About 100 of them take 200 KB before compression.
- **Buffer the events:** Ingestion peaks near 290k events per second and about 110 MB per second (116k x 500 bytes + 174k x 300 bytes). A partitioned durable log handles this rate.

**API:**

```text
Control plane
POST  /v1/experiments                     -> {experiment_id, version: 1, status: "draft"}
PATCH /v1/experiments/{id}  If-Match: 3   -> {version: 4}, or 412 if someone else edited it
POST  /v1/experiments/{id}/transition     {to: "review" | "scheduled" | "running" | "stopped"}
POST  /v1/experiments/{id}/kill           {reason}
GET   /v1/experiments/{id}/results?as_of=&segment=

Configuration delivery
GET   /v1/config?platform=ios&app_version= If-None-Match: "8841"  -> 200 snapshot, or 304

Remote decision, for secret or fast-changing rules
POST  /v1/decide  {subject_id, attributes, experiment_keys[], context}
      -> [{experiment_id, variant, config_version, decision_id, reason}]

Events, sent in batches
POST  /v1/events  {events: [{event_id, type, ...}]}  -> 202
```

```python
variant = client.get_variant("new_card", subject, default="A")  # never raises, no network call
render(variant)
client.log_exposure("new_card", subject)                         # called where the variants differ
```

- **Safe default:** The caller passes the default. An unknown experiment, a bad rule or a missing configuration returns that default with a reason code.
- **Separate calls:** Reading a variant and logging an exposure are two calls, because prefetching code reads variants that the user may never see.
- **One snapshot per request:** The client pins one configuration for a page request or an app session, so the screen does not change halfway.

**Data model:**

```text
experiment(experiment_id PK, key UNIQUE, owner, hypothesis, unit, layer_id, status, current_version)
experiment_version(experiment_id, version, PK(experiment_id, version),
    start_time, end_time, eligibility_rule JSON, assignment_salt,
    variants [{id, weight}], default_variant, primary_metric, guardrails[],
    planned_sample_size, stopping_rule, created_by, approved_by)
layer(layer_id PK, layer_salt, unit)
slot_allocation(layer_id, slot_start, slot_end, experiment_id, valid_from, valid_to)
metric_definition(metric_id, version, numerator, denominator, window_days, winsor_cap, direction)
audit_log(actor, action, before, after, time)

exposure(event_id, event_time, received_time, subject_id, unit, experiment_id, variant_id,
    config_version, decision_id, app_version, platform, country)
outcome(event_id, event_time, received_time, subject_id, type, value, currency, order_id)
first_exposure(experiment_id, subject_id, variant_id, first_time, attributes_at_exposure)
result(experiment_id, metric_id, variant_id, as_of, n, sum, sum_sq, estimate, ci_low, ci_high, p_value)
```

The control plane uses a relational database, because edits are rare and need transactions. An exclusion constraint on `(layer_id, slot range, valid period)` stops two owners from taking the same slots. A published version never changes, so an edit creates a new row. Raw events go to partitioned columnar files in a warehouse and stay unmodified until retention or a deletion request removes them.

The lifecycle is draft, review, scheduled, running, stopped and archived. Before publishing, the service checks that weights sum to 100%, that slots do not overlap, that the rule parses, and that a primary metric and a sample size exist.

**Architecture:**

```text
 Teams -> UI/API -> [Control plane] -> SQL database
                          | publish immutable snapshot 8842
                          v
                 [Object store + CDN / regional cache]
                   |               |              |
            backend client    web client     mobile client      [Decision service]
             (in memory)     (page or edge)  (disk + memory)    same evaluation library
                   \               |              /                   |
                    \-------- exposures and outcomes -----------------/
                                   v
                     [Event gateway: validate, stamp time]
                                   v
                       [Durable partitioned log]
                        |                     |
              [Stream job, minutes]   [Raw events in warehouse]
              counts, SRM, crashes            v
                        |             [Batch job, daily]
                        |             dedupe -> first exposure -> join -> metrics -> statistics
                        v                     v
                 alerts, auto-stop    [Results store] -> dashboard
```

A request follows this path:

1. The backend reads variants from memory for user u6 and renders the page.
2. The client logs an exposure when the changed card enters the screen, and it sends events in batches.
3. The gateway checks the schema, adds the server time and writes to the log. It returns 202 after the log confirms the write.
4. The stream job updates health counts. The daily job builds the official numbers from raw events.

**Deep dives:**

*1. Stable assignment and exact split*

```python
def bucket(salt, subject_id):
    digest = hmac.new(salt.encode(), subject_id.encode(), hashlib.sha256).digest()
    return int.from_bytes(digest[:8], "big") % 10_000

def decide(exp, layer, subject, attributes):
    slot = bucket(layer.salt, subject)                 # does this user belong to this experiment?
    if not exp.owns_slot(slot):             return exp.default, "not_in_slots"
    if not exp.is_eligible(attributes):     return exp.default, "not_eligible"
    return exp.variant_for(bucket(exp.salt, subject)), "assigned"
```

- **Why it is sticky:** The output depends only on the salt, the ID and the ranges. No server stores a per-user row, and every server gives the same answer.
- **Why the version stays out of the hash:** An edit to a description creates a new version. I checked this with 1 million synthetic IDs (`u0` to `u999999`) and the salts from `question.md`. When the version was added in front of the salt, going from version 3 to 4 moved 49.96% of the IDs to the other variant.
- **Why the split is right:** The hash spreads IDs evenly. In the same check, 500,279 of 1 million IDs landed in A. The real split still varies a little by chance, so the platform tests it instead of expecting an exact 50/50.
- **Why there are two hashes:** The layer salt chooses the experiment, and the experiment salt chooses the variant. With one shared hash, a 20% slot range would hold only users with low bucket numbers, and they would all get A. With two salts, A received 50.01% of the 200,295 IDs in slots 0 to 1999.
- **How to ramp safely:** Add slots to the experiment and keep the variant split fixed. Existing users then keep their variants, and new users join both arms at the same rate.
- **When storage is needed:** A stored assignment helps when identity changes or when a rule can move a user out of the experiment. It costs a lookup and a new dependency, so it is an option per experiment.

*2. Layers, exclusion and priority*

- **Rule:** Experiments that change the same surface share a layer and own separate slot ranges. A user has one slot per layer, so the user joins at most one of them.
- **Different layers:** Each layer has its own salt, so assignments in two layers are independent. A user can be in many experiments at once, which gives far more test capacity.
- **Priority:** A per-request rule such as "take the eligible experiment with the highest priority" changes the lower experiment's population. It loses every user who qualifies for the higher one. Both arms lose them equally, so the comparison stays fair, but the result no longer describes the intended population. I use priority when owners ask for slots, and the slots then settle the request.
- **Cost of eligibility:** A user whose slot belongs to an experiment that rejects them gets no experiment in that layer. This wastes some traffic, but it keeps each population clear.
- **Reusing slots:** Users who just left an experiment may still behave differently. The next experiment gets a new salt, which spreads the old arms evenly over the new ones.

*3. Exposure and attribution*

- **Exposure point:** The event fires where the experiences first differ, for both arms. Logging every assigned user adds people who never saw the change, and they dilute the effect.
- **Duplicates:** The client creates `event_id` once and reuses it for retries. The batch job removes repeated IDs, and `first_exposure` keeps one row per subject and experiment. The client also sends at most one exposure per experiment per session.
- **Join rule:** An outcome counts for a subject when `first_time <= event_time < first_time + window`. The variant never changes, so the first exposure is a clean start. Using the latest exposure would restart the clock for frequent visitors, and it could drop an earlier conversion.
- **Several experiments:** One booking counts in every experiment that the user had seen. The arms of each experiment are compared separately, so this is not double counting.
- **Trusted outcomes:** Bookings and payments come from backend services, because a client can lose or fake them. Clicks come from the client.
- **Late events:** Phones can be offline and can have wrong clocks. The gateway stores a server time and estimates the clock offset. The daily job recomputes the last several days, and an event outside the limit is counted and reported.
- **Complete windows:** The final result includes only subjects whose full window has passed. Otherwise recent users look as if they do not convert.

*4. Metrics and significance*

```sql
WITH per_subject AS (
  SELECT f.variant_id, f.subject_id,
         COUNT(DISTINCT o.order_id)  AS orders,
         COALESCE(SUM(o.value_usd), 0) AS revenue
  FROM first_exposure f
  LEFT JOIN bookings_dedup o                      -- one row per order_id
    ON  o.subject_id = f.subject_id
    AND o.event_time >= f.first_time
    AND o.event_time <  f.first_time + INTERVAL '7' DAY
  WHERE f.experiment_id = :exp
    AND f.first_time <= :as_of - INTERVAL '7' DAY
  GROUP BY f.variant_id, f.subject_id)
SELECT variant_id,
       COUNT(*)                                            AS exposed_subjects,
       AVG(CASE WHEN orders > 0 THEN 1.0 ELSE 0.0 END)     AS conversion_rate,
       SUM(revenue) / NULLIF(SUM(orders), 0)               AS average_order_value,
       AVG(revenue)                                        AS revenue_per_subject
FROM per_subject GROUP BY variant_id;
```

- **Conversion rate:** Use a two-proportion z-test. A chi-square test on the same 2 x 2 table gives the same p-value, and a Bayesian comparison is another valid choice. Suppose A converts 5,000 of 100,000 users and B converts 5,200 of 100,000. The pooled rate is 0.051, and the standard error is sqrt(0.051 x 0.949 x 2 / 100,000) = 0.000984. Then z = 0.002 / 0.000984 = 2.03 and p = 0.042. The 95% interval for the lift is about 0.007 to 0.393 percentage points. The result passes 0.05, but the true lift could be close to zero.
- **Average order value:** The number of orders is itself random, and one user can place several orders. A plain t-test on orders treats them as independent, which is wrong. Use the delta method or a bootstrap that resamples users.
- **A warning about average order value:** A treatment can add many cheap bookings. The average then falls while total revenue rises. I would make revenue per exposed subject the decision metric and show the average as an explanation.
- **Skewed revenue:** Cap extreme values at a limit fixed in advance, use Welch's t-test with large samples, and report the uncapped number as well.
- **Sample size:** To detect a lift from 5.0% to 5.1% with 80% power at the 5% level, each arm needs (1.96 + 0.84)² x (0.05 x 0.95 + 0.051 x 0.949) / 0.001² = about 752,000 users. At 200,000 new subjects per day, two arms need 7.5 days. I would run 14 days to cover two full weeks, and then wait 7 days for the last windows to finish.
- **Less variance:** Adjusting for each user's behavior before the test (CUPED) lowers variance when past and present behavior are correlated. This shortens tests without changing the assignment.
- **Peeking:** In a simulation of 40,000 tests with no real effect, 14 equally spaced checks at p < 0.05 gave a false alarm in 22.2% of them. Either fix the end date and hide the decision until then, or use a sequential method that allows repeated looks.
- **Many metrics:** With 20 independent metrics and no real effect, the chance of at least one false alarm is 1 - 0.95^20 = 64%. Fix one primary metric, and correct the others for multiple tests.

*5. Configuration rollout, stop and rollback*

- **Publishing:** The control plane writes snapshot 8842 to an object store and then moves a pointer. Servers poll every 30 seconds with a random delay. The regional cache lasts 10 seconds, so a change arrives well within 60 seconds. Phones check when the app opens and every 5 minutes while it is in use.
- **Applying:** The client checks a checksum, parses the snapshot, and then swaps one reference in memory. If any step fails, it keeps the old snapshot.
- **Consistency:** During a rollout, some servers hold version 8841 and others hold 8842. A running experiment has fixed salts and ranges, so both versions give the same variant. A ramp can flicker for a few seconds for new users, and `config_version` in each event shows it.
- **Stop:** No new users enter, and everyone gets the default experience. Outcome collection continues until the last windows finish.
- **Kill:** The snapshot marks the experiment as off, and clients return the default at once. The result is labeled as ended early.
- **Ship:** The winning variant becomes the default through a normal feature flag at 100%. The team then deletes the losing code path.
- **History:** None of these actions edits exposures or past versions. An analyst can rebuild any result from raw events and the versions in force at that time.

*6. Privacy*

- **Collection:** Store only the attributes that analysis needs, and use coarse ones such as country.
- **Identity:** Events carry a pseudonymous ID. The table that maps it to an account sits in a separate store with tighter access.
- **Deletion:** Removing a person deletes the mapping row and schedules deletion of their raw rows. Published totals without personal data stay.
- **Consent:** When a region requires consent and the user declines, the client sends no analytics events and serves the default.
- **Secret rules:** A phone receives readable configuration, so names of unreleased features and sensitive rules stay out of it. Those experiments use the decision service.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Local evaluation by default | It needs no network call and survives an outage. | The configuration can be stale, and each language needs a client. | I use the decision service for secret or fast-changing rules. |
| Hash instead of stored assignment | It needs no storage and gives the same answer everywhere. | It cannot follow a change of identity. | I store assignments for tests that cross login. |
| Slots instead of runtime priority | Each experiment has a clear population. | Some slots go to users who are not eligible. | I would use a priority order if a layer runs out of traffic. |
| Exclusive layers | Conflicting changes never meet. | Each experiment gets less traffic, so it runs longer. | I use separate layers when changes do not touch each other. |
| Daily official results | They are complete and repeatable. | Teams wait for a day. | The stream path covers safety checks in minutes. |
| Fixed-length tests | They are simple and have the most power for a given size. | Teams cannot stop early for a win. | I use a sequential method when early stopping matters. |

A stale configuration is acceptable for a normal change, so the design chooses availability. The control plane chooses consistency, because two owners must never hold the same slots.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Control plane is down | Nobody can edit. | Clients keep the last snapshot, and running tests continue. |
| CDN or cache is down | Changes do not spread. | Clients keep the snapshot on disk. A new server without one returns defaults and raises an alert. |
| Bad snapshot is published | Many pages could change. | Validation and a small canary group come first. One click restores the previous pointer. |
| One arm crashes the app | Users are harmed, and crashed clients lose exposures. | The stream job compares crash rates by arm and stops the test. |
| Event gateway is down | Events are delayed. | Clients buffer on disk with a size limit and retry with backoff. |
| Events are lost in one arm | The result is biased. | The SRM check blocks the result. |
| Batch job runs twice | Counts could double. | Each run replaces a whole partition, so a rerun gives the same output. |

- **Sample ratio mismatch (SRM):** This check compares the real split with the planned split by a chi-square test. For 50,000 and 48,800 users, the expected count is 49,400 each. The statistic is 2 x 600² / 49,400 = 14.6, and p is about 0.0001. The platform hides the lift below p = 0.001 until someone finds the cause.
- **Platform health:** Watch decision errors, the default rate by reason, the age of the snapshot on clients, ingestion lag and duplicate rate. Compare client booking events with the booking database to measure loss.
- **Correctness check:** Run A/A tests all the time, where both arms are identical. About 5% of them should show p < 0.05. A much higher rate points to a bug in assignment, logging or variance.
- **Guardrails:** Every test also tracks crash rate, page latency, cancellations and support contacts.

**Follow-ups:**

1. **Login in the middle of a visit:** Choose the unit by the surface. A test on logged-out pages uses the device ID before and after login. A test on checkout uses the user ID and starts after login. A person with two devices can see both arms in a device test, so the analysis counts such cases through the identity mapping and reports results with and without them.
2. **Moving from 5% to 50%:** Do not change the variant weights during the run. Pooling days with different splits can bias the result, because weekday and weekend users differ. Instead, start with a small slot range split 50/50 and add slots. If the weights must change, start a new phase with a new salt and analyze it separately.
3. **50,000 against 48,800:** This is a sample ratio mismatch, so do not read the lift. Break the counts down by platform, app version, day and country. Typical causes are a redirect in one arm, a crash before logging, an exposure in the wrong place, or bot filtering that treats the arms differently. Fix the cause and run the test again.
4. **Daily checking:** Repeated looks raise the false alarm rate, to about 22% for 14 looks in the simulation above. Use the planned end date or a sequential method.
5. **Configuration service down for an hour:** Users see no change. Servers and phones use their last snapshot, and scheduled start and end times still work because they are in it. A kill cannot spread, so critical features also need a separate flag inside the product.
6. **Marketplace interference:** Treated guests can book homes that control guests wanted. The control rate falls, and the measured lift is too large. Randomize whole markets, or switch a market between arms over time. Both options have fewer units, so they need larger effects or longer tests. The analysis must use the market or the time block as the unit.
7. **Interactions between layers:** Independent salts give all four combinations of two tests. Compare the lift of test 1 among users in each arm of test 2. Scan only pairs with large overlap on the primary metric, and correct for the number of pairs. Real conflicts move to one layer.
8. **A new ranking model:** The variant selects the model version, and the exposure fires when results appear. Offline ranking scores choose the candidates, and the online test decides. Log the features used at serving time. Keep in mind that both models learn from data that the current model shaped. Add latency as a guardrail, and use a market-level test when homes are scarce.

**What a strong answer shows at each level:**

The report has no level tag. Reports about the process say that G7 and above get one design round and that G9 and above get two. The descriptions below are this bank's own judgment.

- **G7:** The candidate gives a working path from setup to results. The hash is deterministic, exposure differs from assignment, events are deduplicated, and one significance test is correct.
- **G8:** The candidate also justifies local evaluation with arithmetic, separates the two hashes, handles ramps and logins, and raises SRM and peeking without a prompt. Failures have a safe default.
- **G9:** The candidate treats trust in results as the product. The answer covers interference in a marketplace, shared metric definitions, A/A tests, review rules and slot ownership across teams. It also names what to build first and what to leave out.

**Order for a 60 minute round:** Spend 5 minutes on questions, 5 on scale, 10 on the API and data, and 10 on the diagram. Spend 20 on assignment, attribution and statistics, and 10 on failures and trade-offs. If time is short, protect the assignment and exposure parts.
