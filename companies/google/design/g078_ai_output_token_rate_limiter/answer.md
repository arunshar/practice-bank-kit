# g078 answer: AI output-token rate limiter for streaming generation

This is a 45-minute design answer. The core idea is a reservation (lease) protocol. The service holds a small amount of quota before generation, extends the hold in chunks while the model streams, and settles to the true count when the stream ends.

## Clarify

**Functional requirements:**

1. Limit output tokens per quota owner (organization, project, API key) over a per-minute token bucket and a daily hard cap.
2. Decide admission before the first token, check quota during generation, and settle the exact count after the stream ends.
3. Tell the client clearly when a request is rejected, delayed, or cut off, and why.
4. Share one quota correctly across many serving instances and many concurrent streams from the same key.
5. Survive client cancellation, generation-server crashes, and rate-limit store outages.

**Non-functional requirements:**

1. Admission adds at most 5 ms at p99. Mid-stream checks never pause the visible token stream.
2. Overspend per key is bounded by a known small amount. Double charging never happens.
3. The limiter stays available when its store is degraded.

**Non-goals:**

1. Exact invoicing. A separate usage ledger owns billing (that is variant g079).
2. Input-token limits and abuse detection, though the design extends to both.
3. GPU scheduling and load shedding inside the model server.

**Questions I would ask the interviewer:** Is it worse to cut off a response or to overspend slightly? Do reasoning tokens count? Is the limit per minute, per day, or both? Do customers want a strict no-truncation mode? I state my answers in the question file assumptions and move on.

## Scale

Assumed load: 50,000 new requests per second at peak, 500 output tokens per request on average, 50 tokens per second of decode speed.

1. **Stream length:** 500 tokens / 50 tokens per second = 10 seconds per stream.
2. **Concurrent streams:** 50,000 requests per second × 10 seconds = 500,000 open streams.
3. **Output rate:** 50,000 × 500 = 25,000,000 tokens per second across the fleet.
4. **Per-token checks are too expensive:** one store call per token would be 25 million calls per second, so the design must batch.
5. **Lease chunks of 256 tokens:** an average request needs its initial lease plus about two extensions, because prefetch at 75% fires once at token 192 and again at token 384. Store calls are then about 50,000 admissions + 100,000 extensions + 50,000 settlements = 200,000 calls per second.
6. **Store sizing:** one Redis shard can run roughly 50,000 small Lua scripts per second, so 4 shards is the floor. I would deploy 16 primary shards with replicas, which gives about 12,500 calls per second per shard and room for hot keys and failover.
7. **Memory:** 10 million quota records × about 150 bytes = 1.5 GB. Open reservations are 500,000 × about 200 bytes = 100 MB. Settled records are the largest set. With a 10-minute TTL at the peak rate there are about 50,000 × 600 = 30 million of them, which is about 3 GB at 100 bytes each. All three fit easily. A 24-hour TTL at that rate would keep 4.32 billion records, or about 430 GB.
8. **Usage ledger:** 50,000 settlement events per second × 200 bytes = 10 MB per second, or about 864 GB per day before compression.
9. **Refill example:** a limit of 10,000 tokens per minute refills at 10,000 / 60 ≈ 167 tokens per second. A key with an empty bucket that needs one 256-token lease waits 256 / 167 ≈ 1.5 seconds.

## API

**Public API (client facing):**

```
POST /v1/generate
  body: { model, prompt, max_tokens, stream: true, quota_mode: "default" | "strict" }
  headers: Idempotency-Key: <client request id>

Success: 200, Server-Sent Events stream
  response headers:
    X-RateLimit-Limit-Tokens: 10000
    X-RateLimit-Remaining-Tokens: 6400      (after the initial hold)
    X-RateLimit-Reset-Tokens: 21.6s
  events: token deltas ..., then a final event:
    { finish_reason: "stop" | "length" | "quota_exhausted" | "cancelled",
      usage: { output_tokens: 412 }, quota: { remaining: 6188 } }

Rejected at admission: 429 Too Many Requests
  Retry-After: 1
  body: { error: "output_token_quota", min_lease: 64, remaining: 40, retry_after_s: 0.15 }
```

**Internal limiter API (called by the generation gateway):**

```
Reserve(owner_chain, request_id, initial_tokens, mode) -> {granted, lease_id, remaining, retry_after}
Extend(lease_id, chunk_tokens, used_so_far)          -> {granted_tokens, overdraft_used, remaining}
Settle(lease_id, actual_tokens)                      -> {refunded, remaining}   (idempotent)
```

## Data model

All records for one organization share a Redis hash tag such as `{org:42}`. That keeps them on one shard, so one Lua script can update the org, project, and key levels atomically.

| Key | Fields | Notes |
|---|---|---|
| `bucket:{org:42}:key:abc` | tokens (float), last_refill_ts, capacity, refill_rate | One per level. Refill is computed lazily on each call. |
| `daily:{org:42}:key:abc:2026-12-11` | used | Fixed-window hard cap with a 48-hour TTL. |
| `lease:{org:42}:<request_id>` | held, used_reported, state, owner_chain, expires_at | TTL of 30 seconds, refreshed on every Extend. |
| `settled:{org:42}:<request_id>` | final_tokens | Idempotency record with a 10-minute TTL, which covers normal client retries. The ledger keeps the permanent record. |

The durable usage ledger is an append-only log (for example Pub/Sub into Spanner or BigQuery). Each row holds request_id, attempt number, owner chain, model, output tokens, and timestamps. It is keyed by request_id and attempt number, so duplicate writes of one attempt collapse.

## Architecture

```
 Client
   |  HTTPS / SSE
   v
 API Gateway (auth, owner lookup, Idempotency-Key)
   |
   v
 Generation Gateway  ----Reserve/Extend/Settle---->  Limiter Service (stateless)
   |   ^                                                  |
   |   | token stream                                     | Lua scripts, hash-tagged by org
   v   |                                                  v
 Model Servers (decode loop)                         Redis Cluster (16 shards + replicas)
   |                                                      |
   +---- usage events ----> Usage Ledger (durable log) <--+ reconciliation job
                                   |
                                   v
                         Billing, dashboards, quota audits
```

**Request path:**

1. The API gateway authenticates the key, resolves the owner chain (org, project, key), and attaches the request_id from the Idempotency-Key header.
2. The generation gateway calls Reserve with an initial lease. The requested size is min(max_tokens, predicted output length, 256) in default mode, and Reserve may grant less, down to a 64-token minimum lease. Strict mode requests the full max_tokens and accepts no partial grant.
3. If Reserve fails, the client gets a 429 with Retry-After, and no GPU work starts.
4. If Reserve succeeds, the model server starts decoding. The gateway counts tokens as they stream out.
5. When used tokens reach about 75% of the held amount, the gateway calls Extend for the next chunk in the background. This prefetch hides store latency, so the stream never pauses.
6. If Extend cannot grant a full chunk, the gateway enters the shortfall policy described in Deep dive 1.
7. When the stream ends for any reason, the gateway calls Settle with the exact count. The limiter refunds held minus used, deletes the lease, and writes the settled record. The gateway also emits a usage event to the ledger.

## Deep dives

### Deep dive 1: the final request that does not have enough quota

This is the question the interviewer cares most about. There are four policy options.

| Option | Behavior | Strength | Weakness |
|---|---|---|---|
| A. Reserve max_tokens up front | Reject unless max_tokens fits | Never truncates and never overspends | Wastes quota, because most requests use far less than max_tokens. Rejects requests that would have fit. |
| B. Clamp at admission | Admit, set effective max_tokens = remaining | Simple and exact | Truncates silently unless the client is told. A tiny remainder gives a useless answer. |
| C. Lease and extend, stop when empty | Admit with a small lease, extend in chunks, stop when Extend fails | High utilization, bounded overspend | Can cut off mid-sentence. |
| D. Pause the stream until refill | Hold the stream open and wait | Never truncates | Ties up GPU KV cache and connections while idle, so it is costly at scale. |

**My choice:** Option C with two refinements, plus Option A as an opt-in strict mode.

1. **Minimum lease at admission:** admit only if at least a minimum lease (for example 64 tokens) fits at every level. Below that, return 429 with Retry-After = deficit / refill rate. A 20-token answer is rarely useful, so rejecting is kinder than truncating.
2. **Refill during the stream:** a token bucket keeps refilling while the stream runs. Take case B from the question with 300 tokens left. The first lease of 256 leaves 44. Generating 256 tokens takes about 5.1 seconds, and the bucket refills about 167 × 5.1 ≈ 850 tokens in that time. So the extension usually succeeds and the request finishes. Truncation is only common against the daily hard cap, which does not refill.
3. **Bounded overdraft:** when Extend fails, grant a final overdraft of up to min(64 tokens, 1% of capacity). The gateway uses it to reach a natural boundary, such as the end of a sentence. The overdraft becomes negative balance that is repaid from the next refill, so the long-run rate still holds.
4. **Explicit stop:** the final SSE event carries finish_reason "quota_exhausted", the used count, and the time until refill. The client can show "Response stopped: token limit reached" and offer a continue button.

**Overspend bound:** each open stream can overspend by at most one overdraft. With C concurrent streams on a key, the worst case is C × 64 tokens. A per-key concurrent-stream cap (for example 50) turns that into a hard number of 3,200 tokens.

### Deep dive 2: atomic multi-level accounting across instances

Many gateway instances can serve the same key at the same moment, so every quota change runs as one Lua script on the shard that owns the org's hash tag.

**Reserve script (sketch):**

```
for each level in owner_chain:
    refill(level, now)                      # tokens = min(cap, tokens + rate * (now - last))
if exists(settled:<request_id>) or exists(lease:<request_id>):
    return the existing result              # idempotent reserve
avail = min over levels of tokens (and daily cap - daily used)
need = min(initial_tokens, avail)           # partial grant is allowed
floor = min(MIN_LEASE, initial_tokens)      # MIN_LEASE is for example 64 tokens
if need < floor:
    if daily cap - daily used < floor:      # the daily cap does not refill
        return {granted: false, retry_after: time to the next UTC day}
    return {granted: false, retry_after: max over levels of (floor - tokens) / rate}
for each level: tokens -= need
daily.used += need
create lease:<request_id> with held = need, TTL 30 s
return {granted: true, remaining: min over levels of tokens}
```

**Why this prevents the two failure types:**

1. **Overspend:** the check and the decrement happen inside one script, so two concurrent requests can never both see the same balance.
2. **Double charging:** Reserve is keyed by request_id, so a retried Reserve returns the same lease. Settle checks the settled record first, so a retried Settle refunds nothing extra. The ledger is keyed by request_id and attempt number, so a duplicate event collapses.

**Options I rejected:** a central counter service with consensus on every call adds too much latency. Per-instance local buckets that split the limit by N instances waste quota when traffic is uneven across instances. Approximate counters such as a sliding-window log in a database cannot give a hard overspend bound.

**Hot keys:** one very large customer can saturate one shard. The fix is to split every level of that customer's chain (org, project, and key) into K sub-buckets that each hold capacity / K. Sub-bucket i of every level shares the hash tag `{org:42:i}`, so one script still updates all levels together. A request picks a sub-bucket by hashing its request_id and borrows from a sibling only when its own sub-bucket is empty. Larger lease chunks (1,024 tokens) for that customer also remove the Extend calls for a 500-token answer, which cuts the calls per request from four to two.

### Deep dive 3: failures and leaked holds

1. **Client cancels:** the gateway sees the disconnect, tells the model server to stop at the next decode step, and settles with the tokens generated so far. A few tokens that were decoded but not delivered are still charged, which matches the compute spent.
2. **Generation server crashes:** the lease has a 30-second TTL that every Extend refreshes. If the gateway dies, the lease expires. A keyspace-expiry listener plus a periodic sweeper treats an expired lease as fully consumed (no refund), because the limiter cannot know how much was generated. This choice keeps overspend at zero. The ledger later corrects the customer's usage record from the model server's own token log if one survived.
3. **Client retries after a crash:** the retry carries the same Idempotency-Key. If a settled record exists, the limiter does not charge again. That record holds only the token count, so the gateway can replay the earlier answer only if it also keeps a short-lived response cache. If the crashed attempt's lease is still live, Reserve returns that lease and the new attempt adopts it, so the hold is never taken twice. The ledger records each attempt under the same request id with an attempt number, so it can show both attempts. I would not charge the customer for a server-side crash, and the reconciliation job issues the credit.
4. **Rate-limit store outage:** see the failure section below.

## Trade-offs

1. **Lease size:** small chunks give a tight overspend bound and fair sharing, but they cost more store calls. Large chunks are cheaper but hold quota that other concurrent streams cannot use. I size chunks at 256 by default and adapt them per key by its rate.
2. **Truncation versus overspend:** the bounded overdraft accepts a small, capped overspend to avoid ugly mid-word cutoffs.
3. **Expired lease charged in full:** this is conservative and may overcharge in a crash, which the ledger reconciliation repairs. The alternative risks unlimited overspend from crash loops.
4. **Home-region counters:** cross-region requests pay one extra round trip (about 50 to 80 ms) at admission only, because extensions are prefetched. Splitting the quota across regions avoids that latency but wastes quota when traffic shifts between regions. The extra round trip breaks the 5 ms admission target, so that target holds only for traffic served in the key's home region. I would route each key's traffic there when possible.
5. **Fail-open on store outage:** this protects availability at the cost of a short, bounded window of loose limits.

## Failure modes and monitoring

| Failure | Handling | Signal to watch |
|---|---|---|
| Redis shard primary fails | Replica promotion within seconds. Gateways retry Reserve once against the new primary. | Limiter error rate, failover events |
| Whole store unavailable | Fail open with a local per-instance bucket at capacity / N for up to 5 minutes. After that, free-tier and suspicious keys fail closed, and paid keys stay on the local bucket. Usage keeps flowing to the ledger, and reconciliation recharges afterward. | Fail-open minutes, local-bucket rejections |
| Leases leaking | TTL plus sweeper | Count of open leases versus open streams (should match within 1%) |
| Extend latency spike | Prefetch at 75% of the first 256-token chunk leaves 64 tokens, so it hides about 1.3 seconds of store latency (64 / 50) | Extend p99, count of streams that paused |
| Drift between limiter and ledger | Hourly reconciliation per key | Absolute drift in tokens per key, alert above 1% |
| Clock skew between limiter nodes | Refill uses the Redis server clock (TIME inside the script) | Not applicable once server time is used |

**Product metrics:** 429 rate per tier, quota_exhausted rate, share of responses truncated by the limiter, overdraft tokens per minute, and quota utilization (charged / limit). A rising truncation rate with low utilization means the lease sizing is wrong.

## ML angle: predicting output length to size the first lease

Topic ML system design is ML system design, and one ML component improves this limiter. The size of the first lease matters. A lease that is too small causes extra Extend calls and more mid-stream shortfalls. A lease that is too large holds quota that concurrent requests could have used.

**Problem framing:** predict the 90th percentile of output tokens for a request before generation starts. Use the prediction as the initial lease, capped by max_tokens, the chunk size (256 tokens by default), and the remaining quota.

**Labels:** actual output tokens from the usage ledger. Responses that stopped for "length" or "quota_exhausted" are right-censored, because the true length was longer. I would train with a censored loss or drop those rows and measure the bias.

**Features:** model name, max_tokens, prompt length, endpoint type (chat, code, summarize), presence of a system prompt template id, the key's rolling median and p90 output length, and the time of day.

**Model choice and baseline:** the baseline is the key's rolling p90 output length over the last hour. The candidate model is a gradient-boosted tree with quantile (pinball) loss at the 90th percentile. A small model is enough, and it runs in the gateway in well under 1 ms.

**Offline metrics:** pinball loss at q = 0.9, under-reservation rate (actual > predicted), and mean over-reservation in tokens.

**Online metrics:** Extend calls per request, limiter-caused truncation rate, 429 rate, and quota utilization. I would A/B test against the baseline by key buckets.

**Serving and latency:** the model is loaded in each gateway and scored synchronously before Reserve. If it fails, the gateway falls back to the baseline.

**Feedback loop:** the prediction changes the lease, and the lease can change truncation, which changes the labels. Censoring handling and a small random-exploration slice (for example 1% of requests get max_tokens leases) keep the labels honest.

**Fairness and safety checks:** evaluate errors per customer tier and per model, so small customers do not get systematically worse leases. The prediction can only change the lease size. It can never raise a customer's limit, and it is always capped by max_tokens.

## Follow-ups

1. **The final request does not have enough quota:** before streaming, admit only if a minimum lease fits, else return 429 with Retry-After = deficit / refill rate. After streaming starts, keep extending because the bucket refills during the stream. If Extend still fails, use a bounded overdraft to reach a sentence boundary and end with finish_reason "quota_exhausted". Strict-mode customers instead reserve max_tokens up front and are never cut off.
2. **How the client learns about it:** a rejection is a 429 with Retry-After and a JSON body that shows the minimum lease and the remaining tokens. Every success carries X-RateLimit headers. An early stop is a final SSE event with finish_reason "quota_exhausted", usage, and time until refill. I would not pause a live stream by default because it ties up GPU memory, but a client can choose to queue with a short server-side wait (for example up to 2 seconds) when Retry-After is small.
3. **Two instances and two concurrent requests:** both call the same Lua script on the shard that owns the org hash tag, so check and decrement are atomic. Request ids make Reserve and Settle idempotent, so retries never double charge. Overspend is bounded by concurrent streams × overdraft.
4. **Client cancels halfway:** stop decoding at the next step and settle the tokens generated. The unused hold is refunded at once, so the customer's other requests can use it.
5. **Generation server crashes:** the lease expires after 30 seconds without an Extend and is treated as consumed. The retry uses the same request id with a new attempt number, so the ledger shows both attempts, and reconciliation credits the customer for the one that failed on the server side.
6. **Store outage:** fail open with a conservative local bucket for a few minutes, keep writing usage to the ledger, and recharge through reconciliation. After that window, free-tier and suspicious keys fail closed, because abuse risk is higher there.
7. **Exact billing (g079):** the limiter stays approximate and conservative. Billing reads the ledger, which records the model server's exact token count with exactly-once semantics through deduplication on request id and attempt number. Billing never reads Redis counters.
8. **Hot key:** split the customer's org, project, and key buckets into K sub-buckets on K hash tags, raise the chunk size, and allow sibling borrowing. Report the key's total by summing sub-buckets.

## What a strong L4/L5 answer shows

1. It names the central problem early: output length is unknown at admission, so the design needs reserve, extend, and settle.
2. It picks a clear policy for the short final request, explains the alternatives, and gives the client an explicit signal.
3. It shows the arithmetic for why per-token checks fail and how chunking cuts the store load from 25 million to about 200,000 calls per second.
4. It uses atomic per-owner scripts and idempotency keys, and it states a numeric overspend bound.
5. It covers cancellation, crashes, and store outages with concrete TTLs and a reconciliation path.
6. It separates the approximate limiter from the exact billing ledger. An L5 answer also brings up hierarchical quotas, hot keys, and multi-region placement without being asked.
