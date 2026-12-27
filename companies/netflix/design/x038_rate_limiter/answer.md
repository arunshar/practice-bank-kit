# x038 answer: Rate limiter for an ads service

**Short version:** The gateway calls a small sharded Redis cluster, and one Lua script refills the bucket, decides and writes in a single atomic step. Large shared keys use token leases, so they never overload one shard. Policies and decision summaries travel through Kafka, which stays off the request path. A refused ad request returns an empty ad break, so playback never stops.

**Plan for 60 minutes:** Spend 7 minutes on questions, 6 on scale, 5 on the API and data, 12 on the architecture, 20 on the deep dives, and 10 on failures. Raise atomic updates, key choice and hot keys yourself. Reports about other Netflix design rounds say that some interviewers stay silent about a missing part and still mark it down.

## **Clarify:**

My first question decides which problem this is: "Do you want to limit request traffic, or to limit how often a member sees an ad?" The second one is a frequency cap, which is x029. I then ask these questions and state a default for each.

| Question | Default I would use |
|---|---|
| Who are the callers? | Playback devices, internal services and advertiser API clients. |
| Do we protect capacity, enforce a paid quota, or stop abuse? | We protect capacity and stop abuse. Budgets and billing use a durable ledger. |
| How exact must the limit be? | A small overshoot is fine if I can state its bound. |
| Are short bursts allowed? | Yes, up to the bucket capacity. |
| Do we reject or queue? | We reject. An ad decision that arrives late has no value. |
| Can one request match several limits? | Yes, for example API key, account and endpoint. |
| Is the limit per region or global? | It is per region, with a strict global option. |
| What happens if the limiter is down? | Each rule says so. |

**Limits by path:** One policy cannot serve every ads path, so I separate them early.

| Path | Client key | When over the limit | When Redis is down |
|---|---|---|---|
| Ad decision | device id, then calling service | Return an empty ad break. | Fail open with a local limit. |
| Impression and click events | device id, for flags only | Accept the event and mark it suspicious. | Accept the event. |
| Advertiser API | IP address, then API key, account and endpoint | Return 429 with a wait hint. | Fail open with a local limit. |
| Bulk upload and login | account or IP address | Return 429 with a wait hint. | Fail closed with 503. |

**Not in scope:** Network-level floods belong to the edge network. Budget pacing belongs to the campaign system.

## **Scale:**

These inputs are my assumptions for the largest region. I would confirm them and then benchmark the per-shard figure.

- **Requests:** Ad decisions peak at 300,000 per second, and advertiser calls peak at 5,000 per second. With 100 gateways, each one sees about 3,050 per second.
- **Naive script calls:** A device check and a service check per ad request give 600,000 calls per second. One playback service sends nearly all ad requests, so one key would receive about 300,000 calls per second.
- **Shard capacity:** I assume about 10 microseconds of server time per call. One shard could then do about 100,000 calls per second, and I plan for half of that. The playback key alone needs three times what one shard can do.
- **Script calls with leases:** Each gateway leases 300 service tokens at a time. The service check falls to 300,000 / 300 = 1,000 calls per second. Device checks stay at 300,000. Each advertiser call needs one IP script and one account script, which adds 10,000. The total is 311,000 calls per second.
- **Shards:** 311,000 / 50,000 = 6.2, and 20% headroom gives 7.5. I run 8 primaries, so each sees about 39,000 calls per second. With one replica each, that is 16 nodes.
- **Memory:** 10 million device buckets at about 200 bytes each take 2 GB. Each shard holds about 250 MB.
- **Network:** At about 500 bytes per round trip, the total is about 156 MB per second, or 1.2 Gbit/s.
- **Connections:** With a 1 ms round trip, 311,000 x 0.001 = 311 calls are in flight. That is about 3 per gateway, so small pools with pipelining are enough.

**Conclusion:** CPU per shard sets the cluster size, and memory does not. The shared service key is the first thing that breaks, so leases are part of the base design.

## **API:**

**Decision call (internal, from the gateway to the limiter library):**

```text
check(descriptors, route, cost = 1) -> Decision

descriptors: [{type: "device",  value: "d_91f3"},
              {type: "service", value: "playback"}]
route:       "POST /v1/ad-decisions"

Decision {
  allowed:        bool
  rule_id:        string   // the rule that decided
  limit:          int
  remaining:      int
  retry_after_ms: int
  source:         "central" | "lease" | "deny_cache" | "fallback"
}
```

**Refused advertiser API call:**

```text
HTTP/1.1 429 Too Many Requests
Retry-After: 1
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0

{"error": "rate_limited", "rule": "campaign-write-standard", "retry_after_ms": 12}
```

`Retry-After` takes whole seconds, so I round up and put the exact value in the body. The `X-RateLimit-*` names are a convention, so the API documentation must define them. Clients should add random jitter to their wait, or they will all return at the same moment.

**Refused ad decision:**

```text
HTTP/1.1 200 OK

{"ads": [], "reason": "limited", "retry_after_ms": 1000}
```

The player treats this as an unfilled break and continues the show. A 429 here could start a retry loop on millions of devices. The cost is a lost ad sale, so I count these responses as a business metric.

**Policy admin API:**

```text
PUT  /v1/policies/{rule_id}            create a new version, with If-Match on the old one
POST /v1/policies/{rule_id}/rollout    {version, mode: "shadow" | "enforce", percent}
POST /v1/policies/{rule_id}/rollback   {to_version}
```

## **Data model:**

**Policy (relational database, small and durable):**

| Field | Advertiser example | Device example |
|---|---|---|
| `rule_id`, `version` | `campaign-write-standard`, 17 | `ad-decision-device`, 4 |
| `match` | tier = standard, route = `POST /v1/campaigns` | route = `POST /v1/ad-decisions` |
| `key_type` | `api_key` | `device` |
| `capacity` | 100 tokens | 10 tokens |
| `refill_rate` | 50 tokens per second | 1 token per second |
| `on_deny` | `status_429` | `empty_break` |
| `on_store_failure` | `open_local` | `open_local` |
| `scope` | `regional` | `regional` |
| `mode` | `enforce` | `shadow` |

**Bucket (Redis hash, short-lived):**

```text
key    rl:{adv_42}:campaign-write-standard:k_123
       rl:{dev_91f3}:ad-decision-device
tok    tokens left, as a decimal
ts     time of the last write, in ms
expiry time until the bucket would be full, plus 1 second
```

**Why expiry is safe:** A missing bucket means a full bucket. The expiry fires only after the bucket would have refilled, so deletion loses no information while the policy stays the same. Idle devices cost no memory. If an operator lowers the refill rate, an old expiry can fire early, and the caller gains at most one extra burst.

**Why the braces matter:** Redis Cluster hashes only the text inside the braces. All buckets of one advertiser land on one shard, so one script can check the key, account and endpoint limits together. Device ids spread evenly over the shards.

**Kafka topics:**

| Topic | Message key | Use |
|---|---|---|
| `limiter-policies` (compacted) | `rule_id` | Every gateway reads the whole topic, so it holds the latest version of each rule. |
| `limiter-decisions` | `rule_id` and gateway id | Each gateway sends one summary per rule per second, plus a sample of denials. |

The gateway id in the second key stops one busy rule from filling one partition.

## **Architecture:**

```text
 operators --> Policy service --> policy DB (versions, audit)
                     |
                     v
              Kafka: limiter-policies
                     |
                     v
 devices  --+   +------------------------------+     +-------------------+
 services --+-->|  Gateway (100)               |---->| ad decision       |
 advertisers+   |   1. IP check (before login) |allow| advertiser API    |
                |   2. authenticate            |     | event intake      |
                |   3. match rules (in memory) |     +-------------------+
                |   4. deny cache, then leases |
                |   5. central check           |
                |   6. fallback local bucket   |
                +------+----------------+------+
                       | EVALSHA        | async summaries
                       v                v
          +-----------------------+   Kafka: limiter-decisions
          | Redis Cluster         |     |
          | 8 primaries + replicas|     +--> dashboards and alerts
          +-----------------------+     +--> abuse review
```

**Request path for an ad decision:**

1. The gateway reads the device id and the calling service from a verified token.
2. It finds the matching rules in local memory. No network call happens here.
3. If the local deny cache holds the device, the gateway returns an empty break at once.
4. Otherwise it runs the script for the device bucket on the right shard.
5. If the device passes, it spends one leased service token from local memory.
6. On allow, the request goes to the ad decision service.

A request that passes the device check and then fails the service check has already spent one device token. I accept that small loss, because the two keys live on different shards.

**Where the check runs:**

| Placement | Good | Bad |
|---|---|---|
| In process only | It has no network cost. | Each server sees only its own traffic. |
| Sidecar | It works for internal calls in any language. | There is one more process per host to run. |
| Gateway | It stops bad traffic before backend work. | It misses internal calls that skip the gateway. |
| Separate service | Its logic lives in one place. | It adds a network hop and one more service that can fail. |

I choose a library inside the gateway that talks directly to Redis. I would add a sidecar later for internal calls that skip the gateway.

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

**If the contract says "N per minute":** I keep one counter for the current window and one for the previous window. The same kind of script reads both, computes the estimate and increments only on allow.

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

if tokens + 0.000001 < cost then              -- forgives float rounding
  local wait_ms = math.ceil((cost - tokens) * 1000 / rate)
  return {0, math.floor(tokens), wait_ms}     -- a deny writes nothing
end

tokens = math.max(0, tokens - cost)
redis.call('HSET', KEYS[1], 'tok', string.format('%.6f', tokens),
                            'ts',  string.format('%.0f', now))
redis.call('PEXPIRE', KEYS[1], math.ceil((cap - tokens) * 1000 / rate) + 1000)
return {1, math.floor(tokens), 0}
```

**Details that an interviewer may probe:**

- **Denies:** A deny writes nothing. The old state still gives the right answer later, because the refill is computed from `ts`. A flood of rejected calls therefore creates no replication traffic.
- **Number types:** Redis cuts the decimals off Lua numbers in a reply, so the script floors `remaining` itself and returns the wait in milliseconds.
- **Rounding:** A caller that waits exactly as long as the hint says can hold 0.9999999 tokens because of floating point. The tiny margin of one millionth lets that call pass, and the total error is only about one millionth of a token per request.
- **Clock:** The script uses the shard's clock, so all gateways share one clock for a key. Calling `TIME` before a write is safe when Redis replicates the effects of a script. That has been the default since Redis 5.
- **Script loading:** The gateway calls `EVALSHA`, which sends a short hash in place of the script. A restarted or promoted node may not know the script, so the client handles `NOSCRIPT` by sending the full text with `EVAL`.
- **Script length:** The script blocks its whole shard while it runs, so it has no loops over data.
- **No rollback:** Atomic does not mean rolled back. If a script fails halfway, its earlier writes stay. I validate the arguments first and write only at the end.

**Several limits in one request:** The script takes several bucket keys that share a hash tag. The first pass computes every bucket and stops if any would deny. The second pass charges all of them. A refused advertiser call then spends nothing in any of its account buckets.

**Alternatives to the script:**

- `INCR` with `EXPIRE` suits a fixed window. The two commands must run in one `MULTI` block or script, because a crash between them leaves a counter that never expires.
- `WATCH` with `MULTI` is an optimistic approach. It retries under contention, so it is slowest on the hot keys that matter most.

### 4. Timeouts and retries

The gateway gives the check 10 ms and does not retry. After a timeout the script may already have run, so a retry could charge the caller twice. The gateway uses the fallback decision and counts it in a metric.

### 5. Hot keys

One key lives on one shard, so more shards do not help it.

**Step 1, token leases for large legal callers:** A gateway takes a batch of tokens from the central bucket and spends them locally. The playback service has a limit of 400,000 per second, and each lease holds 300 tokens. At 3,000 requests per second, one gateway uses a lease in about 100 ms. The shard sees 1,000 calls per second in place of 300,000.

- **Bound:** Every leased token was already charged centrally, so no tokens are invented. A window of T seconds admits at most `C + r*T + G*L`, where G is the number of gateways and L is the lease size. This assumes that a gateway holds one lease per key at a time. Here `G*L` is 100 x 300 = 30,000 tokens, or 7.5% of one second's limit.
- **Refresh:** The gateway asks for the next lease in the background when 20% is left, so no request waits for it. The bound then uses the tokens that a gateway can hold at once, which is 1.2 leases, or 36,000 tokens in total.
- **Expiry:** A lease lasts 200 ms, and unused tokens are dropped. The error then falls on the strict side.
- **Small limits:** Leases do not suit a limit of 10 per second, because one gateway would hold every token. I turn leases on only for rules above a traffic threshold.

**Step 2, deny cache for abusive callers:** After a deny, the script says how long the wait is, and the gateway rejects that key locally until then. Suppose a broken device sends 5,000 requests per second against a refill of 1 per second. The wait is up to 1 second, so 100 gateways make about 100 script calls per second in place of 5,000.

**Step 3, split the bucket:** If leases are still not enough, I split the key into N buckets on different shards, each with 1/N of the capacity and rate. A caller can then be denied while another part still has tokens.

### 6. Live event ad breaks

Per-device limits do not help here, because each device sends one honest request. Suppose 3 million viewers reach the same break within one second. That is 3,000,000 requests per second against a planned peak of 300,000.

1. **Spread the load first:** The player asks for its ads early, at a random moment in the 60 seconds before the break. The rate falls to 3,000,000 / 60 = 50,000 per second.
2. **Reserve capacity:** Suppose the ad decision service can handle 500,000 requests per second. Playback gets 400,000, and all other callers share 100,000. A forecast job can then never starve playback.
3. **Shed the rest:** Requests above the limit get an empty break or a cached default ad that needs no decision.

A limiter alone would refuse most of the viewers and lose the ad sales, so the early request matters more than the limit.

### 7. What Kafka does here

- **Policies:** A compacted topic carries rule versions to every gateway. Each gateway reads all partitions without sharing a consumer group, because each one needs every rule.
- **Decision summaries:** Gateways send counts in the background with a bounded local buffer. If Kafka is slow, the gateway drops summaries and never blocks a request.
- **No counting for live limits:** A stream job that counts requests runs behind the traffic. With a lag of 2 seconds, a caller at 10,000 per second sends 20,000 more requests before the block arrives. That delay is acceptable for a daily quota and wrong for a per-second limit.

### 8. Clocks

The script uses the shard clock, which removes disagreement among gateways. One case remains, which is a failover to a replica whose clock differs.

- **The new clock is behind:** `max(now, ts)` treats the elapsed time as zero, so the bucket refills late by the size of the gap.
- **The new clock is ahead by d seconds:** The caller gains at most `d * r` extra tokens, capped at the capacity.

### 9. Policy changes

- **Versions:** Policies are immutable versions. A gateway keeps the last good set on disk, so a policy or Kafka outage stops changes and does not stop traffic.
- **Shadow first:** A new rule records what it would have denied. I compare that with the live rule, then enforce for 1%, 10% and 100% of keys.
- **Guardrails:** The service rejects a zero rate and a cost above the capacity. A large cut to a limit needs a second approval.
- **Rollback:** Undo means pointing at the old version, and gateways receive it in seconds.

### 10. Regions

| Option | Added latency | Accuracy | When a region is cut off |
|---|---|---|---|
| Full limit in every region | none | up to 3 times the limit with 3 regions | Each region works alone. |
| Limit split by region | none | shares sum to the global limit | A busy region may deny while others have spare tokens. |
| Home region per key | one cross-region round trip, often 50 to 150 ms | the bucket bound holds globally | Remote callers need the fallback. |

Device and service rules use a regional limit, because they protect regional capacity. Account rules split the limit by region, and a job moves the shares every few seconds. It lowers one share before it raises another. Strict global rules use a home region, and I keep those for rare actions such as starting a bulk upload.

## **Trade-offs:**

- **Token bucket or sliding window:** I accept bursts to get two numbers per key and O(1) work. I would switch to a sliding counter if advertisers have a contract for "N per minute".
- **Accuracy or speed:** Leases trade a stated overshoot for 300 times fewer calls on the largest key.
- **Revenue or protection:** A strict device limit stops abuse, but every false denial loses an ad sale. I start loose, run in shadow mode, and tighten from data.
- **Shared or separate clusters:** One Redis cluster is simple. I would give the advertiser API its own small cluster if its bulk traffic ever slowed ad decisions.
- **Redis or a durable database:** Redis can lose the last few writes in a failover. The worst result is some returned tokens, so speed wins here. Money needs the durable ledger.
- **Gateway library or service:** The library saves a hop, but a logic change needs a gateway deploy. Policies are data, so most changes need no deploy.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| One shard is slow or down | Its keys time out at 10 ms. | A circuit breaker opens for that shard only, and its keys use the fallback. |
| A primary fails over | Replication is asynchronous, so the last writes may be lost. | Some tokens come back. If all state is lost, each caller gains at most one extra burst of C. |
| All of Redis is down | No central decision is possible. | Rules marked `open_local` use local buckets. Rules marked `closed` return 503. |
| Kafka is down | Policy changes and summaries stop. | Gateways keep the last rules, and decisions continue. |
| One key dominates | One shard runs hot. | Use leases, then the deny cache, then a split bucket. |
| A bad policy ships | Good callers are refused and ad fill drops. | The rollout stops on a jump in denials, and we roll back. |
| Redis recovers | Every gateway returns at once. | The circuit breaker lets a small share through first. |

**Fallback math:** Each gateway enforces `limit / 100`, which assumes that the load balancer spreads callers evenly. The playback limit of 400,000 becomes 4,000 per gateway, and each gateway sees about 3,000. A device capacity of 10 would become 0.1, so I use a minimum of 1 token. Device limits are then loose during an outage, because 100 gateways can admit 100 first requests from one device. The service limit still protects the backend.

**Open or closed:** I fail closed where a wrong allow is worse than an outage, such as login attempts and bulk uploads. Ad decisions fail open with a local limit, because a limiter outage should not stop ad delivery.

**Metrics:**

- Allows and denies per rule and version, with shadow denials counted apart.
- Empty breaks caused by the limiter, and the estimated ad sales lost.
- Script latency at p50, p99 and p99.9 per shard, plus timeouts.
- Fallback rate by rule. This should be close to zero.
- CPU per shard, and the hottest keys from a sampled counter.
- Lease tokens granted, spent and dropped.
- Policy version lag across gateways.

**Alerts:** I page on a fallback rate above 1% for 5 minutes, p99 above 5 ms, or a sudden jump in denials after a policy change. I hash device and account ids in logs.

**Tests:** A concurrency test sends 1,000 parallel calls to a bucket of 100 with a tiny refill rate and expects 100 allows. A property test checks `C + r*T` over random arrival times. A load test holds 311,000 script calls per second and then kills one primary.

## **Follow-ups:**

The numbers match the list in `question.md`.

1. **Compare the algorithms:** Fixed window is cheapest and leaks at the edges. The sliding log is exact and heavy. The sliding counter is a good estimate with two counters. The token bucket controls burst and rate with two numbers.
2. **Limiter or frequency cap:** The limiter counts requests per caller over seconds, and it protects servers. A frequency cap counts impressions per member and campaign over hours or days, and it protects the member. A cap is checked for many candidate ads per request, and it charges after the ad is shown.
3. **Refused device:** It gets a normal response with an empty ad list, so the show continues. It does not retry before the wait hint.
4. **Impression and click events:** I do not reject them, because a lost event breaks billing and reports. I mark suspicious devices, and the later deduplication and fraud steps decide.
5. **Atomic step:** One Lua script on one shard reads, decides, writes and sets the expiry.
6. **Redis outage:** Follow the policy of each rule, use local buckets for open rules, and watch the fallback rate.
7. **Dominant key:** Sharding does not help one key. Use leases with the `G*L` bound, then the deny cache for abusers, then a split bucket.
8. **Kafka:** It carries policies and decision summaries. It does not count live limits, because the lag would admit too much traffic.
9. **Live event:** Ask for ads early at random times, reserve capacity for playback, and serve an empty or default break above the limit.
10. **Outside bidders:** I reuse the same bucket with the bidder id as the key, inside the ad decision service. With 300,000 requests per second and a bidder limit of 50,000, about 1 request in 6 may go to that bidder. A refusal skips that bidder and does not fail the ad request. I would pick the requests that match the bidder's interests first. A plain bucket would only favor the requests that arrive first.
11. **Limit changes:** Use immutable versions, shadow mode, staged rollout and rollback by version.
12. **Regions:** Capacity rules are regional. Account rules split the limit by region, and only strict rare actions use a home region.
13. **Bypass:**
    - Apply limits in layers, so that new API keys still share the account limit.
    - Take the device id from a signed token, because a client can invent a plain id.
    - Let backends accept traffic only from the gateway.
    - Take the client IP from the trusted proxy hop, and ignore a forwarded address that the client set.
    - Keep IP limits loose for signed-in traffic, because many homes can share one address.
14. **Monitoring and tests:** Watch the fallback rate, p99 latency, denials per version, empty breaks and hot keys. Test the race, the admission bound and a failover under load.

## **What a strong answer shows at each level:**

These levels are my coaching view. The guide names no level for this question.

- **L4:** The candidate explains the token bucket, sees the race between servers, and fixes it with an atomic Redis script. The candidate picks a sensible client key and returns 429 with a wait hint.
- **L5:** The candidate asks whether "limiter" means a frequency cap. The candidate sizes the cluster with arithmetic, finds the hot service key, and chooses open or closed per path. The script handles refill, cap, expiry and clocks.
- **L6:** The candidate states numeric bounds for leases and outages. The candidate treats ad decisions, tracking events and advertiser calls differently, and links denials to lost ad sales. The candidate also handles a live event break and a safe policy rollout without being asked.

**Common mistakes:**

- The candidate designs a frequency cap without checking the question, or the reverse.
- The candidate says "Redis is single-threaded" but still reads and writes in separate calls.
- The candidate adds shards to fix one hot key.
- The candidate puts Kafka on the request path to count live traffic.
- The candidate drops impression events and breaks billing.
- The candidate recites a prepared template. The guide lists AI-prepared templates as a keyword for this row, so tie each choice to the ads paths.
