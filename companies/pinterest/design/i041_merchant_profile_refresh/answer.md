# i041 answer: Merchant profile system fed by outside sources

**Short version:** I keep one schedule row for each merchant and source, with the time when it is next due. Each source has its own worker pool. A worker first gets permission from that source's rate limiter, then claims the due rows and makes the calls. Results become observations, a resolver picks the winning value, and an outbox tells other systems what changed. Reads never call an outside source.

**Plan for 45 minutes:** Spend 5 minutes on questions, 5 on scale, 5 on API and data, 10 on the architecture, 15 on scheduling, and 5 on failures. The report says that scheduling is the real test, so reach it by minute 25.

## **Clarify:**

| Question | Why it matters | My assumption |
|---|---|---|
| How many merchants are there? | It sets the fetch volume. | 10 million |
| How fresh must each field be? | It sets the interval for each source. | Followers in hours to days, address monthly, wiki weekly |
| What are the quotas, and do batch endpoints exist? | Quota may limit us before compute does. | Limits per source, one merchant per call |
| Do all merchants matter equally? | It decides who waits when quota is short. | Three tiers, with active advertisers first |
| Can merchants and staff edit fields? | It creates conflicts between sources. | Yes |
| Do readers need live values? | It decides whether reads may call a source. | No, a stored value with its age is enough |
| Who uses the changes? | It sets the event contract. | Ads, search, recommendation and analytics |

**Not in scope:** Product catalog updates are a separate question (i035). Merchant sign-up and login are also outside this design.

## **Scale:**

**Tiers:** Active merchants are 10%, standard merchants are 30% and the long tail is 60%. The first plan refreshes followers 4 times a day, once a day and once a week.

- The average is `0.1*4 + 0.3*1 + 0.6/7 = 0.786` fetches per linked account per day.
- Instagram has 6M linked accounts, so it needs `6M * 0.786 = 4.71M` calls per day.
- Facebook has 5M linked accounts, so it needs 3.93M calls per day.
- TikTok has 3M linked accounts, so it needs 2.36M calls per day.

**The quota check changes the plan:** Suppose that Instagram allows 4M calls per day. I reserve 10% for urgent refreshes and retries, which leaves 3.6M. The plan needs 4.71M, so it does not fit. I move the active tier from every 6 hours to every 12 hours.

| Instagram tier | Accounts | Fetches per day | Calls per day |
|---|---|---|---|
| Active | 0.6M | 2 | 1.20M |
| Standard | 1.8M | 1 | 1.80M |
| Long tail | 3.6M | 1/7 | 0.51M |
| Total | 6.0M | | 3.51M, which fits in 3.6M |

**Whole system:**

| Source | Calls per day | Average per second |
|---|---|---|
| Instagram | 3.51M | 40.7 |
| Facebook | 3.93M | 45.5 |
| TikTok | 2.36M | 27.3 |
| Address API (10M / 30) | 0.33M | 3.9 |
| Wiki (0.5M / 7) | 0.07M | 0.8 |
| Total | 10.2M | 118 |

**Workers:** A call takes about 0.5 seconds, so `118 * 0.5 = 59` calls are open on average. I size for calls of 2 seconds at 3 times the rate, which gives `118 * 3 * 2 = 708` open calls. Eight async processes with 100 slots each cover that.

**Storage:**

- The schedule has `14M + 10M + 0.5M = 24.5M` rows. At 200 bytes each, that is 4.9 GB.
- Follower observations are 9.8M per day. At 50 bytes each, 90 days take about 44 GB.
- Daily rollups cover about 6.8M account-days each day. At 30 bytes each, a year takes about 75 GB.
- Cached profiles take `10M * 2 KB = 20 GB`.

**Conclusion:** The fetch rate is small, so one PostgreSQL primary can hold the schedule and the profiles. The outside quotas are the scarce resource. The read path is the only part with high traffic, and a cache handles it.

## **API:**

**Read:**

```
GET /v1/merchants/{id}/profile
200 {
  "merchant_id": "m1", "version": 42,
  "fields": {
    "country": {"value": "US", "status": "present", "source": "wiki",
                "checked_at": "2026-09-10T08:00:00Z"},
    "followers.facebook": {"value": null, "status": "not_linked"}
  }
}
POST /v1/merchants/profiles:batchGet            (up to 100 ids)
GET  /v1/merchants/{id}/followers?platform=instagram&from=&to=&step=day
```

The `status` tells the reader why a value is empty. Its values are `present`, `stale`, `not_found`, `not_linked` and `not_fetched`. A plain null would hide the difference between "the source has no data" and "we have not looked yet".

**Write:**

```
PATCH  /v1/merchants/{id}/profile               merchant input, If-Match: version
PUT    /v1/admin/merchants/{id}/overrides/{field}   {value, reason, expires_at}
DELETE /v1/admin/merchants/{id}/overrides/{field}
POST   /v1/merchants/{id}/refresh   {sources: ["instagram"]}
       202 {"state": "queued"}   or   200 {"state": "recent", "checked_at": ...}
```

Refresh returns at once, because the outside call may wait for quota. Repeated requests for the same merchant and source join the same schedule row, so they cost one call.

**Source adapter (internal):** Each source implements `fetch(external_ids, validators)` and `parse(raw)`. The result has a class: `ok`, `not_modified`, `not_found`, `auth_error`, `rate_limited` or `retryable`. The rest of the system never sees provider details.

## **Data model:**

All tables live in PostgreSQL unless noted.

| Table | Key | Main columns |
|---|---|---|
| `merchant_profile` | merchant_id | resolved fields as JSON, version, status, updated_at |
| `source_link` | (merchant_id, source) | external_id, match_confidence, token_ref, state |
| `fetch_schedule` | (merchant_id, source) | tier, lane, next_due_at, interval_s, lease_until, fetch_id, fail_count, etag, state |
| `source_config` | source | quotas, tier intervals, batch size, timeout, enabled |
| `field_observation` | (fetch_id, field) | merchant_id, value, source, observed_at, parser_version, confidence, validity |
| `field_override` | (merchant_id, field) | value, author, reason, expires_at, revoked_at |
| `outbox` | event_id | merchant_id, version, changed fields, type |
| `follower_history` | (merchant_id, platform, observed_at) | count, stored in a columnar store and partitioned by day |

**The schedule row is per source and not per field:** One wiki call returns the country and the start year together. A row per field would spend two calls on one page.

**Raw responses:** I store them in object storage for 30 days where the provider's terms allow it. They let me run a fixed parser again without new calls.

**Follower observations:** PostgreSQL keeps them for 7 days in daily partitions and then drops the old partitions. The history store holds the long record, so the main database stays small.

**Main index:** `fetch_schedule (source, lane, next_due_at) WHERE state = 'active'`.

## **Architecture:**

```
  merchants, staff                              ads, search, pages
        | write, refresh                              | read
        v                                             v
  +-------------+                              +-------------+     +-------+
  | Profile API |                              |  Read API   |<--->| Redis |
  +------+------+                              +------+------+     +-------+
         |                                            | miss
         v                                            v
  +---------------------------------------------------------------+
  | PostgreSQL: profile, observation, override, schedule, outbox  |
  +--------+-----------------------^-----------------------+------+
           | claim due rows        | commit result         | CDC
           v                       |                       v
  +------------------------------------------+      +-------------+
  | Worker pools, one for each source        |      |    Kafka    |
  |  instagram | facebook | tiktok | address |      +------+------+
  |  wiki                                    |             |
  +-----+-----------------------+------------+             +--> cache refresh
        | permits               | HTTP                     +--> search, ads features
        v                       v                          +--> analytics, history
  +--------------+      outside providers
  | Rate limiter |
  |   (Redis)    |      raw responses --> object storage
  +--------------+
```

**Fetch path:**

1. A worker for one source asks the limiter for up to 20 permits.
2. It claims up to that many due rows and returns the permits that it cannot use.
3. It makes the calls with async I/O, and no database transaction is open during a call.
4. It parses and validates each response.
5. One short transaction writes the observations, the new profile version, the outbox event and the next due time.

**Read path:** The read API looks in Redis and then in a database replica. It never calls a provider, so a provider outage only makes values older.

## **Deep dives:**

### 1. Scheduling the fetches

**Simple baseline:** A cron job per source could scan all merchants each day. It creates a burst, it treats every merchant the same, and a crash loses its place. A due time on each row fixes all three problems.

**Claim query:**

```sql
WITH due AS (
  SELECT merchant_id, source FROM fetch_schedule
  WHERE source = $1 AND lane = $2 AND state = 'active'
    AND next_due_at <= now()
    AND (lease_until IS NULL OR lease_until < now())
  ORDER BY next_due_at
  LIMIT $3
  FOR UPDATE SKIP LOCKED
)
UPDATE fetch_schedule f
SET lease_until = now() + interval '2 minutes', fetch_id = gen_random_uuid()
FROM due
WHERE f.merchant_id = due.merchant_id AND f.source = due.source
RETURNING f.*;
```

`SKIP LOCKED` lets several workers claim rows without waiting for each other. At 118 fetches per second and 20 rows per claim, this is about 6 claims per second.

**Permit before claim:** The worker takes quota first. Work that cannot run stays in the table, where its priority can still change. If I pushed all due work into a queue first, an urgent refresh would wait behind old items.

**The two-source example:** Source A allows 2 calls per minute, and source B allows 10. At minute 0, the pool for A gets two permits and claims m1 and m3, because they are in the higher lane. Fetch m2 waits in the table and runs at minute 1, which is still acceptable. The pool for B has its own permits, so m1 and m4 both start at minute 0. The wait on A never delays B.

**Setting the next due time:**

- After a success, `next_due_at = finish time + interval * random(0.9, 1.1)`. The random part spreads the load.
- I count from the finish time. A row that missed three periods during an outage then needs one fetch and not three.
- At launch, I spread the first due times across the interval with a hash of the merchant id.

**Adapting the interval:** Three fetches with no real change double the interval, up to twice the tier's value. A change above 5% halves it, down to the tier minimum. A daily job adds up the planned calls and stretches the lowest tier first when the plan exceeds the quota.

**Lanes:** Each source has four lanes: urgent, active, standard and long tail. Urgent work gets up to 10% of the permits. The active lane goes next, and the two lower lanes each keep a floor of 10% so that they never starve. Unused permits pass to the next lane.

### 2. Rate limits

- **One bucket set per source:** Redis holds a token bucket for the short limit and a counter for the daily limit. One Lua script checks both, so all workers share the same quota.
- **Limits per token:** Some providers also limit each merchant's access token. The script takes a second key for that case. If a claimed row fails this check, I move its due time and release it.
- **One permit pays for one HTTP call:** A retry needs a new permit. Hidden retries inside an HTTP client would break the quota, so I turn them off.
- **Provider signals win:** On a 429 response for our whole app, I pause the source for the time in `Retry-After`. If only one merchant's token is over its limit, I pause that token alone. I also lower our bucket when the provider's headers report less quota than we expect.
- **Limiter outage:** Workers stop fetching. Old data is acceptable for a few minutes, and losing API access is not.

**Separate pools:** Each source has its own connections, timeout and concurrency limit. A slow TikTok API can fill only the TikTok slots.

### 3. Errors and retries

| Result | Action |
|---|---|
| `ok` | Write the observations, reset `fail_count` and set the next due time |
| `not_modified` | Update `checked_at`, reset `fail_count` and set the next due time. Write no new observation. |
| `not_found` | Record the status, and check again after 30 days |
| `auth_error` | Set the row to `needs_auth`, stop calling and ask the merchant to link again |
| `rate_limited` | Pause the source or the token that hit its limit, and release the row without counting a failure |
| timeout or 5xx | Retry after a random delay up to `min(6 h, 1 min * 2^fail_count)` |
| parse or validation failure | Quarantine the response, keep the old value, set a due time with the same backoff and alert if the rate is high |

After 8 failures in a row, I park the row and list it for review. If most calls to a source fail, a circuit breaker stops the pool and sends one probe per minute.

### 4. Crashes and duplicate work

A fetch can run twice, because a worker may die after the call and before the commit. The lease ends after 2 minutes, and another worker claims the row with a new `fetch_id`.

The commit includes `WHERE fetch_id = $mine`. A slow worker that lost its lease changes no rows, so its transaction rolls back. A repeated read of an outside source has no side effect, so the only cost is one extra permit.

### 5. Choosing between sources

I use one order for the address, the country and the start year:

1. An active staff override wins. Staff need the last word for fraud and legal corrections.
2. Verified merchant input comes next.
3. A structured provider, such as the address API, follows.
4. A validated wiki value is last.

Within one rank, the higher confidence wins, and the newer observation breaks a tie. An observation past its maximum age loses to a fresh one from the next rank down. Staff overrides end only when they expire or are revoked. Merchant input does not age out, but I ask the merchant to confirm it when a provider disagrees.

A follower count has one valid source, which is the platform itself. No ranking is needed.

The resolver is a pure function of the observations, the overrides and the policy. I can run it again at any time and explain every value. The losing values stay in the table for audit.

### 6. Wiki ingestion and data quality

- **Fetch:** Send the stored ETag, so an unchanged page costs little. Use the site's change feed if it has one.
- **Parse:** Read the structured infobox fields first, and save the parser version with each value.
- **Check values:** The country must map to an ISO code. The start year must fall between 1500 and this year. A count must not be negative.
- **Check changes:** I hold back a follower count that falls by more than 50%, and I fetch it again in 10 minutes. If the second value agrees, I accept it, because real drops do happen.
- **Check identity:** A page for a different company with the same name passes every other check. Only confirmed links in `source_link` can feed a profile.

### 7. Follower history

The current count sits in the profile for fast reads. Every accepted change of a count also goes to the history store. A chart carries the last value forward across fetches that found no change, so the history storage figures above are upper bounds. I keep raw points for 90 days and daily rollups after that. A chart query reads one merchant and one platform, so the store sorts by those two keys and then by time.

### 8. Telling other systems

The outbox row commits together with the profile, so a change cannot be saved without its event. Change data capture sends the outbox to Kafka with the merchant id as the key. Each event carries the version, and a consumer ignores any version that is not newer than its own.

Follower counts change at almost every fetch. Every accepted change goes through the outbox, because the cache and the history store need all of them. Search and ads features do not need each small change. A small filter job gives them a separate topic, which carries a follower event only when the count has moved by 1% or more since the last event that it sent. A fetch with no change produces no event, so cached profiles also expire after 10 minutes to pick up the new `checked_at`.

- **Deletion:** The event is a tombstone, and consumers remove the merchant.
- **Expiry:** A sweeper finds values past their maximum age, marks them `stale` and publishes a new version.
- **Rollback:** I mark all observations from the bad parser version as invalid and resolve those merchants again. The repaired profile gets a higher version. Consumers would ignore a lower one.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Schedule in PostgreSQL | One transaction covers the result and the next due time | The table is polled | The claim rate reaches thousands per second |
| Workers pull after getting a permit | Priority stays flexible, and no queue is needed | The claim logic is custom | A team already runs a workflow engine |
| Polling | It works with every provider | It spends calls on unchanged data | A provider offers webhooks, and polling then becomes a slow safety check |
| Observations kept apart from the profile | Audit, repair and new policies are easy | More storage and a resolver to run | Only one source per field exists |
| Tiers plus adaptive intervals | Quota goes where it matters | Freshness is harder to explain | The quota is far above the demand |
| Stored values on reads | Reads are fast and survive outages | Values can be hours old | A product truly needs a live number |

**Why no delay queue:** Amazon SQS caps a message delay at 15 minutes, and our intervals are hours to months. A message in a queue is also hard to reprioritize.

**Why no workflow engine first:** A durable timer for each of 24.5M pairs would work. It adds a large system for a job with one step and one retry rule.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A provider is down for 6 hours | About `3.51M / 4 = 0.88M` Instagram fetches run late | Serve old values, open the breaker, then drain by lane within the quota |
| A quota is cut | The low tiers slow down | Lanes protect active merchants, and the planner sets new intervals |
| The database primary fails | Fetches and writes pause | Reads use Redis and replicas, and leases expire after failover |
| Redis limiter fails | Fetching stops | Alert, and resume from a conservative bucket |
| Redis cache fails | Reads move to replicas | Shed low-priority readers and refill slowly |
| A provider changes its format | Parse failures rise | Quarantine, keep old values and fix the adapter |
| CDC stops | Consumers fall behind | The outbox keeps the events, and consumers catch up in version order |

**Catching up after the outage:** The normal plan leaves `4.0M - 3.51M = 0.49M` calls per day if I also use the reserve. A backlog of 0.88M then clears in about 1.8 days. Active merchants recover first, because their lane runs first.

**Main metric:** I measure lateness as `(now - next_due_at) / interval` for each source and lane. The target is that 95% of active rows stay below 0.5. A plain count of successful calls can look healthy while one tier gets nothing.

**Other metrics:**

- Quota used against quota planned, for each source
- Error classes and p99 latency for each source
- The share of values quarantined, by parser version
- Conflicts between sources, by field
- Outbox age and consumer lag
- Read p99 latency and cache hit rate

**Alerts:** I page when active lateness passes 1.0 for 30 minutes, when any source returns repeated 429 responses, or when read errors rise. A rise in quarantined values opens a ticket.

**Tests:** A fake provider enforces a strict quota and injects slow calls, 429s and 5xx errors. The test kills workers at random. It then checks that the quota was never exceeded and that every row was fetched.

## **Follow-ups:**

1. **Do all merchants have the same fields?** They do, and each field can be empty. I return a status with each empty field, and I create schedule rows only for linked sources.
2. **How do you arrange calls with different frequencies?** Each source has its own intervals, quota and workers. The due time on each row drives the work, and the permit controls the speed.
3. **What if the quota is cut in half?** Instagram falls to 2.0M calls per day, and 1.8M remain after the reserve. The active lane keeps its 1.2M. The long tail keeps its 10% floor of 0.18M, so its cycle becomes `3.6M / 0.18M = 20` days. The standard lane gets 0.42M, so its cycle becomes `1.8M / 0.42M`, or about 4.3 days. I would then ask for batch access or more quota.
4. **What if a worker dies?** The lease expires after 2 minutes, and another worker repeats the fetch. The `fetch_id` check stops the old worker from writing late.
5. **How does refresh now work?** It moves the row to the urgent lane with a due time of now. The commit puts the row back in the lane of its tier. If the value was checked in the last 15 minutes, I return it instead. Each merchant also has a daily limit on refreshes.
6. **Which start year do you show?** Verified merchant input beats the wiki. I keep both values, show the source, and flag the conflict for review if the gap is large.
7. **How do you undo a bad parser?** I mark its observations as invalid, parse the stored raw pages with the fixed version, and resolve again. New parsers first run on 1% of pages, and I compare the results with the old version.
8. **What if a merchant is deleted during a fetch?** Deletion sets the profile status and removes the schedule rows. The commit finds no matching `fetch_id`, so the result is dropped. A purge job then deletes the observations, history, raw files and access tokens.
9. **How do you add a platform?** I add an adapter, a `source_config` row and a worker pool. The follower field is keyed by platform, so the profile schema stays the same. I start with a small quota and spread the first fetches over a week.
10. **What changes at 100 million merchants?** The rate grows to about 1,200 fetches per second. I shard the database by merchant id, and workers claim from each shard. The quotas do not grow by themselves, so batch endpoints and webhooks matter more than extra servers.

## **What a strong answer shows at each level:**

| Level | What the interviewer should see |
|---|---|
| Mid-level | The candidate separates reads from fetches, uses async workers with retries, and keeps limits per source. The data model handles missing fields. |
| Senior | The candidate does the quota arithmetic and finds that the first plan does not fit. The answer covers due times, leases, priority lanes, idempotent commits and a clear order between sources. |
| Staff | The candidate treats quota as a budget and links freshness to business value. The answer covers repair after bad data, provider terms, a plan to add sources cheaply, and a start on one database. |

**Common mistakes:**

- One cron job or one shared queue serves every source, so one slow provider blocks the rest.
- The design calls a provider during a profile read.
- Retries do not count against the quota.
- The answer spends 20 minutes on storage and reaches scheduling too late.
- A missing value, a failed fetch and a deleted account all appear as null.
