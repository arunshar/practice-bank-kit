# v004 answer: Device health monitoring

**Short version:** Keep one number per device, the time of its last heartbeat, in Redis sorted sets. The healthy count is a range count over those times. The design then has no per-device timers and no counters that can drift.

All sizes and per-node rates below are assumptions or planning figures. Benchmark them before you rely on them.

**Suggested use of 45 minutes:** Spend 5 minutes on questions and scale, and 7 on the diagram and API. Spend 8 on the data model, 15 on deep dives and 10 on quick questions.

## **Clarify:**

| Question for the interviewer | My default if they leave it open |
|---|---|
| After how long is a silent device unhealthy? | 180 s, and exactly 180 s is still healthy |
| Do you need history or alerts, or only the current state? | Current state only, with history as an add-on |
| Does the dashboard group by customer or site? | One global count, and I show how to add groups |
| Is a few seconds of lost heartbeats acceptable? | Yes, because the next one arrives within 60 s |
| What can a device do for authentication? | It can hold a private key and use TLS |

**Say this aloud:** "I only need the latest time for each device. A lost or repeated heartbeat does little harm, so I will not put a durable queue in the main path."

## **Scale:**

```text
main form        10,000,000 devices / 60 s           = 166,667 heartbeats/s
camera variant    1,000,000 cameras / 20 s           =  50,000 heartbeats/s
status variant    1,000,000 devices / 60 s           =  16,667 heartbeats/s

main peak         166,667 x 3                        = 500,000 heartbeats/s
payload           166,667 x 200 B                    = 33 MB/s, about 267 Mbit/s
heartbeats/day    10,000,000 x 1,440                 = 14.4 billion
raw, if stored    14.4 billion x 200 B               = 2.9 TB/day

live state        10,000,000 x about 150 B           = 1.5 GB, or 3 GB with one replica
Redis primaries   12, so 166,667 / 12                = about 14,000 writes/s each
at peak           500,000 / 12                       = about 42,000 writes/s each
gateway nodes     10,000,000 / 100,000 connections   = 100, plus spare capacity
```

The live state is small. The write rate and the number of open connections set the size of the system. Storing every raw heartbeat would cost far more than the health feature needs.

## **API:**

```text
POST /v1/heartbeat                      device to gateway, over mutual TLS
  { seq, status? }                      the device ID comes from the certificate
  -> 204, or 401 unknown certificate, 429 with Retry-After

GET /v1/health/summary                  dashboard
  -> { healthy, unhealthy, as_of, warming_buckets }

GET /v1/health/unhealthy?cursor=&limit=1000
  -> { devices: [ { device_id, last_seen | null } ], next_cursor }

GET /v1/health/devices/{device_id}
  -> { state: HEALTHY | UNHEALTHY, last_seen | null }

POST /v1/devices        DELETE /v1/devices/{device_id}      admin only
```

## **Data model:**

**Registry, in PostgreSQL:** This is the source of truth for which devices exist.

```text
devices(device_id PK, bucket, customer_id, cert_fingerprint, status, registered_at)
        index on (bucket)
```

**Live state, in Redis Cluster:** A device ID hashes to one of 256 buckets, and the buckets spread over the primaries.

```text
seen:{b}        sorted set, member = device_id, score = last_seen in ms (0 = never seen)
warm_until:{b}  set only while a lost bucket is being refilled
```

Every query is a short operation on the sorted set.

```text
cutoff = now - 180 s
register           ZADD  seen:{b} NX 0 device_id
heartbeat          ZADD  seen:{b} XX GT  now  device_id
healthy in bucket  ZCOUNT seen:{b}  cutoff  +inf
unhealthy          ZCARD seen:{b}  minus healthy
unhealthy IDs      ZRANGEBYSCORE seen:{b}  -inf  (cutoff  LIMIT ...
one device         ZSCORE seen:{b}  device_id
remove             ZREM  seen:{b}  device_id
```

`XX` means that a heartbeat can update a registered member but can never add one. `GT` means that an older time never replaces a newer one. Both options together need Redis 6.2 or later.

**Do components hold the same state?** Yes, in one place. The registry and Redis both hold the list of device IDs, and the registry wins. A periodic job compares the two and repairs a missed add or remove. No counter is stored, so no count can disagree with the device times. The dashboard cache holds a result for 5 seconds.

## **Architecture:**

```text
 devices
   |  heartbeat every 60 s, mutual TLS, connection kept open
   v
 L4 load balancer (AWS NLB, TLS passes through)
   |
   v
 gateway nodes (stateless) <---- certificate revocations ---- PostgreSQL registry
   |  checks identity, stamps receive time,                        |
   |  pipelines writes                                             | add and remove IDs
   v                                                               v
 Redis Cluster: seen:{0..255}, primary + replica in another zone <-+
   ^
   |  ZCOUNT and ZRANGEBYSCORE
 query API (5 s cache) <---- dashboard

 optional: sweeper every 10 s -> state-change stream -> alerts and history table
```

**The state machine of one device:**

```text
                 heartbeat                          heartbeat
 NEVER SEEN  ---------------->  HEALTHY  <------------------------  UNHEALTHY
 (score 0,                        |  |                                  ^
  counted unhealthy)              |  +-- heartbeat: stays HEALTHY       |
                                  +------- now - last_seen > 180 s -----+
```

Nothing has to run for the move to UNHEALTHY. It is true as soon as the clock passes the cutoff, and the next query sees it.

## **Deep dives:**

### 1. Repeated, late and out-of-order heartbeats

| Time (s) | Event | Stored score | Healthy count |
|---|---|---|---|
| 0 | device registered | 0 | 0 |
| 10 | heartbeat | 10 | 1 |
| 10 | the same heartbeat again | 10, unchanged | 1 |
| 70 | heartbeat | 70 | 1 |
| 71 | a late copy stamped 10 | 70, `GT` rejects it | 1 |
| 250 | query, exactly 180 s of silence | 70 | 1 |
| 251 | query | 70 | 0 |
| 260 | heartbeat | 260 | 1 |

The times are seconds after registration, and they stand in for real clock times. The score 0 means "never seen".

Updates are idempotent, which means that applying one twice has the same effect as once. The system therefore needs no separate deduplication store. The `seq` field is useful only to count gaps or to feed an optional history.

A gateway drops a write that has waited more than 30 s in its own buffer. The device sends a newer heartbeat soon anyway.

### 2. Why I avoid counters and expiry timers

A common design stores `healthy_count`, adds 1 on recovery and schedules a timer per heartbeat that subtracts 1. It has these problems.

- A timer from an older heartbeat fires after a newer one arrived. It must compare the version and do nothing.
- A retried event can change the counter twice unless the state check and the increment are one atomic step.
- A crash between the two steps leaves a wrong counter that stays wrong.
- At 166,667 heartbeats/s, the scheduler handles as many timers per second.

If the interviewer requires that design, keep `state` and `version` per device. Run "check the version, flip the state, change the counter" in one Lua script, and rebuild the counter from the device states after a failure.

### 3. Rebuilding after a shard restart

A replica takes over when a primary fails. Redis replication is asynchronous, so the replica may miss the last writes. The next heartbeats repair them within 60 s.

If a bucket is lost completely, `XX` keeps heartbeats from adding its members back. The reconcile job detects this when `ZCARD` is far below the registry count. It then refills the bucket in four steps.

1. Set `warm_until:{b}` to `now + 180 s`.
2. Read the registry IDs of that bucket, about 39,000 of them.
3. Run `ZADD seen:{b} NX 0 device_id` for each one. `NX` cannot overwrite a newer time.
4. While the bucket is warming, the query API leaves it out of both counts and reports it in `warming_buckets`.

Live devices report within 60 s. A device that is still at score 0 after 180 s is unhealthy. Its old `last_seen` is lost unless the optional history table has it.

### 4. Authentication of registered devices

- Provisioning gives each device its own certificate, and the private key stays on the device.
- The gateway checks the certificate chain during the TLS handshake. It takes the device ID from the certificate and ignores any ID in the body.
- Revoked and removed devices go on a deny list that gateways refresh every minute. The gateway also closes their open connections.
- `ZADD XX` is a second guard, because an unregistered ID cannot enter the counts.
- Rate limits apply per device, so one broken device cannot flood a shard.

A shared secret for all devices is not acceptable, because one stolen device would expose the fleet. A per-device HMAC key is the cheaper option for very small hardware, with a timestamp and `seq` in the signed body to stop replays.

### 5. Connections are a real cost

A new TLS handshake for every heartbeat means about 166,667 handshakes per second. Devices therefore keep one connection open with HTTP/2. MQTT with keepalive is the other common choice. Devices add random jitter to their send time. They reconnect with exponential backoff and jitter after an outage, so they do not all return in one second.

### 6. State changes, only if asked

Alerts and history need to know when a device changed state. A sweeper handles each bucket every 10 s with one Lua script.

```lua
-- KEYS: seen:{b}, swept:{b}, events:{b}   ARGV: now - 180 s, in ms
local cutoff = tonumber(ARGV[1])
local prev = tonumber(redis.call('GET', KEYS[2]) or '0')
if cutoff <= prev then return 0 end
local low = prev > 0 and prev or '(0'   -- score 0 means never seen
local ids = redis.call('ZRANGEBYSCORE', KEYS[1], low, '(' .. ARGV[1])
for _, id in ipairs(ids) do
  redis.call('XADD', KEYS[3], 'MAXLEN', '~', 100000, '*', 'id', id, 'to', 'DOWN')
end
redis.call('SET', KEYS[2], ARGV[1])
return #ids
```

The script reads only the devices that expired since the last run. A second sweeper is safe, because the script is atomic and the stored cutoff only moves forward.

The heartbeat then also needs a script. It emits `UP` when the old score is above 0 and below the stored cutoff. A device that never reported gets no event from either script, so alerting on installation needs its own check. Without the `'(0'` bound, the first sweep would mark never-seen devices `DOWN` and no `UP` would follow.

A consumer writes the events to a `health_events` table. If 1 percent of devices fail and recover each hour, that is 200,000 rows per hour, or about 56 per second.

### 7. Counts per customer or site

Add the customer to the key, as in `seen:{customer:b}`, for large customers. A dashboard for one customer then reads only that customer's sets. Small customers can share one set and keep a per-customer list of IDs.

### 8. The variants

**Cameras:** The design is the same with a 60 s window. The healthy count is `ZCOUNT seen:{b} now-60s +inf`. The rate is 50,000/s, or 150,000/s at my peak factor, so 4 primaries give room. A camera can lose two signals and stay healthy. No sweeper is needed.

**Status distribution:** Keep ten sorted sets per bucket, one per status. One Lua script removes the device from the other nine and adds it to the current one with the receive time. The script first checks a per-device hash of the last time, so a late message cannot move the device back. Each count is a `ZCOUNT` over the last 60 s. At 16,667/s, one primary with a replica is enough to start. A strict 60 s window can drop a device for a moment when its heartbeat is slightly late. I would propose 75 s and ask the interviewer to agree.

**Simplest status version:** A single process could hold a map from device to `(status, time)`. Every few seconds it scans the map and counts the entries from the last 60 s. It is cheaper, but a restart empties the map, and the counts need about a minute to recover. Say this trade-off aloud.

**Metrics system:** This is a broader question, so give these boxes.

```text
agents -> ingest gateway -> Kafka -> stream consumers -> ClickHouse (recent) -> query API -> dashboard
                              |                              |
                              |                              +-> rule evaluator -> notifications
                              +-> S3 (raw, cheap, long retention)
```

A durable log belongs here, because a later metric point does not replace an earlier one.

Have one scaling sentence ready for each box, because quick questions follow. The ingest gateway is stateless, so you add nodes. Kafka adds partitions, keyed by device or series. Consumers in one group split those partitions. ClickHouse shards by series and replicates each shard. S3 is managed. The query API and the rule evaluator add replicas, and the evaluator splits the rules among them.

## **Trade-offs:**

### Storage choices and the quick questions

| Component | Product | Why it fits | How it scales |
|---|---|---|---|
| Load balancer | AWS Network Load Balancer | It passes TLS through and holds many connections. | It is managed. |
| Gateway | a stateless Rust or Python service | It holds connections and no health state. | Add nodes by open connections and CPU. |
| Live state | Redis Cluster (Amazon ElastiCache) | Updates and range counts take logarithmic time in memory. | Move buckets to new primaries. |
| Registry | PostgreSQL (Amazon Aurora) | It has few writes and needs constraints and joins. | Add read replicas. |
| Health history, optional | PostgreSQL, partitioned by day | About 56 rows/s is light. | Drop old partitions. Move to ClickHouse for heavy analytics. |
| Raw archive, optional | Amazon Data Firehose to S3 | It is cheap for data that is rarely read. | It is managed. |
| Dashboard | query API with a 5 s cache | One summary serves every viewer. | Add API nodes. |

### Choices and their alternatives

| Choice | Alternative | When the alternative wins |
|---|---|---|
| Gateway writes to Redis directly | Kafka or Kinesis in between | Raw heartbeats have other readers, or writes must survive a Redis outage. |
| Redis sorted sets | DynamoDB item per device | The team wants no cache to run. It pays for 14.4 billion writes a day, so check current pricing. |
| Compute counts at read time | Stored counters | There are very many dashboard groups and reads become heavy. |
| Redis | in-process maps in sharded gateways | Cost matters most and the team can own failover and routing. |
| 180 s timeout | 120 s | Faster detection matters more than false alarms. |

**Freshness:** A dead device turns unhealthy 180 s after its last heartbeat. The 5 s cache adds at most 5 s. A recovered device shows as healthy within about 5 s of its first heartbeat.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Gateway node dies | Its devices reconnect. | Backoff with jitter. Spare capacity absorbs them. |
| Redis primary dies | Writes to its buckets fail for a short time. | Promote the replica. Gateways do not queue old writes. |
| A bucket is lost | Its counts are unknown. | Refill it and mark it as warming. |
| Ingestion fails widely | Healthy devices look unhealthy. | Compare the receive rate with the recent normal. Show a banner and hold alerts. |
| After an outage | Stored times are old. | Wait one full timeout before alerting again. |
| Reconnect storm | Handshakes overload the gateways. | Jitter, backoff and 429 with `Retry-After`. |
| Gateway clock skew | Times are wrong at the boundary. | Use NTP, and alert on skew above 1 s. |
| Registry down | New devices cannot be added. | Heartbeats continue with cached deny lists. |

**Metrics to watch:** Track the receive rate per bucket, rejected certificates, `ZADD` latency, Redis memory and failovers, warming buckets and the unhealthy fraction. A sudden jump in the unhealthy fraction across many customers usually points at the service, so check ingestion first.

**The key risk:** The system cannot tell a dead device from a broken path to a live one. The dashboard should say "not heard from" when ingestion itself is degraded.

## **Follow-ups:**

1. **How does each component scale?** Gateways scale by connections, Redis by moving buckets and the registry by read replicas. The query API is stateless.
2. **Which database products?** PostgreSQL holds the registry and Redis holds live state. ClickHouse or S3 is added only when history is required.
3. **Why not a timer per device with a TTL?** Redis key expiry notifications are not guaranteed to be delivered, and they can arrive late. A range query over stored times does not depend on them.
4. **What about one hot bucket?** Device IDs hash evenly, and each device sends at a fixed rate. A rate limit handles a faulty device.
5. **How do you go multi-region?** Each region runs its own ingestion and Redis. The dashboard sums the regional summaries and shows the age of each one.
6. **What would you cut to save money?** I would cut history and the raw archive first. I would then lengthen the heartbeat interval, which lowers the write rate in proportion.

## **What a strong answer shows at each level:**

| Level | What it shows |
|---|---|
| Junior | It computes 166,667/s, stores the last time per device and names a timeout. |
| Mid-level | It shards the state, handles repeats and late messages, authenticates each device and names real products. |
| Senior | It removes counters and timers, explains rebuild and failover, and prevents false alarms during its own outages. |
| Staff and above | It questions which requirements drive cost, sets measurable targets and plans regions, migration and ownership. |
