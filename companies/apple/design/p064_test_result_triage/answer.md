# p064 answer: Finer test result classes and triage

**Short version:** Store execution status, cause, severity, confidence, owner and disposition as separate fields. Classify with ordered rules, group failures by signature, and use a small number of retries as evidence. Grade benchmarks by effect size and a confidence interval against a baseline distribution. Send people only new, uncertain or high-impact results, and audit a random sample of everything closed automatically.

All scale numbers and thresholds below are assumptions for the interview. They are not reported facts.

## **Clarify:**

I would ask these questions first.

1. How many tests, device setups and builds run each day, and how many fail?
2. What does a result control? It could block a merge, block a release or only inform a team.
3. Which tests have several valid outputs, and can we list them or bound them?
4. Is a missed regression worse than a false alarm? For crashes and data loss I assume that it is much worse.
5. Do ownership data and a bug tracker with an API exist?
6. How many repeated runs can the lab afford for a benchmark?

**Goals:** Every failure gets a class, a confidence, an owner and a next action. A crash reaches its owner within 10 minutes, and other failures are triaged within 1 hour.

**Non-goals:** I will not redesign the test scheduler, the device lab or the bug tracker.

## **Scale:**

**Regression volume:**

```text
4,000 tests * 5 device setups * 5 builds     = 100,000 results/day
100,000 / 86,400 s                           = about 1.2 results/s on average
60% of them in a 4 hour night window: 60,000 / 14,400 s = about 4.2 results/s
2% failures                                  = 2,000 failures/day
```

**Review load today, if a person reads every failure for 3 minutes:** 2,000 * 3 = 6,000 minutes, which is 100 hours a day.

**Planned mix of the 2,000 failures:**

| Cause | Share | Count per day |
|---|---|---|
| Suspected false failure | 30% | 600 |
| Known issue | 30% | 600 |
| Infrastructure | 25% | 500 |
| New product failure | 15% | 300 |

**Review load after the change:**

```text
300 new failures group into about 60 signatures * 10 min = 600 min = 10.0 h
100 low-confidence failures * 3 min                      = 300 min =  5.0 h
2% audit of the other 1,600 = 32 * 3 min                 =  96 min =  1.6 h
Total = 192 review items, about 16.6 h/day
Manual-review rate = 192 / 2,000 = 9.6%
```

This rate counts one signature group as one review item. If each failure in a reviewed group counts, the figure is (300 + 100 + 32) / 2,000 = 21.6%. I would report both, so that grouping does not make the gain look larger than it is.

**Retry cost:** The 600 suspected false failures and 300 new failures get up to 2 extra runs, which is 1,800 runs. The 500 infrastructure failures get 1 run on another host. The total is 2,300 extra runs, or 2.3 percent of daily volume.

**Storage:**

```text
Passing logs: 98,000 * 50 KB            = 4.9 GB/day
Failing runs: (2,000 + 2,300) * 20 MB   = 86 GB/day
Total about 91 GB/day, or about 2.7 TB for 30 days
Result rows: 100,000 * 1 KB = 100 MB/day, or about 37 GB/year
```

**Benchmark volume:**

```text
200 benchmarks * 3 setups * 5 builds * 5 repeats = 15,000 runs/day
15,000 runs * 4 min = 1,000 device hours/day, or about 42 devices running all day
200 * 10 metrics * 3 setups * 5 builds = 30,000 metric verdicts/day
```

**What the numbers mean:** The write rate is small, so one relational database and one queue are enough. The hard parts are label quality, device time and false alarms. If no metric had changed, a one-sided 5 percent test would still raise 30,000 * 0.05 = 1,500 false alarms a day. A plain significance test is therefore not a usable grading rule.

## **API:**

```text
POST /v1/results                 the runner reports one finished attempt
  key: (run_id, test_id, config_id, attempt)     a repeat call has no extra effect
  body: exit_reason, assertion_id, output_digest, artifact_uris, host_id,
        build_id, test_version, started_at, ended_at

POST /v1/benchmark-samples       the runner reports samples and the environment check
GET  /v1/runs/{run_id}/summary   gate status, counts by class, open reviews
GET  /v1/failures?class=&owner=&state=     triage queue with a cursor
POST /v1/failures/{id}/corrections         new field values, reason, reviewer
PUT  /v1/metrics/{id}/policy               creates a new policy version, needs owner approval
POST /v1/quarantines                       test_id, scope, owner, reason, expires_at
POST /v1/waivers                           build_id, failure_id, approver, reason, expires_at
```

The gate has three answers: `pass`, `block` and `incomplete`. A required test that only hit infrastructure errors is `incomplete`. It must never count as a pass, because the product was not tested.

## **Data model:**

One result field cannot hold everything, because the values answer different questions. I store six fields.

| Field | Question | Values |
|---|---|---|
| execution_status | What did the runner see? | passed, assertion_failed, crashed, timed_out, infra_error, aborted |
| cause | Where does the evidence point? | product, test, infrastructure, unknown |
| severity | How bad is it for the user? | blocker, critical, major, minor, none |
| confidence | How sure is the triage? | confirmed, likely, suspected_false, unknown |
| owner | Who acts? | component team, test owner, infrastructure team |
| disposition | What did we do? | new_bug, linked_known_issue, retrying, quarantined, needs_review, closed |

**Main tables:**

- `result`: This holds one immutable row per attempt, with build, device setup, host, test version and log locations.
- `failure_case`: This holds one row per test, setup and run. It points to all attempts and the current classification.
- `classification`: This is append-only. It holds the six fields, the rule version, the evidence and the author, which is either a rule or a person.
- `signature`: This holds the fingerprint, the fingerprint version, first and last seen times and the linked issue.
- `known_issue`: This holds the bug id, state, affected builds and setups, expected severity and expiry date.
- `test_policy`: This holds the oracle type, component, retry limit and default severity.
- `test_health`: This holds the flake rate by test, platform, build line and lab.
- `metric_policy`: This holds direction, noise model, minimum samples, bands, absolute limit, owner and version.
- `baseline`: This holds the sample distribution for a metric and setup, plus the builds that formed it.

**Class table:** The display label comes from the six fields.

| Class | Evidence | Extra metadata | Next action |
|---|---|---|---|
| Crash | Process death, kernel panic, failed boot or data corruption | Symbolized stack, crash report, last test step | File or update a bug at once, and page the owner if a release line is affected. Retry only to measure how often it happens. |
| Blocking functional failure | A core flow cannot finish and no workaround exists | Failed step, number of blocked tests | File a bug, block promotion and escalate. |
| Major functional issue | A core scenario fails repeatedly, or a workaround exists | Expected and actual output, repeat count | File a bug and route it to the component team. |
| Minor issue | An edge case or cosmetic check fails | Screenshot or output difference | File at low priority, or add it to a weekly batch. |
| Known issue | The signature and scope match an open tracked issue | Issue id, match score, occurrence count | Link it and add to the count. Do not file again. Keep the original severity. |
| Infrastructure failure | The device was offline, or the lab, network or harness failed | Host, lab, harness version, health checks | Run once on another host and route to the infrastructure team. Leave it out of product failure counts. |
| Suspected false failure | The output is outside the oracle, but repeats or history show instability | Attempts, flake rate, oracle version | Retry at most twice, then send it to the test owner. |

## **Architecture:**

```text
 Test runners and device lab
        |  results, samples                       | logs, crash reports
        v                                         v
 +-------------+     +--------------+      +--------------+
 | Ingest API  |---->| Durable queue|      | Object store |
 +-------------+     +------+-------+      +------+-------+
                            |                     |
              +-------------+-------------+       |
              v                           v       |
     +------------------+       +------------------+
     | Regression path  |<------| Benchmark path   |  both read artifacts
     | 1 normalize      |  bug  | 1 validity check |
     | 2 infra check    |  as   | 2 compare        |
     | 3 signature      | needed| 3 grade          |
     | 4 known issue    |       | 4 confirm        |
     | 5 oracle, repeat |       +---------+--------+
     | 6 severity       |                 |
     +--------+---------+                 |
              +-------------+-------------+
                            v
              +--------------------------+      +---------------+
              | Relational DB            |----->| Dashboards,   |
              | results, classes, policy |      | release gate  |
              +------------+-------------+      +---------------+
                           v
              +--------------------------+
              | Action worker (outbox)   |
              +--+--------+--------+-----+
                 v        v        v
             Scheduler  Bug     Pager and
             (retries)  tracker review queue
                                   |
                                   v
                       Corrections -> labeled set -> rule changes
```

**Flow of one failure:** The API writes the attempt and queues it. The regression path classifies it and stores the evidence. The same database transaction writes the planned action to an outbox table. A worker then performs the action, so a crash of the service cannot lose it. The worker uses a key for each signature and branch, and that key stops duplicate bugs after a retry.

## **Deep dives:**

### 1. Rule order for a failure

```text
classify(case):
    if there is evidence of a crash, panic or data corruption in the product:
        status = crashed, cause = product, severity = blocker or critical
    elif the harness or host health check failed:
        cause = infrastructure, severity = none, confidence = likely
        run once on another host
    else:
        apply the test oracle
        if the output is valid: mark it passed, record the variation and stop
        severity = policy(component, failed step, workaround, blocked tests)

    signature = fingerprint(case)
    if the signature matches an open issue in the same scope:
        link the issue, keep the severity, confidence = likely
    elif cause is not infrastructure:
        run up to 2 repeats and set the confidence
    if confidence is unknown, severity is blocker,
       or a product failure has a new signature:
        add the case to the review queue
```

I check for a crash before I check the host. A product kernel panic can take the device offline, and it then looks like a lab problem. Two comparisons help to separate the causes. One build that fails on many hosts points to the product. One host that fails across many builds points to the lab.

### 2. Crash against minor failure

Severity depends on user impact. It does not depend on how loud the failure looks. I use four inputs.

1. **Effect:** Data loss, a failed boot or a crash starts at critical or higher.
2. **Reach:** A core flow scores higher than an edge case.
3. **Workaround:** A failure with a workaround drops from blocker to major.
4. **Spread:** Many blocked tests or many affected setups raise the level by one.

Repeat rate belongs to confidence. A crash seen once in three runs is still critical, and the team knows less about its cause.

### 3. Valid variation in output

This part removes false failures at the source, so it comes before retries. Each test declares its oracle.

| Output type | Oracle |
|---|---|
| A few valid answers | A set or matrix of accepted outputs |
| A number | A tolerance range |
| A random process | A statistical band over several runs |
| A large or unordered output | Invariants, such as sorted order, equal counts or a valid schema |

Every accepted output needs a review and a reason. Otherwise the accepted set slowly grows until it hides real bugs. I also test each oracle with a few outputs that are wrong on purpose.

### 4. Retries, and why mixed results are not proof of a flaky test

The simple rule is a good start. If both repeats fail with the same signature, the failure is likely real. If the outcomes are mixed, it is suspected to be false.

The arithmetic shows two kinds of error, if the runs are independent.

- A flaky test that fails 20 percent of the time fails both repeats with probability 0.2 * 0.2 = 4 percent. The rule then reports a false bug.
- A real bug that appears in 50 percent of runs fails both repeats with probability 0.5 * 0.5 = 25 percent. The rule therefore calls it flaky in 75 percent of cases.

The second error is dangerous. For a mixed result I compare the failure rate on the new build with the rate on the last good build. For example, 8 failures in 20 runs against 0 in 20 gives a one-sided Fisher exact p value of about 0.0016. That points to a product change. I spend those 40 runs only on important tests, or when the test had a clean history.

**Quarantine:** A test enters quarantine only when its flake rate passes a set limit, such as 2 percent over at least 200 runs. It needs an owner and an expiry date, such as 14 days. It still runs and reports, but it does not block. A crash inside a quarantined test is still filed. After expiry the test blocks again, or its owner must renew it with a reason.

### 5. Signatures and known issues

I build the fingerprint from the exception type, the component and the top 5 product stack frames. I first remove addresses, timestamps, ids and line numbers. A failure without a stack uses the assertion id and a normalized message.

A generic message such as "timeout" is too broad to match alone. It also needs the test step and component. A known issue matches only inside its builds and setups. The link reopens for review if the count jumps, the severity rises or the bug was marked as fixed.

### 6. Benchmark grading

Each metric has a direction, a baseline distribution, an expected variance, a minimum sample count and bands that its owner approved. The regression percentage always uses positive numbers for worse results.

```text
lower is better:   r = (current - baseline) / baseline * 100
higher is better:  r = (baseline - current) / baseline * 100
```

I use medians for `current` and `baseline`, and a two-sided bootstrap 99.8 percent confidence interval [lo, hi] for r. That leaves 0.1 percent in each tail, which matches the error rate used for the sample sizes below. The rules run in this order, with the sample bands.

| Step | Condition | Grade | Action |
|---|---|---|---|
| 1 | The environment check failed or samples are missing | Invalid | Run again. Give no grade. |
| 2 | An absolute product limit is clearly broken | Severe | Escalate and block the release. |
| 3 | r is under 3 and hi is under 5 | Normal | Pass and store the value. |
| 4 | lo is 0 or less, or r is under 3 and hi is 5 or more | Inconclusive | Add samples up to a cap, then ask a person. |
| 5 | r is from 3 to under 5 | Acceptable, on watch | Notify the owner and follow the trend. |
| 6 | r is from 5 to under 10 | Concerning | Confirm with a second run set, file a bug and block promotion if the policy says so. |
| 7 | r is 10 or more | Severe | Confirm, escalate and block the release. |

If several related metrics are concerning at once, the grade rises to severe. The inconclusive grade matters because a wide interval means that we do not know. It must not be reported as normal.

**Check on the examples:** I assume narrow intervals. Connection time moves from 200 to 212 ms, so r is 6 percent and the grade is concerning. Throughput falls from 500 to 440, so r is 12 percent and the grade is severe. Memory moves from 100 to 102 MB, so r is 2 percent and the grade is normal.

**How many samples:** Suppose the baseline has 20 runs, and s is the run-to-run standard deviation in percent. I want to detect a change d with a one-sided error rate of 0.001 and 90 percent power. The normal approximation gives this condition.

```text
1/n + 1/20 <= (d/s)^2 / (3.09 + 1.28)^2 = (d/s)^2 / 19.1

s = 1%, d = 3%:  1/n <= 0.471 - 0.05 = 0.421, so n = 3
s = 2%, d = 3%:  1/n <= 0.118 - 0.05 = 0.068, so n = 15
```

The formula is for means. The median of normal noise has a variance about 1.57 times as large, so comparing medians needs about 4 runs in the first case and about 40 in the second. The approximation is also too hopeful for very small samples, so I use at least 5 runs. A bootstrap interval from only 5 runs is also too narrow. Below about 20 runs, I would compute the interval from the metric's pooled historical variance. The second case shows why I would reduce the noise before I add repeats.

**False alarms at volume:** An error rate of 0.001 still gives about 30 alarms in 30,000 verdicts. The minimum effect size and the confirming run remove most of them. I would also control the false discovery rate inside each build.

**Slow drift:** A rolling baseline hides a metric that gets 1 percent worse every week, because the baseline moves too. After 10 weeks the total is 1.01^10, or about 10.5 percent. I compare against two baselines, which are the recent good builds and the last shipped release. A change-point check runs on the history.

### 7. Are the benchmarks valid?

1. **A/A test:** I run the same build against itself. The alarm rate must match the design.
2. **Known slowdown:** I add a delay of 7 percent on purpose. The grade must be concerning. I avoid 5 percent here, because it sits on a band edge and noise would flip the grade.
3. **Fixed environment:** The run records device model, OS build, temperature, battery state and background load. It is invalid if one is out of range.
4. **Interleaved order:** The runner alternates baseline and new builds, so a warm device does not favor one of them.
5. **Link to users:** The owner shows that the metric follows something that a user can notice.
6. **Suspicious gains:** A sudden large improvement also gets a check, because the benchmark may have stopped doing its work.

### 8. Less review without more misses

I automate the certain cases first. They are exact known-issue matches, infrastructure errors and valid output variation. People keep new signatures, low confidence and high impact.

Each automatic rule starts in shadow mode, where it only suggests a label. It becomes active when a labeled set shows enough precision, such as 98 percent. The limits are not symmetric. A rule that closes a failure needs more proof than a rule that files one.

**Audit:** Reviewers see a random 2 percent of the automatic closures without the label. That gives 32 items a day and 960 in 30 days. If they find no mistake, the upper 95 percent bound on the miss rate is about 3 / 960 = 0.31 percent. Critical components get a higher audit rate.

**Learning:** Corrections change signatures, thresholds and routing data. A replay on past labeled failures must pass before a new rule version goes live. A trained text classifier could later rank owners for unknown failures. It would start as a suggestion, with the rules as its baseline.

### 9. Less cluster use and shorter runs

- Run a fast set of tests on each change and the full set at night, when the cluster is less busy.
- Choose tests by changed component, and keep the full nightly run as a safety net.
- Stop a benchmark early when the interval clearly falls inside one band. The interval must be valid for repeated looks.
- Stop retries once the outcomes are already mixed.
- Give release and crash work a higher priority than trend collection.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Separate fields in place of one long list of labels | A crash can also be a known issue | The screens and queries are harder | A tiny suite can use one label |
| Rules first | Each decision can be explained and replayed | New failure types need manual work | Add a model when there are enough labels |
| Two retries | They cost about 2 percent more runs | Rare bugs can look flaky | Use more repeats for critical tests |
| Effect size and interval | Few false alarms at high volume | More samples and more setup work | Use a fixed limit for a hard product rule |
| Bands for each metric | The limits match the real noise | Owners must maintain them | Start with defaults by metric type |
| Central database | Strong consistency and simple joins | One write path | Split old results out when they slow queries |

## **Failure modes and monitoring:**

| Failure | Effect | Protection |
|---|---|---|
| One bad build breaks thousands of tests | Retry and bug storm | Stop retries past a failure limit, open one incident and group by signature |
| A lab outage | Real bugs hide among lab errors | Mark the runs incomplete, and pause that lab |
| A signature is too broad | New bugs are closed as known | Limit the scope, and alert on count jumps |
| Quarantine grows | Test coverage shrinks | Show the count, and enforce the owner and expiry date |
| The baseline includes a bad build | Later regressions look normal | Admit only accepted builds, and keep the release baseline |
| The bug tracker is down | Actions are delayed | The outbox retries with the same key |
| The classifier is down | No labels | Results wait in the queue, and the gate says incomplete |

**Success metrics:** I would record four weeks of baseline values before launch.

| Metric | Definition | Planning value |
|---|---|---|
| False-failure share | Suspected false failures / all failures | 600 / 2,000 = 30% at the start |
| False-failure rate per run | Suspected false failures / all results | 600 / 100,000 = 0.6% at the start |
| Manual-review rate | Reviewed items / all failures | From 100% to about 10% |
| Detection latency | Bad build ready to first correct alert | Track the median and the 95th percentile |
| Triage latency | Failure recorded to the correct owner | 10 minutes for crashes, 1 hour for others |
| Automatic decision precision | Correct automatic labels / audited labels | At least 98% for closures |
| Flake rate | Mixed outcomes / repeated runs, by test and by lab | Down each month |
| Benchmark alarm precision | Confirmed regressions / benchmark alarms | Set after the A/A tests |
| Escaped regressions | Issues found later that an existing test had seen | No increase |
| Duplicate bug rate | Duplicate bugs / filed bugs | Down each month |
| Resource use | Device hours, queue time, total turnaround time and retry share | Retry share under 3% |

I report both false-failure measures. The first can fall just because real failures went up, and the second does not have that problem. The escape rate is a guardrail. If it rises, I roll back the last rule even when the review rate looks good.

**Rollout:** I start with one component in shadow mode. Known-issue linking and infrastructure routing go live next. Benchmark gates come last, after the A/A tests pass.

## **Follow-ups:**

**1. How do you separate a major crash from a minor failure?** I use effect, reach, workaround and spread. The execution status says what happened, and the severity says how much it matters.

**2. Who judges the metrics?** The component owner sets the bands with QA and product. The platform applies them. The release manager decides on waivers, and each waiver has a reason and an expiry date.

**3. Is there a rating system?** Yes, it has four grades, which are normal, acceptable, concerning and severe. Invalid and inconclusive are extra states. I would avoid one total score, because a gain in one metric could hide a severe loss in another.

**4. How do you know that the benchmarks are valid?** An A/A test checks false alarms, and an added slowdown checks detection. Environment checks reject bad runs.

**5. How do you lower false failures?** I fix the oracle first with accepted sets, ranges or invariants. I then retry a small number of times and quarantine with an expiry date.

**6. How do you lower compute use?** I choose tests by change, move long runs to quiet hours, stop early and reduce noise. I check that the escape rate stays flat.

**7. How do you tell a flaky test from an intermittent bug?** I compare failure rates on the new and the last good build. A higher rate on the new build points to the product.

**8. What if one build breaks thousands of tests?** A failure limit stops retries and opens one incident. The signature groups show the few underlying causes.

**9. How do you catch slow drift?** I also compare with the last shipped release, and I run a change-point check.

**The partial-score question from the same loop:** Agree on what the score means before you write code. For the anagram example, let the longer length be m and the shared character count be k, so the score is 10 * k / m. One mismatch in 10 characters gives 9/10, and two give 8/10. State the rule for empty strings and for strings of different lengths.

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are my judgment.

- **Junior:** The candidate defines clear classes, gives each one an action and limits retries. They know that one noisy run is not a regression.
- **Mid-level:** The candidate separates status, severity and confidence. They design signatures, known-issue scope, idempotent bug filing and grades with sample counts.
- **Senior:** The candidate finds the hidden risks. Examples are intermittent bugs labeled as flaky, infrastructure errors counted as passes and drift hidden by a rolling baseline. They measure misses with an audit.
- **Staff:** The candidate also covers ownership of thresholds, waivers, adoption across teams and rollout. They link review hours and device hours to the escape rate.
