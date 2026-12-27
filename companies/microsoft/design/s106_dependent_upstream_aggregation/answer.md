# s106: Low-latency aggregation over slow dependent services (answer)

**Short answer:** No live call to A or B fits the budget, so C must not call them while a user waits. C keeps its own copy of the needed fields, and a change stream from each source keeps that copy fresh. A request then does two fast local lookups, first the profile and then the orders, and each lookup should take about 10 ms. A new System D becomes one more stream, one more table and one more section in the response.

**Plan for 45 minutes:** The report gives no round length, so this plan assumes 45 minutes. Spend 5 minutes on questions, 5 on the latency argument and scale, 5 on the API and data model, 10 on the architecture, 15 on deep dives, and 5 on failures.

## **Clarify:**

I would ask these questions and then state the default that I use.

- **Freshness:** How old may the profile and the orders be? This is the most important question, because the whole design trades freshness for speed. I assume 60 seconds at most and 5 seconds normally.
- **Budget:** Is 500 ms an average or a tail target? I assume the 99th percentile at C's edge.
- **Dependency:** Which profile field does B need, and does it change? I assume `account_id`, which rarely changes.
- **Source access:** Can A and B publish changes or export data in bulk? I assume yes, and I cover the other case in the deep dives.
- **Partial results:** May C return the profile without the orders? I assume yes, with a clear label.
- **Upstream speed:** Can A or B be made faster, or can B accept `user_id`? I would ask, but I would not wait for it.

**Why live calls fail:** This table is the core of the argument, so I would write it on the board first.

| Plan | Time spent waiting on A and B | Result |
|---|---|---|
| Call A, then B | 500 + 500 = 1,000 ms | It is twice the budget. |
| Call A and B in parallel | not possible | B needs `account_id` from A. |
| Cache A's profile, call B live | about 10 + 500 = 510 ms | It is over the budget before C does any work. |
| Guess `account_id` from an old profile, call both in parallel | max(500, 500) = 500 ms | Nothing is left for C, and the tail is worse. |
| Read local copies of both | about 10 + 10 = 20 ms | It fits with a large margin. |

The third row matters most. The dependency looks like the problem, but B alone already uses the whole budget. Removing the dependency does not save the design.

**Functional requirements:** C returns the profile and recent orders for one user. It reports the age and state of each section. It accepts new sources.

**Priority under failure:** C prefers availability, so it serves an older copy with its age. Access checks are the exception, and they never rely on an old copy.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Page reads, average | 10M users x 5 views / 86,400 s | about 580 per second |
| Page reads, peak | 580 x 5 | about 2,900, so design for 3,000 per second |
| Local store reads, peak | 3,000 pages x 2 lookups | 6,000 per second |
| Order changes, average | 2M orders x 5 changes / 86,400 s | about 116 per second |
| Order changes, peak | 116 x 5 | about 580 per second |
| Profile changes, peak | 500,000 / 86,400 s x 5 | about 29 per second |
| Profile storage | 50M users x 2 KB | 100 GB |
| Order storage | 2M per day x 365 days x 400 bytes | about 292 GB |
| Storage with 3 replicas | (100 + 292) GB x 3 | about 1.2 TB |
| Response size | 2 KB + 20 orders x 400 bytes | about 10 KB |
| Change log, 7 days | 10.5M events per day x 1 KB x 7 | about 74 GB |

These numbers lead to three conclusions.

1. The change rate is about 610 events per second at peak, so keeping copies fresh is cheap.
2. Refreshing every user on a timer is not cheap. A full refresh every 5 minutes needs 50M / 300 s, which is about 167,000 calls per second to each source.
3. The system is small enough for one partitioned key-value store. Correctness of the copy is the hard part.

**Latency budget at the 99th percentile:** These are planning targets, and a load test must confirm them.

| Step | Target |
|---|---|
| Authentication and routing | 20 ms |
| Profile lookup | 10 ms |
| Order lookup, which uses `account_id` from the profile | 10 ms |
| Building and sending the response | 20 ms |
| Total | 60 ms, which leaves 440 ms spare |

## **API:**

```text
GET /v1/users/{user_id}/overview?sections=profile,orders
Authorization: Bearer <token>

200 OK
{
  "user_id": "u42",
  "sections": {
    "profile": {"state": "OK", "as_of": "10:00:07Z", "data": {"name": "Mina"}},
    "orders":  {"state": "OK", "as_of": "10:00:05Z",
                "data": [{"order_id": "o9", "status": "SHIPPED"}],
                "next_cursor": "..."}
  }
}
```

- **Section states:** `OK` means the copy is within its age limit. `STALE` means the copy is older than its limit. `BUILDING` means C has no copy yet and is loading one. `UNAVAILABLE` means C cannot read this section now.
- **Status codes:** C returns 200 when the profile is present, even if another section is not. It returns 503 only when it cannot read any required section.
- **Extension:** A new section adds one key under `sections`. Clients must ignore keys that they do not know, so D does not need a new API version.
- **Identity:** C takes the caller from the token and checks that the caller may view `user_id`.

## **Data model:**

C stores one small copy per source. Each copy uses the key that its own source uses.

```text
profile_view    PK user_id
                account_id, name, tier, ...      only the fields that C shows
                source_version, deleted

order_view      PK (account_id), sort (order_time DESC, order_id)
                status, total, item_summary
                source_version, deleted
                loaded_at      one value per account, set when loading completes

stream_progress PK (source, partition)
                applied_through_time

source_registry PK source                        the config for A, B and later D
```

- **Row per order:** Each order is its own row, so one status change touches one row. Reading the latest 20 orders is one range read on one partition.
- **Loaded marker:** `loaded_at` separates "this account has no orders" from "C has not loaded this account". Without it, C would show an empty list that is wrong.
- **Version:** `source_version` is a number that the source increases on every change. It lets C ignore old updates.
- **Minimal copy:** C stores only the fields that the page shows. This limits the personal data that C must protect.

**Store choice:** I choose a partitioned key-value or wide-column store, because every read is by key. On Azure, Cosmos DB fits this shape, and Event Hubs fits the change log. A sharded relational database would also handle 6,000 simple reads per second.

## **Architecture:**

```text
            WRITE SIDE (runs all the time, no user is waiting)

 System A --outbox/CDC--> +------------+     +-------------+
 System B --outbox/CDC--> | change log | --> | projectors, | --+
 System D (later) ------> | per source |     | one per     |   |
                          +------------+     | source      |   v
                                             +-------------+  +--------------+
 bulk export or slow reads --> loader ----------------------> | local views: |
 (first load, repairs)           ^                            | profile,     |
                                 |                            | orders, (D)  |
            READ SIDE            | load request               +--------------+
                                 |                                   ^
 client --> gateway --> Service C (stateless) ----- two lookups -----+
                                                  about 10 ms each
```

**Write path:**

1. A commits a profile change and writes an event to an outbox table in the same transaction. Change data capture then moves the event to the log.
2. The log is partitioned by the source key, so changes for one key stay in order.
3. A projector reads the event, keeps the fields that C needs, and writes the row if the version is newer.

**Read path:**

1. C checks the token.
2. C reads `profile_view` by `user_id` and gets `account_id`.
3. C reads `order_view` by `account_id`.
4. C adds the state and age of each section and returns the response.

The dependency between A and B is still present in steps 2 and 3. It no longer matters, because each step now costs about 10 ms.

## **Deep dives:**

### 1. Where should the join happen?

There are two ways to prepare the data.

- **One merged document per user:** The projector joins the profile and the orders and stores one document. A read is one lookup.
- **One view per source:** C stores the sources separately and joins them on each read. A read is two lookups.

I choose one view per source. An order event carries `account_id` and has no `user_id`. A merged document therefore needs a reverse index from account to user. It must also hold back orders that arrive before their profile, and it must rebuild the document when `account_id` changes. Separate views avoid all three problems, because the next read simply follows the new `account_id`.

The price is about 10 ms per read. I would switch to a merged document if the chain grew to many dependent steps, or if the join needed heavy computation.

### 2. Why is a cache with an expiry time not enough?

A simple cache calls A and B on a miss, so a miss costs at least 1,000 ms. The 99th percentile target therefore holds only if fewer than 1% of requests miss. A 95% hit rate sounds good, but 5% of requests would break the budget.

Those misses also fall on users who return after a break, because their entries have expired. The local views have no expiry time. They hold every user, and changes update them.

### 3. Duplicate, late and out-of-order updates

The log delivers each event at least once, so projectors will see repeats. The first load can also race with live changes. One rule covers all of these cases:

```text
write the row only if no row exists for this key,
or event.source_version > stored source_version
```

- A repeated event has an equal version, so it changes nothing.
- A late event has a lower version, so it changes nothing.
- A delete writes `deleted = true` with its version. The marker stays for 30 days, so a late update cannot bring the row back. That period is longer than the 7 days of log.
- A projector saves its log position only after the row is written. A crash causes a repeat, and the version rule makes the repeat harmless.

If a source has no version number, I would use its commit log position. I would not compare clock times from different machines.

### 4. First load and repairs

1. Start reading the change log first, and keep those changes flowing.
2. Load existing data from a bulk export or a read replica.
3. Write loaded rows through the same version rule, so the two flows cannot conflict.
4. Set `loaded_at` when all orders of an account are in.

If no bulk export exists, the loader must use the slow reads. At 1,000 users per second, 50 million users take 50,000 s, which is about 14 hours. Each source then has 1,000 x 0.5 s = 500 calls in flight. I would agree on that limit with each owner and slow down when their errors or latency rise.

### 5. A user whom C has never seen

C cannot build the page in 500 ms for this user, and the design should say so openly. C returns `BUILDING` right away and sends a high-priority load request. The client asks again after about 1.5 seconds. Concurrent requests for one user share a single load.

This case should be rare after the first load. New accounts reach C through A's change stream. The profile projector sees the new `account_id` and asks the loader for that account's orders at once. The loader then sets `loaded_at`, even when the account has no orders, so a new account does not stay in `BUILDING`. A login event can also trigger a load before the user opens the page.

### 6. A user who just placed an order

The normal delay is about 5 seconds, so a user can open the page before the new order arrives. The client already has the new `order_id` from the checkout response. It sends that id to C as `expect_order`. If C does not have the order yet, it marks the section with `"pending_order": "o10"`. The page then shows "processing" for that order, and it does not pretend that the order is missing.

### 7. When A and B cannot publish changes

I would go down this list and stop at the first option that the owners accept.

1. **Database change capture:** This needs access to the source database but no code change in the service.
2. **Changed-since query:** C asks each source for rows changed since the last check, every few seconds. This option misses deletes, so it needs a periodic full comparison.
3. **Refresh on use:** C serves its stored copy at once and refreshes it in the background when it is older than 5 minutes.

Option 3 has a cost that I can estimate. Two sessions per active user give 20 million refreshes per day. That is about 230 per second on average and about 1,160 per second at peak for each source. The first view in a session can show data from the last visit, so this option breaks the 60-second limit. The product owner must accept that before we choose it.

### 8. Adding System D

Each source is described by one registry entry, and the read path follows the entries.

```text
source: loyalty
key: user_id                 # or "profile.account_id", "orders[].order_id"
version_field: revision
max_age_seconds: 300
required: false
mode: copied                 # or "live" with a deadline
```

The steps for D are the same for every later source:

1. Write an adapter that turns D's events into the common form of key, version, delete flag and fields.
2. Create D's view and load the existing data.
3. Run D in the dark, and compare C's copy with D for a sample of users.
4. Turn on the section for a small share of clients, and then for everyone.

A and B do not change, and neither do their projectors. C reads sections in dependency order and runs independent ones at the same time. If D uses `user_id`, it is read together with the profile and adds almost no time. If D needs an order id, the chain gains one more step of about 10 ms.

**Live-only D:** Some data may not be copied. C then calls D while it reads the local views, with a deadline of 300 ms and no retry. If D misses the deadline, C returns the rest and marks D as `UNAVAILABLE`. If D also takes 500 ms, a live call cannot work, and the section must load separately on the page.

### 9. Access and privacy

An old copy must not decide who can see data. Suppose a user is removed from `acc7`, and C still has the old profile. C would then show another person's orders for up to a minute. C should check account membership with the token or the authorization service, and it must hide the orders section when that check fails.

C now holds personal data. It needs encryption, access logs, and a deletion path that covers the views, the log and the backups.

## **Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Copy data ahead of time | Reads take tens of milliseconds and survive source outages. | Data can be seconds old, and C runs a pipeline. | Orders must be exact at every read. |
| One view per source | There is no reverse index, and D is independent. | Each dependent step adds a lookup. | The chain becomes long, or the join is heavy. |
| Copy every user | There are almost no misses. | It uses 1.2 TB, and much of it is for inactive users. | Storage dominates cost and slow first visits are acceptable. |
| Change stream | It is fresh at a low load on the sources. | The source teams must take part. | The sources cannot be changed. |
| Partial responses | One bad source does not break the page. | Clients must handle section states. | The caller needs all sections or none. |

**If orders must be exact:** The stated numbers make this impossible through B's 500 ms read. I would say that directly and offer three choices. B can provide a faster read, C can own the order data, or the budget can grow.

## **Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| A or B is down for an hour | Reads keep working, and new changes stop arriving. | C marks the section `STALE` after 60 seconds. The projector catches up afterwards. |
| A projector stops or falls behind | The copy gets older with no visible error. | Alert on age, restart the projector, and replay from the log. |
| One event cannot be parsed | Its partition would stop. | Retry a few times, move the event to an error queue, and reload that key from the source. |
| A bug writes wrong values | The copy is wrong but has a current version. | Fix the code, build a new view from a fresh load plus the log, and switch reads to it. |
| The local store loses a replica | Some reads are slow. | Read from another replica after a short wait. |
| The local store is fully down | C cannot answer. | Return 503. Never send all traffic to A and B, because 3,000 requests per second could take them down. |
| A source changes its event format | Fields go missing. | Check the format in the source's build, and accept only compatible changes. |

**Availability:** If C called A and B live and each were up 99.9% of the time, C could reach at most about 99.8%. With local views, C's reads do not depend on either source being up.

**How to measure age correctly:** The age of a row is not the age of its last change. A profile that last changed two years ago can be perfectly fresh. C therefore tracks how far each projector has read. Each source sends a heartbeat event every few seconds, so a quiet stream looks different from a broken one. The `as_of` value comes from this progress mark.

**What I would alert on:**

- The 99th percentile latency of C is above 200 ms for 5 minutes. This warns early, well before 500 ms.
- The age of any source is above 60 seconds.
- More than 0.1% of responses contain `BUILDING`.
- The error queue is not empty.
- A comparison job reads a random sample from A and B at a low rate, and more than 0.01% of rows older than 60 seconds do not match.

## **Follow-ups:**

1. **Why does caching only A fail?** B alone takes 500 ms, so the total is over the budget even when the profile is free.
2. **Why not a cache with an expiry time?** A miss costs 1,000 ms, so the target fails when 1% or more of requests miss.
3. **What does a brand-new user see?** The user sees a `BUILDING` state at once, and the data appears after about 1.5 seconds. New accounts normally arrive earlier through the stream.
4. **What does a user see one second after ordering?** The client sends the new order id, and C marks it as pending until the event arrives.
5. **What if `account_id` changes?** The profile row changes, and the next read uses the new key. No orders are rewritten, because they are stored by account.
6. **How are bad event orders handled?** A row is written only when the event has a newer version.
7. **How is the first load kept safe?** The loader prefers a bulk export. Otherwise it uses an agreed rate limit and takes about 14 hours at 1,000 users per second.
8. **What does D need?** It needs one adapter, one view, one registry entry, a load, a comparison run and a gradual release.
9. **What if B is down for an hour?** Orders are served with an old `as_of` time and the state `STALE`. The stream catches up later.
10. **How do you prove the copy is right?** A comparison job checks random users every day and reloads any key that differs.
11. **What if traffic grows ten times?** Reads grow to 60,000 lookups per second, so I add partitions and stateless servers. Load on A and B follows the change rate, so extra reads do not reach them.
12. **What about several regions?** Each region keeps its own views and reads a copy of the log. The version rule makes the order of arrival between regions harmless.

## **What a strong answer shows at each level:**

The report does not name a level, so these bands are coaching advice.

- **SDE II:** The candidate shows with arithmetic that live calls cannot work. They propose local copies that are updated ahead of time, define the API and tables, and handle duplicates and missing users.
- **Senior:** The candidate asks about freshness before drawing anything. They see that B alone uses the budget, compare a merged document with separate views, and plan the first load, monitoring of age, and the steps for D.
- **Principal:** The candidate treats this as an agreement between teams. They define who owns the event format and the age limit, plan for sources that will not cooperate, cover access and deletion of copied data, and say when the budget and the freshness need cannot both hold.

**Common mistakes:**

- The candidate proposes parallel calls and forgets that B needs A's output.
- The candidate says "add a cache" and gives no hit rate, no miss path and no rule for updates.
- The candidate falls back to live calls when the store fails, which can overload A and B.
- The candidate shows an empty order list when the data has simply not been loaded.
