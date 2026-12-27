# t031 answer: Network throttling for serving infrastructure

**Short version:** Three layers work at three speeds. A shared token bucket holds each user to a limit. A controller splits the fleet's capacity by class and by user about once per second. Each backend limits its own requests in flight, so it stays healthy when the first two layers are late or down.

**A plan for a 60-minute round:** I would spend 5 minutes on questions, 5 on scale, 5 on the API and data model, 10 on the diagram and the request path, 25 on deep dives, and 10 on failures and follow-ups. The source does not show the round length, so ask for it.

## **Clarify:**

I would ask these questions and state a default for each.

| Question | Default I would use |
|---|---|
| Do we limit requests, bytes or both? | Both, plus requests in flight. |
| What are we protecting? | The backends first, then fairness between users. Billing is separate. |
| Who comes first, internal or external? | Each class has a guaranteed share, and external interactive traffic has the largest. |
| Is all internal traffic equal? | No. A call made for a waiting customer differs from a backfill. |
| How exact must limits be? | A known overshoot is fine for users. The backend limit is hard. |
| Do we reject or delay? | We reject requests early, and we slow down large response streams. |
| What if the limiter fails? | Traffic continues under local limits. |

**Point to make early:** The four reported areas are different problems. A user limit is a contract. A global limit protects capacity. Fairness decides who gets the capacity. Overload protection keeps the machines useful when all the estimates are wrong.

## **Scale:**

These inputs are my assumptions, so I would confirm them.

- **Backend capacity:** 500 backends x 20 slots = 10,000 requests at once. At 40 ms each, that is 10,000 / 0.040 = 250,000 requests per second.
- **Global limit:** I admit at most 90% of that, or 225,000 per second. Normal peak demand is 200,000, so the fleet is 80% busy at peak.
- **Oversubscription:** 500,000 users with a limit of 50 per second could ask for 25 million per second. That is about 111 times the global limit, so user limits alone cannot protect the fleet.
- **Gateways:** 200,000 / 40 = 5,000 requests per second each.
- **Bandwidth:** With 20 KB responses, 200,000 x 20 KB = 4 GB per second, or 32 Gbit/s. Each gateway carries 0.8 Gbit/s.
- **Why bytes matter:** A 5 MB response is 40 Mbit. On a 10 Gbit/s network card, 250 of them per second fill the link. That is only 5% of a gateway's normal request rate.
- **User checks:** One script call per request is 200,000 calls per second. About 10% of requests need a later correction, which adds 20,000. I plan for 50,000 calls per second per Redis primary, so the minimum is 220,000 / 50,000 = 5 primaries after rounding up. I run 6, at about 37,000 each.
- **State:** 500,000 users x 2 buckets x 200 bytes = 200 MB, so memory is not the limit.
- **Cost of saying no:** At 600,000 offered, the system rejects 375,000 per second. At an assumed 50 microseconds of CPU per reject, that is about 19 cores across 40 gateways, or half a core each.

**Conclusion:** The global limit is one key that every request touches, so it cannot be a central counter. User buckets spread well over shards.

**Cost unit:** One unit is an average request that holds a backend slot for 40 ms. A route that takes 400 ms costs 10 units. The numbers below use units.

## **API:**

**Admission call (inside the gateway):**

```text
admit(ctx) -> Decision

ctx {
  user_id, route, class,         // class is set by policy, not by the caller
  est_units, est_bytes,          // moving average for this route
  deadline_ms
}
Decision {
  allowed, reason,               // "user_units" | "user_bytes" | "class_share" | "in_flight"
  retry_after_ms, source         // "central" | "lease" | "fallback"
}

settle(user_id, delta_units, delta_bytes)   // only when the estimate was far off
```

**Share assignment (gateway and capacity controller, every second):**

```text
report  {gateway_id, epoch, demand_by_class, admitted_by_class, top_users[], tail_demand}
assign  {epoch, valid_for_ms: 30000, class_rates{}, fair_level_by_class{}}
```

**Answers to the caller:**

| Situation | HTTP | gRPC | Meaning for the client |
|---|---|---|---|
| The user passed a personal limit | 429 | RESOURCE_EXHAUSTED | Slow down. |
| The class or the fleet is full | 503 | UNAVAILABLE | The service is busy, and the user broke no rule. |
| The deadline cannot be met | 504 | DEADLINE_EXCEEDED | The work was dropped before it started. |

The first two carry `Retry-After`. Clients add random jitter, or they all return together. The two codes stay separate because support staff and alerts need to tell a user problem from a capacity problem.

**Policy admin:** `PUT /v1/policies/{id}` creates a new version, and `POST /v1/policies/{id}/rollout` moves it from shadow to enforce by percentage.

## **Data model:**

**Policy (relational database, versioned):**

| Field | Example |
|---|---|
| `policy_id`, `version` | `external-standard`, 12 |
| `match` | user kind = external, tier = standard |
| `unit_rate`, `unit_burst` | 50 per second, 100 |
| `byte_rate`, `byte_burst` | 5 MB per second, 20 MB |
| `max_in_flight` | 10 per gateway |
| `class` | external interactive |
| `weight` | 1 (used for fair sharing inside the class) |
| `mode` | shadow or enforce |

**Class shares:**

| Class | Examples | Guaranteed share | Units per second |
|---|---|---|---|
| Control | Health checks, sign-in, operator actions | 5% | 11,250 |
| External interactive | Customer calls, and internal calls made for them | 55% | 123,750 |
| Internal interactive | Dashboards and tools used by staff | 25% | 56,250 |
| Batch | Backfills and exports from either group | 15% | 33,750 |

Normal demand is 2,000, 120,000, 48,000 and 30,000. Each class fits inside its own share at normal peak.

**User bucket (Redis, short-lived):**

```text
rl:{user_42}:u  -> tok, ts      units
rl:{user_42}:b  -> tok, ts      bytes
```

The braces keep both buckets of one user on one shard, so one script can update them together. A missing bucket means a full bucket, so idle users cost no memory.

**Gateway memory:** It holds the policies, the current class rates, the fair level of each class, a deny cache and the count of requests in flight per user.

## **Architecture:**

```text
              operators --> Policy service --> policy DB
                                 | push versions
                                 v
 external --> edge --+    +----------------------------+     +-------------------+
                     +--> | Gateway (40)               | --> | Backend (500)     |
 internal -----------+    |  1 identity and class      |     |  adaptive limit   |
                          |  2 deny cache, in flight   |     |  on in-flight work|
                          |  3 class bucket (local)    |     |  short queues,    |
                          |  4 user buckets (central)  |     |  one per class    |
                          |  5 forward, pace, settle   |     +---------+---------+
                          +----+-----------------+-----+               |
                               | script          | report / assign     | safe capacity
                               v                 v   (1 s)             v
                         +-----------+    +-------------------------------+
                         | Redis     |    | Capacity controller           |
                         | 6 shards  |    | (leader + standby)            |
                         +-----------+    | class rates, fair levels      |
                                          +-------------------------------+
```

**Request path:**

1. The gateway checks identity. An external caller uses an API key, and an internal service uses its certificate. Policy then gives the user and the class.
2. The gateway rejects at once if the deny cache says the user is empty, or if the user has too many requests in flight here.
3. The gateway takes units from its local bucket for the class. This is a memory operation.
4. The gateway runs one script on the user's shard. It checks units and bytes together. If the user is denied, the local class units are given back.
5. The gateway forwards the request with its class and deadline. The backend runs it, queues it briefly or sheds it.
6. The gateway paces a large response by the user's byte rate. If the real cost was far from the estimate, it sends a correction.

**Order matters:** The cheap local checks run first. The central charge runs last, so a request that the fleet cannot serve does not spend the user's tokens.

**Which layer acts, and how fast:**

| Layer | Protects | Reaction time | Needs the network? |
|---|---|---|---|
| Backend in-flight limit | One backend | Milliseconds | No |
| Class bucket in the gateway | The fleet and the other classes | Milliseconds, with rates up to about 1 second old | Only for updates |
| User bucket | The contract of one user | One round trip | Yes |
| Capacity controller | Fair split of real capacity | 1 to 2 seconds | Yes |
| Autoscaler | Long-term capacity | Minutes | Yes |

## **Deep dives:**

### 1. Per-user limits

I use a token bucket. In any T seconds it admits at most `C + r*T` units, where C is the burst and r is the rate. For 100 and 50, one second can admit 150 units and a long run averages 50 per second.

Two gateways must not both spend the last token, so the read, the decision and the write run in one Redis script. Redis runs one script at a time on a shard.

```lua
-- KEYS = unit bucket, byte bucket (same hash tag)
-- ARGV = cap, rate per second, cost for units, then the same three for bytes
local t   = redis.call('TIME')
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
local b, wait = {}, 0

for i = 1, 2 do                                  -- pass 1: refill and check
  local cap  = tonumber(ARGV[3*i - 2])
  local rate = tonumber(ARGV[3*i - 1])           -- policy guarantees rate > 0
  local cost = tonumber(ARGV[3*i])
  local s    = redis.call('HMGET', KEYS[i], 'tok', 'ts')
  local ts   = tonumber(s[2]) or now
  local at   = math.max(now, ts)                 -- time never runs backward
  local tok  = math.min(cap, (tonumber(s[1]) or cap) + (at - ts) * rate / 1000)
  local need = math.min(cost, cap)               -- a huge request waits for a full bucket
  if tok < need then
    wait = math.max(wait, math.ceil((need - tok) * 1000 / rate))
  end
  b[i] = {cap = cap, rate = rate, tok = tok - cost, at = at}
end
if wait > 0 then return {0, wait} end            -- a deny writes nothing

for i = 1, 2 do                                  -- pass 2: charge both
  redis.call('HSET', KEYS[i], 'tok', string.format('%.3f', b[i].tok),
                              'ts',  string.format('%.0f', b[i].at))
  redis.call('PEXPIRE', KEYS[i],
             math.ceil((b[i].cap - b[i].tok) * 1000 / b[i].rate) + 1000)
end
return {1, 0}
```

- **Debt:** A request larger than the bucket passes only when the bucket is full. It then leaves a negative balance, and the user waits until the balance recovers. Without this rule, that request could never pass. One such request can exceed the bound above by its cost minus C, so the policy also caps the cost of a single request.
- **Leases:** A busy service with a limit of 5,000 per second would send 5,000 calls to one shard. A gateway can take 50 units at a time and spend them locally, which cuts this to 100 calls. With 40 gateways, up to 40 x 50 = 2,000 units can be held at once, so the bound becomes `C + r*T + 2,000`. With an even spread, each gateway serves 125 units per second, so a lease lasts about 400 ms. Leases expire after 1 second, and unused units go back to the bucket. I use leases only for large limits.
- **Deny cache:** The script returns the wait, so the gateway can reject the same user locally until then. An abusive caller then costs almost no central calls.
- **Timeout:** The gateway waits at most 10 ms and does not retry, because the first try may already have charged the user.

### 2. The global limit without a global counter

A central counter would take 200,000 updates per second on one key. It would also stop all traffic when it fails. I divide the limit instead.

The controller has a budget for each class. Every second it gives each gateway a slice based on that gateway's recent demand. The slices of one class never add up to more than the class budget. Each gateway enforces its slice with a local bucket that holds 50 ms of traffic. Across the fleet that burst is 225,000 x 0.05 = 11,250 units.

- **Load on the controller:** 40 reports per second is tiny.
- **Silence:** A gateway that hears nothing keeps its last slice for 30 seconds. It then moves to an equal slice, which is 1/40 of the class budget.
- **Overlapping epochs:** Slices carry an epoch number. For a moment, some gateways can hold the new epoch while others hold the old one, so the sum can pass the budget by the total of the increases.
- **Why that is safe:** The backend limit is hard. A bad second in the controller causes extra 503 answers, and it does not cause a collapse.
- **New gateway:** It starts with a small slice from a reserve of a few percent, and it gets a normal slice in the next round.

### 3. Fairness between classes and users

I use weighted max-min fairness at two levels. Small demands are met in full, and the rest is split by weight among those who want more.

```python
def fair_shares(capacity, demand, weight):
    """Weighted max-min split. Returns (share per key, fair level or None)."""
    share = {k: 0.0 for k in demand}
    active = {k for k in demand if demand[k] > 0}
    left = float(capacity)
    while active:
        level = left / sum(weight[k] for k in active)
        done = {k for k in active if demand[k] <= level * weight[k]}
        if not done:
            for k in active:
                share[k] = level * weight[k]
            return share, level
        for k in done:
            share[k] = float(demand[k])
            left -= demand[k]
        active -= done
    return share, None          # everyone got what they asked for
```

**Between classes:** An external surge asks for 300,000 while batch asks for 60,000.

| Class | Demand | Gets |
|---|---|---|
| Control | 2,000 | 2,000 |
| Internal interactive | 48,000 | 48,000 |
| External interactive | 300,000 | 137,500 |
| Batch | 60,000 | 37,500 |

The total is 225,000. Control and internal interactive are below their shares, so they lose nothing. The other two split the remaining 175,000 in the ratio 55 to 15. No class can harm another class that stays inside its share, and no capacity sits idle.

**Why not strict priority:** With external traffic always first, this surge would leave every other class with nothing. Health checks would fail, and operators could not sign in to fix the problem.

**Between users in one class:** Suppose the external class gets 137,500. Ten large customers ask for 20,000 each, and the small users together ask for 100,000. The small users are served in full. The ten share the remaining 37,500, so each gets 3,750. I call 3,750 the fair level.

The controller sends one fair level per class, so the message stays small. A gateway then calls the script with `rate = min(contract rate, fair level x weight)`. When the class is not full, no fair level is set and the contract applies.

**Finding the heavy users:** The controller cannot read 500,000 demands each second. Each gateway tracks its heaviest users with a Space-Saving sketch of 1,000 counters, and it reports those plus the total of everyone else. At 5,000 requests per second, the count of any user is off by at most 5,000 / 1,000 = 5 per second per gateway. Across 40 gateways, the worst case is 200 per second. The fair level is therefore reliable for large users, and it is blurry below about 200 per second. The backend queues handle that last part.

**Fair queues at the backend:** Each class has its own short queue. The backend picks the next request with deficit round robin, which gives each queue credit by weight and subtracts the cost in units. When a queue is full, the backend sheds the class that is furthest above its share.

### 4. Internal and external users

- **Class follows the purpose:** An internal call made for a waiting customer keeps the external class and the customer's user ID. Heavy customers then cannot hide behind an internal service. Batch work stays batch, whoever sends it.
- **Trust:** The gateway removes class headers from external requests. Internal services can lower their own class, but policy must allow a higher one.
- **Budgets for priority:** Every internal team has a quota in each class. If everything is marked critical, the team only uses up its own critical quota.
- **Different limits:** External limits are contracts, so changes need notice. Internal limits are capacity plans, so an owner can request more and a second person approves.
- **Same path:** Internal callers must not reach a backend around the gateway. If direct calls exist, the same library runs in a sidecar and reports to the same controller.

### 5. Overload protection at the backend

The first two layers use estimates. The backend sees the truth.

**Why overload is dangerous:** A queue that grows without a limit makes every request late. Clients give up and retry, so the servers finish work that nobody waits for. Useful output can fall toward zero while the machines are fully busy.

**Adaptive limit on requests in flight:** By Little's law, requests in flight = rate x time. A backend at 500 per second and 40 ms holds 20. I start at 20 and adjust every 100 ms or so. If latency stays near its healthy level, the limit goes up by 1. If latency passes about twice that level, or requests time out, the limit is multiplied by 0.9. A slow disk or a noisy neighbor then lowers the limit without any human action.

**Short queue:** The queue holds 10 requests, which adds at most 10 / 500 = 20 ms. A longer queue hides the overload and adds latency.

**Deadlines:** Each request carries the time by which the caller needs the answer. A backend drops a request that has already missed it, or that cannot finish in time.

**Load-aware routing:** The gateway samples two backends and picks the one with fewer requests in flight. After a rejection it may try one other backend, and only within the retry budget.

**Retry budget:** If each caller retries 3 times, demand becomes 4 times larger. If three layers all do this, it becomes 4 x 4 x 4 = 64 times larger. I allow retries only up to 10% of normal requests, and only at one layer. The worst case is then 1.1 times.

**Capacity loss:** Each backend reports its current safe limit, and the controller recomputes the budget. If 100 of 500 backends fail, capacity is 400 x 500 = 200,000, and the budget is 180,000. At normal demand the split becomes 2,000 for control, about 103,100 for external, 46,800 for internal interactive and 28,100 for batch. If the business wants batch to take the whole cut, I lower its weight during an incident.

**Brownout:** Before it rejects interactive users, a service can offer cheaper answers, such as a cached or shorter result. The product team must agree to this in advance.

### 6. Bytes and slow streams

The size of a response is unknown when the request arrives. The gateway charges a moving average for the route and corrects the charge when the estimate is far off. The user can briefly pass the byte limit by the size of the error in the requests in flight. With 10 in flight and 5 MB each, that is at most 50 MB per gateway.

For large streams, the gateway slows its writes to match the user's byte rate. TCP flow control then slows the sender. A slow stream holds memory and a connection, so the limit on requests in flight still applies. I also set a minimum speed and a time limit, because a client could read very slowly on purpose.

## **Trade-offs:**

- **Central user buckets or split user limits:** A central bucket is accurate for small limits and costs a round trip. Splitting a limit of 50 over 40 gateways would give about 1 per gateway, which is useless. I use central buckets for small limits and leases for large ones.
- **Exact global limit or fast global limit:** I accept a global number that is about a second old, because the backend limit is exact and local.
- **Weighted shares or strict priority:** Shares prevent starvation. Strict priority is simpler, and it gives the top class more in a crisis. I keep it for one case, which is the small control class at the backend queue.
- **Reject or queue:** Rejecting keeps latency low and lets the client decide. Queueing suits batch jobs, which should wait in their own job queue outside the serving path.
- **90% target:** A lower target gives more room for spikes and wastes machines. I would set the value from load tests.
- **Gateway library or separate service:** The library saves a hop and one more failure point. The price is a gateway release when the logic changes. Policies are data, so most changes need no release.
- **What to build first:** I would ship the backend in-flight limit first, then user limits, then class shares, then fair levels. The first step prevents outages with the least code.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| One Redis shard is down | User checks on that shard time out. | A circuit breaker opens for that shard. Each gateway uses a local bucket at 1/40 of the limit, with at least 1 token of burst. |
| All of Redis is down | No central user checks are possible. | Local buckets apply. Class shares and backend limits still protect the fleet, so failing open is safe. |
| The controller is down | Slices are no longer refreshed. | A standby takes over. Until then, gateways keep their last slices, which still add up to the old budget. After 30 seconds they all move to equal slices. |
| A gateway loses the controller only | It follows the same rule, because it cannot tell this case from a controller outage. | The controller reserves the larger of its last slice and an equal slice until the gateway reports or is removed. |
| Many backends slow down together | Adaptive limits fall. | The budget shrinks within 1 to 2 seconds, and backends shed in the meantime. |
| The latency signal is misleading | A slow dependency lowers all limits. | A minimum limit keeps some traffic flowing, and an alert points to the dependency. |
| A bad policy ships | Good users get 429. | The rollout stops on a jump in denials, and we return to the old version. |
| A shed wave ends | All clients retry together. | Jitter and retry budgets spread the return. |
| Gateways are the bottleneck | Rejecting itself costs too much CPU. | The gateways cap open connections, and the edge blocks the worst sources. |

**Metrics:**

- Useful work: requests finished before their deadline, by class. This is the main number.
- Demand, admitted and rejected units by class, reason and policy version.
- Backend requests in flight, current limit, queue time and latency at p50 and p99.
- Slice age, epoch lag, and the sum of slices against the budget.
- Redis script latency, timeouts and the share of fallback decisions.
- Retry ratio, and the ratio of estimated to real cost.
- Fairness: the share of users below the fair level who were still rejected. This should be near zero.

**Alerts:** I page when the external or control class sheds load while it is under its share, when useful work drops while demand rises, or when fallback decisions pass 1% for 5 minutes. Rejections of one user over a personal limit do not page anyone.

## **Follow-ups:**

The numbers match the list in `question.md`.

1. **User limits are not enough:** The sum of all user limits is about 111 times the capacity. Every user can behave well while the fleet fails.
2. **No single Redis counter:** Every request would hit one key on one shard. Divided slices need 40 messages per second.
3. **Accuracy:** A user gets at most `C + r*T`, plus outstanding leases, the estimate error of requests in flight and the part of one oversized request above C. The global limit can drift for about a second. The backend limit is exact.
4. **Internal against external:** Each side keeps its share, and both can borrow idle capacity. A class under its share loses nothing when the other surges.
5. **Fair split inside a class:** Use the fair level from weighted max-min, applied as a lower refill rate. Fair queues at the backend cover small users.
6. **A 200 ms spike:** The controller is too slow. The class buckets allow only 50 ms of burst, and the backend limits act within milliseconds.
7. **True capacity:** Do not trust a fixed number. Add up the adaptive limits that the backends report, and check them with regular load tests.
8. **Retries:** They multiply across layers. Use a 10% budget at one layer, jitter and deadlines.
9. **Outages:** User limits fall back to local buckets. Slices stay in use and then become equal. Backends need neither system.
10. **Unknown cost:** Charge an estimate, correct it at the end and allow a negative balance.
11. **Everything marked critical:** Policy sets the class, and each team has a fixed quota per class.
12. **Model serving on GPUs:** The cost unit becomes tokens, and memory for active sequences is also a limit. Reserve input plus maximum output tokens, then refund the rest. For example, reserve 1,000 + 500 and refund 300 when the output is 200 tokens. Requests vary widely in cost, so a request count means little here. Track time to first token as the latency signal.
13. **Regions:** Capacity limits stay regional. A worldwide user limit is split by region, for example 50%, 30% and 20%. A slow job moves the split with demand, and it lowers one region before it raises another. If traffic moves after a region fails, class shares and backend limits protect the region that receives it.
14. **Test and rollout:**
    - Run new policies in shadow mode and compare the decisions. Then enforce for 1%, 10% and 100% of users.
    - Send three times the capacity in a load test. Useful work should stay near 225,000 per second.
    - Check the fair split with random demands. The total must never pass capacity, and no user below the fair level may be cut.
    - Stop Redis, the controller and 20% of the backends during a load test, one at a time.

## **What a strong answer shows at each level:**

These levels are my coaching view. The report names no level.

- **Mid-level:** The candidate builds a correct token bucket with an atomic update, returns 429 with a wait hint, and separates user limits from a global limit.
- **Senior:** The candidate shows with arithmetic that user limits cannot protect the fleet. The candidate avoids a global hot key, defines classes for internal and external traffic, and protects backends with a limit on requests in flight.
- **Staff:** The candidate explains the layers by reaction time and states the overshoot of each. The candidate gives an exact fairness rule with an example, handles priority abuse, and shows that the fleet survives when the throttling system itself fails.

**Common mistakes:**

- The candidate designs only a per-user limiter and never reaches fairness or overload.
- The candidate counts requests when one request can cost 100 times another.
- The candidate gives internal traffic an unlimited pass. A single internal backfill can then cause the outage.
- The candidate adds a long queue to absorb overload.
- The candidate depends on the autoscaler for a spike that lasts seconds.
