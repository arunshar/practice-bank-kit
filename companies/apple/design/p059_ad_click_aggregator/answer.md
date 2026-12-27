# p059 answer: Ad click aggregation across web, mobile and TV

**Main idea:** Write every click to a durable raw log before doing anything else. A stream job dedupes and counts for dashboards within seconds. A batch job recounts from the raw log, and only its closed result goes to billing. All numbers below are my assumptions, because the prompt gives none.

**Time plan for 45 minutes:** Spend 5 minutes on questions, 4 on scale, 4 on the API and data model, 10 on the diagram, 17 on deep dives and 5 on failures.

**Clarify:**

I would ask these questions first, and I would state the default if the interviewer leaves the choice to me.

| Question | Default |
|---|---|
| Does billing read these counts? | Yes, but only from closed days |
| What makes a click billable? | One valid click per server-issued impression |
| How fresh must the dashboard be? | 30 seconds at p95 |
| How late can a TV or an offline phone report? | Up to 24 hours on the live path and 72 hours before the billing close |
| Which dimensions do queries use? | Campaign, creative, source and time |
| If a phone scans a TV ad, what is the source? | TV, with the phone stored as click device |
| Is fraud detection in scope? | Only simple rules, plus an input for later decisions |

The important step is to split one word, "count", into two products. The **live count** is fast and can change. The **billing count** is slow, closed and reproducible.

**Scale:**

- **Average rate:** 2,000,000,000 / 86,400 = about 23,000 clicks per second.
- **Peak rate:** 23,148 x 5 = about 116,000 per second. I size the stream job for 150,000 per second.
- **Bandwidth:** 116,000 x 500 bytes = about 58 MB per second at peak.
- **Raw storage:** 2 billion x 500 bytes = 1 TB per day. With 4 to 1 compression this is 250 GB per day, or about 99 TB for 395 days.
- **Log storage:** 1 TB x 7 days x 3 replicas = 21 TB before compression.
- **Log partitions:** 128 partitions give about 900 events per second each at peak. Bandwidth alone would need far fewer. I choose 128 for consumer parallelism and fast replay.
- **Dedupe state:** 25 hours x 3,600 x 23,148 = about 2.1 billion keys. At 64 bytes each this is 133 GB, or about 2.1 GB on each of 64 tasks. It fits in an embedded on-disk store such as RocksDB.
- **Minute counts:** I assume 200,000 active (campaign, creative, source) groups per minute. This gives 288 million rows per day, about 29 GB at 100 bytes, and 864 GB for 30 days.
- **Hour counts:** 1 million active groups per hour gives 24 million rows and 2.4 GB per day, or about 950 GB for 395 days.
- **Collectors:** At 5,000 requests per second per host, the peak needs 24 hosts. Surviving the loss of one of three zones needs 36.
- **Queries:** 10,000 open dashboards that refresh every 30 seconds make about 333 queries per second.
- **Cost of an error:** An error of 0.1 percent is 2 million clicks per day. At an assumed 0.50 dollars per click, that is 1 million dollars per day.

Two results drive the design. Dedupe state is large but fits in the stream job, so no remote lookup is needed per click. The aggregates are far smaller than the raw data, so dashboards must read aggregates.

**API:**

```text
GET /v1/c/{impression_token}?clicked_at=...&sent_at=...
  Web click. The collector records it and returns a 302 redirect to the landing page.
  A script on the page fills in both times. Without them, the receive time is the click time.

POST /v1/clicks
  Mobile and TV apps. The body is a batch of up to 100 clicks.
  { "sent_at": "...", "clicks": [
      { "event_id": "uuid", "impression_token": "signed",
        "clicked_at": "...", "click_device": "mobile" } ] }
  202 { "results": [ { "event_id": "uuid", "status": "accepted" } ] }
  "accepted" means that the durable log has acknowledged the click.
  A client keeps an event and retries with the same event_id until it is accepted or rejected.

GET /v1/metrics/clicks?campaign_id=c7&from=...&to=...&grain=minute
                      &group_by=creative_id,source
  200 { "rows": [ { "window_start": "...", "creative_id": "cr1", "source": "web", "clicks": 2 } ],
        "status": "live", "complete_through": "2026-04-18T10:01:00Z" }

GET /v1/billing/clicks?campaign_id=c7&day=2026-04-15
  200 { "clicks": 41200, "status": "closed", "snapshot_id": "...", "rule_version": 12,
        "adjustments": [ { "delta": -35, "reason": "invalid_traffic" } ] }
  409 while the day is still open.
```

For app batches, the collector returns 429 with a retry delay when it is overloaded, and 503 when it cannot store the clicks. A web click is still redirected in both cases, because an error page would block the person from the landing page. The failure table covers how that click is kept. The signed token holds the impression id, campaign, creative, source, home region and issue time. A client therefore cannot charge a click to another campaign. The metrics service also checks that the caller owns the campaign.

**Data model:**

| Store | Key | Main fields |
|---|---|---|
| `raw_clicks` (append-only log, then object storage by receive hour) | log partition and offset | event_id, impression_id, campaign_id, creative_id, source, click_device, clicked_at, sent_at, received_at, collector_id, collector_seq, schema_version |
| `clean_clicks` (table with snapshots, by event day) | impression_id | event_time, campaign_id, creative_id, source, validity, rule_version, first raw offset |
| `clicks_minute`, `clicks_hour` (OLAP store) | campaign_id, window_start, creative_id, source | clicks, job_epoch, revision |
| `clicks_day_closed` | day, campaign_id, creative_id, source | clicks, snapshot_id, rule_version |
| `billing_adjustments` (append-only) | adjustment_id | original day, group, delta, reason, created_at |

- **Dedupe key:** I use the server-issued `impression_id`. It is the same for a network retry, for a redirect plus a beacon, and for a repeat tap.
- **Why not the client key alone:** The tuple `(event_id, source, campaign_id)` catches retries of one client event. It misses the case where the redirect and the app each create their own event id. I keep it as the fallback for a partner feed that has no token, and I label those clicks.
- **OLAP sort order:** Rows sort by campaign and then time, because almost every query names a campaign.

**Architecture:**

```text
  web redirect    mobile SDK    TV app
        \             |            /
         v            v           v
   +--------------------------------------+
   | 1. Edge collectors                   |  check token, add receive time
   +--------------------------------------+
                    | acknowledge after the log write
                    v
   +--------------------------------------+
   | 2. Durable log, keyed by impression  |  7 days, 3 replicas
   +--------------------------------------+
        |                            |
        v                            v
  +----------------------+    +----------------------------+
  | 3. Stream job        |    | Raw archive, immutable     |
  |  validate            |    | object storage, 13 months  |
  |  dedupe              |    +----------------------------+
  |  partial counts      |                 |
  |  final counts        |                 v
  +----------------------+    +----------------------------+
        | upsert totals       | 5. Batch reconciliation    |
        v                     |  full dedupe, fraud input  |
  +----------------------+    |  recount, compare, close   |
  | 4. Aggregate store   |<---+----------------------------+
  |  live + corrected    |                 |
  +----------------------+                 v
        |                     closed days and adjustments
        v                                  |
  Metrics API, dashboards                  v
                                   Billing and audit
```

1. The collector checks the token signature, stamps the receive time and writes to the log. It answers only after the replicas acknowledge.
2. The log is keyed by `impression_id`. This spreads a hot campaign evenly and sends all copies of a click to the same partition.
3. The stream job removes duplicates, counts by event minute and writes totals every 10 seconds.
4. The aggregate store serves dashboards. Closed and corrected days replace the live rows for that day in one atomic partition swap.
5. The batch job reads the raw archive every hour, merges into `clean_clicks` by impression and closes each day after 72 hours.

The live latency budget is about 1 second to the log, 5 seconds for a partial count, 10 seconds for the final write and 2 seconds for the store. The total is about 18 seconds, which leaves room under the 30 second goal.

**Deep dives:**

**1. Counting each click once:** No single component makes the whole path exactly-once. I get the effect of it in three steps.

- **Delivery:** Clients and collectors retry, so delivery is at least once. Duplicates are expected.
- **State:** The stream job keeps seen impression ids in keyed state. One checkpoint covers the log offsets, the dedupe state and the open counts, so a restart restores all three together.
- **Sink:** The job writes the full total of a window, never "+1". A repeated write sets the same value again.

Each row carries `(job_epoch, revision)`, and the higher pair wins. The epoch rises on every restart, so a slow old job cannot overwrite a new one. After a restore, a recent window can briefly show a lower total until the replay catches up.

**2. The dedupe horizon:** The live path takes a click only if its event time is at most 24 hours behind the watermark. It keeps each key until the watermark is 25 hours past the first receive time. A copy that arrives after that is also too old to be accepted, so it goes to the late output. The extra hour covers small differences in the corrected time of two copies. The batch job then dedupes over the full 7 day life of the token, and the earliest received valid copy wins. This makes the result the same on every rerun.

One case still differs between the paths. A person can tap the same ad again more than 25 hours later. That tap has a new event time, so it is not late, and the live path no longer holds the key. The live path counts it, and the batch job removes it. Keeping keys for 7 days would close the gap at about 7 times the state.

**3. Event time and device clocks:** Processing time would be simpler, but it would place an offline TV click in the wrong hour or day. I use event time, and I correct it because device clocks can be wrong.

```text
event_time = received_at - (sent_at - clicked_at)
```

The device clock appears twice in the difference, so a constant clock error cancels. I clamp the result between the token issue time and the receive time. The clamp also stops one bad clock from pushing the watermark into the future.

**4. The story of one late click:** A phone user clicks at 10:00:40 and loses the network. The click arrives at 10:04:10.

- The watermark runs 2 minutes behind the newest event time, so it has passed 10:01. The dashboard already marks minute 10:00 as complete.
- The state for that minute is still open for 24 hours. The job writes a new row with 1 for (cr1, mobile). The c7 total for that minute goes from 2 to 3.
- If the click arrives 30 hours late, the live job sends it to the late output. It must not open a new window, because a new total that starts at 1 would replace the correct total of its row.
- The hourly batch still counts that click, because the billing day is open for 72 hours. The corrected day then replaces the live rows.
- If the click arrives after 5 days, the day is closed. The batch adds a +1 adjustment line, and the closed number stays as it was.

So the watermark decides when a number is labeled complete. It never decides whether a click is paid for.

**5. Hot campaigns:** At 10 percent of peak, one campaign gets about 11,600 clicks per second. If the job sent all of them to one counting task, that task would fall behind. I use two stages.

- The 64 dedupe tasks are keyed by impression id, so the hot campaign is already spread over all of them. Each task keeps a small partial count per group and minute.
- Every 5 seconds each task sends its partial counts to the final task for that group. One group and minute gets at most 64 messages per 5 seconds, or about 13 per second.

The hash of the impression id plays the part of a salt, so no separate salt is needed. Partial counts can be added safely only because dedupe comes first.

**6. Prebuilt counts or raw replay:** Minute and hour rows answer every required query as a sum. I do not build a full cube over every dimension, because the number of groups would grow quickly. A new question, such as clicks by device model, runs as a batch query on `clean_clicks`. If people ask it often, I add a rollup and backfill it from the raw archive.

**7. Drift between live and batch:** I compare the two for each hour and source once the hour is 24 hours old, using the same receive-time cutoff on both sides.

```text
drift = |live - batch| / max(batch, 1000)
```

- A drift above 0.1 percent opens a ticket, and a drift above 1 percent pages the owner. I would tune both limits on real data.
- The job explains each gap by cause, such as late clicks, extra duplicates, changed validity or missing records.
- A signed difference matters too. A steady positive drift suggests missed duplicates, and a steady negative drift suggests lost or late data.
- Batch cannot see a click that never reached the log. I therefore balance the books at each step. The number accepted by collectors must equal the unique `(collector_id, collector_seq)` pairs in the archive. The archive row count must equal clean plus duplicate plus rejected.
- Synthetic clicks for a test campaign, with a known total, check the whole path from each source.

**8. Several regions:** The token names a home region. A collector elsewhere forwards the click to the log in the home region, so all copies meet in one dedupe task. If the home region is down, the collector stores clicks in its local log and forwards them later. Dashboards show a lower completeness time during that period. The query layer adds the regional counts for a campaign.

**9. Privacy:** The pipeline needs no permanent user id. The impression id is random and does not link two ads. Collectors remove the IP address after the short period that fraud checks need. Audit works on impressions and campaigns, and access to raw clicks is logged.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Stream or batch | Both, with batch as the billing truth | Two paths can disagree | Stream only, if nobody bills from the data and the log can be replayed |
| Shared rules | One library for validity and dedupe in both paths | Releases are linked | I would keep this in every version |
| Event or processing time | Event time | More state and changing numbers | Processing time for system health graphs |
| Dedupe store | Keyed state in the stream job | Large checkpoints | A shared key-value store, if several services need the answer at once |
| Bloom filter | Not used | More memory | Never as the only check for billing, because a false positive drops a real click |
| Sink | Upsert of totals | One row version per write | Transactions, if the store supports them and more delay is fine |
| Acknowledge | After the log write | A few extra milliseconds on redirect | A best-effort beacon for clicks that are not billed |
| Closing time | 72 hours | Billing waits | Shorter, if measured lateness allows it |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The log is slow or down | The web redirect would wait | The collector tries for 50 ms, then a log in a second region, then a local disk queue, and then redirects. It counts disk-only clicks as at risk, because losing the host loses them |
| The stream job is down for 1 hour | Dashboards are stale, and billing is safe | The backlog is about 83 million clicks. With 127,000 per second of spare capacity, recovery takes about 11 minutes at average load |
| A bad record arrives | The job could crash again and again | The job sends it to a dead-letter queue and raises an alert on the rate |
| An SDK release sends retries with a new event id | The client key misses them | The impression id still catches them, and the duplicate rate by SDK version shows the cause |
| One source goes silent | Totals fall slowly and look normal | Alerts watch each source and app version on its own |
| A bug miscounts closed days | Bills are wrong | A replay from raw data writes a new version beside the old one. People review the difference, and then adjustments go out |
| The aggregate store is down | Dashboards fail | A replica serves reads, and the job rebuilds lost rows from the log or archive |

- **Main alerts:** These are collector error rate, log lag, freshness at p95, checkpoint age, duplicate rate, late rate, dead-letter rate and drift. Each one is split by source.
- **Accuracy goal:** Closed counts must balance exactly against the raw archive. Live counts older than 24 hours should be within 0.1 percent of batch.
- **Tests:** A property test shuffles, repeats and delays a set of clicks and then checks that the final counts do not change. A second test kills the job between a sink write and a checkpoint.

**Follow-ups:**

1. **Draw five boxes:** These are the edge collector, the durable log, the stream processor, the aggregate store and the batch reconciliation.
2. **Defend the dedupe key:** The impression id comes from our server, is signed and survives every kind of retry. The price is that a second real tap on the same ad is not billed. Product and finance must agree to that rule.
3. **Late event:** Deep dive 4 gives the full story. The dashboard changes its number, and a closed bill gets an adjustment.
4. **Detect drift:** Deep dive 7 compares both paths at the same cutoff, explains the gap and balances the record counts at each step.
5. **A campaign with 10 percent of clicks:** The final counting task breaks first in a simple design. Two-stage counting cuts its input from 11,600 clicks to about 13 messages per second for each group and minute.
6. **Stream job down for an hour:** Users see an old completeness time and a notice. The log holds the clicks, and the job catches up in about 11 minutes.
7. **TV clicks wrong for three days:** I fix the shared rule and rerun the three days into a new version. The two open days are swapped. The billed day gets adjustment lines with a reason, and its old snapshot stays.
8. **Retry in two regions:** Both copies go to the home region in the token, so the same task sees them.
9. **Disputed bill:** I show the pinned snapshot, the rule version, the clicks behind the total, the rejected clicks with reasons and any adjustments. Rerunning the snapshot gives the same number.
10. **Counts for a ranking model:** Online features can read live counts, because freshness matters there. Training should use the counts that were visible at the time of each past prediction. Using the later corrected counts as features would leak future information. Corrected clicks are the right source for labels.

**What a strong answer shows at each level:**

The report has no level tag, so these bands are coaching judgment.

- **Mid-level:** The candidate draws the five boxes, picks a stable event key and explains event time. The candidate knows that retries create duplicates and that dashboards need aggregates.
- **Senior:** The candidate also sizes the state, writes totals to an idempotent sink and handles hot campaigns in two stages. The candidate separates live counts from billing counts without a prompt and follows one late click to the end.
- **Staff:** The candidate starts from the billing contract, with closing, adjustments and evidence for audit. The candidate finds the limits of the batch truth, such as clicks lost before the log. The candidate also covers regions, privacy, replay after a bug and who owns the definition of a billable click.
- **Weak at any level:** The candidate says that a tool gives exactly-once delivery and stops there, or increments a counter in a database for each click.
