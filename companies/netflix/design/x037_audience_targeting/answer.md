# x037: Audience targeting with bulk upload, full answer

**The answer in four sentences:** The advertiser uploads the file straight to object storage, and an asynchronous job validates, matches and deduplicates it. The job then writes an index from account to segment ids in Redis, fed by Kafka, so an ad request needs one key read. A replaced list loads under a new segment id and goes live through one pointer change, so nobody sees half a list. Opt-outs are checked at request time, so they do not wait for any batch job.

**Clarify:**

Ask these questions first, and give a default for each so that the talk keeps moving.

| Question | Default |
| --- | --- |
| What does the file hold? | One SHA-256 hash of a normalized email or phone number per line. |
| Is membership per account or per profile? | It is per account. The ad server filters profiles by eligibility. |
| How large are the lists, and how many are there? | The average is 1M rows, the maximum is 50M, and 50,000 audiences are active. |
| How fresh must they be? | An average list is live in 10 minutes, and the largest in 1 hour. |
| Can campaigns exclude an audience? | Yes. This matters for failure handling, because a wrong answer then shows an ad to a person who should not see it. |
| Is ad selection in scope? | No. We return audience ids, and the ad server evaluates the targeting rules. |

Confirm one concrete example aloud. If an email and a phone number in the file belong to one account, the audience has one member. If the advertiser then removes the phone number, that account leaves the audience.

**Scale:**

All inputs are assumptions, and the arithmetic matters more than the exact values.

Upload side:

- We assume 2,000 uploads per day at 1M rows, which is 2B rows per day. Divided by 86,400 seconds, that is about 23,000 rows/s on average and about 116,000 rows/s at a 5x peak.
- A row is 64 hex characters and a newline, so it takes 65 bytes. A 50M-row file is 3.25 GB, and a day of uploads is 130 GB.
- With a 40% match rate, the peak is about 46,000 membership writes per second.

Index size:

- 50,000 audiences x 1M rows x 40% gives 20B memberships.
- 20B memberships over 100M accounts gives 200 segment ids per account.
- 200 ids x 4 bytes is 800 bytes. With about 100 bytes of key overhead, that is 900 bytes per account and **90 GB per copy**.
- One primary and one replica need 180 GB per region. Eight primaries hold about 11 GB each, which leaves room for growth and for fast failover.

Read side:

- We assume 30M daily viewers x 2 hours x 4 ad breaks per hour, which is 240M requests per day. That is about 2,800/s on average and 14,000/s at a 5x peak.
- We size for 100,000/s because live events make viewers reach the same ad break together.
- 100,000/s x 800 bytes is 80 MB/s, or 640 Mbit/s across eight shards. Neither the network nor the CPU is a problem.

The numbers lead to one conclusion. The reads are easy once the index is keyed by account. The difficult parts are the bulk writes, correct switching and privacy.

**API:**

```text
Advertiser API (all calls carry the advertiser from the auth token)
POST   /v1/audiences                          {name}                      -> {audience_id}
POST   /v1/audiences/{id}/uploads             {mode: ADD|REMOVE|REPLACE, size, checksum}
         header Idempotency-Key                                            -> {upload_id, signed part URLs}
POST   /v1/uploads/{upload_id}/complete       {part etags}                -> 202 {state: QUEUED}
GET    /v1/uploads/{upload_id}                -> {state, rows_read, rows_total, rows_invalid,
                                                 matched_estimate, error_report}
POST   /v1/audiences/{id}/members:batch       {add: [...], remove: [...]}  up to 10,000 items
DELETE /v1/audiences/{id}

Internal API for the ad server
GetAudiences(account_id) -> {audience_ids: [...], targeting_allowed: bool}
```

- The file never passes through our API servers. The client sends parts straight to object storage with signed URLs, and it can resend one failed part.
- The idempotency key makes a repeated "create upload" call return the same upload.
- `matched_estimate` is rounded, for the privacy reason in the deep dives.

**Data model:**

Control data is small and needs transactions, so it lives in a relational database.

```text
audience(audience_id PK, advertiser_id, name, state, last_job_seq, expires_at)
active_segment(audience_id, region, segment_id, PRIMARY KEY(audience_id, region))
segment(segment_id PK int32, audience_id, state LOADING|ACTIVE|RETIRED, distinct_count, created_at)
upload_job(upload_id PK, audience_id, job_seq, mode, state, segment_id, object_key, checksum,
           idempotency_key, UNIQUE(audience_id, job_seq))
job_chunk(upload_id, chunk_no, byte_start, byte_end, state, rows_read, rows_invalid, rows_matched,
          PRIMARY KEY(upload_id, chunk_no))
targeting_rule(line_item_id, audience_id, kind INCLUDE|EXCLUDE)
```

An **audience** is the object the advertiser sees. A **segment** is one loaded version of it. Only segment ids go into the index.

Membership is large, so its source of truth is a wide-column store such as Cassandra.

```text
membership: partition key (segment_id, bucket), clustering key (account_id, token)
            bucket = hash(account_id) mod 64
token_index: partition key (segment_id, token) -> account_id
identity:    token -> account_id          200M rows x about 100 bytes = 20 GB
```

The `token` is a keyed hash of the uploaded value. We store it because a person can change their email. A later removal that uses the old email still finds the account through `token_index`. If the token is not there, the removal asks the identity store for the account. In both cases it then deletes every row of that account from the segment.

The serving index is in Redis, and it can be rebuilt from the data above.

```text
{p}:seg:<account_id>  -> SET of int32 segment ids      p = hash(account_id) mod 1024
{p}:optout:<account_id> -> 1
{p}:wm                -> last Kafka offset applied for partition p
```

Redis stores a small set of integers as a packed sorted array, which gives the 4 bytes per id used above. The default limit for that form is 512 entries, so we raise it to 2,048 for accounts in many audiences.

**Architecture:**

```text
UPLOAD PATH (asynchronous)

 advertiser --parts--> object storage
     |                      |
     | create, complete     | byte ranges
     v                      v
 +----------+  job   +-------------+  chunks  +---------------------+    +----------+
 | upload   |------->| job         |--------->| chunk workers       |<-->| identity |
 | API      |        | coordinator |          | parse, check, match |    | store    |
 +----------+        +-------------+          +---------------------+    +----------+
     |                 ^    |                            |
     v                 |    | all chunks done            v
 control DB            |    |                     membership store
 (jobs, segments)      |    v                            |
                       |  publisher: scan buckets, count, emit
                       |    |
                       |    v
                       |  Kafka topic, 1024 partitions by account
                       |    |
                       |    v
                       +--index writers (one set per region)
            end markers     |
            acknowledged    v
                          Redis index (per region)
                            ^
LOOKUP PATH (synchronous)   | one round trip
                            |
 ad request --> ad server --+     The ad server also holds the map
                                  active segment -> audience in memory.
```

The upload path runs as follows:

1. The API creates the job and gives it the next `job_seq` of its audience. Jobs of one audience run in that order.
2. The coordinator checks the checksum and splits the file into ranges of about 64 MB, or about 1M rows each. A worker starts after the first newline in its range and reads past the end to finish its last row.
3. Each chunk worker checks the format, computes the token, looks up accounts in batches and writes membership rows. Bad rows go to an error report that holds the row number and the reason only.
4. If more than 20% of rows are invalid, the job fails and the live audience does not change. A wrong column or a file of plain values usually causes this. An ADD job writes to a staging segment first, and its rows join the live segment only after this check passes.
5. When all chunks are done, the publisher scans the 64 buckets. Rows for one account are next to each other, so it counts distinct accounts and emits one message per account.
6. The publisher then sends an end marker to all 1,024 partitions. When every index writer in a region has acknowledged the marker, the load is complete in that region.
7. For a REPLACE job, the coordinator then changes the segment pointer for that region. ADD and REMOVE jobs change the live segment, so they need no pointer change.

The largest file fits the target. One worker handles about 20,000 rows/s, so a 1M-row chunk takes 50 seconds. With 10 workers for one job, 50 chunks take 250 seconds. Publishing 20M members at 100,000/s takes 200 seconds. The total is under 10 minutes, and the target is 1 hour. The fleet needs 6 workers at peak load, and we run 20. The identity store must then serve up to 400,000 lookups per second in batches.

The lookup path has three steps. The ad server sends one pipelined read for the segment set and the opt-out flag. It keeps the ids that appear in its in-memory map of active segments, which also translates them to audience ids. It then evaluates the include and exclude rules of the candidate ads locally.

**Deep dives:**

*1. The direction of the index.* There are three ways to store membership.

| Layout | One ad request | Bulk replace | Verdict |
| --- | --- | --- | --- |
| Account to segment ids | It needs one key read. | It writes one entry per member. | We choose this one. |
| Audience to a set of accounts | It needs one check per candidate audience, across many shards. | It swaps one key. | The fan-out hurts the most frequent operation. |
| Bitmap per audience in ad server memory | It needs no network call. | It ships a new bitmap. | 50,000 bitmaps of 100M bits are 625 GB before compression. |

Compressed bitmaps still help offline, where they answer overlap and reach questions for the campaign planner.

*2. Switching a replaced list as a whole.* Updating 20M account keys takes minutes. If we changed them in place, some viewers would follow the new list and others the old one. The new list therefore loads under a new `segment_id` that no ad server knows, so its entries have no effect. One small pointer change then makes the new segment active. Ad servers refresh the map every 10 seconds, so the switch reaches the whole region in that time.

This design has three more benefits. Rollback means pointing to the old segment, which we keep for 24 hours. Deleting an audience means removing it from the map, and the cleanup runs later. A failed load never touches live data. The cost is temporary space. If half of the daily uploads are replacements, they add 1,000 x 400,000 x 4 bytes, or 1.6 GB for a day.

*3. Retries without wrong data.* Kafka delivers a message at least once, and a paused writer can wake up late. All keys of partition `p` share the hash tag `{p}`, so they live on one Redis node. A short script applies a batch of up to 500 changes and moves the watermark in one atomic step.

```text
apply(p, first_offset, last_offset, ops):
    if last_offset <= wm[p]:  return ALREADY_APPLIED
    if first_offset > wm[p] + 1:  return GAP          # the writer seeks back to wm[p] + 1
    skip ops at or below wm[p], apply the rest with SADD or SREM
    wm[p] = last_offset
```

A late writer holds old offsets, so the script rejects them. The offsets in one partition must be contiguous for this check, so the writer reports the full range that it read, including control records. If a replica takes over and has lost the last writes, it has also lost the matching watermark. The writer sees a gap and replays from the right place. A quiet partition may have no next message, so the writer also reads the watermark after every reconnect.

Membership rows are safe to write twice because their primary key is the same. Progress is safe too, because a worker writes the totals of its chunk once, together with the state DONE. The progress number is a sum over chunks, so a retry never counts a row twice.

*4. Order of adds and removes.* The rule is that the later accepted job wins, by `job_seq`. All changes for one account pass through one partition, so they are applied in publish order. A removal must not wait an hour behind a large replacement. We apply it to the live segment at once. A removal is therefore the one change that does not wait for its turn in `job_seq` order. If the removal was accepted after the replacement, we also apply it to the new segment before the pointer changes. If it was accepted after an ADD job that is still loading, we also apply it to the staging segment before those rows join the live segment. Old segments that we keep for rollback get every removal too. Otherwise a rollback would bring back a person whom the advertiser removed.

*5. Privacy.* A plain hash of an email is still personal data, because anyone can hash a list of guesses.

- We convert each uploaded hash to a keyed hash with a secret from the key service. A leaked table is then useless without the key.
- Raw files are encrypted and deleted after 7 days. Logs never contain row values.
- An audience needs 1,000 matched accounts before use. The count shown is rounded, and we never say which rows matched. Without these rules, an advertiser could add one person and watch the count change.
- The checks also compare a new upload with the advertiser's recent lists. Many lists that differ by one row are a probing attempt.
- Every call checks that the audience belongs to the calling advertiser.

*6. Opt-out.* The account service writes the opt-out flag to each region, and the lookup reads it in the same round trip as the segments. When the flag is set, the lookup returns no audiences and `targeting_allowed: false`. The background job then deletes the memberships. The visible effect depends only on the flag.

**Trade-offs:**

- **Large writes for simple reads:** We write one entry per member so that a read touches one key. Reads run on every ad request and block a viewer, so this is the right side to favor.
- **New segment or difference:** A replacement writes the full list even if only 1% changed. Computing the difference would write less, but it loses the clean switch and the easy rollback. I would add the difference path only if index writes became the bottleneck.
- **Redis or a disk-based store:** At 180 GB per region, memory is affordable and gives stable latency. At ten times the memberships, I would move to a store on flash with a small memory cache.
- **Kafka between the stores:** It absorbs bursts, keeps order per account and feeds each region at its own pace. For a single region with small lists, a plain job queue would be enough.
- **Point lookups or a batch join for matching:** Point lookups give one code path and quick results for small files. A Spark join is cheaper per row for very large files, and it adds a second path to maintain.
- **No local cache of lookups:** One viewer reaches a break about every 15 minutes, so a short cache would rarely help and would delay opt-outs.

**Failure modes and monitoring:**

| Failure | Behavior |
| --- | --- |
| A chunk worker dies | Its lease expires, another worker repeats the chunk, and the same rows are written again without harm. |
| The upload stops halfway | The client resends the missing parts. Abandoned uploads are deleted after 24 hours. |
| The identity store is slow | Workers lower their rate, jobs take longer, and lookups are unaffected. |
| An index writer falls behind | End markers arrive late, so the new segment is not activated. The old list keeps serving. |
| One Redis node dies | A replica takes over in seconds, and the writer replays from its watermark. |
| A region loses the whole index | We load the daily snapshot, which is grouped by account. At 200,000 accounts/s it takes about 500 seconds. Kafka keeps 3 days of messages to fill the gap. The snapshot may miss recent opt-outs, so we reload all opt-out flags from the account service before the region serves again. |
| The lookup times out | The ad server drops every ad that includes or excludes an audience, and it serves the other ads. |
| A bad list goes live | An operator or the advertiser points back to the previous segment. |

The timeout rule deserves a sentence in the interview. An empty answer looks harmless for an include rule, but it breaks an exclude rule. The lookup must therefore return an error that differs from "no audiences".

Metrics and alerts:

- **Lookup:** We track p50, p99 and p99.9 latency, the error rate, the timeout rate and the share of requests with no eligible ad.
- **Upload:** We track the time from "complete" to "active" by file size, the queue age, the invalid row rate and the failed job count.
- **Index:** We track the writer lag per partition in seconds, rejected old batches, memory per shard and ids per account.
- **Match rate:** A sudden drop for one advertiser suggests bad normalization. A drop for all advertisers suggests a fault in the identity store.
- **Correctness:** A daily job samples accounts, compares Redis with the membership store and reports the mismatch rate. A second check uses test accounts in a known audience and measures the full time from upload to lookup.

**Follow-ups:**

1. **Replacing 50M rows:** The new list loads under a hidden segment id. All 1,024 partitions confirm the end marker, and then one pointer changes. Each lookup uses the whole old list or the whole new list. For up to 10 seconds, two ad servers may disagree about which one is active.
2. **Worker crash:** Another worker repeats the chunk. The membership keys make this harmless, and progress is counted per finished chunk.
3. **Upload and removal together:** The job with the higher `job_seq` wins. A removal applies at once to the live segment and to the segments kept for rollback. If it came after a pending replacement, it is applied to that new segment before it goes live. If it came after an ADD job that is still loading, it is applied to the staging segment before those rows join the live segment.
4. **Opt-out speed:** The lookup reads the flag on each request. The delay is the time to copy one small write to each region, which is seconds.
5. **Probing for one person:** We use the minimum size, rounded counts, no row-level match result and a check for nearly identical lists.
6. **One huge file beside many small ones:** Work is scheduled by chunk. Each advertiser has a share, each job has a cap of 10 workers, and small files have their own queue. The Kafka publisher is rate-limited per job, so a large load cannot delay the others.
7. **Store down:** The ad server uses a timeout of about 10 ms and a circuit breaker. It serves ads that have no audience rule, so revenue falls but no exclusion is broken.
8. **Rule-based audiences:** A batch or stream job computes the members of the rule and publishes them as a segment. The index and the lookup stay the same. Rules on fast-changing facts, such as the current title, are evaluated at request time from the request itself.
9. **Live event:** Ad breaks are known in advance or arrive together. Ad servers fetch the segments at a random moment in the minutes before the break and hold them in the session. They read the opt-out flag again at the break. Lookups are also spread evenly, because every key belongs to a different account.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate makes the upload asynchronous, sends the file to object storage, reports progress and picks an index from account to audiences. The candidate gives a sensible size estimate.
- **Senior:** The candidate also handles duplicates, retries and ordering, explains how a replacement goes live as a whole, and raises privacy and opt-out without being asked. The candidate treats exclude rules differently from include rules when a lookup fails.
- **Staff:** The candidate also sets service targets for upload and lookup, plans recovery of a whole region, isolates advertisers from each other and explains when a cheaper design is enough. The candidate shows how rule-based and modeled audiences reuse the same segment contract.

The guide lists AI-prepared templates as a keyword for this row, so a recited answer is a risk. For the Ads data modeling question, it says that candidates were marked down for missing bidding and targeting although nobody asked. Raise the targeting rules yourself, and tie each choice to a number that you and the interviewer agreed on.
