# s104: URL shortener with a write spike, answer

**Short answer:** Split the service into a small create path and a large redirect path. The create path takes a code from a range of numbers that the server leased earlier. It appends the link to a replicated log and replies only after the log confirms the write. Workers then save the link to a sharded table. The redirect path reads a cache in the visitor's region, then the table, and returns a 302. The log absorbs the burst, and the confirmed append is the promise that no accepted create is lost.

**Plan for the 60 minutes:** Behavioral questions may take the first 15 to 20 minutes of a Microsoft round. Spend 5 minutes on requirements and the trade-off table, 4 on arithmetic, 4 on the API and data, 8 on the diagram, and the rest on the write spike and regions. The source advises writing both tables in the first five minutes.

## **Clarify:**

Ask these questions, and state the default if the interviewer leaves the choice to you.

| Question | Default |
|---|---|
| What does "without dropping" mean? | A success reply is a durable promise, and any other reply is safe to retry |
| How long does the burst last? | Ten minutes, all in one region |
| Must a new link work at once? | Yes, in the region that created it |
| Can a destination be edited? | No, a link can only be disabled |
| How long do links live? | Five years, or an earlier expiry |
| Are analytics required? | They are optional and may lose a few events |
| Are codes secret? | No, but nobody should be able to list them in order |

**Priorities:** Redirect availability comes first, because a failed redirect breaks a link that is already shared. One code must never point to two destinations. A slow create is acceptable, but a lost create is not.

## **Scale:**

The daily totals come from the question. The peak factor and capacities are my assumptions.

```text
Creates, average      1,000,000 / 86,400            =     12 per second
Creates, burst        given                         =  1,000 per second, 86 times the average
Redirects, average    1,000,000,000 / 86,400        = 11,574 per second
Redirects, peak       11,574 x 5                    = 57,870 per second, all regions
```

**Storage:**

```text
Links in five years   1,000,000 x 1,825             = 1.825 billion
Raw data              1.825 billion x 500 bytes     = 912.5 GB
All copies            912.5 GB x 3 zones x 3 regions = 8.2 TB, before indexes
```

The source uses one billion links at 500 bytes, which is 500 GB. This load reaches one billion links after about 2.7 years.

**Burst size:**

```text
Bytes in the burst    1,000 x 700 bytes             = 0.7 MB per second in the log
Backlog               30 s table failover x 1,000   = 30,000 creates
Time to clear it      30,000 / (2,000 - 1,000)      = 30 seconds
```

The last line assumes that the workers can save 2,000 links per second and that the burst continues.

**Code length:**

```text
62^6 = 56.8 billion     enough for the count
62^7 = 3.52 trillion    1.825 billion links fill 0.05% of it
```

Six characters are enough for capacity, and the source suggests six. I choose seven because a random guess then finds a live link only about once in 1,930 tries. It also leaves room for wasted ranges.

**Cache:** I assume that a tenth of one year's links are active. That is 36.5 million links x 700 bytes = 25.6 GB per region. I would measure the hit rate, and I plan for 95%.

```text
Table reads at 95%    57,870 x 0.05                 =  2,894 per second, all regions
Table reads at 80%    57,870 x 0.20                 = 11,574 per second, all regions
```

**What the numbers say:** The write burst is small in bytes. A tested relational cluster could probably insert 1,000 rows per second directly. The log is still useful, because it keeps accepting creates while the table is slow or failing over. Say this aloud, since it shows that you did not add a queue by habit.

**Latency budget:** At a 95% hit rate, 5% of requests miss. The p99 request is therefore a cache miss, so the miss path must fit in 100 ms.

```text
Visitor to nearest region   40 ms
Gateway and service          8 ms
Cache lookup                 2 ms
Table read on a miss        15 ms
Total on a miss             65 ms, leaving 35 ms of margin
```

A lookup in another region adds perhaps 70 to 150 ms. It must stay well below 1% of requests.

## **API:**

```text
POST /v1/links
  Headers:  Authorization, Idempotency-Key
  Body:     {"url": "https://...", "expires_at": "...", "alias": "sale-2026"}    (last two optional)
  201       {"code": "k3Rt9Qa", "short_url": "https://short.example/k3Rt9Qa"}
  400       invalid URL, bad alias, or expiry in the past
  409       alias taken, or the idempotency key was used with a different body
  429       this caller is over its quota
  503       nothing was accepted, so retry with the same key, with Retry-After

GET /{code}
  302       Location: <long URL>, Cache-Control: private, no-store
  404       unknown code
  410       expired or disabled
  503       the answer is not known yet, with Retry-After: 1

PATCH /v1/links/{code}    {"status": "disabled"}     owner or staff only
GET   /v1/links/{code}/stats?from=...&to=...         counts by hour and country
```

## **Data model:**

```text
links                                      primary key and shard key: code
  code, long_url, owner_id, created_at, expires_at,
  status (active | disabled), version, payload_hash

id_blocks                                  one row per block of 100,000 numbers
  block_no (primary key), region, leased_to, leased_at

create_log                                 replicated log, partitioned by code
  code, long_url, owner_id, expires_at, created_at, payload_hash

idempotency (Redis, 24 hours)              key: owner_id + idempotency key
  code, payload_hash

clicks_hourly                              separate analytics store
  code, hour, country, count
```

**Store choice:** Every redirect is one lookup by one key. A relational store sharded by `code` works, and each redirect touches one shard. A key-value store such as Cosmos DB or DynamoDB also fits. I would choose the one that the team already runs.

**Clicks stay out of the link row:** The source lists a `clicks` column. Updating it would turn 57,870 reads per second into 57,870 writes per second. A popular link would also lock one row.

## **Architecture:**

```text
            creators                                   visitors
               |                                          |
               v                                          v
   +-----------------------------------------------------------------+
   |  Global front door (anycast or GeoDNS), TLS, quotas             |
   +-----------------------------------------------------------------+
               |            each region has all parts below  |
               v                                             v
   +------------------------+                    +------------------------+
   | Create service (6)     |                    | Redirect service       |
   | validate, take a code, |                    | local cache 5 s,       |
   | append, then reply     |                    | check status + expiry  |
   +------------------------+                    +------------------------+
     |         |        |                          |        |         |
     | lease   | append | fill                     | lookup | miss    | events
     v         |        |      +-------------+     |        |         v
 +--------+    |        +----> | Redis       | <---+        |    +-----------+
 | Block  |    |               | links, keys |              |    | Click     |
 | leases |    v               +-------------+              |    | stream    |
 +--------+  +----------------+                             |    +-----------+
             | Create log,    |                             |         |
             | 3 zones        |                             |         v
             +----------------+                             |    hourly counts,
               |        |                                   |    dashboard
               | batch  | repeated failure                  |
               v        v                                   v
         +---------+  +-------------+      +-------------------------------+
         | Workers |  | Dead-letter |      | Links table, sharded by code  |
         +---------+  | queue       |      | 3 zones, copied to 2 regions  |
               |      +-------------+      +-------------------------------+
               |                                            ^
               +--------------------------------------------+
```

On Azure the parts could be Front Door, Azure Cache for Redis, Event Hubs, and Azure SQL or Cosmos DB. Name products only after the roles are clear.

**Create path for a generated code:**

1. Authenticate the caller, check the quota, and validate the URL and expiry.
2. Take the next number from the leased block in memory, and turn it into a code.
3. Claim the idempotency key in Redis with "set if absent". If a claim exists with the same body, use its code. If the body differs, return 409.
4. Append the record to the log, and wait until copies in two zones confirm it.
5. Put the link in the regional Redis, and reply 201.
6. A worker reads the log in batches and inserts each row if the code is absent.

**Redirect path:**

1. Reject a code with bad characters or a bad length.
2. Look in the local cache, then in Redis, then in the regional table.
3. On a table miss, work out the home region from the code and ask it before answering 404.
4. Check status and expiry against the clock on every request.
5. Return 302, and put a click event in a bounded memory buffer.

## **Deep dives:**

**1. No accepted create is lost:** This is the question that the interviewer pressed in the report. Walk through each point where a create could vanish.

| Failure point | What happens |
|---|---|
| The server dies before the append | The caller gets no success reply, and it retries with the same key |
| The server dies after the append, before the reply | The link is safe, and the retry finds the claim and returns the same code |
| One log copy or one zone dies | Another confirmed copy takes over |
| A worker dies in the middle of a batch | It had not saved its position in the log, so another worker repeats the batch |
| A worker inserts the same record twice | The code already exists with the same payload, so the worker skips it |
| The table is down for minutes | The log keeps the records, and the workers catch up later |
| One record always fails | After five tries it moves to the dead-letter queue, an alarm fires, and staff replay it |
| The log itself is down | The create service inserts into the table directly, and returns 503 if that also fails |

Three rules make this work:

- **The append comes before the reply:** Returning a code while the record sits only in server memory would break the promise.
- **The worker saves its position after the table commit:** Delivery is then at least once, and the insert is safe to repeat.
- **Validation happens before the append:** A link that got a success reply is never rejected later.

**2. Idempotency at the front of the queue:** The source suggests removing duplicates by key when the record enters the queue. The details matter.

- Suppose that the worker removed duplicates by key instead. A retry could receive a second code, and the worker would then discard that code. The caller would hold a dead link.
- The claim in Redis therefore stores the code. A retry finds it, appends the same record again, and returns the same code. The repeated append is harmless.
- Redis can lose a claim during a failover. The retry then creates a second code, and the worker saves both, because it checks only the code. The result is one extra working link. I accept that, because it is far less harmful than a dead link.
- A caller that needs strict behavior would need the claim in a durable store, which adds one table write to each create.

**3. Code generation:**

| Method | Good | Bad |
|---|---|---|
| Leased blocks of a counter, in Base62 | No collision check, and no shared call during the burst | Needs a lease table and hides order only with an extra step |
| Snowflake-style ID (time, machine number, sequence) | No shared call at all | A 64-bit ID needs up to 11 Base62 characters, and machine numbers must be unique |
| Random code with insert if absent | No allocator | Uniqueness needs a table write before the reply, so the log cannot be the commit point |
| Truncated hash of the URL | The same URL gives the same code | Every write needs a collision check, and owners share a link |

Random codes are often the simplest choice. Here the reply comes before the table insert, so the code must already be unique. Leased blocks give that guarantee.

- **Lease size:** A block has 100,000 numbers. With 6 servers in the burst region, each serves 1,000 / 6 = 167 creates per second, so a block lasts about 600 seconds.
- **Early renewal:** A server leases its next block when half of the current one remains. The lease table can then be down for about 300 seconds during the full burst.
- **Lease age limit:** A server discards a block one hour after it leased it. It renews ten minutes before that limit. This rule helps with deep dive 4.
- **Waste:** In quiet hours each server uses about 29 blocks per day. With 18 servers that is 52 million numbers per day, or 95 billion in five years. The spare region slot below leaves one block in four unused, so the numbering advances by about 127 billion. This is 3.6% of the seven-character space.
- **Lease store:** The lease is a transaction in a replicated database. A plain Redis counter is risky, because a failover can lose the latest increment and hand out one block twice.
- **Regions:** Block `b` belongs to region `b mod 4`, with one spare slot. Regions can then create codes at the same time and never collide.
- **Hidden order:** The code is `(number x M + C) mod 62^7`, where `M` shares no factor with 62. This is a one-to-one mapping, so uniqueness holds and neighbors look unrelated. It hides order from casual users, but it is not encryption.

**4. Opening a link before it is saved:** The worker may be seconds behind, and Redis may have lost the entry. The table then has no row for a valid code, and a 404 would be wrong.

- The redirect service reverses the mapping, gets the number, and finds its block.
- If the block was never leased, the code is unknown, and the service returns 404.
- If the block was leased within the last two hours, the row may still be in the log. The service returns 503 with `Retry-After: 1` and does not cache the result.
- For an older block, the service returns 404. A block is used for one hour at most, so this is safe while the log delay is under one hour. An alarm fires long before that.

This path is rare, because the create service normally fills Redis first.

**5. The jump from 300 to 1,000 creates per second:**

- Six create servers run in each region, two per zone. I assume 500 creates per second per server until a load test says otherwise. If a zone fails, the other four still handle 2,000 per second.
- Codes come from memory, so no shared counter is called for each create.
- The log has 24 partitions, and records are spread by code. Each partition receives about 42 records per second.
- Workers insert in batches of 100, so the burst is only 10 batches per second. They scale on the age of the oldest unsaved record. Age is a better signal than queue length, because it says how long a link has waited.
- Capacity must exist before the burst, because new servers take minutes to start. Autoscaling helps only with a burst that lasts.

If workers could save only 500 per second, a ten-minute burst would leave (1,000 - 500) x 600 = 300,000 records. At 300 new creates per second, they would clear in 300,000 / 200 = 1,500 seconds, or 25 minutes. No create is lost, but the delay is long, so I plan for 2,000 per second.

**6. Regions:** Every region accepts creates and serves redirects. Each region writes to its own log and table, and changes are copied to the other two regions. This is safe because a mapping does not change after creation, and two regions never issue the same code.

- **Simpler option:** The source also allows one home region for all writes, with a cache and a read replica elsewhere. That is easier to run, but every create stops if the home region fails, and far callers pay a longer trip. I choose writes in every region because of the 99.99% target.
- **Fresh link in a far region:** The copy may be a second behind. A local miss asks the home region, which the code reveals. Most later requests hit the local copy.
- **Region failure:** The front door stops sending traffic there. The other regions serve all links that were already copied. Links from the last seconds return 503 until the region recovers.
- **Honest limit:** The success reply covers the loss of a machine or a zone. If a region were destroyed, its last few seconds of creates could be lost. Covering that case needs a confirmed log copy in a second region, which adds perhaps 50 to 100 ms to each create. The 300 ms target allows it, so I would ask the interviewer whether to pay for it.
- **Routing:** The source suggests GeoDNS. DNS answers stay cached after a failure, so I would use a short DNS lifetime or an anycast front door.

**7. Custom aliases:** An alias needs a yes or no answer at once, so it cannot wait in the queue. One home region owns all aliases. It inserts the row if the alias is absent, commits, and then replies. This costs a trip between regions for some callers. Generated codes keep working if the alias region is down, and alias creates return 503 until another region takes over. The rule about seven characters stops an alias from ever matching a generated code. Reserved words such as `v1` and `admin` are blocked.

**8. Cache correctness and hot links:**

- The cached value holds the URL, status, expiry and version. A write to the cache succeeds only if its version is at least the stored version. A slow reader therefore cannot restore a disabled link.
- The entry lives for the shorter of one hour and the remaining life of the link. Disabling a link pushes the new version to Redis in each region.
- A five-second local cache protects Redis from one very popular link. If an entry is missing, one request per server fetches it and the others wait.
- A disabled link normally stops within seconds. If the update message is lost, it stops when the one-hour entry ends, plus five seconds. A lower TTL tightens that bound and adds table reads.

**9. Security and abuse:** Accept only `http` and `https`, reject control characters, and reject links to our own domain. Check destinations against a phishing list at creation and again later. Limit creates per account, and limit requests for unknown codes per source. Serve redirects from a domain that holds no login cookies.

## **Phone-screen variant with code:**

The code below is the core component for HackerRank. It uses memory in place of the table, takes the clock as an argument, and gives the same result on every run.

```python
import threading
from urllib.parse import urlsplit

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
LENGTH = 7
SPACE = 62 ** LENGTH
MULTIPLIER, OFFSET = 1580030173, 982451653      # the multiplier shares no factor with 62

class AliasTaken(Exception): pass
class KeyReused(Exception): pass
class NotFound(Exception): pass
class Expired(Exception): pass

def encode(number):
    """Turn a unique number below SPACE into a unique seven-character code."""
    if not 0 <= number < SPACE:
        raise ValueError("number out of range")
    value = (number * MULTIPLIER + OFFSET) % SPACE
    chars = []
    for _ in range(LENGTH):
        value, digit = divmod(value, 62)
        chars.append(ALPHABET[digit])
    return "".join(reversed(chars))

class Shortener:
    def __init__(self, clock, next_number=0):
        self._clock = clock
        self._next = next_number
        self._links = {}                        # code -> (long_url, expires_at)
        self._keys = {}                         # (owner, key) -> (request, code)
        self._lock = threading.Lock()

    def create(self, long_url, owner, key, expires_at=None, alias=None):
        request = (long_url, expires_at, alias)
        with self._lock:
            # Look for a retry first, so that a late retry still gets its code.
            if (owner, key) in self._keys:
                old_request, code = self._keys[(owner, key)]
                if old_request != request:
                    raise KeyReused(key)
                return code
            self._validate(long_url, expires_at, alias)
            if alias is not None:
                if alias in self._links:
                    raise AliasTaken(alias)
                code = alias
            else:
                code = encode(self._next)
                self._next += 1
            self._links[code] = (long_url, expires_at)
            self._keys[(owner, key)] = (request, code)
            return code

    def resolve(self, code):
        with self._lock:
            if code not in self._links:
                raise NotFound(code)
            long_url, expires_at = self._links[code]
        if expires_at is not None and self._clock() >= expires_at:
            raise Expired(code)
        return long_url

    def _validate(self, long_url, expires_at, alias):
        if len(long_url) > 2048 or any(ord(c) <= 32 or ord(c) == 127 for c in long_url):
            raise ValueError("bad URL")
        parts = urlsplit(long_url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("bad URL")
        if expires_at is not None and expires_at <= self._clock():
            raise ValueError("expiry is in the past")
        if alias is not None:
            allowed = all(c in ALPHABET or c == "-" for c in alias)
            if not allowed or not 4 <= len(alias) <= 32 or len(alias) == LENGTH:
                raise ValueError("bad alias")
```

Both operations take O(1) dictionary steps plus work proportional to the URL length. One lock is enough here, and in the real service the table's primary key does this job.

**Tests to write aloud:** Cover a normal create, a retry with the same key, the same key with a new body, a taken alias, the exact expiry second, an unknown code, a `javascript:` URL, and many threads creating at once.

**Practice bug review:** I wrote this flawed version for practice. It is not the code from the interview.

```python
import hashlib
import time

class GeneratedShortener:
    def __init__(self, db, cache):
        self.db, self.cache = db, cache

    def create(self, long_url, ttl=None, alias=None):
        code = alias or hashlib.md5(long_url.encode()).hexdigest()[:6]
        if code not in self.db:
            self.db[code] = (long_url, time.time() + ttl if ttl else None)
        self.cache[code] = long_url
        return code

    def resolve(self, code):
        if code in self.cache:
            return self.cache[code]
        long_url, expires_at = self.db[code]
        if expires_at and expires_at > time.time():
            return None
        self.cache[code] = long_url
        return long_url
```

| Bug | Why it matters | Fix |
|---|---|---|
| Six hex characters give only 16^6 = 16.8 million codes | A collision becomes more likely than not after about 4,800 links | Use a unique number in Base62 |
| A collision is ignored | The caller gets a code that belongs to another URL | Insert if absent, and handle the conflict |
| A taken alias is accepted, and the cache is overwritten | One caller can take over another caller's link until the cache entry goes away | Return a conflict error, and fill the cache only after the insert |
| The check and the insert are separate steps | Two threads can both pass the check | Use one atomic insert |
| The expiry comparison is reversed | Live links return nothing, and expired links work | Return an error when now is at or after the expiry |
| The cache holds no expiry | A cached link never expires | Cache the expiry, and check it on every read |
| `ttl=0` counts as no expiry | A caller's mistake creates a permanent link | Compare with `None`, and reject values of zero or less |
| No URL check exists | `javascript:` links and header injection get through | Validate the scheme, host, length and characters |
| An unknown code raises `KeyError` | The visitor sees a 500 | Return a clear 404 |
| No idempotency key exists | A retried alias create cannot be told apart from a conflict, and a new expiry is silently ignored | Store the key with the request and the code |

Start with the bugs that send a visitor to the wrong place. Then give one failing input for each bug, because a concrete input is more convincing than a general worry.

## **Trade-offs:**

| Decision | Choice | Benefit | Cost |
|---|---|---|---|
| Code generation | Leased counter blocks | No collision check in the burst | Lease table and some wasted numbers |
| Commit point | Replicated log | Creates continue while the table is down | A short delay before the row exists |
| Storage | Sharded by code | Each redirect reads one shard | Listing an owner's links needs an index |
| Cache | Redis plus a local cache | Low latency and protection from hot links | A disabled link can live for a bounded time |
| Status code | 302 | Expiry, disabling and counting work | Every visit reaches our service |
| Regions | All regions accept creates | Creates and redirects survive a region failure | A fresh link may need a second region |
| Analytics | Separate stream | Redirects never wait | Counts can be slightly low |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Workers fall behind | New links depend on Redis | Alarm when the oldest record is 30 seconds old, and add workers |
| Redis fails in one region | More reads reach the table, and claims are skipped | Use short timeouts and local caches, and limit table reads at one time |
| Links table fails over | Uncached redirects fail for a short time | Serve cached links, return 503 otherwise, and let the log fill |
| Lease table is down | New blocks stop | Servers use their current block, and an alarm fires at once |
| Two payloads for one code | The uniqueness promise is broken | The worker sends the record to the dead-letter queue and pages a person |
| Region fails | A third or more of the capacity is gone | Move traffic, and size two regions for the full peak |
| Bad release | Redirects can break everywhere | Release to one region first, and roll back on the error rate |

**Availability arithmetic:** A target of 99.99% allows about 53 minutes of failure per year. A 404 or 410 that is correct counts as a success. A 503 counts as a failure.

**Metrics:**

- redirect latency at p50, p99 and p99.9, split by cache hit, table read and far region
- redirect error rate in each region, and the hit rate of each cache
- creates accepted, creates saved, and the difference between them
- age of the oldest unsaved record, and the size of the dead-letter queue
- time left in each server's leased block
- a check that creates a link in one region and opens it from the others every minute

**Proof that nothing is lost:** An hourly job compares the codes in the log with the codes in the table. It ignores the last few minutes and alarms on any missing code. This job turns the promise into a measured fact. The log keeps records for seven days, so any gap can be replayed.

## **Follow-ups:**

1. **How is every create processed?** The reply waits for a replicated append. The worker repeats until the table commit succeeds, and the insert is safe to repeat. Repeated failures go to a dead-letter queue with an alarm. The hourly comparison checks the result. Any create that was not accepted gets an error that is safe to retry.
2. **What happens from 300 to 1,000 per second?** The create servers already have the capacity, and codes come from memory. The log takes 0.7 MB per second. Workers keep up at 2,000 per second, and any table outage becomes a backlog that clears later.
3. **Why 302 or 301?** A 301 says that the move is permanent, and browsers may keep it for a long time. Repeat visits then skip our service, so we lose clicks and cannot expire or disable the link for that visitor. A 302 with `no-store` keeps control on the server. I would use 301 only for permanent links where nobody needs counts.
4. **What if a visitor arrives before the save?** Redis usually has the link already. If it does not, the block age tells us whether the code may still be waiting. The service then returns 503 with a short retry time.
5. **What if a region fails?** The front door moves both kinds of traffic. Copied links keep working. The last few seconds of links wait for recovery, unless we pay for a confirmed copy in a second region.
6. **How are aliases unique?** One home region decides with an insert that succeeds only if the alias is absent.
7. **How are clicks counted?** The redirect service adds the code, time and country to a memory buffer and sends batches to a stream. One billion events of 100 bytes make 100 GB per day before compression. The country comes from the IP address at the edge, and the address itself is not stored. If the buffer is full, the service drops events and counts the drops.
8. **What does the dashboard need?** It shows link lookup, hourly counts, top links, worker delay and the dead-letter queue. Staff can disable a link and replay failed records. Every action needs a staff role and goes to an audit log. The dashboard reads the analytics store and never queries the redirect path.
9. **Same URL, same code?** I return a new code, because owners and expiry times differ. A second table keyed by owner and URL hash could add sharing for one owner.
10. **What if there is no burst?** At 12 creates per second I would remove the log and workers. The create service would insert a random code into the table and then reply. That version is simpler, and I would say so before drawing the queue.

## **What a strong answer shows at each level:**

- **SDE:** The candidate designs both operations, explains Base62 length, and adds a cache. With a hint, the candidate sees that a queue can absorb a burst.
- **SDE II:** The candidate does the arithmetic without help and places the durable write before the reply. The candidate covers retries, the dead-letter queue, hot links and 302 against 301.
- **Senior:** The candidate sees that the queue delays the row and handles a visitor who arrives early. The candidate explains why duplicate removal belongs before the reply, keeps codes unique across regions, and states what a region loss can cost.
- **Principal:** The candidate asks whether the queue is needed at all and compares it with a direct insert. The candidate defines "not dropped" as a measurable promise, plans the check that proves it, and weighs the cost of a second region.

The source does not tag a level, so these bands are coaching judgment.

**Common mistakes:** Some candidates reply before the durable append and still claim that nothing is lost. Others call a shared Redis counter for every create. Another mistake is to add a queue and forget the visitor who opens the link one second later.
