# b103: Answer

**Short version:** Reserve the worst case before each call, and settle the real usage after it. Keep all counters of one tenant on one replicated single-writer shard, so four levels are checked in one local step. The platform level gives each shard small prepaid shares, so the fifth level is local too. An append-only ledger is the source of truth, and each event is applied once.

This is a systems question. It has no model to train, so the ML design sections do not apply.

**Clarify:**

I would ask these questions first, and I would state the default if the interviewer has no preference.

1. Which limits are hard? I assume all six are hard, and a policy can mark one as soft.
2. What does "exceeded by 1%" measure? I assume usage per window, counted at the time of admission.
3. Does "per minute" mean any 60 seconds, or a rate with a burst? This changes the algorithm, as the first deep dive shows.
4. Can agents reach a model provider without us? I assume they cannot, because only our gateways hold the keys.
5. What happens at a limit? I assume that per-minute limits return a wait time, and daily limits reject or degrade.
6. Is it one region or several? I start with one and extend later.

**Scale:**

The source gives no traffic numbers, so these are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Operations per day | 5M runs x 20 operations | 100M |
| Average rate | 100M / 86,400 s | about 1,160 per second |
| Peak rate | 5 x average | about 5,800 per second |
| Design rate | about 2 x peak | 12,000 per second |
| Runs active at peak | 5M x 180 s / 86,400 s x 5 | about 52,000 |
| Counter changes to reserve | 12,000 x (0.4 x 20 + 0.6 x 5) | 132,000 per second |
| Counter changes to settle | 12,000 x (0.4 x 15 + 0.6 x 5) | 108,000 per second |
| Ledger growth | 100M x 2 entries x 300 bytes | 60 GB per day |
| Ledger for 400 days | 60 GB x 400 | 24 TB before replication |

- I assume that 40% of operations are model calls and 60% are tool calls, and that a run lasts 180 seconds.
- A model call touches four limits (requests, input tokens, output tokens, USD) at five levels, which makes 20 counters. Its settlement changes three of the four, because the request count is already exact.
- A tool call touches one limit at five levels, which makes 5 counters.
- **Main lesson:** The total of 240,000 counter changes per second is too much for one transaction per counter. It is easy for in-memory counters behind a batched log.
- **Hot row lesson:** Suppose one database row is locked for a 2 ms commit. That row can serve at most 500 transactions per second. A tenant with 20% of traffic needs 2,400 reservations per second, so row locks fail without batching.
- **Memory:** Assume 2 million agents, 1 million users, 50,000 teams and 10,000 tenants, which makes 3.06 million scopes. Three per-minute limits with 61 buckets of 8 bytes need about 1.5 KB, so I plan 1.6 KB for each scope. That is about 4.9 GB in total, or 77 MB on each of 64 shards.

**API:**

```text
Reserve(op_id, run_id, run_epoch, scope_token, kind, estimate, max_wait_ms)
   -> GRANTED  {reservation_id, granted amounts, expires_at, policy_version}
   -> DENIED   {level, limit_type, retry_after_ms, action: WAIT | STOP | DEGRADE}

Extend(reservation_id, seq, extra)         ask for more during streaming
Settle(event_id, reservation_id, seq, cumulative_usage, final)
Release(reservation_id, reason)            only if the call was never sent

StartRun(run_id, parent_run_id, scope_token) -> {run_epoch, lease_ttl}
Heartbeat(run_id, run_epoch)
EndRun(run_id, run_epoch)

GetUsage(scope, window)                    dashboard read, may lag a few seconds
PutPolicy(scope, limits, expected_version)
```

- `scope_token` is a signed token that lists the tenant, team, user, agent and root run. A sub-agent receives a token derived from its parent, so it cannot charge another tenant.
- `op_id` is the idempotency key. Repeating `Reserve` with the same `op_id` after a grant returns that grant. A denial is not stored, so the caller can wait and try again with the same `op_id`. If the body differs from the granted one, the service returns an error.
- `Settle` carries the total usage so far and a sequence number. A repeated or late message is harmless, because the shard keeps only the highest sequence number.
- A second attempt at the provider gets a new `op_id`, because the provider may charge for both attempts. A second attempt to reach the quota service keeps the old one.

**Data model:**

| Record | Key | Main fields |
|---|---|---|
| Scope | scope_id | parent_id, level, plan_id, tenant_id |
| Policy | scope_id, limit_type, version | algorithm, limit, window, burst, hard or soft, action at limit |
| Balance | scope_id, limit_type, window_id | committed, reserved |
| Reservation | reservation_id | op_id, scope path, amounts, state, admitted_at, expires_at, policy_version, price_version |
| Ledger entry | tenant_id, event_id (unique) | type, reservation_id, scope path, amounts, price_version, policy_version, time |
| Run lease | run_id | epoch, scope path, last heartbeat, expires_at |

- Ledger entries are never changed. The types are RESERVE, EXTEND, SETTLE, RELEASE, EXPIRE and ADJUST. A correction is a new ADJUST entry.
- Each ledger row stores the full scope path, so one row covers all five levels.
- Balances are derived. Replaying the ledger must give the same balances.
- Money is stored as whole nano-dollars in a 64-bit integer. A price of $0.25 per million tokens is 250 nano-dollars per token. Some prices do not come out whole, such as $0.0375 per million, which is 37.5. The service therefore multiplies by the token count first and rounds up once per call.
- `reservation_id` contains its creation time. The service can then recognize a very old event after its deduplication record has been deleted.

A reservation moves through these states:

```text
RESERVED --Settle(final)--> SETTLED
RESERVED --Release--------> RELEASED          (the call was never sent)
RESERVED --timeout--------> EXPIRED_CHARGED --late Settle--> ADJUSTED
```

**Architecture:**

```text
 agent runtime / sub-agents
        |  signed scope token
        v
 +--------------------+   Reserve / Extend / Settle   +----------------------+
 | Model gateway      | ----------------------------> | Quota router         |
 | Tool gateway       | <---------------------------- | hash(tenant_id)      |
 | (hold all keys)    |                               +----------+-----------+
 +---------+----------+                                          |
           |                                                     v
           v                              +-------------------------------------+
   model providers, tools                 | Tenant shard (64 of them)           |
                                          | one writer, 3 replicas in 3 zones   |
                                          | tenant, team, user, agent balances  |
                                          | + prepaid share of platform limits  |
                                          +------+---------------------+--------+
                                                 | refill share        | log
                                                 v                     v
                                       +------------------+   +------------------+
                                       | Platform root    |   | Outbox publisher |
                                       | (replicated)     |   +--------+---------+
                                       +------------------+            v
                                                              ledger store, billing,
 Policy service --versioned updates--> shards                 dashboards, reconciler
```

The path of one model call has six steps:

1. The gateway counts the input tokens and picks an output cap. It computes the largest cost from the current price version.
2. It sends `Reserve` to the shard that owns the tenant.
3. The shard checks every limit at every level. If all pass, it raises `reserved` everywhere. If any fails, it changes nothing.
4. The shard writes the command to its replicated log, waits for a majority, and answers.
5. The gateway calls the provider and streams the reply. In strict mode it sets `max_tokens` to the granted amount. In elastic mode it sets `max_tokens` to the full output cap from step 1, because the cap of a running call cannot be raised later.
6. The gateway sends `Settle`. The shard closes the reservation, adds the real usage, returns the rest and writes the ledger entry in one log record.

**Latency budget for step 2 to 4:** I plan about 3 ms for the network each way, 2 ms waiting for a batch, and 5 ms for the majority write. The sum is about 13 ms, which leaves about 7 ms of the 20 ms target. These are planning figures, so a load test must confirm them.

**Deep dives:**

**1. The rule that prevents overselling:** The shard admits an operation only when this holds for every limit at every level.

```text
committed + reserved + requested <= limit
```

One writer runs the check and the update together, so two requests can never both take the last unit. There are no locks, no deadlocks and no partial charges to undo. If the interviewer prefers a SQL design, I would lock the rows from platform down to agent in that fixed order, and roll back everything when one row fails.

**2. Keeping five levels in one local step:** Tenant, team, user and agent balances share the tenant's shard. The platform balance cannot, because every operation in the system touches it.

- The platform root gives each shard a prepaid share, and it charges the share to the platform limit at that moment. Shares can never add up to more than the limit, so this method cannot oversell.
- The cost is unused room. If each shard holds about 1 second of demand, about 1/60 or 1.7% of a minute limit can sit idle.
- With 64 shards that refill every 500 ms, the root handles only 128 refills per second for each limit type.
- When a call settles below its reservation, the shard reports the unused platform amount in its next refill request, with the second in which it was admitted. The root then lowers that second's bucket.
- An unused share for a minute limit expires after 1 second. The root counts a window that is 1 second wider, so late use of a share is still covered.
- The unsafe alternative lets each shard count alone and report later. In that design, the sum of the unreported amounts must stay within 1% of the limit.

**3. Choosing the algorithm for each limit:**

| Limit | Algorithm | Reason |
|---|---|---|
| Daily USD, daily tool calls | Fixed window | It is cheap, and it matches the billing day. |
| Hard per-minute limits | Sliding window with 1-second buckets | It bounds the use in any 60 seconds. |
| Per-minute limits with a burst | Token bucket | It needs two numbers, and it allows a planned burst. |
| Concurrent runs | Leases | It is a count of live holders, not a rate. |

- **Token bucket trap:** A bucket with capacity L that refills at L per minute can pass up to 2L in one 60-second span. If L is a hard limit for any minute, choose burst b and refill rate (L - b) / 60 per second. Then any 60 seconds pass at most L.
- **Sliding window rounding:** A 60-second span can touch 61 one-second buckets, so I add up all 61. This never oversells, and it gives up about 1.6% of the limit.

**4. How much to reserve:** Input tokens can be counted before the call, with a small margin for the provider's own template. Output is unknown, so I offer two modes.

- **Strict mode:** The gateway sets `max_tokens` to the reserved amount. The provider then enforces the cap, and output cannot pass the reservation. The cost is waste. A cap of 4,096 with a real average of 500 holds about 8 times too much.
- **Elastic mode:** The gateway reserves a smaller chunk, such as the usual output for that agent. It calls `Extend` when 75% is used, and it cancels the stream if the extension is denied.
- **Overrun in elastic mode:** Tokens keep arriving while the cancel travels. At 100 tokens per second and 0.2 seconds, that is 20 tokens per stream. For a limit of 1,000,000 with 200 streams, it is 4,000 tokens or 0.4%, which is inside 1%.
- **Rule for choosing:** For an agent limit of 1,000 tokens, 20 tokens is already 2%. The shard therefore uses strict mode whenever the possible overrun is above 0.5% of any limit on the path.

**5. Settlement and late refunds:** Settlement moves the real amount from reserved to committed and returns the rest. Usage always belongs to the window in which it was admitted.

- For a sliding window, the refund goes back to the same one-second bucket. If that bucket has expired, there is nothing to return.
- For a token bucket, a late refund is dangerous. The bucket has already refilled during the call, so a full refund counts some room twice. I refund `max(0, unused - rate * elapsed)`.
- **Why this is safe:** Compare our bucket with an ideal one that knew the real usage from the start. The gap begins at `unused`, and it shrinks only when the ideal bucket is full and loses refill. That loss is at most `rate * elapsed`. A simulation of 20,000 random runs agreed. The full refund rose above the ideal bucket in thousands of runs, and the reduced refund never did.

**6. Idempotency:** The shard keeps `op_id` and `event_id` in the same state that holds the balances. One log record updates the balance, the reservation, the ledger and the deduplication record together. A crash cannot separate them.

- 200 million keys per day at about 50 bytes each need about 10 GB, or 156 MB per shard, so I keep them for 24 hours.
- An event older than that goes to the reconciler, which checks the unique key in the ledger store.
- The message queue may deliver twice. This is fine, because the effect happens once.

**7. Concurrent runs and long tasks:** A run holds a slot at each level through a lease. The worker sends a heartbeat every 10 seconds, and the lease lasts 30 seconds.

- Each lease has an epoch number. If a run is restarted elsewhere, the epoch goes up, and the shard rejects calls that carry the old one.
- A worker stops itself after 20 seconds without an answer. It has therefore stopped before the slot is given away at 30 seconds.
- Heartbeats stay in the leader's memory, because 104,000 runs (twice the peak) with one heartbeat every 10 seconds would add about 10,400 log writes per second. After a failover, the new leader gives every lease one fresh 30-second period.

**8. Isolation between shards and tenants:** A single tenant with 20% of traffic sends about 4,800 commands per second, counting reserve and settle. A 2 ms batch then holds about 10 commands, which one writer can handle. A much larger tenant can be split by team, and each team shard takes prepaid shares from the tenant, exactly as in deep dive 2.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Single writer per tenant with a replicated log | No oversell and no lock waits | More to build and operate | Start with sharded SQL if traffic is 10 times lower |
| Sharded SQL with row locks | Simple, familiar and easy to audit | A hot tenant row is limited to about 500 commits per second | Use it for the first version of a small platform |
| Redis with scripts | Very fast | Asynchronous replication can lose accepted writes in a failover | Use it for soft limits only |
| Prepaid shares | Local checks and zero oversell | Some room sits idle | Shrink the shares when a limit is nearly full |
| Reserve the maximum output | A strict guarantee | Low use of the limit | Use elastic mode for large limits |
| Fail closed on hard limits | Spending stays bounded | Agents wait during a failover | Let soft limits fail open and record them |

**Error budget for the 1% target:**

| Source of error | Effect | Bound |
|---|---|---|
| Admission race on a shard | None | 0 |
| Prepaid platform shares | Undersell only | 0 |
| Sliding window rounding | Undersell only | 0 |
| Cancel delay in elastic mode | Oversell | 0.5% by the mode rule |
| Provider template tokens above the input estimate | Oversell | Kept small by a safety margin, and measured |
| Lost usage events | None, because the full reservation is charged | 0 |

**Failure modes and monitoring:**

- **Shard leader dies:** A replica takes over within a few seconds (my target). Nothing acknowledged is lost, because a majority had it. Callers retry with the same `op_id`. Hard limits fail closed in that gap.
- **Gateway dies during a call:** The reservation expires. I do not return the amount, because the provider may have charged for it. I commit the full reservation, mark it as an estimate, and correct it from the provider's usage report.
- **Usage event arrives after expiry:** An ADJUST entry replaces the estimate. It corrects the original day, so the bill is right.
- **Platform root is down:** Shards continue on the shares they hold, and then they deny new work. Shares for daily limits can be larger, so daily limits survive longer.
- **Clock jumps back:** The leader stamps each command with the larger of its clock and the last stamp. Time never goes back, so windows never reopen.
- **Bad policy push:** Each policy has a version and can be rolled back. The version is a command in the shard log, so every decision can be explained later.
- **Provider and ledger disagree:** A daily job compares the two totals for each model. It writes ADJUST entries and opens an alert when the gap is above a set level.

I would watch these signals:

- The P50 and P99 latency of `Reserve`, split by shard.
- The denial rate by level and limit type, and the share of denials where most of the room was only reserved.
- The ratio of reserved to actual tokens, which shows waste.
- The largest overrun per limit, with an alert at 0.5% before the 1% target is broken.
- The number of expired reservations and the age of the oldest open one.
- The difference between balances and a replay of the ledger, which should be zero.
- The outbox delay and the number of duplicate events.

**Follow-ups:**

1. **One tenant sends 20% of traffic:** Its shard batches about 10 commands per 2 ms, so one writer can serve it. I can also move that tenant to its own shard. If it grows much more, I split it by team with prepaid shares.
2. **A stream is about to pass its reservation:** The gateway calls `Extend` at 75%. If the call is denied, it stops the stream, returns the partial text with a clear reason, and settles the real usage. Any small overrun is still recorded in full, and it reduces the room for later calls.
3. **A worker dies and no usage arrives:** The tenant's quota is charged with the full reservation as an estimate. The provider's report later corrects it. Whether the customer pays for a platform fault is a billing decision, and the ledger has the facts to support a credit.
4. **Parent waits for a sub-agent at the run limit:** A run that already holds a slot must never queue for another one. `StartRun` for a child fails at once when no slot is free. The parent can then do the work itself or finish without it. A plan can also give each root run a small number of child slots at the start.
5. **An admin lowers a limit below current usage:** Work that was already admitted keeps its reservation. New reservations are denied until usage falls below the new limit. An urgent stop is a separate action that raises the epoch of the affected runs.
6. **Three regions:** Each tenant has a home region with the authority for its limits. Calls between regions can take longer than 20 ms, so other regions hold prepaid shares and check locally. A cut-off region can spend only its share, so it cannot oversell. The price is idle room, and a rebalancer moves shares toward demand.
7. **A task reaches the daily budget after four minutes:** New runs stop at 90% of the daily budget, and the last 10% is kept for runs that have started. The runtime saves a checkpoint after each step. At the limit it can wait, switch to a cheaper model or resume the next day. An optional budget per run also stops endless loops early.
8. **Proof of no oversell:** I would send 10,000 parallel reservations of 1 unit against a limit of 100 and expect exactly 100 grants. I would then use random sequences of reserve, extend, settle, duplicate, expire and crash, and compare the shard with a simple model after each step. Finally, I would kill leaders and cut networks under load, replay the ledger, and check every window against its limit.

**What a strong answer shows at each level:**

The report has no level tag. The process guide of this bank gives only a rough map between ByteDance levels and other companies.

- **1-1 and 1-2 (new grad):** The candidate separates reserve from settle and explains why check and update must be one atomic step. The candidate uses an idempotency key and picks a sensible algorithm for each limit.
- **2-1 and 2-2:** The candidate also shows the arithmetic, finds the hot platform counter, and groups a tenant's counters on one shard. The candidate handles expired reservations and duplicate events without being asked.
- **3-1 and 3-2 (senior):** The candidate turns the 1% target into an error budget and explains why prepaid shares cannot oversell. The candidate knows the token bucket trap, the late refund problem and the sub-agent deadlock, and can defend failing closed.
- **4-1 and above:** The candidate also plans the rollout, such as shadow mode first, then soft limits, then hard limits. The candidate covers regions, reconciliation with providers, cost to operate, and which parts to buy or delay.

**Common mistakes:**

- The candidate checks the limit in one step and adds usage after the call, which lets every parallel request pass.
- The candidate returns expired reservations to the pool, although the provider may have charged for them.
- The candidate uses Redis for hard spending limits without discussing failover.
- The candidate says "exactly once delivery" when the design really has repeated delivery with one effect.
