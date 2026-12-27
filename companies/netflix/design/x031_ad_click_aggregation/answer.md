# x031 answer: Aggregate ad click events

**Main idea:** Every click goes to a durable log first. A stream job removes duplicates, applies corrections and writes window totals for the live API within seconds. A batch job recounts from the raw archive and closes each day. All numbers below are my assumptions, because the prompt gives none.

**Time plan for 60 minutes:** Spend 7 minutes on questions, 5 on scale, 6 on the API and data model, 12 on the diagram, 23 on deep dives and 7 on failures and cost.

**Coaching note:** The trend guide lists AI-prepared templates as a keyword for this question, so interviewers have probably heard the standard design many times. A list of tool names will not stand out. Lead with the missing dedupe key, the arithmetic and one event traced from click to dashboard. Raise corrections and hot keys yourself, because the interviewer may stay silent about a gap.

**Clarify:**

I would ask these questions first, and I would state the default if the interviewer leaves the choice to me.

| Question | Default |
|---|---|
| Does the event have a unique id? | No, so I add a signed `impression_id` from the ad server |
| Is a second tap on the same ad a new click? | No, one impression gives at most one counted click |
| Who reads the result? | Dashboards read the live API, and analysts and billing read the warehouse |
| How fresh must the live count be? | 30 seconds at p95 |
| How late can an event be? | 24 hours on the live path and 72 hours before the day closes |
| What is a correction? | A later message that marks a click invalid or valid again |
| Must UV be exact? | No, an error of about 1 percent is fine |
| Is CTR in the first version? | No, but the design must leave room for it |

The first question matters most. The prompt lists `adId`, `campaignId`, `userId` and `timestamp`. If I dedupe on those four fields, a retry that gets a new timestamp is counted twice. Two real clicks with the same coarse timestamp become one. I therefore need an id that our own server creates.

**Scale:**

- **Average rate:** 1,000,000,000 / 86,400 = about 11,600 clicks per second.
- **Peak rate:** 11,574 x 5 = about 58,000 per second. I size the stream job for 75,000 per second.
- **Bandwidth:** 58,000 x 500 bytes = about 29 MB per second at peak.
- **Raw storage:** 1 billion x 500 bytes = 500 GB per day. With 4 to 1 compression this is 125 GB per day, or about 49 TB for 395 days.
- **Kafka storage:** 0.5 TB x 7 days x 3 replicas = 10.5 TB before compression.
- **Partitions:** 64 partitions give about 900 events per second each at peak. Bandwidth alone would need far fewer. I choose 64 for consumer parallelism and fast replay.
- **Dedupe state:** 25 hours x 3,600 x 11,574 = about 1.04 billion keys. At 100 bytes each this is 104 GB, or about 1.6 GB on each of 64 tasks. It fits in an embedded on-disk store such as RocksDB.
- **Minute rows:** I assume 100,000 active ads per minute. This gives 144 million rows per day, about 14.4 GB at 100 bytes, and 432 GB for 30 days.
- **Hour rows:** 500,000 active ads per hour give 12 million rows and 1.2 GB per day, or about 474 GB for 395 days.
- **Queries:** 10,000 open dashboards that refresh every 30 seconds make about 333 queries per second.
- **CTR extension:** 50 billion impressions per day are about 579,000 per second on average and 2.9 million per second at peak. That is 50 times the click stream.

Three results drive the design. The dedupe state fits inside the stream job, so no remote lookup is needed per click. The aggregates are far smaller than the raw data, so the API must read aggregates. Impressions cost much more than clicks, so CTR is a separate decision about money.

**API:**

```text
POST /v1/clicks
  { "sent_at": "...", "clicks": [
      { "impression_token": "signed", "user_id": "...", "timestamp": "..." } ] }
  202 { "results": [ { "impression_id": "i1", "status": "accepted" } ] }
  "accepted" means that Kafka has acknowledged the event on enough replicas.
  The client retries until each event is accepted or rejected.
  429 with a retry delay when overloaded. 503 when the log cannot store the event.

POST /v1/corrections            (internal callers only)
  { "impression_id": "i2", "ad_id": "a1", "campaign_id": "c7", "event_time": "...",
    "valid": false, "version": 2, "reason": "invalid_traffic" }

GET /v1/metrics?campaign_id=c7&ad_id=a1&from=...&to=...
               &grain=minute|hour|day&metrics=clicks,uv,ctr
  200 { "rows": [ { "window_start": "...", "ad_id": "a1", "clicks": 2 } ],
        "status": "live", "complete_through": "2026-03-30T10:01:00Z" }
```

The signed token holds the impression id, ad, campaign, home region and issue time. A client therefore cannot send a click to another campaign. The field `complete_through` tells the reader which windows are probably finished. The metrics service checks that the caller owns the campaign. Analysts use SQL on the warehouse tables and do not call this API.

**Data model:**

| Store | Key | Main fields |
|---|---|---|
| `clicks` topic in Kafka, 7 days | `impression_id` | ad_id, campaign_id, user_hash, event_time, received_at, collector_id, collector_seq |
| `corrections` topic in Kafka | `impression_id` | ad_id, campaign_id, event_time, valid, version, reason |
| `raw_clicks`, `raw_corrections` (object storage) | log partition and offset | the full event, never changed |
| `clean_clicks` (warehouse table with snapshots) | impression_id | the click, valid, correction_version, rule_version |
| Stream state | impression_id | ad, campaign, minute, seen, valid, version |
| `clicks_minute`, `clicks_hour`, `clicks_day` (OLAP store) | campaign_id, window_start, ad_id | clicks, job_epoch, revision |
| `uv_hour`, `uv_day` (OLAP store) | campaign_id, window_start, ad_id | HyperLogLog sketch |
| `adjustments` (append-only) | adjustment_id | closed day, ad, delta, reason |

- **Sort order:** OLAP rows sort by campaign and then time, because almost every query names a campaign.
- **Campaign totals:** A campaign total is the sum of its ad rows, so I do not store it twice.
- **Day counts:** A day is the sum of its 24 hour rows. UV is different, and deep dive 5 covers it.

**Architecture:**

```text
   Clients: web, mobile, TV            Fraud and review tools
            |                                   |
            v                                   v
   +---------------------+            +---------------------+
   | Collectors          |            | Corrections API     |
   | check token, stamp  |            +---------------------+
   +---------------------+                      |
            | ack after the log write           |
            v                                   v
   +-------------------------------------------------------+
   | Kafka: clicks, corrections. Key = impression_id       |
   +-------------------------------------------------------+
        |                                     |
        v                                     v
   +------------------------------+   +------------------------+
   | Stream job (Flink)           |   | Raw archive            |
   | 1. dedupe + validity         |   | object storage         |
   |    keyed by impression       |   +------------------------+
   | 2. partial counts per ad     |               |
   | 3. final totals              |               v
   |    keyed by ad and minute    |   +------------------------+
   +------------------------------+   | Batch job, hourly      |
        | upsert totals               | full dedupe, recount,  |
        v                             | compare, close the day |
   +------------------------------+   +------------------------+
   | OLAP store                   |<------|        |
   | minute, hour, day, sketches  | replace        v
   +------------------------------+ closed    clean_clicks
        |                           days      (warehouse)
        v                                         |
   Metrics API + small cache                      v
        |                                   reports, billing
        v
   dashboards
```

1. The collector checks the token, stamps the receive time and writes to Kafka. It answers only after the replicas acknowledge.
2. The first stage of the stream job drops duplicates and applies corrections.
3. The second stage adds up small partial counts on the same task. The third stage merges them into one total per ad and minute.
4. The job writes changed totals to the OLAP store every 10 seconds.
5. The batch job reads the raw archive, builds `clean_clicks` and replaces the live rows of a closed day in one atomic swap.

The latency budget is about 1 second to Kafka, 5 seconds for a partial count, 10 seconds for the write and 2 seconds for the OLAP store. The total is about 18 seconds, which leaves room under the 30-second goal.

**Deep dives:**

**1. Partition keys:** I use a different key for each step.

| Step | Key | Reason |
|---|---|---|
| Kafka topics | `impression_id` | Load is even, and a click and its corrections use the same key |
| Dedupe stage | `impression_id` | All copies of one click meet in one task |
| Final count | `(ad_id, minute)` | One task owns each total |
| OLAP rows | `campaign_id`, then time | Queries read one short range |

The obvious choice for Kafka is `adId`, and it is a trap. It sends one popular ad to one partition, and that partition falls behind. The stream job also shuffles by `impression_id` itself. Dedupe therefore stays correct when I add Kafka partitions and the key mapping changes.

**2. Counting each click once:** No tool makes the whole path exactly-once. I get the effect in three steps.

- **Delivery:** Clients and collectors retry, so Kafka receives duplicates. The idempotent Kafka producer removes only its own retries. It cannot see that a phone sent the same click twice.
- **State:** The job keeps the seen impressions in keyed state. One checkpoint covers the Kafka offsets, the dedupe state and the open counts, so a restart restores all three together.
- **Sink:** The job writes the full total of a window, never "+1". A repeated write sets the same value again.

Each row carries `(job_epoch, revision)`, and the higher pair wins. The epoch rises on every restart, so a slow old job cannot overwrite a new one. I cannot use the rule "keep the larger count", because a correction makes a count smaller. After a restore, a recent window can show a lower total for a short time until the replay catches up.

**3. Corrections:** A click counts when it has been seen and its latest correction says valid. The state holds both facts, and the job sends only the change.

```python
def on_message(state, msg):            # state is keyed by impression_id
    before = state.seen and state.valid    # a new state has seen=False, valid=True
    if msg.kind == "click":
        if not state.seen:
            state.seen, state.ad, state.minute = True, msg.ad, msg.minute
    elif msg.version > state.version:
        state.valid, state.version = msg.valid, msg.version
    after = state.seen and state.valid
    if before != after:
        emit(state.ad, state.minute, +1 if after else -1)
```

This rule handles every order. A repeated click changes nothing. A repeated correction has the same version, so it changes nothing. A correction that comes before its click waits in the state. A click can be marked invalid and later valid again.

The live state covers only about one day. A correction for an older click goes to the batch job. If the day is still open, the next batch run includes it. If the day is closed, the batch writes a line to `adjustments`, and the closed number stays as it was.

**4. Event time and late events:** Processing time is simpler, but it puts an offline click in the wrong window. I use the click time, and I correct it because device clocks can be wrong.

```text
event_time = received_at - (sent_at - timestamp)
```

The device clock appears twice in the difference, so a constant clock error cancels. I clamp the result between the token issue time and the receive time. One bad clock then cannot push the watermark into the future.

Here is the story of event i5 from the examples. The click happens at 10:00:40 and arrives at 10:04:10. The watermark runs 2 minutes behind the newest event, so the API already marks minute 10:00 as complete. The state for that minute stays open for 24 hours, so the job writes a new total for a1. The c7 answer moves from 3 to 4. The watermark sets the label "complete", and it never decides whether a click is counted.

An event more than 24 hours late goes to a side output. It must not open a new window, because a new total that starts at 1 would replace the correct one. The batch job counts it. A retry repeats the original click time, and I keep each dedupe key for 25 hours after that time. A retry that is still accepted therefore finds its key. One gap remains. A second tap on the same impression more than 25 hours after the first has a new click time, so the live path counts it again. The batch job dedupes over the full 7-day token life and removes it.

**5. UV and CTR:** These two metrics look like small extensions, but each one breaks an assumption.

- **UV cannot be added:** One person who clicks in two hours is one visitor for the day. I store a HyperLogLog sketch for each ad and hour. A day is the merge of its hours, and a campaign is the merge of its ads.
- **Size and error:** A sketch with 16,384 registers uses at most 12 KB, and its standard error is 1.04 / 128 = about 0.8 percent. Small ads use a sparse form of a few hundred bytes. I keep hour sketches for 30 days and day sketches for 13 months.
- **Duplicates and corrections:** A repeated user does not change a sketch, so duplicates are harmless. A user cannot be removed from a sketch. Live UV therefore ignores corrections, and the batch job rebuilds the sketch from `clean_clicks`.
- **CTR is a ratio of sums:** I store clicks and impressions and divide at query time. An average of minute ratios would be wrong.
- **Window mismatch:** A person can see an ad at 10:00:58 and click at 10:01:03. A minute CTR can then pass 100 percent. I show CTR only by hour and day, and only up to the time that both streams have completed.
- **Cost of impressions:** At 50 times the volume, I dedupe impressions for 1 hour only. That state is 579,000 x 3,600 = about 2.1 billion keys, or 50 GB at 24 bytes. A small error in the denominator is acceptable for CTR. If impressions are billed, they need the full treatment that clicks get.

**6. Hot keys:** Suppose one ad runs during a live event and takes half of the peak. That is 29,000 clicks per second, and 1.45 million impressions per second once CTR is added. A single counting task may survive the clicks, but it cannot survive the impressions.

- The dedupe stage is keyed by impression, so the hot ad is already spread over all 64 tasks.
- Each task keeps a partial count per ad and minute and sends it every 5 seconds.
- The final task gets at most 64 messages per 5 seconds for that ad and minute, or about 13 per second.

The impression hash does the work of a random salt, so I need no list of hot ads. Partial counts are safe to add only because dedupe comes first. Reads can be hot too, so the API caches a result for 5 seconds, and one request at a time refreshes it.

**7. If the interviewer asks for Redis:** A smaller system can run plain Kafka consumers with Redis as the state store. I would show that I know where it goes wrong.

- **The bug:** A consumer runs `SET NX` on the impression and then `INCR` on the counter. If it dies between the two commands, the retry sees the key and never counts the click. If the order is reversed, the retry counts twice.
- **The fix:** One Lua script runs both commands without interruption. In a Redis cluster, both keys must then live in the same hash slot. I put a shard number in both keys, such as `{s17}:seen:i1` and `{s17}:cnt:a1:10:00`. The shard comes from the impression hash.
- **The read:** A reader sums the shards of a counter. This also solves the hot key on the write side.
- **What remains:** Redis copies data to replicas asynchronously, so a failover can lose recent writes. The Kafka offset is also not part of the script. The batch recount must repair the result.
- **Memory:** 1.04 billion keys at about 100 bytes are 104 GB for one copy, and all of it is in RAM.

I prefer state inside the stream job, because one checkpoint covers the offsets and the counts. Redis stays as an optional read cache.

**8. Replay and repair:** Kafka keeps 7 days, and the archive keeps 13 months. To repair a bug, I start a second job with the fixed code. It reads the old data and writes to new table versions while the old job keeps running. I compare the two versions, and then one switch moves the API to the new one. Replay is safe because ids and event times are inside the events. The code must never read the current clock.

**9. Is it right?** I compare live and batch counts for each hour once the hour is 24 hours old, with the same cutoff by receive time.

```text
drift = |live - batch| / max(batch, 1000)
```

- A drift above 0.1 percent opens a ticket, and a drift above 1 percent pages the owner. I would tune both limits on real data.
- The sign of live minus batch gives a clue. A steady positive value suggests missed duplicates or missed corrections. A steady negative value suggests lost or late events.
- Batch cannot see a click that never reached Kafka. Each collector therefore numbers its events, and the archive must hold every `(collector_id, collector_seq)` pair.
- The archive row count must equal clean plus duplicate plus rejected.
- Test clicks with a known total check the whole path every minute.

**Trade-offs:**

**Latency against cost:** The write interval is the main control. The table shows the upper bound on upserts of current-minute rows with 100,000 active ads. Hour rows would add up to as many again, so I roll them up from minute rows once per minute. Hour counts are then up to a minute older than minute counts.

| Write interval | Upserts per second | Typical delay | Use |
|---|---|---|---|
| 1 second | Up to 58,000 at peak, about one per click | about 5 seconds, with 1-second partial counts | Only for a decision that acts within seconds |
| 10 seconds | At most 10,000 | about 18 seconds | My choice |
| 60 seconds | At most 1,700 | about 70 seconds | Good for people who look at a dashboard |
| Hourly batch only | Very low | more than 1 hour | Good for reports and bills |

I would ask what decision needs the number. If no one acts within a minute, I would choose 60 seconds and save the money.

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Live and batch paths | Both, with batch as the final count | Two paths can disagree | One stream path, if nobody bills from the data |
| Shared rules | One library for dedupe and validity | Releases are linked | I would keep this in every version |
| Stream processor | Flink with keyed state | A stateful job to operate | Kafka straight into an OLAP store, if the store can upsert by impression and traffic is lower |
| Sink | Upsert of totals | One row version per write | Transactions, which add up to one checkpoint interval of delay |
| Bloom filter for dedupe | Not used | More state | Never for counts that become a bill, because a false positive drops a real click |
| UV | Sketches | About 0.8 percent error | An exact batch count for a contract that needs one |
| Consistency | Eventual, with a completeness time | Numbers move | Closed days never move |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A Kafka broker dies | A short pause on some partitions | There are 3 replicas and 2 must acknowledge. A new leader takes over, and producers retry |
| Kafka is not reachable | Collectors cannot store clicks | The collector tries a second region, then a local disk queue. It marks disk-only events as at risk |
| The stream job is down for 1 hour | Live counts are old, and raw data is safe | The backlog is 11,574 x 3,600 = about 42 million clicks. Spare capacity of 63,000 per second clears it in about 11 minutes at average load |
| A bad record arrives | The job could crash in a loop | The record goes to a dead-letter topic, and an alert watches the rate |
| One partition falls behind | The watermark stops, and all windows look unfinished | An alert watches lag per partition. An idle partition is excluded from the watermark |
| The OLAP store is down | Dashboards fail | A replica serves reads. The job writes missing totals again from its state, or a replay does |
| A region is lost | New clicks go to another region | The token names a home region, so all copies of a click normally meet there. Clicks taken elsewhere wait and are forwarded later |
| Fraud rules mark too many clicks invalid | Counts drop suddenly | An alert watches the correction rate. A new correction version restores the clicks |

- **Main alerts:** These are collector errors, Kafka lag, freshness at p95, checkpoint age, duplicate rate, late rate, correction rate, dead-letter rate and drift.
- **Accuracy goal:** Live counts older than 24 hours should be within 0.1 percent of batch. Closed counts must balance exactly against the archive.
- **Tests:** A property test shuffles, repeats and delays clicks and corrections, and the final counts must not change. A second test kills the job between a sink write and a checkpoint.
- **Privacy:** The collector replaces `userId` with a keyed hash. Raw access is logged, and deletion requests apply to the raw archive and `clean_clicks`.

**Follow-ups:**

1. **State in Redis:** Deep dive 7 gives the Lua script, the shared hash slot and the remaining failover risk.
2. **Kafka key:** I use `impression_id`, because it spreads load and joins a click with its corrections. The key `adId` would create a hot partition.
3. **Atomic updates:** The dedupe mark, the count and the Kafka offset must change together. The checkpoint does this in Flink. Redis can cover only the first two.
4. **Limit of one:** One impression gives at most one counted click. A frequency cap must decide before the ad is shown, so it needs a fast synchronous check. Counting can happen seconds later.
5. **An ad with half of the traffic:** The final counting task breaks first in a simple design. Partial counts cut its input to about 13 messages per second for each ad and minute.
6. **Stream job down for an hour:** Users see an old completeness time. Kafka holds the clicks, and the job catches up in about 11 minutes.
7. **50,000 invalid clicks from last week:** They arrive as corrections that are older than the live state. The batch job applies them. Open days are recounted, and closed days get adjustment lines.
8. **Day UV from hour UV:** I merge the hour sketches. I never add the hour numbers.
9. **One-second delay:** The upserts rise from at most 10,000 to as many as 58,000 per second, and I lose almost all batching. I would first ask who acts on that number. If only a few campaigns need it, I would give just those campaigns the short interval.
10. **No stream processor:** Kafka can feed an OLAP store that keeps one row per impression and builds rollups. This has fewer parts, but queries then pay for dedupe. Corrections to finished rollups also need care. I would choose it at a tenth of this traffic.
11. **Three days of wrong counts:** Deep dive 8 runs a fixed second job into new tables and then switches. Closed days get adjustments.
12. **Proof that the numbers are right:** Deep dive 9 compares both paths, balances the records at each step and sends test clicks with a known total.

**What a strong answer shows at each level:**

The report has no level, so these bands are coaching judgment.

- **Mid-level:** The candidate draws the full pipeline and explains event-time windows. The candidate notices that the given fields hold no unique id. The candidate knows that the API must read aggregates.
- **Senior:** The candidate also sizes the state, writes totals to an idempotent sink and handles a hot ad with partial counts. The candidate designs corrections without a prompt and knows that UV cannot be added.
- **Staff:** The candidate ties the delay to a decision and its cost. The candidate separates live counts from closed counts, plans replay with no downtime and shows how to prove the numbers. The candidate also names who owns the definition of a counted click.
- **Weak at any level:** The candidate says that Kafka or Flink gives exactly-once and stops there, or partitions by `adId` and never mentions skew.
