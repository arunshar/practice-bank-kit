# d035: URL shortener, full design answer

**Short version:** A random 10-character code is the key of a replicated key-value store. Stateless redirect servers read through a short-lived cache and check expiry on every request. The store is sized to carry the full peak alone, so the cache lowers latency but is not needed for correctness.

**Plan for a 75-minute round:** The report gives no length, so 75 minutes is an assumption. Spend 8 minutes on questions, 7 on sizing, 10 on the API and data model, 15 on the diagram, 25 on deep dives and 10 on failures and questions. The reported round was very interactive, so stop after each part and ask where the interviewer wants to go.

**Clarify:**

I would ask these questions and offer a default for each one.

| Question | Default I take |
|---|---|
| How many links and redirects per day? | 10 million links and 1 billion redirects |
| How fast must a disabled link stop? | Normally under 10 seconds |
| May the same address have many codes? | Yes |
| Can an owner edit the destination? | No in the first version |
| Are click counts part of the product? | Yes, but late counts are fine |
| Is a link ever secret? | No, a code is public and is not a permission check |

The second question matters most. It decides how much we may cache.

**Scale:**

- **Creations:** 10,000,000 / 86,400 = 116 per second on average. The peak is 10 times that, or about 1,160 per second.
- **Redirects:** 100 x 116 = about 11,600 per second on average and about 116,000 at peak.
- **Records:** 10 million x 365 x 5 = 18.25 billion.
- **Raw storage:** 18.25 billion x 500 bytes = 9.1 TB. The 30-day cleanup delay adds about 1.6%, which I ignore.
- **Stored size:** Three replicas give 27.4 TB. A 30% allowance for indexes and compaction gives about 35.6 TB.
- **Store nodes:** At 1 TB per node, the cluster needs about 36 nodes. At peak with no cache, each node serves 116,000 / 36 = about 3,200 point reads per second if reads spread over all replicas. I assume that an SSD node can do this, and a load test must confirm it.
- **Cache memory:** Entries live at most 60 seconds. Even if every peak request opened a different link, the cache would hold 116,000 x 60 = 7 million entries. At 600 bytes each, that is about 4.2 GB per copy. Request rate, not memory, sets the number of cache nodes.
- **Click events:** 1 billion per day x 100 bytes = 100 GB per day, or about 11.6 MB per second at peak.

Two conclusions follow. This is a read-heavy system of small point lookups, and one database machine is not a safe home for it. The write rate is modest, so a conditional insert for each new link is affordable.

**API:**

```
POST /links
  Headers: Authorization, Idempotency-Key
  Body:    { "url": "<long address>", "expires_at": "2027-01-31T00:00:00Z" }
  201      { "code": "aB3dE5gH7k", "short_url": "<short-domain>/aB3dE5gH7k",
             "expires_at": "2027-01-31T00:00:00Z" }
  400 bad address or expiry | 401 no login | 409 key reused with a different body
  422 address refused by the safety check | 429 too many requests

GET /{code}
  302 Location: <original URL>, Cache-Control: no-store
  404 unknown code | 410 expired, disabled or blocked | 503 store unavailable

DELETE /links/{code}
  204 turned off, and a repeat call also returns 204
  401 no login | 404 unknown code, or a code that the caller does not own
```

I choose 302 because a browser may keep a 301 for a long time. A stored 301 would skip our expiry check, our turn-off check and our click count. The `no-store` header makes that choice explicit.

The redirect must never return 404 when the store is down. A 404 tells the caller that the link does not exist, and that would be false.

**Data model:**

`links` is a key-value table. The code is the primary key, and a hash of the code picks the shard.

| Field | Purpose |
|---|---|
| `code` | Primary key and shard key |
| `original_url` | Destination |
| `owner_id` | Used to authorize a turn-off |
| `created_at` | Audit |
| `expires_at` | Checked on every redirect |
| `status` | `active`, `disabled` or `blocked` |
| `version` | Grows on every change and stops stale cache writes |
| `create_id` | Lets a retry recognize its own row |
| `purge_at` | Time when background cleanup may delete the row |

`idempotency` has the key `(owner_id, idempotency_key)`. It stores a hash of the request body, the chosen code and the `create_id`, and it is deleted after 24 hours.

`links_by_owner` has the key `(owner_id, created_at, code)`. It is built from the change stream and serves an owner's list page. It may lag, and redirects never read it.

A key-value store fits because every hot query is a lookup by one key. A sharded relational database would also work. I would choose it if the team already ran one well.

**Architecture:**

```
                      +------------------+
 owner --POST/DELETE->|  Link service    |--> safety check (lists, scanner)
                      |  (stateless)     |
                      +--------+---------+
                               | conditional write
                               v
                      +------------------+   change    +---------------+
                      |  Link store      |---stream--->| Invalidator   |
                      |  sharded by code |             | Owner index   |
                      |  3 zones, RF=3   |             +-------+-------+
                      +--------^---------+                     | "disabled" marker
                               | miss                          v
 visitor --GET--> LB --> Redirect service --------->  Shared cache (60 s)
                         (stateless, 5 s local cache)
                               |
                               +--> event queue --> click counts, abuse signals
```

- **Create path:** The link service checks the login, the rate limit, the address and the safety list. It claims the idempotency key, inserts the link and replies only after a quorum of replicas has stored it.
- **Redirect path:** The server looks in its local cache, then the shared cache, then the store. It checks `status` and `expires_at` every time, even on a cache hit. It answers and then sends a click event in the background.
- **Separate services:** Creation and redirects scale and deploy apart. A bad release of the creation service cannot stop redirects.

**Deep dives:**

### 1. Making the code

I draw 10 Base62 characters from a cryptographic random source. That gives 62^10, or about 8.4 x 10^17 codes.

| Length | Possible codes | Share used after 18.25 billion links | Random guesses per real link |
|---|---|---|---|
| 7 | 3.5 x 10^12 | 0.52% | about 190 |
| 8 | 2.2 x 10^14 | 0.0084% | about 12,000 |
| 10 | 8.4 x 10^17 | 0.0000022% | about 46 million |

Seven characters would be enough for uniqueness, but someone could find real links by guessing. Ten characters make guessing expensive.

A collision is still possible. The expected number over five years is n^2 / 2N, which is about 200 in total. The insert therefore says "write only if this code is absent", and the service draws a new code when that condition fails. A read followed by a plain write would be wrong, because two servers could both see a free code.

**Alternatives:**

- A counter written in Base62 has no collisions and gives shorter codes. It needs a shared range allocator, and neighbors are easy to guess.
- A shortened hash of the address collides and still needs the conditional insert. It also gives one code per address, which conflicts with requirement 5.
- A pool of codes made in advance moves the work off the request path, but it adds a service to run. At 1,160 creations per second we do not need it.

### 2. Safe retries on creation

A client may time out after the link was stored. The idempotency row and the link row can live on different shards, so I do not assume one transaction across them. Each step is safe to repeat.

1. Pick a code and a `create_id`. Insert the idempotency row only if the key is absent.
2. If the row exists, compare the body hash. Return 409 on a mismatch. Otherwise use the stored code and `create_id`.
3. Insert the link only if the code is absent.
4. If the code is taken, read that row. The same `create_id` means that an earlier attempt succeeded, so return it.
5. A different `create_id` means a real collision. Swap the code in the idempotency row with a compare-and-set, and go back to step 3.

If a server dies between steps 1 and 3, the next retry completes the work with the same code.

### 3. Expiry

The redirect server compares `expires_at` with its clock on every request. Background deletion only saves space, and it may run hours late without harm. The cache lifetime is the smaller of 60 seconds and the time left on the link. Servers sync their clocks, and an error of a few milliseconds is acceptable here.

### 4. Turning a link off

The service sets `status = disabled` and raises `version` in the store. The change stream then drives the invalidator.

Simply deleting the cache entry has a race. A reader can load the old row, pause, and write it back after the delete. I avoid that in this way:

- The invalidator writes a small "disabled" marker with the new version, and it keeps the marker for 60 seconds.
- A cache write succeeds only if its version is not older than the cached version.
- A redirect request times out after 1 second, so an old read cannot outlive the marker.
- A replica leaves the read pool when its lag passes 1 second, so it cannot supply an old row after the marker ends.

**Delay bound:** In the normal case, the stream takes about 1 second and the local cache keeps an entry for up to 5 seconds. That is about 6 seconds. If the message is lost, an old row can still be read for about 1 second of replica lag, and the slow request can take 1 more second to write it to the cache. The shared entry then lasts up to 60 seconds, and the local copy adds 5. The worst case is about 67 seconds.

### 5. Hot links

A hash of the code spreads links evenly, but it cannot split one popular link. The local cache handles that case. With 50 redirect servers and a 5-second local lifetime, a hot link sends at most about 50 / 5 = 10 reads per second to the shared cache, provided that each server merges equal requests in flight.

Unknown codes are cached as "missing" for 5 seconds. That entry has version 0. After the insert, the link service writes the new link to the shared cache with a higher version, so it replaces the "missing" entry and the link works at once. If that cache write fails, the "missing" entry still ends within 5 seconds. A local "missing" entry could hide a new link for up to 5 seconds, so I keep "missing" entries only in the shared cache.

### 6. Abuse

- Accept only `http` and `https`. Reject control characters, embedded logins and links to our own short domain, because those can form loops.
- Limit creation by account and by network address.
- Check each address against lists of harmful sites before the link goes live. Check again later, because a safe page can turn harmful.
- An operator can set `blocked`, which uses the same path as a turn-off.
- If a scanner opens the page, run it in an isolated network. Resolve the name, refuse private and metadata addresses, pin the resolved address, and repeat the check after every redirect. This prevents server-side request forgery.
- Limit clients that produce many 404 answers, because they are probably guessing codes.

**Trade-offs:**

| Choice | What we gain | What we give up |
|---|---|---|
| Random codes | No coordination and hard guessing | Longer codes and rare retries |
| 302 with `no-store` | Control over expiry, turn-off and counts | Every click reaches us |
| 60-second shared cache | A small cache and a clear delay bound | More store reads than a long lifetime |
| Store sized for the full peak | Safety when the cache fails | Idle capacity on normal days |
| Replica reads on a miss | Availability and spread load | A brief stale state after a turn-off |
| Asynchronous click events | Fast redirects | Some events may be lost |

A new link needs special care with replica reads. A visitor could open it before one replica has it. On a "not found" from a replica, the redirect server therefore repeats the read at quorum before it answers 404. Limits on 404 traffic keep that extra cost small.

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| One zone is lost | Two replicas remain, so quorum reads and writes continue. With no cache at peak, the 24 remaining nodes would each serve about 4,800 reads per second, so the load test must cover that rate |
| Shared cache is down | Servers use local caches and the store, with a cap on reads in flight |
| Store shard is slow | Merge requests, try one other replica, then return 503 |
| Two replicas of a shard are lost | Creations for that shard draw a new code on a healthy shard. Known links still work from the last replica, but a turn-off returns 503 until quorum is back |
| Idempotency shard is lost | Affected creations return 503, and the client retries |
| Safety check is down | Creation returns 503, and redirects continue |
| Event queue is down | Drop events after a small buffer fills, and count the drops |
| Invalidator is behind | The 60-second lifetime still bounds the delay, and an alert fires |

When a shard has one replica left, the quorum check for an unknown code cannot run. The server returns 503 in that case and never guesses 404.

**What to watch:**

- Redirect success rate and p50, p99 and p99.9 latency. A 99.99% target allows about 53 minutes of failure per year.
- Hit rate for each cache layer, and store reads per shard.
- Age of the oldest message in the change stream, plus a probe that disables a test link and times the result.
- Code collision retries. A sudden rise suggests a broken random source.
- Rates of 404, 410, 429 and 503, and the number of blocked links.
- A synthetic check that creates a link, opens it, disables it and confirms the 410.

**Follow-ups:**

1. **Custom codes:** Use the same table and the same conditional insert, but return 409 when the name is taken. Keep a reserved-word list. Do not allow custom names of exactly 10 or 11 characters. Random codes use 10, and follow-up 5 needs 11.
2. **Instant turn-off:** Remove the caches from the decision. Every redirect reads the status at quorum, or the cache holds a lease that the store must revoke before the turn-off returns. Both options cost latency and availability. I would offer this only for links that need it.
3. **Half of all traffic on one link:** That is about 58,000 requests per second. The local caches serve almost all of it, and we add redirect servers for the request rate. The store sees almost none of the load.
4. **Cache outage at peak:** The store is sized for 116,000 reads per second, or about 3,200 per node. One hot link would still overload its three replicas, so local caches and request merging must stay on. A cap on reads in flight returns 503 to some requests and protects the rest. The cache refills gradually after it returns.
5. **Two regions:** Send visitors to the nearest region and copy links between regions in the background. New codes get one extra leading character that names the home region, so two regions can never issue the same code. These codes have 11 characters. The older 10-character codes all belong to the first region, so the length tells the two kinds apart. Custom names carry no region character, so the first region claims all of them. If a code is missing locally, ask its home region before answering 404. For a custom name, that is the first region. Turn-offs go to the home region and take longer to reach the other one.
6. **Click counts:** Send events to a queue with a unique event id. A stream job removes duplicates and adds up counts per link and minute. Drop or shorten network addresses for privacy. A billing product would need a durable log before the redirect, and that would add latency.
7. **Editable destination:** Raise `version` on each edit and reuse the turn-off path. The same delay bound applies. Run the safety check again, because an owner could swap a safe page for a harmful one.
8. **Same code for the same address:** I would not do this by default. Two owners need separate expiry, turn-off and counts. If the product wants it, add a table keyed by owner and address hash.

**What a strong answer shows at each level:**

These bands are coaching guidance written for this bank. The report did not state a level or a rubric.

- **Mid-level:** The candidate gets the sizing right, gives a clean API and uses the code as the key. The insert is conditional, and expiry is checked on read. The design has a cache and names 404 and 410 correctly.
- **Senior:** The candidate also explains 302 against 301, safe retries, hot links and a cache outage with numbers. The candidate states the turn-off delay without being asked, and finds the stale write race.
- **Staff:** The candidate ties the caching choice to a product decision about turn-off delay. The candidate gives a region plan, a safety process and measurable service targets. The candidate also says what to leave out of the first version, and why.

**Common mistakes:**

- The candidate says that turning off a link is instant while caches still hold it.
- The candidate relies on background deletion for expiry.
- The candidate spends 20 minutes on Base62 and never reaches failures.
- The candidate returns 404 when the database is unavailable.
