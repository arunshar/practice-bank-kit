# f080 answer: Quota management system

**Short version:** Services call a small client library. Rate limits go to token buckets in Redis, because that state is cheap to lose. Budgets go to a quota service that reserves an estimate before the work and records the real cost after it. Each account belongs to one partition with one leader, so all checks for an account happen in order. Usage events feed a job that finds and repairs drift.

**Plan for 60 minutes:** Spend 8 minutes on questions, 7 on scale and API, 15 on data model and architecture, 20 on the deep dives, and 10 on failures. Reserve and commit is the center of this answer, so reach it by minute 20.

## **Clarify:**

| Question | Default I would use |
|---|---|
| Which resources do we limit? | Requests, compute credits, stored bytes and running queries. |
| Are the limits hard or soft? | Each limit says so. Budgets are hard by default. |
| Do we know the cost before the work runs? | Only an estimate, so we reserve first and correct later. |
| How exact must we be? | Holds never oversell a hard budget. Rate limits may overshoot by a stated bound. |
| Which levels have limits? | Project and account, with an optional organization budget. |
| What happens if the quota system is down? | Each limit names its own policy. |
| Do invoices depend on these counters? | No. Billing reads usage events. |

**The four kinds of quota:** I would draw this table early, because it shapes the whole design.

| Kind | Example | When capacity returns | Where the state lives |
|---|---|---|---|
| Rate | 1,000 requests per second | Constantly, by refill | Redis token bucket |
| Use per period | 5,000 credits per month | At the next period | Quota ledger |
| Stored amount | 10 TB, or 500 tables | When the customer deletes something | Quota ledger |
| Running at once | 50 queries | When the work ends or its hold expires | Quota ledger |

**Not in scope:** Prices, invoices and network attack protection are separate systems.

## **Scale:**

These inputs are my assumptions. I would confirm them and then load test the per-node figures.

- **Checks:** The peak is 500,000 per second over 2,000 service instances, so each instance makes 250 per second.
- **Rate path:** 475,000 checks per second each need one script call, which covers the project and the account. I plan 50,000 calls per second per Redis primary. That gives 475,000 / 50,000 = 9.5, so 10 primaries. With 20% headroom I use 12, each with a replica.
- **Budget path:** 25,000 reservations per second each need a reserve and a later commit. That is 50,000 operations per second.
- **Partitions:** With 32 partitions, each handles 50,000 / 32 = about 1,560 operations per second. If a leader groups writes for 5 ms, a batch holds about 8 operations. The database then sees 200 x 32 = 6,400 commits per second.
- **Counters:** 100,000 accounts x 20 resources is 2 million counters. One million projects x 5 resources is 5 million more. At 300 bytes each, 7 million counters take 2.1 GB, or about 66 MB per partition. A leader can keep them all in memory.
- **Open holds:** If work lasts 10 seconds on average, 25,000 x 10 = 250,000 holds are open. At 200 bytes each, that is 50 MB in total.
- **Heartbeats:** If every open hold were extended each 15 seconds, that would add 250,000 / 15 = about 16,700 operations per second. The worst case is then about 2,100 per partition, or 10 to 11 per batch, which changes little.
- **Reservation history:** At an average of 10,000 per second, one day adds 864 million rows. At 200 bytes, that is 173 GB per day. I keep two days, which is 346 GB, or about 1 TB with three copies.

**Conclusion:** The data is small. The hard parts are ordered updates for one account and recovery after failures.

## **API:**

**Calls from services:**

```text
CheckRate(account, project, resource, cost = 1)
  -> {allowed, retry_after_ms, limit_id}

Reserve(reservation_id, account, project, resource, amount, ttl_s)
  -> {granted, expires_at, denied_by, limit, used, held}

Extend(reservation_id, account, total_amount, ttl_s)   // new total, a later expiry, or both
  -> {granted, expires_at}

Commit(reservation_id, account, project, resource, actual_amount)
Release(reservation_id, account)               // the work never ran
ReturnStored(event_id, account, project, resource, amount)   // the customer deleted data
```

The caller creates `reservation_id`, and it doubles as the idempotency key. A repeat of a granted call returns the first answer and changes nothing. A denied call holds nothing, so a repeat is simply checked again. A reused id with a different amount is an error. `Extend` sends the new total and not an increase, so a repeated `Extend` cannot add units twice. A service can therefore retry each of these calls safely after a timeout. Every call names the account, because the account decides the partition.

**How each kind uses the calls:**

- **Use per period:** Reserve the estimate, run the work, then commit the real cost.
- **Stored amount:** Reserve, create the object, then commit. A delete calls `ReturnStored`.
- **Running at once:** Reserve one slot, extend it as a heartbeat, then release it at the end. Nothing is committed.

**Calls from customers and operators:**

```text
GET  /v1/accounts/{id}/usage?resource=credits
PUT  /v1/accounts/{id}/limits/{resource}   {limit, mode, alerts, on_outage, version}
GET  /v1/accounts/{id}/denials
```

**Denial to the end customer:** A rate denial returns HTTP 429 with `Retry-After`. A budget denial also names the limit, the usage and the reset time. A storage denial says that waiting will not help, because only a delete or a higher limit frees space.

## **Data model:**

All budget tables live in a transactional database that is partitioned by `account_id`.

**limits**

| Field | Example |
|---|---|
| `account_id`, `scope`, `resource` | 42, `project:A`, `credits` |
| `kind`, `period` | `per_period`, `month` |
| `limit_amount` | 5,000 |
| `mode` | `hard` or `soft` |
| `alerts` | 80%, 100% |
| `on_outage` | `open_with_allowance` or `closed` |
| `version` | 17 |

**counters**

| Field | Example |
|---|---|
| `account_id`, `scope`, `resource`, `period_id` | 42, `account`, `credits`, `2026-12` |
| `used` | 3,100 |
| `held` | 240 |

**reservations**

| Field | Example |
|---|---|
| `account_id`, `reservation_id` | 42, `q-7f3` |
| `scopes`, `resource`, `period_id` | [`project:A`, `account`], `credits`, `2026-12` |
| `amount`, `actual` | 40, 25 |
| `state` | `ACTIVE`, `COMMITTED`, `RELEASED` or `EXPIRED` |
| `expires_at` | a timestamp |

**The rule that matters:** A hard limit admits a request only when `used + held + amount <= limit` holds at every level.

**State changes:**

```text
ACTIVE  -> COMMITTED   held -= amount, used += actual
ACTIVE  -> RELEASED    held -= amount
ACTIVE  -> EXPIRED     held -= amount
EXPIRED -> COMMITTED   used += actual      (late report, flagged)
```

A repeated call in a final state changes nothing. This rule gives a retried commit exactly one effect.

## **Architecture:**

```text
 query service    ingest service    storage service   ... 20 services
 +------------+   +------------+    +------------+
 | quota lib  |   | quota lib  |    | quota lib  |   limits cache,
 +--+------+--+   +--+------+--+    +--+------+--+   deny cache, chunks
    |      |         |      |          |      |
    |      +---------+------+----------+------+----> usage events (durable log)
    |                |                 |                     |
    | rate checks    | reserve, commit |                     |
    v                v                 v                     v
 +-----------+   +--------------------------------+   +--------------+
 | Redis     |   | Quota service                  |   | billing      |
 | 12 shards |   | 32 partitions by account_id    |   | reconciler   |
 | (buckets) |   | one leader each, in-memory     |   | dashboards   |
 +-----------+   | counters, 5 ms write batches   |   +------+-------+
                 +---------------+----------------+          |
                                 |                           | corrections
                                 v                           |
                 +--------------------------------+          |
                 | transactional database         | <--------+
                 | limits, counters, reservations |   (through the leader)
                 +--------------------------------+
                                 ^
                                 |
                 +--------------------------------+
                 | admin API, audit log, alerts   |
                 +--------------------------------+
```

**Path of one query:**

1. The query service calls `CheckRate`. Redis allows or denies it.
2. The service estimates 40 credits and calls `Reserve`. The library routes the call to the leader of that account's partition.
3. The leader checks the project and the account in memory, adds the hold and puts the change in the current batch.
4. The leader replies after the batch commits to the database.
5. The query runs and calls `Extend` every 15 seconds.
6. The query ends and calls `Commit` with 25 credits. The other 15 become free.
7. The service also writes a usage event for billing and for the reconciler.

## **Deep dives:**

### 1. Why one leader per account partition

Two services that spend the same budget must be put in order somewhere. There are three common choices.

| Choice | Good | Bad |
|---|---|---|
| Database transaction per call | It is simple and correct. | A busy account locks one row, so its calls wait for each other. |
| Redis script plus later save | It is fast. | A failover can lose recent holds, so a hard budget can be oversold. |
| One leader with batched commits | It is ordered, durable and quick for a busy account. | We must build leader election and failover. |

I would start with the plain transaction if the peak were near 1,000 reservations per second. At 25,000 per second with busy accounts, I choose the leader.

```text
reserve(r):
    if r.id is known:
        return ERROR if r.amount differs from the first request
        return the stored answer
    scopes = [project, account]
    for s in scopes:
        c = counter(s, r.resource, current_period)
        if hard(s) and c.used + c.held + r.amount > limit(s):
            return DENY(s)
    for s in scopes: counter(s).held += r.amount
    add reservation (ACTIVE, expires_at = now + ttl)
    append both changes to the batch
    reply ALLOW after the batch commits
```

**Order of checks:** The loop checks every level before it changes any. A denied request then leaves no trace at a lower level.

**Fencing:** Each leader holds an epoch number, and every batch commits only if the database still shows that epoch. An old leader that wakes up after a pause cannot write.

**Repeated ids:** The leader remembers the ids of recent reservations. When the batch is written, the primary key on (`account_id`, `reservation_id`) catches older ids, and the batch skips both the insert and the counter change for that id. The leader then takes the new hold out of memory and returns the stored answer. Finished rows are kept for two days, so a caller must not reuse or retry an id after that.

**Unknown commit result:** If the database times out, the leader cannot know whether the batch landed. It steps down, and the next leader reloads the state from the database. Callers retry with the same ids.

### 2. Reserve and commit

Checking first and charging later leaves a gap in which many jobs can start. Charging the full estimate for good would punish customers for bad estimates. A hold solves both problems.

- **Estimate too high:** The commit frees the difference. A large estimate can deny other work for a while, so I track the ratio of actual to reserved cost by job type.
- **Estimate too low:** The job calls `Extend` when it has spent 80% of its hold. If the extension is denied, the limit's policy says whether the job stops or finishes.
- **Actual cost above the hold:** The work already happened, so the commit records the truth, and `used` may pass the limit. The next request is denied.
- **No estimate at all:** I start with a small hold, such as the median for that job type, and extend it.

### 3. Crashes and lost holds

Every hold has a time limit. I use a 60-second limit with an extension every 15 seconds, so a job can miss two heartbeats in a row and keep its hold. The leader keeps open holds in a heap ordered by expiry, and it removes expired ones.

**Late commit:** A slow worker may commit after its hold expired. The cost is real, so the leader records it and marks it as late. The freed room may already be sold. The overshoot is at most the sum of the real costs that these late commits report. I alert when late commits exceed 0.1% of commits.

**Worker that is alive but cut off:** Its slot may be given to another job, so a limit of 50 running queries can briefly become 51. A worker that cannot extend its hold should stop before the hold expires.

### 4. Several levels

One partition holds the account and all its projects, so one leader checks them together. No distributed transaction is needed.

An organization budget covers many accounts on different partitions. I give each account a chunk of that budget and count the chunk as spent at the organization. Suppose the budget is 100,000 credits for 10 accounts. Each account starts with 5,000, and 50,000 stay in the pool. An account asks for more when its chunk is 80% used. The organization can never oversell. The cost is that one account may be denied while another holds unused credits, so idle chunks go back to the pool after an hour.

### 5. Hot accounts

Suppose one account makes 20% of budget calls. That is 10,000 operations per second on one leader. A 5 ms batch then holds 50 operations, and the counter work is simple addition in memory. This is likely fine, and I would prove it with a load test.

If an account outgrows one leader, instances borrow chunks of quota and spend them locally.

- **Chunk size:** I use `remaining / (2 x holders)`, with a fixed maximum. With 200,000 units left and 20 holders, a chunk is at most 5,000.
- **Bound:** Every chunk is a hold, so nothing is oversold. All holders together take at most half of what remains.
- **Error direction:** The mistake is an early denial, because some units sit unused in other instances. Chunks shrink as the limit gets close, and unused units return within 10 seconds.
- **Small limits:** A limit of 50 running queries never uses chunks. Every slot goes through the leader.

Chunks help only when one instance makes many calls for the same account. Routing an account to a few instances raises that number.

### 6. Rate limits

Rate limits use a token bucket in Redis. One Lua script computes the refill from the elapsed time, checks the project and account buckets, and charges both or neither. Keys share a hash tag for the account, so they live on one shard. In any window of T seconds, a bucket with capacity C and refill rate r admits at most `C + r*T` requests.

A failover can lose the last few writes, and then a customer gets some extra requests. That is acceptable here, and it would not be for a budget. The rate call is not retried after a timeout, because it carries no idempotency key.

**Hot account on this path:** The hash tag keeps one account on one shard. An account with 20% of the rate checks sends 95,000 calls per second, which is more than the 50,000 that I plan per primary. For such an account, each instance takes tokens in groups of 10 and spends them locally, which cuts the load to about 9,500 calls per second. The tokens are already charged, so the long-run rate holds. A burst can exceed the bound by the tokens that instances still hold, so unused tokens expire after one second.

### 7. What to cache

| Item | Where | How stale | Effect of a stale value |
|---|---|---|---|
| Rate limit settings | library | up to 30 s | The old rate applies for a short time. |
| Budget limits | leader memory | not stale, because changes go through the leader | none |
| Denials | library | up to 1 s, or until `retry_after` | A customer may wait up to 1 s after capacity returns. |
| Usage for dashboards | read replica | a few seconds | The page is slightly behind, and it shows its time. |

I never cache an "allow" for a hard budget. A chunk is the safe form of that idea, because it was already charged.

### 8. Period resets

There is no reset job. The period is part of the counter key, so `2026-12` and `2027-01` are different rows. The first request of a new month creates the new row with zero use. Work that crosses midnight is charged to the period stored in its reservation.

Many blocked jobs may restart at the reset. The denial tells clients to add random delay, and the rate limits absorb the rest.

### 9. Limit changes

A change goes through the leader with a version number, so it takes effect in order with reservations. If the new limit is below the current usage, running work continues and new work is denied. Stored data is never deleted. The admin API warns the operator and shows how many accounts would be denied. Large cuts first run in a mode that only logs the denials it would have made.

### 10. Drift repair

Counters drift because of bugs, manual fixes and lost calls. For stored amounts, the storage service knows the truth. Comparing two totals taken at different times gives false alarms, so both sides must refer to the same point.

1. The storage service reports its total as of position S in its change log.
2. The reconciler adds up the ledger entries that belong to changes up to S. Commits and `ReturnStored` calls carry that position.
3. The difference is the drift. The leader applies it as a correction with its own id and an audit record.

Small differences are fixed automatically. A difference above 1% of the limit goes to a person first. For credits, the reconciler compares commits with usage events for the same reservation ids.

## **Trade-offs:**

- **Two paths or one:** Separate rate and budget paths mean two systems to run. A single durable path would need to handle about 10 times more operations for state that nobody needs to keep.
- **Hold first or count later:** Counting later adds no latency, but many jobs can pass the limit before the counter catches up. I use it for soft limits.
- **Leader or plain transactions:** The leader handles busy accounts, but failover takes several seconds. Smaller systems should use plain transactions.
- **Batch delay:** Waiting 5 ms adds latency and makes batches larger. It is small next to queries that run for seconds.
- **Library or proxy:** The library saves a network hop and holds chunks. The cost is that every service must upgrade it. I keep the rules on the server side, so the library stays small.
- **Short or long holds:** Short holds free capacity quickly after a crash. They also make late commits more common.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| A leader dies | Its accounts cannot reserve for about 10 to 15 seconds. | A new leader takes a higher epoch and loads about 66 MB of counters plus open holds. The outage policy covers the gap. |
| The budget database is down | No partition can commit. | Each limit follows `on_outage`. |
| Redis is down | Rate checks time out after 10 ms. | The library uses a local bucket with a share of the limit. |
| A service sends a call twice | The second call has the same id. | The stored answer is returned. |
| A worker disappears | Its hold stays until it expires. | Capacity returns within 60 seconds. |
| A bad limit ships | Good customers are denied. | The denial alert fires, and the operator restores the old version. |
| Usage events are delayed | Dashboards and repair fall behind. | Admission still works, because it does not read the events. |

**Outage policy:**

- **Compute credits:** Work continues with an emergency allowance per instance. The allowance is per account and per outage. With 100 instances and 10 credits each, the overshoot for one account is at most 1,000 credits. The library writes these charges to the durable log and replays them with their ids.
- **New stored objects:** The request is refused, because undoing it later means deleting customer data.
- **Running queries:** Each instance uses a local limit.

**Metrics:** I track these for each resource.

- Reserve latency at p50 and p99, and the size of each batch.
- Denials by limit, level and version.
- Expired holds and late commits.
- The ratio of held units to used units, which shows bad estimates or leaked holds.
- Outage-mode grants and emergency units spent.
- Drift found by the reconciler.

**Alerts:** I page when p99 reserve latency passes 25 ms for 5 minutes, when outage mode is active, or when denials jump after a limit change. Customers get their own notices at 80% and 100% of a budget. The leader sends each notice once per period, because it stores the highest level already sent.

**Tests:**

- A race test sends 1,000 parallel reservations of 1 unit against a limit of 100 and expects 100 grants.
- A property test applies random sequences of calls, repeats and expiries. It checks that `held` equals the sum of active holds.
- A failure test kills the leader between the commit and the reply, and then retries the call.

## **Follow-ups:**

These answer the practice probes in question.md. No follow-up was reported.

1. **Kinds of quota:** They differ in how capacity returns. Rates refill, periods reset, storage frees on delete, and running work frees at the end.
2. **Last units:** One leader orders all requests for the account, so the second service sees the first hold.
3. **Unknown cost:** Hold an estimate, extend it as needed, and commit the real cost.
4. **Crashed worker:** The hold expires after 60 seconds without a heartbeat.
5. **Several levels:** The project and account share a partition. The leader checks all levels first and then changes all of them.
6. **Large account:** Batching handles the first growth. After that, instances borrow chunks that are already charged.
7. **Caching:** Cache settings and short denials. Never cache an allow for a hard budget.
8. **Reset:** A new period is a new key, so nothing has to be cleared.
9. **Lower limit:** Existing work and data stay, and new requests are denied until usage falls.
10. **Outage:** Follow the policy of the limit. Allow compute with a stated bound, and refuse new stored objects.
11. **Drift:** Compare both sides at the same log position, then apply an audited correction.
12. **Regions:** The home region of the account owns its budget. An organization budget gives chunks to each region. Rate limits are split by region.
13. **Billing:** No. Quota counters contain estimates and corrections. Invoices need complete usage events with their own checks.

**One more probe, fairness inside an account:** One project can use the whole account budget. Project limits stop this. Their sum may be larger than the account limit, which lets projects share unused room.

## **What a strong answer shows at each level:**

The report has no level tag, so these levels are my coaching view.

- **Mid-level:** The candidate separates rate limits from budgets, sees the race between two services, and fixes it with an atomic check. The candidate stores limits and usage in clear tables.
- **Senior:** The candidate brings up reserve and commit without a hint. The candidate handles expiry, idempotent retries, several levels and a busy account, and gives each limit an outage policy.
- **Staff:** The candidate states a bound for every place where the limit can be passed. The candidate explains fencing, drift repair at a common log position and safe limit changes. The candidate also says when the simple database version is enough.

**Common mistakes:**

- The candidate designs only a request rate limiter and never covers storage or monthly use.
- The candidate checks usage first and adds to it later in a separate step.
- The candidate forgets that a crashed worker still holds capacity.
- The candidate runs a job at midnight to set millions of counters to zero.
- The candidate drops a late commit, although the resource was really used.
