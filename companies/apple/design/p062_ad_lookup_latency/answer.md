# p062 answer: Lower the read latency of an ad lookup service

**Short answer:** Find out why the reads are slow first. Keep the normalized tables as the source of truth, and build one denormalized record per ad from a durable change stream. Serve that record through a small in-process cache (L1), a shared cache (L2) and a key-value serving store. Every write to L2 or the store carries a version, so an older record can never replace a newer one.

**Fifteen-minute plan:** The reported round left about 15 minutes for this topic. Spend 2 minutes on questions and diagnosis, 3 on the data model, 4 on the read path, 4 on the update path and 2 on metrics and trade-offs.

**Clarify:**

I would ask these questions and state a default for each.

- What are the peak request rate, the current p99 and the target p99? I assume 200,000 requests per second at peak and a p99 target of 10 ms.
- Do callers need the whole record? I assume that most do.
- How old may each field be? I assume 10 seconds for descriptive fields and 2 seconds for status, each for 99% of changes.
- How many ads can one advertiser own? I assume 50 on average and 1 million at most.
- Does any caller need to read its own write? I assume that only the campaign editing page does.

I would also question the diagnosis. A join of three rows by primary key is normally fast. Latency that grows with load often means queueing for database connections, CPU or disk. In a simple single-server queue, response time is service time divided by (1 - utilization). It is 2 times the service time at 50% load and 10 times at 90%. I would check the query plan, the indexes, pool wait time, lock waits and N+1 queries before I add any system. Those fixes may buy time, but the load still grows with traffic, so the read model below is the lasting fix.

**Scale:**

All inputs here are assumptions, and I would replace them with measured values.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average writes | 50,000 / 100 | 500 per second |
| Serving store data | 50M ads x 4 KB | 200 GB, or 600 GB with 3 copies |
| L2 data | 10M servable ads x 4 KB | 40 GB, or 80 GB with 1 replica |
| Peak response traffic | 200,000 x 4 KB | 800 MB/s, or 6.4 Gbit/s |
| Load per pod | 200,000 / 100 pods | 2,000 requests per second |
| L1 memory per pod | 50,000 entries x 4 KB | 200 MB |
| L2 load at 50% L1 hits | 200,000 x 0.5 | 100,000 per second |
| Store load at 99% L2 hits | 100,000 x 0.01 | 1,000 per second |
| Requests that reach the store | 1,000 / 200,000 | 0.5% |

The last row matters for p99. Only 0.5% of requests reach the store, so the store mostly shapes p99.5 and above. If the combined miss rate rose above 1%, the p99 would become a store read. The p99 would then depend on the slowest layer, even with a hit ratio near 99%.

I size L2 for zero L1 hits, because a deploy empties every L1. Six primaries would then take 200,000 / 6, or about 33,000 reads per second each. If one is lost and its replica has not taken over, the other five do not absorb its keys, so replicas in another zone are required.

**API:**

```text
GET /v1/ads/{ad_id}
GET /v1/ads/{ad_id}?min_ad_version=12      # for read-your-own-write callers

200 { ad_id, version, status, title, advertiser{}, targeting{}, updated_at, stale }
404 unknown or deleted ad
503 with Retry-After when the service sheds load
```

- The edit API returns the new `ad_version`. The editing page passes it back as `min_ad_version`.
- A targeting edit also raises `ad_version` in the same transaction. One number therefore covers every edit that the page can make.
- A cached record with a lower `ad_version` is rejected, and the reader goes one layer deeper. The last step is a rate-limited read of the source tables.
- `stale` is true only in degraded mode. A caller that is about to serve the ad must then treat its status as unknown.

**Data model:**

The source tables stay normalized. Each row gains a version that goes up by one in the same transaction as the edit.

```text
ads(ad_id PK, advertiser_id, status, title, ..., ad_version)
advertisers(advertiser_id PK, name, tier, suspended, ..., advertiser_version)
targeting(ad_id PK, targeting_json, ..., targeting_version)
outbox(event_id PK, entity_type, entity_id, entity_version, created_at)
index ads(advertiser_id, ad_id)          -- needed for advertiser fan-out
```

The serving store holds one record per ad under the key `ad_id`.

```json
{
  "ad_id": "123",
  "version": 481,
  "parts": {"ad": 12, "targeting": 9, "advertiser": 460},
  "status": "ACTIVE",
  "title": "...",
  "advertiser": {"id": "45", "name": "Example Inc.", "tier": "premium"},
  "targeting": {"...": "..."},
  "updated_at": "..."
}
```

- **What to copy:** I copy the ad fields, the targeting settings, and the advertiser name and tier. All of them appear in every response, and the advertiser fields change rarely.
- **What to keep apart:** Advertiser suspension is kept in its own small set, because it must reach every ad of that advertiser at once. Fast-moving counters such as spend stay out of the record.
- **One version for three tables:** The builder reads all three rows in one database snapshot, and `version` is the sum of the three parts. Row versions only go up, so a later snapshot never has a smaller sum. This gives one number to compare. Here 12 + 9 + 460 = 481.
- **Deletes:** A delete is a status change on the ad row, so it also raises the version. It writes a tombstone record, and the tombstone stops a late event from bringing the ad back.

**Architecture:**

```text
READ PATH
caller -> lookup pod [L1, 2 s] -> L2 cache [6 h + jitter] -> serving store
              |                                                  |
              |                                    rate-limited fallback
              |                                                  v
              +-- suspended advertiser set              source database

UPDATE PATH
edit API -> source DB: row change + outbox row, one transaction
                  |
                  v
          change data capture -> event log -> fan-out -> builder (by ad_id)
                                                             |
                             1. conditional write to serving store
                             2. conditional write to L2
                             3. broadcast "drop ad_id" to every L1
```

The read path works in four steps.

1. The pod checks L1. A hit returns in well under a millisecond.
2. On an L1 miss, the pod checks L2. A hit fills L1.
3. On an L2 miss, the pod reads the serving store by key. It fills L2 with a conditional write and then fills L1.
4. If the store has no record, the pod caches "not found" briefly and returns 404.

Before it replies, the pod checks the suspended set and overrides the status if the advertiser is suspended.

**Deep dives:**

*1. Cache key and value.* The key is `ad-view:{schema}:{ad_id}`, and the value is the whole assembled record with its version inside. I would not put the ad's version in the key. A reader knows only the `ad_id`, so it would need another lookup to learn the current version. The schema number in the key lets old and new code run side by side during a deploy.

*2. The update must survive a crash.* Suppose the edit API updates the database and then deletes the cache entry. A crash between the two steps leaves a stale entry until its TTL ends. The outbox row commits with the edit, so the event exists whenever the edit does. The log delivers it at least once, and the builder can safely repeat its work.

*3. Old data must not overwrite new data.* An event only says that something changed. The builder reads the current rows and writes only if the new version is equal to or higher than the stored one. The store uses a conditional write, and L2 uses a small atomic script with the same rule. This also protects against a slow reader that tries to fill L2 with an old record. Equal versions are accepted so that a retry or a rebuild can finish. The builder reads from the primary, or from a replica that already contains the event's version.

One small gap remains. A reader can fetch an old record, and L2 can evict the newer entry before that reader writes. The old record would then stay until the next edit, the reconciliation job or the TTL. A background job compares versions between the source, the store and L2, and it repairs differences.

*4. Freshness budget.* I expect about 200 ms for change capture, 100 ms for the log, 50 ms for the build and 50 ms for the writes and broadcast. The total is about 400 ms. If the broadcast is lost, L1 adds at most 2 seconds, so the change is visible after about 2.4 seconds. Lost broadcasts must therefore stay well under 1% to meet the status target.

*5. Advertiser fan-out.* About 1% of edits touch an advertiser, which is 5 per second. At 50 ads each, that is 250 rebuilds per second. The largest advertiser is the problem. At 5,000 rebuilds per second, 1 million ads take 200 seconds.

I split by size at 10,000 ads, because 10,000 / 5,000 is 2 seconds. Below the limit, the change fans out to every ad record. Above it, the ad record carries a flag, and the pod overlays a separately cached advertiser object at read time. The copied name stays as a fallback. When an advertiser first crosses the limit, one last fan-out sets the flag on its ads. Fan-out runs in its own low-priority lane so that it cannot delay status changes.

*6. Miss and stampede.* Each pod lets one request per key go to the next layer, and the others wait for its result. With 100 pods, a popular key that is missing from L2 causes at most 100 store reads. The store can handle that, so I would not start with a distributed lock. If rebuilds became expensive, I would add a short lock with a timeout. L1 also refreshes hot entries in the background after 1 second, so most users never wait for a refresh.

*7. Avalanche.* Each entry gets a random TTL between 6 and 9 hours. Ten million keys filled at the same moment would then expire at about 930 per second, which is still below the 1,000 per second store budget. Jitter of only 10% would allow about 4,600 per second. Warm-up after a restart is also staggered. The events handle freshness, so the long TTL is only a safety net.

*8. Hot key.* Suppose one ad gets 20% of peak traffic, or 40,000 requests per second. Each of 100 pods sees 400 per second. With a 1-second refresh, L2 sees only about 100 reads per second for that key. L1 is therefore the main defense. Replica reads for hot keys are the second one.

*9. Unknown ids.* A "not found" entry has version 0 and a short TTL (5 seconds in L2, 1 second in L1). Any real record has a higher version, so creating the ad replaces the entry at once. A rate limit per caller stops a scan of random ids. The cached 404 must not depend on who asked, so authorization runs before the lookup.

*10. Rollout.* The store is filled from a snapshot while live events flow, and the version rule makes the order harmless. At 10,000 records per second, 50 million records take 5,000 seconds, or about 83 minutes. Then the new path runs in shadow mode, and a job compares its responses with the old path. I would move traffic in steps of 1%, 5%, 25%, 50% and 100% behind a flag, and keep the old path until the results hold at peak.

**Trade-offs:**

| Choice | Gain | Cost | When I would choose differently |
|---|---|---|---|
| Denormalized record | One key read and no joins | More storage and a builder to run | Reads and writes are close in volume |
| Asynchronous build | Edits stay fast, and failures are isolated | Reads can be briefly stale | A field needs strict consistency |
| Rewrite L2 on change | No miss after an edit | Writes for ads that nobody reads | Write volume is high, so I would delete the entry |
| L1 in each pod | Lowest latency and hot key relief | Up to 2 extra seconds of staleness | Staleness must be near zero |
| Size split for advertisers | Bounded fan-out time | Two read shapes to test | All advertisers are small |
| Separate serving store | Cheap refills and a durable copy | One more system | Data is small, so a table in the same database is enough |

The main bargain is simple. We accept more storage, more write work, more parts to operate and a short stale window. In return, reads are faster and their latency is more predictable.

**Failure modes and monitoring:**

| Failure | What the service does |
|---|---|
| One L2 primary fails | A replica takes over. Until then, about one sixth of L2 traffic (17,000 per second) goes to the store, which I provision for 20,000. |
| All of L2 fails | A circuit breaker opens. The store takes 20,000 per second, L1 keeps descriptive fields for up to 30 seconds with `stale` set, and the rest is shed with 503. |
| The serving store fails | L2 hits continue, and they are about 99% of L2 reads. Misses use the rate-limited fallback to the source, and the rest get a 503. |
| Builder or log falls behind | Reads continue but grow stale. An alert fires on lag, and status events use their own lane. |
| Broadcast is lost | The L1 TTL limits the harm to 2 seconds. |
| Suspended set is stale | Pods also poll it every 2 seconds, and they flag responses if a poll has failed for 10 seconds. |
| Bad record cannot be built | It goes to a dead-letter queue after a few retries, so it does not block other ads. |
| Source database is down | Reads continue from the store, and edits fail. |

I would prove the gain in this order.

1. **User outcome:** I compare p50, p95 and p99 latency and the error rate for the old and new paths at the same request rate. The load test sends requests on a fixed schedule, so slow responses do not hide queueing.
2. **Cause:** I track the hit ratio by layer, store reads per second, source database load and pool wait time. A high hit ratio alone does not prove the gain.
3. **Correctness:** I track update-to-visible time for status and for other fields, builder lag, rejected old writes and the stale-read rate. Checking 0.1% of average reads against the source costs only 50 reads per second.
4. **Health:** I track evictions, cache errors, coalesced requests, hottest keys, shed requests and the dead-letter count.

I would page on p99, error rate and status delay. The other signals open tickets or appear on dashboards.

**Follow-ups:**

1. **Large advertiser rename:** The advertiser is above the size limit, so its object is cached once and overlaid at read time. One write updates all 1 million ads.
2. **Pause within two seconds:** Status events use a priority lane and an L1 broadcast, which takes about 400 ms. If the limit were a hard guarantee, I would read status from the source database, or from another strongly consistent store, on every request. L2 is also updated asynchronously, so skipping only L1 would not give a guarantee. The ad server should also check pause state before it spends money.
3. **Read your own edit:** The edit returns `ad_version`, and the page sends it as `min_ad_version`. Older cached records are skipped for that request only.
4. **Whole cache down at peak:** Hot ads are still served from L1. The store takes a limited load, and the rest gets a fast 503. L2 is then refilled slowly, with the hottest keys first.
5. **Version in the key:** I keep it in the value, because the reader does not know the version in advance. A versioned key suits immutable content whose link already carries the version.
6. **Safe migration:** I backfill, run in shadow mode, compare responses, ramp behind a flag and keep the old path for rollback.
7. **One week and no new system:** I fix indexes and pool settings, and I add an L1 with request coalescing. I also build one denormalized table in the same database, refreshed in the edit transaction for single ads. Large advertiser edits run as a background job.

**What a strong answer shows at each level:**

- **Mid level:** The candidate builds one record per ad, puts a cache in front, sets a TTL and explains hits and misses.
- **Senior:** The candidate uses an outbox or change capture, makes updates repeatable, and handles stampede, avalanche and hot keys with numbers.
- **Staff:** The candidate questions the diagnosis first. They set freshness per field, find the advertiser fan-out problem, solve the race between fills and updates, and link the miss rate to p99. They also plan the migration and say what they would not build yet.
