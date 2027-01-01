# s119 answer: Reconcile and aggregate ad impression records

**Main idea:** Treat each database row as a claim about an impression. Keep every claim forever in a raw archive. Combine the claims for one impression into one canonical record with a fixed rule, and count only canonical records. A stream keeps live totals fresh, and a batch job produces final totals. All numbers below are my assumptions, because the prompt gives none.

**Time plan for 35 minutes:** Spend 5 minutes on questions, 3 on scale, 4 on the API and data model, 8 on the diagram, 12 on deep dives and 3 on failures. This round also held a coding question, and the reported candidate ran out of time for it. If the talk runs long, say this line:

> "I want to leave 20 minutes for the coding problem, so may I draw the full flow now and take questions after that?"

**Clarify:**

| Question | Default |
|---|---|
| Which sources do we trust, and for which fields? | Delivery log for the ad, beacon for the display, invalid-traffic service for validity, catalog for ownership |
| Do all sources share one impression id? | Yes, and the ad server creates it |
| May we read the change log of the database? | Yes, from a replica if possible |
| Does the database keep the old value after an update? | No, so we must capture each change ourselves |
| Do deletes mean "wrong record" or "old record"? | Both happen, so a delete alone never removes an impression |
| Who reads the totals? | Dashboards read live totals, and finance reads final totals |
| How fresh and how late? | 60 seconds at p95, and 48 hours before a day is final |
| Should we repair the database? | No, we publish differences |

The first question matters most. "Verify" has no meaning until we know what we verify against.

**Scale:**

- **Impressions:** 1,000,000,000 / 86,400 = about 11,600 per second.
- **Claims:** The database gives about 1.15 billion changes per day, because some rows are repeated or updated. The delivery log and the beacon give about 1 billion each. Invalid-traffic decisions add 0.05 billion. The sum is 3.2 billion per day.
- **Claim rate:** 3.2 billion / 86,400 = about 37,000 per second. The peak is 4 x 37,000 = 148,000. I size for 200,000.
- **Raw archive:** 3.2 billion x 500 bytes = 1.6 TB per day. With 4 to 1 compression this is 400 GB per day, or about 158 TB for 395 days.
- **Log:** 1.6 TB x 7 days x 3 replicas = about 34 TB. With 256 partitions, each one takes about 580 claims per second at peak.
- **Hot canonical store:** 1 billion x 600 bytes x 7 days = 4.2 TB, or 12.6 TB with 3 replicas.
- **Hourly totals:** I assume 500,000 active (campaign, creative) pairs per hour. This gives 12 million rows and 1.2 GB per day at 100 bytes, or about 474 GB for 395 days.
- **Batch recount of one day:** A recount reads two daily partitions, as deep dive 6 explains, so it scans 3.2 TB. 200 cores that each scan 20 MB per second read 4 GB per second, and the scan takes 800 seconds. I plan 30 minutes with the shuffle. A rebuild of 45 days, one day at a time, then takes about 22.5 hours.

Even after compression, the raw data is over 300 times larger than the totals. Dashboards must therefore read totals, and audits must be able to reach the raw data on demand.

**API:**

```text
GET /impressions?advertiser_id=A&start=...&end=...&granularity=hour
                &campaign_id=c1&group_by=creative_id&generation=latest
  200 { "rows": [ { "window_start": "2026-08-10T10:00Z", "creative_id": "k1",
                    "impressions": 3, "unverified": 1,
                    "status": "provisional", "generation": "live" } ],
        "fresh_through": "2026-08-10T12:59:20Z" }

GET /internal/audit/impressions/{impression_id}
  200 { canonical record, every claim, every decision with its rule version }

GET /internal/audit/totals?campaign_id=c1&creative_id=k1&window_start=...&generation=g7
  200 { the total, the snapshot it came from, a paged list of impression ids }

GET /internal/discrepancies?source=impression_db&date=2026-08-10
  200 { counts and sample ids by type: missing, duplicate, wrong_field, unconfirmed }

POST /internal/backfills
  { "idempotency_key": "...", "from": "2026-08-01", "to": "2026-08-03",
    "rule_version": 13, "reason": "...", "dry_run": true }
  202 { "backfill_id": "b42" }
POST /internal/backfills/b42/promote
```

- `status` is `provisional`, `final` or `restated`. A caller can pin a generation, so a report gives the same number next month.
- `unverified` counts impressions that still lack proof. It stays apart from the main number, so no reader mixes them by accident.
- The query service checks that the caller may see the advertiser.

**Data model:**

| Store | Key | Main fields |
|---|---|---|
| `claims` (append-only lake table, partitioned by anchor date, then receive date) | source, source_record_id, source_version | impression_id, advertiser_id, campaign_id, creative_id, event_time, op, ingestion_time, log offset |
| `canonical` (key-value store for 7 days, lake table for 13 months) | impression_id | newest claim per source record, resolved fields, state, seq, rule_version, pending change |
| `decisions` (append-only) | impression_id, seq | before, after, winning claim per field, rejected claims, reason |
| `quarantine` | source, source_record_id, source_version | raw payload, reason code, status |
| `totals` (column store) | generation, advertiser_id, campaign_id, creative_id, window_size, window_start | impressions, unverified, job_epoch, revision |
| `day_status` | date | active generation, lake snapshot, status, dirty flag |

- **States:** A canonical record is `valid`, `invalid`, `deleted` or `unverified`. Only `valid` adds to the main total. An old decision is marked as superseded in the history.
- **Anchor date:** This is the serve date inside the impression id. It never changes, even when a correction moves the event time. All claims for one impression therefore sit in one partition.

**Architecture:**

```text
 Impression DB       Delivery log   Beacons   Invalid traffic
      | change capture     |           |            |
      v                    v           v            v
 +------------------------------------------------------+
 | 1. Ingestion connectors, one per source              |
 +------------------------------------------------------+
                          v
          Durable log, keyed by impression_id -----> claims archive
                          v                               |
 +---------------------------+                            |
 | 2. Validator              |--> quarantine              |
 +---------------------------+                            |
                          v                               |
 +---------------------------+                            |
 | 3. Reconciler             |--> decisions               |
 |    canonical key-value    |                            |
 +---------------------------+                            |
                          | before/after changes          v
                          v                   +------------------------+
 +---------------------------+                | 5. Batch finalizer     |
 | 4. Stream aggregator      |                |    and backfill        |
 +---------------------------+                +------------------------+
                          | live generation               | final generation
                          v                               v
                +------------------------------------------------+
                |        Totals store and day_status             |
                +------------------------------------------------+
                          |                               |
                 6. Query service                 7. Audit service

 8. Completeness checker compares sources and writes discrepancies
```

1. Each connector turns a source record into the same claim format and writes it to the log.
2. The validator checks required ids, known sources, field types and the time range. It writes each bad claim to quarantine with a reason code, so nothing is dropped in silence.
3. The reconciler updates one canonical record and emits a before and after change.
4. The aggregator turns each change into plus or minus one and writes live totals.
5. The finalizer recounts a day from the archive after 48 hours and publishes a new generation.
6. The query service reads the active generation for each day.

On Azure, one possible mapping is Event Hubs for the log, Cosmos DB for the hot canonical store, Data Lake Storage with Delta tables for the archive and Azure Data Explorer for totals. The design does not depend on these products.

**Deep dives:**

**1. Reading from the existing database:** I use change data capture, which reads the database's own commit log. It sees every insert, update and delete in commit order, and it adds little load. The first load takes a snapshot and then continues from the log position of that snapshot. The commit log position serves as `source_version`.

If the log is not available, an extractor polls with a checkpoint of `(last_updated_at, last_primary_key)`. This has two weak points. A slow transaction can commit after the checkpoint with an older timestamp, so each poll reads the last 10 minutes again, and idempotent writes absorb the repeats. Polling also misses deletes and any value that was overwritten between polls. A weekly comparison of keys finds the deletes, but the overwritten values are lost.

**2. The reconciliation rule:** The simple rule is "the highest version wins". It is wrong across sources, because version 7 in one system says nothing about version 3 in another. I compare versions only inside one source record. Then I choose a winner per field.

```python
def resolve(claims, catalog):
    # claims holds the newest claim for each (source, source_record_id)
    served  = pick(claims, "delivery_log")
    shown   = pick(claims, "beacon")
    row     = pick(claims, "impression_db")    # newest row that is not deleted
    traffic = pick(claims, "invalid_traffic")
    manual  = pick(claims, "manual_correction")

    dims = first_present(manual, served, row)       # advertiser, campaign, creative
    time = first_present(manual, shown, row, served)  # event time

    if manual and manual.deleted:            return "deleted", dims, time
    if traffic and traffic.rejected:         return "invalid", dims, time
    if not catalog.valid_at(dims, time):     return "invalid", dims, time
    if served and shown:                     return "valid", dims, time
    return "unverified", dims, time
```

- The result depends only on the set of claims. The order of arrival does not matter, so the stream and the batch job reach the same answer.
- `first_present` works for each field on its own. A manual fix to the creative does not hide the served campaign.
- The rule is one versioned library, and both paths use it.
- The catalog lookup uses the catalog as it was at the event time. A campaign that ends today does not make last week's impressions invalid.
- A reference record can arrive after the impression. The reconciler retries an unknown campaign for one hour before it marks the record invalid.

**3. Idempotency at each step:** Every step can repeat work, so every step needs its own protection.

| Step | What can repeat | Protection |
|---|---|---|
| Connector to log | A batch after a crash | The claim key `(source, source_record_id, source_version)` |
| Reconciler | A claim after a restart | It ignores a claim whose version is not newer than the stored one |
| Canonical store to change log | A change that was sent but not marked | `seq` rises by one per change, and the aggregator skips an old `seq` |
| Aggregator to totals | A write after a restart | It writes the full total with `(job_epoch, revision)`, never "+1" |

The key must include the source. A key of only impression id and version would treat version 1 from the beacon as a repeat of version 1 from the database.

The reconciler must save the record and send the change, and a crash can fall between the two. I store the pending change inside the canonical record in the same atomic write. A relay sends it and then clears it. This is the outbox pattern. The aggregator keeps the last `seq` per impression for 24 hours, which is about 1.15 billion keys x 40 bytes = 46 GB across all tasks. The batch recount repairs any repeat that is older.

**4. Corrections in the totals:** Each change carries the old and the new contribution.

| Change | Effect |
|---|---|
| New valid impression | +1 to its bucket |
| Valid to invalid or deleted | -1 from its bucket |
| Creative k1 to k2 | -1 from k1 and +1 to k2 |
| Event time 10:59 to 11:01 | -1 from 10:00 and +1 to 11:00 |
| Unverified to valid | -1 from `unverified` and +1 to `impressions` |

The two halves of a move can land in different buckets at slightly different times. A reader may see one impression missing for a few seconds. This is the eventual consistency that live totals accept. Final totals never show it, because a whole day is swapped at once.

**5. Missing and unconfirmed records:** Duplicates are easy to see, but missing rows leave no trace. The completeness checker works in two steps.

- Each hour it compares counts of distinct ids per source, campaign and hour. Buckets that differ by any amount go to the second step.
- The second step compares the actual ids in those buckets. This matters because one missing row and one extra row give equal counts.
- An impression that both trusted sources confirm is counted even when the database lacks it. The checker reports it as `missing`.
- A database row without proof stays `unverified`. At finalization it stays out of the main total, and the report lists it as `unconfirmed`.
- Once a day the checker compares ids for a random 1 percent of buckets with equal counts. This finds errors that cancel out.

If a whole trusted feed is late, almost every row would look unconfirmed. The finalizer therefore checks that each feed is complete before it closes a day. If a feed is incomplete, the day stays provisional and an alert fires.

**6. Finalize, restate and backfill:** One mechanism serves all three jobs.

1. Pick a day, a rule version and a fixed snapshot of `claims`.
2. Read the anchor partitions for that day and the day before. The display must come within an hour of the serve time, so no other partition can hold events for the day.
3. Resolve every impression and count into a new, hidden generation.
4. Compare it with the active generation. A change above 0.5 percent waits for a person.
5. Change the pointer in `day_status`. Readers move to the new generation in one step.

After a day is final, late claims still go to the archive, but the aggregator drops changes to buckets of that day. If the anchor date is more than 7 days old, the hot record is gone. The reconciler then skips the claim and leaves it to the batch job, because the claim would look like a new impression. A day is dirty when either of its two anchor partitions holds claims newer than the snapshot of its active generation. This rule also catches claims that arrive while the finalizer runs. Dirty days are recounted once per night, and the status becomes `restated`. A change to a day that ended more than 45 days ago waits for a person to approve it before the recount. Old generations stay for audit.

A backfill runs on its own compute pool with a rate limit, so it cannot slow the live path. A dry run stops after step 4.

**7. Audit from a total to its rows:** I do not store a list of ids beside each total, because a large bucket holds millions. A generation instead records its snapshot and rule version. The audit service runs the bucket's filter on canonical data in that snapshot and gets the ids. From one id it reads the claims, the decisions and the raw log offsets. The reverse path from an impression to its bucket needs only the resolved fields.

**8. Hot campaigns:** A campaign with 10 percent of the traffic sends about 15,000 claims per second at peak. The log, the reconciler and the first aggregation stage are keyed by impression id, so this load spreads evenly. Each of 128 first-stage tasks sends its partial change per bucket every 5 seconds. One bucket then receives at most 128 / 5 = about 26 messages per second.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Stream or batch | Both, with batch as the final word | Two paths to run | Batch only, if hourly numbers are enough. I would ask this first, because it removes half the system |
| Ingestion | Change data capture | Needs access to the commit log | Polling, if the owner refuses access |
| Winner between sources | Authority per field | Needs an agreed rule table | One source ranking, if one source is right on every field |
| Canonical state | Key-value store with an outbox | 148,000 conditional writes per second at peak | State inside the stream job is cheaper, but point lookups for audit then need another store |
| Lateness | 48 hours | Final numbers wait | Shorter, if measured data shows that 99.9 percent arrives sooner |
| Service count | Eight roles | More deployments and more network calls | A small team can ship the validator inside the reconciler and keep the audit and query services together |
| Unverified rows | Shown apart and excluded at the end | Live and final numbers need an explanation | Include them, if no display proof exists |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Change capture stops | Totals go stale, and the database must keep its log, which can fill its disk | Alert at 5 minutes of lag. Set a limit on kept log size, and take a new snapshot if the position is lost |
| The reconciler is down for 1 hour | Totals are stale | The log holds 133 million claims. Spare capacity of 163,000 per second clears them in about 14 minutes at average load |
| A bad release marks good rows invalid | Totals fall quickly | Alert on the invalid rate per source and rule version, roll back and replay |
| One bad record crashes a task | The partition stops | Quarantine it after 3 attempts |
| A trusted feed is late | Many rows look unconfirmed | Hold finalization and keep the day provisional |
| A schema change upstream | Fields become empty | Check the schema in the connector, and stop that source before bad claims spread |
| A zone is lost | Nothing visible | Log and stores keep replicas in 3 zones |
| A region is lost | Live totals pause | The archive and totals are copied to a second region. The targets are a data loss window (RPO) of 5 minutes and a recovery time (RTO) of 1 hour. The connectors restart from an earlier position, and idempotent writes absorb the repeats. The hot canonical store is copied too, because an empty store would treat a late claim for a counted impression as a new impression |

- **Pipeline health:** Watch capture lag, consumer lag, watermark delay, freshness at p95 and recount time.
- **Data quality:** Watch duplicate, invalid, quarantine, late, correction and discrepancy rates. Split each one by source.
- **Balance check:** For each source and day, claims received must equal claims accepted plus repeated plus quarantined. This finds loss inside our own system.
- **Drift check:** Compare live totals with the final generation. A growing gap means that the stream has a bug.
- **Tests:** A property test shuffles and repeats a set of claims and expects the same canonical records. A second test stops the reconciler between the write and the send. A replay drill rebuilds one past day every month and expects the same totals.

**Follow-ups:**

1. **Why read the database at all:** If the trusted feeds are complete, I would count from them and use the database only for the difference report. The database still helps while a feed is late, and the business uses it today, so its owner needs to know what is wrong. Some partners also give only totals. In that case we can compare counts but cannot repair single rows.
2. **No change log:** Deep dive 1 covers polling, its overlap window and the values that it loses. If the database owner can change the writer, an outbox table is better.
3. **Sources disagree:** The source with authority over that field wins. The newest value can come from the source that knows least. The decision record keeps the losing value.
4. **Missing impression:** Deep dive 5 compares counts and then ids. The trusted claims create the canonical record.
5. **Correction after ten days:** The claim is archived, and the day becomes dirty. The nightly job builds a new generation and marks the day `restated`. Finance can still read the pinned old generation and book the difference.
6. **Nightly deletes:** A delete removes only the database's claim. The delivery log and beacon claims still confirm the impression, so totals do not change. I also ask the owner to label the cleanup job, so these deletes do not appear as discrepancies.
7. **Rule bug for three days:** I fix the library, raise its version and run a dry run for the three days. I review the change per advertiser and then promote. Raw claims were never changed, so nothing is lost.
8. **Advertiser dispute:** I show the generation, its impression ids and the rejected ids with reasons. If the advertiser has its own list of ids, the completeness checker can compare the two lists.
9. **Hot campaign:** Deep dive 8 uses two stages of counting.
10. **Half the cost:** I would drop the live path first and run the batch job each hour. This removes the canonical key-value store and the aggregator. The price is that numbers become about an hour old. I would keep the raw claims, because reruns and audits need them.

**What a strong answer shows at each level:**

The reported level is 65. The bands below are coaching judgment.

- **Mid-level:** The candidate draws ingestion, reconciliation, aggregation and serving. The candidate picks a stable key, removes duplicates and knows why late data needs event time.
- **Senior:** The candidate adds before and after changes, writes totals safely after a crash, finalizes days in batch and swaps generations. The candidate sizes the main stores.
- **Principal (the reported level):** The candidate first asks what "trusted" means and gives each field an owner. The candidate shows that the rule does not depend on arrival order. The candidate finds the silent failures, such as missing rows, errors that cancel out, cleanup deletes and a late trusted feed. The candidate also asks whether live totals are worth their cost, and controls the time of the round.
- **Weak at any level:** The candidate draws many services but never says which value wins, or adds one to a counter on every message.
