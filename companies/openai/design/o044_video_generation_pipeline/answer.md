# o044: Video generation pipeline, model answer

The design rests on three ideas. The database owns every job, and queues and workers are replaceable. A job is the video the user asked for, and an attempt is one try on one worker, so a lost worker costs an attempt and never a job. Only the current attempt may change the job, and one conditional database update enforces that rule.

**Suggested use of 60 minutes:** Spend 6 on questions and scale, 8 on the API and tables, 12 on the main flow, 26 on failures and deep dives, and 8 on trade-offs. Draw one complete path before you go deep.

**Clarify:**

Ask these questions, and state a default if the interviewer hands the choice back.

- Does one video use exactly one GPU, with one video per worker? I assume yes.
- Can the provider take machines away, and does it always warn us? I assume that it can, and that warnings are not guaranteed.
- May I resume a video partway through? I assume that the model can save its state between generation steps.
- What does fair mean: equal job starts, equal waiting or equal GPU time? I assume weighted GPU time.
- When we are full, may we refuse work? I assume yes, because an honest refusal is better than accepting a job with a hidden six-hour wait.
- Are safety checks and billing done elsewhere? I assume yes.

**Scale:**

The first rows come from the reported load. The checkpoint size, the failure rate and the cold start are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average submit rate | 100,000 / 86,400 s | 1.16 per s |
| Average busy GPUs | 1.16 x 180 s | about 208 |
| Peak busy GPUs | 20 per s x 180 s | 3,600 |
| Workers with a 10% warm buffer | 3,600 x 1.1 | about 4,000 |
| GPU time per day | 100,000 x 180 s / 3,600 | 5,000 GPU hours |
| Heartbeats at peak | 3,600 / 10 s | 360 per s |
| Progress events at peak | 3,600 / 3 s | 1,200 per s (720 at a 5 s interval) |
| Final videos | 100,000 x 25 MB | 2.5 TB per day, 75 TB for 30 days |
| Checkpoints written | 100,000 x 8 x 200 MB | 160 TB per day |
| Checkpoints kept at peak | 3,600 x 2 x 200 MB | 1.4 TB |
| Checkpoint upload at peak | 3,600 / 20 s x 200 MB | 36 GB per s, or 10 MB per s per worker |

I draw three conclusions from these numbers.

1. **Peak against average:** The peak is 17 times the average. A pool fixed at 4,000 would be about 5% busy over the day (208 / 4,000). The capacity plan matters more than the metadata path.
2. **Smaller pool:** A smaller pool turns a peak into a wait. Suppose we have 1,000 GPUs, which finish 5.6 jobs per second. A 30-minute peak at 20 per second brings 36,000 jobs, and 10,000 finish in that time. The other 26,000 wait. The rest of the day brings about 0.76 jobs per second, so the backlog drains at about 4.8 per second and clears in about 90 minutes.
3. **Control plane:** The metadata load is small. I count about 1,000 row writes per second at peak, mostly heartbeats and checkpoint records. One PostgreSQL primary can hold this, and I would load test it.

**API:**

```
POST   /api/video-generations                   202 {job_id, status, estimated_wait_seconds}
GET    /api/video-generations/{job_id}          status, progress, attempt_no, result_url
DELETE /api/video-generations/{job_id}          202 when a stop is in progress, 200 when finished
GET    /api/video-generations/{job_id}/events   history, or a live stream over SSE
```

- The pair of tenant and idempotency key is unique. The same key with the same body returns the first job. The same key with a different body returns 409.
- A refused submit returns 429 with `Retry-After`. The refusal happens before we accept the job, so it does not break the promise about accepted jobs.
- `result_url` is a signed link that expires after a short time.
- We sign each webhook and send it at least once with an event ID. We also block callback addresses that point into private networks.

Workers call the control plane over gRPC.

```
Register(provider, instance, gpu_type, loaded_model)  -> worker_id
Lease(worker_id)                                      -> attempt or nothing (20 s long poll)
Heartbeat(attempt_id, token)                          -> ok | cancel | stale
Progress(attempt_id, token, pct, stage)
Checkpoint(attempt_id, token, object_key, checksum, step)
Complete(attempt_id, token, object_key, checksum)
Fail(attempt_id, token, reason, retryable)
```

Every call after `Lease` carries the fencing token. A `stale` reply tells the worker to stop at once.

**Data model:**

| Table | Main fields | Notes |
|---|---|---|
| `jobs` | `id`, `tenant_id`, `idempotency_key`, `request_hash`, `prompt_ref`, `model_version`, `duration_sec`, `resolution`, `tier`, `pool`, `status`, `current_attempt_id`, `attempt_count`, `cancel_requested_at`, `checkpoint_ref`, `final_artifact_id`, `failure_reason`, times | One row per requested video. The prompt is an encrypted blob. |
| `attempts` | `id`, `job_id`, `attempt_no`, `worker_id`, `token`, `status`, `lease_expires_at`, `gpu_seconds`, `failure_reason`, times | One row per try. Status is leased, running, succeeded, failed, lost or cancelled. |
| `workers` | `id`, `provider`, `instance_id`, `gpu_type`, `region`, `loaded_model`, `address`, `status`, `current_attempt_id`, `drain_deadline`, `last_heartbeat_at` | Status is booting, idle, busy, draining, lost or terminated. |
| `artifacts` | `id`, `job_id`, `attempt_id`, `type`, `object_key`, `size`, `checksum`, `expires_at` | Inputs, checkpoints and final videos |
| `shares` | `pool`, `tier`, `tenant_id`, `weight`, `virtual_time`, `queued`, `running`, `max_running` | The state for fair queueing |
| `job_events` | `job_id`, `attempt_id`, `type`, `payload`, `created_at` | State changes and checkpoints only |
| `outbox` | `id`, `event`, `sent_at` | Webhooks to deliver |

- A **pool** is one `model_version` plus one `gpu_type`. A single global queue would let a job for one GPU type block workers of another type.
- The queue index is `(pool, tier, tenant_id, created_at) WHERE status = 'queued'`. A requeued job keeps its old `created_at`, so it returns to the front of its tenant's line.
- The live progress value lives in Redis. Losing it costs one update, and the next one arrives in 3 seconds. The report says that workers send progress every 5 s. I use 3 s, because a 5 s interval plus delivery time cannot keep progress under 5 s old.

Job states:

```
 queued --> assigned --> running --> completing --> completed
   ^           |            |            |
   |           +------------+------------+--> lost, retries remain --> queued
   |                                     +--> no retries left -------> failed
   +-- any state before completed, with a cancel ------------------> cancelled
```

`completed`, `failed` and `cancelled` are final. No update may leave them.

**Architecture:**

```
 client --> API service --(1 transaction)--> PostgreSQL <------ Lease monitor
   ^            |                            jobs, attempts,     (expired leases)
   |            +-- encrypted prompt         shares, outbox
   |                 to object storage          ^     |
   |                                            |     +--> Outbox sender --> SQS --> webhooks
   |                              claim, heartbeat,
   |                              complete      |
   |                                     Scheduler service <---- Capacity manager
   |                                       ^    |                (queue depth, ETA,
   |  SSE                     long poll    |    | direct cancel   provider APIs)
 SSE gateway <-- Redis <-- progress -------+    v                       |
                                          GPU workers  <----------------+
                                               |             start, drain, stop
                                               v
                                         object storage (checkpoints, final videos)
```

The normal path has seven steps.

1. The API service checks the request, the tenant's limits and the predicted wait. It stores the encrypted prompt. One transaction then inserts the job and raises the tenant's `queued` count.
2. The API replies only after that transaction commits on a primary and a synchronous standby. A crash before the commit means that the client got no answer and retries with the same key.
3. An idle worker asks for work. The scheduler runs the claim transaction below and returns an attempt with a token and a 30 s lease.
4. The worker generates the video. It sends a heartbeat every 10 s, progress every 3 s and a checkpoint every 20 s.
5. The worker uploads the final file under a key that includes its attempt number, then calls `Complete`.
6. One conditional transaction marks the job completed and adds a webhook row to the outbox.
7. The worker checks that its GPU memory is free, and then asks for the next job.

```sql
-- Claim. One transaction. READ COMMITTED is enough.
-- 1. Lock the tier with the lowest virtual time that has eligible work (3 rows per pool).
-- 2. Lock the eligible tenant with the lowest virtual time in that tier:
--      queued > 0 AND running < max_running
-- 3. Lock that tenant's oldest queued job.
UPDATE jobs SET status = 'assigned', current_attempt_id = :a,
       attempt_count = attempt_count + 1
 WHERE id = :job AND status = 'queued' AND cancel_requested_at IS NULL;
INSERT INTO attempts (id, job_id, attempt_no, worker_id, token, status, lease_expires_at)
VALUES (:a, :job, :n, :worker, :token, 'leased', now() + interval '30 seconds');
-- 4. Mark the worker busy, and charge the expected GPU time to both share rows.

-- Complete. If zero rows change, read the job again. If this attempt already
-- completed it, return the first answer. Otherwise this attempt lost the race.
UPDATE jobs SET status = 'completed', final_artifact_id = :artifact, completed_at = now()
 WHERE id = :job AND current_attempt_id = :a
   AND status IN ('assigned', 'running', 'completing')
   AND cancel_requested_at IS NULL;
```

Every transaction locks share rows first and job rows second, so two transactions cannot deadlock on them. The tier lock makes claims in one pool run one after another. If a claim takes 5 ms, that allows 200 claims per second, and the peak needs 20.

**Deep dives:**

**1. A worker disappears:**

There are two cases. With a warning, the worker becomes `draining`, takes a checkpoint at once and gives the job back. Without a warning, only the missing heartbeat tells us. The lease ends 30 s after the last heartbeat, and the monitor scans every 5 s, so we notice within about 35 s.

The monitor then runs one transaction. It marks the attempt `lost`, clears `current_attempt_id`, and sets the job back to `queued`. The next worker downloads the newest checkpoint, verifies its checksum and continues. If that checkpoint is damaged, it uses the one before. If neither works, it starts from zero.

The two delays are different. The user may wait an extra minute or so for detection, restore and repeated steps. The repeated GPU work is much smaller, and that is the number with the 30 s target.

**2. How often to checkpoint:**

The work lost is at most the interval plus the upload time, because a half-uploaded checkpoint is useless. A 30 s interval therefore misses a 30 s target. I choose 20 s, and 200 MB takes about 2 s on a 1 Gbit/s link, so the bound is about 22 s.

It is worth checking whether checkpoints save GPU time at all. With one loss per worker every 4 hours, a 180 s job is hit with probability 180 / 14,400 = 1.25%. Restarting from zero loses 90 s on average, so the expected loss is about 1.1 s per job.

| Method | GPU stall per checkpoint | Cost for 8 checkpoints | Expected loss that remains |
|---|---|---|---|
| None | 0 | 0 | 1.1 s |
| Synchronous upload | 2 s | 16 s | about 0.2 s |
| Copy to host memory, upload in the background | about 0.05 s | 0.4 s | about 0.2 s |

Synchronous checkpoints would waste more GPU time than they save on a job this short. Background upload makes them worth it, and it also meets the user promise. For jobs under about 40 s I would skip them. For longer jobs or less reliable providers, I would keep the interval at 20 s and watch the measured loss.

A checkpoint is written in a safe order. The worker uploads the object, then calls `Checkpoint` with its checksum. The database points only at finished uploads. We keep the last two, delete them when the job ends, and set a storage expiry of one day to catch leftovers.

**3. An old worker comes back:**

A network split can make a healthy worker look dead. The job then runs in two places. Three rules keep the result correct.

- The database accepts a write only from `current_attempt_id` with the right token.
- Each attempt writes to its own path, such as `jobs/{job}/attempts/{n}/final.mp4`. Object storage cannot check our token, so separate paths stop an old worker from overwriting a newer file.
- `Complete` and `Fail` are safe to repeat. If the reply is lost, the worker calls again and gets the same answer.

The old worker learns that it is `stale` on its next successful call, and it stops. The cost is some GPU time on one worker, and the user never sees two results.

A random UUID works as a token here, because the database tests for equality with the current attempt. If another system had to compare tokens by itself, I would use the rising `attempt_no`.

A worker that cannot reach the control plane keeps generating for up to 5 minutes and keeps retrying. Stopping early would turn a short database failover into thousands of lost attempts.

**4. All GPUs are busy:**

Jobs wait as rows in PostgreSQL, where a row costs almost nothing. The running set is capped by the pool. I keep these two limits separate.

- **Estimated wait:** This is the expected GPU time ahead of the job in fair order, divided by the number of working GPUs. For example, 250 jobs ahead at 180 s each on 1,000 GPUs gives 45 s. I recompute it on each status read and show it as a range.
- **Admission control:** Each tenant has a limit on queued jobs. Each tier has a limit on predicted wait, for example 30 minutes for the free tier. Past the limit, new submits get 429 with a retry time.
- **More capacity:** The capacity manager watches queued GPU seconds, idle workers and the growth of the queue. A new worker needs about 5 minutes, so scaling cannot meet a 30 s target alone. The warm buffer covers those 5 minutes. A buffer of 360 workers covers growth of about 1.2 busy GPUs per second (360 / 300 s).
- **Scaling down:** Workers drain first. They finish or checkpoint their job, and then they stop.

**5. Fair queueing:**

I would define fairness before choosing a policy. Take two tenants that always have work, on one GPU. Tenant A has 60 s jobs and tenant B has 300 s jobs.

| Policy | What A and B get | Strength | Weakness |
|---|---|---|---|
| One FIFO | It depends on who submits more | It is the simplest | One tenant can fill the line |
| Strict priority by tier | The top tier takes everything it wants | Paid work starts first | The free tier can starve |
| Round robin by job | A gets 60 / 360 = 17% and B gets 83% | It is simple and gives equal starts | Long jobs win |
| Weighted GPU time | 50% each at equal weights, or five A jobs per B job | It matches the scarce resource | It needs run-time estimates and accounting |

I choose weighted GPU time. Each tenant has a virtual time that grows by GPU seconds divided by weight, and the lowest value goes next. With weights of 3 to 1 in favor of A, A runs 15 jobs (900 s) for each B job (300 s).

Three details matter in practice.

- We charge the expected time when a job starts and correct it when the job ends. Otherwise one tenant could start many jobs before the first charge arrives.
- A tenant that returns after a quiet period starts at the current minimum. It cannot save up credit and then take the whole pool.
- We do not charge a tenant for time that our lost workers wasted.

No queueing policy can take a GPU back from a running job. On one GPU, a 300 s job can block everyone for 300 s. In a pool of 1,000 GPUs with 180 s jobs, one GPU frees up about every 0.18 s, so the problem mostly disappears. The `max_running` limit handles the remaining risk, which is one tenant filling the pool with long jobs.

If enterprise jobs still wait too long, I would preempt free-tier jobs right after a checkpoint. Each job is preempted at most once by choice, and a pool waits 10 minutes between rounds, so that jobs do not bounce. If the pool also runs other workloads, I would first take GPUs whose measured use has been low for 30 to 60 minutes.

**6. Cancellation:**

The database decision comes first in every design. The API sets `cancel_requested_at` if the job is not final. A queued job becomes `cancelled` in the same transaction. For a running job, the remaining question is how the worker hears about it.

| Delivery | Delay | Good points | Bad points |
|---|---|---|---|
| Next heartbeat reply | 5 s on average, 10 s at most | It needs no new path and works behind a firewall | The GPU runs a little longer |
| Direct call to the worker | Under 1 s when reachable | It is fast and easy to reason about with one GPU per task | We need the worker's address, a timeout and retries |
| Message bus to workers | Under 1 s | It suits many cancels or many listeners | It is another system to run |

I would use the direct call and keep the heartbeat as the backup. That matches the reported interviewer preference, and it still works when the call fails. I would also show the cost. If 1% of jobs are cancelled, heartbeat delivery wastes 1,000 x 5 s = 1.4 GPU hours per day out of 5,000. The direct call is therefore mainly for user experience, and heartbeat alone is a fair first version.

The direct call sends `attempt_id`. The worker ignores it if it is running a different attempt. A small agent process on the worker asks the model process to stop between generation steps, and kills it after 10 s. The agent reports the worker as idle only after the GPU memory is free. A successful reply to the call proves only delivery.

| Case | Job state | Retry needed? | When the GPU can be reused |
|---|---|---|---|
| Cancel before completion | Cancelled, and a later `Complete` changes zero rows | No | After the agent confirms release |
| Cancel after completion | Stays completed | No | It is already free |
| Worker unreachable | Shows "cancelling", then cancelled when the lease ends | Yes, by call and heartbeat | After the worker returns and confirms, or is replaced |
| Reply lost | Unchanged | Yes, and the stop is safe to repeat | After confirmed release |
| Duplicate cancel | Unchanged | No | Same as the first |
| Old attempt ID | The new attempt is unaffected by that call | Look up the current attempt and send again | After that attempt stops |

The lease monitor checks `cancel_requested_at` before it requeues. Without that check, a cancelled job could start again after a crash.

If tasks later use several GPUs, the direct call must reach every process in the group. I would then send it to one group leader, which stops the others.

**7. Why SQS, or why not:**

I use SQS for webhooks, because they need simple retries and a dead-letter queue. I do not use it for the job queue, for three reasons. We need fair order by GPU time, removal of one queued job, and a wait estimate. PostgreSQL gives all three, and 20 claims per second is an easy load.

SQS is still a defensible choice for jobs. It is managed and durable, and it needs little operation. A standard queue delivers at least once and does not promise order, so the design must treat each message as a hint.

- Use one queue per pool and tier. The message holds only the `job_id`.
- The worker claims the job in the database, and deletes the message right after the claim commits.
- Recovery writes a new outbox row, which sends a new message.

The other method holds the message for the whole run and keeps extending its visibility timeout. I avoid it, because the message timeout and the database lease then become two leases that can disagree. A FIFO queue removes some duplicate sends, but it does not stop a slow worker from finishing late. The token is still needed.

| Failure | What happens with SQS |
|---|---|
| API crashes after the commit, before the send | The outbox row remains, and the sender publishes it later |
| Message delivered twice | The second claim changes zero rows, and the message is deleted |
| Worker dies before the claim commits | The message becomes visible again |
| Worker dies after the claim, before the delete | The message returns and its claim fails. The lease monitor handles the job. |
| Worker dies mid-run | The lease ends, and recovery sends a new message |
| Queue message is lost or expires | A sweeper finds jobs queued too long and sends again |
| SQS is down | Submits still succeed, and outbox rows build up until it returns |

If claims grew past what one primary can do, I would add Redis sorted sets as a fast index of ready jobs, filled from the outbox. The claim would stay in PostgreSQL, and PostgreSQL would win any disagreement.

**8. Predicting run time:**

The wait estimate, the fair-share charge and the capacity plan all need the expected run time. This is a small regression problem.

- **Labels and features:** The label is measured GPU seconds of completed attempts, with resumed jobs handled separately. The features are model version, resolution, duration, GPU type and number of generation steps.
- **Baseline and model:** The baseline is the median per combination of model, resolution, duration and GPU type. I would add gradient-boosted quantile regression only if it beats that median.
- **Metrics:** Offline, I check the median error and whether 90% of jobs finish within the P90 estimate. Online, I compare the promised wait with the actual wait.
- **Serving and safety:** The API looks the value up in a table that is rebuilt every hour. A bad estimate can shift order slightly, but it cannot lose a job. A new model version uses a benchmark value until real data arrives.

**Trade-offs:**

| Decision | Choice | Alternative and when it wins |
|---|---|---|
| Who starts the match | Workers pull | Push has a shorter round trip. It wins with a stable pool and very short jobs. A hybrid can push to hot pools, but it is more work to operate. |
| Job queue | PostgreSQL | SQS wins when order and wait estimates do not matter |
| Jobs per GPU | One | Batching wins for small models or low-quality tiers. Several small videos can then share a step. |
| Lease length | 30 s with a 10 s heartbeat | A shorter lease finds failures faster, but short network faults cause false losses |
| Buffer | 10% warm | A larger buffer costs idle GPUs. A smaller one breaks the 30 s target during growth. |
| Checkpoint location | Object storage in the worker's region | A cross-region copy survives a region loss, but it would double a 160 TB daily flow |

I would raise utilization in this order. First I would keep the right model loaded on each worker, because reloads waste minutes. Next I would move video encoding to CPU machines, so that the GPU is released sooner. Then I would fill quiet hours with batch jobs at a lower price. I would share a GPU only for small models, because shared jobs slow each other and fail together.

If the pool runs on Kubernetes, know the usual tools by name. The NVIDIA GPU Operator installs drivers and device plugins. Dynamic Resource Allocation (DRA) lets a pod request a device by its properties, and the KAI scheduler adds queues and fair sharing. Multi-Instance GPU (MIG) splits one supported GPU into isolated slices, which suits small models only.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Database primary fails | A synchronous standby takes over. Workers keep generating and retry. After recovery the monitor waits one lease length before it expires anything. |
| Redis fails | Progress goes stale, and jobs continue. The status read falls back to the last checkpoint. |
| One provider goes silent | If more than 5% of a pool goes missing within a minute, hold the requeue for 60 s, because it may be a network fault. Then requeue, tighten admission and start workers elsewhere. |
| Region is lost | Jobs restart from zero in another region |
| Object storage is slow | Workers skip a checkpoint and keep generating. The final upload retries. |
| One job crashes every worker | After three crashes on different workers, mark it `failed` and keep the evidence. Provider preemptions do not count toward this limit, and they have a separate limit of ten. |
| One worker fails every job | After two failures in a row it is drained and tested. Otherwise it would pull and fail jobs quickly. |
| Webhook target is down | Retry with growing delays for a day. The status call always has the answer. |
| Bad model release | Send 1% of jobs first, and compare the failure rate and run time. A resumed job always keeps its original model version. |

I would alert on these signals.

- **User promises:** submit P95, scheduling delay while an idle worker exists, progress age, and promised against actual wait.
- **Correctness:** jobs in a non-final state with no live attempt and no queue entry for over 2 minutes. This count should be zero, and it is the best test of "no lost jobs".
- **Efficiency:** GPU busy share, GPU seconds repeated after losses, cold-start time and cancelled GPU seconds.
- **Health:** lost attempts per provider, stale-token rejections, outbox age and checkpoint failures.

I would test this by killing workers, delaying heartbeats past the lease and failing over the database during load. The check after each run is simple: every accepted job reaches one final state and has at most one published video.

**Follow-ups:**

1. **How do queued jobs wait?** They wait as database rows in fair order, with a wait estimate that updates. Admission control refuses new work before the wait becomes unreasonable. See deep dive 4.
2. **Resume or restart?** The job resumes from the newest valid checkpoint and repeats at most about 22 s of work. It restarts only if no checkpoint is usable. See deep dives 1 and 2.
3. **Why SQS?** It works if messages are hints and the database decides. I prefer PostgreSQL here for fair order, removal and estimates. See deep dive 7.
4. **What gives when the rate rises 10 times and the pool is fixed?** A pool of 4,000 GPUs finishes 22 jobs per second, and 200 arrive, so about 89% of the new work cannot run now. No scheduler fixes that. We protect paid tiers by their shares, cap each tenant, refuse free submits early and offer shorter or lower-resolution videos if the user agrees. If we accepted everything for 10 minutes, about 107,000 jobs would wait. Draining them would take about 85 minutes at the normal arrival rate.
5. **How do you raise utilization?** Keep models loaded, move CPU work off the GPU and fill quiet hours. Batch or share only for small models and low-quality tiers.
6. **What do two unequal tenants get?** Round robin gives 17% and 83% in the example. Weighted GPU time gives 50% each. One long job can still block a single GPU until it ends.
7. **How do the cancel races end?** One conditional update decides, and the first one to commit wins. See the table in deep dive 6.

**What a strong answer shows at each level:**

- **Mid level:** The API is asynchronous, and the job is stored before the reply. Workers pull jobs, send heartbeats and retry after a failure. The candidate separates the job from the queue message.
- **Senior:** The candidate separates jobs from attempts, uses leases with fencing tokens, and explains the late worker without a prompt. Checkpoints, cancel races, partitioned queues and admission control all come with numbers.
- **Staff:** The candidate shows that the 17 times gap between peak and average is the real problem. They define fairness first, question the 30 s checkpoint interval, and test whether checkpoints pay for themselves. They plan for whole-provider failures and name the one metric that proves no job is lost.
- **Engineering manager:** The candidate also gives a delivery order. The first release has durable jobs, leases, tokens and restart from zero. Checkpoints, weighted shares and a second provider follow. They name the owner of capacity spending and the on-call signals.

**Reading the round:** Some onsite rounds end early because the candidate has already covered every follow-up. An early finish is not a sign of failure by itself.

**Mistakes that cost points:** Do not spend time on how the video model works. Do not reply to the user before the job is durable. Do not depend on preemption warnings. Do not put every job in one FIFO queue.
