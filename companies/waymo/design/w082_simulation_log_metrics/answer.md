# w082 answer: Collect simulation logs and turn them into evaluation metrics

**The short version:** Workers write full logs straight to object storage and then send one small summary record per run to a message bus. Summaries feed a warehouse, and a small job turns them into metrics per scenario cluster and model version. Every record names the model, simulator, scenario library and metric versions, so a bad simulator version can be removed with one rule. Simulation and road data go through two separate metric pipelines. They meet only at the release decision, where simulation is a prior with a capped weight and road data is the truth.

**Main judgment:** The bytes are large and the facts are small. One day has 500 TB of logs and only 4 GB of summaries. I keep the big data out of every service and spend my care on the small data, because the metrics depend on it.

**How to use 60 minutes:** Spend 6 minutes on questions, 6 on scale, 8 on the schema, 12 on the pipeline, 18 on simulation against the road, and 10 on bad runs, failures and cost.

All sizes are practice assumptions from `question.md`. They are not Waymo figures.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Who uses the metrics, and for which decision? | Engineers, and the group that approves a model for the road | A release decision needs intervals and a complete data set |
| How large is one run? | 500 MB on average | It rules out sending logs through a bus |
| Is a run repeatable? | Nearly, if all versions and the seed are the same | It decides whether we can delete logs and run again |
| How are clusters defined? | By a versioned scenario library | A run may belong to another cluster next month |
| How fresh must results be? | 1 minute for a live view, 15 minutes for a report | It allows small batches |
| Do new metrics need old runs? | Yes, for the last 14 days | It decides the file layout |

**In scope:** ingestion, schema, aggregation, storage tiers, both metric pipelines, bad-run handling.

**Out of scope:** the simulator itself, job scheduling and the upload from real vehicles (w036).

## **Scale:**

```
logs per day          1,000,000 x 500 MB              = 500 TB
average rate          500 TB / 86,400 s               = 5.8 GB/s = 46 Gbps
workers               1,000,000 x 3 min / 1,440 min   = 2,083 busy, or about 2,600 at 80% use
upload per worker     500 MB / 180 s                  = 2.8 MB/s
summaries per day     1,000,000 x 4 KB                = 4 GB
summary rate          11.6 per second, 58 at the peak
objects per day       8 files + 1 manifest per run    = 9 million = 104 per second
```

**Storage:**

| Tier | What it holds | Size |
|---|---|---|
| Hot, 14 days | All logs on fast storage | 14 x 500 TB = 7 PB |
| Warm, day 15 to 90 | Failed runs and a random 3%, together about 5% | 76 x 25 TB = 1.9 PB |
| Archive, after day 90 | The same 5%, compressed 2 to 1 | 12.5 TB per day = 4.6 PB per year |
| Summaries, for good | One record per run | 4 GB per day = 1.5 TB per year |

The source names a hot tier of 14 days and a cold tier after 90 days. It does not say what happens in between, so the warm tier is my addition.

**What the numbers say:** The summary stream is tiny, so any message bus can carry it. I use a bus to separate workers from consumers, and the load does not require it. Storage cost and trust in the numbers are the real problems.

## **API:**

```
POST /v1/batches        {model_version, simulator_version, library_version, config_hash,
                         scenario_ids[], seeds[], metric_version}     -> batch_id, run_ids[]
POST /v1/runs/{id}:start      {worker_id}                  -> attempt, lease, upload prefix
POST /v1/runs/{id}:heartbeat  {attempt}
POST /v1/runs/{id}:finish     {attempt, manifest_ref, summary}

GET  /v1/metrics?cluster=&model=&metric=&source=sim|road   -> value, interval, n, missing, snapshot
GET  /v1/runs?batch=&cluster=&outcome=collision            -> runs behind a number
GET  /v1/runs/{id}/log?channel=planner&from=&to=           -> signed links to byte ranges

POST /v1/validity-rules {predicate, reason}                -> number of affected runs (dry run first)
```

`finish` is safe to repeat, because the run and its attempt identify it.

## **Data model:**

**Identity of a run:** The same question should never be computed twice by accident.

```
run_key = hash(scenario_id, scenario_version, model_version,
               simulator_version, config_hash, seed)
```

**Files of one run in object storage:**

```
runs/{date}/{run_id}/{attempt}/
   state.col  perception.col  planner.col  events.col ...   one file per channel group, by time
   manifest.json     file names, sizes, checksums, versions, schema version   (written last)
```

I store each channel group by column. A metric that needs only the planner then reads a few percent of the bytes. The source puts the scenario cluster into the folder path. I keep the cluster in the catalog, because clusters change with each library version and moving petabytes of files is not an option.

**Summary record (versioned schema, such as Protobuf or Avro):**

| Field | Example |
|---|---|
| run_id, attempt, run_key, batch_id | identity |
| model_version, simulator_version, library_version, metric_version | four separate fields |
| scenario_id, seed, cluster_id | position in the library |
| source | `sim` or `road` |
| outcome | `completed`, `crashed`, `timed_out` |
| metrics | collision, hard braking, minimum gap, progress, jerk, about 200 values |
| manifest_ref, cost_seconds, finished_at | link to the full log, cost and time |

**Warehouse tables:**

| Table | Key | Note |
|---|---|---|
| `run_summary` | run_id | One row per run, partitioned by day |
| `expected_run` | batch_id, run_id | Written before the batch starts |
| `validity_rule` | rule_id | Predicate, reason, author and time, never edited |
| `metric_cell` | cluster, model, simulator, library, metric, metric version, source, snapshot | Value, interval, number of runs, number missing |
| `gap_cell` | cluster, simulator, metric, week | Difference between simulation and the road |

**Why four version fields:** The model changes every day, the simulator every week, and the library and metric code at their own pace. If one combined version string held all four, nobody could ask for "all runs on simulator 7.2". A comparison of two models is fair only when the other three versions are equal.

**Schema changes:** New fields are optional and get new numbers. Old numbers are never used again. The schema version in the manifest lets a reader of today open a log from last year.

## **Architecture:**

```
 batch service ---> expected_run table                     road drives (from w036)
      |                                                          |
      v                                                          v
 +-------------+  files + manifest   +------------------+   +-----------------+
 | simulation  |-------------------->| object storage   |   | road metric job |
 | workers     |                     | hot, warm, cold  |   | (own queue,     |
 +------+------+                     +---+----------^---+   |  own capacity)  |
        | summary (4 KB)                 |          |       +--------+--------+
        v                                |          |                |
 +-------------+                         |   retention job           |
 | message bus |<--- sweeper ------------+                           |
 +------+------+     (finds finished runs without a summary)         |
        |                                                            |
        +------> live counters ---> live dashboard                   |
        v                                                            v
 +---------------------------------------------------------------------------+
 | warehouse: run_summary, validity_rule, expected_run                       |
 +----------------------+----------------------------------------------------+
                        | small batches every 5 minutes, full job at batch end
                        v
        simulation metric cells --> gap per cluster <-- road metric cells
                 |                         |                   |
                 v                         v                   v
              dashboards, notebooks, release decision report
```

**Path of one run:**

1. The batch service writes all expected runs first. The system then knows what should arrive.
2. A worker takes a run with a lease and an attempt number. It uploads each file as soon as the file is complete.
3. It writes the manifest last. The manifest is the commit point, so a folder without one is unfinished.
4. It sends the summary to the bus and calls `finish`.
5. A loader merges summaries into `run_summary` by run id. A repeated message changes nothing.
6. The aggregation job finds the cells that got new runs and computes each of them again in full. It replaces the old value, so running it twice is safe.
7. When all runs of a batch have an outcome, the job writes a snapshot. The release report uses only snapshots.

## **Deep dives:**

### 1. From runs to a number that can be trusted

**Missing runs are data:** In Example 1, one of 8 runs has no result. Crashes often happen in heavy scenes with many road users, and those scenes are also hard for the model. If the report drops them silently, the model looks better than it is. Each cell therefore shows completed, crashed and missing runs. A cell with more than 2% missing cannot be used for a release.

**The unit is the scenario:** Seeds of the same scenario give similar results. In Example 1, both collisions come from scenario s2. Eight runs are therefore fewer than eight independent facts. The source proposes a bootstrap over runs within a cluster. I draw whole scenarios in the bootstrap and keep all seeds of each drawn scenario.

I checked this with a small simulation. It had 20 scenarios with 5 seeds each, a mean failure rate of 10% and a correlation of 0.5 between seeds of one scenario. Over 600 trials, intervals meant to cover the truth 95% of the time covered it in 74% of trials when I drew runs. They covered it in 87% when I drew scenarios. The second value is still below 95%, because 20 scenarios are few. I would ask for at least 100 scenarios in a cluster that decides a release.

**Zero events:** A bootstrap over data without collisions gives an interval from 0 to 0, which is wrong. For 0 events in `n` independent cases, I show an upper limit of about `3 / n`. That is the usual 95% rule. With 280 cases it is 1.1%.

**Total score:** Clusters have different importance. The total is a weighted mean:

```
total    = sum of w_c x p_c                 w_c = share of this situation in real driving
variance = sum of w_c^2 x variance(p_c)
```

The number of simulated runs must not act as the weight. Engineers run more simulations for hard cases, and the total would then describe the test plan and say little about the road.

**Comparing two models:** Both models run the same scenarios and seeds on the same simulator. I compute the difference for each scenario first and then the mean and its interval. This removes the large differences between scenarios.

### 2. Plenty of simulation, little road data

This is the question that the source stresses. I keep the two sources apart in three ways.

**Separate in the pipeline:** Road data has its own queue, its own workers and its own tables. A flood of simulation jobs cannot delay it. The field `source` is part of each key, so no query can mix the two by accident.

**Separate in the report:** Look at Example 2.

| Way to count | Rate | 95% interval |
|---|---|---|
| Simulation alone, 350 of 35,000 | 1.00% | 0.90% to 1.11% |
| Road alone, 11 of 280 | 3.93% | 2.2% to 6.9% |
| All cases in one pot, 361 of 35,280 | 1.02% | 0.92% to 1.13% |

The mixed number hides a road rate that is about four times higher. Its narrow interval makes the mistake look certain. The report shows both rows and marks that the intervals do not overlap. That is a finding about the simulator or about the model on the road, and it must be explained before a release.

**Together in the decision, with a cap:** Simulation is useful before road data exists. I treat it as prior knowledge that counts as at most `n0` road cases, for example 100.

```
estimate = (n0 x p_sim + road events) / (n0 + road cases)
         = (100 x 0.01 + 11) / (100 + 280)   = 12 / 380 = 3.2%     95% interval 1.6% to 5.1%
```

With `n0 = 35,000`, the estimate falls back to 1.0% and the road has no voice. The cap makes sure that a few hundred real cases can outweigh any number of simulated ones. The value of `n0` depends on the cluster. It is high where past simulation matched the road, and it goes to 0 where it did not.

**The release rule has two parts:** Both must hold.

1. Simulation: every safety cluster is not worse than the current model by more than a small agreed margin.
2. Road: the metrics on a smaller set of real cases stay within tolerance.

The release itself goes in stages, as in any online product. The offline metrics come first, then a side-by-side test on a small part of the fleet, and then guardrail metrics that can stop the wider rollout.

With 200 clusters and a 5% error rate per test, about 10 clusters would fail by chance. I correct for the number of tests, and I name the safety clusters before the results are known.

**Use of scarce road data:** Real cases are chosen so that they cover clusters with wide intervals. Rare clusters get a higher sampling rate, and the weights correct for it later.

### 3. The gap between simulation and the road

I measure the gap as its own metric.

1. Take a real drive and rebuild it as a scenario.
2. Run the software version that was on the vehicle in that scenario.
3. Compare the same metrics for both: speed, braking, smallest gap, planner choice.
4. Store the mean difference per cluster and simulator version, with an interval over the pairs.

An alarm fires when the gap of a cluster leaves its tolerance, or when it grows against the mean of the last four weeks. Then `n0` for this cluster goes down, and the release report says that simulation evidence is weak there.

**A limit of this method:** In the rebuilt scenario, the other road users follow the recording. If our vehicle brakes earlier than it did in reality, the others do not react as people would. I therefore use the gap as a warning sign and not as a proof.

### 4. A simulator bug

Suppose that version 7.2 drew wet roads wrongly for three days.

1. **Scope:** An engineer writes a rule such as `simulator_version = 7.2 and library_tag = rain`. The system first shows how many runs match.
2. **Mark:** The rule goes into `validity_rule`. No run is deleted. Every metric reads through a view that leaves out runs hit by a rule.
3. **Recompute:** The job recomputes the cells that contain such runs. Old snapshots stay, with a note that they were built on bad data.
4. **Run again:** Only the affected clusters run again on the fixed version 7.3. If 12 of 200 clusters are hit, that is 3 million x 6% = 180,000 runs, or 9,000 worker hours. The full fleet of 2,600 workers needs about 3.5 hours.
5. **Keep versions apart:** Results from 7.3 do not fill holes in a 7.2 batch. A fair comparison needs the same simulator for both models, so the current model runs again as well.
6. **Look back:** List the release decisions that used affected snapshots and review them.

To save compute, I run again only the models that are still in use.

### 5. A new metric for old runs

A new metric is a new `metric_version`, and a backfill job reads the stored logs.

```
all channels, 14 days      7 PB / 200 GB/s      = 35,000 s = 9.7 hours
only 5% of the channels    350 TB / 200 GB/s    = 1,750 s  = 29 minutes
```

The rate assumes 1,000 readers with 200 MB/s each. The file layout by channel makes the difference. Old and new values of a metric never share a chart without a mark.

### 6. Storage tiers

- **Keep by value:** Failed runs, runs near a limit and runs that are linked to a ticket stay. A random 3% of all other runs stays too, because a sample of failures alone would mislead later studies.
- **Delete by repeatability:** A passed run can be computed again from its `run_key`, as long as its container images are kept. I test this claim by repeating 0.1% of runs and comparing the results.
- **Bring back on demand:** An incident review asks for an archived run, and the system copies it back to fast storage for 14 days.

### 7. Reading the data

Most questions touch only `metric_cell` and `run_summary`, which are small. Dashboards that many people open use results that are computed once per snapshot. The source suggests doing this for the 20 most used ones. A notebook user can query the warehouse with a limit on scanned bytes. From a cell, one click lists its runs, and another opens the log at the time of the event.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Logs to object storage, summaries to the bus | No service carries 46 Gbps | Two writes that must agree, so a sweeper is needed | Never at this size |
| Summary computed on the worker | Fast dashboards | A bug in metric code needs a backfill | Compute it later if metric code changes daily |
| Small batches every 5 minutes | Simple, and it can run twice safely | Not instant | Live counters cover the first minute |
| Bootstrap over scenarios | Honest intervals | Wider intervals and more scenarios needed | Keep it |
| Separate road pipeline | Real data stays visible | Two pipelines that must use the same metric code | Share the code as a library, and keep the data apart |
| Delete most passed runs after 14 days | 95% less long-term storage | Old runs need time to compute again | Keep more for a release that is under review |

**Build or buy:** I would use a managed object store, bus and warehouse. I would build the run registry, the validity rules and the gap metric, because they hold the knowledge of this problem.

## **Failure modes and monitoring:**

| Failure | How it is seen | Response |
|---|---|---|
| Worker dies during a run | The lease ends, and there is no manifest | Start attempt 2. After 3 attempts, record `crashed` |
| Worker dies after the manifest | The sweeper finds a manifest without a summary | Read the manifest and publish the summary again |
| Two attempts both finish | Same run id with two attempts | Keep the first committed attempt and count the case |
| Damaged file | Checksum differs from the manifest | Mark the run and repeat it |
| Bus is down | `finish` still reaches the registry | The sweeper sends the summaries later |
| Aggregation is late | Age of the newest cell rises | Show the age on the dashboard and block release reports |
| One cluster crashes often | Missing share of the cell rises | Alert the owner of the scenario, and block the cell for releases |
| Wrong metric code | Jump in a metric with no model change | Canary runs with known results fail first |
| Cost runs away | Cost per run and per batch | Budget per team, and a limit on batch size |

**What I watch:** I track the time from the end of a run to its row in the warehouse, the share of expected runs with an outcome, queue length per cluster, worker progress, cost per run, and the gap per cluster.

**Canary runs:** Every batch includes 50 small runs with results that a person checked. If one changes without a reason, the batch is held.

## **Follow-ups:**

1. **Simulation and road together:** "I never add them up. Each has its own pipeline and its own interval. For the decision, simulation counts as at most 100 road cases, and less where the gap is large. Both parts of the release rule must hold."
2. **Three days of bad runs:** "I mark them with a rule, recompute the cells, run the affected clusters again for the models still in use, and review decisions that used the old snapshots."
3. **Simulator drifts from reality:** "I rebuild real drives as scenarios and compare the results pair by pair. The gap per cluster is a metric with its own alarm."
4. **Worker dies halfway:** "There is no manifest, so the run does not count. It runs again. If it keeps failing, the report shows it as crashed, because missing hard cases would flatter the model."
5. **New metric:** "For the last 14 days, yes. Files are stored by channel, so a planner metric reads about 5% of the bytes. For older runs, I have the failures and a 3% sample."
6. **A difference of 0.3 points:** "I look at the difference per scenario on the same seeds and its interval. If zero is inside, I say that we cannot tell. Then I compute how many scenarios would settle it."
7. **Half the storage bill:** "The hot tier is 7 PB, so I cut that first. If ordinary passed runs stay 5 days and the 5% that we keep anyway stay 14, the hot tier falls to about 2.7 PB. The price is that a new metric then covers only 5 full days. I would also check which channels anybody reads, and lower the frame rate of the others."
8. **Ten times the runs:** "Logs grow to 5 PB per day, so workers must drop or thin channels before the upload. Summaries grow to 40 GB per day, which is still small. The registry would be split by batch."

**Variant, small start:** With 2,000 runs per day there is 1 TB of logs. Files in object storage, one relational table for summaries and a job every hour are enough. I would still keep the version fields and the expected runs from the first day, because nobody can add them to old data.

**Variant, live run view:** The worker uploads each file in pieces of a few seconds, and the viewer reads the newest piece. Results from a run without a manifest carry the label "unfinished" and do not enter any metric.

## **What a strong answer shows at each level:**

The report does not state a level. This guide is the bank's judgment.

- **Mid level:** The candidate separates logs from summaries, draws the path from worker to warehouse, and aggregates by cluster and model. They mention versions and retries.
- **Senior:** The candidate also names the commit point of a run, keeps missing runs visible, and separates road data from simulation in the pipeline and in the report. They handle a simulator bug without deleting data.
- **Staff:** The candidate also shows with numbers why one pot of data misleads, caps the weight of simulation, and uses the scenario as the unit for intervals. They connect the metrics to a release rule and say what would prove the simulator wrong.

**Common mistakes:**

- Full logs go through the message bus.
- Crashed runs disappear from the report.
- One version string covers model, simulator and scenarios.
- Simulated and real cases are added together.
- Bad runs are deleted, so nobody can explain last week's numbers.
