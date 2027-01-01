# x034: Design answer

**Short version:** I follow the data from producer to reader. At each hop I compare demand with a limit, and I name the signal that shows trouble first. The data path favors availability, because Kafka can hold work until a slow part recovers. The control path favors consistency, because two schedulers or two table writers can corrupt results. The largest risks here are too little catch-up capacity, hot keys, the midnight job wave and an untested region failover.

**Suggested pacing for 60 minutes:** Spend 5 minutes on questions, 7 on scale, 8 on the architecture, 10 on bottlenecks, 8 on the consistency balance, 15 on failures and 7 on priorities. Ask the interviewer which failure to go through first.

**Clarify:**

1. **Who depends on the platform?** I assume three tiers. Tier 0 feeds billing and playback health, tier 1 is analytics, and tier 2 is debug data.
2. **What did we promise?** Live tables are at most 5 minutes old at p95. Certified tables are due at 06:00 UTC. Ingest accepts 99.95% of requests.
3. **Is loss or delay worse?** For tier 0, loss is worse. For tier 2, we may drop data to protect the rest.
4. **What hurts today?** I would ask for the last ten incidents and the current lag, disk and queue charts. Real incidents should change my ranking.
5. **How many regions are there?** I assume one primary region and a warm standby for tier 0.
6. **Who is on call, and what may they do?** A fix that needs an absent expert is not a fix.

**Scale:**

**Traffic:**

- Average ingest is 1,000,000 events/s x 1 KB = 1 GB/s, or 86.4 TB per day.
- Peak ingest is 2.5 GB/s.
- Three copies turn the peak into 2.5 x 3 = 7.5 GB/s of broker disk writes.
- Brokers send 5 GB/s to follower replicas, 2.5 x 4 = 10 GB/s to consumers, 2.5 GB/s of old segments to object storage and 0.5 GB/s to the standby region. The total is 18 GB/s.

**Broker count:** The per-broker limits are guesses that a load test must confirm.

| Limit | Arithmetic | Brokers |
|---|---|---|
| Network out | 18 GB/s / 0.78 GB/s (half of a 12.5 Gbit/s card) | 24 |
| Disk throughput | 7.5 GB/s / 0.3 GB/s (60% of a 500 MB/s volume) | 25 |
| Disk space, 72 hours local | 86.4 x 3 days x 3 copies / 0.7 = 1,111 TB, at 16 TB each | 70 |
| Disk space, 12 hours local | 43.2 x 3 copies / 0.7 = 185 TB, at 16 TB each | 12 |

With 72 hours on local disks, space decides the size of the cluster. Tiered storage moves older segments to object storage, and then disk throughput decides. I use 27 brokers, which is 9 per zone. Each holds 129.6 TB / 27 = 4.8 TB, so an 8 TB volume is 60% full.

**Check with one zone lost:** The other 18 brokers hold two copies. They write 5 GB/s / 18 = 278 MB/s each, which is below 300. They send (2.5 + 10 + 2.5 + 0.5) / 18 = 861 MB/s each. This is 55% of the card, so it passes my 50% planning limit but not the hardware limit. The cluster survives, but it has little room left. I would pause tier 2 readers or slow the uploads first.

**Partitions:** A consumer task handled 7 MB/s in our assumed load test. With 600 partitions, each receives 2.5 GB/s / 600 = 4.2 MB/s at peak. Full capacity is 600 x 7 = 4.2 GB/s.

**Catch-up time:** This number matters most for lag.

| Case | Backlog after a 30-minute stop | Spare capacity | Time to recover |
|---|---|---|---|
| At peak | 1,800 s x 2.5 = 4,500 GB | 4.2 - 2.5 = 1.7 GB/s | 44 minutes |
| At average load | 1,800 GB | 4.2 - 1 = 3.2 GB/s | 9 minutes |
| At peak, with only 3.0 GB/s capacity | 4,500 GB | 0.5 GB/s | 2.5 hours |

**Batch:**

- Total work is 20,000 runs x 20 core-hours = 400,000 core-hours per day. The average need is 16,667 cores.
- From 00:00 to 04:00, 160,000 core-hours arrive. That needs 40,000 cores, and we have 30,000.
- At 04:00 the backlog is 160,000 - 120,000 = 40,000 core-hours.
- Later work needs 240,000 / 20 hours = 12,000 cores, so 18,000 are spare. The backlog clears in 2.2 hours, at about 06:13.
- The average looks healthy at 56% use, yet a plain first-come queue can miss the 06:00 deadline.

**Error budget:** An ingest target of 99.95% allows 30 x 24 x 60 x 0.0005 = 21.6 minutes of full failure in 30 days.

**API:** An operations review needs the contracts between teams and the controls for the on-call engineer.

```text
# Data path
POST /v1/events            {topic, events:[{event_id, key, event_time, schema_id, payload}]}
  202 accepted             # the log has stored the batch on enough replicas
  429 + Retry-After        # this producer is over its quota
  503 + Retry-After        # the platform is overloaded, so the client buffers and backs off

# Jobs
PUT  /v1/jobs/{job_id}     {owner, tier, schedule, deadline, cores_max, retry_policy, depends_on}
POST /v1/jobs/{job_id}/runs  {logical_time, idempotency_key}  -> run_id

# Controls for the on-call engineer. Every call is audited, and a change has an end time.
POST /v1/ops/quotas        {principal, bytes_per_second, expires_at}
POST /v1/ops/queues/{q}    {action: pause|resume, expires_at, reason}
POST /v1/ops/replays       {consumer_group, from_time, to_time, target: shadow|live}
POST /v1/ops/failover      {tier, to_region, expected_epoch}
```

The `idempotency_key` makes a repeated submit return the same run. The `expected_epoch` makes a stale failover command fail.

**Data model:**

| Record | Main fields | Why operations needs it |
|---|---|---|
| Topic | name, owner, tier, key, partitions, quota, retention | It shows who to call and what may be limited |
| Job | job_id, owner, tier, deadline, cores_max, depends_on | It gives the scheduler an order of importance |
| Run | run_id, job_id, logical_time, attempt, state, lease_owner, lease_epoch | It stops two workers from finishing the same attempt |
| Checkpoint | job_id, partition, offset, state_version | It says where to restart |
| Table snapshot | table_id, snapshot_id, parent_id, run_id, committed_at | It makes output atomic and allows rollback |
| Region state | tier, active_region, epoch | It has one writer, so two regions cannot both lead |

The run table has a unique key on (`job_id`, `logical_time`). Events are partitioned by a key with many values, such as the device ID. Run history is sharded by `job_id` only when one database is no longer enough.

**Architecture:**

```text
 devices, services
        |
        v
 [Edge / gateway] -- auth, quotas, 429 --------------+
        |                                            |
        v                                            |
 [Kafka: 27 brokers, 3 zones, RF 3] --mirror tier 0--|--> [Standby region]
        |            |                               |    6 brokers, tier 0 jobs
        |            +--> old segments               |
        |                      |                     |
        v                      v                     |
 [Spark streaming]       [Object storage] <---+      |
        |                      ^              |      |
        +---- table commits ---+              |      |
                               |              |      |
 [Scheduler] --> [Spark batch: 30,000 cores] -+      |
   | leader + standby          |                     |
   v                           v                     |
 [Run DB]              [Table catalog]               |
                               |                     |
                               v                     |
              [Query service + result cache] --> [CDN] --> dashboards
                                                     |
 [Metrics, logs, traces on a separate stack] <-------+
```

Monitoring runs on a separate stack. If it used the same Kafka cluster, we would lose our view during a Kafka outage.

The standby needs 6 brokers. Tier 0 peaks at 0.5 GB/s, so with one of its zones lost each of 4 brokers writes 250 MB/s.

**Deep dives:**

### 1. Bottlenecks, hop by hop

For each resource I check three things. They are how busy it is, how much work waits for it, and how many errors it returns. Waiting work is the best early signal.

| Resource | Where it runs out | First signal | Fix |
|---|---|---|---|
| CPU | Gateway encryption, decompression, JSON parsing, the Spark driver | Run queue length, request handler idle time on brokers | Use a binary format, batch more, add nodes |
| Memory | Spark shuffle and join state, streaming state without expiry, broker page cache | Spill to disk, long garbage collection, page cache misses | Use smaller partitions, expire state, set a watermark |
| Network | Consumer fan-out, replication, shuffle, traffic between zones | Card use, replica fetch delay | Read from a replica in the same zone, compress, remove unused readers |
| Disk | Log writes, old reads by a consumer that is behind, shuffle files | Write wait, space left in hours | Use tiered storage, separate shuffle disks |
| Hot partition | One key with far more traffic than others | Maximum lag divided by median lag | Salt the key, isolate it, aggregate early |
| Downstream | Catalog, metadata database, output store, object store request limits | Latency at p99, throttle responses | Limit concurrency, batch commits, compact files |

**Small files:** The streaming job has 600 tasks and commits every 60 seconds. That makes 864,000 files per day at about 100 MB each, which is fine. If each task also splits its output into 20 event types, the count becomes 17.3 million files at 5 MB. Query planning and object store requests then become the bottleneck. A compaction job and fewer output partitions fix this.

**Scheduler load:** Suppose 2,000 runs with 5 tasks each become ready in the same minute. That is up to 167 task starts per second. With about 6 state changes per task, the run database sees 1,000 writes per second. One well-tuned primary can handle this, so I would not shard it yet. I would spread start times first.

### 2. Consistency, availability and scalability

There is no single setting for the whole platform. I choose for each part, based on what a wrong answer costs.

| Part | During a network split | Reason |
|---|---|---|
| Event log, tiers 0 and 1 | It favors consistency inside a region. A write needs all in-sync replicas and at least 2 of 3 copies. | An accepted event must not vanish |
| Event log, tier 2 | It favors availability. The leader alone may confirm a write. | Losing a debug event is acceptable |
| Copy between regions | It favors availability. Copying is asynchronous. | Waiting for a remote region would slow every write |
| Live tables | They favor availability. They show the last good data with its age. | An old chart is more useful than no chart |
| Certified tables | They favor consistency. They publish only complete data. | Billing must not use partial totals |
| Scheduler leader, run state, catalog | They favor consistency. The minority side stops. | Two leaders could start or commit the same work twice |

Kafka settings carry this choice. I use replication factor 3, `acks=all` and `min.insync.replicas=2`, and I turn unclean leader election off. The platform then accepts writes with one copy lost. With two copies lost, the affected partitions refuse writes, and the gateway returns 503 so clients buffer.

Scalability has its own cost. More partitions give more parallel work, but order holds only inside one partition. A global order would force one partition, so I promise order per key only.

### 3. Where each idea fits

| Idea | Good fit | Poor fit |
|---|---|---|
| CDN | Dashboard code, published reports and client configuration files. An edge network can also accept events near the user. | Kafka traffic, private query results and fast-changing data |
| Consistent hashing | The result cache and sharded state services. Going from 10 to 11 nodes moves about 1/11 of the keys. A plain modulo moves about 10/11. | Kafka's default key placement, which uses a hash modulo the partition count |
| Sharding | Topics by key, tables by time and bucket, run history by `job_id` | A small database, where it only adds cross-shard work |
| Rate limiting | Bytes per second for each producer, concurrent runs for each team, requests to the catalog | One global limit, because one noisy team then blocks everyone |
| Backpressure | Consumers read less when the output store is slow, and Kafka holds the rest | Device clients with small buffers, unless a drop rule exists |
| Retries | Short faults on safe-to-repeat calls | Bad records, denied access and overloaded services |
| Circuit breaking | Calls to a slow output store or catalog | A record with bad content, which belongs in a dead-letter topic |
| Failover | A lost broker, zone, leader or region | A bad deployment or bad data, which would follow us to the new site |

**Backpressure rule:** A Spark streaming job sets a maximum number of offsets per batch. After a stop, it then reads its backlog in safe pieces. Without the cap, the first batch after an outage could be huge and fail again.

**Retry rule:** Three layers that each make 3 attempts can turn one call into 3 x 3 x 3 = 27 calls. I retry in one layer, with exponential waits and random jitter. Retries may add at most 10% to normal traffic.

**Circuit breaker rule:** When the output store fails, the breaker opens and the consumer pauses. It does not commit offsets, and it does not send good records to the dead-letter topic. A few test writes decide when to resume.

### 4. Failure: a broker is down

1. **Detect:** The controller misses the broker's heartbeats. The count of under-replicated partitions rises, and one broker disappears from the metrics.
2. **Automatic response:** The controller moves leadership to in-sync replicas in other zones. Producers refresh metadata and retry. Idempotent producers prevent duplicates from these retries within a producer session.
3. **User effect:** Some requests are slow for several seconds. No confirmed event of tier 0 or tier 1 is lost, because at least two replicas had it. A tier 2 event can be lost if only the failed leader had stored it.
4. **First action:** I check whether any partition is below 2 in-sync copies. I stop all rolling restarts and partition moves, because a second loss would block writes.
5. **Fix:** If the volume survived, I attach it to a new machine, which copies only the missing part. If it was lost, the new broker copies 4.8 TB.
6. **Copy time:** Assume a 300 MB/s copy limit. New writes use 111 MB/s of it at average load, so 189 MB/s are left. The copy takes 4.8 TB / 189 MB/s = 7.1 hours. A limit below the incoming rate would never finish.
7. **Prevent:** Replicas are spread across zones, and maintenance touches one broker at a time. A monthly drill stops a broker on purpose.

### 5. Failure: the regions cannot reach each other

First I find out which of two events happened. In a link failure, both regions are healthy but cannot talk. In a region loss, one side is really gone. Each region alone sees the same silence, so it cannot decide by itself.

1. **Detect:** Mirror lag rises on all topics. Probes from a third location test both regions from outside.
2. **Link failure:** The primary keeps running, and the mirror falls behind. I do not fail over. The mirror catches up later, because the log holds 72 hours.
3. **Region loss:** I fail over tier 0 only. A small voting service in three locations holds `active_region` and its `epoch`. The standby becomes active only after it writes a higher epoch there.
4. **Fencing:** The catalog and the output stores reject writes with an older epoch. The primary also stops its scheduler and table commits if it cannot renew its lease. This works only if every writer checks the epoch.
5. **Loss:** Copying is asynchronous. A lag of 30 seconds at a tier 0 peak of 0.5 GB/s means 15 GB, or about 15 million events, are not yet copied. They are delayed if the old region returns, and lost if its disks are gone. Clients that keep a short send buffer can resend some of them.
6. **Offsets:** The same event has a different offset in each cluster. Consumers translate their position or restart from a time slightly before the failure. They remove repeats with `event_id`.
7. **Return:** Moving back is a planned change. I copy the missing events first, compare counts for each hour, and then move one tier at a time.

Tier 1 waits during a region loss. Running all of it twice would roughly double the cost, so the business must choose that openly.

### 6. Failure: consumer lag

Lag in records is hard to judge, so I alert on lag in time. I also compare it with retention, because data expires after 72 hours.

1. **Is the input higher?** If one producer jumped, I apply its quota.
2. **Is the lag even or uneven?** Even lag points to capacity or a downstream service. Uneven lag points to a hot key or one bad machine.
3. **Are consumers busy?** High CPU means they need more capacity. Low CPU with slow writes means the output store is the limit.
4. **Did something change?** I compare the start of the lag with deployments and with group rebalances. A bad release is rolled back first.
5. **Contain:** I pause tier 2 consumers and give their capacity to tier 0. If expiry is near, I extend retention early.
6. **Fix:** I add consumers only up to the partition count of 600. Beyond that, extra consumers of the same group sit idle.
7. **Prevent:** I keep capacity at 1.5 times the peak or more. The scale section shows why. Dropping from 4.2 to 3.0 GB/s moves recovery from 44 minutes to 2.5 hours.

### 7. Failure: job backlog

1. **Detect:** I watch the age of the oldest ready run in each tier. A raw queue length says little.
2. **Diagnose:** I separate four causes. The cluster is full, the cores are allocated but idle, an upstream table is late, or the scheduler itself is slow.
3. **Contain:** I pause tier 2 and all backfills. Tier 0 runs first. If tier 0 is a quarter of the midnight wave, it needs 40,000 core-hours, or 1.3 hours of the full cluster. It can meet 06:00 if its longest dependency chain also fits.
4. **Stop the growth:** A scheduler often starts every missed run after an outage. For hourly full refreshes, I run only the newest one. For incremental jobs, I combine missed hours or replay them with a limit.
5. **Fix:** I spread start times, set core limits for each team and add short-term machines for 00:00 to 06:00. Covering the full wave needs 10,000 extra cores.
6. **Prevent:** The scheduler orders runs by tier and then by remaining slack. Slack is the time to the deadline minus the expected remaining run time of the chain. A slow rise in priority with age prevents starvation.

**Scheduler leader loss:** A standby takes the lease with a higher epoch and reads the run table. Running Spark jobs continue. A worker that lost its lease cannot commit, because the final commit checks `lease_epoch`.

### 8. Failure: data skew

**In Kafka:** Suppose one key has 1% of peak traffic, which is 25 MB/s. A task handles 7 MB/s and already receives 4.2, so it falls behind at once. Splitting the key into 16 salted keys gives 1.6 MB/s to each. The task load becomes 5.8 MB/s, if no two salts land on the same partition. The price is that this key loses its total order, and a second step must merge its parts.

**In Spark:** Suppose a join shuffles 1 TB into 4,000 partitions of 250 MB. One key has 5% of the data, or 50 GB. Its task does 200 times the normal work. A median of 30 seconds becomes 100 minutes, even before spill to disk. More executors do not help, because one task runs on one executor.

1. **Remove false skew:** Null or default keys often cause it. I filter them or process them apart.
2. **Avoid the shuffle:** If one side is small, I broadcast it.
3. **Split the partition:** Adaptive query execution can split a skewed partition in a sort-merge join. With a target of 250 MB, it would make about 200 pieces here.
4. **Aggregate twice:** For a group-by, I aggregate with a salt first and then merge. This works for sums and counts. An exact median needs another method.
5. **Isolate:** Known large keys get their own path.

Speculative execution starts a second copy of a slow task. It helps with a slow machine, but it does not help with skew, because the copy has the same data.

### 9. The constructed snapshots

| Case | Cause | First action | Lasting fix |
|---|---|---|---|
| A | The output store is slow. Consumers are waiting. | Open the breaker, reduce write concurrency, call the store's owner | Batch writes, set a concurrency limit, reserve capacity |
| B | One key or one consumer is the problem | Compare input rates by partition, then restart or move that consumer if input is normal | Salt or isolate the hot key |
| C | The last task probably holds a skewed key | Compare its input size with the median. If it is normal, suspect the machine. | Use the skew steps above |
| D | Jobs ask for more cores than they use | Pause backfills and lower the largest oversized requests | Set requests from measured use, enable dynamic allocation |
| E | Upload to object storage is stuck, so local segments cannot be removed | Restore the upload path, limit tier 2 producers | Alert on hours until the disk is full |

In case E, each broker has 3.2 TB free and receives 111 MB/s at average load. The disk fills in 8 hours. At peak it receives 278 MB/s and fills in 3.2 hours.

### 10. The first 15 minutes of any incident

1. Name one incident lead and open one shared channel.
2. State the user effect and the tier. Do not begin with the root cause.
3. Check recent changes, and roll back the most likely one.
4. Limit the damage with quotas, paused queues or a breaker.
5. Protect the data. Check retention, disk space and offsets before any restart.
6. Write down each action with its time.
7. Afterward, hold a blameless review. Each action item gets an owner and a date.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Tiered storage with 12 local hours | 27 brokers can replace 70 | Old reads are slower, and uploads can fail | Consumers often read data older than 12 hours |
| `acks=all` with 2 in-sync copies | Confirmed events survive one loss | Higher latency, and refused writes after two losses | Tier 2, where one copy is enough |
| Warm standby for tier 0 only | It costs about a fifth of a full copy for ingest | Tier 1 waits during a region loss | The business needs all tiers within an hour |
| Human approval for region failover | A short link fault does not trigger a risky move | It uses several minutes of the 30-minute RTO | Drills show that automatic decisions are safe |
| 1.7 times peak capacity for consumers | Fast recovery | Idle machines at average load | Autoscaling proves fast enough |
| One shared Spark cluster | High use | Noisy neighbors | Tier 0 misses its deadline because of others |

**Failure modes and monitoring:**

| Failure | Signal | Automatic response | Human action |
|---|---|---|---|
| Broker lost | Partitions below 2 in-sync copies | New leaders are elected | Stop maintenance, replace the broker |
| Zone lost | All brokers in one zone are silent | Two zones carry the load | Pause tier 2, because network use passes the planning limit at peak |
| Regions split | Outside probes disagree with mirror state | The losing side stops commits | Decide on failover |
| Lag | Oldest unread event is over 2 minutes old | Consumers scale up to 600 | Follow the lag steps |
| Backlog | Expected finish is later than the deadline | Tier 0 goes first | Pause backfills, add machines |
| Skew | Largest task input is over 5 times the median | Spark splits skewed joins | Salt or isolate the key |
| Bad record | Dead-letter rate rises | The record moves aside, the stream continues | Fix the schema, then replay |
| Silent data loss | Hourly counts differ between producer and table | Certified tables do not publish | Replay the hour |

**Targets I would track:**

1. **Ingest success:** The target is 99.95%.
2. **Freshness:** The target is 5 minutes at p95. The budget is 5 seconds to enter the log, up to 60 to wait for a batch, 60 to process and 10 to commit. The sum is 135 seconds, so 165 are left for trouble.
3. **Deadlines:** I track the share of certified tables ready by 06:00.
4. **Completeness:** I compare counts at the gateway and in the table for each hour.

**Paging:** I page when users are affected or soon will be. One rule pages when the error budget burns 14.4 times too fast for an hour, which uses 2% of a 30-day budget. High CPU alone opens a ticket.

**Follow-ups:**

1. **One fix this quarter:** I rank risks by likelihood, user damage and time to recover, then divide by effort. Without incident data, I would choose tier limits and priorities. They reduce the harm of lag, backlog and noisy teams together.
2. **Why not add consumers?** They stop helping at the partition count. They also make things worse when the output store is the limit, because they send it more load.
3. **More partitions:** I add them when a balanced partition is near its limit at peak. Moving from 600 to 1,200 sends about half of the keys to a new partition. That breaks order and keyed state. For keyed topics I create a new topic, write to both, and move consumers at a known point.
4. **Exactly-once:** I promise exactly-once effects inside a clear boundary. Spark stores offsets in its checkpoint, and the table sink commits each batch once. Duplicates from producers need `event_id`. A call to an outside service can still repeat, so it needs an idempotency key.
5. **Who decides to fail over?** The voting service allows only one active region. A trained on-call engineer starts the change after outside probes agree. No region promotes itself because of silence.
6. **Retries in an outage:** I use one retry layer, jitter, a 10% retry budget and a breaker. Servers send 429 or 503 with a wait time. After recovery, clients return gradually.
7. **Proof of failover:** I run a planned tier 0 failover every quarter. I measure the real loss and recovery time, and I compare hourly counts. A plan that nobody has run is only a guess.
8. **Traffic doubles:** Disk writes reach 15 GB/s, so brokers grow from 27 to about 54. Each partition would get 8.3 MB/s, which is above the 7 MB/s task limit. The partition count is the slowest thing to change, so I start there.
9. **Cut 30% of the bill:** I remove unused topics, unread tables and duplicate jobs first. Then I fix oversized core requests and move flexible jobs to interruptible machines and quiet hours. I protect the third replica, catch-up capacity and the tier 0 standby.
10. **Fewer false alerts:** Each page needs a user effect, an owner and a runbook. I review every page each month and delete or repair the ones that led to no action.

**What a strong answer shows at each level:**

The report states no level. This guide is a coaching judgment for this bank.

- **Mid-level:** The candidate names the main bottlenecks and explains replicas, partitions and consumer groups. The five failures each get a sensible fix.
- **Senior:** The candidate uses numbers to find the first limit and computes catch-up time. Each fix has a signal, a cost and a limit. Retries, fencing and duplicate handling come up without a prompt.
- **Staff:** The candidate ranks risks for the business, sets different promises for each tier and says what will not be protected. The answer covers drills, ownership, cost and a safe order for the changes. It also names which assumptions would change the plan.

**Common mistakes:**

- The candidate lists tools without saying where they do not fit.
- The candidate adds machines to fix skew or a slow output store.
- The candidate treats a link failure and a region loss as the same event.
- The candidate says "exactly-once" without naming the boundary.
