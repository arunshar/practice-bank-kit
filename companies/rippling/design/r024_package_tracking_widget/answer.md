# r024 answer: Package tracking widget for an email inbox

**Core idea:** Mail delivery and widget reads never wait for parsing or for a carrier. Background workers keep one small precomputed document per user, and the widget reads only that document.

**Time plan for 60 minutes:** Spend 6 minutes on requirements, 5 on scale, 7 on API and data model, 12 on the architecture, 20 on deep dives, and 10 on failures and follow-ups. All scale figures below are assumptions, because the prompt gives none.

**Clarify:**

I would ask these questions, and I would continue with the stated default if the interviewer has no preference.

- **Is stale data acceptable?** Yes, if the widget shows when it was last updated.
- **What counts as active?** A shipment is active until 24 hours after delivery, and it expires after 30 days without a carrier event.
- **Do we own the mail store?** Yes. It is an existing system, and we can read its change log.
- **Do carriers push updates?** Some do. I assume 70% of shipments have webhooks and 30% need polling.
- **Is a wrong row worse than a missing row?** Yes. A false parcel damages trust, so precision comes before recall.
- **Is this a backend or a frontend interview?** I cover both, and I ask where the interviewer wants depth.

The functional scope is extraction, carrier identification, the active list, live updates, dismissal and archiving. Returns, attachments, OCR and delivery notifications are out of scope.

| Target | Value |
|---|---|
| Added wait on mail delivery | none, because the work starts from the change log |
| Widget API latency | p99 under 50 ms on the server |
| Email to widget | p95 under 30 seconds |
| Webhook to widget | p95 under 10 seconds |
| Precision of displayed shipments | at least 99% |
| Widget availability | 99.9%, and an outage must never block the inbox |

**Scale:**

**Mail:**

- 200M mailboxes x 40 messages = 8B messages per day. That is 8B / 86,400 = about 93,000 per second on average, and about 278,000 per second at a 3x peak.
- An event of 300 bytes gives about 83 MB per second at peak. The event carries IDs and never the body.
- A prefilter that costs 0.2 ms per message needs about 56 cores at peak.
- I assume that 3% of mail passes the prefilter. That is 240M messages per day, or about 8,300 per second at peak. Full parsing at 20 ms each needs about 167 cores at peak.

**Shipments:**

- 20M new shipments per day x 6 days (5 in transit and 1 day of grace) = 120M active shipments. At 1 KB each, that is 120 GB before replication.
- 90 days of history is 20M x 90 = 1.8B rows, or about 1.8 TB before replication.
- 8 scans per shipment gives 160M carrier events per day. That is about 1,850 per second on average and about 9,300 per second at a 5x peak.

**Carrier calls:**

| Work | Arithmetic | Calls per day |
|---|---|---|
| Polling shipments without webhooks | 20M x 30% x 5 days = 30M shipments, 6.2 polls each | 186M |
| Daily safety poll for webhook shipments | 20M x 70% x 5 days = 70M shipments, 1 poll each | 70M |
| Total | about 2,960 per second on average | 256M |

Polling all 100M undelivered shipments every 15 minutes would need 100M x 96 / 86,400 = about 111,000 calls per second. The adaptive plan is about 37 times cheaper. Registration of new shipments adds about 230 calls per second. Checks of uncertain candidates and refreshes on view add more, so both have their own caps inside the carrier budget.

**Reads:**

- 100M daily users x 10 inbox opens = 1B reads per day. That is about 11,600 per second on average and about 35,000 per second at a 3x peak.
- A response of 1.5 KB gives about 52 MB per second at peak.
- About 60M users have an active shipment at two each. Caching all their documents at 2 KB takes about 120 GB, so the hot set fits easily in a cache cluster.

**Conclusion:** The data is small. The scarce resource is the carrier call budget, and the hard parts are extraction quality and event order.

**API:**

```text
GET /v1/widget/shipments?limit=5
    If-None-Match: "v182-7"
    -> 304, or 200 with ETag "v183-7"       version and count of visible items
    { "version": 183,
      "items": [ { "shipment_id": "s_91",
                   "carrier": {"id": "A", "name": "Carrier A"},
                   "status": "OUT_FOR_DELIVERY",
                   "eta": {"from": "...", "to": "..."},
                   "last_update_at": "...",      time of the newest carrier event
                   "last_checked_at": "...",     last time that we heard from the carrier
                   "is_stale": false,
                   "merchant": "shop.example",
                   "message_ids": ["M2", "M3"],
                   "tracking_url": "built by us from a carrier template" } ],
      "more_count": 2 }

GET  /v1/shipments?state=archived&cursor=...     history page
POST /v1/shipments/{id}/dismiss                  {"reason": "not_a_package" | "hide"}
POST /v1/shipments/{id}/restore                  undo a dismissal
POST /v1/carriers/{carrier}/events               signed webhook, returns 200 once queued
```

The user comes from the session, so the path never holds a user ID. The client shows `last_checked_at` as well, because an old carrier event can still be the newest truth.

Internal topics:

```text
mail.changed         key user_id     {user_id, message_id, change_type, folder, content_ref}
shipment.candidate   key user_id     {user_id, message_id, number_token, carriers[], score}
carrier.event        key package_id  {package_id, event_id, event_time, status, eta, source}
user.view.dirty      key user_id     {user_id, reason}
```

**Data model:**

The main decision is to split the parcel from the user's interest in it. A parcel has one true state, even when three people receive mail about it.

```text
Package                                   partition: package_id
  package_id            hash(carrier_id, number_token, epoch)
  carrier_id, number_encrypted, number_token, epoch
  status, status_key, eta, eta_key        keys order the events, see deep dive 3
  last_checked_at, delivered_at
  lifecycle             PENDING | ACTIVE | DELIVERED | RETURNED | CANCELED
                        | EXPIRED | INVALID

PackageAlias                              partition: number_token
  PRIMARY KEY (number_token, carrier_id)  -> current package_id
                                          also maps a last-mile number to its first package

PackageEvent                              partition: package_id, kept for 90 days
  PRIMARY KEY (package_id, event_id)      this removes duplicate carrier events

UserShipment                              partition: user_id
  PRIMARY KEY (user_id, package_id)       this removes duplicate emails
  shipment_id, order_key, merchant, first_seen_at, archived_at, dismissed_at

ShipmentMessage                           partition: user_id
  PRIMARY KEY (user_id, package_id, message_id)
  score, extractor_version
  INDEX (user_id, message_id)             used when a message is deleted

PackageWatcher                            partition: package_id
  PRIMARY KEY (package_id, user_id)       used to find users after a carrier event

UserActiveView                            partition: user_id, one document per user
  version, items[up to 20], each with sort_key and visible_until

CarrierSchedule                           partition: shard_id
  PRIMARY KEY (shard_id, next_poll_at, package_id)
  webhook_id, lease_until, attempts

Suppression                               partition: user_id
  PRIMARY KEY (user_id, number_token)     a dismissed number stays hidden until a restore
```

- **Number token:** This is a keyed hash of the normalized number. It allows equality lookup, while the real number stays encrypted.
- **Epoch:** Carriers can reuse numbers. A sighting joins the current package when that package is still open or recent. It starts a new epoch when the old package closed more than 60 days ago, and `PackageAlias` then points to the new package.
- **Store choice:** Every query uses a known key, so a partitioned key-value store fits. Sharded PostgreSQL also works at this size. The view needs a conditional write on `version`.

**Architecture:**

```text
 WRITE PATH
 sender -> mail delivery -> mail store -> inbox     (unchanged, nothing new to wait for)
                               |
                               | change log
                               v
                        [mail.changed] -> prefilter -> extractor -> resolver
                                          (cheap)      (parse,      (carrier, validate,
                                                        score)       register webhook)
                                                                       |
 FRESHNESS                                                             v
 carrier webhooks -> webhook gateway --+                        shipment service
                     (verify, queue)   |                        Package, UserShipment
                                       v                               ^   |
 scheduler -> poll workers -----> [carrier.event] -> event applier ----+   |
   ^          (rate limit                                                  |
   |           per carrier)                                                v
   +---- next_poll_at <---------------------------------------- [user.view.dirty]
                                                                           |
                                                                           v
 READ PATH                                                          view builder
 client -> widget API -> cache -> UserActiveView <-------------------------+
   ^                                                                       |
   +------------- "version 183 is ready" on the mail sync channel <--------+
```

**Write path, step by step:**

1. The mail store commits the message, and the inbox shows it. The change log then emits `mail.changed`. No service writes to two systems, so a crash cannot lose the event.
2. The prefilter drops most mail. It looks at the sender domain, the subject words, the presence of structured markup and a fast number pattern.
3. The extractor fetches the sanitized body and produces scored candidates.
4. The resolver picks the carrier, checks suppressions, and confirms the number with the carrier. Webhook registration can double as that confirmation.
5. The shipment service upserts `Package`, `UserShipment`, `ShipmentMessage` and `PackageWatcher`. It then marks the user's view dirty.
6. The view builder writes the new document, updates the cache, and sends a small version notice to open clients.

**Read path:** The API reads one document by `user_id` from the cache, or from the view store after a miss. It drops items whose `visible_until` has passed, returns the top five, and answers. The ETag combines the version with the number of items that are still visible. An expired row therefore changes the ETag, and the client does not get a 304. It never scans mail and never calls a carrier. A user with no shipments gets a cached empty document, because that is the common case.

**Deep dives:**

**1. Extraction and carrier identification (the ML part):**

- **Framing:** This is a scoring task on candidates. The input is one number-like string with its context, and the output is the probability that it is a real tracking number of carrier C.
- **Candidate generation:** Structured shipping markup comes first, because it names the carrier and the number directly. Carrier links in the message come second. Carrier number patterns come last and give high recall with many false matches.
- **Baseline:** The baseline accepts a pattern match when a check digit passes and a shipping word is nearby. I would launch with this rule, because it is cheap and easy to explain.
- **Features:** The model uses the pattern, the check digit result, nearby words, the sender domain, DKIM alignment, the link domain, and the sender's past validation rate.
- **Model:** Gradient-boosted trees over these features are enough at first. A small text model can later help with languages and layouts that the word lists miss.
- **Labels:** The carrier's answer is the main label. User dismissals give negative labels. Consented mail and generated templates fill the gaps. Staff never read private mail to label it.
- **Offline metrics:** I report precision and recall by carrier, language and sender size. I split data by sender and by time, so a template seen in training cannot inflate the score.
- **Online metrics:** I track the validation rate, the dismissal rate with the reason "not a package", and the share of active users who see a shipment.
- **Serving:** The trees run inside the extractor on a CPU. Thresholds set the action, as the table shows.

| Score | Action |
|---|---|
| 0.9 or more, one likely carrier, authenticated sender with a good validation history | Show the row as "Waiting for carrier" while validation runs |
| Any other score of 0.4 or more | Keep it hidden and validate it against the likely carriers in order |
| Below 0.4 | Drop it |

- **Feedback loop:** Only validated candidates get labels, so the model could stop seeing its own misses. I send a random 1% of the dropped candidates to validation to measure recall and correct for this bias.
- **Safety:** Mail content is untrusted input. The parser runs in a sandbox with size and time limits, and it never fetches links from the message.
- **Unknown is not invalid:** A carrier often does not know a new label for some hours. The resolver retries for 7 days before it marks the number INVALID.

**2. Duplicates and several emails per order:**

- The same message may arrive in the pipeline twice. The keys of `UserShipment` and `ShipmentMessage` make the second write a no-op.
- "Shipped", "on its way" and "arriving today" emails share one number. They become three message links on one shipment.
- One order may ship in three boxes. These are three shipments that share an `order_key` made from the merchant domain and the order number. The client may group them, but each keeps its own status.
- One parcel may change carrier for the last mile. A `PackageAlias` row maps the second number to the first package, so the user sees one row.

**3. Out-of-order and repeated carrier events:**

Every event gets a sort key of `(event_time, status_rank, event_id)`. The package keeps the largest key that it has seen. Taking a maximum gives the same result in any arrival order, and repeats change nothing.

```python
RANK = {"LABEL_CREATED": 0, "IN_TRANSIT": 1, "DELAYED": 1,
        "OUT_FOR_DELIVERY": 2, "DELIVERED": 3, "RETURNED": 3, "CANCELED": 3}

def apply_event(row, ev):
    key = (ev["time"], RANK[ev["status"]], ev["id"])
    if row.get("key") is None or key > row["key"]:
        row["key"], row["status"] = key, ev["status"]
    if ev.get("eta") and (row.get("eta_key") is None or key > row["eta_key"]):
        row["eta_key"], row["eta"] = key, ev["eta"]
    return row
```

The status and the ETA have separate keys, because an older event may carry the only ETA. In the store, the applier reads the row, runs this function, and writes the result only if the row has not changed since the read. A single test on `key` would lose that ETA. The adapter maps each carrier's own codes to this short list and raises an alert for an unknown code.

- **Why time comes before rank:** A parcel can truly go backward. A failed delivery returns it to the depot, and a carrier sometimes corrects a false delivery scan. A rule that status only moves forward would hide both cases.
- **Clock problem:** Some carriers send local times without a zone. The adapter converts them with the facility location. When a carrier supplies a sequence number, the adapter uses that for order.
- **Emails as hints:** An email that says "delivered" has lower trust than the carrier. It triggers an immediate refresh. The row shows "Seller reports delivered" only if the carrier cannot answer.

**4. Freshness within a call budget:**

Webhooks come first. The rest use a schedule that follows the shipment's state.

| State | Poll interval | Share of polled shipments | Polls per day |
|---|---|---|---|
| Out for delivery | 30 minutes during a 10-hour delivery day | 10% | 20 |
| In transit | 4 hours | 60% | 6 |
| Label created or long delay | 12 hours | 30% | 2 |
| Delivered, returned, canceled, expired or invalid | never | not counted | 0 |

The average is 0.1 x 20 + 0.6 x 6 + 0.3 x 2 = 6.2 polls per day.

- **Scheduler:** Workers claim due rows from each shard with a lease, so a dead worker's rows return to the queue. Random jitter spreads the load.
- **Rate limits:** Each carrier has its own token bucket and queue. A slow carrier cannot delay the others. When tokens run short, parcels that are out for delivery and users who opened the widget recently go first.
- **Refresh on view:** When a user opens the widget and a row is older than its interval, the API queues a refresh and returns the stored row at once. One refresh per package per 10 minutes is the limit.
- **Safety poll:** Webhook shipments get one poll per day, which finds lost webhooks.

**5. Building the view without races:**

Carrier events are partitioned by `package_id`, because the order of one parcel's events matters there. Views are partitioned by `user_id`. Two parcels of one user can change at the same moment, so the `user.view.dirty` topic sends both changes to one partition.

The builder reads the user's active shipments and packages, writes the full document, and requires that `version` has not changed. It retries when another writer was faster. A full rebuild repairs earlier errors, and a user has only a few rows. Several dirty marks within one second collapse into one rebuild.

A cache write also carries the version, so an old document never replaces a newer one. A TTL of 10 minutes limits the damage of a lost update.

**Dismissal** needs its own path. The API writes the suppression and edits the view document in the same request, so the row disappears at once for that user.

**6. Delivery, archive and expiry:**

- A delivered row stays visible until `delivered_at` plus 24 hours. The read filters on `visible_until`, so the row leaves on time even when a background job is late.
- A sweeper later sets `archived_at` and removes the row from the document. History stays for 90 days.
- A package with no carrier event for 30 days becomes EXPIRED, and its polling stops.
- A canceled label or a parcel returned to the seller is also final. Polling stops, the row shows the outcome for 24 hours, and then it leaves the widget like a delivered row.
- A corrected delivery scan makes the shipment active again, because the newest event decides the state.

**7. The frontend component:**

```text
<PackageWidget>                 fetch, cache, subscribe to version notices
  <WidgetHeader>                count, collapse control
  <ShipmentList>                up to 5 rows, "2 more" link
    <ShipmentRow>               carrier, status, ETA, updated time, menu
  <WidgetEmpty> | <WidgetError> | <WidgetSkeleton>
```

- **Loading:** The message list renders first. The widget loads in a separate request and first shows the last document saved on the device. Its height is reserved from that document, so the mail list does not jump.
- **Update:** A version notice makes the client refetch with its ETag. The client ignores any response whose version is lower than the one on screen. Without the live channel, it refetches when the tab gains focus.
- **States:** No shipments means no widget at all. An error keeps the old rows with their age. A stale row says "Last checked 5 hours ago".
- **Dismiss:** The row disappears at once and offers an undo. A failed request puts the row back with a message.
- **Isolation:** An error boundary contains widget crashes, and the code loads after the inbox is interactive.
- **Accessibility:** The list uses list semantics, status never depends on color alone, the menu works from the keyboard, and a polite live region announces status changes.
- **Time:** The server sends UTC, and the client formats it. An ETA with a date only is never shown with a clock time.

**8. Privacy and security:**

- Tracking numbers are encrypted at rest and masked in logs. Events hold a reference to the content and never the content.
- Carriers and aggregators receive only the tracking number. They never receive the user's identity or email address.
- Parcel scams are common. The widget builds its links from our carrier templates and never copies a link from the email.
- Webhooks need a valid signature and a recent timestamp, and the gateway rejects repeats.

**Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Extraction time | After delivery, asynchronous | During delivery | Mail must not wait. The cost is a widget delay of some seconds. |
| Read model | One stored document per user | Join at read time | The read is one lookup. The cost is extra writes and a rebuild job. |
| Package identity | Shared package plus user link | One row per user and number | Each parcel is polled once. The cost is a fan-out step. |
| Freshness | Webhooks plus adaptive polling | Fixed polling for all | It uses about 1/37 of the calls. The cost is a scheduler. |
| Carrier access | Aggregator first, direct links for the largest carriers later | Direct links for all | It launches faster. The cost is a fee and one large dependency. |
| Uncertain numbers | Hide until validated, and show only high scores early | Show every match at once | Trust matters more. The cost is a later first appearance for some rows. |
| Event order | Event time, then rank | Status moves only forward | It allows real reversals. The cost is a dependence on carrier clocks. |

A design with one row per user and number is simpler, and I would accept it for a first version. I would still hide package identity behind the shipment service, so the split can come later.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Carrier API down | Its rows grow old | Open a circuit breaker, keep old rows with their age, drain the backlog slowly by priority |
| Webhook lost | One row is late | The daily safety poll repairs it, and a rise in repairs raises an alert |
| Extractor crash on one message | One missing shipment | Retry with exponential backoff, then use a dead-letter queue and replay after a fix |
| Bad extractor release | Many false rows | Release to 1% first, compare precision, and remove rows by `extractor_version` |
| Queue backlog | Slow first appearance | Scale on lag, and keep live mail separate from backfill |
| Cache loss | More view store reads | The store is sized for the full peak, with request coalescing and jittered TTLs |
| Widget API down | No widget | The inbox loads normally, and the client shows its saved rows |
| View differs from source | Wrong row | A nightly job rebuilds a sample, counts differences and repairs them |

I would put these measures on the main dashboard:

- **User view:** widget p50 and p99 latency, error rate, and the time from email to row and from carrier event to row.
- **Freshness:** the share of active shipments older than their target interval, split by carrier and state.
- **Quality:** validation rate, dismissal rate, sampled recall, and the share of unresolved carriers.
- **Pipeline:** queue lag, retry rate, dead-letter count, duplicate rate and the rate of out-of-order events.
- **Carrier:** call count against the limit, error rate, latency and webhook silence.

The paging alerts are the widget error budget, the email-to-row delay, and a carrier that has gone silent. One trace ID follows a message from the change log to the view.

**Follow-ups:**

1. **A carrier is down for three hours:** The widget keeps the last known rows and their check time. The circuit breaker stops useless calls. After recovery, the scheduler starts with parcels that are out for delivery and adds jitter, so we do not overload the carrier.
2. **A webhook is lost:** The daily poll finds events that we never received by push. Their count per carrier measures webhook loss, and a high count shortens the safety interval for that carrier.
3. **Two users have the same number:** They share one `Package` row and one poll. `PackageWatcher` lists both users, and each user's dismissal and history stay private.
4. **A carrier reuses a number:** The epoch separates the two parcels. Without it, a new parcel would open as "Delivered" with an old date.
5. **A scam email has a fake link:** An early row needs a sender that passes DKIM and has a good validation history. DKIM alone is not enough, because a scammer can sign mail for a domain they own. Every other number must pass validation first, so a fake number from an unknown sender never appears. If the number is real, the link still comes from our template. Mail in spam is not parsed.
6. **The user deletes the email:** The change log reports the deletion, and we remove that message link. When the last link goes, the shipment leaves the widget. This follows the user's intent and keeps no data from deleted mail.
7. **Launch for existing users:** I backfill 14 days of mail per user when the user first opens the inbox after launch. It uses sender and subject search in place of a full scan, and it runs in a low-priority queue.
8. **Measuring quality with privacy:** Carrier answers and dismissals give aggregate precision. The random 1% sample estimates recall. Consented accounts support detailed error analysis.
9. **A burst of a million scans:** The webhook gateway only verifies and queues, so it accepts the burst. Dirty marks for one user collapse into one rebuild. Depot scans that change only the timestamp can wait longer than a change to "Delivered".

**What a strong answer shows at each level:**

- **Mid-level:** The candidate separates mail delivery from parsing with a queue, defines a unique key for a shipment, and serves the widget from a stored table. Duplicates and a delivered state are handled.
- **Senior:** The candidate adds a precomputed view with safe concurrent updates, webhooks with adaptive polling, a clear rule for out-of-order events, and arithmetic that shows why uniform polling fails. Failure handling comes up without a prompt.
- **Staff:** The candidate finds that carrier calls are the scarce resource and builds the plan around that fact. The answer covers shared package identity, number reuse, selection bias in the labels, privacy, a release plan and a simpler first version. The candidate states what the design gives up and leads the conversation.

A common weak answer calls the carrier during the widget read, or parses mail before delivery. Both break the one constraint that the prompt stresses.
