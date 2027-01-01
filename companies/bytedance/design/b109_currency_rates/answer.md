# b109: Currency exchange rate and conversion service, design answer

**Short version:** Providers write to a durable log. Once per second, a builder picks one trusted rate for each direct pair, computes every indirect pair, and publishes the result as an immutable numbered snapshot. Each API server holds the whole snapshot in memory, so a current-rate query is one table lookup. Past queries go to a separate store that keeps both the effective time and the time we learned each rate.

The sources confirm only the name of the system. Every number here is an assumption from `question.md`, or it is computed from one.

## **Clarify:**

Ask these questions first, and offer a default for each one so that the discussion keeps moving.

1. Are these rates for display, or must the business honor them? I assume that they are for display only.
2. Is there one mid price, or are there bid and ask prices? I assume one mid price.
3. What does "5 seconds old" measure? I assume the time since a provider last confirmed the rate.
4. Is an old rate better than an error? I assume yes for up to 60 seconds, with a clear label.
5. Who decides which pivot currencies are allowed? I assume that a business team owns a versioned policy.
6. Should a past query include later corrections? I assume yes by default, with an option to see what was known then.
7. How long must a conversion stay traceable? I assume 7 years.

These four rules must always hold, and I would write them on the board:

- **One version:** A request reads one snapshot from start to finish and never mixes versions across legs.
- **Immutability:** A published snapshot never changes. A correction creates new data and leaves the old snapshot alone.
- **Honest age:** A response reports the age of its oldest leg, computed when the response is made.
- **Exact numbers:** Money and rates are decimals from end to end, and rounding happens once.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Ordered pairs | 200 x 199 | 39,800 |
| Rate series from providers | 400 direct pairs x 3 providers | 1,200 |
| Updates for each series | 10,000 / 1,200 | about 8 per second |
| Raw updates per day | 10,000 x 86,400 | 864 million |
| Raw bytes per day | 864 million x 200 B | about 173 GB |
| Raw bytes per year | 173 GB x 365 | about 63 TB before compression |
| Raw bytes in the query store | 173 GB x 90 days | about 15.6 TB for one copy |
| Full snapshot in memory | 39,800 x 64 B | about 2.5 MB |
| Path checks for each snapshot | 39,800 x (1 direct + 5 pivots) | at most 238,800 |
| Chosen direct rates per snapshot | 400 x 100 B | 40 KB |
| Chosen direct rates per day | 40 KB x 86,400 snapshots | about 3.5 GB |
| Chosen direct rates per year | 3.5 GB x 365 | about 1.3 TB |
| Response traffic at peak | 100,000 x 500 B | 50 MB/s, or 400 Mbps |
| Past queries at peak | 100,000 x 5% | 5,000 per second |

**What the numbers say:** The full answer table is about 2.5 MB, so it fits in the memory of every server. The intake is modest for a partitioned log. The hard parts are correctness, freshness and history. Raw storage is the largest cost.

**API servers:** I assume that one server handles 5,000 queries per second, and a load test must confirm it. The peak then needs 100,000 / 5,000 = 20 servers. I would run 36 servers, with 12 in each of three zones. If one zone fails, the other 24 take about 4,170 queries per second each.

**Freshness budget:** The builder uses a provider's rate only if the provider confirmed it in the last 3 seconds. If no provider did, it keeps the last good rate, and the age label tells the user. This table shows the worst case in normal operation.

| Step | Time |
|---|---|
| Oldest rate that the builder accepts | 3.0 s |
| Build and validate the snapshot | 0.3 s |
| Publish it and load it on all servers | 0.4 s |
| Serve it until the next snapshot arrives | 1.0 s |
| **Total** | **4.7 s, under the 5 s target** |

A normal rate is much newer than this, because providers confirm each rate at least once per second.

## **API:**

```text
GET /v1/rates?base=EUR&quote=JPY
    optional: as_of=<time>      rate in effect at a past time
              known_at=<time>   ignore anything learned after this time (needs as_of)
              version=<id>      use one exact snapshot (not allowed with as_of)

POST /v1/convert
    {"from": "EUR", "to": "JPY", "amount": "100.00", "version": null, "as_of": null}

GET /v1/quotes/{quote_id}       replay a past conversion and show its inputs
```

A conversion response looks like this. The values are made up.

```json
{
  "from": "EUR", "to": "JPY",
  "amount": "100.00", "converted": "16297",
  "rate": "162.967", "rounding": "HALF_EVEN",
  "snapshot_version": 48210377, "policy_version": 12,
  "path": [
    {"pair": "EUR/USD", "rate": "1.0850", "provider": "P1", "inverted": false,
     "effective_at": "2026-05-04T10:00:28.900Z", "confirmed_at": "2026-05-04T10:00:29.100Z"},
    {"pair": "USD/JPY", "rate": "150.20", "provider": "P2", "inverted": false,
     "effective_at": "2026-05-04T10:00:27.500Z", "confirmed_at": "2026-05-04T10:00:28.400Z"}
  ],
  "freshness": "FRESH", "oldest_leg_age_ms": 1600,
  "quote_id": "q_...", "expires_at": "2026-05-04T10:01:00Z"
}
```

- **Amounts are strings:** Many JSON parsers turn a number into a binary float, and that can change its value.
- **Freshness values:** `FRESH`, `STALE` and `MARKET_CLOSED` are the three labels. A client can also send `max_age_ms` to refuse older rates.
- **Safe retries:** A conversion moves no money and changes no state, so a client can retry it freely.

| Error code | HTTP status | Meaning |
|---|---|---|
| `INVALID_AMOUNT` | 400 | The amount is negative, malformed or too long. |
| `UNKNOWN_CURRENCY` | 404 | The code is not in our currency list. |
| `NO_ALLOWED_PATH` | 404 | The policy allows no route between the two currencies. |
| `NO_RATE_AT_TIME` | 404 | No valid rate existed at the requested past time. |
| `RATE_TOO_OLD` | 503 | A route exists, but a leg is past its limit. The body names the leg and its age. |
| `VERSION_NOT_READY` | 503 | This server has not loaded the requested version yet. The client can retry. |

## **Data model:**

```text
observations                      -- raw, append-only, partitioned by day and pair
  provider, event_id              -- primary key together with the day
  base, quote
  rate            DECIMAL(38,18)
  effective_at, received_at
  provider_seq
  quality         ACCEPTED | QUARANTINED | REJECTED
  corrects_event_id  NULL

snapshots                         -- one row for each published version
  version         BIGINT PRIMARY KEY
  builder_epoch, policy_version, built_at, checksum, edges_object_key

snapshot_edges                    -- one 40 KB object per version, never changed
  version, base, quote, observation_id, rate, provider,
  effective_at, confirmed_at

history_edges                     -- corrected history, one row per pair per second
  base, quote, at_second, recorded_at, superseded_at NULL,
  observation_id, rate, policy_version

policies                          -- immutable, versioned, approved by a second person
  policy_version, provider_order, pivots, max_legs, age_limits, rounding
```

- **Two histories:** `snapshot_edges` answers "what did we serve?" and `history_edges` answers "what was the right rate?" A single table cannot answer both questions after a correction.
- **Only direct rates are stored:** Indirect rates can be computed again from 40 KB of direct rates and the policy version. This saves about 98% of the 2.5 MB table for each version.
- **Storage choice:** A time-series or partitioned relational store holds 90 days of raw data. Compressed column files in object storage hold the rest. Each version's direct rates are one small object, found through its row in `snapshots`, and both are kept for 7 years.
- **Rate type:** `DECIMAL(38,18)` leaves 20 digits before the point. A pair with a very small rate loses digits, so such pairs are stored in the direction that gives the larger number.

## **Architecture:**

```text
 Provider 1   Provider 2   Provider 3
     |            |            |
 [adapter]    [adapter]    [adapter]     timestamps, retries, heartbeats
     +------------+------------+
                  v
        [durable log, keyed by pair]----------> [object storage: raw archive]
                  |
                  v
     [validate, remove duplicates]------------> [quarantine and review]
                  |
                  v
        [accepted rates log]
            |            |
            v            v
  [snapshot builder]   [history writer]
  leader + standby       |
     |        |          v
     |        +------> [history store] <------- [history API servers]
     v                                                    ^
  [version table + shared snapshot store]                 |
     |  notify, then each server pulls                    |
     v                                                    |
  [current-rate API servers, full table in memory]        |
                  ^                                       |
                  +------------[gateway]------------------+
                                   ^
                                clients
```

**Write path:**

1. An adapter turns each provider's format into one common event and stamps `received_at`. The key is the pair in a fixed order, so EUR/USD and USD/EUR land in the same partition.
2. The validator checks the currency codes, the sign, the timestamps and the size of the change. It drops duplicates and sends odd values to quarantine.
3. Every second, the builder takes the latest accepted rates in memory and applies the provider order. It then computes a path for all 39,800 ordered pairs.
4. The builder saves the direct rates and the full table, and then commits a row in `snapshots`. Only this commit makes the version real.
5. Each API server gets a notice, pulls the table, checks the checksum, and swaps one pointer. Requests that are already running keep the old table.

**Read path:** The server reads the pointer once, looks up the pair, multiplies, rounds and returns. It needs no network call. The lookup takes far less than 1 ms, so the 100 ms limit mostly covers the gateway, garbage collection pauses and queueing.

## **Deep dives:**

### 1. Rules for indirect pairs

Currencies are nodes and direct rates are edges. An indirect rate is the product of the rates on a path. The hard question is which path to trust.

A classic approach sets each edge weight to -log(rate) and looks for the shortest path, which gives the largest product. This is wrong here. Providers disagree slightly, so some loops have a product above 1. A search for the largest product then prefers bad or old data, and with no hop limit it has no best answer.

I would use a fixed policy:

1. Use a direct rate if it is healthy and fresh.
2. Otherwise, try each pivot currency with exactly two legs.
3. Drop any path that has a leg past its age limit.
4. Rank the rest by the worst source quality on the path, and then by the pivot order.

Freshness could also be a ranking rule, and some designs use it. I use it only as a limit, because a ranking by exact age would switch paths from one second to the next. The chosen path does not depend on the size of the rate. The same inputs and policy always give the same path, which makes a replay possible. This sketch was run on the examples in `question.md`.

```python
from decimal import Decimal, localcontext, ROUND_HALF_EVEN

PIVOTS = ["USD", "EUR", "GBP", "JPY", "CNY"]          # policy order
MINOR = {"JPY": 0, "KWD": 3}                          # default is 2

def leg(edges, a, b):
    """Return (rate, tier, confirmed_at) for a to b, or None."""
    if (a, b) in edges:
        return edges[a, b]
    if (b, a) in edges:                               # approved inverse
        rate, tier, seen = edges[b, a]
        return Decimal(1) / rate, tier, seen
    return None

def resolve(edges, src, dst, now, max_age):
    """Pick a path by policy. The size of the rate never affects the choice."""
    if src == dst:
        return Decimal(1), [src], now
    best = None
    routes = [[src, dst]] + [[src, p, dst] for p in PIVOTS if p not in (src, dst)]
    for order, path in enumerate(routes):
        legs = [leg(edges, a, b) for a, b in zip(path, path[1:])]
        if any(x is None or now - x[2] > max_age for x in legs):
            continue
        rate = Decimal(1)
        for r, _, _ in legs:
            rate *= r
        oldest = min(x[2] for x in legs)
        worst_tier = max(x[1] for x in legs)
        key = (len(legs), worst_tier, order)
        if best is None or key < best[0]:
            best = (key, rate, path, oldest)
    return best[1:] if best else None                 # None means no usable path

def convert(edges, amount, src, dst, now, max_age=5):
    with localcontext() as ctx:
        ctx.prec = 34
        found = resolve(edges, src, dst, now, max_age)
        if found is None:
            return None
        rate, path, oldest = found
        unit = Decimal(1).scaleb(-MINOR.get(dst, 2))
        total = (Decimal(amount) * rate).quantize(unit, ROUND_HALF_EVEN)
        return total, rate, path, now - oldest
```

The builder runs this for each of the 39,800 pairs with at most 6 routes each. The real builder runs it first with the 3-second limit and then with the 60-second limit, so a fresh indirect path beats a stale direct rate. It also separates "no route" from "route too old", because the API returns different errors for them.

### 2. Precision and rounding

- **Arithmetic:** All steps use decimals with 34 significant digits. The API limits the length of an amount, so the product fits.
- **One rounding:** Rounding each leg changes results. For 0.30 EUR to JPY, one rounding gives 49 JPY, and rounding the USD step first gives 50 JPY.
- **Inverses:** The server computes 1/r at full precision. Suppose it stored 1/150.20 as 0.0067. Then 1,000,000 JPY would become 6,700.00 USD, and the right answer is 6,657.79 USD.
- **Minor units:** JPY has 0 decimal places, USD has 2 and KWD has 3. A versioned currency table holds these values.
- **Round trips:** A conversion there and back can differ by a small amount. The documentation should say so.

### 3. Time, corrections and past queries

Each rate has two times. The effective time says when the rate was true in the market. The received time says when we learned it. A late or corrected rate makes these two times disagree.

- **Default query:** Each row in `history_edges` holds the latest valid rate that took effect at or before its second. `as_of=T` floors T to a second and reads the newest row for that second. The answer includes corrections.
- **Knowledge query:** `known_at=K` reads the row with `recorded_at <= K` that was not yet superseded at K. If K is less than about 10 seconds after T, that row did not exist yet. The query then reads the raw observations with `received_at <= K`.
- **Exact replay:** `version=V` or the `quote_id` of a current conversion reads `snapshot_edges`, so later corrections cannot change the answer.

The history writer waits 10 seconds before it writes a second, so most late events are already included. Queries about the last 10 seconds read raw observations. A later correction finds the affected seconds, writes new rows, and sets `superseded_at` on the old ones. The past query uses the policy that was active at that time, unless the caller asks for another one.

The cost is small. An indirect pair needs the direct edge and two legs for each of 5 pivots, which is at most 11 index lookups. At 5,000 queries per second, that is at most 55,000 lookups per second. Read replicas can carry this, and a cache helps because old seconds rarely change. The cache key includes the pair, the second, the knowledge cutoff, the policy version and a correction counter for that day.

### 4. Abnormal rates

A bad rate is worse than an old one, because nobody notices it. The checks run in this order:

1. **Hard checks:** The rate must be positive, the codes must be known, and the effective time must not be more than 1 second in the future.
2. **Order checks:** An older effective time or sequence number never replaces a newer current rate. It still goes to history.
3. **Jump check:** Each class of pair has a limit on the change from the last accepted rate. A pegged currency has a tight limit, and a volatile one has a wide limit.
4. **Agreement check:** A large jump is accepted when a second provider shows the same move. This lets a real market crash through.
5. **Triangle check:** The builder compares a direct rate with the rate through USD. In the made-up example, a direct EUR/JPY of 162.90 against 162.967 differs by about 0.04%, which is normal. A gap of several percent raises an alert.

If only one provider covers a pair, a large jump stays in quarantine until several updates in a row repeat it or a person approves it. During that wait the last good rate ages, and the label becomes `STALE`. A decimal shift of 100 times is never accepted without a person.

### 5. Snapshots and consistency

- **Why whole snapshots:** If each pair had its own cache entry, EUR/USD could come from second 10 and USD/JPY from second 4. A snapshot makes both legs come from the same build.
- **Skew between servers:** Two servers can hold different versions for a few hundred milliseconds. A server never goes back to an older version, but a client can see an older one after it reaches another server.
- **Pinning:** A client that needs matching answers sends the `version` from its first response. Each server keeps the last 60 versions, which takes 60 x 2.5 MB, or about 150 MB. For an older version, the server reads the 40 KB of direct rates and computes the one pair again.
- **Traceable quotes:** `quote_id` is a signed token that holds the version, the pair, the amount and the expiry time. A conversion with `as_of` has no snapshot version, so its token holds `as_of`, the policy version and a `known_at` cutoff. A later correction then cannot change the replay. The service needs no database write for each conversion. A log of every conversion at peak would take 100,000 x 300 B, or 30 MB/s, so I would add one only if an audit rule requires it.

### 6. One builder at a time

A lease picks the leader, and the lease holder gets a growing epoch number. The insert into `snapshots` succeeds only if its epoch is the current one and its version is the next one. An old leader that wakes up after a pause fails this check, so its table never becomes a version. Servers load only versions that appear in `snapshots`.

A new leader rebuilds its memory from the last snapshot and the log offsets saved with it. The takeover target is under 3 seconds. A takeover close to that limit can push some ages past the 5-second target for a short time, and the age label shows this. When providers confirm rates once per second, the takeover must finish in about 2 seconds to stay inside the target.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Where current rates live | Full table in each server | Shared cache for each request | The table is only 2.5 MB. A lookup in memory removes a network call and a failure point. |
| Publishing | One snapshot each second | Push each update to servers | Whole snapshots give consistent legs and an exact replay. The cost is up to 1 second of extra age. |
| Indirect rates | Computed once by the builder | Computed for each request | All servers agree, and the policy code runs in one place. Pushing to 36 servers takes about 92 MB/s, which is acceptable inside a region. |
| Several providers | Fixed order with fallback | Median of all providers | Each rate has one clear source. A median resists one bad feed better, but it matches no real quote and it needs at least 3 providers. |
| Replica updates | Each server swaps when it is ready | All servers swap together | A coordinated swap adds delay and stops during a network split. Pinned versions solve the real need. |
| Old rates | Serve with a label, then fail | Fail at 5 seconds | A display page prefers a labeled rate. A strict client can send `max_age_ms`. |
| Processing engine | A simple partitioned consumer | A stream processing framework | The load is 10,000 events per second and the state is 1,200 series. A framework helps if the team already runs one. |

## **Failure modes and monitoring:**

| Failure | What happens | What the user sees |
|---|---|---|
| One provider stops | Its rates pass the 3-second limit, so the next build uses the second provider. No separate failover step is needed. | The provider name changes, and the rate stays fresh. |
| All providers stop | The builder keeps the last good rates and their true ages. | Rates are `STALE` after 5 seconds and fail after 60 seconds. |
| A provider replays old data | The event ID and sequence checks drop it. | Nothing changes. |
| The builder crashes | The standby takes the lease and continues from saved offsets. | Rates can be a few seconds older for a short time. |
| The log is down | Adapters buffer for a short time. Servers keep the last snapshot. | Rates age, and the label shows it. |
| The snapshot store is down | Running servers keep working. New servers cannot start, so scaling and deploys must wait. | The label shows the growing age. |
| A corrupt snapshot arrives | The checksum or a sanity check fails, so the server keeps its old table. | Rates are one or more versions older. |
| The history store is slow | Only the history servers slow down, because they run in a separate pool. | Past queries fail, and current queries are normal. |
| A bad policy is released | Each policy first runs beside the current one, and the team compares the results. Rollback publishes a new snapshot with the old policy. | The policy version in the response changes. |

**Metrics to watch:**

- **Freshness:** Track the P50, P99 and maximum age of served rates by pair class. This number is the user promise, so it gets the main alert.
- **Pipeline:** Track log lag, build time, time to load on the slowest server, and the number of versions between the newest and oldest server.
- **Quality:** Track rejected and quarantined rates by provider, disagreement between providers, and the triangle gap.
- **Coverage:** Track the number of ordered pairs with a fresh path. A drop from 39,800 shows a problem that averages hide.
- **Service:** Track latency, error codes, and the share of `STALE` responses.

**Independent check:** A small probe asks for well-known pairs from outside and compares the answers with a separate reference. It also replays a sample of old quotes each day and checks that the amounts match exactly.

## **Follow-ups:**

1. **Graph search:** With a limit of two legs, checking 5 pivots is enough and no general search is needed. This works because every currency has a direct pair with USD. If one currency traded only against EUR and another only against USD, they would need three legs. If the policy allowed longer paths, I would use breadth-first search with a hop limit and the same ranking. The largest product favors errors, and a loop with a product above 1 makes it unbounded.
2. **Inverse and bid/ask:** 1/r is fine for an indicative mid price. With two prices, the sides swap. If EUR/USD has a bid of 1.0848 and an ask of 1.0852, then USD/EUR has a bid of 1/1.0852 = 0.92149 and an ask of 1/1.0848 = 0.92183. Each leg must use the side that the customer actually faces.
3. **Lookup, then convert:** The client passes the version from the lookup to the conversion. The answer then matches exactly until the client chooses to refresh.
4. **A rate 100 times too large:** The jump check sends it to quarantine, and the second provider keeps the pair fresh. A real crash appears at several providers, so the agreement check accepts it.
5. **Main provider lost:** After 2 seconds nothing changes. By 10 seconds the second provider is serving. After 5 minutes the same is true for pairs with a second provider. Pairs with only one provider were `STALE` after 5 seconds and have failed since 60 seconds.
6. **Correction for yesterday:** The raw log gets a new event, and `history_edges` gets new rows for the affected seconds. Published snapshots and old quotes never change. If other teams used the old rate, a correction event tells them.
7. **Proof after two years:** The quote token gives the version. The version gives the direct rates, the observation IDs, the policy and the checksum. The service computes the amount again and compares. The caller must keep the `quote_id`, because the service does not store it. If the business must prove any conversion on its own, I would add the conversion log from deep dive 5, which is about 30 MB/s at peak. The code for each policy version must stay runnable, and the old signing keys must stay available for checks.
8. **Old builder wakes up:** The insert into `snapshots` fails because its epoch is old. Its uploaded files have no version row, so a cleanup job removes them.
9. **Ten times the traffic, or 500 ms freshness:** More traffic needs only more servers, because reads share nothing. A tree of relays can then spread the snapshots. A 500 ms target needs builds every 100 ms, changes sent as deltas, a health limit near 200 ms, and providers that confirm that often. The provider contract becomes the main limit.
10. **Quotes that must be honored:** This is a different product. It needs bid and ask prices, a spread, a stored quote with a state, one-time use, limits on exposure, and stronger rules for old data. A labeled stale rate would no longer be acceptable.

## **What a strong answer shows at each level:**

The report does not state a level. The level names below follow a rough map from the reports.

- **New grad (1-1 to 1-2):** The candidate separates intake from queries, caches current rates, uses decimals, and handles a pair through USD. The candidate stores both the effective time and the arrival time.
- **Mid level (2-1 to 2-2):** The candidate also does the arithmetic and sees that the full table fits in memory. The candidate uses versioned snapshots, removes duplicates, handles a lost provider, and labels old rates.
- **Senior (3-1 to 3-2):** The candidate defines what "5 seconds old" means and builds a time budget for it. The candidate explains why the largest product is wrong, separates corrected history from served history, and stops an old builder with an epoch check.
- **Above senior (4-1 and up):** The candidate also covers policy ownership, provider contracts and cost, a safe rollout for policy changes, and replay as an audit tool. The candidate says which parts to leave out of the first release.

**Common mistakes:** Weak answers use floating point numbers, round each leg, or read each leg from a separate cache entry. Others overwrite rates in place, so nobody can explain an old conversion. Some answers spend most of the time on the 100,000 queries per second, which is the easy part.

**A plan for 45 minutes:** Spend 5 minutes on questions, 5 on scale and the freshness budget, 5 on the API, and 10 on the diagram. Then spend 15 on indirect rates, history and failures, and leave 5 for follow-ups.
