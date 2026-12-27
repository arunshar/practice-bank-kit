# f072: Job scheduler with cron, pause and resume, model answer

The main idea fits in three sentences. The database decides what is due, and the queue only carries work that is already due. One transaction records a launch and moves the job to its next fire time, so a crash can never separate the two. Leader election keeps one scheduler busy, but the row lock and the unique key `(job_id, fire_time)` are what stop a double launch.

**Suggested use of 60 minutes:** Spend 5 on questions and scale, 5 on the diagram, 10 on the API and tables, 10 on the dispatch path, 20 on the four failures and 10 on trade-offs.

**Clarify:**

Ask these questions first, and state your default if the interviewer hands the choice back.

- What happens to fire times that pass while a job is paused? I skip them. Running a day of missed launches at the moment of resume would surprise most users.
- What if the previous run is still active at the next fire time? I allow both by default, because workers are unlimited. A job can ask to skip instead.
- If a run is queued but has not started when pause arrives, may it start? I say no. This question is easy to miss, and it changes the design of pause.
- Is a job safe to run twice? The owner must declare this, because the scheduler cannot know it.
- How late may a launch be? I assume 2 seconds normally and 30 seconds in the worst minute.

**Scale:**

All inputs are assumptions. The arithmetic shows whether one leader and one database are enough.

| Quantity | Arithmetic | Result |
|---|---|---|
| Runs per day | 200,000 jobs x 24 | 4.8M |
| Average launch rate | 4.8M / 86,400 s | about 56 per s |
| Worst minute | 50 percent of 200,000 jobs | 100,000 launches |
| Launch rate in the worst minute | 100,000 / 30 s | about 3,300 per s |
| Capacity of one dispatch thread | 500 jobs per batch / 0.1 s per batch | 5,000 per s |
| Runs in flight after the burst | nearly all of the 100,000, since a mean run lasts 60 s | up to 100,000 |
| Heartbeats | 100,000 / 30 s | about 3,300 per s |
| Row writes in the burst | 3,300 x (insert run, advance job, mark published, claim, finish) + 3,300 heartbeats | about 20,000 per s |
| Job storage | 200,000 x 2 KB | 400 MB |
| Run history | 4.8M x 0.5 KB x 30 days | 72 GB |

Two conclusions follow. One leader is enough, because a single thread covers the worst minute if a batch takes 100 ms. One database primary should also be enough on a large machine, because most of these writes can be batched. The batch time and the 20,000 row writes are planning numbers, so I would load test the top of the hour before launch.

The average rate is misleading here. The worst minute launches about 60 times faster than the average, because people like to schedule jobs at minute zero.

**API:**

```
submit(job, cron_expression, idempotency_key) -> job_id
pause(job_id)   -> state      # repeating the call is harmless
resume(job_id)  -> state, next_run
cancel(job_id)  -> state      # final
get(job_id)     -> state, last_run, next_run
list_runs(job_id, cursor) -> runs, newest first
```

```json
{
  "job": {
    "command": "refresh_report",
    "args_ref": "args/42",
    "timezone": "America/Chicago",
    "idempotent": true,
    "overlap": "allow",
    "max_runtime_s": 3600,
    "max_attempts": 3
  },
  "cron_expression": "0 9 * * *"
}
```

- A repeated `submit` with the same key returns the first `job_id`. Without the key, a client timeout could create two copies of the same schedule.
- A bad cron expression is rejected at `submit`, so the dispatcher never meets one.
- `pause` and `resume` on a canceled job return a conflict error.
- `resume` on an active job changes nothing. If it computed the next fire time again, it could skip a launch that is due but not yet dispatched.

Workers use three internal calls: `claim`, `heartbeat` and `finish`. They go through a small stateless Run API. Up to 100,000 workers cannot each open a database connection, so the Run API pools connections and batches the heartbeats.

**Data model:**

I use one relational database with synchronous replication to a standby. The design needs a transaction across two tables, and it needs row locks.

`jobs` holds the schedule.

| Field | Why it exists |
|---|---|
| `job_id` | Primary key |
| `owner_id`, `idempotency_key` | A unique pair that stops a double submit |
| `spec` | The command, arguments and limits |
| `cron_expr`, `timezone` | The rule for the next fire time |
| `state` | `ACTIVE`, `PAUSED` or `CANCELED` |
| `next_fire_time` | The only column that the dispatcher searches on. It is null when the job is paused or canceled. |

The question calls the first job state "running". I name it `ACTIVE`, so nobody confuses it with a run that is executing.

`job_runs` holds one row per launch.

| Field | Why it exists |
|---|---|
| `job_id`, `fire_time` | Primary key. This pair is the identity of a launch. |
| `status`, `reason` | See the state diagram |
| `published_at` | Null until the queue message has been sent |
| `attempt` | Rises on every claim and never resets. It also works as the fencing token. |
| `worker_id`, `lease_expires_at` | Who holds the run, and until when |
| `started_at`, `finished_at`, `error` | Visibility |

`scheduler_lease` has one row with `holder`, `epoch` and `expires_at`.

- Index for dispatch: `jobs (next_fire_time) WHERE state = 'ACTIVE'`.
- Index for publishing: `job_runs (published_at) WHERE status = 'PENDING'`.
- Index for recovery: `job_runs (lease_expires_at) WHERE status = 'RUNNING'`.

The three visible facts need no extra writes. The next run is `next_fire_time`. The last run is the newest row in `job_runs` that has started, which the primary key finds quickly. The status is the job state together with the status of that last run.

**States:**

```
 Job:   ACTIVE <----> PAUSED
          |             |
          +-> CANCELED <+

 Run:   PENDING ---claim---> RUNNING ---finish---> SUCCEEDED or FAILED
         |  ^                   |
         |  |                   | lease expired
         |  +--- idempotent, ---+
         |       attempts left, |
         |       job ACTIVE     +--- any other case ---> NEEDS_REVIEW
         v
        SKIPPED (paused, canceled or overlapping)
```

**Architecture:**

```
  users --> Job API ------+
                          v
                 +------------------+  dispatch, one transaction   +------------+
                 |    Database      |<---------------------------->| Scheduler  |
                 |  jobs, job_runs, |  read unpublished runs       | leader     |
                 |  scheduler_lease |----------------------------->| + standbys |
                 +------------------+                              +------------+
                          ^                                              |
          claim,          |                                              | publish
          heartbeat,      |                                              v
          finish     +---------+                                  +------------+
                     | Run API |<------------ Workers <-----------| Work queue |
                     +---------+                                  +------------+
```

Each component answers one requirement.

| Component | Requirement that needs it |
|---|---|
| Database | The schedule and state survive a restart |
| Leader and standbys | Launches continue after a scheduler dies |
| Unique run key | Failover never launches a run twice |
| Work queue | Launching does not depend on when a worker picks up the work |
| Run API | Unlimited workers do not overload the database |

The leader runs three loops.

1. **Dispatch:** Every second, turn due jobs into `PENDING` runs.
2. **Publish:** Send a message for each `PENDING` run that has none, then set `published_at`.
3. **Recover:** Every 10 seconds, handle runs with an expired lease. Also publish again when a run has stayed `PENDING` for longer than the oldest message in the queue.

**Dispatch pseudocode:**

```
begin
  now  = database clock
  rows = select * from jobs
          where state = 'ACTIVE' and next_fire_time <= now
          order by next_fire_time limit 500
          for update skip locked

  for job in rows:
      fire = latest cron time that is <= now     # normally equals next_fire_time
      if job.overlap == 'skip' and job has a PENDING, RUNNING or NEEDS_REVIEW run:
          status = 'SKIPPED'
      else:
          status = 'PENDING'
      insert into job_runs (job.job_id, fire, status)
          on conflict (job_id, fire_time) do nothing
      count the cron times from job.next_fire_time up to, but not including, fire
                                                # these are the missed times
      job.next_fire_time = first cron time that is > now
  write all inserts and updates as two batch statements
commit
```

If this loop meets a full batch, it runs again at once and does not wait for the next second.

**Leader lock pseudocode:**

```
acquire():                                   # standbys try every 2 s
    sent = local monotonic clock
    update scheduler_lease
       set holder = me, epoch = epoch + 1, expires_at = now() + 10 s
     where expires_at <= now()
    returning epoch                          # zero rows means somebody else leads
    if one row changed: stop_at = sent + 8 s

renew(epoch):                                # the leader does this every 3 s
    sent = local monotonic clock
    update scheduler_lease set expires_at = now() + 10 s
     where holder = me and epoch = :epoch and expires_at > now()
    if one row changed: stop_at = sent + 8 s
    else: stop all loops

release(epoch):                              # on a clean shutdown
    stop all loops and wait for open transactions
    update scheduler_lease set expires_at = now()
     where holder = me and epoch = :epoch
```

The leader also stops its loops when its own monotonic clock passes `stop_at`. That covers a leader that cannot reach the database. The release step matters for deployments, because a standby then takes over within 2 seconds.

**Deep dives:**

**1. How pause works:** Pause is a change of state in the database, and no worker receives a signal. The change must still cover runs that are waiting in the queue.

```
pause(job_id):
begin
  select * from jobs where job_id = :id for update
  if state = 'CANCELED': rollback and return a conflict error
  if state = 'PAUSED': commit and return         # a repeated call
  update jobs set state = 'PAUSED', next_fire_time = null
  update job_runs
     set status = 'SKIPPED' if attempt = 0 else 'NEEDS_REVIEW',
         reason = 'paused'
   where job_id = :id and status = 'PENDING'
commit
```

The job row lock puts pause and dispatch in a clear order.

- If dispatch commits first, its new run is `PENDING`, and pause skips it unless a worker has already claimed it.
- If pause commits first, dispatch no longer sees the job as `ACTIVE`.
- If a worker claims the run first, the run has started, so it is allowed to finish.

This gives a promise that is easy to state: after `pause` returns, nothing new starts. A design that checks the state only in the dispatcher is weaker. If the queue has a backlog of 10 minutes, users would see new runs start for 10 minutes after they paused the job.

`cancel` uses the same transaction with a different state, and it also accepts a paused job. A repeated cancel returns success and changes nothing. `resume` locks the job and checks that it is `PAUSED`. Then it sets `ACTIVE` and computes the first cron time after now.

**2. No double launch:** Four causes need four guards.

| Cause | Guard |
|---|---|
| Two schedulers believe they lead | The job row lock. The second one sees a `next_fire_time` in the future and finds nothing to do. |
| The database clock moves backward after a failover, and a resume then computes a fire time that has already run | The unique key `(job_id, fire_time)` |
| The queue delivers a message twice | Only one conditional claim succeeds |
| A slow worker returns after its lease expired | Its `attempt` number is old, so its update changes no rows |

```
claim:  update job_runs
           set status = 'RUNNING', attempt = attempt + 1, worker_id = me,
               started_at = coalesce(started_at, now()),
               lease_expires_at = now() + 90 s
         where job_id = :j and fire_time = :t and status = 'PENDING'
        returning attempt          # zero rows means drop the message

finish: update job_runs set status = :result, finished_at = now()
         where job_id = :j and fire_time = :t and attempt = :attempt
           and status in ('RUNNING', 'NEEDS_REVIEW')
```

The worker acknowledges the queue message right after the claim commits. From then on the lease protects the run, so a job of several hours does not need a long queue timeout. A finish is accepted in `NEEDS_REVIEW` because no second attempt has started, so the late result is the true one.

**3. The point that is easy to miss:** The standby database must be synchronous. With an asynchronous standby, a database failover can lose the last second of commits. The new primary then still shows the old `next_fire_time` and has no run row, so it launches a run that a worker is already executing. Neither the leader lock nor the unique key can help, because both live in the data that was lost. The cost is one extra network round trip per commit, and batching makes that cheap. With only one standby, its loss would also stop all commits. I would run two standbys in the other two zones, let a commit wait for either one, and promote the one that has the most recent log.

**4. What the guarantee covers:** The scheduler can promise one launch per fire time. It cannot promise that the effect happens once after a worker crash, because it cannot see how far the job got. For idempotent jobs I give at least one completed attempt while attempts remain. For other jobs I give at most one automatic attempt. The worker passes `(job_id, fire_time)` to the job, so the job can use it as an idempotency key in outside systems.

**5. Cron and time zones:** The next time is computed in the job's zone and stored in UTC. If a daily time does not exist on the spring clock change, the run happens at the next valid minute. If a daily time happens twice in autumn, it runs the first time only. A schedule such as every 15 minutes keeps going through both hours.

**Trade-offs:**

| Component | My choice | Credible alternative | Why I chose it, and when I would change |
|---|---|---|---|
| Dispatch | One leader | Shards by `hash(job_id)`, each with its own lease | One thread covers the assumed peak. Shards add ownership and rebalancing. I would switch when a load test shows that one leader misses the 30-second target. The guards stay the same. |
| Leader lock | A row in the same database | etcd or ZooKeeper | It adds no new system, and dispatch cannot work without this database anyway. etcd fits when many services need election or recovery must be faster. It still needs the guards in the database. |
| Schedule store | Relational database | Key-value store with conditional writes | One transaction covers the run and the next fire time. A key-value store scales further, but the due-time index becomes my job. |
| Hand-off | Queue with per-message acknowledgment | Workers poll the database | An unlimited number of pollers would overload the database. Polling is fine for a small, fixed worker pool. |
| Outbox | The `PENDING` run row | A separate outbox table | The run row already holds everything the message needs. A separate table fits when other teams consume the events. |
| Missed times after an outage | Run the latest only | Run every missed time | Most recurring jobs refresh something. Billing for each hour would need every time, with a rate limit. |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The reply to a claim is lost | The run is `RUNNING`, but no worker executes it. The lease expires, and the normal recovery rule applies. A job that is not idempotent goes to `NEEDS_REVIEW` although it never ran. |
| The leader dies | The lease expires within 10 seconds, and a standby notices within 2 more. Launches are up to about 12 seconds late, plus the time to clear the backlog. |
| The database primary dies | A standby takes over with every committed launch, because a commit waits for at least one standby. Nothing launches during the switch. |
| The queue is down | Runs stay `PENDING` and are published after it recovers. Pause still works on them. |
| The Run API is down | Workers cannot claim or renew. Recovery must wait until the API has been healthy for one full lease period, or it would treat every live run as lost. |
| A job hangs | The worker stops it at `max_runtime_s` and reports a failure |
| One bad row breaks a batch | The dispatcher retries the jobs one at a time and flags the bad one, so other jobs keep running |

I would alert on these signals:

- **Schedule lag:** This is the time from `fire_time` to `published_at`, at the 50th and 99th percentiles. It is the main health number.
- **Oldest due job:** This catches a single stuck job that percentiles hide.
- **Unique key conflicts:** The row lock should prevent nearly all of them. A value above zero means that a clock moved backward or the dispatch code has a bug.
- **Leader changes:** Frequent changes of `epoch` point to long pauses or a slow database.
- **Runs in `NEEDS_REVIEW`:** Each one waits for a person, so the owner gets a message.
- **Canary job:** A separate system expects a run every minute and alerts when it is missing. A dead scheduler sends no errors of its own.

**Follow-ups:**

**The dispatcher crashes between the schedule update and the enqueue. What happens?** The update and the new run row commit together. If the crash comes before the commit, nothing changed, and the next leader starts again. If it comes after the commit, the run is `PENDING` with no `published_at`, and the next leader publishes it. If the crash comes after the publish but before `published_at` is set, the message is sent twice, and the second claim fails.

**A worker crashes in the middle of a run. What happens?** The heartbeats stop, and the 90-second lease expires. The recovery loop locks the job row and then checks three conditions. The job must be idempotent, it must have attempts left, and it must still be `ACTIVE`. If all three hold, the run goes back to `PENDING` with `published_at` cleared. Otherwise it goes to `NEEDS_REVIEW`. A lost worker may still be alive behind a broken network, so a worker must stop its job when it cannot renew the lease.

**The scheduler restarts. What does it recover?** It recovers nothing from memory, because it keeps nothing there that matters. It competes for the lease and runs the same three queries. If the outage lasted several fire times, each job gets one run for the latest missed time.

**The clocks disagree. What goes wrong?** Scheduler clocks do not decide what is due, because every comparison uses the database clock. Workers and leaders use their own monotonic clocks only to measure short intervals. One source of error remains, which is a database failover to a machine with a slightly different clock. A clock that is ahead fires jobs early by that difference. A clock that is behind fires them late. A resume at that moment could compute a fire time that already ran, and the unique key blocks that repeat. If schedulers used their own clocks, I would have to accept an error of up to one tick.

**Why one leader, and what about split brain?** One active scanner is simple to reason about, and it is fast enough here. Two leaders can overlap briefly if one is paused for longer than its lease. This costs some wasted queries and perhaps a duplicate message, but it cannot cause a double launch. I would say this directly: the lease gives liveness, and the database constraints give safety.

**Why use a queue?** The dispatcher can finish its work without waiting for a worker to accept the run. The queue absorbs the 100,000 launches at the top of the hour. It redelivers a message if a worker dies before the claim, and its depth is a useful signal.

**Can a user kill a run that has started?** I would add a separate `kill(job_id, fire_time)` call. It sets a flag on the run, and the worker reads the flag in its heartbeat response. Pause stays simple, because the two needs are different.

**How would you grow this 100 times?** The worst minute becomes 10 million launches, or about 330,000 per second. I would split both tables by `hash(job_id)`, so that a job and its runs stay in one transaction. Each shard gets its own lease row and leader. I would also ask owners to allow a small random delay, because that removes much of the peak at no hardware cost.

**How does this compare with Snowflake's own product?** From memory, Snowflake has Tasks with cron schedules, a suspend and resume command, and an option for overlapping runs. Check the current documentation before you say more than that in the interview.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate draws the store, dispatcher, queue and workers in 5 minutes. The candidate has a due-time index, a durable pause state and a unique launch key.
- **Senior:** The candidate also walks through each crash window, writes the claim and the lock in pseudocode, and separates idempotent jobs from others. Numbers support the choice of one leader.
- **Staff:** The candidate also explains why the lock alone is not a safety guarantee, closes the gap between pause and queued runs, and raises the synchronous standby. The answer says when each choice stops being right and how operators will notice.

**Common mistakes:**

- Saying that leader election prevents duplicates invites the split-brain question.
- Updating the schedule and the queue in two separate steps loses or repeats a launch.
- Checking for pause only in the dispatcher lets queued runs start later.
- Spending time on worker autoscaling or cron parsing answers a question that nobody asked.
- Retrying every lost run ignores jobs that are not safe to repeat.
