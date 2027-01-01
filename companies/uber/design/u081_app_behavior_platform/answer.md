# u081: Design answer

**Short version:** The app and the backend send versioned events to one durable log. A streaming path builds fresh funnels and features from the log. A batch path rebuilds the same results from an immutable raw layer and is the version of record. The most valuable outputs are sessions, journeys that end in a real outcome, and feature tables that are correct at any past moment. Quality checks run at every stage, and the hardest one looks for events that never arrived.

**Suggested pacing for 60 minutes:** Spend 6 minutes on scope, 4 on scale, 8 on the event contract and tables, 10 on the diagram, 22 on deep dives, and 10 on failures and trade-offs. The interviewer may answer your questions vaguely, so state a default each time and move on.

**Clarify:**

Open with a concrete case: "A user searches for ramen, opens two stores, adds an item, orders, gets a late delivery and asks for a refund. I want one record that tells this whole story." Then settle these points.

| Question | Default if the answer is vague |
|---|---|
| Which consumer matters most? | Models first, dashboards second, business systems third |
| Which decision needs fresh data? | Ranking during a session, and alerts on a broken funnel |
| Which numbers must be exact? | Orders and refunds, which must match the systems that own them |
| What is a session? | Client activity with no gap of 30 minutes or more |
| What is a conversion? | An accepted order within 24 hours of the first search |
| How late can an event be? | Up to 7 days, because phones go offline |
| Who defines events? | Product teams do, under a shared contract |

The first question shapes the design. A dashboard needs aggregates by day. A model needs clean rows per user, and it needs to know what was true at the moment of each prediction.

**Scale:**

These are planning figures from the Assumptions list. The report gives no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Client events per day | 40M users x 2 sessions x 60 events | 4.8 billion |
| Server events per day | 40M orders x 8 events | 320 million |
| Average rate | 5.12B / 86,400 s | about 59,000 per second |
| Peak rate | 59,000 x 4 | about 237,000 per second, or 237 MB/s |
| Client requests at peak | 222,000 events / 2 per batch | about 111,000 per second |
| Raw data per day | 5.12B x 1 KB | 5.12 TB |
| Stored per day | 5.12 TB / 5 for compressed Parquet | about 1 TB |
| Raw layer, 90 days | 1.02 TB x 90 | about 92 TB |
| Clean events, 400 days | 1.02 TB x 400 | about 410 TB |
| Message log, 3 days | 5.12 TB x 3 days x 3 replicas | about 46 TB before compression |
| Online features | 100M recent users x 1 KB | about 100 GB per copy |

**Why batches are small:** A session has 60 events in about 10 minutes of use, or one event every 10 seconds. The 10-second timer therefore fires with about 2 events in the queue, long before the limit of 20. Raising the timer to 30 seconds gives about 4 events per batch and halves the requests, but it adds 20 seconds of delay. Batches of 20 mostly appear after a phone comes back online.

**Fleet sizes:** The per-node rates are guesses that a load test must confirm.

- **Partitions:** At 5 MB/s per partition, 237 MB/s needs 48 partitions. I create 256 to leave room for growth.
- **Brokers:** Three replicas turn 237 MB/s into 711 MB/s of writes. At 100 MB/s per broker that needs 8 brokers. I run 15 over three zones, so 10 remain after the loss of a zone.
- **Stream workers:** At 10,000 events per second per core, the peak needs 24 cores. I run 96, for a capacity of 960,000 per second.
- **Catch-up:** A one-hour outage at peak leaves 853 million events. The spare capacity is 723,000 per second, so the job catches up in about 20 minutes.
- **Open sessions:** 80 million sessions per day stay open about 40 minutes each, which is 10 minutes of use plus the 30-minute gap. That is 2.2 million open sessions on average and about 9 million at peak. At 2 KB each, the state is about 18 GB.
- **Backfill:** Reading 90 raw days is 92 TB. At 20 MB/s per core that is about 1,300 core-hours. I plan for three times that because of shuffles, so 1,000 cores need about 4 hours.

**Freshness budget:** The app sends a batch every 10 seconds or 20 events. The gateway and the log take 1 second, the stream job updates its output every 30, the store write takes 5, and the dashboard refreshes every 30. The total is about 76 seconds, which fits inside 2 minutes.

The gateway needs many small stateless servers, but ingest rate is not the hard part. Correct sessions, linked outcomes and trusted features are the hard part.

**API:**

```text
POST /v1/events:batch                    (gzip, sent by the app SDK)
  {"batch_id", "sent_at",                sent_at is refreshed on every attempt
   "client": {"platform", "app_version", "os_version", "sdk_version"},
   "events": [ ...envelope below... ]}
  202 {"accepted": 19,
       "rejected": [{"event_id", "reason": "UNKNOWN_EVENT"}]}
  429 or 503 with Retry-After            the app keeps the batch on disk

PUT  /v1/event-types/{name}/versions/{n}
  {"owner", "fields", "required", "sensitivity", "expected_volume"}
  409 if the change breaks older readers

GET  /v1/funnels/{name}?from=&to=&city=&platform=
  200 {"steps": [{"name", "users", "rate_from_entry"}],
       "definition_version": 4,
       "as_of": "...", "certified_through": "2026-06-14"}

POST /v1/features:batchGet
  {"entity": "user", "ids": [...], "features": ["orders_30d:v2", ...]}
  200 {"rows": [{"id", "values", "computed_at", "missing": [...]}]}

POST /v1/backfills
  {"dataset", "from", "to", "code_version", "reason", "dry_run": true}
  202 {"backfill_id", "estimated_cost", "downstream_datasets": [...]}
```

- **Durable answer:** The gateway sends 202 only after the log confirms the write on at least two replicas. The app deletes its local copy only after that answer.
- **Trusted identity:** The gateway takes the user from the login token. It never trusts a user ID in the body.
- **Rejected events:** An invalid event goes to quarantine with a reason, and the rest of the batch continues. The app does not resend a rejected event.
- **Server events:** The order, payment and rating services write each outcome to an outbox table in the same transaction as the state change. A relay then publishes it. An order can therefore never exist without its event.

**Data model:**

**Event envelope:** Every event has the same outer fields, and the `payload` depends on the event type.

```text
event_id         UUID made in the app before the first send
event_name       "add_to_cart"
schema_version   3
source           "client" or "server"
user_token       null when logged out
device_token     always present for client events
session_id       made by the app, a hint that the pipeline checks
seq              counter per app install, used to detect loss
entity_ids       {"store_id", "item_id", "cart_id", "order_id", "trip_id"}
event_time       device clock for the app, server clock for services
received_at      set by the gateway
client           {"platform", "app_version", "os_version", "city_id"}
payload          typed fields for this event name and version
```

The cleaning job adds two columns to the `events` table. `event_date` is the UTC date of the corrected event time. `person_token` is the user token when it is known and the device token otherwise.

Clicks come from the app, because only the app sees them. Conversions, refunds and completions come from the backend, because the backend decides them. A tap on "Place order" is only an attempt, so it has the separate name `order_tapped`.

| Table | One row per | Partitioned by | Write rule |
|---|---|---|---|
| `raw_events` | Event as received, after tokenization | Arrival date | Append only |
| `quarantine` | Rejected event with a reason code | Arrival date | Append only, kept 14 days |
| `events` | Valid, unique event | Event date, sorted by event name and user | Merge by `event_id` |
| `identity_link` | Device, user and valid time range | None | Merge by key |
| `sessions` | Canonical session with start, end, entry point and counts | Session start date | Replace the affected users |
| `journeys` | User, funnel and entry date, with the time of each step | Entry date | Replace the affected users |
| `order_outcomes` | Order with session, status, refund total and latest rating | Order date | Merge by `order_id` |
| `funnel_agg` | Entry hour, city, platform and step | Entry date | Replace whole partitions |
| `user_features` | User, feature group and `available_at` | Date | Append only |

**Format:** I use compressed Parquet with Apache Iceberg. It gives atomic commits, new columns without a rewrite, and old snapshots for rollback.

**Funnel size:** 10,000 cities x 24 hours x 3 platforms x 8 steps is at most 5.8 million rows per day. A column store answers from that in well under a second. App version gets its own smaller table, because adding it here would multiply the row count.

**Architecture:**

```text
  Uber app SDK                      Order, payment, rating services
  (disk queue, batches)                    (transactional outbox)
        |                                          |
        v                                          |
  Ingest gateway  <---- schema registry ---->  Outbox relay
  (auth, validate, tokenize)                       |
        |        \                                 |
        |         +----> Quarantine                |
        v                                          v
  +-----------------------------------------------------+
  |        Durable log (Kafka, 3 days)                  |
  |   client.events  (key = device)   server.events     |
  +-----------------------------------------------------+
        |                                  |
        | FRESH PATH                       | CORRECT PATH
        v                                  v
  Stream job (Flink)                 raw_events (every 5 min)
  dedupe, live sessions,                   |  hourly and daily, Spark
  live funnel, fast features               v
        |                            events (clean, unique)
        |                                  |
        |                                  v
        |                     sessions -> journeys -> order_outcomes
        |                                  |
        |                                  v
        |                     checks, then atomic publish
        |                          |               |
        v                          v               v
  +------------------+     funnel_agg        user_features (offline)
  | Online feature   |<--- (certified) ---+        |
  | store (key-value)|<--------------------- daily load
  +------------------+             |               |
        |                          v               v
   Model services          Column store      Training sets
        |                  (ClickHouse)      (point-in-time join)
        |                          |
        |                    Dashboards, funnel API
        v
  Signals topic ---> marketing, support and other business systems

  Across all layers: catalog, lineage, quality checks, access, cost
```

The stream job also writes its live funnel counts to the column store.

**The path of one event:**

1. The app writes `add_to_cart` to its disk queue and sends it within 10 seconds.
2. The gateway validates it, replaces the IDs with tokens, writes it to the log and answers 202.
3. The stream job drops it if it is a repeat. It then moves the user one funnel step forward and updates the cart features.
4. The raw writer stores it within 5 minutes, and the hourly job merges it into `events`.
5. The nightly job rebuilds the affected sessions and journeys. The results are published after the checks pass.

**Deep dives:**

### 1. Event contract and tracking quality

Bad tracking is the most common source of bad data, so I start at the app.

- **Typed code:** The registry generates Swift, Kotlin and TypeScript classes. A developer cannot misspell an event name or forget a required field.
- **Tests before release:** A UI test walks through the main journey and compares the emitted events with the expected list.
- **Ownership:** Every event type has an owner, a description and an expected volume. An event without an owner is not accepted.
- **Priority on the phone:** The disk queue has a size limit. When it is full, scroll and impression events are dropped first, and funnel steps are dropped last.
- **Sampling:** High-volume events such as impressions can be sampled by a hash of the session. The event stores its sampling rate, so counts can be scaled up. Funnel steps are never sampled.

**Detecting lost events:** Most checks see only the rows that arrived. The `seq` counter shows what is missing. If an install sent numbers 1 to 100 and we hold 97 of them, then 3 were lost or are late. I track the arrival rate by platform and app version. A dropped scroll event also uses a number, so the app reports the count of events that it dropped on purpose.

The counter cannot find an event that the code never created. For that case I compare neighboring facts. Every `order_placed` from the backend should have an earlier `add_to_cart` from the app.

**Schema changes:**

| Change | Action |
|---|---|
| New optional field | Accept it and add a nullable column |
| Removed optional field | Accept it, and keep the old column as null |
| Rename, narrower type or new meaning | Reject it. The owner publishes a new version, and both versions run for a while |
| Unknown version arrives | Quarantine it and alert the owner. Replay it after the version is registered |

Old app versions stay on phones for months. The `events` table therefore has one mapping from each schema version to the current columns, and consumers never see the difference.

### 2. Duplicates, late events and wrong clocks

I promise at-least-once delivery and a final state in which each event counts once.

- **Stream path:** The job remembers event IDs for 1 hour. At peak that is 853 million IDs. At 40 bytes each this is about 34 GB, so it lives in a disk-backed state store. A repeat after 1 hour can inflate a live number for a while.
- **Batch path:** The merge into `events` uses `event_id` as its key, so a repeat of any age inside the 7-day limit changes nothing.
- **Outputs:** Jobs write full values for a key and never add to a stored number. A rerun writes the same result again.

**Wrong clocks:** A phone clock can be off by hours. Each attempt sends a fresh `sent_at` from the same clock. The gateway estimates the error as `received_at - sent_at` and adds it to `event_time`. I apply this only when the error is above 1 minute, and I keep the original value.

This correction has a small trap. Two copies of one event can get times that differ by some seconds, so they can fall on both sides of midnight. The merge therefore looks for the ID in the event date and in the two neighboring dates.

**Late data:** The hourly job reads new raw rows by arrival time and lists the users and event dates that they touch. It rebuilds only those. In the example, b3 arrives at 15:00 for 10:52. The live funnel shows 1 cart at 11:00, and the corrected funnel shows 2.

When a certified day changes, it gets a new version, and its consumers can see the difference. Events more than 7 days late are stored and counted, and they need a reviewed backfill.

### 3. Sessions

The app sends its own `session_id`, but I do not trust it for analysis. Older app versions use other rules, and a crash can start a new ID. The pipeline computes a canonical session with one rule for everyone.

```sql
WITH marked AS (
  SELECT person_token, event_id, event_time,
         CASE WHEN event_time - LAG(event_time) OVER w < INTERVAL '30' MINUTE
              THEN 0 ELSE 1 END AS is_new
  FROM events
  WHERE source = 'client'
  WINDOW w AS (PARTITION BY person_token ORDER BY event_time, event_id)
), numbered AS (
  SELECT *, SUM(is_new) OVER (
      PARTITION BY person_token ORDER BY event_time, event_id
      ROWS UNBOUNDED PRECEDING) AS session_no
  FROM marked
)
SELECT person_token, session_no,
       MIN(event_time) AS started_at, MAX(event_time) AS ended_at,
       COUNT(*) AS event_count
FROM numbered
GROUP BY person_token, session_no
```

The first event of a person has no previous event, so the comparison is null and the `ELSE` branch starts a session. On the example this returns one session for u1, two for u2 and one for u3. The query leaves out the 24-hour limit that is described below.

- **Midnight:** A session belongs to the date on which it starts. The job for one day also reads the neighboring days, so a session is never cut at midnight. A session is closed by force after 24 hours, which also contains bots.
- **Late events can join sessions:** Suppose two sessions are 40 minutes apart and a late event falls in the middle. The two sessions become one. The job therefore deletes and rewrites all sessions of that user for the affected dates.
- **Session keys can change:** The key is a hash of the person and the start time. An earlier late event changes it, so other tables take the key from `sessions` in the same release and never store an old one.
- **Live sessions:** Flink session windows apply the same 30-minute gap and also merge windows. Real-time features use the state of the open session and do not wait for it to close.

**Logged-out users:** `person_token` is the user when known and the device otherwise. When a user logs in, I link the earlier logged-out events of the same session to that user. I do not link older sessions, because people share devices. The `identity_link` table keeps the time range of each link, so the rule can change later.

### 4. Funnels that end in a real outcome

A funnel must follow one person through ordered steps. Separate counters fail here. In the example the counter for store views says 3, while only 2 people reached that step after a search.

```sql
WITH s1 AS (
  SELECT person_token, MIN(event_time) AS t1
  FROM events
  WHERE event_name = 'search' AND event_date = :d
  GROUP BY person_token
), s2 AS (
  SELECT s.person_token, s.t1, MIN(e.event_time) AS t2
  FROM s1 s LEFT JOIN events e
    ON e.person_token = s.person_token AND e.event_name = 'store_view'
   AND e.event_time >= s.t1 AND e.event_time < s.t1 + INTERVAL '24' HOUR
   AND e.event_date BETWEEN :d AND :d + 1
  GROUP BY s.person_token, s.t1
), s3 AS (
  SELECT s.person_token, s.t1, s.t2, MIN(e.event_time) AS t3
  FROM s2 s LEFT JOIN events e
    ON e.person_token = s.person_token AND e.event_name = 'add_to_cart'
   AND e.event_time >= s.t2 AND e.event_time < s.t1 + INTERVAL '24' HOUR
   AND e.event_date BETWEEN :d AND :d + 1
  GROUP BY s.person_token, s.t1, s.t2
)
-- the step 'order_placed' repeats the same pattern and gives t4
SELECT COUNT(t1) AS searched, COUNT(t2) AS viewed, COUNT(t3) AS carted
FROM s3
```

- **Why the earliest match is correct:** Taking the earliest valid time for each step leaves the most time for the next one. If any ordered path exists, this method finds it.
- **Null steps:** When `t2` is null, the comparison `event_time >= t2` is never true, so later steps stay null as well.
- **Speed:** In Spark I would sort the funnel events of each user and scan them once. This needs one shuffle, while the SQL above needs several joins.
- **Closing time:** A user who enters at 23:59 has until 23:59 on the next day. The funnel for day D is therefore certified on day D+2 at 06:00 UTC. Showing it earlier without a label would make the last day look worse than it is.

**Linking outcomes:** The app sends `cart_id`, and the order service copies it into `order_placed` with the new `order_id`. From there, completion, refund and rating events all carry `order_id`. One join chain then leads from a search to a refund.

- **Outcomes mature slowly:** A refund can come weeks later. The refund updates `order_outcomes` for the original order. A refund rate is shown only for orders that are at least 30 days old, or with a label that it is still open.
- **Refunds add up:** An order can have several partial refunds. Each refund has its own ID, and the total is the sum over unique refund IDs.
- **Ratings can be edited:** The rating with the highest version wins.

**Live funnel:** The stream job keys by person and keeps the entry time and the deepest step for 24 hours. When a user reaches a new step, it raises the count for the entry hour, city and platform. It writes the full count each time, so a restart cannot add twice.

### 5. Feature tables for models

This part separates a data platform for models from a dashboard. I define each feature once, with a name, version, owner, entity, window and default value.

| Feature | Entity | Path | Use |
|---|---|---|---|
| `orders_30d`, `refund_rate_90d` | User | Daily batch | Ranking, support, risk |
| `search_to_order_rate_30d` | User, store | Daily batch | Ranking |
| `cuisine_views_this_session` | User | Stream | Ranking inside the session |
| `cart_age_minutes`, `cart_value` | User | Stream | Reminders, ranking |
| `store_conversion_1h` | Store | Stream | Detecting a store with a problem |

**Rates with little data:** A new store with 1 order from 1 view does not convert at 100%. I store the smoothed rate `(orders + k x prior) / (views + k)`. The prior is the city average. With k = 50 and a prior of 10%, this store gets (1 + 5) / (1 + 50), or about 12%.

**No leakage from the future:** A training row may use only what the system knew at prediction time. Each feature row therefore stores `available_at`, which is the time when serving could first read it. The training join takes the newest row with `available_at` at or before the prediction time.

An example shows why event time is not enough. An order at 23:50 enters `orders_30d` at 06:00 the next morning. A prediction at 01:00 could not have seen it. A join on event time would include it, and the offline score would be too good.

**Same values in training and serving:** The batch and stream jobs share the feature definitions, and a test sends one fixed input through both. The model service also logs the feature values that it used. A daily job compares a sample of them with the offline table. For new models, the logged values are the safest training data.

**Online store:** The daily job loads batch features, and the stream job writes fast features. They use separate column groups with separate write times, so one never overwrites the other. Reads are 50,000 per second against 100 GB, which a replicated key-value store can hold in memory. A missing or old value returns the default and appears in `missing`.

**Labels:** The platform also publishes labels such as "ordered within 24 hours" and "refunded within 30 days". A label row has a time at which it is final. Training must exclude rows whose label is still open, because they look like negatives.

### 6. Two paths with one meaning

Two code paths can drift apart, so I limit the difference.

- **Batch is the version of record:** The stream gives early values, and batch replaces them. A dashboard reads certified data up to `certified_through` and live data after it. It never adds the two together for the same period.
- **Shared definitions:** Step order, session gap and filters live in one versioned configuration that both jobs read. Both sides must have the same `definition_version` before a dashboard combines them.
- **Parity test:** CI sends the same input with duplicates, late rows and a clock error through both paths. The results must agree once all rows are inside the lateness limit.
- **Daily comparison:** An alert opens when a live value differs from the certified value by more than 1% and late data does not explain it.

I keep the stream path small. It serves the live funnel, a few features and the signals topic. Everything else is hourly or daily.

### 7. Serving each consumer

| Consumer | Surface | Guarantee |
|---|---|---|
| Model in production | Online feature store | p99 under 20 ms, with defaults |
| Model training | Offline feature tables with a point-in-time join | Repeatable from a snapshot ID |
| Dashboards | Column store through the funnel API | Shows `as_of` and `certified_through` |
| Analysts | SQL on `events`, `sessions` and `journeys` | Must filter by date, with a scan limit |
| Business systems | Signals topic or a daily export | At-least-once, with an idempotency key |

**Abandoned cart signal:** The stream job starts a 60-minute timer when a cart gets its first item. An `order_placed` event cancels it. When the timer fires, the job publishes a signal with `cart_id` as its idempotency key. The marketing system checks the order service just before it sends, because the order event may be late. It also applies the user's consent settings.

**Money:** Finance does not take revenue from clicks. The payment ledger owns the money, and this platform only joins it to behavior.

### 8. Cleaning and quality checks

| Check | Example | Action on failure |
|---|---|---|
| Schema | Known name and version, correct types | Quarantine the event |
| Missing IDs | `order_placed` without `order_id` | Quarantine the event |
| Uniqueness | One row per `event_id` | Block the publish |
| Volume | Events per user by platform and app version, against the same weekday | Alert the owner, and block critical tables |
| Order of steps | Share of orders with no earlier cart event | Alert above the usual level |
| Completeness | Share of `seq` numbers that arrived | Warn below 99.5% |
| Lateness | Share of events more than 1 hour late | Warn when it doubles |
| Reconciliation | Orders and refunds against the order and payment systems | Block the certified publish on any missing or different row that has no recorded reason |

One accounting rule covers every run of the cleaning job. The rows read equal the new rows, plus the duplicates, plus the quarantined rows. Any other result means that data disappeared without a trace.

Each batch result is written to a separate branch first. The checks run there, and one atomic step publishes it. If a check fails, readers keep yesterday's correct version with a warning that it is late.

**Bots:** Test accounts and automated traffic are marked with a flag and are not deleted. Standard tables exclude them, and the fraud team can still study them.

### 9. Backfills and rule changes

1. Give the new rule a new `definition_version`.
2. Do a dry run that lists the partitions, the cost and the downstream tables.
3. Fix the input snapshot, and write the result to a separate branch with its own compute pool.
4. Compare the old and new values by day, and ask the metric owner to approve the difference.
5. Process the rows that arrived meanwhile, run the checks again and publish.
6. Rebuild `sessions`, then `journeys`, then `funnel_agg` and the features, in that order.

Raw data stays 90 days and clean events stay 400. A change of session or funnel rules can therefore go back 400 days. A bug in the cleaning step can be repaired for only 90 days.

A backfill of features writes the date on which it ran as `computed_at` and rebuilds `available_at` from the normal schedule. Without this rule, a new feature would have no usable history for training.

### 10. Privacy and access

- The gateway replaces user and device IDs with keyed tokens, and it removes free text such as search queries that look like phone numbers or addresses.
- Exact location is reduced to a city or a coarse grid cell, unless an approved event type needs more.
- Consent travels with the event. Events without consent for personalization never enter feature tables.
- A deletion job finds the token, rewrites the files in every layer, removes the online features and expires old snapshots. Each backfill applies the deletion list again.
- Few people can read raw data. Dashboards hide groups with fewer than 20 users.

**Trade-offs:**

| Decision | Gain | Cost |
|---|---|---|
| Stream path and batch path | Fresh signals and correct history | Two jobs that must agree |
| Outcomes from the backend, clicks from the app | Conversions are true | A join between two sources |
| Sessions computed in the pipeline | One rule for every app version | More compute, and keys that can change |
| 24-hour funnel window | Slow decisions are counted | Certified numbers come one day later |
| 1 hour of live deduplication | State stays near 34 GB | Rare late repeats inflate live counts |
| Point-in-time feature history | Honest offline evaluation | Much more storage than the latest value alone |
| Block the publish on failed checks | Readers never see bad numbers | Data is sometimes late |
| Raw data for only 90 days | Lower cost and less personal data | Old cleaning bugs stay |

**One path instead of two:** A single stream job with replay from the log is a fair alternative. I keep batch, because the log holds only 3 days and refunds arrive weeks later. Large joins over months of history are also easier to run and to repeat in batch.

**The simplest version:** At 1% of this traffic I would drop Flink. The gateway and the log stay, a small job loads the warehouse every 15 minutes, and SQL builds sessions and funnels. Daily features are enough for the first model.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| The gateway is down | Phones keep events on disk and retry with jitter | Data comes late, and only full queues lose data |
| All phones retry at once | A wave of traffic follows the outage | `Retry-After` with random delay, quotas and spare capacity |
| The log loses a zone | Ten brokers remain, and writes continue | Replace the brokers and watch replication |
| The stream job crashes | It restarts from a checkpoint and rewrites full values | Page if it is over 5 minutes behind |
| A bad app release | Jobs succeed, but a funnel step falls | The volume check by app version finds it. Turn the release off |
| The outbox relay stops | Orders seem to disappear from the funnel | Alert on the age of the oldest unsent row |
| The nightly job fails | Readers keep the last certified version | Retry, then page the owner before 06:00 |
| The online store is slow | Model latency rises | Short timeout, defaults, and an alert on the default rate |
| One device sends millions of events | One partition becomes hot | Quota per device at the gateway, and a bot flag |

**Signals to watch:**

| Signal | Alert |
|---|---|
| Age of the newest complete live window | Page above 5 minutes |
| Consumer lag in time | Page above 10 minutes, far below the 3-day log limit |
| Quarantine rate by event and app version | Warn at 0.1%, page at 1% |
| Conversion of each step by platform | Alert outside the usual range for that hour and weekday |
| Orders in the platform against the order service | Page above 0.1% |
| Live value against certified value | Alert above 1% |
| Online feature against offline feature | Alert when over 0.5% of sampled values differ |
| Share of default feature values | Alert when it doubles |
| Predicted finish of the nightly run | Warn at 04:30 if it is later than 06:00 |

A finished job can still produce wrong data. I therefore trust volume, completeness and reconciliation more than the job status. The thresholds are starting points that need tuning on real data.

**Follow-ups:**

1. **Android stops sending `add_to_cart`:** Volume by app version falls, and orders without a cart event rise. The backend still reports orders, so conversion totals stay right. I mark the step as unreliable for that version and do not invent the missing rows. Features that use cart events go back to their defaults for those users.
2. **Live and daily funnels differ:** I check the definition version first, then the time zone and the entry date, then whether the 24-hour window is closed. After that I look at late events and duplicates. For one bad hour, I compare the two sets of `event_id`.
3. **Three days of offline events:** They are inside the 7-day limit. The next hourly run merges them by event date and rebuilds the sessions and journeys of that user. Certified days get a new version. The live path ignores these events.
4. **Login in the middle of a session:** I link the logged-out events of that session to the user. Older sessions on the device stay separate, because another person may have used it.
5. **Good offline, poor online:** I check for leakage first, by looking at `available_at`. Next I compare logged features with offline values, then the default rate, then feature age. Labels that were still open during training are another common cause.
6. **Session timeout changes to 20 minutes:** This is a new definition version and a backfill in the order of section 9. The metric owner should expect more sessions and a lower conversion per session, even though user behavior did not change.
7. **Deletion of one user:** Section 10 gives the steps. The log expires by itself after 3 days, and quarantine expires after 14.
8. **Abandoned carts:** Section 7 describes the timer, the idempotency key and the last check with the order service.
9. **Ten times the traffic:** The peak becomes 2.4 million events per second. Stream state for deduplication grows to about 340 GB, and storage cost grows with it. I would sample impressions first, then shorten the live deduplication window, then add partitions and workers. New partitions change which partition a device maps to, so I drain the old ones first or start a new topic.

**What a strong answer shows at each level:**

- **SDE II:** The candidate draws a working path from the app to a dashboard. The answer has a clear event schema with an ID, a version and a timestamp. It separates raw data from clean data, removes duplicates by key, and explains the session rule.
- **Senior (L5):** The candidate leads the vague prompt with a concrete journey and picks a main consumer. The answer takes outcomes from the backend, links steps into an ordered funnel, and shows how late events change sessions. It keeps the stream path small and corrects it with batch. It explains point-in-time features without being asked.
- **Staff (L6):** The candidate treats tracking as a contract between teams with owners and tests. The answer finds events that never arrived, plans rule changes over history, and covers consent and deletion. It names what to build first and which consumers should wait.

**Build order:** I would ship one journey first, with the event contract, the raw layer, daily sessions and one certified funnel. The offline feature table for one model comes next. The stream path comes last, when a named consumer needs fresh data.

**One sentence to say:** "Collecting clicks is the easy part, so I would spend our time on sessions, outcomes that the backend confirms, and features that are correct at the moment of prediction."
