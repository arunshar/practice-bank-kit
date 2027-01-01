# d029: Food reviews with a reward for popular reviews (answer)

**Main idea:** The database stores one row for each user's vote, and every count is derived from those rows. The reward worker checks the rows themselves before it pays, so a wrong counter cannot cause a wrong payment.

**Suggested pacing for 75 minutes:** Spend 7 minutes on questions, 5 on scale, 10 on the API and data model, 13 on the diagram, 30 on deep dives and 10 on failures. One Staff candidate was kept on schema and API questions until about minute 45 and never showed the full design. Draw a small version of the diagram by minute 15, and then answer detailed questions by pointing at it.

**Clarify:**

- Ask whether ratings run from 1 to 5 or from 0 to 5. This answer uses 1 to 5.
- Ask whether users like reviews or vote up and down. One table supports both.
- Ask whether the limit is one review per order and item, or one per user and item. This answer uses order and item.
- Ask whether the author loses the credit when likes fall below 100. This answer keeps the credit.
- Ask how stale a count may be. This answer allows 5 seconds for public counts, and none for the payment check.
- Ask whether the driver payout is in scope. This answer treats it as a separate system at the end.
- Ask for the traffic and the peak. State the assumptions below if there is no answer.

**Scale:**

A day has 86,400 seconds. The 10,000 reviews a day come from the P0 version. Every other input here is an assumption.

| Load | Arithmetic | Average | Peak at 10x |
|---|---|---|---|
| New reviews | 10,000 / 86,400 | 0.12/s | 1.2/s |
| Votes, all treated as writes | 5M / 86,400 | 58/s | 580/s |
| Rating writes (P0, half of 5M) | 2.5M / 86,400 | 29/s | 290/s |
| Rating reads (P0, half of 5M) | 2.5M / 86,400 | 29/s | 290/s |
| Menu views (base) | 20M / 86,400 | 231/s | 2,310/s |
| Item ratings shown at 30 per menu | 20M x 30 / 86,400 | 6,940/s | 69,400/s |

- **An odd point in the P0 numbers:** Millions of rating writes cannot come from 10,000 reviews. Ask whether a user can rate without writing text. If so, ratings need their own table, and a review may refer to a rating.
- **Vote storage:** 5M a day x 365 is about 1.8 billion rows a year if every request creates a new row. At 100 bytes each with indexes, that is about 180 GB a year.
- **Review storage:** 10,000 x 365 x 1 KB is about 3.7 GB a year.
- **Photos:** 30% of reviews with 2 photos of 3 MB gives 10,000 x 0.3 x 2 x 3 MB = 18 GB a day.
- **Videos:** 5% of reviews with one 30 MB video gives 500 x 30 MB = 15 GB a day. Media totals 33 GB a day, or about 12 TB a year.
- **Conclusion:** One PostgreSQL primary with replicas can carry these writes. The hard parts are the hot keys, the read volume and the exact payment. The first version does not need sharding.

**API:**

```
POST   /v1/media/uploads           {content_type, bytes}        -> {media_id, upload_form}
POST   /v1/orders/{order_id}/items/{item_id}/review
                                   {rating, text, media_ids[]}  -> 201 {review_id, status: "pending"}
PATCH  /v1/reviews/{review_id}     {rating?, text?, media_ids?} -> 200 {status}
GET    /v1/items/{item_id}/reviews?sort=top|newest&limit=5&cursor=...
                                   -> {reviews: [{..., likes, my_vote}], next_cursor}
GET    /v1/items/ratings?ids=1,2,3 -> [{item_id, mean, review_count}]
PUT    /v1/reviews/{review_id}/vote {value: 1 | 0 | -1, if_version} -> {value, version}
```

- The vote call sets a final state, so repeating it is safe. A "toggle" call would undo the like on a retry.
- `if_version` stops an old delayed retry from replacing a newer choice. The server returns 409 with the current state.
- A repeated review call hits the unique key and returns the existing review.
- The user ID always comes from the session. The request body never supplies it.
- The review service asks the order service whether this user completed the order and whether it contained the item.

**Data model:**

```sql
reviews(review_id PK, item_id, user_id, order_id,
        rating SMALLINT CHECK (rating BETWEEN 1 AND 5),
        body, status, created_at,            -- pending | visible | rejected | removed
        UNIQUE (order_id, item_id))          -- P0: UNIQUE (user_id, item_id)
review_revisions(revision_id PK, review_id, rating, body, status, created_at)
                                             -- an edit that waits for approval
review_media(media_id PK, review_id, object_key, type, bytes, status)
item_rating_agg(item_id PK, rating_total, review_count, version)

review_votes(review_id, user_id, value, is_counted, version, updated_at,
             PRIMARY KEY (review_id, user_id))
review_counts(review_id PK, item_id, is_visible, up_count, down_count, version)

outbox(event_id PK, review_id, type, payload, created_at)
processed_events(event_id PK, processed_at)
rewards_granted(review_id PK, author_id, amount, status, granted_at)
                                             -- pending | held | paid | rejected
```

- `review_votes` holds a voter and a choice. It never copies the author, the text or the rating.
- The primary key on `(review_id, user_id)` enforces one vote per person. It also finds all votes for one review with an index range read, so there is no full scan.
- `review_revisions` holds an edit until it is approved. The `reviews` row keeps the public text and rating, so readers see the old version until then.
- `is_counted` lets the fraud system exclude a vote and keep the row for audit.
- Two indexes match the two sort orders. They are `reviews(item_id, created_at DESC, review_id DESC)` for visible rows and `review_counts(item_id, up_count DESC, review_id DESC)` for visible rows.

| Data | Store | Reason |
|---|---|---|
| Reviews, item totals, rewards | PostgreSQL | They need unique keys and transactions, and the volume is small. |
| Votes, outbox | PostgreSQL first | A vote and its event must commit together. |
| Votes at far larger scale | A key-value store such as DynamoDB | Partition key `review_id` and sort key `user_id` fit the access pattern. Its change stream can replace the outbox. One viral review would then need write sharding. |
| Hot counts and ratings | Redis | The data is small, is read often and can be rebuilt. |
| Photos and video | Object storage behind a CDN | Large files do not belong in the database. |

**Architecture:**

```
                       +--> CDN --> public media bucket
 client --> gateway ---+
   |                   +--> read API ----> Redis --(miss)--> PostgreSQL replica
   |                   |
   |                   +--> review API --> PostgreSQL [reviews + outbox]
   |                   |
   |                   +--> vote API ----> PostgreSQL [review_votes + outbox]
   |
   +--(signed upload)--> quarantine bucket --> scan, resize, moderate --> public bucket

 outbox --> relay --> Kafka
                       |--> moderation worker --> [reviews.status + item_rating_agg + review_counts] --> Redis
                       |--> count worker ------> [review_counts + processed_events] --> Redis
                                                        |
                                              count is at least 100
                                                        v
                                  reward worker --> [rewards_granted + outbox]
                                                        v
                                  credit worker --> credit ledger (key = reward:<review_id>)

 nightly jobs: repair totals, find missed rewards, compare grants with the ledger
```

This table says which stores each operation changes.

| Operation | Before the response | After the response |
|---|---|---|
| Create a review | `reviews`, `review_media`, `outbox` | Moderation changes `reviews.status`, `item_rating_agg`, `review_counts.is_visible` and Redis. |
| Edit a review | `review_revisions`, `outbox` | Approval changes `reviews`, `item_rating_agg` and Redis. |
| Vote | `review_votes`, `outbox` | The worker changes `review_counts`, `processed_events` and Redis. |
| Pay the reward | Not applicable | `rewards_granted`, `outbox` and then the credit ledger change. |
| Read a rating or a list | None | A cache miss fills Redis. |

**Deep dives:**

**1. Saving a vote:** The service first checks that the review is visible and that the voter is not its author. It then saves the vote and its event in one transaction, and it confirms only after the commit.

```sql
BEGIN;
INSERT INTO review_votes (review_id, user_id, value, is_counted, version)
  VALUES (:r, :u, 0, true, 0) ON CONFLICT DO NOTHING;
SELECT value, version, is_counted FROM review_votes
  WHERE review_id = :r AND user_id = :u FOR UPDATE;
-- If the value equals :new, commit and return. Nothing changes.
-- If :if_version is out of date, roll back and return 409.
UPDATE review_votes SET value = :new, version = version + 1, updated_at = now()
  WHERE review_id = :r AND user_id = :u;
-- The changes in :deltas are all zero when is_counted is false.
INSERT INTO outbox (event_id, review_id, type, payload)
  VALUES (:uuid, :r, 'vote_changed', :deltas);
COMMIT;
```

The row lock puts two changes by the same user in order. Different users lock different rows, so a viral review does not create a queue here. The changes follow from the old and new values:

- `net change = new - old`
- `up change = (new == 1) - (old == 1)`
- `down change = (new == -1) - (old == -1)`

A switch from up to down gives a net change of -2, an up change of -1 and a down change of +1. A repeat gives zero for all three. A vote that the fraud system excluded also gives zero, because its value already left the totals. Without this rule, removing an excluded like would subtract it twice.

**2. Keeping the counts:** The outbox relay may send an event twice, so the count worker must detect repeats. For each batch, one transaction does three things:

1. It inserts the event IDs into `processed_events` and keeps only the IDs that were new.
2. It adds up the changes from those new events for each review.
3. It updates each `review_counts` row once and raises its version.

Kafka is partitioned by `review_id`, so one worker handles a given review at a time. With a one-second window, 500 votes a second on one review become one counter update a second. The 500 vote rows are still written, because each vote must be saved. Batching reduces only the work on the total.

**3. Redis and eviction:** The direct answer to the command question is `INCRBY review:<id>:score <delta>`.

- The command takes O(1) time and accepts negative changes.
- It treats a missing key as zero. If the key was evicted at 5,000, the next like would create a counter that says 1.
- It does not recognize a repeated request, and it cannot commit together with PostgreSQL.

This design avoids those problems by writing the full count with its version. A short Lua script replaces the cached value only when the new version is higher. Repeated or late cache writes then do no harm. On a miss, the reader loads `review_counts` and uses the same script. A slow reader can still put back an old value after an eviction, so each key also gets a TTL of about 60 seconds with some random variation.

The eviction policy is `allkeys-lfu`, because popular items should stay in memory. An evicted counter loses nothing, since the database has every confirmed vote. If Redis held the only copy, an eviction would lose those votes for good. The `noeviction` setting would refuse new writes at the memory limit, and it still would not make the data durable.

**4. Paying exactly once:** The count worker tells the reward worker when a count is at least 100. That message is only a hint. The reward worker then runs this transaction:

```sql
BEGIN;
SELECT user_id AS author_id FROM reviews
  WHERE review_id = :r AND status = 'visible' FOR SHARE;
-- Stop here if no row came back.
SELECT count(*) FROM (
  SELECT 1 FROM review_votes
  WHERE review_id = :r AND value = 1 AND is_counted LIMIT 100) t;
-- Stop here if the result is below 100.
INSERT INTO rewards_granted (review_id, author_id, amount, status, granted_at)
  VALUES (:r, :author, :amount, 'pending', now())
  ON CONFLICT (review_id) DO NOTHING;
-- Add the 'credit_requested' outbox event only if a row was inserted.
COMMIT;
```

- The check reads real vote rows, so a counter that is too high cannot trigger a payment.
- It stops after 100 matches. A partial index on `review_id` for counted upvotes keeps it cheap.
- The primary key on `review_id` allows one grant, even with two workers or a second crossing.
- The credit worker sends `reward:<review_id>` as the idempotency key. The ledger keeps that key under a unique constraint, so a retry after a timeout returns the first result.
- Delivery is at least once, and the effect happens once because each step refuses repeats. Say this clearly, because no queue alone can promise exactly one payment across two systems.
- A nightly job finds visible reviews with 100 likes and no grant. This covers a lost hint.

A review can reach 100 and drop to 99 before the check runs. This design does not pay in that case, and the author qualifies again at the next 100. If the product wants every crossing paid, record the crossing inside the vote transaction. That choice locks one counter row per review and slows votes on viral reviews.

**5. Item ratings:** A new review does not change the rating when it is submitted. The rating changes when moderation makes the review visible.

```sql
BEGIN;
UPDATE reviews SET status = 'visible'
  WHERE review_id = :r AND status = 'pending' RETURNING item_id, rating;
-- Only if a row came back:
UPDATE item_rating_agg
  SET rating_total = rating_total + :rating, review_count = review_count + 1,
      version = version + 1
  WHERE item_id = :item;
COMMIT;
```

The same transaction sets `is_visible` in `review_counts`, so the review can appear in the sorted list. The status condition lets the change apply only once, so a repeated moderation event is harmless. The approval step first creates the `item_rating_agg` and `review_counts` rows if they are missing. Removing a review subtracts its rating, and an approved edit adds `new - old`. The system stores the total and the count, because an average alone cannot be updated exactly.

This direct update is enough for thousands of reviews. For example, 5,000 reviews in one hour is 1.4 updates a second on one row. If one item passes about 100 updates a second, switch it to a stream worker that combines changes in one-second windows, as the vote counts do. The 100 figure is a planning guess, so measure it with a load test.

**6. Lists and paging:** The first page asks for five reviews. The next page uses a cursor with the last sort value and review ID:

```sql
WHERE item_id = :i AND is_visible AND (up_count, review_id) < (:last_count, :last_id)
ORDER BY up_count DESC, review_id DESC LIMIT 5
```

The review ID breaks ties, so equal counts do not hide a row. This method also avoids the growing cost of `OFFSET`. Like counts can move between pages, so a review may appear twice or be missed. The client removes repeats by ID, and "newest" is the stable order. Redis caches the review IDs of the first page of each sort for about 30 seconds, so the order may be that old. The read API takes the like counts from the count cache in deep dive 3, so the counts normally stay within the 5-second limit. One extra lookup by key fetches the viewer's own votes, so `my_vote` never goes into the shared cache. This lookup goes to the primary database, because a replica can lag and miss a vote that was just saved.

**7. Media and moderation:**

1. The API returns a signed upload form that limits the size and type. The file goes straight to a private quarantine bucket.
2. A worker checks the real file type, removes location metadata, scans the file, and makes thumbnails or video versions.
3. Automatic checks score the text and media for spam and unsafe content. Clear passes become visible, clear failures are rejected, and the rest go to a human queue.
4. Approved files move to the public bucket under a name that never changes, so the CDN can cache them for a long time.

If people check 5% of 10,000 reviews at one minute each, that is 500 minutes a day, or about 8 hours of work.

**8. Fake likes:** Rate limits apply per user and per device. A fraud job looks for new accounts, shared IP addresses and groups that always like the same authors. It locks the vote row, sets `is_counted` to false and emits the matching change event in one transaction. Risky grants start as `held` and wait for a person. This check matters most between 80 and 120 likes, where a fake like can create money.

**Trade-offs:**

| Decision | Choice | Alternative | When the alternative wins |
|---|---|---|---|
| Save a vote | Database first, then confirm | Redis first, save later | Losing some votes is acceptable and no money depends on them. |
| Cache value | Full count with a version | `INCRBY` with changes | The count needs no repair, and a small error is fine. |
| Item rating update | In the approval transaction | Stream with windows | One item gets more writes than one row can take. |
| Reward check | Read vote rows | Trust the counter | The reward has no cash value, such as a badge. |
| Moderation | Before publishing | After publishing | Speed matters more, and the authors are trusted. |
| Vote store | PostgreSQL | DynamoDB | Votes outgrow one primary. If a review, its votes and its totals must stay in one transaction, shard PostgreSQL by `item_id` first. The vote row and the vote request then need an `item_id`. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Redis is down | More reads reach the database | Combine identical requests, use replicas, and serve pages without counts if needed. |
| A hot key expires | Many readers miss at once | One request refills the key, and the others get the old value briefly. |
| The relay or Kafka stops | Counts and rewards are late | Votes still commit. The outbox holds the events until the relay returns. |
| The count worker crashes | The batch runs again | `processed_events` ignores the events that were already applied. |
| The credit call times out | The result is unknown | Retry with the same key. |
| The moderation service is down | Reviews stay pending | Alert on queue age. Never publish unchecked media by default. |
| Totals drift | A wrong count is shown | The nightly job repairs the row and raises its version. |

The repair job needs care. A fresh count of vote rows already includes votes whose events are still waiting, so a simple overwrite would count them twice. In one repeatable-read transaction, the job locks the count row, counts the votes and subtracts the waiting outbox events that are missing from `processed_events`. It retries if the row changed. Both event tables keep rows for 7 days, which is longer than Kafka keeps its messages.

Watch these measures:

- the p99 latency for each endpoint, and the cache hit rate
- the age of the oldest outbox event, and the Kafka lag in seconds
- the difference between stored totals and recomputed totals
- the age of the oldest pending review and the oldest unpaid grant
- the number of grants compared with the number of ledger credits, where any mismatch raises an alert
- the credit paid per hour, with a limit that pauses payments for review

**Follow-ups:**

1. **Repeated like:** The unique vote row does not change, so no event is created. If a worker sees one event twice, `processed_events` stops the second use. A wrong display count is repaired later, and the payment check never uses it.
2. **Rating during moderation:** The public sees the old mean and count. The author sees the review with a "waiting for approval" banner.
3. **Rating that resists spam:** Give each author a weight from account age, order history and fraud signals. Compute `sum(weight x rating) / sum(weight)` in a batch job. For ratings 5, 5 and 1 with weights 0.1, 0.1 and 1.0, the result is 2.0 / 1.2 = 1.67, while the plain mean is 3.67. For a personal version, compute this for a small number of taste groups, because one result per viewer and item is too much data. Leave out authors that the viewer blocked. Tell the user that the score is weighted.
4. **Fresh totals during a burst:** Combine changes in one-second windows. If lag grows, make the windows longer and accept older counts. The reward check stays exact.
5. **Photos at scale:** Clients upload directly to object storage, workers make several sizes, and the CDN serves them. Move rarely viewed originals to cheaper storage.
6. **P0 paging:** Use a cursor on the sort value and review ID with a matching index, as deep dive 6 shows.
7. **P0 rating change:** A review changes the total and count when it becomes visible. A vote on that review never changes the item rating.
8. **P0 Redis questions:** Deep dive 3 covers the command, the paths, the eviction policy and the lost counter.
9. **P0 database questions:** The data model covers the store for each table and the lookup by review. Deep dive 2 covers the counter writes that remain.
10. **Upvotes and downvotes:** The schema already supports them. The reward counts rows with `value = 1`.
11. **Driver payout:** Save each finished delivery in `delivery_events(driver_id, order_id, completed_at, payment_due)`, with one row per order. At the month's end, freeze the period, add up each driver's rows and create one payout with the key `(driver_id, month)`. Late records go into the next month as adjustments. The credit worker's retry rule applies here too, and d030 uses the same idea. Keep this system separate from reviews, because it has different owners and audit rules.

**Practice plan:** The source suggests these timed drills.

1. In 5 minutes, draw two paths. The first goes from the client through the API to the review database and Kafka, and then to the aggregation worker, Redis and the display API. The second goes from the like service to the counter, the threshold worker and the rewards service.
2. In 15 minutes, code the vote change. Test a repeated request, a switch from up to down, and the separate up and down counts. Then delete the cached counter and rebuild it from saved data.
3. In 10 minutes, draw the P0 paths for reviews, votes and ratings. Turn the daily volumes into average rates, split the rating load in half, and list the peak assumptions that you must still confirm.
4. Review cache-aside reads for busy item ratings. Also prepare the media and moderation path, because some interviewers go there and skip the reward.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate produces a working API and schema, a unique key for votes, a cached mean rating and direct uploads. With a hint, they see that a repeated request must not pay twice.
- **Senior:** The candidate treats counters as derived data without being told. They use an outbox, handle repeated events, explain the evicted counter and make the ledger call safe to retry. They turn daily volumes into rates and notice that the load is modest.
- **Staff:** The candidate also controls the time and shows the full design despite early detailed questions. They challenge the P0 rating volume, settle the policy for unlikes and fraud, avoid systems that the load does not need, and name the measurement that would change each choice. They cover repair, spending limits and ownership across the review, payment and trust teams.
