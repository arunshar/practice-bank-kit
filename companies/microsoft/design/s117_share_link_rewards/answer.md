# s117: Product pages with tracked share links and click rewards, answer

**Short answer:** Build three paths with different promises. The redirect path is served from edge caches and never waits for counting. The analytics path collects clicks through a log and may lag by a minute. The reward path is small and strict. One worker per campaign removes duplicates, gives each new visitor a number, and writes the winner in the same database transaction. Visitors have no login, so the number is exact but the identity behind it is only a best effort. A stronger check at claim time limits what a cheater can collect.

**Plan for 45 minutes of design:** Spend 5 minutes on questions, 4 on arithmetic, 6 on the API and data, 8 on the diagram, 15 on rewards and abuse, and the rest on failures. Rewards are what separate this question from a plain URL shortener, so protect that time.

## **Clarify:**

| Question | Default |
|---|---|
| Do visitors log in? | No. This was the key clarification in the reported round |
| Who gets the prize, the visitor or the sharer? | The visitor who opens the link |
| Is the count per link or per campaign? | Per campaign, across all its links |
| Must it be exactly the 100th visitor? | Yes, in the order in which the reward worker accepts visitors |
| Must the winner know at once? | Within a few seconds, while the page is still open |
| How expensive is a prize? | Small by default. Costly prizes need a verified phone or email |
| How fresh are the reports? | At most one minute behind |
| How fast must a disabled link stop? | Within 60 seconds |

**Priorities:** A shared link must always open. A prize must never be issued twice. A report may be late, but it must be correctable from the raw events.

## **Scale:**

All inputs here are my assumptions, because the source gives none.

```text
Clicks, average        50,000,000 / 86,400            =    579 per second
Clicks, busy hour      579 x 10                       =  5,787 per second, all links
One viral link         assumed peak                   = 20,000 per second
Links                  2,000,000 products x 10        = 20 million
Raw events             50,000,000 x 500 bytes         = 25 GB per day
Raw events, 90 days    25 GB x 90                     = 2.25 TB
Images stored          2,000,000 x 5 x 3 MB           = 30 TB, original plus resized copies
Images served          50,000,000 x 1 MB              = 50 TB per day, from the CDN
```

**Reward load in the viral case:** I assume that half of the clicks qualify, and that 60% of those are new visitors.

```text
New visitors           20,000 x 0.5 x 0.6             = 6,000 per second in one campaign
Prizes at N = 100      6,000 / 100                    = 60 per second
Visitors to number     1,000 prizes x 100             = 100,000
Time to the last prize 100,000 / 6,000                = 17 seconds
At N = 1000            1,000,000 / 6,000              = 167 seconds
```

**What the numbers say:**

- Images dominate the bytes, so the CDN matters more than the page servers.
- The link table is small. At 300 bytes per link it takes 6 GB, so a regional cache can hold all of it.
- The prize limit also limits the strict work. After `interval x max_rewards` visitors, the campaign has no prizes left, and the worker can stop numbering.
- One transaction per visitor is too slow for the viral case. A 5 ms commit under a campaign lock allows 1 / 0.005 = 200 visitors per second, and we need 6,000. Batches solve this. A batch of 500 every 20 ms handles 25,000 per second, and I would confirm that figure with a load test.

## **API:**

```text
Company side (login required, scoped to one company)
POST   /v1/companies/{company_id}/products        {title, description}
PATCH  /v1/products/{product_id}                  If-Match: <version>, so that two editors cannot overwrite each other
POST   /v1/products/{product_id}/images           returns a pre-signed upload address
POST   /v1/products/{product_id}/reward-campaigns {"reward_interval": 100, "dedupe_scope": "campaign_lifetime",
                                                   "max_rewards": 1000, "starts_at": ..., "ends_at": ...}
POST   /v1/products/{product_id}/share-links      Idempotency-Key: <key>
       {"channel": "facebook", "campaign_id": "campaign_123", "expires_at": "2026-12-31T00:00:00Z"}
       201 {"share_link_id": "sl_123", "short_path": "/s/xYz12"}
PATCH  /v1/share-links/{share_link_id}            {"status": "disabled"} or a new expires_at
GET    /v1/analytics/share-links/{id}?from=&to=&bucket=hour
GET    /v1/analytics/campaigns/{id}?group_by=channel

Visitor side (no login)
GET    /s/{code}            302 to /p/{slug}?v=<visit token>, Cache-Control: no-store
                            404 unknown, 410 expired or disabled
GET    /p/{slug}            the public page, cached at the CDN
POST   /v1/visits           {visit_token, page signals}   202 {visit_id}
GET    /v1/visits/{visit_id}/reward    pending | none | won {reward_id, claim_token}
POST   /v1/rewards/{reward_id}/claim   {claim_token, contact details}, Idempotency-Key
```

**Why 302 and no-store:** A browser may cache a 301 and stop calling us, so later clicks would be lost. It would also ignore a revocation.

**Visit token:** The token is signed and expires after 30 minutes. It carries the visit ID, link, campaign and a hash of the visitor ID. The page script removes it from the address bar, so a copied address does not carry it. The CDN ignores the `v` parameter in its cache key. The page's share button copies the short link, which keeps the attribution.

## **Data model:**

| Table | Main columns | Keys |
|---|---|---|
| `product_page` | product_id, company_id, title, description, status, version | PK product_id |
| `product_image` | image_id, product_id, object_key, position, scan_status | PK image_id |
| `share_link` | share_link_id, company_id, product_id, campaign_id, short_code, channel, status, expires_at | PK share_link_id, unique short_code |
| `reward_campaign` | campaign_id, company_id, product_id, reward_interval, max_rewards, next_ordinal, status, starts_at, ends_at | PK campaign_id |
| `unique_visit` | campaign_id, dedupe_key, first_share_link_id, first_seen_at, ordinal | PK (campaign_id, dedupe_key) |
| `reward_winner` | reward_id, campaign_id, dedupe_key, ordinal, claim_token_hash, status, claimed_at, expires_at | unique (campaign_id, dedupe_key), unique (campaign_id, ordinal) |
| `click_event` (log and object storage) | click_id, event_time, share_link_id, product_id, campaign_id, visitor_hash, ip_prefix_hash, user_agent_hash, referrer, channel, coarse_geo, validation_status | append only |
| `metric_rollup` (OLAP) | company_id, share_link_id, time_bucket, channel, campaign_id, product_id, clicks, valid_clicks, bot_clicks, visitor_sketch, rewards_issued | sorted by company_id, link, time |

**Stores:** The first six tables live in a relational database with synchronous copies across three zones. The reward tables are sharded by `campaign_id`, so one prize decision touches one shard. Contact details from claims go into a separate encrypted store with its own access rules.

**Short code:** I use 8 random Base62 characters. That gives 62^8 = 218 trillion codes. With 20 million links, a random guess hits a real link about once in 11 million tries. The unique index catches a collision, and the service then draws a new code. Codes are never sequential, because a competitor could count or list them.

## **Architecture:**

```text
 Company UI --> API gateway --> Product service --> SQL, object storage --> CDN
                     |
                     +--------> Link and campaign service --> SQL --> change feed
                     |                                                  |
                     +--------> Analytics API --> OLAP store            v
                                                    ^          edge and regional caches
 Visitor                                            |                   |
   | 1. GET /s/code                                 |                   |
   v                                                |                   |
 Edge redirect service <----------------------------|-------------------+
   | 2. 302, visitor cookie                         |
   +--- click event ---> [clicks log, split by click ID] --> rollup job --> object storage
   |
   | 3. GET /p/slug (CDN)
   | 4. POST /v1/visits from the page script
   v
 Visit service --> risk checks --> [eligible visits log, split by campaign ID]
                                                    |
                                                    v
                                  Reward worker, one per campaign partition
                                       | one transaction: number + winner
                                       v
                                  Reward SQL (source of truth)
                                       | 5. page asks for the result
                                       v
                                  Reward service --> claim --> fulfillment queue
```

**Two logs, on purpose:** The source suggests one stream split by campaign. I split it in two, because the needs differ. A viral link sends 20,000 x 500 bytes = 10 MB per second, and a single partition should not carry that. Clicks can be spread by click ID, since adding counts needs no order. Only the reward log needs one ordered partition per campaign, and it carries far fewer events.

**Azure names, if asked:** Front Door can serve the edge, Event Hubs the logs, Blob Storage the images and raw events, Azure SQL or PostgreSQL the tables, a managed Redis the cache, and Azure Data Explorer the reports.

## **Deep dives:**

### 1. The redirect

1. The edge looks up the code in its own cache, then in the regional cache, then in the database.
2. It checks the status and the expiry on every request. The expiry time is stored in the cached value, so an expired link never works because of a stale cache entry.
3. It reads the visitor cookie or creates one. The cookie holds a random ID with a signature, and scripts cannot read it.
4. It puts a click event into a local buffer and returns the 302 at once.

A missing code is cached for a few seconds, which stops a guessing script from reaching the database. When a hot key expires, only one request per region refreshes it.

**Revocation:** A disable request updates the database and sends a purge message to the caches. Each cached value carries the time when it was read from the database, and every layer drops it 60 seconds after that time. A lost purge message therefore delays the stop by at most one minute. If each layer started its own 60-second timer, an edge copy of an old regional copy could live for almost two minutes.

**Preview crawlers:** Social sites fetch a link to build a preview with a title and an image. The service returns that preview data, marks the event as a crawler, and never sends it to the reward path.

### 2. What counts as a visit

The redirect alone is weak evidence, because crawlers, link scanners and prefetching also open links. I therefore keep two numbers. A **click** is one redirect. A **qualified visit** needs the page script to run, the page to become visible, and the visit token to be valid. Only qualified visits can win.

### 3. Exactly the Nth visitor

One worker owns each campaign partition. It reads a batch and runs one transaction:

```sql
BEGIN;
SELECT next_ordinal, reward_interval, max_rewards
  FROM reward_campaign WHERE campaign_id = :c FOR UPDATE;

SELECT dedupe_key FROM unique_visit
  WHERE campaign_id = :c AND dedupe_key = ANY(:batch_keys);

-- The worker drops known keys and repeats inside the batch.
-- It numbers the rest in log order: next_ordinal, next_ordinal + 1, ...
INSERT INTO unique_visit  ... ;   -- all new visitors
INSERT INTO reward_winner ... ;   -- ordinal % interval = 0 AND ordinal / interval <= max_rewards
UPDATE reward_campaign SET next_ordinal = :next WHERE campaign_id = :c;
COMMIT;
-- Only now does the worker save its position in the log.
```

This is correct for four reasons:

- **Crash before commit:** Nothing was saved, so the batch runs again from the start.
- **Crash after commit:** The log delivers the batch again. Every key is already known, so no number is used twice.
- **Two workers by mistake:** The row lock makes them take turns. The unique keys reject anything that still slips through.
- **Prize limit:** The limit follows from the number itself. With an interval of 100 and 1,000 prizes, number 100,000 wins the last one. No second counter can disagree.

**After the last prize:** The worker marks the campaign as exhausted. The visit service then stops sending events to the reward log, and reports continue from the clicks log.

**Why not a Redis counter:** `INCR` is fast, but the duplicate check, the number and the winner would live in different places. A failover could lose recent increments and give the same number twice. Redis is fine as a read cache for results.

### 4. Who is a unique visitor

The dedupe key is a hash of the campaign ID and the cookie ID. This has honest limits, and I would say them aloud:

- A person who clears cookies or changes browser counts again.
- An in-app browser on a phone often has its own cookies, so one person can appear twice.
- Several people who share one browser count as one.

If the cookie is missing, a short-lived hash of the IP prefix and the browser type can support the reports. I do not let it win, because one mobile network can put thousands of people behind one address.

### 5. Abuse

A signature stops people from editing a cookie. It does not stop a script from asking for a new one. The fixed rule is also predictable, so a script that sends 100 fresh identities in a row on a quiet campaign is certain to win once.

**Worked case:** A script adds 10,000 fake visitors to 90,000 real ones. It makes up 10% of the 100,000 numbers, so it wins about 100 of the 1,000 prizes. Layers reduce this:

1. **Before the number:** The visit service scores request rate, network type, data center addresses, cookie age and repeated browser patterns. A clear bot is rejected. A doubtful visit gets a quiet challenge and receives a number only after it passes.
2. **At the prize:** A costly prize needs a one-time code sent to a phone or email. Each verified contact can win once per campaign. The script above now needs 100 working phone numbers.
3. **Before shipping:** Winners that share an address, a device pattern or a burst of time go to manual review.
4. **By design:** The page never shows the current count. If the company accepts it, the rule can pick one random visitor in each block of 100. The number of prizes stays the same, and nobody can time a visit.

**Late discovery:** Numbers are never changed after they are assigned. A fraudulent win is cancelled, and the audit log keeps the reason. Renumbering would take prizes away from people who have already been told that they won.

### 6. Claiming without an account

1. The page asks for the result after one, two and four seconds. The reward service answers from a cache, and it reads the database if the cache has nothing.
2. For a winner, the service checks that the cookie matches the winner row. It then creates a random claim token, stores only its hash, and sends the token to the page.
3. The winner enters contact details. They are collected only now, so the platform never holds details of people who did not win.
4. The claim is one conditional update: `SET status = 'claimed' WHERE reward_id = :r AND status = 'pending' AND expires_at > now() AND claim_token_hash = :h`. Two parallel claims cannot both change the row.
5. The same transaction writes a fulfillment message to an outbox table. A sender delivers it at least once, and the partner removes repeats by reward ID.

If the visitor closed the page too early, the same cookie finds the prize on the next visit within 14 days. Asking again creates a new token and cancels the old one.

### 7. Reports

The rollup job counts clicks per minute, link and channel, and it writes to the OLAP store. A click ID removes repeated deliveries. Raw events go to object storage, so a nightly job can recompute any day after a bug or a new bot rule.

**Unique visitors do not add up:** A person who visits on Monday and Tuesday is one visitor for the week. Each bucket therefore stores a HyperLogLog sketch, which is a small summary that can be merged. With 16,384 registers the error is about 1.04 / 128 = 0.8%. The reward count stays exact, because it comes from `unique_visit`.

The dashboard shows clicks, valid clicks, unique visitors, prizes issued and prizes claimed. It shows the time of the last update, and it labels unique visitors as an estimate.

### 8. Privacy and company isolation

- The visitor ID is random, first-party and limited to this platform.
- Click events hold hashed or shortened address data, and they are deleted after 90 days.
- Where the law needs consent, a visitor who refuses still sees the page. That visitor is not tracked and cannot enter the reward.
- Data is encrypted in transit and at rest.
- An audit log records every campaign edit, reward rule change and manual prize action.
- Link creation and all public calls have rate limits.
- Every company query is filtered by a company ID taken from the login. A company sees totals and never sees visitor IDs.
- Prize draws can fall under local promotion rules. I would ask the legal team for allowed countries and required notices before launch.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| 302 through our server | Every click is seen, and links can be revoked | One more request per visit | Render the page directly if the extra trip hurts |
| Count after the redirect | The redirect stays fast during failures | The winner waits a few seconds | Decide inside `POST /visits` for a small first version |
| One ordered worker per campaign | Exact numbers and simple recovery | One campaign has a throughput limit | Use random selection per block if the limit is reached |
| Cookie as identity | Easy for visitors and light on personal data | One person can count twice | Require verification when prizes are costly |
| Exact visitors for rewards, estimates for reports | Low cost and mergeable time ranges | Two numbers can differ slightly | Compute exact figures offline for a paid audit |
| Strict bot checks | Fewer stolen prizes | Some real people are challenged | Tune by prize value and by challenge pass rate |

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| Click log is down | Links still open | Buffer events on local disk and send them later. Reports show a delay notice |
| Edge machine dies with buffered events | A few clicks are lost | Accept it for reports. Reward visits use the visit service, which replies only after the log confirms |
| Reward database is down | No new prizes | Visits wait in the log. The page says that the result will come later |
| Reward worker dies | Its campaigns pause | Another worker takes the partition and replays from the saved position |
| Link database is down | Cached links would expire after 60 seconds | Caches serve expired copies for up to 10 minutes while the database is unreachable, but never past the link's own expiry time. New links and edits fail with a clear error, so no new disable request is lost. A link disabled just before the outage depends on its purge message, so it could stay open for up to 10 minutes if that message was lost |
| Region is lost | Redirects move to another region | Prize decisions for its campaigns wait until the replica is confirmed as current. A pause is better than a duplicate prize |
| Bad campaign rule | Too many prizes could go out | The fixed limit caps the damage, and one switch pauses the campaign |

**What I would watch:**

- Redirect p99, error rate and cache hit rate, by region.
- Age of the oldest unprocessed visit in each reward partition, with an alert at 10 seconds.
- Time from the page visit to the reward result.
- The invariant that prizes equal `min(floor(highest number / interval), max_rewards)` for every campaign. Any mismatch wakes someone up.
- Share of rejected and challenged visits, and prizes per network and per hour.
- Difference between the live counts and the nightly recount.

## **Follow-ups:**

1. **Exact 100th visitor at 20,000 clicks per second:** Filter first, and then number only new eligible visitors. That leaves about 6,000 per second, which one worker handles in batches. The limit of 1,000 prizes is reached after about 17 seconds.
2. **Crash in the middle of a batch:** The transaction rolls back and the log replays. If the commit had succeeded, the unique keys turn the replay into a no-op.
3. **Learning about the prize:** The open page asks for the result with its cookie. The server checks the cookie against the winner row and then issues a claim token.
4. **10,000 fresh cookies:** With no checks, the script wins in proportion to its share, so 10% of visitors gives about 100 prizes. The risk checks cut the number, and one prize per verified contact makes the rest expensive.
5. **Recalled product:** The purge normally works within seconds. The 60-second cache lifetime is the upper limit. The product page itself is also unpublished and purged from the CDN.
6. **Daily and weekly visitors:** The same person can appear on several days. Merge the sketches and then read the estimate.
7. **300 bots found later:** Keep the numbers, cancel the bots' unclaimed prizes, correct the reports from raw events, and add the pattern to the risk checks.
8. **Reward for the sharer:** Each visitor can ask for a personal link, which adds `parent_link_id` and an owner cookie to `share_link`. The Nth eligible visitor through that link earns the owner a prize. Self-clicks become the main fraud, so visits from the owner's cookie or network do not count. I would pay only for direct referrals, because rewards for whole chains invite pyramid schemes.
9. **No cookies:** The page works, and the click counts in totals. The visitor cannot enter the reward unless they opt in.
10. **First version:** Use one region, one relational database, a CDN and a queue. Decide the prize inside the visit request, and count reports with an hourly SQL job. That handles about 200 new visitors per second in one campaign. Add the ordered log and the OLAP store when a real campaign gets close to that number.

## **What a strong answer shows at each level:**

The source does not tag a level, so these bars are my own judgment.

- **SDE II:** The candidate asks whether visitors log in. They design the pages, links and 302 redirect, move counting off the redirect path, and use unique keys to stop double prizes.
- **Senior:** The candidate also puts the number and the winner in one transaction, and explains a crash on each side of the commit. They separate clicks from qualified visits, do the hot campaign arithmetic, and say plainly that a cookie is not a person.
- **Principal:** The candidate also shows that a predictable rule can be gamed and changes the rule or the claim step. They tie the strength of the check to the prize value, define the audit invariant, raise legal and privacy limits, and propose a small first version with a measured trigger for growth.

**Common mistakes:** Some candidates spend the whole round on short codes. Others count at the redirect, so preview crawlers win prizes. Others keep the count in Redis and write the winner somewhere else, which breaks on a crash.
