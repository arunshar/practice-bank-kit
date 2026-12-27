# p069 answer: Mobile app analytics event collection

**Main idea:** The phone saves each event to disk with a unique ID and a sequence number. It then sends batches until the server confirms them. The server confirms only after a replicated log holds the batch. A stream job cleans and dedupes the events for live dashboards, and a daily batch job produces the final numbers. All figures below are my assumptions unless the prompt gives them.

**Time plan for 45 minutes:** Spend 5 minutes on questions, 4 on scale, 7 on the API and data model, 8 on the diagram, 16 on deep dives and 5 on failures. If the prompt is only "design an API", spend 15 minutes on the client contract and the endpoint first.

**Clarify:**

| Question | Default if the interviewer leaves it to me |
|---|---|
| Who reads the data? | Product analysts, dashboards and app-quality teams |
| How fresh must it be? | 5 minutes at p95 for connected phones |
| How much loss is acceptable? | Under 0.1 percent for critical events and under 1 percent for the rest |
| Do purchases drive accounting? | No, the order system does |
| How long can a phone stay offline? | 7 days before its events expire |
| Is one app or many apps in scope? | Many apps from one company, each with its own quota |
| What consent rule applies? | Nothing optional is collected before the user agrees |

The loss question matters most. It decides how much disk, retry effort and monitoring the design needs.

**Scale:**

- **Daily events:** 50,000,000 users x 100 events = 5 billion per day.
- **Average rate:** 5,000,000,000 / 86,400 = about 58,000 per second.
- **Peak rate:** I plan for 200,000 per second, which is about 3.5 times the average.
- **Peak bandwidth:** 200,000 x 1 KB = 200 MB per second before compression.
- **Requests:** With 30 events per batch on average, the peak is about 6,700 requests per second.
- **Ingestion hosts:** At an assumed 500 requests per second per host, the peak needs 14 hosts. I run 7 in each of three zones, or 21, so losing one zone still leaves 14.
- **Log storage:** 5 TB per day x 3 days x 3 replicas = 45 TB before compression.
- **Log partitions:** 128 partitions give about 1,560 events and 1.6 MB per second each at peak. The count is set by consumer parallelism.
- **Lake storage:** 5 TB per day at an assumed 5 to 1 compression is 1 TB per day, or 365 TB per year.
- **Dedupe state:** 5 billion IDs for 24 hours at about 40 bytes each is 200 GB. Each of 128 tasks holds about 1.6 GB on local disk.
- **Live store:** 30 days x 5 billion rows x 100 bytes = 15 TB, or 30 TB with two replicas.
- **Phone storage:** 10 MB holds about 10,000 events, which is 100 days for an average user. The 7-day limit therefore applies first for most users.
- **Catch-up:** A one-hour stop at peak leaves 720 million events. A stream job sized for 400,000 per second clears them in one hour while the peak continues.

The request rate is modest because of batching. Dedupe state, storage and correctness are the harder parts.

**API:**

The app developer sees a small client interface:

```text
Analytics.setConsent(state, policyVersion)
Analytics.track(name, properties, priority = normal)   // returns at once
Analytics.flush()                                      // best effort
Analytics.reset()                                      // sign-out: drops the account link
```

The client library sends one main request:

```text
POST /v1/events:batch
Authorization: Bearer <short-lived app token>
Content-Type: application/x-protobuf
Content-Encoding: gzip

{ "batch_id": "uuid", "app_id": "shop_ios", "install_id": "random uuid",
  "sdk_version": "4.2.0", "app_version": "9.1", "os": "ios",
  "sent_at_device": "...", "sent_uptime_ms": 5400000, "boot_id": "uuid",
  "dropped": { "low": 12, "normal": 0, "critical": 0 },
  "events": [ { "event_id": "uuid", "seq": 4, "name": "purchase",
                "schema_version": 3, "event_at_device": "...",
                "event_uptime_ms": 3840000, "boot_id": "uuid",
                "session_id": "uuid", "consent_version": "2026-06",
                "properties": { } } ] }

202 { "accepted": 49,
      "rejected": [ { "event_id": "...", "reason": "UNKNOWN_EVENT" } ] }
```

The response code tells the client exactly what to do:

| Code | Meaning | Client action |
|---|---|---|
| 202 | Accepted events are safe in the log | Delete accepted and rejected events from the phone |
| 400 | The whole batch cannot be read | Set it aside, count it and do not retry |
| 401 | The token expired | Get a new token and retry once |
| 413 | The batch is too large | Split it in half and retry |
| 429 | The caller is over its quota | Wait for the `Retry-After` time plus jitter |
| 503 or timeout | The result is unknown or failed | Retry with the same event IDs |

A rejected event must never block the good events beside it. This is why the reply lists rejections one by one.

Three smaller endpoints complete the contract:

- `GET /v1/config` returns sampling rates, batch limits and a kill switch for each event name.
- `POST /v1/consent` records a consent change.
- `POST /v1/deletions` starts a deletion job. Only the company's privacy service may call it.

Limits are 100 events or 256 KB per batch after decompression, and 16 KB per event. The server stops decompressing at the limit, which blocks compression bombs.

**Data model:**

| Store | Contents | Key or partition | Retention |
|---|---|---|---|
| Phone queue (SQLite) | Unsent events with priority | sequence | 7 days or 10 MB |
| Raw log | Accepted events with received time | hash of install ID | 3 days |
| Lake, clean events | Validated, masked events | event date, app | 1 year |
| Lake, quarantine | Bad events with a reason, sensitive fields removed | received date, app | 14 days |
| Live store, events | Recent events for exploration | event hour, app | 30 days |
| Live store, minute counts | Counts and distinct-user sketches | minute, app, event, version, country | 30 days |
| Warehouse facts | Final events, sessions and purchases | event date | set by policy |
| Warehouse dimensions | App version, device model, country | natural key with valid-from date | long term |
| Identity map | Account token to install IDs | account token | until deletion |

- **Envelope and properties:** The common fields are typed columns. Each event name also has a registered schema for its own properties.
- **Three timestamps:** I keep the phone time, the received time and the corrected time. I never overwrite the phone time.
- **Two dates:** Tables are partitioned by corrected event date and also store the received date. Analysts use the first, and incremental jobs use the second.

**Architecture:**

```text
 iOS / Android SDK
 [track] -> [consent gate] -> [SQLite queue] -> [batch, gzip, retry]
                                                      |
                                                HTTPS |
                                                      v
                                       [load balancer / edge limits]
                                                      |
              [schema registry] ---------> [ingestion API, stateless]
                                                      | wait for replicas,
                                                      | then reply 202
                                                      v
                                  [replicated log: critical | normal]
                                                      |
                                                      v
   [suppression list] ------> [stream job: validate, consent, mask,
                               fix time, dedupe, enrich]
                                 |            |               |
                                 v            v               v
                           [quarantine]  [live OLAP]   [lake: clean events]
                                              |               |
                                              v               v
                                        [dashboards]   [daily batch job]
                                              ^               |
                                              |               v
                                              +-------- [warehouse, BI]
                                         corrected days

 [deletion service] -> suppression list, live OLAP, lake, warehouse
 [reconciliation]   <- sequence gaps and counts from every stage
```

1. The client writes the event to disk first, and a background task sends it later.
2. The API checks the token, the quota, the size and the envelope. It answers after the log's replicas hold the data.
3. The stream job does the deeper checks and writes to both the live store and the lake.
4. The daily job reads the lake, dedupes over the 7-day limit and rebuilds each day that changed. It then replaces those days in the live store.

**Deep dives:**

**1. Client library:**

- `track` puts the event in memory and returns, so it never blocks the screen. A background thread writes to SQLite within a fraction of a second.
- A sudden kill can lose events that are still in memory. Critical events therefore commit to disk at once.
- A batch leaves at 50 events, 64 KB or 30 seconds in the foreground. It also leaves when the app moves to the background, if the system allows the time.
- Failed batches wait with exponential backoff and full jitter, from 1 second up to 15 minutes. Jitter stops millions of phones from retrying together after an outage.
- When the queue is full, low-priority events go first and critical events go last. Each drop raises a counter that travels in the next batch.
- A crash handler can do very little safely. It writes a small fixed record, and the next launch turns it into a normal event. A crash that repeats at launch may never upload, so I compare with the crash reports that the platform provides.
- Large crash dumps go to object storage through a separate upload. The event holds only a reference.

**2. Delivery and deduplication:**

- A request can succeed while its reply is lost. The client cannot see the difference, so it must send again. This gives at-least-once delivery.
- The event ID is created before the first disk write, so every retry carries the same ID.
- The log is partitioned by install ID. All copies of one event reach the same stream task, and local state is enough to dedupe them.
- The live path remembers IDs for 24 hours. The daily job dedupes over the full 7 days, so rare older duplicates disappear from the final tables.
- The lake write commits together with the stream checkpoint. Live rows and counts are upserts by event ID or by window key, so a replay replaces values and does not add to them.
- The product promise is "each event ID is stored once in final tables". It is not exactly-once delivery from the phone.

**3. Clocks and order:**

- The basic correction is `corrected = received - (sent_at_device - event_at_device)`.
- Example: the phone says that the event happened at 10:00 and was sent at 10:30. The server received it at 09:42. The event is 30 minutes old, so the corrected time is 09:12.
- A user can change the clock between the two moments. If the boot ID is the same, I use the difference in uptime, which ignores clock changes. It must come from a counter that also runs while the phone sleeps.
- The correction ignores network delay, so it can be late by the upload time. It is also a guess when the phone rebooted and the clock changed. I store a quality flag with each time.
- Order within one install comes from the sequence number. I do not promise an order across installs.
- Live windows update every 30 seconds and accept late events for up to 24 hours. Dashboards mark recent windows as still changing. The watermark follows normal traffic, because it cannot wait for every offline phone.

**4. Ingestion, trust and limits:**

- An app key inside a mobile binary is public, because anyone can extract it. I use it to identify the app and not to prove trust.
- The client trades a platform attestation (App Attest on iOS, Play Integrity on Android) for a token that lasts one hour. Attestation can fail on real devices, so those events get a low-trust label and a tighter limit.
- Limits apply per install, per app and per network address. The address limit is loose, because one mobile carrier address can hide many real users.
- Critical and normal events use separate topics, so a flood of taps cannot delay crash reports. Test builds also have their own topics, so their events never reach production numbers.
- If the log is unavailable, the API returns 503. The phones act as the buffer, and no event is confirmed falsely.

**5. Schema changes and old versions:**

- Old app versions stay in use for years, so the server must accept every schema version it ever released.
- New fields must be optional, and a field never changes its type or meaning. A rename becomes a new field plus a mapping in the stream job.
- A build check compares each tracking call with the registry before release. The server check then catches whatever slips through.
- Unknown event names go to quarantine with sensitive fields removed. The owner can register the name and replay them.

**6. Live and warehouse paths:**

| Path | Reads from | Freshness | Use |
|---|---|---|---|
| Live | Minute counts and 30 days of events | Under 5 minutes | Launch checks, crash rate, traffic |
| Final | Lake and warehouse | Next day, then fixed after 7 days | Reporting, funnels, experiments |

- **Freshness budget:** Batching takes 30 seconds, upload 2, the log 1, the stream trigger 30, live store loading 10 and dashboard refresh 60. The sum is 133 seconds, which leaves room inside 300.
- **Distinct users:** Daily users cannot be found by adding hourly users. The live path merges HyperLogLog sketches, which give about 0.8 percent standard error at 16,384 registers. The warehouse counts exactly.
- **One definition:** Both paths use the same cleaning library and metric definitions. Otherwise they would disagree for reasons that nobody can explain.
- **Funnels:** They need per-user order over long periods, so they run on event tables and not on minute counts.

**7. Privacy:**

- **Collect less:** The registry labels each field as public, internal or sensitive. Free text such as a search query is off by default, because people type private things into it.
- **Consent:** The client checks consent before it saves an event and again before it sends one. Withdrawal clears the local queue. The stream job checks the server's own consent record as well.
- **Masking:** The client drops banned fields, and the stream job masks before any long-term write. The raw log holds unmasked data for only 3 days, and few people can read it.
- **Pseudonyms are still personal data:** Hashing an account ID does not make it anonymous. I use a keyed token and keep the map in a separate store.
- **Deletion:** The service finds the install IDs, adds them to a suppression list and then deletes from each store. The lake job rewrites the affected files and later expires old snapshots. The request closes only when every store reports success.
- **Late batches:** The suppression list stays active longer than the 7-day event limit. An old offline batch therefore cannot bring deleted data back.
- **Counts:** Aggregates have no user ID. Very small groups are hidden, because a count of one can still identify a person.

**Trade-offs:**

| Choice | Alternative | Reason and cost |
|---|---|---|
| At-least-once plus dedupe | Exactly-once across all steps | The phone link cannot give exactly-once. I pay for dedupe state. |
| Partition by install ID | Partition by event ID | Local order and sequence checks work. One noisy install can load one partition, so limits are needed. |
| Reply after the log write | Reply on receipt | A 202 then means safe. It adds a few milliseconds. |
| Mask before the lake | Keep raw events for a year | Less sensitive data is stored. A masking bug can be replayed for only 3 days. |
| Stream plus daily correction | Stream only | Late data and exact counts are simple. Two outputs must be compared. |
| 30-second batches | Send every event at once | Batches save battery, radio use and requests. Data is slightly older. |
| Own client library | A vendor product | Privacy control and cost at scale are better. The team must maintain two platforms. |

For a small company I would buy a product or use managed parts. This design pays off at billions of events per day.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One zone fails | A third of the capacity is gone | The other two zones still cover the peak |
| Log is down | No new confirmations | Return 503, and phones keep events and back off |
| Stream job stops | Dashboards become stale | Restart from the checkpoint and catch up from 3 days of log |
| Bad release loops on an event | One app floods the system | Apply the app quota, then use the remote kill switch |
| Bad schema is released | Quarantine grows | Alert the owner, fix the mapping and replay |
| Cleaning bug is found in 3 days | Wrong values are stored | Replay the log into new tables, compare and switch |
| Phones all reconnect together | Retry storm | Use jitter, `Retry-After` and edge limits |

- **Loss:** For each install I compare the received sequence numbers with the expected range, after waiting 7 days. Declared drops are counted separately. In the bank example, install i1 has 3 of 4, or 75 percent.
- **Blind spot:** This check cannot see an install that never comes back, or the last events before an uninstall. I add test phones that send known events, and I compare purchases with the order system.
- **Stage counts:** Accepted events must equal the sum of clean, quarantined, duplicate, suppressed and expired events. I check this per app and per hour.
- **Latency:** I track p50, p95 and p99 from corrected event time to visible time. I also track received time to visible time, which leaves out offline phones.
- **Quality:** I watch the null rate, the unknown-event rate, the duplicate rate, the share of large clock errors and volume by app version.
- **Alerts:** Page a person for confirmed-event loss, log write errors and stale live data. Open a ticket for schema drift and slow growth of quarantine.

**Follow-ups:**

1. **Success was returned but the event is missing:** Search by event ID in the raw log, quarantine, the duplicate counter, the suppression counter and the lake. The stage counts show which step lost it. After 3 days the log is gone, so quarantine reasons and stage counts are the main evidence.
2. **The phone returns after ten days:** The client drops events older than 7 days and reports how many. The server applies the same limit to old clients. I can raise the limit for purchases, because they are few.
3. **One release sends an event in a loop:** The install and app limits hold the damage. The remote config then switches off that event for that version. The client also has a local limit, because the flood would drain the battery.
4. **An old batch arrives after deletion:** The stream job finds the install ID on the suppression list and drops the event. The user's other phones may still hold the old install ID. The next config reply tells them to clear the queue and create a new ID. Without this step, the server would silently drop their events forever.
5. **Live and warehouse users disagree:** The warehouse is right once the day is closed. The usual causes are late phones, sketch error and different time zones. I alert when the gap is larger than its normal range.
6. **A team renames a field:** The registry check blocks the release. The team adds the new field, both fields run together, and old dashboards read a view that merges them.
7. **Prove that loss is under 0.1 percent:** Use sequence gaps, test phones and the order system together. Report the claim only for installs that returned within 7 days, and state that limit.
8. **First version with three people:** Keep the disk queue, event IDs, consent, the batch endpoint, a managed log and the lake. Build hourly batch tables first. Add the live store, attestation and automatic replay later. Consent and deletion are not optional.

**What a strong answer shows at each level:**

The report gives no level, so these descriptions are my own guide.

- **Mid-level:** The candidate draws the full path and explains batches, retries, event IDs and a durable log. The arithmetic is correct with some help.
- **Senior:** The candidate states when a 202 is sent, where dedupe state lives and how clocks are fixed. Late data, response codes and consent come up without a prompt. Loss is measured and not assumed.
- **Staff:** The candidate finds the hard questions first, such as the allowed loss and the promise made to analysts. The answer covers old app versions, ownership of schemas, deletion across every store, cost and a staged plan.
- **Manager of data engineers:** The report was for a management position. A strong answer adds who owns the event registry, how teams agree on metric definitions, what the on-call person handles and which part to buy.
