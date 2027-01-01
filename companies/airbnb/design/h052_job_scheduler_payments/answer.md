# h052: Design a job scheduler, extended to payment jobs, model answer

The database holds the truth about every job, and the queue holds only work that is due now. Delivery is at least once, so each state change is a conditional update that one worker can win. For payments, the worker saves its intent before it calls the provider, and every resend uses the same key. A missing answer means "unknown", and the system asks the provider before it does anything else.

**Suggested use of 60 minutes:** Spend 6 on questions and scale, 14 on the general scheduler, 25 on the payment changes, 10 on failures and monitoring, and 5 on trade-offs. The interviewer is reported to steer this round, so follow their lead when they pick a thread.

**Clarify:**

Ask these questions first, and state your default if the interviewer hands the choice back.

- What does 10 million count? I assume jobs executed per day.
- How late may a job start? I assume 5 seconds when a customer is waiting, and 15 minutes for scheduled charges.
- What happens to a duplicate key at the payment service? I assume that it returns the first result, or "in progress" while the first call is still running.
- How long does the payment service keep a key? I assume at least 24 hours. This limit decides how long an automatic resend is safe.
- What is the provider's rate limit? I assume 2,000 requests per second.
- Is a declined card retried? I assume that this is a business rule, and that each new try is a new job.
- Do jobs depend on each other? I assume not. A long chain of steps would fit a workflow engine better.
- How available must the service be? I propose 99.95 percent for accepting jobs, which allows about 22 minutes of downtime in a 30-day month. The three zones and the synchronous replica work toward this target.

**Scale:**

All inputs are assumptions except the 10 million figure, whose unit was not reported.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average rate | 10M / 86,400 s | about 116 jobs per s |
| Worst burst | 500,000 charges due in one minute | 500,000 jobs |
| Fastest drain of the burst | 500,000 / 2,000 per s | 250 s |
| Drain when all other classes are busy | 500,000 / (30% x 2,000 per s) | 833 s, about 14 minutes |
| Busy worker slots | 2,000 per s x 1 s | 2,000 |
| Worker machines | 3,000 slots / 100 per machine | 30, or 10 in each zone |
| Row writes per job | create, mark sent to queue, lease, mark running, finish, attempt start, attempt end, event, event sent | 9 |
| Peak row writes | 2,000 x 9 | 18,000 per s |
| Average row writes | 116 x 9 | about 1,040 per s |
| Database primaries | 18,000 / 5,000 per primary = 3.6, raised to a power of two with headroom | 8 |
| Job storage per day | 10M x 1 KB x 2 for indexes | 20 GB |
| Attempt storage per day | 10M x 1.2 attempts x 0.5 KB | 6 GB |
| Storage for 90 days | 26 GB x 90 | 2.34 TB before replicas |

The provider limit controls the speed of this system. More workers cannot drain the burst faster than 250 seconds, so priority matters more than raw throughput. The 30 machines leave 2,000 slots after the loss of one zone, which is still enough.

The 5,000 writes per primary is a cautious planning number that I would load test. The average load fits on one primary, so a first version can start there. If 10 million meant jobs per hour, the average would be about 2,800 per second. That is above the assumed provider limit, so I would need a higher limit or more providers.

**API:**

```
POST   /jobs                    create a one-time job. Header: Idempotency-Key
GET    /jobs/{id}               status, attempts and the provider payment ID
POST   /jobs/{id}/cancel        allowed only while no request can be open
POST   /schedules               create a recurring schedule. Header: Idempotency-Key
PATCH  /schedules/{id}          edit, pause or resume. Header: If-Match: <version>
GET    /jobs?status=DEAD_LETTER operator list with a cursor
POST   /jobs/{id}/resolve       operator action with a reason
```

```json
{
  "operation": "charge",
  "payload": {"payment_method_token": "pm_81", "amount_minor": 12500, "currency": "USD"},
  "schedule_at": "2027-03-01T09:00:00Z",
  "max_attempts": 8
}
```

- The merchant ID comes from the caller's credentials and never from the body.
- The API returns `201` only after the job row is committed. This commit is the promise that the job will not be lost.
- The same key with the same body returns the first job. The same key with a different body returns `409`.
- Amounts are integers in the smallest currency unit.

**Data model:**

I use a relational database with 256 logical shards on 8 primaries. The shard number is part of every `job_id`, so any call can find the row.

- A one-time job goes to the shard of `hash(merchant_id, idempotency_key)`. A repeated create reaches the same shard, so a unique constraint can catch it.
- A child of a schedule stays on the shard of its schedule, so one local transaction can create it and move the schedule forward.
- A business retry stays on the shard of its parent, so the unique key on the parent and the retry number can be checked in one place.
- A large merchant is spread over many shards, because the hash includes the key.

`schedules` holds what should repeat.

| Field | Why it exists |
|---|---|
| `schedule_id`, `merchant_id`, `idempotency_key` | Identity, access control and safe creation |
| `recurrence`, `tz` | The rule for the next time. A named zone is needed because local time moves in UTC. |
| `next_occurrence_at` | The only time that the expander searches on |
| `operation`, `payload` | The template for each child job |
| `status`, `version` | Pause and resume, and protection against two editors |

`jobs` holds one unit of work.

| Field | Why it exists |
|---|---|
| `job_id`, `merchant_id`, `idempotency_key`, `request_hash` | Identity and safe creation |
| `schedule_id`, `occurrence_time` | Link to the schedule. Both are null for a one-time job. |
| `parent_job_id`, `retry_number` | Link to a failed charge when this job is a later business retry |
| `operation`, `payload` | What to run. The payload never changes after the first claim. |
| `provider_key` | The key sent to the payment service. It is built from `job_id` and the operation. |
| `priority`, `provider` | Choose the queue and the rate limit |
| `schedule_at`, `next_attempt_at` | The planned time, which stays fixed, and the next time to act |
| `status` | See the state diagram |
| `outcome_open` | True from the first send until a definite answer arrives. It blocks a cancel. |
| `first_sent_at` | Stops automatic resends before the provider forgets the key |
| `attempt_count`, `max_attempts`, `lease_loss_count` | Limits for sends and for crashes before a send |
| `lease_owner`, `lease_expiry`, `fencing_token` | Who holds the job. The token rises on every claim. |
| `enqueued_at` | Finds jobs whose queue message was lost |
| `provider_payment_id`, `last_response` | Evidence for support and reconciliation |
| `created_at`, `updated_at`, `version` | Audit and safe edits |

- Unique: `(merchant_id, idempotency_key)`, `(schedule_id, occurrence_time)` and `(parent_job_id, retry_number)`.
- Index for work: `(shard_id, priority, next_attempt_at)` for rows in `PENDING`, `RETRY_WAIT` or `UNKNOWN`.
- Index for recovery: `(shard_id, lease_expiry)` for rows in `LEASED` or `RUNNING`.

`job_attempts` keeps one row per send with the key, the times, the outcome class and the response code. `outbox_events` holds results that merchants and other services must hear about. `operator_actions` records who did what and why.

**States of a job:**

```
          claim          save intent         definite success
 PENDING ------> LEASED -----------> RUNNING ---------------> SUCCEEDED
    ^              |                  |  |  \
    |              | lease expired    |  |   +-- definite failure --> FAILED
    |              v                  |  |
    |          RETRY_WAIT <-----------+  +-- no answer, 5xx or
    |            |   ^     refused, not run   lease expired --> UNKNOWN
    |            |   |                                            |
    |            |   +------- key not found, same key ------------+
    |            +--> LEASED (next claim)                         |
    |                                         query result --> SUCCEEDED
    |                                                       or FAILED
    +-- due time not reached

 PENDING or RETRY_WAIT with outcome_open = false --> CANCELLED
 RETRY_WAIT or UNKNOWN out of attempts or time   --> DEAD_LETTER
 DEAD_LETTER -- operator --> UNKNOWN (ask again), SUCCEEDED or FAILED with evidence
```

`LEASED` and `RUNNING` look similar, but the difference is the most useful part of the state machine. `LEASED` proves that nothing was sent under this claim, so a crash there is safe to retry. `RUNNING` means that a request may have been sent, so a crash there leads to `UNKNOWN`.

**Architecture:**

```
 merchants, internal services
            |
            v
         Job API ------> Sharded SQL (schedules, jobs, attempts, outbox)
                          ^    ^   |                ^            ^
            create child  |    |   | due jobs       | claim,     | query and
            jobs          |    |   v                | save       | settle
                    Expander   |  Dispatcher        |            |
                               |   | rate budget    |         Resolver
                         Sweeper   v                |            |
                       (old      Priority queues -> Workers      |
                       leases)                      |            |
                                                    v            v
                                               Payment service and providers

 outbox --> publisher --> merchant webhooks, ledger readers, analytics
 provider settlement file --> reconciler --> mismatches --> operator console
```

- **Expander:** It creates child jobs up to one hour early. One transaction inserts the child and moves `next_occurrence_at`.
- **Dispatcher:** It reads due jobs once per second, publishes a small message with the job ID, and sets `enqueued_at`. It publishes again when a message is too old and the job was never claimed.
- **Worker:** It claims the job, saves the intent, calls the payment service and saves the result.
- **Resolver:** It claims `UNKNOWN` jobs that are due and asks the payment service for the outcome.
- **Sweeper:** It looks for expired leases every 5 seconds.

Several copies of each part run in three zones. Each copy holds short leases on shards to avoid repeated scans. Two owners of one shard do no harm, because the unique keys and conditional updates decide who wins.

```sql
-- 1. Claim. Zero rows means that another worker won or the job is not runnable.
UPDATE jobs
   SET status = 'LEASED', lease_owner = :worker,
       lease_expiry = now() + interval '60 seconds',
       fencing_token = fencing_token + 1, version = version + 1
 WHERE job_id = :id
   AND status IN ('PENDING', 'RETRY_WAIT')
   AND next_attempt_at <= now()
RETURNING fencing_token, provider_key, payload;

-- 2. Save the intent and insert the attempt row, commit, and only then send.
--    Zero rows means that the lease is gone, so the worker must not send.
UPDATE jobs
   SET status = 'RUNNING', outcome_open = true,
       attempt_count = attempt_count + 1,
       first_sent_at = COALESCE(first_sent_at, now()), version = version + 1
 WHERE job_id = :id AND status = 'LEASED'
   AND fencing_token = :token AND lease_expiry > now();

-- 3. Save the result, the attempt row and the outbox event in one transaction.
UPDATE jobs
   SET status = 'SUCCEEDED', outcome_open = false,
       provider_payment_id = :pid, last_response = :resp, version = version + 1
 WHERE job_id = :id AND status = 'RUNNING' AND fencing_token = :token;
```

If step 3 changes zero rows, the worker has lost its lease. It stores the response on the attempt row and wakes the resolver, so the evidence is not wasted.

**Deep dives:**

**1. No job is lost:** The API answers after the commit, and the commit reaches a synchronous replica in another zone. Every later step can be repeated from the saved row.

| Failure point | What repairs it |
|---|---|
| The API crashes before the commit | The caller sends the same key again |
| The expander crashes | The child and the new schedule time commit together, so both exist or neither does |
| The queue loses a message | The dispatcher finds the old `enqueued_at` and publishes again |
| A worker dies | The sweeper finds the expired lease |
| The event publisher dies | The outbox row is still unsent |

The queue is never the only durable copy. This rule also makes a cancel simple, because the database decides whether a message still counts.

**2. No double charge:** Four guards cover four different causes.

| Cause | Guard |
|---|---|
| The merchant repeats a request | Unique `(merchant_id, idempotency_key)` |
| Two expanders handle the same schedule | Unique `(schedule_id, occurrence_time)` |
| The queue delivers a message twice | Only one conditional claim succeeds |
| A request is sent twice after a crash or pause | The payment service sees the same `provider_key` |

The first two guards stop a second job. They matter for money, because a second job would have its own provider key and would charge again. The third guard stops most repeated sends of one job. Only the fourth covers the rest, because a lease cannot stop a paused worker from sending a late request. I would say this directly: execution is at least once, and the charge takes effect once because the payment service removes duplicates by key.

The key must come from saved data. A key made at send time would change after a crash, and the second send would look like a new charge.

**3. Outcome classes:** The worker sorts every answer into one of four classes.

| Class | Examples | Next step |
|---|---|---|
| Definite success | Approved | `SUCCEEDED` |
| Definite failure | Declined card, invalid request | `FAILED`, with no automatic resend |
| Definitely not executed | Rate limit, connection refused before the send | `RETRY_WAIT` with backoff |
| Unknown | Timeout after the send, most 5xx answers, lost worker | `UNKNOWN`, then ask |

A common mistake is to treat a timeout as a normal retryable error. A timeout says only that no answer arrived, and the charge may have gone through.

The third class clears `outcome_open` only when no earlier send of the same job is still unknown. A rate limit on the second send proves nothing about the first one.

**4. Resolving an unknown outcome:** The resolver asks by `provider_key` after 5 seconds, and then waits twice as long each time, up to 15 minutes.

- **Success or decline:** It records the result, exactly as the worker would have done.
- **In progress:** It waits and asks again.
- **Not found:** The first request may still be on its way, so this answer is not proof of failure. The job goes to `RETRY_WAIT` and is sent again with the same key. If both requests arrive, the payment service still creates one charge.
- **No answer for one hour:** The job goes to `DEAD_LETTER`, and a person looks at it.

The system never picks a new key and never moves to a second provider while `outcome_open` is true. Two providers do not share keys, so both could charge the customer.

**5. The key has a lifetime:** A resend is safe only while the payment service remembers the key. The worker checks `first_sent_at` before every send. It stops automatic sends after 20 hours, which leaves a margin inside the 24 hour assumption. After that point, a person must compare the job with the settlement file.

**6. Retries at two levels:** These two kinds of retry need different keys.

- **Technical retry:** We do not know the result, or the request was never executed. It is the same job, the same key and a new attempt row.
- **Business retry:** The card was declined, and policy says to try again, for example after 1, 3 and 5 days. It is a new child job with a new key. The same key would return the old decline forever.

A business retry is created only when the parent is `FAILED`, which is a definite result. The unique key on `(parent_job_id, retry_number)` stops a second copy. The policy must respect card network limits and must stop on hard declines, such as a stolen card.

Technical retries wait a random time between 0 and `min(3600, 30 x 2^(n-1))` seconds. With 8 attempts, the seven maximum waits add up to 3,810 seconds, or about 64 minutes. That is well inside the lifetime of the key.

**7. Recurring charges:** The expander writes each occurrence as its own child job, so every charge has its own history and key.

- An edit may change a child only while it is `PENDING` and has never been claimed. After that, the edit applies to the next occurrence.
- The key excludes the schedule version on purpose. An edit cannot create a second charge for the same occurrence.
- A changed billing day creates a new occurrence time. For subscriptions, I would therefore add a unique billing period, such as `2027-03`, to stop two charges in one month.
- After an outage, each missed period runs once. A general scheduler can skip to the latest run, but skipping a billing period loses revenue.

**8. Priority and rate limits:** I use four classes, and each has a guaranteed share of the provider's rate.

| Class | Share of 2,000 per s |
|---|---|
| Customer is waiting | 50 percent, or 1,000 per s |
| Scheduled charges and refunds | 30 percent, or 600 per s |
| Retries | 15 percent, or 300 per s |
| Reconciliation | 5 percent, or 100 per s |

- An idle class lends its share to the others. Strict priority would be simpler, but a long busy period could then starve reconciliation.
- The dispatcher releases jobs at the budgeted rate, so jobs wait in the database and not in a worker.
- A shared token bucket per provider checks each send. The worker asks for a token after the claim and before it saves the intent. Without a token, the job returns to `RETRY_WAIT` and does not use up an attempt, because nothing was sent.
- Each merchant has a limit on running jobs, so one merchant cannot fill all slots.
- If the shared limiter is down, each worker falls back to a fixed small share of the rate.
- A circuit breaker pauses a provider that keeps failing. Its jobs wait and keep their attempts.

**9. Cancel and refund:** A cancel is one conditional update that requires `PENDING` or `RETRY_WAIT` and `outcome_open = false`. It races fairly with a claim, because both change the same row. If the claim wins, the API returns `409` with the current state. The caller can then create a refund job after the charge succeeds.

A refund is a normal job with its own key and a link to the original payment. The payment service checks that total refunds never exceed the charge, because it owns the ledger.

**10. Dead letters and people:** `DEAD_LETTER` is a state in the database, so an expired queue message cannot erase it. The console shows the attempts, the key and the last response. An operator can do these things:

- Ask the provider again with the same key.
- Send again with the same key while the key is still valid.
- Mark the job as succeeded or failed, with evidence from the provider.
- Create a new charge only after the old key has a definite failure.

Each action needs a reason and is logged. Large amounts and bulk replays need a second person. A bulk replay also runs at a limited rate, because the original problem may still be there.

**11. Reconciliation:** A daily job compares our records with the provider's settlement file. It is the final check on every guard above.

| Mismatch | Likely cause | Action |
|---|---|---|
| Provider has a charge, and our job is not `SUCCEEDED` | A lost answer | Record the success and close the job |
| Our job is `SUCCEEDED`, and the provider has nothing | A bug or a late file | Wait one more file, then alert |
| Two charges for one job | A key failure | Refund one, and page the team |
| Amounts differ | Currency or fee handling | Send to a person |

A reconciliation run is long, so it saves its position after each block of records. It uses its own worker pool and renews its lease every 20 seconds.

**Trade-offs:**

| Decision | Choice | What I give up | When I would change |
|---|---|---|---|
| Source of truth | Sharded SQL | More operating work than a queue alone | One primary is enough for a first version |
| Queue | Per-message acknowledgment, such as SQS | Strict order | A log such as Kafka fits when other systems must replay events |
| Dispatch | The job row itself records unsent work | The dispatcher must poll | A separate outbox row fits when polling becomes the limit |
| After a timeout | Ask first, then resend with the same key | A few extra seconds and calls | A direct resend is fine if the provider guarantees keys well |
| Intent write before the send | One more commit for each payment | A few milliseconds | Harmless jobs, such as a cache refresh, can skip it |
| Replication | Synchronous across zones | Slower commits | Low-value jobs could accept asynchronous copies |
| Shares between classes | Weighted, with lending | Slower drain for the burst at busy times | Strict priority fits when low classes can wait for days |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| Worker dies before the intent is saved | The lease expires, and the job is claimed again after at most about 65 seconds |
| Worker dies after the send | The job becomes `UNKNOWN`, and the resolver asks for the result |
| Worker pauses and wakes late | Its token is old, so its update changes nothing. A late send carries the same key. |
| A job crashes every worker | `lease_loss_count` reaches 10, and the job goes to `DEAD_LETTER` |
| Queue is down | Jobs stay in the database and are published later |
| Database primary fails | The synchronous replica takes over. Jobs run late, and no accepted job is lost. |
| Provider is down | The breaker opens, jobs wait, and customers who are waiting see "processing" |
| Whole region is lost | A person confirms that the old region has stopped before the new one starts. The last seconds of writes need reconciliation. |

**Metrics:**

- Track the delay from due time to start for each priority class, at the 50th and 99th percentiles.
- Track the number of due jobs and the age of the oldest one in each shard.
- Track recovered leases, retries, rejected tokens and duplicate key hits.
- Track provider latency, error rate and decline rate, split by provider.
- Track the number, age and total money value of `UNKNOWN` and `DEAD_LETTER` jobs.

**Alerts:**

- Page someone when the due backlog grows for 10 minutes, or when the oldest customer payment waits longer than 30 seconds.
- Page someone when unknown outcomes exceed 1 percent of sends, or when any of them is older than one hour.
- Page someone for any double charge that reconciliation finds.
- Open a ticket for very old leases, a rise in dead letters and other reconciliation mismatches.
- Run a test payment job every minute in the provider's test mode. Alert when it does not finish, because a stopped scheduler may report no errors.

The thresholds are starting points, and I would tune them on real traffic.

**Security:** The scheduler stores tokens and never stores card numbers. Payloads are encrypted, logs hide sensitive fields, and only the worker role may call the payment service.

**Follow-ups:**

**How does the design change if the jobs are payments?** The core stays the same, and the rules around the external call become stricter. This table is the short answer.

| Topic | General job | Payment job |
|---|---|---|
| Timeout | Retry it | Mark it `UNKNOWN` and ask first |
| Duplicate run | The handler should be safe to repeat | The provider key is required and saved before the send |
| Lease expiry | Run it again | Depends on whether a send may have happened |
| Missed recurring runs | Often only the latest run | Every billing period, once each |
| Cancel | Best effort | Exact rule, then a refund |
| Failure after all retries | Alert the owner | Human review with evidence and an audit log |
| Final check | Optional | Daily reconciliation with the provider |
| Speed limit | Worker count | Provider rate and merchant fairness |

**What if the worker crashes after the charge and before the save?** The row says `RUNNING`, so the sweeper changes it to `UNKNOWN`. The resolver asks by key and finds the charge. The customer is charged once, and the merchant learns the result about a minute later.

**What if the payment service had no idempotency key?** The design could no longer promise one charge. I would search by a merchant reference before each resend, allow no automatic resend after an unknown result, and send those cases to a person.

**Is this exactly-once?** Execution is at least once. The effect happens once while the payment service honors the key, and reconciliation checks that it did.

**Would you use an existing tool?** A workflow engine such as Temporal can supply timers, retries and saved state. An activity may still run twice, so the provider key, the unknown state and reconciliation remain our work.

**How would you ship it?** Start with one primary, one queue for each class and charges only. Compare every result with the settlement file from the first day. Add recurring schedules next, and add more shards when the load needs them.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate has a clear API, separate schedule and job tables, a due-time index and a claim that one worker wins. Retries use backoff, and the same provider key is sent each time. This level matches the one reported loop.
- **Senior:** The candidate also separates "failed" from "unknown", saves the intent before the send, and explains each crash window. They notice that a declined card needs a new key. The burst is sized against the provider limit.
- **Staff:** The candidate also handles the lifetime of the key, region failover, fairness across merchants and the rules for operators. They treat reconciliation as part of correctness and plan a staged rollout. The more open second design round at senior grades is likely to reward this breadth.

**Common mistakes:**

- Treating a timeout as a failure can charge the customer twice.
- Claiming that a lease or a distributed lock prevents a double charge ignores the paused worker.
- Creating a new key for each technical retry removes the only protection against a repeated send.
- Reusing the old key after a decline returns the same decline again.
- Keeping dead letters only in the queue loses them when the messages expire.
