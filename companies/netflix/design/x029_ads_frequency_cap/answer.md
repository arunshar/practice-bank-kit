# x029 answer: Limit how often a member sees an ad

**Main idea:** Keep one small record per member that lists their recent ad views. The ad server reads that record once, checks every candidate and every cap in memory, and then reserves the winning ads with an atomic compare-and-set. The impression event later confirms the reservation. Kafka and Cassandra keep the durable history, so Redis can be rebuilt.

**Two terms first:** An *impression* is one ad that started to play for one member. A *reservation* is an ad that was chosen but has not started yet, and it already counts against the cap.

**Time plan for 60 minutes:** Spend 6 minutes on questions, 5 on scale, 5 on the API, 7 on the data model, 10 on the diagram, 20 on deep dives and 7 on failures. Leave time for the pacing variant. The reports say this round tests depth, so open the deep dives without waiting to be asked.

**Clarify:**

| Question | Default |
|---|---|
| Is the cap per profile, account or device? | Profile, with device id as a fallback |
| Which levels and windows? | Ad, ad group, campaign and advertiser, over 1 hour to 30 days |
| Does the window roll or reset at midnight? | It rolls |
| When does a view count? | When playback of the ad starts |
| Is going over by one acceptable? | Rarely for normal caps, and never by choice for strict caps |
| If we are unsure, do we show or skip? | Normal caps show, strict caps skip |
| How early are ads chosen before the break? | Up to a minute or two, so the check and the view are apart in time |
| Is budget pacing in scope? | I design the cap first and then add pacing |

The answer to the seventh question shapes the design. A counter that is updated only after the impression is always late, because a second screen can ask for ads during that gap.

**Scale:** All inputs here are my assumptions.

- **Daily views:** 40M daily viewers x 2 hours x 8 ads per hour = 640M impressions per day. That is about 7,400 per second on average.
- **Daily decisions:** One break holds 2 ads, so there are 320M decisions per day. That is about 3,700 per second on average, or about 18,500 at five times the average.
- **Peak:** A live event is far worse, because everyone reaches the break together. With 10M streams spread over 30 seconds, the load is 333,000 decisions and 667,000 impressions per second.
- **Redis operations:** Each decision needs one read, one reserve and two confirms. The total is 333,000 x 4 = 1.33M operations per second.
- **Shards:** 64 primaries give about 21,000 operations per second each. I would load test the real scripts, because script cost decides this number.
- **Redis memory:** The table below totals 212 GB. With 30% fragmentation it is about 276 GB, or 4.3 GB per primary. One replica each doubles the total to about 551 GB.

| Part | Arithmetic | Size |
|---|---|---|
| 30-day log | 640M x 30 x 8 bytes | 154 GB |
| Last day with ids and state | 640M x 60 bytes | 38 GB |
| Key overhead | 100M members x 2 keys x 100 bytes | 20 GB |

- **Read size:** A daily viewer has 480 log entries (3.8 KB) plus about 1 KB of recent entries. At peak, 333,000 x 4.8 KB = 1.6 GB per second, or about 200 Mbit per second per shard.
- **Kafka:** 667,000 x 300 bytes = 200 MB per second. With 256 partitions, each carries about 2,600 events per second.
- **Cassandra:** 640M x 31 days = 19.8 billion rows. At 100 bytes each this is 2 TB, or 6 TB with three replicas.

The key observation is that one member sees only about 16 ads a day. The total is large, but each member's history is tiny. An exact log per member is therefore affordable.

**API:**

The reported `ShouldServeAd` returns a yes or no for one ad. I would keep it as a debugging call, but I would not build serving on it. It needs one call per candidate, and nothing stops two requests from both hearing "yes".

```text
FilterAndReserve(profile_id, break_id, now, ranked_candidates[], slots)
    -> [{slot, ad_id, imp_token}]          # internal, one call per ad break

RecordImpression(imp_token, event, event_time)   # event = START | NOT_SHOWN
    -> 202 after the event is safe in Kafka

ShouldServeAd(profile_id, ad_id, now) -> bool    # read only, for debugging

PutCapRule(entity_type, entity_id, window_sec, max_views, strict)
```

- `imp_token` is signed by the ad server. It holds `imp_id`, `profile_id`, `ad_id` and `decided_at`, so a client cannot invent an impression.
- `imp_id` is `break_id:slot`. A retried ad request finds its own earlier reservation and gets the same ads back.
- `RecordImpression` is idempotent on `imp_id`.

**Data model:**

Redis holds two keys per member. The braces are a hash tag, so both keys land on the same shard and one script can update both.

```text
fc:{profile_id}:live   HASH, TTL 31 days
    v              -> version number, raised by every write
    r:<imp_id>     -> "state|ts|ad_id|expires"     state R = reserved, C = confirmed

fc:{profile_id}:log    STRING, TTL 31 days
    packed 8-byte entries: 4-byte time, 4-byte ad number
```

- Confirmed entries stay in `live` for 25 hours, which allows deduplication by `imp_id`. A script then folds them into the compact log.
- The log stores only the ad number. The ad server already holds the map from ad to ad group, campaign and advertiser in memory. Ended ads stay in that map for 30 days.

Cassandra is the durable copy:

```text
impressions_by_profile
  PRIMARY KEY ((profile_id, week), decided_at, imp_id)
  columns: shown_at, ad_id, ad_group_id, campaign_id, advertiser_id, region
  CLUSTERING ORDER BY decided_at DESC, TTL 31 days
```

A retry carries the same token, so it writes the same row again and changes nothing. The week in the partition key bounds the partition size. A rebuild reads at most six partitions.

Cap rules live in a relational config store. They stream to every ad server, which keeps them in memory: `cap_rule(entity_type, entity_id, window_sec, max_views, strict)`.

**Which key to count by:**

| Counter key | Good for | Problem |
|---|---|---|
| user + creative | Stops the same video from repeating | An advertiser can still flood a member with ten different videos |
| user + campaign | Matches how most advertisers buy | It misses two campaigns from one brand |
| user + advertiser | Protects the member from one brand | It is too coarse to control one campaign |

All three are needed, and that is the case against counters here. With 500 candidates, 4 levels and 2 windows, a counter design may look up as many as 4,000 keys per request. My design does one lookup by member. A new or changed cap rule also works at once, because raw views can be counted under any rule. A counter would need a backfill.

**Architecture:**

```text
                 READ PATH (online)
 player --> ad server --> candidate retrieval, targeting, ranking
                |  1. read member record (parallel with retrieval)
                |  2. check caps in memory
                |  3. reserve winners (compare-and-set)
                v
        Redis Cluster, 64 primaries + replicas
                ^
                |  4. confirm or release
          cap updater <---------+
                                |        WRITE PATH (near real time)
 player --> impression edge --> Kafka "impressions", key = profile_id
            (check signature)   |
                                +--> history writer --> Cassandra (31 days)
                                |                          |
                                |                          +--> rebuild Redis
                                +--> Flink: dedupe, spend per campaign --> budget service
                                |
                                +--> data lake --> nightly audit (offline)
```

**Read path, step by step:**

1. The ad server starts the Redis read and the candidate retrieval together.
2. It builds a table from (level, entity) to view times. This takes about 480 x 4 = 1,920 cheap steps.
3. It walks the ranked candidates and drops any that would break a cap at any level.
4. It adds each chosen ad to the table before filling the next slot. Two ads from one campaign in the same break are then counted correctly.
5. It reserves the winners. If another request changed the record first, it reloads the record and repeats steps 2 to 5.

**Latency:** I plan 5 ms P99 for the read, 1 ms for the check and 5 ms for the reserve. The total is 11 ms, which is inside the 15 ms share. A retry adds a second read, check and reserve. It fits when the calls take their usual time of about 1 ms, but it does not fit if every call is at its P99. Conflicts are rare, so I accept that.

**Deep dives:**

**1. Atomic updates, and why they matter:**

Suppose the cap is 3 and the member has 2 views. The TV and the phone both read 2, both decide that one more is fine, and both serve. The member now has 4. Making the increment atomic does not fix this, because the check happened before it. The check and the write must be one step.

I use a version number. The reserve script writes only if the record is still the one that the ad server checked. I have not run these scripts here.

```lua
-- reserve: KEYS[1]=live  ARGV: seen_version, ttl, imp1, value1, imp2, value2, ...
local v = redis.call('HGET', KEYS[1], 'v')
if (not v) or v ~= ARGV[1] then
  return 0                        -- changed or missing: reload and decide again
end
for i = 3, #ARGV, 2 do
  redis.call('HSET', KEYS[1], 'r:' .. ARGV[i], ARGV[i + 1])
end
redis.call('HINCRBY', KEYS[1], 'v', 1)
redis.call('EXPIRE', KEYS[1], ARGV[2])
return 1
```

```lua
-- confirm: KEYS[1]=live  ARGV: imp_id, confirmed_value
local old = redis.call('HGET', KEYS[1], 'r:' .. ARGV[1])
if old and string.sub(old, 1, 1) == 'C' then
  return 0                        -- duplicate event
end
if redis.call('EXISTS', KEYS[1]) == 0 then
  return -1                       -- record is gone: rebuild from Cassandra
end
redis.call('HSET', KEYS[1], 'r:' .. ARGV[1], ARGV[2])
redis.call('HINCRBY', KEYS[1], 'v', 1)
return 1
```

A NOT_SHOWN event uses a third short script. It deletes the entry only if the state is still R, so a late NOT_SHOWN can never erase a confirmed view.

One member rarely has two requests in the same few milliseconds, so conflicts are rare. After three failed tries I serve only ads without a strict cap. The expensive logic stays in the ad server, and the script stays short. That matters because a slow script blocks its whole shard.

**2. How Redis works, and its modes:**

Redis keeps data in memory and runs commands on one main thread per process. A Lua script therefore runs without any other command in between. That gives isolation, but it does not give rollback, so a script must validate before it writes.

| Mode | What it gives | Use here |
|---|---|---|
| Standalone | One process | Development only |
| Primary with replicas | Read copies, manual failover | Too small |
| Sentinel | Automatic failover for one data set | Good when the data fits one primary |
| Cluster | 16,384 hash slots spread over primaries, with failover | My choice, because I need 64 shards |

- **Replication is asynchronous:** A failover can lose the last writes. `WAIT` makes the loss less likely, but it does not make Redis strongly consistent.
- **Persistence:** RDB takes snapshots, and AOF logs writes. I would turn on AOF with a flush each second. Cassandra remains the real recovery source.
- **Eviction:** I size memory so that eviction does not happen, and I alert at 70% use. An evicted record would look like a member with no history.
- **Missing key:** A missing record never means "zero views". The ad server loads Cassandra first and creates an empty record only when Cassandra is also empty.
- **Rebuild:** A rebuild merges with any live reservations and never overwrites them. It starts `v` from the current time in microseconds, so an old version number can never match a new record.
- **Hot keys:** Keys are per member, so load spreads evenly. A device that sends thousands of requests is rate limited before Redis.

**3. Write path, queue and keys:**

- **Queue:** I use Kafka, because it absorbs the live peak and allows replay. Producers use `acks=all` and idempotent writes. The edge replies only after Kafka has the event.
- **Key:** The key is `profile_id`. All events of one member stay in order and reach one consumer. Keying by `campaign_id` would send a popular campaign to one hot partition.
- **Second key:** The spend job needs totals per campaign. Flink pre-sums in each task and then regroups by `campaign_id`, so the hot key receives small partial sums.
- **Offsets:** A consumer commits its offset only after its write succeeds. Delivery is at least once, and idempotent writes make the result correct.
- **Lag is mostly harmless:** The reservation already counts the ad. If Kafka is two minutes behind, the cap still holds, as long as the lag is below the reservation lifetime.

**4. Duplicates, late events and reservation lifetime:**

A normal reservation lives 10 minutes. The table lists each case.

| Case | What happens |
|---|---|
| The event is sent twice | The confirm script sees state C and does nothing |
| The member leaves before the ad | The player sends NOT_SHOWN, or the reservation expires after 10 minutes |
| The event arrives after expiry | The view is still counted, but another ad may have been served meanwhile |
| The event is over 24 hours old | The updater does not touch `live`. It writes Cassandra and rebuilds the member record from there |

The 24-hour limit is shorter than the 25 hours that `live` keeps ids. An old duplicate can therefore never slip into the compact log a second time.

**5. Error bounds:**

| Cause | Direction | Size | Repair |
|---|---|---|---|
| Two concurrent requests | None | 0, because of compare-and-set | Not needed |
| Redis failover | Over | Reservations from about the last second of replication lag | The impression event adds the view back |
| Late event after expiry | Over | The ads of the affected break | Longer lifetime, or a strict cap |
| Abandoned break | Under | Blocked for at most 10 minutes | NOT_SHOWN event |
| Old cap rules | Either | The config delay, with a 60-second target | Alert on config age |
| Region failover | Over | Views inside the cross-region lag | Merge by `imp_id` |

The nightly audit recounts true violations from the lake. This checks that the bounds above are real.

**6. A strict cap of one:**

I would say first that "exactly one" can only mean "at most one". Then I change five things for campaigns marked strict.

1. The reservation holds for the full window. It is freed only by a trusted NOT_SHOWN event.
2. The winner also needs a conditional write in a strongly consistent store. In DynamoDB this is a put on key `profile#campaign` that succeeds only if the item is absent or its `expires_at` has passed. The condition checks `expires_at`, because TTL deletion runs late.
3. This write runs only for the winning ad, so few requests pay the extra few milliseconds.
4. A timeout means "do not serve". The next candidate takes the slot. If the write had in fact succeeded, the member just misses this ad, which is the safe side.
5. The player treats a token as single use. A rewind over the break must not play the same ad again as a new view.

For N above 1, the same item holds a small list of view times and is updated on a version condition. With several regions, all strict writes for one member go to that member's home region. The price is under-delivery, and the advertiser should accept it in advance.

**7. Sliding window, fixed window and expiry:**

| Method | Error | Memory per member | When I use it |
|---|---|---|---|
| Fixed window counter | Up to 2N views around a reset | One counter per rule | Rough caps only |
| Bucketed counters, such as 24 hourly | At most one bucket | Buckets x capped entities | Many events per member |
| Log of view times | None | 8 bytes per view | Here, at 16 views per day |

With buckets, I count the partly expired oldest bucket in full. The error then blocks an ad for a little too long, and the cap is never broken by it. The log needs no such choice. The key TTL is 31 days, one day longer than the longest window. TTL only frees memory, and the window check always uses the view times.

**8. Exact counts, Bloom filter and Count-Min Sketch:**

- **Count-Min Sketch:** It can only overcount, so it blocks some ads wrongly. For 19.2 billion views, an error of at most one view needs a width of e x 19.2 billion cells. With 5 rows, that bound holds with probability 1 - e^-5, or 99.3%. With one-byte cells the sketch takes about 261 GB. The exact log needs 154 GB, so the sketch loses here. It also cannot expire old views without one sketch per time slice.
- **Bloom filter:** It answers "was this seen before?" and it suits a cap of 1 over a very long window. About 10 bits per item gives a 1% false positive rate, so 480 items need 600 bytes. A false positive skips an ad that was allowed.
- **Conclusion:** I stay exact. I would change my mind for a product with thousands of events per user per day.

**9. Budget pacing variant:**

Pacing decides *whether a campaign takes part*, and capping decides *whether this member may see it*. Pacing runs first, because it is a memory lookup and it removes candidates early.

**Target:** Each day gets the remaining budget divided by the remaining days. Inside a day, the target follows the forecast share of traffic. Spending the same dollars every hour would force ads into quiet hours.

**Controller:** Every minute, for each campaign:

```text
committed   = settled spend + open reservations
want        = (day_budget - committed) * share_next_minute / share_left_today
full_rate   = spend_last_minute / p_last            # spend if p had been 1
p_next      = clamp(want / full_rate, 0.001, 1)     # then smooth, limit the step
```

If the campaign spent nothing in the last minute, `full_rate` would be zero. The controller then uses the forecast rate in its place. The ad server takes part in an auction with probability `p`. If `p` is already 1 and spend is still low, the problem is bids, targeting or caps, and the advertiser should hear about it.

**Worked example:** The budget is $100,000 over 10 days, so today gets $10,000. At noon the forecast says 40% of traffic has passed, so the target is $4,000. Actual spend is $4,600. The rest is $5,400 for 60% of the traffic. The next minute holds 0.1% of the day's traffic, so `want` = 5,400 x 0.001 / 0.6 = $9. Last minute spent $10 at p = 0.5, so the full rate is $20. The new `p` is 9 / 20 = 0.45.

**Never passing B:** The controller only smooths spend, so a separate budget ledger enforces the limit.

- The ledger is a strongly consistent row per campaign with `settled`, `leased` and `B`. A lease is granted only if `settled + leased + new_lease <= B`.
- Each ad server leases a slice worth about 10 seconds of its expected spend and deducts from it locally. With 1,000 servers that renew every 10 seconds, a campaign sees 100 ledger writes per second, even at the live peak.
- A served ad is deducted at its highest possible price, and the difference returns when the impression settles.
- When a server dies, its lease is held until its impression events have been processed. Early release could spend the money twice.
- Slices shrink near the end of the budget, so little money is stranded.

**Decision flow for one request:** Check status and flight dates, then targeting, then the pacing draw. Next check caps against the member record, rank, and take budget from the local lease. Then reserve the cap. If the cap reserve fails, return the budget and try the next candidate.

**Strong or eventual:** Leases keep the *reserved* spend under B at all times. The remaining risk is an impression that arrives after its hold was released. The platform does not bill anything above B, so it pays for that small overrun itself.

**Late data:** The controller uses committed spend, which includes open reservations. Delayed events then do not look like slow delivery, and the controller does not speed up wrongly. If a member went over a cap, the extra view stays in the log and blocks later views. The advertiser gets a credit when the contract calls for it. Under-delivery is repaired by raising later daily targets, or by a make-good after the flight.

**Caps shrink supply:** The forecast must sum min(K, expected chances) over members. A forecast of raw requests would promise views that the cap forbids.

**Trade-offs:**

| Choice | I chose | I gave up |
|---|---|---|
| Per-member log or per-entity counters | Log: one read, all levels, instant rule changes | It would grow large with thousands of views per user |
| Reserve early or count after the view | Reserve: it closes the gap before the break | Abandoned breaks block ads for up to 10 minutes |
| Version check or cap logic in Lua | Version check: short script, logic tested in the ad server | A retry on conflict |
| Redis or a strong store for all caps | Redis, with the strong store only for strict caps | Rare overage on normal caps after a failover |
| Profile or account as identity | Profile | Two profiles in one room can see the same ad |

**Failure modes and monitoring:**

- **Redis is slow or down:** The client stops after 10 ms. Strict campaigns are skipped. Other campaigns use a signed session token that lists the ads already shown in this session. If nothing qualifies, a house ad plays or the show resumes.
- **One shard is lost for good:** The shard holds about 1.6M members. At 20,000 rebuilds per second from Cassandra this takes about 80 seconds. Members who are watching now go first.
- **Kafka is down:** The edge buffers to local disk and the player retries. Lag past 10 minutes endangers the reservations, so I extend their lifetime by a config switch.
- **A bad deploy corrupts counts:** I stop the updater, fix it, and rebuild records from Cassandra. Rebuilding from history is safer than replaying increments. Kafka keeps 7 days in case Cassandra itself needs a replay.
- **A region is lost:** Members move to a second region. Its Redis is fed by the mirrored Kafka topic, and views merge by `imp_id`.
- **Live event surge:** Players fetch ads at random times in the 30 seconds before the break. I scale ahead of the event, because autoscaling is too slow for this shape.

| Metric | Why | Alert |
|---|---|---|
| True over-cap rate from the nightly audit | This is the product promise | Above 0.1% |
| Any strict-cap violation | It should not happen | Above 0 |
| Cap check P99 | It is part of the 50 ms budget | Above 15 ms |
| Conflict rate on reserve | It shows retries or bots | Above 1% |
| Expired reservations / all reservations | It shows broken players or lag | Twice the normal rate |
| Kafka lag in seconds | It must stay below the reservation lifetime | Above 120 s |
| Cap hit rate by campaign | High values mean the audience is too small | Report to the campaign owner |
| Spend rate and pacing error, abs(actual - target) / target | It shows uneven delivery | Above 10% for 30 minutes |
| Redis memory and evictions | Eviction erases history | 70%, or any eviction |

**Follow-ups:**

1. **How does Redis work, and which modes exist?** Deep dive 2 answers this. The short form is one command thread per shard, asynchronous replicas, and Cluster for sharding.
2. **How do you handle traffic and atomic updates?** I shard by member and make one read per request. A version check joins the cap check and the write into one step.
3. **What are the online and offline paths?** Online reads come from Redis, and online writes are reservations. Near-real-time writes flow through Kafka. Offline jobs audit, rebuild and forecast.
4. **Which queue and which key?** Kafka with `profile_id` for capping, then a regroup by `campaign_id` for spend.
5. **How do you do a strict cap of one?** Deep dive 6 uses a long hold, a conditional write for the winner, and "skip when unsure".
6. **How do you smooth the budget?** Deep dive 9 uses a per-minute controller for smoothness and a leased ledger for the hard limit.
7. **What if data is late?** Reservations cover normal delay. Late views are still counted, extra views are not billed above B, and shortfalls are made good.
8. **What if a member is on two devices?** Both use the same profile record, so the version check covers them. Before sign-in, views sit under the device id, or under a cookie in a browser. At sign-in I merge the two records by `imp_id`.
9. **What if the client wants a household cap?** I change the hash tag to the account id and add an account record. Both records then share a shard, and one script can update both. A very large account is still tiny.
10. **How do you delete a member's data?** I delete the Redis keys and the Cassandra partitions by profile id, and I send a delete request to the lake.

**What a strong answer shows at each level:**

- **Mid level:** The candidate separates the read and write paths, uses Redis with expiry, and sends impressions through Kafka. They know that a check followed by an increment is a race when asked.
- **L5:** The candidate raises the race and the gap between decision and view without a prompt. They give key designs with sizes, make every write idempotent, state error bounds, and handle the strict cap and the Redis modes in detail.
- **Above L5:** The candidate also questions the premise with numbers, such as 16 views a day making exact logs cheap. They link caps to pacing, forecasting and billing, and define an audit that proves the system works. They say which business loss each failure policy accepts.

**Common mistakes:**

- The candidate counts only after the impression and never mentions the gap.
- The candidate says "Redis is atomic" but still checks and increments in two calls.
- The candidate keys Kafka by campaign and creates a hot partition.
- The candidate treats a missing Redis key as zero views.
