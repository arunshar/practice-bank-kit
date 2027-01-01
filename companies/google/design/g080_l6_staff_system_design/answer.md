# g080 answer: distributed rate limiter at L6, plus scripts for the rest of the pool

This answer works prompt 1 in full, paced for 45 minutes. The Follow-ups section gives a compressed script for every other prompt in the pool, including a full ML framing for the anomaly detection prompt.

Suggested pacing: 7 minutes clarify and scale, 8 minutes API, data model, and architecture, 20 minutes deep dives, 7 minutes failures, 3 minutes evolution.

## Clarify:

Open with five questions, and write the answers on the board.

1. Who calls the limiter? Assume internal services at the gateway, not end users.
2. What is peak traffic? Assume 1,000,000 checks per second globally, with 3x bursts on single keys.
3. How exact must limits be? Assume a brief overshoot of about 5 percent is acceptable. Billing-grade accuracy belongs to a quota system.
4. What is the latency budget? Assume 1 ms at p50 and 5 ms at p99 added to each request.
5. What happens when the limiter is unhealthy? This is a product decision per rule, so the design supports both fail-open and fail-closed.

**Functional requirements:**

- Callers ask "may this request proceed?" for a key such as (tenant, user, endpoint).
- Operators define rules with a rate, a burst size, and a scope. Rules nest: global, then tenant, then user, then endpoint.
- Rule changes take effect within about 10 seconds.
- The service returns the remaining budget and a retry-after hint.

**Non-functional requirements:**

- The service handles 10^6 checks per second, runs in three regions, and survives the loss of one region.
- Each region keeps enforcing limits when cut off from the others.
- One tenant cannot degrade checks for other tenants.

**Non-goals:**

- The limiter does not do billing, and it does not track storage quotas.
- It does not do DDoS scrubbing at the network edge. That is a separate layer in front of it.
- It does not hold long-lived per-user state such as monthly allowances.

## Scale:

**Traffic per region:** 1,000,000 checks per second across 3 regions gives about 333,000 per region. With a 2x skew toward the busiest region, plan for 667,000 per region.

**Limiter fleet:** Assume one limiter process handles 50,000 checks per second from memory. Then 667,000 / 50,000 = about 14 processes per region. With 2x headroom for failover and bursts, run about 30 per region.

**Counter memory:** There are 10,000,000 keys. Each key needs about 64 bytes (a 32-byte key hash and ID, two 8-byte counters, and 16 bytes of metadata). So 10^7 x 64 B = 640 MB per region. The full counter set fits in memory on a few hosts.

**Sync traffic:** Each limiter flushes local deltas every 100 ms, which is 10 flushes per second. Assume 1,000 changed keys per flush at 24 bytes each, which is 24 KB per flush. Then 24 KB x 10 = 240 KB/s per process, and 240 KB/s x 30 processes = about 7 MB/s per region into the counter store. Cross-region gossip of aggregated totals is smaller, about 1 to 2 MB/s.

**Latency check:** An in-process lookup takes about 1 microsecond. A same-zone RPC to a limiter sidecar takes about 0.3 to 0.5 ms. A remote Redis-style call takes about 0.5 to 1 ms at p50 and 2 to 5 ms at p99. That p99 is why the hot path should avoid a synchronous remote store call on every request.

## API:

```
CheckAndConsume(request) -> decision
  request:  { key: {tenant, user, endpoint}, cost: int = 1, rule_hint?: string }
  decision: { allowed: bool, remaining: int, retry_after_ms: int,
              rule_id: string, mode: "enforced" | "shadow" | "degraded" }

PutRule(rule) -> version            # admin API, audited
GetUsage(key) -> {window_counts, limit, rule_id}   # debugging and dashboards
```

The check call is gRPC from a gateway library or sidecar. The admin API is a separate service with its own authorization so that a bad caller cannot change rules.

## Data model:

**Rule (control plane, strongly consistent store such as Spanner):**
`rule_id, scope (global | tenant | user | endpoint), match (tenant_id, endpoint pattern), algorithm (token_bucket | sliding_window), rate_per_s, burst, failure_mode (open | closed), shadow (bool), version, owner_team`

**Counter (data plane, in memory plus a regional store):**
`key_hash -> {tokens: float, last_refill_ms: int64, region_epoch: int}` for token buckets, or `key_hash -> {curr_window_count, prev_window_count, window_start_ms}` for sliding-window counters.

**Global aggregate (cross-region):**
`key_hash -> {region_id -> consumed_in_epoch}`. Each region writes only its own column, so merges never conflict. This is a grow-only counter, a G-Counter in CRDT terms.

## Architecture:

```
            +-------------------- Region A ---------------------+
 client --> | API gateway                                      |
            |   +- limiter library (local token cache) --+     |
            |   |      hit: answer in-process (~1 us)    |     |
            |   |      miss/refill: RPC                  v     |
            |   |                        Limiter service shards |
            |   |                        (consistent hash on key)
            |   |                           |  batch deltas 100 ms
            |   |                           v                   |
            |   |                  Regional counter store       |
            |   |                  (in-memory, replicated x3)   |
            |   +--> backend service                            |
            |                                   |  aggregates 1 s
            +-----------------------------------|---------------+
                                                v
                               Cross-region aggregate sync (G-Counter)
                                                ^
            Regions B, C (same shape) ----------+

  Control plane: Rule service (Spanner) --> config push (watch) --> limiters
  Observability: decisions log --> async pipeline --> dashboards, abuse detector
```

**Request path:**

1. The gateway extracts the key and calls the limiter library in-process.
2. The library holds a small lease of tokens per hot key, granted by the owning limiter shard. If it has a token, it answers in about 1 microsecond.
3. When the lease runs out, the library calls the owning shard, found by consistent hashing on the key. The shard runs the algorithm on its in-memory counter and grants a new lease.
4. Shards batch deltas to the regional counter store every 100 ms for durability and for rebalancing after a shard dies.
5. Every second, each region publishes its per-key consumption to the other regions. Each region uses these totals to set its share of the global budget in proportion to recent demand, and it grants local leases from that share.
6. Rule changes flow from the rule service through a watch stream. Limiters apply a new version within seconds.

**Why each box exists:**

- The library is there because the latency budget forbids a network hop on every request.
- The shards exist because a single key needs one owner per region to avoid double-spending tokens.
- The regional store exists so that a shard restart does not reset counters, which would let a tenant burst far over its limit.
- The cross-region sync exists because global limits must hold even when a tenant spreads traffic over regions.
- The rule service sits on Spanner because rules are small, rarely written, and must be consistent and audited.

## Deep dives:

### 1. Algorithm and hierarchical limits

**Options:**

- A fixed window is simple, but it allows a 2x burst at window edges.
- A sliding log is exact, but it stores one entry per request, which is too much memory at this scale.
- A sliding-window counter weights the previous window by its overlap. It needs two counters per key, and its error is small for smooth traffic.
- A token bucket stores two numbers per key and allows controlled bursts, which most APIs want.

**Choice:** Use a token bucket as the default because callers want a burst allowance and the state is tiny. Offer the sliding-window counter for rules that must smooth traffic strictly, such as calls to a fragile downstream service.

**Hierarchical limits:** A request must pass every level that matches it: endpoint, user, tenant, and global. Evaluate from the narrowest level to the widest, and consume tokens only when every level allows the request. That avoids charging a tenant for a request that a user-level limit already rejected. To keep this cheap, the library caches the matched rule chain per key, so a check is a few hash lookups. The wider levels can live on other shards, so each gateway holds one lease per level, spends from all of them together in its own memory, and refills each lease from the shard that owns that level.

### 2. Hot keys and the global budget across regions

A single tenant can send 30 percent of all traffic. If one shard owns that key, it becomes a bottleneck, and a synchronous global counter would add a cross-region round trip of 50 to 150 ms.

**Options:**

- A central counter per key is exact but slow and a single point of failure.
- Static splitting gives each region one third of the budget. It is simple, but it wastes budget when traffic is uneven.
- Lease-based splitting lets shards grant small token leases to gateway libraries, and lets regions rebalance budget every second based on observed demand.

**Choice:** Use leases plus demand-weighted rebalancing. Each region gets a share of the global budget proportional to its consumption in the last few seconds, with a floor so that a quiet region can still serve a sudden burst. Within a region, the owning shard grants each gateway a lease sized to about 100 ms of its traffic. A shard debits its budget before it grants a lease, so leases by themselves never overshoot. Overshoot comes from regions acting on remote consumption data that is up to one sync interval old. Every region computes all three shares from the same published totals, and it scales each move so that no share changes by more than 1.5 points per sync. A region that is one sync behind is therefore at most 1.5 points above its agreed share, so the three regions add up to at most 104.5 percent of the limit. A 1 s sync could let that last about a second, so I sync hot keys every 200 ms to stay within the few hundred milliseconds in the requirement. A lease lost with a crashed gateway causes a small undershoot, which is the safe direction.

**Hot keys within a region:** When a key exceeds a threshold, split it into N sub-keys (key#0 to key#N-1) on different shards. Each sub-key gets 1/N of the regional budget, and the library picks a sub-key at random. This removes the single-shard bottleneck at the cost of slightly worse accuracy for that key.

### 3. Sharded in-house cache versus a managed Redis Cluster

This is the decision the interviewer probes to separate L5 from L6.

**A managed Redis Cluster** gives atomic Lua scripts for the token-bucket update, mature tooling, and replication. Its costs are an extra network hop on lease refills, failover windows of several seconds during which writes can be lost, and a shared operational dependency.

**An in-house sharded counter tier** inside the limiter process keeps counters in the same memory that runs the algorithm, so a refill costs one hop instead of two. It requires the team to own sharding, rebalancing, and durability.

**Choice:** Start with Redis Cluster for the MVP, because the lease design already removes Redis from the per-request path and the team ships faster. Move counters into the limiter shards only when refill traffic or failover behavior hurts the SLO. The consistency need settles the question. Rate limits tolerate a few lost increments, so asynchronous replication is acceptable, and neither option needs consensus on every write.

**Rollout:** Run the new tier in shadow mode first, computing decisions without enforcing them. Compare its decisions with the old tier per rule and alert on disagreement above 0.1 percent. Then move traffic region by region, starting with the smallest region, with a per-region kill switch that reverts to the old tier.

## Trade-offs:

- **Accuracy versus latency:** Leases and async sync give microsecond checks and a few percent of overshoot. A synchronous global counter would be exact but would add tens of milliseconds and couple the regions.
- **Fail-open versus fail-closed:** Fail-open protects availability for paying customers, but it removes protection during an attack. Fail-closed protects backends, but it turns a limiter outage into a full outage. The rule chooses, and the default is fail-open with a local fallback limit.
- **Memory versus precision:** Token buckets use 16 bytes per key. A sliding log would be exact but would need gigabytes for hot tenants.
- **Build versus buy:** Redis ships faster, and an in-house tier gives tighter latency and fewer dependencies. The answer stages the move instead of deciding once.

## Failure modes and monitoring:

- **A region is cut off:** It keeps enforcing with its last known share of the global budget, and that share decays toward a static third over a minute. Overshoot is bounded by the cut-off region's share. When the link returns, G-Counter merges reconcile totals without conflict.
- **The counter store fails:** Shards keep serving from memory, and the decisions are marked "degraded". If a shard also restarts, it starts with a conservative bucket (half full, not full), so a restart does not grant a free burst.
- **A limiter shard dies:** Consistent hashing moves its keys to neighbors. Those neighbors read the last flushed counters from the regional store, so at most about 100 ms of consumption is lost.
- **The limiter itself is slow:** The library has a 2 ms timeout. On timeout it applies the rule's failure mode, using a local fallback rate for fail-open rules.
- **An abusive tenant:** Per-tenant shard isolation and hot-key splitting stop it from starving others. An async abuse detector reads the decision log and can tighten that tenant's rule within seconds.
- **A bad rule push:** Rules are versioned and canaried to one region in shadow mode. A rule that rejects more than a set fraction of traffic is auto-reverted.

**Monitoring:** Track check latency at p50 and p99, the allow and reject rate per rule, the share of "degraded" decisions, lease refill rate, cross-region sync lag, the overshoot measured offline from decision logs, and the shadow-versus-enforced disagreement rate. Page on p99 latency above 5 ms, on sync lag above 5 seconds, and on a sudden jump in rejects for one rule.

## Follow-ups:

**1. Why is each box needed?** Answer as in the Architecture section, one sentence per box, naming what breaks without it. If a box has no answer, remove it on the board. Interviewers reward that.

**2. Sharded cache versus Redis Cluster, and rollout:** See deep dive 3. The key L6 move is to tie the choice to the consistency requirement and to give a staged rollout with shadow mode, a per-region migration, and a kill switch.

**3. Fail-open or fail-closed?** Make it a per-rule setting owned by the backend team, because they know whether their service can absorb unthrottled load. Default to fail-open with a local fallback limit, which is a conservative static rate each library enforces by itself. Security-sensitive rules, such as login attempts, fail closed.

**4. Hot keys:** Split the key into sub-keys across shards, give the gateway libraries leases, and rebalance per region by demand. Detect hot keys from the decision stream using a heavy-hitters sketch such as Count-Min.

**5. Sliding window versus token bucket, and hierarchy:** See deep dive 1. Use token bucket by default and a sliding-window counter where strict smoothing matters. Check every level from narrow to wide, and consume only when all levels pass.

**6. 10x and 100x:** At 10x (10^7 checks per second), add shards and regions, and move counters out of Redis into the limiter process. At 100x, push more of the decision to the edge and lengthen leases. Most keys never approach their limit, so the library can approve them locally with a probabilistic check and touch shards only near the limit. Re-architect the sync to a hierarchy (zone, then region, then global) so that fan-in stays bounded.

**7. One abusive tenant:** Use per-tenant limits above per-user limits, place tenants on shards with bulkheads so that one tenant cannot use all shard CPU, and add an automatic penalty box rule from the abuse detector. Tell the tenant through a 429 response with retry-after, and give their account team a dashboard.

**8. Opening questions for open prompts:**

- Anomaly detection: What is being watched (metrics, user behavior, or alerts)? Who acts on an alert, and how many alerts per day can they handle? What is the cost of a miss versus a false alarm? Do we have labeled incidents? How fast must detection be?
- Find-My-Device: What device types and OS versions are in scope? Must it work when the device is offline? Who may see a location, and can the server ever read it? What battery cost is acceptable? What are the abuse cases, such as stalking?

**9. Range query, trie versus sorted index, and sharding:** A trie answers prefix queries fast and shares memory across common prefixes, but it uses many pointers and is awkward to shard and persist. A sorted index such as a B-tree or an LSM-tree answers range(a, b) with one seek to a and a scan to b, which costs O(log n + k) for k results, and it persists well. Choose the sorted index. Shard by key range, never by hash, so that a range touches only the shards whose bounds overlap [a, b]. Split hot ranges dynamically, the way Bigtable splits tablets. Keep a small routing table of shard boundaries in every client. For very wide ranges, return results in pages with a continuation token.

**11. Behavioral in the same loop:** Prepare three stories: a cross-team decision you influenced without authority, an outage or failure you owned end to end, and a disagreement with a senior person that you resolved with data. Each story should name the decision, the trade-off, and the measured result.

### Compressed scripts for the other prompts

**Quota limiter (prompt 2):** First ask which meaning applies. For storage usage, the quota check must be strongly consistent at commit time, unlike the rate limiter. Keep a per-user usage row in a transactional store such as Spanner. Reserve space at upload start, commit on success, and release on failure or timeout. Run a nightly reconciliation job that recomputes usage from file metadata and fixes drift. Allow a small grace overage so that a user is not blocked mid-upload.

**Notification system (prompt 3):** Producers write events to a durable log. A fan-out service expands audiences, and per-channel workers call push, email, and SMS providers. Deduplicate with an idempotency key per (user, notification) stored with a TTL. Retry with exponential backoff and a dead-letter queue. Respect user preferences, quiet hours, and per-provider rate limits, which reuse prompt 1. For a 10^8-user broadcast, precompute audience segments and spread sends over minutes so that providers are not flooded.

**Find-My-Device (prompt 5):** The device encrypts its location with a key that only the owner's other devices hold, and it uploads ciphertext under a rotating identifier. The server stores and returns ciphertext it cannot read. For offline devices, nearby devices can relay an encrypted beacon. Limit battery cost by reporting on significant movement or on request, not on a fixed fast schedule. Add anti-stalking alerts for unknown trackers that travel with a user.

**Menu updates (prompt 6):** Store menus as versioned documents in a central store, with region and time-of-day variants. Edge devices pull signed deltas and keep the last good version, so a store keeps working offline. Resolve conflicts with a clear rule: central wins for price and availability, and a local override has an expiry. Roll out menu changes by percentage of stores, with rollback to the previous version.

### Anomaly detection (prompt 4) as an ML system design

**Problem framing:** Assume infrastructure metric streams. The task is to flag a service-metric window as anomalous so that on-call engineers can act. The output is a score per (service, metric, minute) and an alert when the score crosses a per-service threshold.

**Labels:** True labels are rare. Use past incident tickets mapped to time windows as positives, and use alert acknowledgments and "not useful" clicks as weak labels. Expect label noise and missing positives.

**Features:** Use the raw value, its residual after removing daily and weekly seasonality, rolling mean and variance, rate of change, the same metric in sibling replicas, recent deploys and config changes, and the traffic level.

**Model choice and baseline:** The baseline is a seasonal decomposition plus a robust z-score on the residual using the median absolute deviation, with per-series thresholds. The next step is a forecasting model, such as gradient boosting or a small temporal neural network, whose prediction interval defines "unexpected". A learned ranker on top can combine signals across metrics. Ship the baseline first, because it is explainable and gives a reference for every later model.

**Offline metrics:** Measure precision at a fixed alert budget, such as at most 5 alerts per service per week. Also measure recall on labeled incidents and the detection delay from incident start to alert.

**Online metrics:** Track the alert acknowledgment rate, the share of alerts marked not useful, time to detect, and time to mitigate for real incidents. Run new models in shadow mode and compare them with the live detector before promotion.

**Serving and latency:** Stream metrics through a windowed aggregator and score each series once per minute. Detection should fire within 2 minutes of an anomaly. Models are small, so a CPU scoring tier is enough, and per-series state lives in a key-value store.

**Feedback loops:** Suppressed or ignored alerts produce no labels, so the model can learn to stay quiet. Counter that by sampling a small share of low-score windows for review, and by keeping the baseline running as a check.

**Fairness and safety checks:** Use per-service thresholds, so that small, low-traffic services are not ignored in favor of large ones. Never auto-remediate on a model score alone. Require a human or a rule for any action that changes production. Cap alert volume per team to avoid alert fatigue.

## What a strong L4/L5 answer shows:

An L4 or L5 answer covers clear requirements, a correct token-bucket or sliding-window algorithm, a sharded counter store, and the basic fail-open question. A strong L6 answer adds these points:

- It asks for the overshoot tolerance and the latency budget before drawing, and it states non-goals.
- It defends every box and removes any it cannot defend.
- It bounds the error of the lease design with arithmetic, instead of saying "eventually consistent".
- It ties the Redis versus in-house choice to the consistency need and gives a staged rollout with shadow mode and kill switches.
- It names who owns each decision, such as backend teams choosing their failure mode, which shows cross-team thinking.
- It gives a clear path from MVP to 10x to 100x and says where the design must change.
