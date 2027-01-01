# i038 answer: Design a distributed rate limiter per API key

**Short version:** Each API key maps to one Redis shard. One Lua script on that shard reads the shard clock, checks the count for the current minute and increments it in a single atomic step. Gateways remember a denial until the minute ends, so an abusive key costs almost nothing. Very large quotas use token leases, which keep the global bound because every token is charged before a host may spend it.

**Plan for 60 minutes:** Spend 5 minutes on questions, 5 on scale and the API, 10 on the algorithm, 10 on the architecture, 20 on the script and hot keys, and 10 on failures. Some onsite rounds last 45 minutes. In that case, shorten the scale and API parts.

## **Clarify:**

| Question | Default I would use |
|---|---|
| Must the limit be strict, or is a small excess fine? | Strict, with an approximate mode per key. |
| Does "per minute" mean a clock minute or any 60 seconds in a row? | A clock minute. I will name the edge burst and show the other version. |
| What happens when Redis is down? | Fail open with a small local share. Keys whose policy says `closed` get 503. |
| Is this for protection or for billing? | Protection and fair use. Billing has its own ledger. |
| How large are the largest quotas? | Most are near 1000 per minute. A few partners have millions. |
| Do all requests cost the same? | They cost 1 unless the policy says more. |

The first question matters most. A strict limit needs one place that decides, or tokens that such a place handed out. An approximate limit can use local counters.

## **Scale:**

These inputs are my assumptions. I would confirm them and benchmark the per-shard rate.

- **Requests:** 500,000 per second over 100 gateways gives 5,000 per second on each gateway.
- **Average use:** 500,000 x 60 / 1,000,000 keys = 30 requests per minute per key. Most keys are far below 1000.
- **Shards:** Each request makes one script call. I plan for 50,000 calls per second per primary, so I need 500,000 / 50,000 = 10 primaries. I choose 16, which gives about 31,000 calls per second each. With one replica per primary, that is 32 nodes.
- **Memory:** 1,000,000 keys at about 150 bytes is 150 MB, or about 9 MB per shard.
- **Network:** 500,000 x 500 bytes = 250 MB per second, or 2 Gbit/s. Each shard carries 125 Mbit/s.
- **Calls in flight:** With a 1 ms round trip, 500,000 x 0.001 = 500 calls are open at once, or 5 per gateway.

**Conclusion:** Script calls set the cluster size, and memory does not. The hard case is one key that sends more traffic than one shard can serve.

## **API:**

**Internal call from the gateway to the limiter library:**

```text
check(api_key_id, route, cost = 1) -> Decision

Decision {
  allowed:     bool
  limit:       int
  remaining:   int
  reset_ms:    int                               // time until the next minute
  source:      "central" | "lease" | "deny_cache" | "fallback"
}
```

**Reply to a rejected client:**

```text
HTTP/1.1 429 Too Many Requests
Retry-After: 19
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 19

{"error": "rate_limited", "limit": 1000, "window": "minute", "retry_after_ms": 18800}
```

- **Retry-After:** The header takes whole seconds, so I round up. A value that is rounded down would invite one more rejected call.
- **Relative time:** I send seconds to wait and no clock time. A client with a wrong clock can still obey it.
- **Header names:** The `X-RateLimit-*` names are a convention, so the API documentation must define them.
- **Client duty:** Clients should add random jitter, or many of them return in the same instant.
- **503 is different:** If the limiter is down and the key fails closed, I return 503. The client did not exceed its quota.

## **Data model:**

**Policy (relational database, cached in every gateway):**

| Field | Example |
|---|---|
| `policy_id`, `version` | `partner-default`, 12 |
| `limit`, `window_ms` | 1000, 60000 |
| `mode` | `strict` or `approximate` |
| `on_store_failure` | `local_share` or `closed` |
| `lease_size` | 0 means that leases are off |

**Counter (Redis hash, one per API key):**

```text
key   rl:{k_123}:60000  internal id (never the secret key itself), then window_ms
win   number of the current minute
cnt   requests admitted, or tokens granted, in that minute
TTL   time to the end of the minute, plus 1 second
```

**Why the minute is a field:** The logical key is `(api_key, window)`. The script gets the minute from the shard clock, but Redis Cluster expects the caller to declare every key name in advance. A fixed key name with a `win` field satisfies both. It also keeps one record per API key.

**Why the window length is in the name:** Minute numbers mean something only for one window length. Suppose a policy moves from 1-second to 60-second windows under the same name. The stored window number would then look far in the future, the script would never move back from it, and the key could stay blocked for years. A new name starts a clean record. The first window after such a change may admit up to one extra quota.

## **Architecture:**

```text
 operators --> Policy service --> policy DB
                     |
                     | push new versions, poll every 30 s as backup
                     v
 client --> LB --> +---------------------------+  allow   +----------+
                   | Gateway (100 hosts)       | -------> | API      |
                   |  1. validate API key      |          | servers  |
                   |  2. find policy (memory)  |          +----------+
                   |  3. deny cache            |
                   |  4. leased tokens         |
                   |  5. central check         |
                   |  6. fallback local share  |
                   +-----+----------------+----+
                         | EVALSHA        | async counters
                         v                v
                 +----------------+   +--------------------+
                 | Redis Cluster  |   | metrics and alerts |
                 | 16 primaries   |   +--------------------+
                 | + 16 replicas  |
                 +----------------+
```

**Request path:**

1. The gateway validates the key and finds the policy in local memory.
2. If the deny cache says that the key is out of quota for this minute, the gateway replies 429 at once.
3. If the gateway holds leased tokens for the key, it spends one.
4. Otherwise it runs the script on the shard that owns the key.
5. The gateway forwards the request or replies 429.

**Placement:** I put the limiter in a library inside the gateway. It stops traffic before the API servers do any work, and it adds one network hop to Redis. A separate limiter service would add a second hop and one more part that can fail.

**Central or decentralized state:**

| State | Accuracy | Latency | When the store fails |
|---|---|---|---|
| Counter on one Redis shard | strict | one round trip | A policy decides. |
| Leased tokens on hosts | strict, but some tokens go unused | local for most requests | Hosts spend what they hold. |
| Local counters with periodic sync | approximate | local | Hosts keep going alone. |

I use the first by default, the second for the largest quotas and the third only for approximate keys.

## **Deep dives:**

### 1. Token bucket or sliding window

**The 90-second answer:** A token bucket stores two numbers, which are the tokens left and the last update time. It refills at a steady rate `r` and holds at most `C` tokens. It suits services that welcome a short burst but need a steady average. A sliding window counter also stores two numbers, which are the counts of this minute and the last one. It weights the old count by how much of that minute is still in view. It suits a promise written as "N per minute". The token bucket gives direct control over the burst. The sliding counter follows the written quota more closely, but it is an estimate.

| Algorithm | State per key | Most it can admit in any 60 s for a quota of 1000 |
|---|---|---|
| Fixed clock minute | 1 count and the minute | 2000, across the edge of two minutes |
| Sliding counter | 2 counts | just under 2000 in the worst case, and close to 1000 for even traffic |
| Sliding log | up to 1000 timestamps | exactly 1000 |
| Token bucket, C = 1000, r = 1000/60 | 2 numbers | about 2000, from the bound C + 60r |
| Token bucket, C = 250, r = 12.5 | 2 numbers | 1000, because 250 + 60 x 12.5 = 1000 |

**Sliding counter example:** The last minute had 800 requests and this one has 300. We are 25% into the minute, so the estimate is 800 x 0.75 + 300 = 900.

**Its worst case:** Suppose all 1000 requests of the last minute came in its final millisecond. The estimate fades that burst as if it had been spread evenly. New requests pass while the whole burst is still less than 60 seconds old. Near the end of the minute, the true 60-second total is almost 2000.

**My choice:** I start with the fixed clock minute. It is strict for the contract that we agreed, it is easy to explain to customers, and it gives an exact `Retry-After`. Its weakness is the edge burst, and I would say so before the interviewer does. If the quota must hold for any 60 seconds, I use the log in section 3. If the goal is to protect a backend from bursts, I add a token bucket with a small capacity.

### 2. The atomic script

Two gateways must not both read 999 and both allow. Redis runs one script at a time on a shard, so nothing can run between the check and the increment.

```lua
-- KEYS[1] = counter hash   ARGV = limit, window_ms, cost
local limit  = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local cost   = tonumber(ARGV[3])
if window <= 0 or cost <= 0 or cost > limit then
  return {-1, 0, 0}                             -- can never pass: a policy error
end

local t   = redis.call('TIME')                  -- the shard's clock
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
local win = math.floor(now / window)

local s   = redis.call('HMGET', KEYS[1], 'win', 'cnt')
local cur = tonumber(s[1]) or win
local cnt = tonumber(s[2]) or 0
if cur < win then
  cnt = 0                                       -- a new minute has started
else
  win = cur                                     -- never move back to an old minute
end

local reset_ms = (win + 1) * window - now
if cnt + cost > limit then
  return {0, math.max(0, limit - cnt), reset_ms}   -- a deny writes nothing
end

redis.call('HSET', KEYS[1], 'win', string.format('%.0f', win), 'cnt', cnt + cost)
redis.call('PEXPIRE', KEYS[1], reset_ms + 1000)
return {1, limit - cnt - cost, reset_ms}
```

**Points to explain aloud:**

- **Expiry:** The record lives until one second after its minute ends. Losing it after that is harmless, because a missing record and an old record both mean a count of zero. Idle keys therefore free their memory.
- **Expiry in the same script:** With separate `INCR` and `EXPIRE` commands, a crash between them leaves a counter that never expires.
- **Denies:** A deny writes nothing, so a flood of rejected calls creates no replication traffic.
- **Speed:** The script does O(1) work and has no loop. A long script would block every key on the shard.
- **Script loading:** The gateway sends the script's hash with `EVALSHA`. A new primary may not know the hash, so the client handles `NOSCRIPT` by sending the full text.
- **Timeout:** The gateway waits 10 ms and does not retry. The script may already have run, and a retry would charge the client twice.

### 3. A strict limit over any 60 seconds

The rule is simple. A request may pass only if the 1000th most recent admitted request is at least 60 seconds old. I keep a Redis list with the times of the last 1000 admitted requests, oldest first.

```lua
-- KEYS[1] = list of times   ARGV = limit, window_ms, cost (checked: 0 < cost <= limit)
-- now comes from TIME, as before, and is raised to the newest stored time if needed
local len  = redis.call('LLEN', KEYS[1])
local over = len + cost - limit
if over > 0 then
  local ts = tonumber(redis.call('LINDEX', KEYS[1], over - 1))
  if ts > now - window then return {0, ts + window - now} end
end
for _ = 1, cost do redis.call('RPUSH', KEYS[1], string.format('%.0f', now)) end
redis.call('LTRIM', KEYS[1], -limit, -1)
redis.call('PEXPIRE', KEYS[1], window + 1000)
return {1, 0}
```

**Cost:** At about 10 bytes per entry, a key that uses its full quota needs about 10 KB. The script trims the list by count and not by age, so a steady key below its quota can also hold 1000 entries, most of them older than one minute. With 1 million active keys, the worst case is 1 billion entries. That is about 10 GB plus overhead per key, or about 625 MB on each of 16 shards, so the log is still affordable at this quota. It is a poor fit for a quota of millions.

### 4. Clock skew

- **Between gateways:** Gateway clocks never decide which minute it is. Only the shard's clock does, and each key has one shard. Two gateways therefore cannot disagree about the minute.
- **On the gateway:** The gateway receives `reset_ms`, which is a duration. It measures that duration with a monotonic clock, which does not jump when the wall clock is corrected.
- **After a failover:** The new primary may have a different clock. If it is behind, the script stays in the stored minute, so nobody gets a fresh quota early. If it is ahead by `d` seconds, the next minute starts up to `d` seconds early. I run time sync on all nodes and alert when the offset passes 100 ms.

### 5. A hot key, still strict

More shards do not help one key, because one shard owns it. There are two different cases.

**Case A, a key far above its quota:** A key with a quota of 1000 sends 50,000 requests per second. After a deny, the gateway stores "denied until the minute ends" and rejects the key locally. This is exact when the cost is 1 and the key has no leases, because its count then never falls within a minute. A key with leases can get tokens back, so its denial should be cached only briefly. A new policy version clears the cached denial. The shard sees about 1000 admitted calls, one deny from each of the 100 gateways, and the few calls that were in flight. It does not see the 3 million calls of that minute.

**Case B, a key with a very large quota:** A partner has a quota of 6 million per minute, which is 100,000 per second. The deny cache does not help, because the requests are legal. I use one of these options.

- **Dedicated owner:** The key gets its own shard. This works up to the limit of one shard, which is 50,000 calls per second in my plan. It is not enough here.
- **Batching through the owner:** Each gateway groups the requests that wait at the same moment and asks for `cost = n` in one call. A 2 ms batch over 100 gateways gives at most 50,000 calls per second, and each request waits up to 2 ms more. If the group does not fit, the script must grant a part of it.
- **Token leases:** Each gateway takes a block of tokens in one call and spends them locally. With blocks of 500 tokens, 100,000 requests per second need 200 calls per second. I choose this one.

### 6. Why random subkeys are not strict

The idea is to split one counter into N subkeys, write to a random one, and add them all up before each decision. This counterexample breaks it.

| Step | Request X | Request Y | True total |
|---|---|---|---|
| 1 | It reads all subkeys and gets 999. | | 999 |
| 2 | | It reads all subkeys and gets 999. | 999 |
| 3 | 999 + 1 is within 1000, so it adds 1 to subkey 2. | | 1000 |
| 4 | | 999 + 1 is within 1000, so it adds 1 to subkey 7. | 1001 |

The sum and the write are not one atomic step, because the subkeys live on different shards. With `M` requests in flight, the total can reach 999 + M. A strict version gives each subkey its own cap of 1000/N. That version can deny a request while another subkey still has room.

### 7. Token leases and the proof

**Rules:**

1. The owner is the shard that holds the key. It adds a block to `cnt` before it hands the block out, and `cnt` never passes the limit.
2. A host spends each token at most once.
3. A lease ends with its minute. The host starts its timer before it sends the lease request, and it uses the `reset_ms` from the reply. Its deadline is therefore never later than the owner's, as long as the two clocks run at the same speed. A small safety margin covers drift.
4. The owner never takes a lease back on its own. Only the host may return unused tokens, and it stops spending them first. Each return carries the lease id and the minute, and the owner accepts it once and only in that minute.

**Claim:** The fleet admits at most 1000 requests in each minute.

**Proof:** Every admitted request spends one granted token of that minute, by rules 2 and 3. So the number admitted plus the number still unspent is at most `cnt`. By rule 1, `cnt` is at most 1000. A return lowers both sides by the same amount, by rule 4. A crash destroys unspent tokens and does not lower `cnt`. The bound therefore holds after every event.

**The 1000-token example with four hosts (constructed numbers):**

| Event | A | B | C | D | Granted | Most that can be admitted |
|---|---|---|---|---|---|---|
| Each host takes 250 | 250 | 250 | 250 | 250 | 1000 | 1000 |
| A spends 180 and crashes | 180 spent, 70 lost | 250 | 250 | 250 | 1000 | 180 + 750 = 930 |
| Wrong fix: the owner gives A's 250 to a new host E | 180 spent | 250 | 250 | 250 | 1250 | 180 + 750 + 250 = 1180 |

The owner cannot know how many tokens A spent, so it must count all 250 as spent until the minute ends. The price is 70 requests that the client was entitled to.

**Lowering that price:** I use small blocks. With blocks of 25, a crash loses at most 25 tokens for each host, and 1000 tokens need 40 grants. If fewer tokens remain than the block size, the owner grants what is left. The grant script therefore differs from the script in section 2, which allows all of the cost or none of it. A quota of 1000 over 100 gateways does not suit leases at all, because each host would hold only 10. Those keys use the central check.

### 8. The approximate mode

Hosts count locally and send their counts to Redis every `S` seconds. No sync interval makes this strict, because hosts are blind between syncs. I would state the excess as a number.

- **Without a local cap:** The excess is at most the traffic that arrives while the hosts are blind. A key that sends 2,000 per second with `S` = 1 second can go about 2,000 over.
- **With a local cap:** Each host may admit at most `q` requests between syncs, and it stops at the cap until a sync succeeds. The excess is then at most `hosts x q`. For 100 hosts and `q` = 2, that is 200 requests, or 20% of a quota of 1000.

## **Trade-offs:**

- **Clock minute or any 60 seconds:** The clock minute needs one count but allows 2000 requests around an edge. The log is exact but stores up to 1000 times per key.
- **Strict or available:** A strict limit must refuse requests when its owner cannot be reached. An approximate limit can keep serving.
- **Central call or lease:** The central call uses every token and costs 1 ms. A lease removes most calls but can leave tokens unused.
- **Block size:** Large blocks mean fewer calls and more stranded tokens. I set the size from the key's recent rate.
- **Redis or a consensus store:** Redis copies writes to replicas after it answers, so a failover can lose recent counts. A store that commits by majority vote closes that gap, but each check costs more. I would use it only for a small set of keys whose limit must survive any single failure.
- **Same reset for all keys:** All clock-minute quotas reset together, and that can cause a wave of retries. I can shift each key's minute by an offset from its hash. The `X-RateLimit-Reset` header still tells the client the right time.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Redis or one shard is down | Checks time out at 10 ms. | A circuit breaker opens for that shard only. Its keys use their failure policy. |
| A primary fails over | The last few increments may be lost, so a key can pass its limit. | Keys that fail closed are denied on that shard until the next minute starts. Other keys accept the small excess. |
| A gateway crashes | Its unspent leased tokens are lost for that minute. | The bound holds. Small blocks limit the loss. |
| The network splits | An old primary may keep serving some gateways. | It stops taking writes when it sees no replica (`min-replicas-to-write`). A short overlap is still possible. |
| A bad policy ships | Good clients get 429. | Policies have versions, run in shadow mode first, and roll back by version. |
| Redis returns | Every gateway reconnects at once. | The breaker lets a small share of calls through first. |

**Strictness has a limit here:** The Redis design is strict while the primary stays up. Denying keys for the rest of the minute makes a failover much safer, but it is not a full proof. I would tell the interviewer this and name the consensus store as the stronger choice.

**Fail open with a local share:** Each gateway admits at most `1000 / 100 = 10` requests per minute for the key. The fleet then stays within 1000 in every full minute of the outage, as long as the gateway clocks agree. Without the shard clock, a small offset between gateways can move a few requests into the neighboring minute. The first minute can reach almost 2000, because the key may have used its quota before Redis failed. The divisor must be the largest number of gateways that can run. A client whose traffic reaches only a few hosts gets much less than its quota, and I accept that during an outage.

**Fail closed:** Keys with the `closed` policy get 503. I choose this when one extra request costs more than a refused one, as with paid compute.

**Metrics:**

- I count allows and denies by policy version, with a separate count for shadow mode.
- I count decisions by source: central, lease, deny cache and fallback.
- I count fail-open allows and fail-closed refusals separately, because they hurt different people.
- I track script latency at p50 and p99, timeouts, and CPU for each shard.
- I track tokens granted, spent, returned and lost.
- I track the clock offset of each Redis node.

**Alerts:** The on-call engineer is paged when fallback decisions pass 1% for 5 minutes or when p99 passes 5 ms. A sudden rise in denies after a policy change also pages. The alert names the active failure policy, so the engineer knows whether clients are being refused or let through.

**Audit:** An offline job adds up admitted requests per key and minute from the access logs. It reports any strict key above its limit. This is the only check that tests the whole system from the outside.

**Tests:** I send 5,000 parallel calls from many hosts within one minute and expect exactly 1000 allows. I kill a host that holds a lease and check the same bound. I also stop Redis under load and compare the behavior with the policy.

## **Follow-ups:**

1. **Token bucket or sliding window:** The bucket controls the burst, and the sliding counter follows the written quota. See deep dive 1 for the 90-second version.
2. **Script and expiry:** One script reads the clock, checks, increments and sets the expiry. A missing record means zero.
3. **Hot key:** Use the deny cache when the key is over its quota. Use leases or batching when the quota itself is huge.
4. **Random subkeys:** Two requests can both read 999 and write to different subkeys, which gives 1001.
5. **Host failure with leases:** The owner charges tokens before it grants them and never takes them back from a dead host. The bound holds, and some tokens are lost.
6. **Redis down:** The key's policy decides. The default is a local share of 10 per gateway, and keys with the `closed` policy get 503. The fallback metric pages the on-call engineer.
7. **Periodic sync:** The excess is at most the traffic during the blind time, or `hosts x q` with a local cap.

**More probes to expect:**

- **A limit is lowered in mid-minute:** The script takes the limit as an argument, so the next central check uses it. Tokens that were already leased may still be spent, so the full effect arrives with the next minute.
- **A client creates many keys:** I add a second counter for the account. Both keys carry the account id inside the braces, so one script can check both and charge both or neither.
- **Several regions:** I give each region a fixed part of the quota, and the parts add up to 1000. This is the lease idea with regions in place of hosts. A region that needs more must get it from another region that gives it up first.
- **An ML inference API:** Requests differ greatly in cost, so I set `cost` from the expected compute, such as the number of items to score. The deny cache must then remember the denied cost, because a cheaper request might still fit.

## **What a strong answer shows at each level:**

The reports give no level, so these bands are my coaching view.

- **Mid level:** The candidate compares two algorithms, sees the race between hosts, and fixes it with one atomic script. The candidate returns 429 with a correct `Retry-After`.
- **Senior:** The candidate asks whether the limit is strict before drawing anything. The candidate states the edge burst, uses the shard clock, separates the two kinds of hot key, and picks a failure policy with an alert.
- **Staff:** The candidate proves the lease bound under a crash and gives the excess of every approximate mode as a number. The candidate admits that a Redis failover can break strictness, and names what it costs to fix that.

**Common mistakes:**

- The candidate presents random subkeys as a strict fix for a hot key.
- The candidate syncs local counters every second and still calls the limit strict.
- The candidate gives a dead host's lease to another host within the same minute.
- The candidate says that a bucket of 1000 with a refill of 1000 per minute admits at most 1000 in a minute.
- The candidate uses the gateway's clock to choose the window.
