# h058: Design a waitlist for listings, design answer

**Main idea:** Keep one small row for each guest and listing, stored by listing. When the booking service reports that nights opened or got cheaper, read the rows of that one listing, match them against the change, and send a message to every match in the order of joining. A message promises nothing. The booking service decides who gets the stay.

**Plan for 45 minutes:** Spend 5 minutes on scope, 4 on arithmetic, 4 on the API, 6 on the schema, and 7 on the diagram and main flow. Use 14 minutes for deep dives, and keep 5 for failures and questions. Practice the schema and the fan-out path until you can sketch both in under 5 minutes.

**Lead the talk:** The interviewer asks whether you want to cover anything else. Prepare a list: the switch to a batch job, the booking race, the popular listing, monitoring and abuse, and exclusive offers as an extension.

**Clarify:**

| Question | Choice here |
|---|---|
| Does a booking service with an availability stream already exist? | Yes. I confirm this first, because it removes booking and payment from the scope. |
| What do the criteria hold? | A date window, a shortest stay, a highest price per night and the number of guests |
| Do we notify everyone who matches, or one guest at a time? | Everyone who matches, which the source states. One at a time is an extension. |
| What does priority mean? | First come, first served by the time of joining |
| How fast must the messages go out? | In less than a minute after the change |
| Can one guest join the same listing twice? | No. The second call updates the criteria. |
| Does a message reserve the stay? | No |

**Requirements:** A guest can join, leave and see their entries. A change in availability reaches every matching guest within 60 seconds, measured up to the handoff to the notification platform. A repeated join or a repeated event has no extra effect. Rows that are no longer useful disappear by themselves.

**Scale:**

The source gives tens of millions of rows, rows that live for weeks, and the limit of one minute. The other inputs are my assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Active rows | given as tens of millions | 30 million |
| Joins | 30 million / 42 days of average life | 714,000 per day, or 8 per second |
| Storage | 30 million x 500 bytes with indexes | 15 GB, or 45 GB with three copies |
| Rows for one listing | 30 million / 3 million listings with a waitlist | 10 on average |
| Changes in availability or price | 5 million per day / 86,400 | 58 per second |
| Changes that open nights or lower a price | 20% of 5 million | 1 million per day, or 12 per second |
| Changes on a listing with a waitlist | 30% of 1 million | 300,000 per day, or 3.5 per second |
| Rows read for matching | 300,000 x 10 | 3 million per day, or 35 per second |
| Messages | 300,000 x 2 matches x 1.5 channels | 900,000 per day, or 10 per second |

**Storm case:** Suppose bad weather causes 50,000 cancellations in 10 minutes. That is 83 changes per second, and about 25 per second have a waitlist. With 2 matches each, 50 guests per second are notified.

**What the numbers say:** The average load is small, and 15 GB fits on one relational primary with replicas. One very popular listing is the hard case, because a single change can match tens of thousands of rows.

**API:**

The two reported calls map to one address, because the pair of user and listing names the entry. Guest calls take the user from the login session and never from the body.

```text
join_waitlist
PUT    /v1/listings/{listing_id}/waitlist/me
       { first_night, last_night, min_nights, max_price_per_night, guests }
       201 { entry_id, created_at, expires_at }   new entry
       200 { the same entry }                     it existed, and the criteria are replaced
       409 BOOKABLE_NOW                           a matching stay is free, so go to booking
       422 INVALID_CRITERIA                       for example a window above 90 nights

leave_waitlist
DELETE /v1/listings/{listing_id}/waitlist/me     204, also when no entry exists

GET    /v1/me/waitlist-entries?cursor=           entries with their current match status
```

- **Why PUT:** PUT on a fixed address is idempotent by definition. A retry after a timeout cannot create a second row, and no extra key is needed.
- **Limits:** A guest can have 50 active entries, and joins are rate limited.

**Event from the booking service:**

```text
AvailabilityChanged { event_id, listing_id, version, occurred_at,
                      nights: [{ date, was_open, is_open, old_price, new_price }] }
```

The log is partitioned by `listing_id`, so the changes of one listing arrive in order.

**Data model:**

Nights are dates in the listing's local calendar. All timestamps are in UTC.

```sql
CREATE TABLE waitlist_entry (
  listing_id     BIGINT NOT NULL,
  user_id        BIGINT NOT NULL,
  entry_id       BIGINT NOT NULL,
  criteria       JSONB NOT NULL,       -- window, shortest stay, price limit, guests
  created_at     TIMESTAMPTZ NOT NULL, -- server clock, kept when the criteria change
  expires_at     TIMESTAMPTZ NOT NULL, -- the TTL of the row
  PRIMARY KEY (listing_id, user_id)    -- the natural key blocks duplicates
) PARTITION BY HASH (listing_id);

-- read the line of one listing in order
CREATE INDEX ON waitlist_entry (listing_id, created_at, entry_id);
-- list or delete all entries of one guest
CREATE INDEX ON waitlist_entry (user_id);

CREATE TABLE fanout_job (              -- one row per change that needs messages
  event_id     BIGINT PRIMARY KEY,
  listing_id   BIGINT NOT NULL,
  up_to_version BIGINT NOT NULL,       -- last listing version that this job covers
  mode         TEXT NOT NULL,          -- LOOP or BATCH
  cursor       TEXT,                   -- last (created_at, entry_id) that is done
  status       TEXT NOT NULL           -- RUNNING, DONE, STOPPED
);

CREATE TABLE fanout_chunk (            -- used only in BATCH mode
  event_id     BIGINT NOT NULL,
  chunk_no     INT NOT NULL,
  first_key    TEXT NOT NULL,          -- range of (created_at, entry_id)
  last_key     TEXT NOT NULL,
  status       TEXT NOT NULL,          -- READY, LEASED, DONE
  leased_until TIMESTAMPTZ,
  PRIMARY KEY (event_id, chunk_no)
);
```

- **Partition by listing:** One change reads one partition and never the whole table.
- **Index by user:** The source asks for it so that leaving is cheap. With the pair as the primary key, leaving is already a direct delete. The index still serves the guest's own list and the removal of an account.
- **Criteria as JSON:** The matcher always reads the whole line of a listing, so the database does not need to search inside the criteria. New criteria need no schema change.
- **Cheap storage:** A row is about 300 bytes plus indexes. An hourly job deletes expired rows in small groups. In a key-value store such as DynamoDB, the same keys work, and its built-in expiry removes the rows without a job. I would move there if the table grew 10 times.
- **Has a waitlist:** The service keeps a small set of listing IDs with at least one entry. Most changes stop at this set.

**Architecture:**

```text
 Guest app                         Booking service (exists already)
    |  join, leave, list               |                     ^
    v                                  | AvailabilityChanged | book
 +--------------+                      v                     |
 | Waitlist API |            +--------------------+          |
 +------+-------+            | Event log, by      |          |
        |                    | listing_id         |          |
        v                    +---------+----------+          |
 +----------------+                    v                     |
 | waitlist_entry |  read one +--------------------+         |
 | by listing_id  |<----------| Matcher            |         |
 +----------------+ partition | old and new match  |         |
                              +----+----------+----+         |
                up to 10,000       |          |  more        |
                matches            v          v              |
                              +--------+  +-----------------+|
                              | Loop   |  | Batch fan-out:  ||
                              |        |  | chunks, workers ||
                              +----+---+  +--------+--------+|
                                   v               v         |
                              +--------------------------+   |
                              | Notification platform    |---+-> guest
                              | push, email, in-app      |   opens the link
                              +--------------------------+
```

**Main flow:**

1. A cancellation frees nights. The booking service writes `AvailabilityChanged` to the log in the same transaction as its own change, for example through an outbox table.
2. The matcher drops the event when no night opened and no price fell, or when the listing has no waitlist.
3. It reads the listing's calendar for the dates around the change, and then the entries of that listing in the order of joining.
4. For each entry, it checks whether the criteria match after the change and did not match before it.
5. It hands each match to the notification platform with the key `(event_id, entry_id)`. A repeated event gives the same keys, so nobody gets a second message.
6. The message links to the normal booking page with the dates filled in. It says that the stay is not reserved.
7. When a guest books, the service removes that guest's entry and stops any fan-out that is still running for those nights.

**Deep dives:**

### 1. Matching

An entry asks for at least `min_nights` nights in a row, inside its window, each open and at or below its price limit. The matcher walks over the nights of the window and keeps the length of the current run. It does this twice, once with the old calendar and once with the new one.

Comparing old and new has two effects. A guest who already matched gets no second message after a small price change. A guest whose price limit is now met does get one, although no night changed from closed to open.

A window has at most 90 nights, so 100,000 entries need at most 2 x 90 x 100,000 = 18 million small steps. I expect a few seconds in Python and less than one second in a compiled language. The matcher can also skip every entry whose window does not touch a changed night.

**A quick change back:** A host may open and close a night within seconds. The matcher waits 5 seconds and merges the changes of one listing before it matches. This uses a small part of the 60 seconds. Before any message goes out, the merged change is saved as one `fanout_job` row with the ID of its last event and the version that it covers. A repeated event with an older or equal version finds that row. The worker then continues the job if it is unfinished, and it skips the event otherwise.

### 2. From a loop to a batch job (the reported senior signal)

The simple version is a loop. It reads the matches in order and hands each one to the notification platform.

Assume that one handoff takes 5 ms. Then 10,000 matches take 50 seconds, which is almost the whole minute. The source names the same number, about 10,000, as the point for a separate batch job. The arithmetic gives the reason, and I would say it aloud.

| | Loop | Batch job |
|---|---|---|
| Used for | Up to 10,000 matches, which is nearly every change | More than that |
| Work | One worker, one pass | Chunks of 500 entries that many workers share |
| Restart | Start again, and the keys block duplicates | Continue with the chunks that are not done |
| Order | Exact order of joining at the handoff | Exact between rounds of chunks, and mixed inside one round |
| Time for 50,000 matches | 250 seconds, which is too slow | 25 seconds with 10 workers |

The batch time comes from 50,000 / 500 = 100 chunks. Each chunk takes 500 x 5 ms = 2.5 seconds. Ten workers need 10 rounds, or 25 seconds. A new round starts when the last one is done, so a guest is never more than one round, or 5,000 places, out of order.

The batch job runs on its own workers and its own queue. A change on a famous listing then cannot delay the messages for a small one. The handoff can also send 100 guests in one call, which moves the switch point higher. I would measure it and keep the number in configuration.

**Stop early:** Before each chunk, the worker reads the calendar once. If the nights are booked, the job stops, because nobody needs a message about a stay that is gone. I would confirm this with the interviewer, since the requirement says that all matches are notified.

### 3. Fan-out on write or on read (the reported trade-off)

| | On write: send when the change happens | On read: check when the guest opens the app |
|---|---|---|
| Delay | Seconds | Until the guest looks, which can be days |
| Cost | One message for each match, about 900,000 per day here | No messages, but each visit checks the guest's entries |
| Load | Spikes on popular listings | Smooth, and it follows the traffic |
| Stale results | A message can arrive after the stay is booked | The page shows the current state |

I choose sending on write, because the limit is one minute and nights sell quickly. I also compute the match status when the guest opens the waitlist page. That page corrects any message that has become stale. The requirement says that all matches are notified, so the batch path sends to all of them. For a very long line, I would ask whether only the first few thousand should get a message while the others see the change on the page. That mix limits both the cost and the disappointment.

### 4. Two guests press the booking button (the most common deep dive)

The waitlist does not decide this race. It only sends people to the booking service. That service uses optimistic concurrency, which means that it takes no lock while the guest reads the page. It checks at the end that nothing has changed.

```sql
-- one transaction for all nights of the stay
UPDATE night_inventory
   SET available = available - 1, version = version + 1
 WHERE listing_id = :listing AND night BETWEEN :first AND :last
   AND available > 0 AND version = ANY(:versions_seen_for_each_night);
-- commit only when the number of changed rows equals the number of nights
```

The test `available > 0` already prevents a double booking. The version also catches a price that changed while the guest was reading. The check must compare each night with its own version, so real code joins the nights with the versions that the page has read. If any night is missing from the result, the transaction rolls back and the guest gets `409 STAY_TAKEN`. The app says that the stay is gone and that the guest is still on the waitlist.

- **Why no lock:** Suppose that 10,000 guests get a message and 5% press the button within a minute. That is about 8 attempts per second on a few rows. One attempt wins, and each failed one costs a single cheap update.
- **When I would hold the nights:** Payment can take minutes. The booking service therefore places a short checkout hold when the guest starts to pay. The hold is a normal booking feature, and the waitlist does not need to know about it.
- **After a win:** The booking event closes the winner's entry. If the winner cancels, a new `AvailabilityChanged` event starts the process again.

### 5. Joining, leaving and repeated calls

- **Repeated join:** The insert uses `ON CONFLICT (listing_id, user_id) DO UPDATE SET criteria = ...` and leaves `created_at` alone. Two calls at the same moment give one row.
- **Join during an opening:** The API checks the calendar, writes the row, and checks the calendar again. If a matching stay became free in between, the guest gets `BOOKABLE_NOW` and the row stays.
- **Leave during a fan-out:** The worker checks that the entry still exists when it reads the chunk. A message that was handed off a moment earlier can still arrive.
- **Expiry:** `expires_at` is the last night of the window or 90 days after joining, whichever comes first. Every read filters on it, so a late cleanup job cannot cause a wrong message.

### 6. One very popular listing

Suppose 100,000 people wait for one listing during a major event.

- **Reading:** The line is about 30 MB. The matcher reads it in pages of 5,000 rows, in index order.
- **Sending:** This is the batch path of deep dive 2. If all 100,000 people match, there are 200 chunks. Twenty workers need 10 rounds, or 25 seconds. The job stops early when the nights are booked.
- **Clicks:** The booking page gets a burst of visits for one listing. It should read from a cache, and only the final booking step touches the inventory rows.
- **Expectations:** Guests learn at the time of joining that the line is long. The app suggests similar listings that are free.

### 7. Extension: one exclusive offer at a time

The reported version tells everyone at once, so the fastest guest wins. If the interviewer pushes on fairness, I offer this extension. The booking system holds the nights for one guest, and the next guest hears nothing until that offer ends. Priority then comes from the order of the holds, and late messages cannot break it.

| Approach | Strength | Weakness |
|---|---|---|
| Tell everyone (reported) | It is simple, and the nights fill fast | The order of joining means little, and most guests are disappointed |
| One exclusive offer | The order is real, and the guest has time to decide | Nights can sit idle while a guest ignores the message |
| Waves of guests | It is a middle path and needs no hold | The order is only approximate inside a wave |

**Extra calls to the booking system:**

```text
claimOpening(opening_id, until)       -> keeps opened nights off public sale
releaseOpening(opening_id)            -> puts unheld nights on public sale
placeHold(key=offer_id, listing_id, stay, user_id, expires_at)
                                      -> HELD hold_id, or CONFLICT
releaseHold(hold_id)                  -> RELEASED, BOOKED, or CHECKOUT_UNTIL t
```

**Extra tables:** Each entry now names one exact stay and has a status, and a `tier` column can rank some guests first.

```sql
CREATE TABLE waitlist_line (        -- one row per listing, used as the lock
  listing_id   BIGINT PRIMARY KEY,
  active_count INT NOT NULL
);

CREATE TABLE opening (
  opening_id     BIGINT PRIMARY KEY,   -- comes from the booking event
  listing_id     BIGINT NOT NULL,
  start_night    DATE NOT NULL,
  end_night      DATE NOT NULL,        -- exclusive
  window_ends_at TIMESTAMPTZ NOT NULL,
  status         TEXT NOT NULL         -- OPEN, RELEASED
);

CREATE TABLE offer (
  offer_id   BIGINT PRIMARY KEY,
  opening_id BIGINT NOT NULL,
  entry_id   BIGINT NOT NULL,
  hold_id    BIGINT,
  status     TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  UNIQUE (opening_id, entry_id)
);
CREATE UNIQUE INDEX ON offer (entry_id)
  WHERE status IN ('PLACING','ACTIVE');
CREATE INDEX ON offer (status, expires_at);
```

**States:**

```text
Entry:  WAITING -> OFFERED -> BOOKED
           ^          |
           +----------+  decline, expiry, or failed hold
        WAITING -> PAUSED     after two missed offers in a row
        any live state -> LEFT (guest leaves) or LAPSED (check-in passed)

Offer:  PLACING -> ACTIVE -> BOOKED | DECLINED | EXPIRED
        PLACING -> FAILED     the booking system refused the hold
```

**Picking guests in order:** The worker walks the line from the front and keeps a set of nights that are already spoken for.

```text
allocate(listing):
  nights = booking.getNights(...)            # read before taking the lock
  lock waitlist_line for listing
  open_nights = nights of all OPEN openings on this listing
  reserved = nights of all live offers on this listing
  for entry in WAITING order by tier desc, joined_at, entry_id:
    opening = oldest OPEN opening that the stay touches
              and that has not yet made this entry an offer
    skip if there is no such opening
    skip if any night is booked, blocked by the host,
         or held by a checkout outside the waitlist
    if the stay overlaps reserved:
        add its nights to reserved         # a higher guest still needs them
    else:
        insert offer(PLACING) for opening, set entry OFFERED
        add its nights to reserved
    stop early when every open night is in reserved
```

A night held by a live waitlist offer counts as reserved and not as booked. If B were skipped because A holds night 12, B's other nights would not be reserved, and C could pass B.

**Example:** Guests A, B, C and D want nights 10 to 12, 12 to 14, 14 to 15, and 16 to 17. All of these nights open together. A and D get offers. B is blocked by A on night 12, and B's nights become reserved, so C must wait too.

**The cost of strict order:** Nights 13 to 15 stay idle while A decides. A looser rule would offer C the stay now, but C could then block B after A declines. The prompt asks for priority order, so I choose the strict rule and cap the idle time.

**Several openings:** An offer under one opening can block a guest who matches another. The allocator therefore walks the line once for all `OPEN` openings together, and it runs again whenever any offer ends. A separate walk for each opening would forget the reserved nights of the other walks, and it could break priority order.

**Time limits:** An offer and the whole waitlist period are both limited. The limits depend on how soon the first opened night is.

| Time until the first night | Offer length | Whole period | Most offers in a row |
|---|---|---|---|
| More than 14 days | 4 hours | 12 hours | 3 |
| 2 to 14 days | 1 hour | 6 hours | 6 |
| Less than 2 days | 15 minutes | 1 hour | 4 |

A decline frees the nights at once, so more guests may be reached when people answer quickly. When the period ends, `releaseOpening` puts the nights on public sale. The remaining matching guests then get an alert that clearly says the stay is not reserved. It goes out in waves of 20 every 5 minutes, and it stops when the nights are booked.

**Races in this version:**

- **Search takes the nights first:** The booking system keeps the opened nights off public sale for 2 minutes, in the same transaction as the cancellation. If the waitlist service is down, the protection ends by itself and the nights go on sale.
- **Payment at the deadline:** The service does not decide from its own clock. It calls `releaseHold`, and the booking system answers. If checkout has started, the hold is extended once by 10 minutes.
- **A crash between the commit and `placeHold`:** The offer stays in `PLACING`. A sweeper repeats the call, and `offer_id` as the key makes this safe.
- **The message goes last:** `OfferCreated` is written to an outbox table together with the `ACTIVE` state. No guest hears about an offer without a hold.

### 8. Growing beyond one database

The table is already partitioned by a hash of `listing_id`, so the partitions can move to separate servers. Every match touches one partition. A guest's own list then spans servers, so I would keep a small read table by `user_id` that is fed from the change log. At 15 GB this step can wait.

**Trade-offs:**

| Decision | Choice | What I give up |
|---|---|---|
| Who hears about an opening | Everyone who matches | Fairness, because the fastest guest wins |
| Time of the work | On write, with the page as a check on read | Messages for stays that are already gone |
| Loop or batch job | Both, with a switch at about 10,000 matches | One more path to test |
| Store | One relational database, partitioned by listing | Write scale that this load does not need |
| One row for a pair | The criteria are replaced on a second join | A guest cannot wait for two separate windows on one listing |
| Authority | The booking service decides ownership | The waitlist can never promise a stay |

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| The matcher dies in the middle of a loop | The event is read again. The keys block duplicate messages. |
| A batch worker dies | Its chunk lease ends, and another worker takes the chunk. |
| The event log is delayed | Messages are late. The page still shows the true state. |
| The notification platform is down | The jobs wait and retry. A job is dropped when its nights are booked. |
| An event is lost | An hourly job compares open nights with the waiting entries of a sample of listings, and it creates missing jobs. |
| A host changes the calendar all day | The 5-second merge and a limit of three messages per entry and day reduce the noise. |
| The cleanup job stops | The table grows, but reads still filter on `expires_at`. |

**Alert on:**

- The p99 time from the change to the last handoff passes 60 seconds, with one line for the loop and one for the batch path.
- The oldest event in the log is older than 30 seconds.
- A batch job has run for more than 5 minutes.
- The share of messages about stays that were already booked at send time rises.

**Product metrics:** Track the share of openings that a waiting guest books, the time until the booking, and the share of guests who turn off notifications.

**Abuse and privacy:** Limit the entries for each guest, and rate limit joins. Never show who else is waiting. A host can see that there is demand, for example as a rounded number.

**Follow-ups:**

The first five are the reported ones.

1. **Who wins the booking race?** The booking service decides. It updates the availability counter only if the version is still the one that the guest saw, for all nights in one transaction. The other guest gets a clear message and stays on the waitlist.
2. **When is the loop not enough?** At about 10,000 matches. At 5 ms for each handoff, the loop needs 50 seconds, and the limit is a minute. A batch job splits the line into chunks for several workers.
3. **On write or on read?** I send on write for speed. I compute the status again on read, which fixes stale messages. For very long lines, I would ask whether a mix of the two is acceptable.
4. **What does priority mean?** The time of joining, with the entry ID for ties. It sets the order of the handoff. It does not promise the order of arrival on a phone.
5. **Anything else to cover?** I name the popular listing, duplicates, monitoring, and exclusive offers. I ask which one is the most useful.
6. **What about messages that arrive out of order?** In the reported version this changes only who sees the news first, and the booking service stays correct. If the order must be strict, I use exclusive offers, because the second guest has no offer until the first one ends.
7. **One guest at a time?** It is fair, but nights can sit idle for hours. I would add a limit on the whole period and test it on a small group of listings.
8. **What stops search from taking the nights?** Nothing in the reported version, and that is acceptable, because a message promises nothing. In the extension, the booking system protects the nights for 2 minutes.
9. **What breaks first with 100,000 people waiting?** The loop breaks first, because 100,000 x 5 ms is more than 8 minutes. The guests' expectations come next.
10. **What about an Experience with 10 seats?** The criteria become a session and a party size, and the counter starts at 10. Everyone whose party fits is notified. With exclusive offers, I would skip a party that cannot fit, because the blocked seats help nobody.
11. **What position do I show?** A single number misleads, because only guests with overlapping dates compete. I show a band such as "fewer than 10 people ahead of you for these dates". It is computed on request and cached for 5 minutes.

**What a strong answer shows at each level:**

The source gives no level for this question, but it names the batch path as the senior signal. The rest of these bars is this bank's own guidance.

- **Mid-level:** The candidate confirms that booking exists, writes the two calls, and makes the pair of user and listing the key. The table is partitioned by listing, and the messages are sent by a worker and not by the API call.
- **Senior:** The candidate also says when the loop becomes a batch job and gives the arithmetic. They compare sending on write with checking on read, and they leave the booking race to the booking service with a version check.
- **Staff:** The candidate leads the talk without prompts. They cover the very popular listing, the merge of quick changes, and the cost of stale messages. They offer exclusive offers as an extension and name its price for the host.

**Common mistakes:**

- Designing the booking flow or a general notification system leaves too little time for the waitlist itself.
- Matching only on the listing, without dates and price, sends guests messages that they cannot use.
- Using a new row for each join call creates duplicates after a retry.
- Letting the waitlist decide who owns a night leads to a double booking.
- Promising a place in line while telling everyone at once misleads the guests.
- Waiting for the interviewer to ask the next question costs points, because the candidate is expected to lead.
