# p065 answer: Distributed rate limiter with atomic updates

**Short version:** The gateway calls a sharded Redis cluster, and one Lua script refills the bucket, decides and writes in a single atomic step. Policies come from a separate config service and are cached in the gateway. Hot keys use token leases, and each rule names what happens when Redis is down.

**Plan for 45 minutes:** Spend 5 minutes on questions, 5 on scale and API, 10 on the architecture, 15 on the script and hot keys, and 10 on failures and regions. The interviewer may stop you early and dig into one point, so be ready to start with the script.

## **Clarify:**

I would ask these questions and state a default for each.

| Question | Default I would use |
|---|---|
| Do we protect capacity, enforce a paid quota, or stop abuse? | Protect capacity. Billing uses a separate durable ledger. |
| How exact must the limit be? | A small overshoot is fine if I can state its bound. |
| Are short bursts allowed? | Yes, up to the bucket capacity. |
| Do we reject or queue? | We reject with 429. |
| Can one request match several limits? | Yes, for example API key, account and IP. |
| Is the limit per region or global? | Per region, with a strict global option. |
| What happens if the limiter is down? | Each rule says so. |

**Not in scope:** Network-level floods belong to the edge network. This limiter handles application requests.

## **Scale:**

These inputs are my assumptions. I would confirm them and then benchmark the per-shard figure.

- **Requests:** The peak is 1,000,000 requests per second over 200 gateways, so each gateway sees 5,000 per second.
- **Script calls:** Two buckets per request give 2,000,000 script calls per second.
- **Shards:** I assume about 10 microseconds of server time per call. One core could then do about 100,000 calls per second, and I plan for half of that. The need is 2,000,000 / 50,000 = 40 primaries. With 20% headroom that is 48 primaries, each with one replica, so 96 nodes.
- **Memory:** 10 million callers times 2 buckets is 20 million buckets. At about 200 bytes each, including the key and expiry, that is 4 GB. Each shard holds about 83 MB.
- **Network:** At about 500 bytes per round trip, the total is 1 GB per second, or 8 Gbit/s. Each shard carries about 170 Mbit/s.
- **Connections:** With a 1 ms round trip, 2,000,000 x 0.001 = 2,000 calls are in flight. That is about 10 per gateway, so small pools with pipelining are enough.

**Conclusion:** CPU per shard sets the cluster size, and memory does not. Every trick that removes a script call saves money.

## **API:**

**Decision call (internal, from gateway to limiter library):**

```text
check(descriptors, cost = 1) -> Decision

descriptors: [{type: "api_key", value: "k_123"}, {type: "ip", value: "203.0.113.7"}]
route:       "GET /v1/items"

Decision {
  allowed:        bool
  rule_id:        string   // the rule that decided
  limit:          int
  remaining:      int
  retry_after_ms: int
  source:         "central" | "lease" | "fallback"
}
```

**Response to the client on a deny:**

```text
HTTP/1.1 429 Too Many Requests
Retry-After: 1
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1

{"error": "rate_limited", "rule": "items-read-free-tier", "retry_after_ms": 12}
```

`Retry-After` takes whole seconds, so I round up and put the exact value in the body. At 50 tokens per second, the wait for one token is never more than 20 ms. The `X-RateLimit-*` names are a convention, so the API documentation must define them. Here the reset value means seconds until the next request can pass. Clients should add random jitter to their wait, or they will all return at the same moment. When the limiter itself is down and a rule fails closed, I return 503, because the caller did nothing wrong.

**Policy admin API:**

```text
PUT  /v1/policies/{rule_id}            create a new version, with If-Match on the old one
POST /v1/policies/{rule_id}/rollout    {version, mode: "shadow" | "enforce", percent}
POST /v1/policies/{rule_id}/rollback   {to_version}
```

## **Data model:**

**Policy (relational database, small and durable):**

| Field | Example |
|---|---|
| `rule_id`, `version` | `items-read-free-tier`, 17 |
| `match` | tier = free, route = `GET /v1/items`, key type = `api_key` |
| `capacity` | 100 tokens |
| `refill_rate` | 50 tokens per second |
| `cost` | 1 |
| `on_store_failure` | `open_local` or `closed` |
| `scope` | `regional` or `global` |
| `mode` | `shadow` or `enforce` |

**Bucket (Redis hash, short-lived):**

```text
key    rl:{acct_42}:items-read-free-tier:k_123
tok    tokens left, as a decimal
ts     time of the last write, in ms
expiry time until the bucket would be full, plus 1 second
```

**Why expiry is safe:** A missing bucket means a full bucket. The expiry fires only after the bucket would have refilled, so deletion loses no information while the policy stays the same. If an operator lowers the refill rate, an old expiry can fire early. The caller then gains at most one extra burst. Idle callers cost no memory.

**Why the braces matter:** Redis Cluster hashes only the text inside the braces. Buckets of one account land on one shard, so one script can check the key limit and the account limit together. The cost is that a very large account puts all its load on that shard.

## **Architecture:**

```text
                      +------------------+
 operators ---------> |  Policy service  |----> policy DB (versions, audit)
                      +--------+---------+
                               | push new versions, poll every 30 s as backup
                               v
 client --> LB --> +-----------------------------+      +---------------+
                   |  API gateway (200)          | ---> | backend       |
                   |   1. IP check               | allow| services      |
                   |   2. authenticate           |      +---------------+
                   |   3. match rules (local)    |
                   |   4. deny cache, leases     |
                   |   5. central check          |
                   |   6. fallback local bucket  |
                   +------+---------------+------+
                          | EVALSHA       | async counters
                          v               v
              +------------------------+  +-------------------+
              | Redis Cluster          |  | metrics and alerts|
              | 48 primaries + replicas|  +-------------------+
              +------------------------+
```

**Request path:**

1. The gateway checks the IP bucket first, because this check needs no identity.
2. The gateway authenticates the caller and matches the policy from local memory. No network call happens here.
3. If the local deny cache says the key is empty, the gateway rejects at once.
4. Otherwise the gateway runs the script on the right shard, or spends a leased token.
5. On allow, the request goes to the backend. On deny, the client gets 429.

**Where the check runs:**

| Placement | Good | Bad |
|---|---|---|
| In process only | It has no network cost. | Each server sees only its own traffic. |
| Sidecar | It works for service-to-service calls in any language. | There is one more process per host to run and upgrade. |
| Gateway | It stops bad traffic before backend work, in one place. | It misses internal calls that skip the gateway. |
| Separate service | Policy logic lives in one place. | It adds a network hop and one more service that can fail. |

I choose a library inside the gateway that talks directly to Redis. I would add the sidecar later for internal traffic.

## **Deep dives:**

### 1. Algorithm choice

| Algorithm | State per key | Behavior | Weakness |
|---|---|---|---|
| Fixed window | One counter | It is simple and cheap. | A caller can pass twice the limit around a window edge. |
| Sliding log | One entry per request | It is exact. | Memory grows with the limit. |
| Sliding counter | Two counters | It smooths the window edge. | It assumes the previous window was evenly spread. |
| Token bucket | Two numbers | It allows a chosen burst and a steady rate. | It is not an exact count per calendar window. |

**Sliding counter example:** The last window had 80 requests, this one has 30, and we are 25% into it. The estimate is 80 x 0.75 + 30 = 90.

**Token bucket bound:** In any window of T seconds, a bucket admits at most `C + r*T` requests, where C is the capacity and r is the refill rate. With C = 100 and r = 50, one second can admit at most 150. I would say this bound out loud, because people often expect 50.

### 2. Lazy refill

No background job adds tokens. The script computes the refill when a request arrives.

```text
elapsed = max(0, now - ts)
tokens  = min(capacity, tokens + elapsed * rate)
allow   = tokens >= cost
wait    = (cost - tokens) / rate        when denied
```

This takes O(1) time and two stored numbers per key.

### 3. The atomic script

Reading in the gateway and then writing back loses updates, because two gateways can read the same token. Redis runs one script at a time on a shard, so nothing can run between the read and the write.

```lua
-- KEYS[1] = bucket   ARGV = capacity, refill per second (> 0), cost
local cap  = tonumber(ARGV[1])
local rate = tonumber(ARGV[2])
local cost = tonumber(ARGV[3])
if rate <= 0 or cost <= 0 or cost > cap then
  return {-1, 0, 0}                           -- bad policy or can never pass
end

local t   = redis.call('TIME')                -- the shard's clock
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)

local s      = redis.call('HMGET', KEYS[1], 'tok', 'ts')
local tokens = tonumber(s[1]) or cap          -- missing means full
local ts     = tonumber(s[2]) or now

now    = math.max(now, ts)                    -- time never runs backward
tokens = math.min(cap, tokens + (now - ts) * rate / 1000)

if tokens < cost then
  local wait_ms = math.ceil((cost - tokens) * 1000 / rate)
  return {0, math.floor(tokens), wait_ms}     -- a deny writes nothing
end

tokens = tokens - cost
redis.call('HSET', KEYS[1], 'tok', string.format('%.6f', tokens),
                            'ts',  string.format('%.0f', now))
redis.call('PEXPIRE', KEYS[1], math.ceil((cap - tokens) * 1000 / rate) + 1000)
return {1, math.floor(tokens), 0}
```

**Details that an interviewer may probe:**

- **Denies:** A deny writes nothing. The old state still gives the right answer later, because the refill is computed from `ts`. A flood of rejected calls therefore creates no replication traffic.
- **Number types:** Redis cuts the decimals off Lua numbers in a reply, so the script floors `remaining` itself and returns the wait in milliseconds.
- **Clock:** The script uses the shard's clock, so all gateways share one clock for a key. Calling `TIME` before a write is safe when Redis replicates the effects of a script. That has been the default since Redis 5.
- **Script loading:** The gateway calls `EVALSHA`, which sends a short hash in place of the script. A restarted or promoted node may not know the script, so the client handles `NOSCRIPT` by sending the full text with `EVAL`.
- **Script length:** The script blocks its whole shard while it runs, so it has no loops over data.
- **No rollback:** Atomic does not mean rolled back. If a script fails halfway, its earlier writes stay. I validate the arguments first and write only at the end.

**Several limits in one request:** The script takes several bucket keys that share a hash tag. The first pass computes every bucket and stops if any would deny. The second pass charges all of them. A denied request then spends nothing in any bucket. The IP bucket lives on another shard, so it is a separate call. A request that passes the IP check and fails the account check has still spent one IP token, and that is acceptable.

**Alternatives to the script:**

- `INCR` with `EXPIRE` suits a fixed window. The two commands must run in one `MULTI` block or script, because a crash between them leaves a counter that never expires.
- `WATCH` with `MULTI` is an optimistic approach. It retries under contention, so it is slowest on exactly the hot keys that matter.
- GCRA is an equivalent form of the token bucket that stores one timestamp per key. It saves memory, but it is harder to explain and debug.

### 4. Timeouts and retries

The gateway gives the check 10 ms and does not retry. After a timeout the script may already have run, so a retry could charge the caller twice. The gateway uses the fallback decision and counts it in a metric.

### 5. Hot keys

One key lives on one shard, so more shards do not help it. I use three steps.

**Step 1, deny cache:** After a deny, the script says how long the wait is. The gateway can reject the same key locally until then, with no loss of accuracy for requests of equal or larger cost. Suppose a bot sends 50,000 requests per second against a refill of 100 per second. The exact wait is about 10 ms, so 200 gateways could still make 200 x 100 = 20,000 calls per second. If I hold each deny for at least 100 ms, the figure falls to 200 x 10 = 2,000. The cost is that a caller who has just been denied may wait slightly longer than needed.

**Step 2, token leases for large legal callers:** A gateway takes a batch of tokens from the central bucket and spends them locally. Take a limit of 100,000 per second and a lease of 50 tokens. The shard then handles 2,000 calls per second in place of 100,000.

- **Bound:** Every leased token was already charged centrally, so no tokens are invented. A window of T seconds admits at most `C + r*T + G*L`, where G is the number of gateways and L is the lease size. Here `G*L` is 200 x 50 = 10,000 tokens, or 10% of one second's limit.
- **Expiry:** A lease lasts about 100 ms, and unused tokens are dropped. The error then falls on the strict side.
- **Small limits:** Leases do not suit a limit of 10 per second, because one gateway would hold every token. I turn leases on only for keys above a traffic threshold.

**Step 3, split the bucket:** If leases are still not enough, I split the key into N sub-buckets on different shards, each with 1/N of the capacity and rate. A caller can then be denied while another sub-bucket still has tokens.

### 6. Clocks

Using the shard clock removes disagreement among gateways. One case remains, which is a failover to a replica whose clock differs.

- **The new clock is behind:** `max(now, ts)` treats the elapsed time as zero, so the bucket refills late by the size of the gap.
- **The new clock is ahead by d seconds:** The caller gains at most `d * r` extra tokens, capped at the capacity.

I run time sync on all nodes and alert when the offset passes 100 ms.

### 7. Policy changes

- **Versions:** Policies are immutable versions. A gateway caches them and keeps the last good set on disk, so a policy service outage stops changes and does not stop traffic.
- **Shadow first:** A new rule runs in shadow mode, which records what it would have denied. I compare that with the live rule, then enforce for 1%, 10% and 100% of keys.
- **Guardrails:** The service rejects a zero rate, and it rejects a cost above the capacity. A large cut to a limit needs a second approval.
- **Rollback:** Undo means pointing at the old version. Gateways get the push in seconds, and the 30-second poll is the backup.
- **Live buckets:** The script receives capacity and rate as arguments, so no migration is needed. A lower capacity trims the stored tokens at the next request. For a few seconds, gateways on two versions may treat one bucket differently, and I accept that.

### 8. Regions

| Option | Added latency | Accuracy | When a region is cut off |
|---|---|---|---|
| Full limit in every region | none | up to 3 times the limit with 3 regions | Each region works alone. |
| Limit split by region | none | never above the global limit | A busy region may deny while others have spare tokens. |
| Home region per key | one cross-region round trip, often 50 to 150 ms | the bucket bound holds globally | Remote callers need the fallback. |

I default to a split by region, such as 50%, 30% and 20%. A background job adjusts the shares every few seconds from recent traffic. It lowers one share before it raises another, so the sum never passes the limit. Rules marked as strict and global use a home region, and I keep those for low-rate actions such as password resets.

## **Trade-offs:**

- **Token bucket or sliding window:** I accept bursts to get two numbers per key and O(1) work. I would switch to a sliding counter if the contract says "N per minute" and customers check it.
- **Accuracy or speed:** Leases trade a stated overshoot of `G*L` for far fewer central calls.
- **Colocated or spread buckets:** A hash tag per account gives an atomic check across limits, but it can heat one shard. I drop the tag for the largest accounts and check their limits separately.
- **Redis or a durable database:** Redis can lose the last few writes in a failover. The worst result is some returned tokens, so speed wins here. A paid quota needs the durable ledger.
- **Gateway library or service:** The library saves a hop, but every gateway must be redeployed to change its logic. Policies are data, so most changes need no deploy.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| One shard is slow or down | Keys on that shard time out at 10 ms. | A circuit breaker opens for that shard only, and its keys use the fallback. |
| A primary fails over | Replication is asynchronous, so the last writes may be lost. | Some tokens come back. If all state is lost, each caller gains at most one extra burst of C. |
| All of Redis is down | No central decisions are possible. | Rules marked `open_local` use local buckets. Rules marked `closed` return 503. |
| Clocks disagree | Refill is a little early or late. | The script takes the maximum, and an alert fires on clock offset. |
| One key dominates | One shard runs hot. | Deny cache, then leases, then a split bucket. |
| A bad policy ships | Good callers get 429. | The rollout stops on a jump in denials, and we roll back. |
| A region is partly down | Its traffic moves to other regions. | The share job moves quota with the traffic, after lowering the failed region's share. If that region cannot be reached, its share stays reserved until its lease on it ends. |
| Redis recovers | Every gateway returns at once. | The circuit breaker lets a small share through first. |

**Fallback math:** Each gateway enforces `limit / 200`, which assumes the load balancer spreads callers evenly. For a refill of 1,000 per second, each gateway allows 5 per second. For a limit of 100, the share is 0.5, so I use a minimum local capacity of 1 token. Small limits are then loose during an outage, because 200 gateways can admit 200 first requests.

**Open or closed:** I fail closed where a wrong allow is worse than an outage, such as login attempts and paid compute. I fail open with a local limit for ordinary reads, because the limiter should not take down a healthy API.

**Metrics:**

- Allows and denies per rule and version, with shadow denials counted apart.
- Script latency at p50, p99 and p99.9 per shard, plus timeouts.
- Fallback rate by rule. This should be close to zero.
- CPU per shard, and the hottest keys from a sampled counter.
- Lease tokens granted, spent and dropped.
- Policy version lag across gateways.

**Alerts:** I page on a fallback rate above 1% for 5 minutes, p99 above 5 ms, or a sudden jump in denials after a policy change. I log a sample of denials, and I hash the caller keys in logs.

**Tests:** A concurrency test sends 1,000 parallel calls to a bucket of 100 with a tiny refill rate and expects 100 allows. A property test checks `C + r*T` over random arrival times. A failure test kills one primary under load.

## **Follow-ups:**

1. **Compare the algorithms quickly:** Fixed window is cheapest and leaks at the edges. The sliding log is exact and heavy. The sliding counter is a good estimate with two counters. The token bucket controls burst and rate with two numbers.
2. **Placement:** The gateway stops traffic before backend work. A sidecar covers internal calls. In-process state alone cannot see the fleet.
3. **Refill:** Compute it from the elapsed time at each request.
4. **Atomic step:** One Lua script on one shard reads, decides, writes and sets the expiry.
5. **Central bottleneck:** Shard by key, pipeline calls, cache denies and lease tokens to hot keys.
6. **Redis outage:** Follow the policy of each rule, use local buckets for open rules, and watch the fallback rate.
7. **Dominant key:** Sharding does not help one key. Use the deny cache, then leases with the `G*L` bound, then a split bucket.
8. **Clock disagreement:** Use the shard clock and never let time run backward.
9. **Limit changes:** Use immutable versions, shadow mode, staged rollout and rollback by version.
10. **Regions:** Split the limit by region, and use a home region only for strict global rules.
11. **Monitoring:** Watch the fallback rate, p99 latency, denials per version and hot keys.
12. **Bypass:**
    - Apply limits in layers: API key, account and IP. New keys then share the account limit.
    - Let backends accept traffic only from the gateway.
    - Take the client IP from the trusted proxy hop, and ignore an `X-Forwarded-For` value that the client set.
    - Group IPv6 addresses by /64, because one user can hold a whole block.
    - Remember that many honest users can share one IP address, so keep IP limits loose for signed-in traffic.
13. **Precision:** Protecting capacity needs a stated bound. Billing needs an exact and durable count, so it belongs in another system.

**One more probe, a request that costs more than the bucket holds:** It can never pass, so a wait hint would mislead the client. The script returns -1, and the gateway reports a policy error and does not send a 429.

## **What a strong answer shows at each level:**

These levels are my coaching view. The report names only ICT4.

- **ICT3:** The candidate explains the token bucket, sees the race between servers, and fixes it with an atomic Redis script. The candidate returns 429 with a wait hint.
- **ICT4:** The candidate writes the script with refill, cap, expiry and clock handling. The candidate sizes the cluster with arithmetic, shards by key, handles a hot key, and chooses open or closed per rule.
- **ICT5:** The candidate states numeric bounds for leases, regions and failover. The candidate designs policy rollout and rollback, isolates a failed shard, and asks how much precision the product needs before adding machinery.

**Common mistakes:**

- The candidate says "Redis is single-threaded" but still reads and writes in separate calls.
- The candidate adds shards to fix one hot key.
- The candidate retries a timed-out check and charges the caller twice.
- The candidate claims a hard limit of r per second and forgets the burst.
