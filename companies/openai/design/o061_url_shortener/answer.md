# o061: URL shortener, answer

**Short answer:** Store one row per code, and make the code the primary key. Generate a random seven-character Base62 code and insert it only if it is absent, so the database guarantees that a code has one destination. Serve redirects from a cache in front of that table. Check status and expiry on every redirect, and return a 302.

**Plan for the round:** Other reports put system design rounds at 60 minutes, although the listing for this question shows no length. Spend 6 minutes on scope, 5 on arithmetic, 6 on the API and data model, 10 on one end-to-end flow, 25 on deep dives and 8 on failures and questions.

**Order matters:** Clarify the scope, draw one complete flow and only then go deep. Draw version 1 of the diagram first, and add a part only when a number or a question calls for it. Diagrams take time, so practice this one on a live drawing board.

## **Clarify:**

Ask these questions, then state the default if the interviewer leaves the choice to you.

| Question | Default |
|---|---|
| How many creates and redirects happen per day? | 10 million creates and 1 billion redirects |
| How long do links live? | Five years, or an earlier time set by the caller |
| Can a link's destination be edited? | No, only its status can change |
| Must a new link work at once? | Yes, as soon as the create call returns |
| Must codes be hard to guess? | They should not be sequential, but links are public |
| Do we need custom aliases or analytics? | Neither is in the first version |
| Is one region enough? | Yes, across three availability zones |

**Priorities:** Redirect availability comes first, because a failed redirect breaks a link that somebody already shared. Uniqueness of codes is never relaxed. A failed create is less harmful because the caller can retry.

## **Scale:**

All inputs are assumptions. Say so, and offer to change them.

**Requests:**

```text
Creates, average    10,000,000 / 86,400          =    116 per second
Creates, peak       116 x 5                      =    579 per second
Redirects, average  1,000,000,000 / 86,400       = 11,574 per second
Redirects, peak     11,574 x 5                   = 57,870 per second
```

**Storage:** This is links per day times retention days times bytes per link.

```text
Links in five years  10,000,000 x 1,825          = 18.25 billion
Raw data             18.25 billion x 500 bytes   = 9.1 TB
Three copies         9.1 TB x 3                  = 27.4 TB, before indexes
```

**Code length:**

```text
62^6 = 56.8 billion     18.25 billion links fill 32% of it
62^7 = 3.52 trillion    18.25 billion links fill 0.52% of it
```

Seven characters are enough for uniqueness. Even in year five, a random code collides with an existing one only about once in 193 tries.

**Cache size:** Entries live for at most five minutes. The cache cannot hold more links than there are requests in that window.

```text
Upper bound on entries  57,870 x 300 seconds     = 17.4 million
Upper bound on memory   17.4 million x 700 bytes = 12.2 GB
```

Creates also fill the cache. They add at most 579 x 300 = 174,000 entries, or about 1%. The 700 bytes include an allowance for cache overhead. The true size is smaller because popular links repeat.

**Database reads:** They depend on the hit rate, which I would measure.

```text
95% hit rate at peak    57,870 x 0.05            =  2,894 reads per second
80% hit rate at peak    57,870 x 0.20            = 11,574 reads per second
```

**Bandwidth:** A response of about 500 bytes gives 57,870 x 500 x 8 = 231 Mbit/s at peak. Bandwidth is not the bottleneck.

**Servers:** I assume 5,000 redirects per second per instance until a load test gives a real figure. Peak load needs 12 instances. I run 6 in each of three zones, so 12 remain after one zone fails.

**What the numbers say:** Writes are small. Total data is large for one machine but simple to partition. The hard part is a high read rate with uneven popularity.

## **API:**

```text
POST /links
  Headers:  Authorization, Idempotency-Key
  Body:     {"url": "https://...", "expires_at": "2027-06-01T00:00:00Z"}   (expires_at is optional)
  201       {"code": "aZ3kP9x", "short_url": "https://short.example/aZ3kP9x", "expires_at": "..."}
  400       invalid URL, unsupported scheme, URL too long, or expiry in the past
  409       the idempotency key was already used with a different body
  429       the caller is over its limit

GET /{code}
  302       Location: <long URL>, Cache-Control: no-store
  404       unknown code
  410       expired or disabled link
  429       too many requests from one source
  503       temporary failure, with Retry-After

PATCH /links/{code}
  Body:     {"status": "disabled"}
  200       only the owner or an abuse operator may call this
```

- **Create returns after the durable write:** The service never shows a code that a crash could lose.
- **302 is the default:** Browsers may cache a 301 for a long time, and then we cannot expire or disable the link for that visitor. I would use 301 only for links that are truly permanent.
- **410 is optional:** It tells the visitor that the link once existed. An API that wants to hide this fact can return 404 for both cases.

## **Data model:**

```text
links
  code         string      primary key, and hash partition key
  long_url     string
  owner_id     string
  created_at   timestamp
  expires_at   timestamp
  status       active | disabled
  version      integer     increases on each status change

idempotency_keys
  owner_id + key   string      primary key
  request_hash     string
  code             string
  delete_after     timestamp   24 hours after creation
```

**Store choice:** The main query is one read by one key, with no joins or range scans. A replicated key-value store such as DynamoDB fits, because it partitions by a hash of the code and supports conditional writes. PostgreSQL also works at the start, and its primary key gives the same uniqueness guarantee.

**Owner listing:** A page that lists a user's links would need an index on `owner_id` and `created_at`. I leave it out until someone asks for it, because every index adds write cost.

## **Architecture:**

**Version 1:** One load balancer, two or more stateless servers and one replicated database are correct and easy to run. Average load is about 11,600 key lookups per second, so I would load-test the database and add the cache when the test or the peak calls for it.

**Version 2 for the assumed peak:**

```text
              creates                          redirects
                 |                                 |
                 v                                 v
        +-----------------------------------------------+
        |        Load balancer, TLS, rate limits        |
        +-----------------------------------------------+
                 |                                 |
                 v                                 v
        +------------------+            +---------------------+
        | Create service   |            | Redirect service    |
        | validate, code,  |            | local cache, 5 s    |
        | conditional put  |            | check status+expiry |
        +------------------+            +---------------------+
             |         |                    |            |
             |         | fill               | lookup     | on a miss
             |         v                    v            |
             |      +--------------------------+         |
             |      | Redis, TTL up to 5 min   |         |
             |      +--------------------------+         |
             |                  ^                        |
             v                  | versioned update       v
        +------------------------------------------------------+
        | Links table, partitioned by hash(code), three zones  |
        +------------------------------------------------------+
                 |
                 +--> change stream --> cache updater, abuse scan
```

**Create path:**

1. Authenticate the caller and apply the rate limit.
2. Validate the URL and the expiry time.
3. Generate a random code.
4. Write the link and the idempotency key in one transaction. Each write succeeds only if its key is absent.
5. On a code collision, generate another code and try again. On an existing idempotency key, compare the request hash and return the original code.
6. Put the link in Redis if Redis is healthy, and return 201.

**Redirect path:**

1. Reject a code that has the wrong length or characters.
2. Look in the local cache, then in Redis, then in the table with a strongly consistent read.
3. Check status and expiry against the current time.
4. Return 302, 404 or 410.
5. After a miss, store the result for the shorter of five minutes and the remaining life of the link.

## **Deep dives:**

**1. Code generation:**

| Method | Good | Bad |
|---|---|---|
| Random code with conditional insert | It has no shared allocator, and codes have no order | A few inserts need a retry |
| Unique number in Base62 | It has no collisions and gives the shortest codes | Anyone can walk the codes, and it needs an allocator |
| Truncated hash of the URL | The same URL gives the same code | Collisions still need handling, and separate expiry times conflict |

I choose random codes from a cryptographic generator. The table rejects a duplicate, so correctness does not depend on luck. At 0.52% full, the expected number of inserts per link is 1 / (1 - 0.0052), or about 1.005. After five failed tries the service returns an error and raises an alarm, because that pattern means a bug.

If the interviewer prefers the numeric method, an allocator leases a range of one million IDs to each server. At peak, 18 servers share 579 creates per second, so each handles about 32 per second and one range lasts about 8.6 hours. A crash wastes the rest of the range, which is harmless among 3.52 trillion codes. A range is never leased twice.

**2. Hot links:** Hash partitioning spreads different codes, but it cannot split one code. Suppose that one link gets 50,000 requests per second.

- Without a local cache, a single Redis shard receives all 50,000 requests.
- With a five-second local cache on 18 servers, that shard receives about 18 / 5 = 3.6 lookups per second for the link.
- Request coalescing makes this true. When an entry is absent, one request per server fetches it and the others wait for that result.
- A small random cut to each TTL stops the servers from refreshing together.

A CDN is the next step if traffic is global or if one link exceeds what the fleet can serve. The edge then needs a short TTL, and disabling a link needs a purge call.

**3. Reads right after creation:** A new link must work when the create call returns. The create service fills Redis, and a miss goes to a strongly consistent read, so replica lag cannot produce a false 404. Unknown codes are cached for only five seconds. This negative entry counts as version 0, so a slow reader cannot write it over a real link. A successful create overwrites that negative entry in Redis, but a server's local negative entry can remain for up to five seconds. The Redis entry can remain just as long if the fill fails. This needs someone to request a random code just before it is assigned, so I accept it. Custom aliases make it likely, so I would not cache negative results locally in that case.

**4. Disabling a link and stale caches:** Deleting the cache entry has a race. A slow reader may load the old row, and then write it to the cache after the delete.

- The updater therefore writes the new row, with its version, into Redis.
- Redis accepts a write only if its version is at least the stored version. A small script makes the check and the write atomic.
- The slow reader carries an older version, so its write is rejected. Request timeouts are far shorter than the five-minute TTL, so the newer entry is still there when the slow write arrives.

In the normal case, the link stops within the stream delay plus five seconds. If the updater fails, it stops after about 300 + 5 = 305 seconds. A read that was already in progress can add its own short timeout to that. State this bound to the interviewer. A stricter promise needs a shorter TTL and more database reads.

**5. Expiry and code reuse:** Expiry is a rule that every redirect checks. A background job only recovers space, so a late job never keeps an expired link alive. That job must not delete the whole row, because the generator could then issue the same code again. An old printed link would lead to a new destination. The job removes `long_url` and keeps a small tombstone with the code and status. At 100 bytes each, tombstones for 18.25 billion links take about 1.8 TB.

**6. Idempotent creates:** A client may time out after the row was written, and then retry. The idempotency key makes the retry return the first code. The key and the link share one transaction, so a crash cannot leave one without the other. Keys last 24 hours, and this limit belongs in the API documentation.

**7. Security and abuse:**

- Accept only `http` and `https`. Reject control characters, so nobody can inject headers through `Location`.
- Reject links that point back to our own short domain, because they can form loops.
- Check destinations against a phishing list at creation and scan them again later, since a site can turn malicious after the link exists.
- Limit creates per account. Limit unknown-code requests per source, because a high rate of 404 responses suggests that someone is scanning codes.
- Serve redirects from a domain that has no login cookies.
- Do not fetch the destination on the redirect path. A preview feature needs a separate fetcher that blocks private addresses, including after DNS lookup and after each redirect. This prevents server-side request forgery (SSRF).

**8. Hashing in three places:** The listing tags this question with hashing, so keep the three uses apart.

- **Hash to make a code:** Take SHA-256 of the URL, reduce it modulo 62^7 and write it in Base62. With 18.25 billion different URLs, the expected number of colliding pairs is about n^2 / 2N. That is (18.25 x 10^9)^2 / (2 x 3.52 x 10^12), or about 47 million. A plain hash is therefore unsafe without a check. On a collision with a different URL, add a counter to the input and hash again.
- **Hash to place a row:** The store hashes the code to choose a partition. Codes are random already, so load by key count is even. At 1 TB per node, 27.4 TB with a 30% allowance needs about 36 nodes. The same hash cannot split one hot code, as deep dive 2 explains.
- **Hash to place a cache entry:** Plain `hash(code) mod N` moves most keys when N changes. Going from 10 to 11 shards moves about 10 / 11, or 91% of them, and the misses hit the table together. Consistent hashing or a fixed set of hash slots moves only about 1 / 11, or 9%.

## **Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| 302 with no browser caching | Expiry and disabling work for everyone | Every visit reaches our service |
| Random codes | No allocator, and no visible order | Codes are longer than small sequential IDs |
| Strongly consistent reads on a miss | New links work at once | Each such read costs more than an eventual read |
| Two cache layers | One hot link cannot overload a shard | Disabled links can remain live for a bounded time |
| Key-value store | Simple partitioning and fast key reads | Ad hoc queries need another store |
| New code for each request | Owners and expiry times stay independent | The same URL may be stored several times |
| Tombstones | Old links never change meaning | About 1.8 TB of extra data after five years |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One server or zone fails | Capacity drops by up to a third | Health checks remove it, and the other 12 servers carry the peak |
| Redis fails | Up to 57,870 reads per second could reach the table | Use short timeouts, keep local caches, limit concurrent table reads and return 503 for the excess |
| Links table is unavailable | Creates fail, and uncached redirects fail | Return 503 with Retry-After, and keep serving unexpired cached links |
| Cache updater falls behind | Disabled links live longer | Alarm on stream age, and rely on the 305-second bound |
| Bad deployment | Redirects break everywhere | Release to one zone first, and roll back on an error-rate alarm |
| Operator deletes data | Links are lost | Use point-in-time recovery, and practice the restore |

Never turn a storage error into a 404. A timeout means that the answer is unknown, and a cached false 404 would hide a working link.

**Targets:** 99.99% redirect availability allows about 53 minutes of failure per year. Count 5xx responses and timeouts as failures. A correct 404 or 410 counts as a success.

**Metrics:**

- redirect latency at p50, p99 and p99.9, split by cache hit and miss
- rates of 302, 404, 410, 429 and 5xx responses
- hit rate of each cache layer, and the request share of the top 100 codes
- table throttling, and code collisions per thousand creates
- cache updater delay, and time from a disable request to the last redirect
- a synthetic check that creates a link and opens it every minute in each zone

## **Follow-ups:**

The listing shows no follow-ups. These are likely ones, written for practice.

1. **Custom aliases:** Add an optional `alias` field and use the same conditional insert. A taken alias returns 409, and the service does not retry with another name. Keep a list of reserved words such as `links` and `health`. Give aliases a different length from generated codes, so the two groups never compete.
2. **Click analytics:** The redirect service adds an event to a bounded in-memory buffer and sends batches to a stream. A consumer writes hourly counts per code. If the stream is slow, the service drops events and counts the drops, so analytics can never block a redirect. One billion events per day at 100 bytes is 100 GB per day before compression. Counts are approximate unless events have IDs and the consumer removes duplicates.
3. **Several regions:** Copy the table to each region and serve redirects locally. A conditional insert usually protects uniqueness only inside one region, so two regions could accept the same code. I would send all creates to one home region first. If creates must survive the loss of that region, each region gets its own part of the code space. A new link may take a moment to reach other regions, so a local miss should check the home region before it returns 404.
4. **Malicious link:** An operator sets the status to `disabled`. The link normally stops within seconds, and the bound is 305 seconds if the updater fails. For urgent cases, the service can also push a small block list to every redirect server.
5. **Same code for the same URL:** This saves space but joins owners who should be separate. If the product wants it, store a second table keyed by owner and a hash of the normalized URL. Limit it to links with the same expiry time.
6. **Ten times the traffic:** Peak redirects reach about 579,000 per second. Add a CDN with a short TTL first, because it removes repeated reads near the visitor. Then add redirect servers and Redis shards. Five-year data grows to 91 TB, and links fill about 5.2% of the seven-character space. Move new links to eight characters if guessing becomes a concern.
7. **One week and two engineers:** Build version 1 with one database, random codes, expiry checks, URL validation, rate limits and a dashboard. Load-test it. Leave out Redis, streams and the CDN until the test shows a need.
8. **Links to private content:** Suppose that the short link opens a shared chat conversation. Seven characters are then too weak, because about 1 in 193 random guesses would hit a real link in year five. Use a random token of at least 22 Base62 characters, which holds about 131 bits. The page must also check that sharing is still on each time it opens, so the owner can revoke it. If only named people may read it, require a login, because anyone can forward a link.
9. **Why not just hash the URL?** A hash gives the same code for the same URL, which saves space. It still collides, it joins owners with different expiry times, and anyone can test whether a known URL was shortened. Deep dive 8 gives the collision count.

## **What a strong answer shows at each level:**

The listing shows no level, and these bands are coaching guidance written for this bank.

- **Mid-level:** The candidate designs both APIs, uses the code as the primary key and does the arithmetic. The insert is atomic, expiry is checked on every read, and the design has a cache. The candidate compares 301 with 302.
- **Senior:** The candidate starts simple and explains each added part with a number. The candidate also covers hot links, safe retries, cache failure and abuse without being asked. The candidate can defend random codes against a counter and a hash.
- **Staff:** The candidate finds the less obvious problems. Examples are the stale cache race, code reuse after cleanup, uniqueness across regions and false 404 responses during an outage. The candidate gives a bound for each guarantee, says what to leave out and plans the rollout and alarms.

**Common mistakes:** Some candidates check for a free code and then insert it in two separate steps, which allows a race. Others start with sharding and Kafka before they state a request rate. A third group recites a memorized design and does not adapt when the interviewer changes a requirement.
