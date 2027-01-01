# n031 answer: Telemetry with inconsistent metric names

**Short version:** The name that a client sent is a fact, and I never change it. The statement "these two names mean the same metric" is a decision, and a decision can be wrong. I therefore store the two separately. Ingestion stamps every point with a `source_id`, which identifies the client family, version, name, type and unit. A versioned registry maps each `source_id` to a canonical metric. Rollups are kept per source, and the merge happens at query time. New and old records then use the same mapping, and a wrong merge is undone by publishing a new mapping version.

**How to use this page:** The interviewer probes the naming problem, so draw the ordinary pipeline in about 10 minutes and spend the rest on deep dives 1 to 4. The report does not say which answer was accepted. This is our answer. The sizes come from the Assumptions in `question.md`, and the rates per core or per node are planning guesses that need a load test.

## **Clarify:**

| Question | Assumed answer |
|---|---|
| Are the clients apps on user devices, or servers that we control? | Installed apps and SDKs that we cannot update |
| Do requests carry a client family and version? | Yes today, but some old records have no version |
| Do clients declare type and unit? | Some do |
| Can one name mean two things? | Yes, across versions or client families |
| Can one client send both names for one event? | Yes, some versions did this during a migration |
| Who may decide that two names are equal? | The team that owns the metric |
| Which error is worse, a wrong merge or a missing one? | A wrong merge |
| How far back must the fix reach? | 90 days of raw points and 400 days of rollups |

**Say this aloud:** "There are three naming problems. Several names can mean one metric. One name can mean several metrics. One event can arrive under two names. A plain table from old name to new name solves only the first one."

## **Scale:**

**Traffic:**

```text
points, average   = 5,000,000 clients x 20 / 60 s      = 1.67M points/s
points, peak      = 1.67M x 3                          = 5M points/s
batches           = 5,000,000 / 60 s                   = 83,333/s, peak 250,000/s
bytes, 40 B/point = 1.67M x 40                         = 66.7 MB/s, peak 200 MB/s
points per day    = 1.67M x 86,400                     = 144 billion
```

**Storage:**

```text
log, 3 days, 3 copies  = 66.7 MB/s x 259,200 s x 3     = 51.8 TB
raw, columnar, 8 B     = 144B x 8                      = 1.15 TB/day, 104 TB for 90 days
```

**Sources and rollups:** I assume that each name is live in about 10 client versions.

```text
sources                = 10,000 names x 10 versions    = 100,000
sources per metric     = 100,000 / 2,000               = 50
rollup series          = 100,000 x 10 regions          = 1,000,000
rows per day at 1 min  = 1,000,000 x 1,440             = 1.44 billion (upper bound)
average row            = 80% x 32 B + 20% x 200 B      = 65.6 B (20% carry a histogram)
1-min rollups          = 1.44B x 65.6 B                = 94 GB/day, 2.8 TB for 30 days
1-hour rollups         = 94 GB / 60                    = 1.6 GB/day, 0.63 TB for 400 days
```

These raw and rollup sizes are for one logical copy, before replication in the object store or the OLAP store.

**The two numbers that decide the design:**

```text
registry in memory     = 100,000 sources x 200 B       = 20 MB
one metric, one day    = 50 sources x 10 regions x 1,440 = 720,000 rollup rows
```

The registry fits in the memory of every server. At an assumed 10 million rows per second per core, 720,000 rows take about 0.07 seconds. Merging names at query time is therefore cheap, and I do not need to store the merged result as the only copy.

**Fleet:** At 5,000 batches per second on each node, 50 gateway nodes carry the peak, and I would run 75 across three zones so that one zone can fail. At 50,000 points per second per core, the stream job needs 100 cores at peak.

## **API:**

```text
POST /v1/telemetry
  {client_family, client_version, install_id, batch_seq, sent_at,
   points: [{name, type?, unit?, event_time, value, attrs}]}
  202 after the log has the batch. Unknown names are accepted.

GET  /v1/query?metric=upload.latency&agg=p95&start=&end=&step=&mapping=latest|412
  {series, unit, mapping_version, sources_used, coverage, warnings[]}

GET  /v1/query?raw_name=upload.time&client_family=android     the unmerged view
GET  /v1/metrics/{metric_id}/sources                          why does this number include X?
GET  /v1/unmapped?order=volume                                the work queue

POST /v1/mappings/proposals     {rule, evidence}
POST /v1/mappings/proposals/{id}/approve                      the metric owner only
POST /v1/mappings/rollback      {to_version, metric_id}
```

- **Unknown names get a 202:** The client cannot be fixed, so a rejection would only lose data.
- **Every answer names its mapping version:** Two people who see different numbers can check this first.

## **Data model:**

| Table | Key | Main fields | Store |
|---|---|---|---|
| `source` | `source_id` = hash(family, version, raw name, type, unit) | first seen, last seen, volume | relational |
| `metric` | `metric_id` | definition in words, type, unit, owner, sensitivity | relational |
| `mapping_rule` | `rule_id`, `from_mv`, `to_mv` | family, version range, raw name, type, unit, `metric_id`, scale, offset, role, evidence, approver | relational |
| `source_map` | (`source_id`, `from_mv`) | `to_mv`, `metric_id`, scale, offset, role, status | relational, copied to every query node |
| `raw_point` | clustered by `source_id` and event time | value, attributes, install id, `batch_seq`, receive time | columnar files in object storage |
| `rollup_1m`, `rollup_1h` | (`source_id`, dimensions, time bucket) | count, sum, min, max, histogram | columnar OLAP store |

- **`source_id` includes the version:** The same name can change meaning between versions, as `upload.time` does in the example.
- **`source_id` is a hash:** Any gateway can compute it for a name it has never seen, and no central service has to hand out ids.
- **`mv` is the mapping version:** A row is active from `from_mv` until just before `to_mv`. Nothing is overwritten.
- **`role`:** The value is `primary` or `duplicate`. A duplicate is a second copy of an event, and it is left out of the canonical metric.
- **`status`:** The value is `approved`, `inherited` or `held`. Deep dive 2 explains the last two.

## **Architecture:**

```text
 deployed clients (names never change)
        |  batches
        v
 +---------------+     +------------------+     +--------------------------+
 | gateways      |---->| replicated log   |---->| stream job               |
 | auth, limits, |     | keyed by install |     | 1. drop repeated batches |
 | source_id     |     | 3 days           |     | 2. roll up per source    |
 +---------------+     +--------+---------+     +------------+-------------+
                                |                            |
                                v                            v
                       +------------------+        +--------------------+
                       | raw points, 90 d |        | rollups PER SOURCE |
                       | name as sent     |        | 1 min and 1 hour   |
                       +--------+---------+        +---------+----------+
                                |                            |
              evidence          |                            v
        +-----------------------+                  +--------------------+
        v                                          | query service      |--> dashboards
 +----------------+   approve   +-------------+    | source -> metric,  |--> alerts
 | matcher:       |------------>| registry,   |--->| unit, role, merge  |--> analysts
 | proposes only  |   (owner)   | versioned   |    +--------------------+
 +----------------+             +-------------+
```

**Write path:** The gateway checks the key and the size, computes the `source_id` of each point and appends the batch to the log. It does not need the registry, so a registry outage never blocks ingestion.

**Streaming with replay:** Alerts need data within a minute, so I use one stream job and no separate batch path. A backfill reads the raw files and runs the same rollup code.

**Read path:** The query service takes one mapping version for the whole query. It finds the sources of the metric, reads their rollups, converts units, removes duplicates and merges.

**The core query:**

```sql
SELECT r.minute,
       SUM(r.sum * m.scale + r.cnt * m.offset) / SUM(r.cnt) AS mean
FROM rollup_1m r
JOIN source_map m ON m.source_id = r.source_id
WHERE m.metric_id = 'upload.latency' AND m.role = 'primary'
  AND m.status = 'approved'
  AND m.from_mv <= :mv AND :mv < m.to_mv
GROUP BY r.minute;
```

**The sample data:** r1 and r4 have scale 1000. The rows r2, r3 and r6 have scale 1. Row r5 has the role `duplicate`, and r7 maps to `upload.server_latency`. The query keeps 5 uploads with a sum of 9900 ms. Over the whole sample the mean is 1980 ms, and the query as written splits it by minute.

## **Deep dives:**

### 1. Where the mapping is applied

| Option | New data | Old data | Undo a wrong merge | Main problem |
|---|---|---|---|---|
| Rename at ingestion and drop the old name | Yes | No | Impossible | It destroys the evidence |
| Rename at ingestion and rewrite storage | Yes | Yes | Only if the old name was kept | Every mapping change rewrites history |
| Map at query time over raw points | Yes | Yes | Immediate | One metric is 144B / 2,000 = 72M points per day, which is slow |
| **Map at query time over per-source rollups** | Yes | Yes | Immediate | The rollup has more rows than a merged one |

**Decision:** I choose the last row. Ingestion records identity, and the query applies meaning. The extra rows cost 2.8 TB for 30 days, which is a small price for a merge that can be reversed.

**How this relates to mapping in two places:** A mapping at ingestion and storage also covers new and old records. It has one weak point. Two copies of a mapping can disagree while a change rolls out, and the boundary shows up as a step in the chart. With one mapping at query time, all points in a chart use the same version.

**When I would add a merged copy:** Some metrics are read very often. For those I store a canonical rollup as a cache, and I label it with its mapping version. It can be deleted and rebuilt from the per-source rollups at any time.

### 2. How a mapping is decided

**Rule:** Software may propose a merge, and the owner of the metric approves it. The numbers explain why. About 10,000 - 2,000 = 8,000 names are aliases. A matcher that is right 98% of the time would still make 8,000 x 2% = 160 wrong merges, and nobody would know which ones.

**Evidence, from strongest to weakest:**

1. **Client source code:** The old release shows exactly what is measured, and in which unit. This settles most cases.
2. **Both names in one batch:** Some versions send both. If the values agree after a constant scale on almost every event, the names very likely mean the same thing.
3. **Handover between versions:** One name fades as another rises at the same rate, while the client moves from one version to the next.
4. **Shape of the values:** Similar distributions support a proposal but never prove it.
5. **Similar text:** This only sorts the work queue. `upload_latency_ms` and `upload_latency_server_ms` look almost equal and mean different things.

**One narrow automatic case:** A name that differs only in letter case or separators is approved automatically when the client family, declared type and declared unit all match. The registry marks it as automatic, so an owner can review it later.

**Order of work:** The queue is sorted by query use and volume. If about 40 teams own the metrics, each has about 200 aliases. The least used names can wait, because they are still stored and can be queried by their raw name.

**New client versions:** A new version creates new source ids. It inherits the rule of the previous version when the name, type and unit are the same, and it gets the status `inherited`. A check then compares its values with the previous version. A ratio near 1,000 or 60 suggests that the unit changed, as it did in android 2.6.

- If the check passes after enough points, the status becomes `approved`.
- If it fails, the status becomes `held`, and the owner gets a ticket with both distributions.
- Until then the source is left out of the certified value, and the answer carries a warning with its share of the traffic.

**Safe publishing:** Before a rule goes live, the registry runs the affected metrics with the old and the new mapping over the last 7 days. The approver sees the difference. A change above 5% needs a second approver.

### 3. Old records

Old records fall into three groups, and I treat each one differently.

| Group | Action | Quality of the result |
|---|---|---|
| Raw points that have a client version | Compute the `source_id` from stored fields and build per-source rollups | Same as new data |
| Raw points without a version, where the name had one meaning in every version | Create a source with version `unknown` and map it | Same as new data |
| Raw points without a version, where the name had several meanings | Try to recover the version. Otherwise hold the source | Raw name only |

**Recovering a version:** A record may hold an install id. If the same install reported its version shortly before and shortly after, and both agree, I can use that version. I store it as inferred, together with the method.

**Row h1:** The value 2100 looks like milliseconds, because 2100 seconds is 35 minutes. That is a good guess and not a proof, since a stuck upload could take that long. I keep h1 out of the certified metric. An analyst can include such rows with an explicit flag, and the answer then says "estimated".

**Rollups that were already merged:** If an old system stored only a combined value and the raw points are gone, no mapping can split it. I mark that period on the chart and do not invent a correction.

**Old rollups kept by raw name:** These are older than 90 days, so no raw points remain. I load them as sources with version `unknown` and apply the same two tests as in the table.

**Cost of the backfill:** The job reads the raw files once, drops repeated batches by install id and `batch_seq`, and builds per-source rollups. Old records that have no `batch_seq` cannot be checked this way. With 100 cores at an assumed 100 MB/s each, 104 TB takes 104,000 GB / 10 GB/s = 10,400 seconds, or about 3 hours. The job writes to a new table, compares counts per day with the raw data after the same removal of repeats, and then switches the query service over. Later mapping changes need no backfill.

### 4. Same event under two names

Version ios 4.1 sends each upload twice. If both sources were `primary`, the count would be 6 where 5 is correct.

- **Full duplication:** The source key contains the version, so one rule is enough. In ios 4.1, `uploadLatency` has the role `duplicate`. In ios 3.1 it stays `primary`, because that version sends only the old name.
- **Check before approval:** The registry measures how often both names appear in one batch. The rule is safe only if the old name almost never appears alone in that version.
- **Partial duplication:** A feature flag may turn the new name on for some installs only. A version rule is then wrong. The stream job handles this case inside the batch. It applies a pair rule from the registry and adds a `paired` flag to the dimensions of the old name, so the query can drop only paired rows. For past days, the same logic runs over the raw points.

**Network retries are a separate problem:** A client may send one batch twice. The stream job is keyed by install id and remembers the highest `batch_seq` and a short bitmap of recent ones. That state is about 5M x 64 bytes = 320 MB for active installs. An install that returns after days loads its state from disk.

### 5. Units, types and what can be merged

| Type | Safe to merge? | Rule |
|---|---|---|
| Counter increments | Yes | Add them after unit conversion |
| Cumulative counters | Only after conversion | Compute the increase per install first, and handle restarts |
| Gauge | Yes, for min, max and mean | Keep sum and count, since a mean of means is wrong |
| Histogram with shared buckets | Yes | Add the bucket counts |
| Histogram with other buckets | Approximately | Convert the boundaries, assign counts to the common buckets, and report the larger error |
| Percentile computed by the client | No | Show it per source and never merge it |

A mapping between two types, such as a counter and a gauge, is rejected by the registry.

### 6. Prevention

New clients can still be improved, even though old ones cannot.

- The SDK generates constants from the registry, so a developer picks a metric and does not type a string.
- A check in CI rejects an unregistered name before release.
- Each new request carries the version, type and unit. The gateway cannot demand them from old clients, but the registry can require them for new families.
- A new name from a new client version opens a ticket for the owner on the first day.

### 7. Access and privacy

- **Free text is a risk:** A client may put a user id or a file name into a metric name or attribute. The gateway keeps only allowed attributes in rollups. A family that suddenly creates thousands of names is limited, and its extra names go to restricted raw storage.
- **Access rights:** The canonical metric carries a sensitivity label. A raw source without a mapping has no label yet, so only its owning team and the platform team can read it.
- **A merge can raise the label:** If any source of a metric is sensitive, the merged metric is at least as sensitive.
- **Audit:** The registry records who proposed, approved and rolled back each rule. Reads of sensitive metrics are logged.

## **Trade-offs:**

| Choice | What we gain | What we pay | When I would change it |
|---|---|---|---|
| Merge at query time | Old and new data agree, and undo is immediate | Up to 50 times more series per metric | Add cached canonical rollups for the most used metrics |
| Keep the raw name forever in the source table | Every decision can be checked | Names stay messy in the raw view | Never |
| Human approval | Few silent errors | Slow coverage of rare names | More automatic rules, if audits show almost no errors |
| Accept unknown names | No data loss | Junk names cost storage | Lower limits for a family that misbehaves |
| Version in the source key | Handles one name with two meanings | More sources with each release | Group versions with the same rule into one bucket |
| Hold suspicious versions | The certified value stays clean | The metric misses some traffic for a while | Include them for metrics that only need a trend |

## **Failure modes and monitoring:**

| Failure | What happens | Protection |
|---|---|---|
| Registry is down | Ingestion continues, and queries use the last local copy | Each node keeps the full 20 MB map |
| Query nodes hold different mapping versions | Two charts could disagree | The router picks one version per query and returns it. A node that lacks it fetches it first |
| Wrong mapping is published | The metric is wrong but the data is intact | Roll back that metric to an older version, and list the dashboards that used it |
| Stream job restarts | Some input is read again | Rollup writes carry the checkpoint id, so a repeat replaces the same rows |
| Gateway or zone is lost | Clients retry elsewhere with backoff and jitter | Gateways hold no state, and repeats are dropped by `batch_seq` |
| Many offline clients return together | A burst of late points | Clients add jitter, the log absorbs the burst, and late rows update old buckets |
| A batch cannot be parsed | Its points would be lost or would block the log | The gateway sends it to a dead-letter store with the reason, and a fixed parser can replay it |
| Client clock is wrong | Points land in the wrong bucket | Store the receive time too, and correct with `sent_at` minus receive time when the gap is large |

**What I measure for naming:**

- **Mapped share:** This is the share of points whose source has an approved mapping, for all traffic and per client version.
- **Broken handover:** A canonical metric falls for a new version while an unmapped name from the same version rises. This is the best early sign of a new rename.
- **Queue age:** I track how long a name with high volume waits for a decision.
- **Rollback rate:** Many rollbacks mean that the evidence rules are too weak.
- **Audit sample:** Each month, a second person checks a random set of approved rules against client code.

**What I measure for the pipeline:** I track receipt-to-visible delay, log lag, late points, dropped repeats and query p95. A synthetic client sends one known event under three names, and a test expects exactly one canonical count.

## **Follow-ups:**

1. **What about clients that already send inconsistent names?** "I accept them as they are. I record family, version and name as one source, and the registry maps each source to a metric. The client never has to change."
2. **What about records stored before the fix?** "They go through the same registry. I build per-source rollups from raw once. Records whose meaning cannot be proved stay visible under their raw name and outside the certified metric."
3. **Same name with different units?** The version is part of the source key, so android 2.5 and 2.6 are two sources with two scales. The value check catches a unit change that nobody announced.
4. **Both names from one client?** The old name gets the role `duplicate` for that version only. If only some installs send both, the stream job pairs them inside the batch.
5. **How do you undo a two-week mistake?** "I roll the metric back to the earlier mapping version. No data moves, because the rollups were never merged. Then I tell the people whose dashboards and alerts used the bad version."
6. **Could a language model do the mapping?** It can read names, code and release notes, and it can write a proposal with its evidence. It does not approve. I would measure its precision on mappings that people have already confirmed.
7. **Can you merge percentiles from clients?** No. Percentiles cannot be combined without the distribution. I show them per source and ask new clients for histograms.
8. **What about a name that nobody has mapped?** It is stored, counted and available by raw name. It sits in the queue by volume, and it never enters a canonical metric without a rule.
9. **Do mapping changes set off alerts?** They could, so an alert rule pins a mapping version. A new version is evaluated silently beside the old one, and the alert moves after the owner accepts the difference.
10. **How do you stop the next bad name?** Generated constants and a CI check stop it before release. A first-day ticket catches what they miss.
11. **What changes at ten times the traffic?** Gateways, log partitions and stream cores grow about ten times. The rollups grow with the number of sources and not with traffic. Raw storage reaches about 1 PB, so I would shorten its retention or sample the metrics that need only a trend.
12. **Would you ever rewrite the stored names?** "No. A rewrite saves a small join and costs me the ability to prove or reverse the decision."

**Time plan for 55 minutes:**

| Minutes | Topic |
|---|---|
| 0 to 6 | Questions, and the three naming problems |
| 6 to 10 | Scale, ending with the 20 MB registry and the 720,000 rows |
| 10 to 20 | API, data model and diagram |
| 20 to 42 | Deep dives 1 to 4, led by the interviewer's questions |
| 42 to 50 | Failures, monitoring and access |
| 50 to 55 | Trade-offs in writing, and a last check of the requirements |

**What to build first:** I would start with the source key, raw storage, per-source rollups and a registry that people edit by hand for the 50 most used metrics. The matcher and the automatic checks come after that.

## **What a strong answer shows at each level:**

The report gives no level, so these bars are our own judgment.

- **Entry level:** The candidate draws a working pipeline, adds an alias table and keeps the raw name. They see that a rename at ingestion alone does not fix old data.
- **Mid level:** The candidate also handles unit conversion, retries and unknown names. They explain why similar names are not proof.
- **Senior level:** The candidate separates the stored fact from the mapping decision and shows with numbers that a late merge is affordable. They raise the cases of one name with two meanings and of double sending before the interviewer does.
- **Staff level:** The candidate also designs the ownership, the approval evidence, the rollback and the prevention. They say which old records cannot be repaired, and they choose what not to build yet.

**Common ways to fail:**

- The candidate says "we will fix the clients", which the prompt rules out.
- The candidate relies on fuzzy matching or clustering and has no way to undo an error.
- The candidate overwrites the original name.
- The candidate describes a generic metrics platform and gives the naming problem two minutes.
- The candidate stops at the first solution and has no answer when the interviewer keeps asking.
