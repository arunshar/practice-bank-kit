# g079 answer: AI agent billing-token rate limiter

This is a 45-minute design answer. The time plan is about 5 minutes to clarify, 5 for scale, 10 for API, data model and architecture, 15 for deep dives, and 10 for failures and follow-ups.

## Clarify

**Clarify:** I would confirm these requirements and non-goals out loud before drawing anything.

Functional requirements:

- The limiter decides allow, reject or delay for each model call, based on billable LLM tokens.
- Rules exist per tenant, per user or API key, per agent and per model. Each rule has `capacity`, `refillRate` and an optional daily quota.
- Every matching rule must pass. A request debits all matching buckets together or none of them.
- The limiter reserves the worst-case cost before the call and settles the actual cost afterward.
- Admins can change rules at runtime, and every decision is auditable.

Non-functional requirements:

- The decision adds under 5 ms at p99 to a call that takes seconds.
- The system handles 100,000 calls per second at peak and stays available when one component fails.
- The daily quota is never oversold by more than a small, known bound.

Non-goals:

- I am not building the invoicing system. I emit settled usage events that billing consumes.
- I am not counting tokens mid-stream. That is the streaming variant in g078.
- I am not limiting the model provider's own capacity, though the per-model rule can protect it.

## Scale

**Scale:** These are the back-of-envelope numbers, with the arithmetic shown.

- Peak calls: 100,000 per second. Each call needs one reserve and one settle, so the hot store sees 100,000 x 2 = 200,000 atomic operations per second.
- Keys per operation: up to 4 bucket keys plus up to 4 daily-quota counters, so 8 keys per script.
- Token volume: assume an average of 2,000 input and 500 output tokens. That is 2,500 x 100,000 = 250 million tokens per second, or about 21.6 trillion tokens per day at peak rate (250 million x 86,400).
- In-flight reservations: calls per second times average latency. With 10 seconds average, that is 100,000 x 10 = 1 million open reservations. At about 200 bytes each, that is 200 MB of reservation state.
- Bucket state: 50,000 tenants + 5 million keys + 200,000 agents + (50,000 tenants x 5 models) = about 5.5 million buckets. At about 100 bytes each, that is about 550 MB, which fits easily in a Redis Cluster.
- Redis throughput: a Lua script touching 8 keys runs at roughly 30,000 to 50,000 per second per shard. So 200,000 / 40,000 = 5 shards minimum, and I would run 16 to 32 primaries for headroom and hot tenants, each with a replica.
- Usage events: 2 events per call x 100,000 = 200,000 events per second. At about 300 bytes each, that is 60 MB per second into the message queue, or about 5 TB per day of raw events before compaction.
- Ledger writes: settled records only, 100,000 per second, batched into the database at about 1,000 rows per batch, so about 100 batch writes per second.

## API

**API:** The limiter exposes three calls to the gateway and an admin API for rules.

```
POST /v1/reserve
  { request_id, tenant_id, key_id, agent_id, model,
    est_input_tokens, max_output_tokens, priority_class }
  -> 200 { reservation_id, reserved_tokens, expires_at }
  -> 429 { failed_dimension, retry_after_ms }

POST /v1/settle
  { reservation_id, actual_input_tokens, actual_output_tokens, status }
  -> 200 { refunded_tokens, extra_charged_tokens }   (idempotent on reservation_id)

POST /v1/release
  { reservation_id, reason }       (call failed before any tokens were used)

Admin:
PUT  /v1/rules/{rule_id}   { dimension, selector, capacity, refill_rate,
                             daily_quota, priority, mode: enforce|shadow }
GET  /v1/usage?tenant_id=...&from=...&to=...
```

The `request_id` makes reserve idempotent, so a gateway retry does not double-reserve. The `reservation_id` makes settle idempotent, so duplicate callbacks are safe.

## Data model

**Data model:** Hot state lives in Redis, and durable state lives in a relational database.

Redis (hash tag on tenant so all of a tenant's keys share one cluster slot):

```
bucket:{T}:tenant            HASH  tokens, last_refill_ms
bucket:{T}:key:K             HASH  tokens, last_refill_ms
bucket:{T}:agent:A           HASH  tokens, last_refill_ms
bucket:{T}:model:M           HASH  tokens, last_refill_ms
quota:{T}:agent:A:20261211   STRING used tokens (TTL 48 h)
resv:{T}:R                   HASH  amounts per bucket, state, created_ms, expires_ms
resv_exp:{T}                 ZSET  reservation_id scored by expires_ms
```

Database (Spanner or Postgres, sharded by tenant):

```
rules(rule_id, tenant_id, dimension, selector, capacity, refill_rate,
      daily_quota, priority, mode, version, updated_by, updated_at)
reservations(reservation_id PK, request_id UNIQUE, tenant_id, key_id, agent_id,
             model, reserved, actual, state, created_at, settled_at)
usage_daily(tenant_id, dimension, selector, day, tokens)   -- rollup for quotas and billing
audit_log(event_id, actor, action, before, after, at)
```

Reservation `state` moves from RESERVED to SETTLED, RELEASED or EXPIRED. Only one transition out of RESERVED is allowed, and that rule is what makes duplicate handling correct.

## Architecture

**Architecture:** The request path runs through the gateway, a limiter sidecar, Redis and the model fleet, with an async path to the database.

```
 Agent ──> API Gateway ──> Limiter client (in gateway process)
                              │  rule cache (local, pushed by config service)
                              │
                              ├──(1) reserve: one Lua script ──> Redis Cluster
                              │       (all buckets + quotas for tenant T, one slot)
                              │
                              ├──(2) allowed? forward ──> Model serving fleet
                              │                              │
                              │<──(3) completion + usage ────┘
                              │
                              └──(4) settle: one Lua script ──> Redis
                                      │
                                      └──> Message queue (usage events)
                                               │
                         ┌─────────────────────┼──────────────────┐
                         v                     v                  v
                  Ledger writer          Reaper / reconciler   Metrics + alerts
                  (DB: reservations,     (expired reservations,  (dashboards,
                   usage_daily, audit)    drift vs billing)       anomaly alerts)

 Config service ──> DB rules table ──> push to every limiter client (watch stream)
```

The request path has five steps.

1. The gateway resolves the matching rules from its local rule cache. Lookup is a hash map keyed by tenant, key, agent and model, so it costs microseconds.
2. The client runs one Lua script on the tenant's Redis shard. The script refills each bucket lazily, checks all buckets and daily quotas, and either debits all of them and writes the reservation record or debits nothing.
3. On allow, the gateway forwards the call to the model fleet. On reject, it returns 429 with the failing dimension and a retry-after time. For a bucket, that time is the deficit divided by the refill rate. For a daily quota, it is the time to the next quota reset.
4. When the call finishes, the gateway runs the settle script. The script refunds reserved minus actual to every bucket, adjusts the daily counters, and marks the reservation SETTLED.
5. The gateway publishes reserve and settle events to the queue. The ledger writer persists them to the database for billing, audit and reconciliation.

## Deep dives

**Deep dives:** The three hardest parts are atomic multi-bucket reservation, correctness across instances and failures, and hot tenants at high throughput.

### Deep dive 1: Atomic reserve and settle across four dimensions

The options are:

- Check each bucket with a separate call, then debit each one. This races, because two instances can both see enough tokens and both debit.
- Use a distributed lock per tenant. This is correct but adds a round trip and serializes the tenant badly.
- Use one Lua script per request that touches every key for that tenant. Redis runs scripts atomically on a shard, so check and debit happen as one step.

I choose the Lua script. The hash tag `{T}` puts all of a tenant's buckets, quotas and reservations on one slot, so a single script can touch them all. The reserve script works like this:

```
for each bucket key:
    tokens = min(capacity, tokens + (now - last_refill) * refill_rate)
    if tokens < cost: return REJECT(dimension, deficit)
for each quota key:
    if used + cost > daily_quota: return REJECT(dimension, retry_after = time to the next quota reset)
for each bucket key: tokens = tokens - cost, last_refill = now
for each quota key:  used = used + cost
write resv:{T}:R with per-key amounts, add R to resv_exp:{T} with expiry
return ALLOW
```

The script uses Redis server time (`TIME`) so clock skew between gateways does not matter. Settle refunds `reserved - actual` to every bucket, capped at capacity, and moves the reservation to SETTLED only if it is still RESERVED.

Burst support falls out of the bucket. A full bucket holds `capacity` tokens, so a client can spend that much at once and then is held to `refillRate` on average. Token-based charging falls out of the variable cost. A short request debits 300 and a long one debits 30,000.

The per-model dimension is a special case. If it must be a global limit across all tenants (to protect provider capacity), it cannot share the tenant slot. I would make it a separate, coarser limiter that hands out capacity leases to shards, described in deep dive 3.

### Deep dive 2: No overselling, even through failures

Reservation is the main defense against overselling. Each request debits its worst case before it runs, so concurrent requests can never jointly exceed the bucket or the daily quota. The worst case is input estimate plus max output tokens, and providers enforce max output, so actual output cannot exceed it.

Input estimates can be wrong. If actual input exceeds the estimate, settle charges the extra, which can push a bucket negative. A negative balance is allowed and simply delays the next request until refill catches up. That keeps total spend correct over time. Each in-flight request can overshoot by at most its own input-estimate error, so the worst case is the sum of those errors across all in-flight requests. To keep that sum near zero, the gateway counts input tokens with the model's tokenizer before it reserves, so the estimate is almost exact.

Failures need explicit handling.

- **Duplicate callbacks:** Settle is a compare-and-set on reservation state. The second callback sees SETTLED and returns the original result without touching buckets. The ledger table also has a unique key on `reservation_id`.
- **Gateway retry of reserve:** The script first checks a `req:{T}:request_id` key. If it exists, it returns the existing reservation.
- **Model-call timeout:** The gateway does not know whether the provider produced tokens. I keep the reservation in the RESERVED state, mark it with a timeout_pending flag, and ask the provider's usage record (or wait for a late callback) before settling. If nothing arrives by the reservation expiry, the reaper settles at the full reserved amount. This is conservative for the limiter and is flagged for billing to reconcile against the provider's usage report.
- **Reservations that never settle:** Every reservation has an `expires_ms` of max model timeout plus a margin, for example 120 seconds. Each shard keeps a set of tenants that have open reservations. A reaper walks that set every few seconds and runs `ZRANGEBYSCORE resv_exp:{T} 0 now` for each tenant. It settles expired entries at the reserved amount by default, or refunds them if the gateway reported an error before forwarding. The same compare-and-set prevents a late real callback from double-settling. The late callback still updates the ledger with the true actual amount for billing.

### Deep dive 3: Throughput, latency and hot tenants

At 200,000 scripts per second, an evenly spread load is easy. The hard case is a single tenant at 20,000 calls per second, because all its keys share one slot and one shard.

The options are:

- Shard one tenant's bucket into N sub-buckets, each with capacity/N and refillRate/N. Requests pick a sub-bucket by hashing the request id. This spreads load but strands tokens in idle sub-buckets.
- Lease capacity to gateways. Each gateway instance takes a lease of, for example, 2 seconds of refill from Redis and decides locally from it. Redis traffic drops by the lease factor, and unused leased tokens return when the lease ends.
- Put the hot tenant on a dedicated shard.

I choose leasing for the top tenants and the plain script for everyone else. A tenant becomes "hot" when its call rate passes a threshold, and the config service flips it to lease mode. Leasing gives up some precision, because tokens leased to one gateway are briefly unavailable to others. The bound on overshoot stays at zero because leased tokens are already debited from the central bucket.

Other latency moves are simple. The client pipelines the reserve call over a persistent connection, keeps rule lookup local, and reads no database on the hot path. Settle is off the request's critical path, because the user already has the response. The global per-model limit uses the same leasing pattern, with a central budget handing leases to each tenant shard.

## Trade-offs

**Trade-offs:** These are the choices I would name for the interviewer.

- **Reserve max output versus reserve an estimate:** Reserving max output never oversells, but it can block requests that would fit. When many callers set a huge max, I would reserve a learned estimate (p95 of output for that agent and model) and accept a bounded negative balance at settle. I start with max output, because it is simpler and correct.
- **Fail open versus fail closed when Redis is down:** Failing open keeps paying customers online but risks overspend. Failing closed protects money but causes an outage. I choose a bounded fail-open for paid tiers, described below.
- **One slot per tenant versus cross-slot transactions:** The hash tag makes atomic scripts possible but concentrates hot tenants. Leasing fixes the hot case.
- **Reject versus delay:** Rejecting is simple and pushes back on the agent. Delaying improves success for batch jobs but holds connections. I reject by default and offer a bounded queue for batch traffic.
- **Redis as hot state versus the database as truth:** Redis is fast but can lose recent writes on failover. The database ledger is the record of truth, and a reconciler corrects Redis drift.

## Failure modes and monitoring

**Failure modes and monitoring:** These are the main failures and what I watch.

- **Redis shard down or failing over:** Each gateway keeps a local token bucket per tenant set to its share of the tenant limit, for example tenant limit divided by gateway count. During an outage, paid traffic is checked against this local bucket, and free traffic is rejected. Reservations made in this mode are written to the queue and replayed into Redis and the ledger after recovery. During the outage a tenant can spend at most its capacity plus its refill rate times the outage length, so that amount also bounds how far it can overrun a daily quota.
- **Redis data loss on failover:** Asynchronous replication can drop the last few hundred milliseconds of debits. The reconciler recomputes daily quota usage from the ledger every minute and corrects the Redis counter if it drifts.
- **Queue backlog:** If the ledger writer falls behind, Redis decisions still work, but audit and billing lag. I alert on consumer lag above 60 seconds.
- **Config push failure:** Gateways keep the last good rule set and report their rule version. I alert when any gateway lags the current version by more than 30 seconds.
- **Bad rule deployed:** New rules can run in shadow mode first. Shadow mode logs what it would reject without rejecting, so admins can see the effect before enforcing.

Metrics:

- Decision latency p50 and p99, reject rate by dimension and tenant, and Redis script errors.
- Open reservations, expired reservations per minute, and timeout-settled tokens.
- Drift between Redis quota counters and ledger totals, and drift between ledger totals and the provider's usage reports.
- Tokens per second per tenant, so sudden spikes in an agent's spend trigger an anomaly alert.

Auditing:

- Every rule change goes to `audit_log` with actor, before and after values, and version.
- Every reservation and settlement is in the ledger, so support can answer "why was my request rejected at 10:42" with the failing dimension and the bucket balance.

## Follow-ups

**Follow-ups:** These are strong answers to each follow-up in the record.

1. **Charging and bursts:** The bucket holds up to `capacity` tokens and refills at `refillRate`. Each request debits its own token cost, so cost scales with work. A full bucket allows a burst up to capacity, and the long-run average stays at the refill rate.
2. **Reserve then settle:** Reserve debits input estimate plus max output from every matching bucket and quota in one atomic script. Settle refunds the unused part or charges any extra, once per reservation, using a state compare-and-set.
3. **No overselling across instances:** All decisions for a tenant run as one atomic Lua script on one Redis slot, with server time. No instance decides from a local copy, except in lease mode, where the leased tokens are already debited centrally.
4. **Roles of components:** Redis holds hot bucket, quota and reservation state for the decision. The database holds rules, the reservation ledger, daily rollups and audit, and it is the record of truth. The local cache holds rules so the hot path never reads the database. The message queue carries usage events to the ledger, billing and metrics, and it decouples them from request latency.
5. **Redis down:** Paid tiers fall back to per-gateway local buckets sized to a share of the limit, and free tiers fail closed. Events are queued and replayed into Redis and the ledger when it recovers, and the reconciler fixes any drift.
6. **Model-call timeout:** The reservation stays open until the provider's usage arrives or the reservation expires. On expiry it is settled at the reserved amount, and billing reconciles it against the provider report.
7. **Duplicate callbacks:** Settle checks that the state is RESERVED before acting. A second callback finds SETTLED and returns the stored result. The ledger's unique key on `reservation_id` blocks a duplicate row.
8. **Unsettled reservations:** A reaper scans the per-tenant expiry sorted set and settles or refunds anything past its deadline. The same state check protects against a late callback racing the reaper.
9. **Throughput and latency:** The decision is one pipelined Redis call with a local rule lookup, so it costs about 1 ms. The cluster scales by tenant slot. Hot tenants switch to capacity leases, and settle stays off the user's critical path.
10. **Dynamic configuration:** Rules live in the database with versions. A config service pushes changes to every gateway over a watch stream within seconds. Bucket state survives rule changes, and a capacity cut clamps the current balance to the new capacity on the next refill.
11. **Monitoring, alerting, auditing:** The metrics and alerts are listed above. The key alerts are p99 latency, reject spikes, reservation expiry spikes, quota drift and queue lag. Every rule change and every decision is auditable through the audit log and the ledger.
12. **Rule combination and priority:** All matching dimensions must pass, so the strictest limit wins. Within one dimension, the most specific rule applies, and priority breaks ties, for example a rule for key K beats a tenant default for all keys. Tenants can also mark a rule as a hard cap or a soft cap. A soft cap logs and alerts but still allows.

## ML system design notes

This question is tagged as ML system design, but it is a systems problem first. An ML angle still helps an L5 answer in two places.

- **Output-length prediction:** Reserving max output tokens is safe but wasteful. A small model can predict output length from agent id, model, prompt length and recent history for that agent. The label is actual output tokens from the ledger. A good baseline is the per-agent p95 of recent output length. Offline, I would measure how often the prediction underestimates and by how much. Online, I would measure the rate of false 429s and the size of negative balances after settle. The prediction must stay cheap, so I would serve it from a precomputed per-agent table refreshed every few minutes, not a live model call.
- **Spend anomaly detection:** A runaway agent loop can burn a daily quota in minutes. A simple detector compares each agent's tokens per minute with its own recent baseline and alerts or throttles on a large jump. The feedback loop matters here, because throttled traffic changes the baseline, so the baseline should use unthrottled history. Safety checks should make sure a throttle never silently drops a customer's paid quota without an alert and an audit record.

## What a strong L4/L5 answer shows

**What a strong L4/L5 answer shows:** The interviewer is looking for these signals.

- An L4 answer gets a correct single-node token bucket with variable cost and lazy refill, and it explains bursts and the refill formula.
- An L5 answer adds reservation and settlement, atomic multi-bucket checks with a Lua script, and a clear story for duplicates, timeouts and expired reservations.
- An L5 answer quantifies scale, sizes the Redis cluster, and spots the hot-tenant problem without being prompted.
- An L5 answer separates hot state from the durable ledger and says which one is the record of truth.
- An L5 answer states the Redis-outage policy and bounds the possible overspend with a number.
- A strong answer at any level drives the conversation, names trade-offs explicitly, and checks the design against the example data.
