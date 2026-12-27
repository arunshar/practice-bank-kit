# x033: Schedule ML jobs on CPU and GPU clusters, model answer

I would use two layers. A global layer owns the job queue, the quotas and the choice of cluster. A scheduler inside each cluster owns its nodes and makes the final allocation. The global view of capacity is only a hint, so a decision becomes real when the cluster reserves every needed node in one transaction. This split keeps running jobs safe when the global layer fails.

**Suggested use of 60 minutes:** Spend 8 on questions and scale, 7 on the API and tables, 12 on the architecture and one job's path, 23 on deep dives and 10 on failures and growth. Say the plan aloud and ask the interviewer which deep dive matters most.

**Clarify:**

I would ask these questions first. Each one changes the design.

- **Is this batch work only, or also online serving?** I assume batch only. Serving needs capacity at once, so it should not wait in this queue.
- **How large is the largest job?** I assume 64 GPUs on 8 nodes. This makes gang scheduling necessary, because distributed training makes no progress until every worker is present.
- **Can jobs be interrupted?** I assume that best-effort jobs can. Without interruption, idle capacity cannot be lent safely.
- **What does efficient mean here?** I assume that useful GPU hours matter most, with limits on waiting time. Pure throughput would favor small jobs and starve large ones.
- **How do teams share?** I assume a guaranteed amount per team plus borrowing.
- **Where is the data?** I assume that each large dataset lives near one or two clusters, so placement must consider data movement.

**Scale:**

All inputs are my assumptions. I would confirm them and then keep the arithmetic visible.

| Quantity | Arithmetic | Result |
|---|---|---|
| CPU jobs | 40,000 x 16 cores x 0.5 h | 320,000 core-hours per day |
| Small GPU jobs | 8,000 x 1 GPU x 1.5 h | 12,000 GPU-hours per day |
| Medium GPU jobs | 1,500 x 8 GPUs x 4 h | 48,000 GPU-hours per day |
| Large GPU jobs | 50 x 64 GPUs x 12 h | 38,400 GPU-hours per day |
| GPU demand | 12,000 + 48,000 + 38,400 | 98,400 GPU-hours per day |
| GPUs busy on average | 98,400 / 24 | 4,100 |
| GPUs needed at 80% allocation | 4,100 / 0.8 = 5,125 | 641 nodes, or 5,128 GPUs |
| CPU cores busy on average | 320,000 / 24 | about 13,300 |
| CPU nodes at 70% allocation | 13,333 / 0.7 / 64 cores | 298 nodes |
| Jobs per day | 40,000 + 8,000 + 1,500 + 50 | 49,550, or 0.57 per second |
| Submission burst | 10,000 jobs / 60 s | 167 per second |
| Jobs running at once | 833 CPU + 500 small + 250 medium + 25 large | about 1,610 |
| State writes | 49,550 x 10 / 86,400 s | 5.7 per second, or about 115 at 20 times the average |
| Node heartbeats | 939 nodes / 10 s | 94 per second |
| Job records per year | 49,550 x 365 x 10 KB | about 181 GB |

I draw three conclusions from the table.

- **The request rate is small:** One replicated relational database can hold all job state. I do not need a message broker or a sharded queue at this size.
- **Large jobs decide the design:** The 50 largest jobs are 0.1% of all jobs, but they use 39% of the GPU hours.
- **Idle GPUs cost more than the control plane:** One point of allocation is 5,128 x 24 x 0.01, or about 1,230 GPU-hours per day. At an assumed price of $2.50 per GPU-hour, that is about $1.1 million per year.

**API:**

```
POST /v1/jobs                    submit. Header: Idempotency-Key
GET  /v1/jobs/{id}               state, reason for waiting, expected start
GET  /v1/jobs?team=&state=       list with a cursor
POST /v1/jobs/{id}:cancel        ask for a stop
GET  /v1/jobs/{id}/attempts      history with cluster, nodes and exit reason
GET  /v1/teams/{id}/usage        guaranteed, used and borrowed amounts
PUT  /v1/teams/{id}/quota        administrators only
```

```json
{
  "team": "ranking",
  "queue": "training",
  "tier": "standard",
  "image": "registry/train@sha256:...",
  "command": ["python", "train.py"],
  "tasks": {"count": 8, "gpus": 8, "gpu_types": ["type_a"], "cpus": 96, "memory_gb": 700},
  "gang": true,
  "max_runtime_s": 50400,
  "deadline": "2026-04-01T06:00:00Z",
  "preemptible": true,
  "inputs": ["dataset/clicks@v12"],
  "output": "models/ranking"
}
```

- A repeated submit with the same key and body returns the first job. The same key with a different body returns 409.
- The API rejects a job that can never fit, such as one that asks for 16 GPUs on one node. An early error is kinder than an endless wait.
- The status answer states why a job waits. Examples are "over team quota", "no cluster has 8 free nodes" and "waiting for a reservation at 14:20".
- The image is pinned by digest and the dataset by version, so a retry runs the same work.

The layers use a small internal API.

```
Global to cluster:   Assign(job_id, attempt, spec)   Stop(job_id, attempt, reason)
Cluster to global:   Report(cluster_id, seq, free capacity by shape, attempt states)
Agent to cluster:    Heartbeat(node_id, health, running attempts)   Ready   Exit
```

Every call that names a job also names the attempt. All of these calls are safe to repeat.

**Data model:**

The global database holds what users asked for.

| Table | Main fields | Purpose |
|---|---|---|
| `jobs` | `job_id`, `team_id`, `queue`, `tier`, `spec`, `state`, `desired_state`, `current_attempt`, `submitted_at`, `deadline`, `version` | One row per job. `desired_state` records a cancel request. |
| `attempts` | `job_id`, `attempt`, `cluster_id`, `state`, `exit_reason`, `started_at`, `ended_at`, `last_checkpoint` | One row per try. The key is `(job_id, attempt)`. |
| `team_quota` | `team_id`, `resource`, `guaranteed`, `max_borrow`, `weight` | The sharing rules. A resource is one GPU type or CPU cores. |
| `team_usage` | `team_id`, `resource`, `assigned` | Changed in the same transaction as an assignment |
| `clusters` | `cluster_id`, `state`, `report`, `report_seq`, `reported_at` | The latest hint about free capacity |
| `outbox` | `message_id`, `cluster_id`, `body`, `sent_at` | Messages that must reach a cluster |
| `job_events` | `job_id`, `time`, `from`, `to`, `reason` | Audit trail and metrics |

Each cluster has its own small replicated database, and it holds what is physically true.

| Table | Main fields | Purpose |
|---|---|---|
| `nodes` | `node_id`, `gpu_type`, `free_gpus`, `free_cpus`, `free_memory`, `rack`, `state`, `last_seen` | The only authority on free capacity |
| `allocations` | `job_id`, `attempt`, `task`, `node_id`, `gpus`, `cpus`, `memory` | What each task holds |
| `reservations` | `job_id`, `nodes`, `expected_start` | Nodes promised to a large waiting job |
| `leader` | `holder`, `epoch`, `expires_at` | Elects one active scheduler |

**Architecture:**

```
 users, SDK, workflow tools
        |
        v
   Submission API ----> Global database <---- Global scheduler (leader + standby)
   (auth, checks)       jobs, quotas,          order, quota, cluster choice
                        outbox                       ^
                            |                        | capacity reports,
                            | Assign, Stop           | attempt states
        +-------------------+-------+----------------+
        v                           v
  Cluster A                    Cluster B ... F
  +-----------------------+    +-----------------------+
  | Cluster scheduler     |    | Cluster scheduler     |
  |  gangs, packing,      |    |                       |
  |  backfill, victims    |    |                       |
  | Cluster database      |    | Cluster database      |
  | Autoscaler            |    | Autoscaler            |
  |    |                  |    |    |                  |
  |    v                  |    |    v                  |
  | Agents on nodes       |    | Agents on nodes       |
  +-----------------------+    +-----------------------+
        |                           |
        v                           v
  Object storage: datasets, checkpoints, outputs, logs
  Metrics and alerts: queue wait, allocation, useful GPU hours
```

One job follows this path.

1. The API checks permissions and shape, writes the job as `QUEUED`, and returns the ID.
2. The global scheduler picks the next job and a cluster. One transaction charges the team's usage, creates the attempt, sets the job to `ASSIGNED` and writes an outbox message.
3. The cluster stores the assignment under `(job_id, attempt)`. A repeated message changes nothing.
4. The cluster scheduler reserves all needed nodes in one transaction, or reserves none of them.
5. Agents pull the image, load the data and report that they are ready. Training starts only when all agents are ready.
6. Agents send heartbeats. The job library writes checkpoints to object storage.
7. At the end, the cluster frees the nodes and reports the result. The global layer publishes the output and releases the quota.

The states of a job are below.

```
 QUEUED --> ASSIGNED --> STARTING --> RUNNING --> SUCCEEDED
   ^           |            |           |
   |           | refused    | no start  +--> FAILED  (user error or no tries left)
   |           v            v           |
   +-----------+------------+-----------+  (preempted, node lost: new attempt)

 QUEUED, ASSIGNED, STARTING or RUNNING --> CANCELED
 ASSIGNED, STARTING or RUNNING <--> UNKNOWN  (cluster cannot be reached)
```

Each change is a conditional update on the current state and attempt. A late message from an old attempt therefore matches no row and is ignored.

**Deep dives:**

**1. Central or layered placement:** A single central scheduler sees everything and can pack best. It must also track every node in every cluster, and its failure stops all placement. A fully federated design lets each cluster decide alone, but then quotas and fairness across clusters are hard to enforce. I choose the layered design. The global layer sees totals by node shape, and the cluster layer sees nodes.

The global layer first removes clusters that lack the GPU type, the permission or the size. It scores the others by the expected finish time.

```
score = expected queue wait + data copy time + cost penalty
```

Suppose the data is 10 TB and the link gives 20 Gb/s. The copy takes 80,000 Gb / 20, or 4,000 seconds, which is about 67 minutes. A remote cluster is then worthwhile only when it saves more than 67 minutes of waiting.

Jobs stay in the global queue until a cluster has room or will soon have room. I allow each cluster a waiting list of about 10 minutes of work. A longer list would tie jobs to a busy cluster while another one becomes free. A 64-GPU job is the exception, because it must enter a cluster early to hold a reservation there.

**2. Priority with fairness:** The global scheduler orders work in three steps.

1. It serves teams that are below their guaranteed amount, with the production tier first.
2. It then lends idle capacity to the team with the lowest weighted dominant share.
3. Inside one team, it orders jobs by tier, then by deadline risk, then by waiting time.

The dominant share is the largest fraction that a team holds of any resource. Suppose a pool has 100 GPUs and 1,000 cores. Team A holds 20 GPUs and 100 cores, so its share is 20%. Team B holds 5 GPUs and 400 cores, so its share is 40%. Team A goes next when the weights are equal. This rule matters because a count of GPUs alone would hide the heavy CPU use of team B.

A job is at risk when its latest safe start time is near. That time is the deadline minus the predicted p90 run time minus a margin. A risky job rises only inside its own team, so false deadlines cannot hurt others.

**3. Gang scheduling:** Partial allocation can deadlock. Two 8-node jobs could each hold 4 nodes and wait forever. The cluster scheduler therefore uses one transaction.

```sql
BEGIN;
-- Lock the leader row and stop if my epoch is no longer current.
SELECT epoch FROM leader WHERE epoch = :my_epoch FOR SHARE;
-- Repeat for each chosen node, in node_id order to avoid deadlock.
UPDATE nodes SET free_gpus = free_gpus - 8, free_cpus = free_cpus - 96,
                 free_memory = free_memory - 700
 WHERE node_id = :n AND state = 'READY'
   AND free_gpus >= 8 AND free_cpus >= 96 AND free_memory >= 700;
-- If any update changes zero rows, roll back everything.
INSERT INTO allocations ...;
COMMIT;
```

Some nodes can still fail during startup. If all agents are not ready within 10 minutes, the cluster releases every node and tries again without the bad node. The scheduler prefers nodes in one rack or network block, because gradient exchange is sensitive to the slowest link.

**4. Packing and fragmentation:** Free GPUs are useless to a large job when they are spread over many nodes.

- **Tight packing:** A small job goes to the node with the fewest free GPUs that still fits it. If three nodes have 1, 3 and 8 free GPUs, a 1-GPU job goes to the first. The empty node stays whole for an 8-GPU job.
- **Balanced requests:** A node with 96 cores and 8 GPUs has 12 cores per GPU. I limit each job to its share of cores and memory, because a job with 1 GPU and 90 cores would strand 7 GPUs.
- **Separate CPU work:** CPU jobs go to CPU nodes. A best-effort CPU job may use spare cores on a GPU node, and it leaves when a GPU job needs them.
- **Repair:** When whole nodes are scarce, the scheduler moves small jobs that have fresh checkpoints. It does this only when the move lets a waiting job start.
- **Slices:** Tiny jobs can use a hardware slice of a GPU when the GPU supports it. I keep slices on a few marked nodes so that they do not break up the main pool.

I would measure stranded GPUs, which are free GPUs that no waiting job can use in their present layout.

**5. Backfilling:** The largest waiting job gets a reservation, and small jobs may run only when they do not delay it. Suppose a cluster has 10 nodes. Six are busy for 3 more hours and 4 are free. The first job in line needs 8 nodes.

- The 8-node job can start in 3 hours, when all 10 nodes are free. At that time 2 nodes will be spare.
- A job with 2 nodes and a 2-hour limit may start now, because it ends before the reservation.
- A job with 2 nodes and a 5-hour limit may also start now, because it uses only the 2 spare nodes.
- A job with 3 nodes and a 5-hour limit must wait, because it would delay the large job.

The rule uses the hard limit from the user, so it stays correct when predictions are wrong. Users tend to ask for too much time, and this hides gaps. I can let preemptible jobs backfill on the predicted time, because the scheduler can stop them if they run late.

**6. Preemption and checkpoints:** Preemption serves two cases. A team wants its guaranteed capacity back, or a production job has no room. The global layer decides how much capacity a team may take back in a cluster. The cluster picks the victims.

- Victims must be best effort or running on borrowed capacity. A whole gang stops together.
- The scheduler picks the set that wastes the least work. The cost is GPUs multiplied by the time since the last checkpoint, plus the restart time. Before the restart cost, an 8-GPU job that saved 5 minutes ago loses 0.67 GPU-hours, and one that saved 20 minutes ago loses 2.67.
- The scheduler acts only when the victims free enough room for the waiting job to start.
- The job gets a warning and 120 seconds to save. The scheduler then stops it, whether or not it saved.
- A preempted job keeps its original submission time. After 3 preemptions it is protected for its next run, so it can finish.

Suppose a 64-GPU job has 200 GB of state. Each of the 8 nodes writes 25 GB at 1 GB/s, so a save takes 25 seconds. This fits in the warning period. A save every 30 minutes costs 25 / 1,800, or 1.4% of the run, when training pauses for it. A checkpoint counts only after a small manifest file is written last, so a half-written save is never used. It must include the optimizer state, the step, the random seeds and the position in the data.

**7. Races between decision and allocation:** The global view is always a little old. I handle each race at the place that owns the truth.

- **Two schedulers in one cluster:** Only the leader allocates. Each write checks the leader's epoch, so an old leader that wakes up cannot change anything.
- **Old capacity report:** The global layer subtracts its assignments that the report does not yet include. If the cluster still has no room, it refuses. The job returns to the queue and the quota charge is undone.
- **Quota race:** The usage update is conditional on the limit and shares a transaction with the assignment.
- **Lost reply:** If `Assign` times out, the global layer repeats the same call to the same cluster. It does not send the job to a second cluster until the first one refuses it or confirms a stop. The only exception is the 15-minute rule for an unreachable cluster, which covers jobs marked safe to repeat.
- **Bad node:** The agent checks its real GPUs before it starts a task. If one is missing, it refuses, and the cluster corrects the record.

**8. Heartbeats and node loss:** An agent reports every 10 seconds. After 30 seconds of silence the node gets no new work. After 60 seconds it is marked lost, and its gangs stop and restart from a checkpoint on other nodes.

A silent node may still be running. The cluster does not reuse that node until it returns or is confirmed off. When it returns, the cluster tells it to stop any old attempt. Each attempt writes to its own folder, and only the current attempt can publish the final output. Duplicate compute is therefore possible, but a duplicate result is not. I do not make agents kill work when they lose contact, because a short control plane outage would then destroy every running job.

**9. Retries:** The exit reason decides the action.

| Reason | Action |
|---|---|
| Node loss, network fault or spot reclaim | Start a new attempt from the checkpoint, up to 5 times |
| Preemption | Return to the queue without using a retry |
| Error in user code | Fail at once and show the log |
| Out of memory | Fail and suggest a larger size, because the same size will fail again |
| Run time limit reached | Warn the job 120 seconds before the limit, stop it at the limit and keep the checkpoint |

I would also count failures by node. Three infrastructure failures in a day remove a node for testing, because one bad GPU can fail many jobs.

**10. Autoscaling and cost:** Reserved nodes cover steady demand, and cloud nodes cover peaks. The signal is waiting work that cannot fit, by shape. Utilization alone is a poor signal, because a cluster can be 85% allocated and still have no room for a gang.

- For a gang, the autoscaler asks for all missing nodes. If the provider cannot supply them in time, it returns the partial set.
- It adds nodes only when the expected wait is longer than the startup time and the team's budget allows it.
- Spot nodes take only preemptible jobs that write checkpoints.
- Before removal, a node takes no new jobs and finishes its current ones. Tight packing helps here, because it leaves nodes fully empty.

**11. Predicting run time:** A prediction improves the backfill and the expected start time. I would add it after the basic scheduler works.

- **Label:** The label is the actual run time. Jobs that were stopped early have only a lower bound, so I treat them as censored.
- **Features:** I use the team, the image, the command template, the GPU type and count, the input size and past run times. All of them are known at submission.
- **Baseline:** The baseline is the median run time of recent jobs with the same team and template.
- **Model:** Gradient-boosted trees predict the p50 and the p90.
- **Offline metrics:** I check pinball loss and whether 90% of jobs finish within the p90, on a later time period than the training data.
- **Online metrics:** I check how often backfilled jobs run late, and whether queue wait falls.
- **Safety:** The model only ranks and estimates. The hard limit still protects reservations. Placement itself changes run time, so I log the placement and retrain on recent jobs.

**12. Keeping tenants apart:** Each job runs in a container with its team's identity and short-lived credentials. The identity can read only that team's data. Network rules block traffic between jobs of different teams. Teams that need strict separation get whole nodes. Quotas also limit waiting jobs, so one sweep cannot fill the queue.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Two layers | Clusters keep working alone | Packing across clusters is slightly worse | With one cluster, I would drop the global layer |
| Relational database as the queue | Order, quota and state change together | It has a write limit | At thousands of assignments per second |
| Late assignment to clusters | Less work is stuck behind a busy cluster | A cluster may briefly run dry | I would lengthen the list for very short jobs |
| Borrowing with preemption | Idle GPUs get used | Some work is lost | If most jobs cannot write checkpoints |
| Reservation plus backfill | Large jobs have a bounded wait | Some nodes may stay idle before the start | If no job needs more than one node |
| Tight packing | Whole nodes stay free | Jobs on one node share network and disk | For jobs that are sensitive to noise, I would spread them |
| Waiting before a job moves off a silent cluster | Few duplicate runs | Recovery is slower | For short jobs, which are cheap to repeat |

Utilization and waiting time pull against each other. At 100% allocation every new job must wait. I would target 80% on reserved GPUs and use preemptible work to fill the rest.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Global scheduler dies | New assignments stop, and running jobs continue | A standby takes the lease in about 30 seconds and reads state from the database |
| Global database fails | Submissions fail, and running jobs continue | Fail over to the replica in another zone. Clusters send their reports again. |
| Cluster scheduler dies | No new allocations in that cluster | A new leader raises the epoch and compares its records with agent reports |
| Whole cluster is unreachable | Its jobs become `UNKNOWN` | Wait 15 minutes, then restart only the jobs that are marked safe to repeat |
| Agent crashes | The container may continue | The agent restarts and finds its containers by their job labels |
| Object storage is slow | GPUs wait for data or saves | Alert on data wait time, and stop new starts for that dataset |
| Bad image or bad code in a sweep | Thousands of jobs fail quickly | Pause the sweep after a high early failure rate |
| Quota counter drifts | A team is blocked or gets too much | A check every 5 minutes rebuilds usage from active attempts |

I would watch these measures, split by team, tier, shape and cluster.

- **Queue wait:** I track p50, p90 and the oldest waiting job. An average would hide a stuck 64-GPU job.
- **Service level:** I track the share of jobs inside a team's guarantee that start on time, and the share of deadlines met.
- **Allocation:** I divide allocated GPU hours by available GPU hours.
- **Useful work:** I subtract lost work, startup time and idle GPU time from the allocated hours. This number is closer to what users value.
- **Throughput and failures:** I track finished jobs and GPU hours per day, and failures by reason.
- **Scheduler health:** I track the time per pass, refused assignments, stranded GPUs and the age of capacity reports.

An on-call engineer gets a page when jobs stop being assigned while capacity is free. A slow rise in stranded GPUs only creates a ticket.

**Follow-ups:**

The report lists no follow-ups, so these are answers to the practice questions.

1. **How do you prevent starvation of a 64-GPU job?** Its place in the queue rises with waiting time. When it reaches the front, a cluster reserves nodes for it, and backfilled jobs may not delay that reservation. If the expected start would miss the 2-hour target, the scheduler preempts borrowed work early enough to meet it. Waiting until 2 hours have passed would already break the promise.
2. **What if the assignment call times out?** I send the same message with the same attempt number to the same cluster. The cluster has either stored it or not, and both cases end in one attempt. I try another cluster only after a refusal, a confirmed stop, or the 15-minute rule for an unreachable cluster.
3. **Why is the platform slow at 90% allocation?** Allocation shows who holds the GPUs, and it does not show useful work. I would check GPU activity, data wait time and restarts for the largest users. Next I would check stranded GPUs and queue wait by job size. Common causes are slow data loading, idle notebooks and long image pulls.
4. **What if a team marks everything urgent?** Tier and deadline order work inside that team, and the team's quota does not change. The production tier needs permission and has its own budget. The team therefore only competes with itself.
5. **What if a cluster disappears for an hour?** Its jobs probably continue, so I mark them `UNKNOWN`. After 15 minutes I restart the jobs that are safe to repeat, from their last checkpoint, with a new attempt number. When the cluster returns, it stops the old attempts. Those attempts cannot publish output.
6. **How would you add notebooks?** Notebooks need a fast start and use GPUs poorly. I would give them a small pool with GPU slices, a time limit and automatic stop when idle. Best-effort jobs could fill that pool at night.
7. **Would you build or reuse?** I would reuse Kubernetes to run containers and an existing batch queue for quotas and gangs in each cluster. Slurm is a strong choice for pure training clusters. I would write only the global layer, because placement by data, quota and cost is specific to the company. I would replace a cluster scheduler only after measurements showed a limit.
8. **What changes at ten times the usage?** GPU nodes grow to about 6,410. I would limit each scheduling cell to about 1,000 nodes, so there would be at least 7 GPU cells. State writes would reach about 1,150 per second at peak, which one strong primary can still handle. A pass over 100,000 waiting jobs would be slow, so I would group jobs with the same shape and test each shape once.

I would grow the system in stages.

- **Stage 1:** One cluster has a queue, quotas, gangs and retries. This already gives most of the value.
- **Stage 2:** Several clusters share the global queue. Borrowing, preemption and the checkpoint library arrive here.
- **Stage 3:** Backfill uses predictions, and the autoscaler buys capacity by cost.
- **Stage 4:** Clusters are split into cells, and the global database is split by team if writes require it.

**What a strong answer shows at each level:**

The report states no level. These are my expectations for general levels, and they are not an official Netflix rubric.

- **Mid level:** The candidate gives a working path from submission to completion, a clear state machine, and safe retries. The candidate explains gang scheduling when asked.
- **Senior:** The candidate sizes the system, sees that large jobs use most of the hours, and chooses a layered design with reasons. The candidate raises stale state, fragmentation, backfill and preemption without help.
- **Staff:** The candidate separates allocation from useful work, ties choices to cost, and decides what to buy or build. The candidate plans the stages, sets sharing rules that teams cannot easily abuse, and names the measurement that would change the design.

Netflix reports say that communication and clarification count heavily. State each assumption, ask for a yes or a correction, and check in before each deep dive.
