# q035: URL shortener, answer

**Short answer:** Store one row per code, and make the code the primary key. Generate a random seven-character Base62 code and insert it only if it is absent, so the database guarantees that a code has one destination. Serve redirects from a cache in front of that table, and return a 302. Send click events to a stream after the redirect, so counting never slows a visitor. Check every redirect against a small in-memory block list, so a harmful link or a whole harmful domain stops within seconds.

**Plan for the 45 minutes:**

| Minutes | What to do |
|---|---|
| 0 to 3 | Agree on scope, and offer expiry and custom aliases as options |
| 3 to 6 | Do the arithmetic |
| 6 to 10 | Write the API and the data model |
| 10 to 15 | Draw the diagram, and walk through one create and one redirect |
| 15 | Ask: "Which area would you like me to go deeper on?" |
| 15 to 30 | Lead the first deep dive, and state its main trade-off |
| 30 | Ask the same question again |
| 30 to 40 | Lead a second deep dive |
| 40 to 45 | Cover failures and monitoring, and then summarize |

**Lesson from the reports:** One candidate failed this question although the interviewer agreed with everything. If the interviewer says only "good", do not wait to be steered. Say, "I think the hardest part here is abuse, because we cannot rescan every link. I will go there unless you prefer another area." In a phone screen, keep the first ten minutes the same and do one deep dive.

**Which deep dive to lead:** Choose number 1, 2 or 3 below, because the source names those three areas. Number 3 is the least common choice and has the strongest trade-off.

## **Clarify:**

Ask these questions, then state the default if the interviewer leaves the choice to you.

| Question | Default |
|---|---|
| How many creates and redirects happen per day? | 10 million creates and 1 billion redirects |
| Do links expire? | After five years, or at an earlier time set by the caller |
| Do we need custom aliases? | Not in the first version, but the schema allows them |
| What must analytics show? | Visits per link per hour, about a minute late |
| Can a link's destination be edited? | No, only its status can change |
| How fast must a harmful link stop? | In about 10 seconds |
| Must a new link work at once? | Yes, as soon as the create call returns |
| Is one region enough? | Yes, across three availability zones |

**Priorities:** Redirect availability comes first, because a failed redirect breaks a link that somebody already shared. Uniqueness of codes is never relaxed. A failed create is less harmful because the caller can retry. Analytics comes last, so it is the first thing to drop under load.

## **Scale:**

All inputs are assumptions. Say so, and offer to change them.

**Requests:**

```text
Creates, average    10,000,000 / 86,400          =    116 per second
Creates, peak       115.7 x 5                    =    579 per second
Redirects, average  1,000,000,000 / 86,400       = 11,574 per second
Redirects, peak     11,574 x 5                   = 57,870 per second
```

**Storage:**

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

Seven characters are enough. In year five, a random code hits an existing one about once in 193 tries.

**Cache size:** A Redis entry lives for at most five minutes, so the cache holds at most one entry per request in that window.

```text
Upper bound on entries  57,870 x 300 seconds     = 17.4 million
Upper bound on memory   17.4 million x 700 bytes = 12.2 GB
```

The 700 bytes include an allowance for cache overhead. The true size is smaller because popular links repeat. Creates also fill the cache, but they add only about 1%.

**Database reads:** They depend on the hit rate, which I would measure.

```text
95% hit rate at peak    57,870 x 0.05            =  2,894 reads per second
80% hit rate at peak    57,870 x 0.20            = 11,574 reads per second
```

**Click events:**

```text
Raw events per day      1 billion x 100 bytes    = 100 GB, before compression
Peak event traffic      57,870 x 100 bytes       = 5.8 MB per second
Hourly count rows       at most 1 billion x 40 B = 40 GB per day
```

The last line is a loose upper bound. It would need every visit to have its own code and hour.

**Servers:** I assume 5,000 redirects per second per server until a load test gives a real figure. Peak load needs 12 servers. I run 6 in each of three zones, so 12 remain after one zone fails.

**What the numbers say:** Writes are small. Total data is too large for one machine but simple to partition. The hard parts are uneven popularity and the 18 billion stored links that can turn harmful at any time.

## **API:**

```text
POST /links
  Headers:  Authorization, Idempotency-Key
  Body:     {"url": "https://...", "expires_at": "...", "alias": "..."}
            (expires_at and alias are optional)
  201       {"code": "aZ3kP9x", "short_url": "https://short.example/aZ3kP9x", "expires_at": "..."}
  400       invalid URL, unsupported scheme, URL too long, or expiry in the past
  403       destination is on the block list
  409       alias taken, or idempotency key reused with a different body
  429       the caller is over its limit

GET /{code}
  302       Location: <long URL>, Cache-Control: no-store
  200       warning page for a blocked link, or for one that is not scanned yet
  404       unknown code
  410       expired link, or a link that its owner disabled
  429       too many requests from one source
  503       temporary failure, with Retry-After

PATCH /links/{code}          {"status": "disabled"}, owner only
GET   /links/{code}/stats    ?from=...&to=...&unit=hour, owner only
POST  /links/{code}/reports  {"reason": "phishing"}, open to anyone, rate limited
```

- **Create returns after the durable write:** The service never shows a code that a crash could lose.
- **302 is the default:** Browsers may cache a 301 for a long time. Those later visits would skip our service, so we could not count, expire or block them.
- **The path `/links` is reserved:** A custom alias may not use it or any other system path.

## **Data model:**

```text
links
  code           string      primary key, and hash partition key
  long_url       string
  host           string      destination host name, used by abuse checks
  owner_id       string
  created_at     timestamp
  expires_at     timestamp
  status         active | unverified | disabled
  version        integer     increases on each status change

idempotency_keys
  owner_id + key string      primary key
  request_hash   string
  code           string
  delete_after   timestamp   24 hours after creation

block_rules
  target         string      primary key, a code or a destination host
  action         block | warn
  reason         string
  rule_version   integer     lets servers fetch only the changes

click_counts
  code           string      partition key
  hour           timestamp   sort key
  clicks         integer
```

**Store choice:** The main query reads one row by one key, with no joins. A replicated key-value store such as DynamoDB fits, because it partitions by a hash of the code and supports conditional writes. PostgreSQL also works at the start, and its primary key gives the same guarantee.

**Why counts are separate:** A click counter inside the `links` row would turn every read into a write. One popular link would then have a hot row, and its cached copy would always be out of date.

**Why there is a sort key:** The stats query asks for one code over a range of hours, so it reads neighboring rows from one partition.

**Owner listing:** A page of a user's links needs an index on `owner_id` and `created_at`. I leave it out until someone asks, because each index adds write cost.

## **Architecture:**

**Version 1:** One load balancer, two or more stateless servers and one replicated database are correct and easy to run. I would load-test this first, and add a part only when a number calls for it.

**Version 2 for the assumed peak:**

```text
             creates                             redirects
                |                                    |
                v                                    v
       +------------------------------------------------------+
       |            Load balancer, TLS, rate limits           |
       +------------------------------------------------------+
                |                                    |
                v                                    v
       +------------------+              +------------------------+
       | Create service   |              | Redirect service       |
       | validate, check  |              | local cache, 5 s       |
       | blocks, make code|              | block list in memory   |
       | conditional put  |              | check status + expiry  |
       +------------------+              +------------------------+
            |        |                      |       |        |
            |        | fill          lookup |       | miss   | click events,
            |        v                      v       |        | sent in batches
            |     +---------------------------+     |        v
            |     | Redis, TTL up to 5 min    |     |   +-----------------+
            |     +---------------------------+     |   | Event stream    |
            |                  ^                    |   +-----------------+
            v                  | versioned update   v        |
       +-----------------------------------------------+     v
       | Links table, hash(code), three zones          |  +-----------------+
       +-----------------------------------------------+  | Two-step counter|
            |                                             +-----------------+
            +--> change stream --> cache updater               |         |
            |                                                  v         |
            +--> scan queue --> abuse scanner           click_counts     |
                                  |      ^                               |
                                  |      +---- links with many clicks ---+
                                  v
                             block_rules --> redirect servers poll every 5 s
```

**Create path:**

1. Authenticate the caller and apply the rate limit.
2. Validate the URL and the expiry time. Check the code list and host list in `block_rules`.
3. Generate a random code.
4. Write the link and the idempotency key in one transaction. Each write succeeds only if its key is absent.
5. On a code collision, generate another code and try again. On an existing idempotency key, compare the request hash and return the original code.
6. Put the link in Redis if Redis is healthy, and return 201.

**Redirect path:**

1. Reject a code that has the wrong length or characters.
2. Look in the local cache, then in Redis, then in the table with a strongly consistent read.
3. Check status, expiry and the block list.
4. Return the 302, the warning page, a 404 or a 410.
5. After a miss, store the result for the shorter of five minutes and the remaining life of the link.
6. Add a click event to a bounded memory buffer. A background thread sends the buffer to the stream.

## **Deep dives:**

**1. Codes without collisions at high write rates:**

| Method | Good | Bad |
|---|---|---|
| Random code with conditional insert | It has no shared allocator, and codes show no order | A few inserts need a retry |
| Counter in Base62, with leased ranges | It has no collisions and gives the shortest codes | Anyone can walk the codes and see our volume |
| Counter passed through a secret one-to-one shuffle | It has no collisions and shows no order | It needs an allocator and a secret key that can never change |
| Truncated hash of the URL | The same URL gives the same code | Collisions still occur, and separate owners conflict |

I choose random codes from a cryptographic generator. The insert must be conditional from the first day. With 3.52 trillion codes, the first collision is expected after only about 2.4 million links, which is about six hours of traffic. Without the condition, that collision would silently send one user's visitors to another user's page.

The retry cost stays low. At 0.52% full, a link needs 1 / (1 - 0.0052), or about 1.005 inserts on average. After five failed tries the service returns an error and raises an alarm, because that pattern means a bug.

**When the choice changes:** Suppose that writes grow 100 times, to about 57,900 per second at peak.

```text
Links in five years     1.825 trillion
Seven characters        52% full     about 2.1 inserts per link
Eight characters        0.84% full   about 1.01 inserts per link
```

One extra character fixes the problem without a new component. I would move to leased ranges only if a wasted insert became expensive, for example if each insert crossed regions. A server that leases one million numbers makes no network call for the next million codes. A crash wastes the rest of its range, which is harmless.

**2. Caching for hot links:** Hash partitioning spreads different codes, but it cannot split one code. Suppose that a popular creator posts a link and it gets 50,000 requests per second.

- Without a local cache, one Redis shard receives all 50,000 requests.
- With a five-second local cache on 18 servers, that shard receives about 18 / 5 = 3.6 lookups per second for the link.
- Request coalescing makes this true. When an entry is absent, one request per server fetches it and the others wait for that result.
- A small random cut to each TTL stops the servers from refreshing together.

A CDN is the next step if traffic is global or if one link exceeds what the fleet can serve. It has a cost, because the edge must then report clicks and enforce blocks. I would accept that cost only when the numbers require it.

**Stale entries:** Deleting a cache entry after a status change has a race. A slow reader may load the old row, and then write it to the cache after the delete. The cache updater therefore writes the new row with its version, and Redis accepts a write only if its version is at least the stored one. A small script makes the check and the write atomic. An owner's disable request then takes effect after the stream delay plus five seconds. If the updater fails, the bound is about 300 + 5 = 305 seconds.

**Unknown codes:** They are cached for only five seconds, as version 0, so a slow reader cannot write "unknown" over a real link. A new link fills Redis, and a miss uses a strongly consistent read. One small gap remains. If someone requested a random code just before it was assigned, one server can answer 404 for up to five seconds. Custom aliases make that likely, so I would not cache unknown aliases locally.

**3. Spam and harmful links:** This deep dive is the one that I would lead. A link can be clean at creation and harmful a week later, so one check is not enough.

**At creation:**

- Accept only `http` and `https`. Reject control characters, so nobody can inject headers through `Location`.
- Reject our own domain and known shorteners, because chains hide the destination and can form loops.
- Check the host and the URL against a local copy of a phishing list.
- Give new accounts a low limit, and raise it as the account ages without reports.

**After creation:** Rescanning everything does not work.

```text
Rescan every link daily   18.25 billion / 86,400       = 211,000 scans per second
Rescan by host            5 million hosts / 86,400     =      58 scans per second
```

The five million active hosts are my assumption. I scan hosts and not single links, and I start with those that people visit. The click stream supplies the list. A link whose clicks jump is moved to the front, because it can hurt the most people. User reports also go to the front.

**The block list:** Attackers create many links to one host. Updating each row would be slow, so one rule in `block_rules` covers the whole host.

- Each redirect server keeps the rules in memory. One million rules at about 100 bytes take about 100 MB.
- Each server asks for changes since its last `rule_version` every five seconds. For 18 servers, that is 3.6 small requests per second.
- The check runs after the cache lookup, so a stale cache entry cannot get around it. A new rule takes effect everywhere in about 10 seconds.
- If the rules cannot be refreshed, a server keeps its last copy and raises an alarm.

**Main trade-off, false positives against delay:** A host rule is fast, but it can block innocent links on a shared hosting site. I use `block` for a confirmed single link or for a host that one owner controls. On a shared host, I block the exact links and use `warn` for the rest while a person reviews the case. An owner can appeal.

**When the scanner is down:** Refusing all creates would turn a scanner outage into a full outage. Allowing all links would invite attackers to wait for that moment. I accept the link with status `unverified`, and visitors see a page that shows the destination before they continue.

**Limits of scanning:** Some sites show a clean page to scanners and a harmful page to people. Scans from changing networks help, and user reports catch part of the rest. The scanner runs in an isolated network and blocks private addresses after DNS lookup and after each redirect. Otherwise an attacker could use it to reach our internal services.

**4. Analytics:** The redirect must never wait for a count.

- **Event:** It holds an event ID, code, time, country and a coarse referrer. It holds no raw IP address, because the audience may include children and we do not need it.
- **Hot links:** If the stream were partitioned by code, one popular link would overload one partition. I spread events over 32 partitions at random, so each gets about 1,800 per second at peak.
- **Step one:** Each partition adds up its own counts per code for ten seconds. The 50,000 clicks per second on a hot link become 32 / 10 = 3.2 partial counts per second.
- **Step two:** A second step groups the partial counts by code. It writes the full total for the code and hour, and it does not send an increment. A replay after a crash therefore writes the same total again.
- **Late events:** The hour stays open for a few extra minutes, and later events go to a daily correction job that reads the raw events.
- **Loss:** A server crash can lose about one second of buffered events. If the stream is slow and the buffer is full, the service drops events and counts the drops.
- **Bots:** Link previews and crawlers open links too. I label them by user agent and show them apart from human visits.

This design is right for a dashboard. If money depended on the counts, I would write each event durably before the redirect and accept the added latency.

**5. Expiry and code reuse:** Every redirect checks the expiry time, so a late cleanup job never keeps a link alive. The job must not delete the whole row, because the generator could then issue the same code again. An old printed link would lead to a new place. The job removes `long_url` and keeps a small record of the code and status. At 100 bytes each, those records take about 1.8 TB for 18.25 billion links.

## **Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| 302 with no browser caching | Counts, expiry and blocks work for everyone | Every visit reaches our service |
| Random codes | No allocator, and no visible order | Codes are longer than small counters |
| Two cache layers | One hot link cannot overload a shard | An owner's disable request takes a few seconds |
| Separate block list | Harmful links stop in about 10 seconds, whatever the cache holds | One more check and one more feed to monitor |
| Rules per host | One write covers many links | Innocent links on a shared host may show a warning |
| Click events after the redirect | Counting never slows or blocks a visitor | Counts are late, and a few are lost |
| New code for each request | Owners, expiry times and counts stay separate | The same URL may be stored several times |
| Key-value store | Simple partitioning and fast key reads | Other queries need another store |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One server or zone fails | Capacity drops by up to a third | Health checks remove it, and the other 12 servers carry the peak |
| Redis fails | Up to 57,870 reads per second could reach the table | Use short timeouts, keep local caches, limit table reads and return 503 for the excess |
| Links table is unavailable | Creates fail, and uncached redirects fail | Return 503 with Retry-After, and keep serving unexpired cached links |
| Event stream is slow | Counts are late or incomplete | Drop events after the buffer fills, and never block a redirect |
| Block list feed stops | New harmful links stay live | Keep the last copy, and page the on-call engineer after one minute |
| Bad block rule | A popular host shows warnings | Require a second approval for busy hosts, and keep a one-step undo |
| Cache updater falls behind | Owner disables take longer | Alarm on stream age, and rely on the 305-second bound |

Never turn a storage error into a 404. A timeout means that the answer is unknown, and a cached false 404 would hide a working link.

**Targets:** 99.99% redirect availability allows about 53 minutes of failure per year. Count 5xx responses and timeouts as failures. A correct 404 or 410 counts as a success.

**Metrics:**

- redirect latency at p50, p99 and p99.9, split by cache hit and miss
- rates of 302, 404, 410, 429 and 5xx responses
- hit rate of each cache layer, and the request share of the top 100 codes
- code collisions per thousand creates
- click events dropped, and the delay from click to visible count
- age of the block list on each server, and time from report to block
- share of blocks that are reversed on appeal
- a synthetic check that creates a link and opens it every minute in each zone

## **Follow-ups:**

Numbers 1 to 3 come from the report. The others are likely ones for practice.

1. **Expiry:** The field and the check are already in the design. The cache TTL is never longer than the remaining life of the link. Cleanup only saves space, as deep dive 5 explains.
2. **Custom aliases:** Use the same table and the same conditional insert. A taken alias returns 409, and the service does not pick another name. Aliases have 10 to 32 characters, so they never compete with generated codes of seven or eight. Reserve system paths, and check names against brand and offensive-word lists, because a chosen name can mislead people.
3. **A deep dive that the interviewer picks:** Deep dives 1 to 4 cover the likely areas. For each one, state the simple choice, the number that breaks it and the next design.
4. **Several regions:** Copy the table to each region and serve redirects locally. A conditional insert usually protects uniqueness only inside one region, so two regions could accept the same code. I would send all creates to one home region first. If creates must survive the loss of that region, each region gets its own part of the code space. A new link may take a moment to arrive elsewhere, so a local miss checks the home region before it returns 404.
5. **Stopping a harmful link in seconds:** The block list does this in about 10 seconds. To go faster, push rules over an open connection and keep polling as a backup. An instant stop needs a central check on each redirect, which adds latency and a new point of failure.
6. **Same code for the same URL:** This saves space but joins owners who should be separate. If the product wants it, add a table keyed by owner and a hash of the normalized URL. Limit it to links with the same expiry time.
7. **Ten times the traffic:** Peak redirects reach about 579,000 per second. Add a CDN with a short TTL first, and then add redirect servers and Redis shards. Five-year data grows to 91 TB, and links fill about 5.2% of the seven-character space, which still works.
8. **Unique visitors:** An exact count must remember every visitor of every link. A HyperLogLog sketch gives an estimate within about 1% in roughly 12 KB per link and period. I would keep one only for links above a click threshold, and I would use a visitor key that changes daily.
9. **One week and two engineers:** Build version 1 with one database, random codes, expiry checks, URL validation, a phishing list, rate limits and a manual block switch. Log clicks and count them once an hour. Leave out Redis, streams and the CDN until a load test shows a need.

## **What a strong answer shows at each level:**

The listing shows no level, and these bands are coaching guidance written for this bank.

- **Mid-level:** The candidate designs both APIs, uses the code as the primary key and does the arithmetic. The insert is atomic, the design has a cache, and clicks are counted outside the redirect path. The candidate compares 301 with 302 and names basic abuse checks.
- **Senior:** The candidate starts simple and explains each added part with a number. The candidate leads one deep dive without being asked and states a real trade-off in it. The candidate also covers hot links, hot counters, cache failure and harmful links that change after creation.
- **Staff:** The candidate finds the less obvious problems. Examples are the stale cache race, code reuse after cleanup, false positives on shared hosts and the choice to make when the scanner is down. The candidate gives a bound for each guarantee and says what to leave out.

**Common mistakes:**

- The candidate recites the standard design and takes silence as approval.
- The candidate checks for a free code and then inserts it in two separate steps, which allows a race.
- The candidate updates a click counter in the link row on every visit.
- The candidate checks a URL only at creation.
