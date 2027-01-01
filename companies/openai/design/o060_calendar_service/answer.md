# o060: Calendar service, full design answer

**Short version:** Store events by calendar, and index them by month so that every view reads a few small buckets. Keep a copy of the nearby months on each device, so most views need no network call. Give each calendar a change number that goes up with every write. The server sends a small signal when that number moves, and the device then asks for the changes after its own number.

**Clarify:**

Ask these questions first, and state a default for each one.

1. Is the product for one person, or do we need invitations and shared calendars? The default is to include both.
2. Do events repeat? The default is yes, because repetition changes the schema.
3. How fast must a view load, and how soon must another device see a change? The defaults are 200 ms and 2 seconds, both at the 95th percentile.
4. Must the app work offline? The default is yes for reading and for simple edits.
5. Are reminders and room booking in scope? The default is to treat them as extensions.

**Functional requirements:** Users create, edit and delete events. Users see a day, week, month or year. Users invite others and reply to invitations. Every device converges to the same state.

**Non-functional requirements:** The system favors reads. A saved event must never be lost. A user sees their own writes at once. Other viewers may lag by a few seconds.

**Scale:**

All inputs are assumptions, because the report gives no numbers. The peak is taken as 5 times the average. Half of the event writes create a new event, and the other half are edits and deletes.

| Quantity | Arithmetic | Result |
|---|---|---|
| View loads | 100M daily users x 10 loads = 1B per day, divided by 86,400 | about 11,600 per second, peak about 58,000 |
| Event writes | 100M x 2 = 200M per day | about 2,300 per second, peak about 12,000 |
| Calendar entries written | 200M x 4 calendars (1 organizer and 3 guests) = 800M per day | about 9,300 per second, peak about 46,000 |
| New event storage | 100M new events per day x 1 KB | 100 GB per day, about 36.5 TB per year |
| New entry storage | 100M x 4 entries x 300 B | 120 GB per day, about 43.8 TB per year |
| Five years of data | (36.5 + 43.8) x 5 | about 400 TB, or 1.2 PB with 3 copies |
| Change log, 30 days | 800M x 100 B x 30 | about 2.4 TB |
| Open connections | 100M x 10% online x 1.5 devices | 15M, or 150 gateways at 100,000 each |

**Response size:** An entry is about 300 bytes. A week with 30 entries is about 9 KB, and a month with 120 entries is about 36 KB. A year of full entries would be about 430 KB, so the year view should return only a count per day.

**Cache load:** Suppose that a view covers 5 calendars and reads 3 keys for each one. The peak is then 58,000 x 15 = 870,000 key reads per second. At 100,000 reads per node, that is about 9 cache nodes before replicas. Local data on devices should cut this a lot, so this number is an upper bound.

**Database size:** At 2 TB per primary, 400 TB needs about 200 primaries. The peak of about 58,000 event and entry writes per second is then about 290 per primary. With a 90% cache hit rate, the reads are about 435 per primary. Storage sets the number of machines, and throughput does not.

**API:**

```text
GET    /v1/view?calendars=c1,c2&from=2027-03-01&to=2027-04-12&tz=America/New_York&detail=full
         -> entries that overlap the range, plus head_seq for each calendar
GET    /v1/view?calendars=c1&from=2027-01-01&to=2028-01-01&tz=...&detail=day_counts
POST   /v1/calendars/{cal}/events            header: Idempotency-Key
PATCH  /v1/events/{event}                    header: If-Match: <version>
         body: changed fields, scope = this | this_and_following | all
DELETE /v1/events/{event}?scope=...          header: If-Match: <version>
POST   /v1/entries/{entry}/response          body: accepted | declined | tentative
GET    /v1/calendars/{cal}/changes?since=<seq>&limit=500
         -> changes, next_seq, has_more      (410 when seq is too old)
WS     /v1/stream                            server sends {calendar_id, seq}
```

- One range endpoint serves all four views. The client turns "March" into a range, so the server needs no special code for each view.
- `Idempotency-Key` makes a retried create safe. `If-Match` turns a lost update into a 412 response.
- The stream carries only a calendar id and a number. The data always comes through `changes`, so there is only one code path that applies updates.
- An `event_id` or `entry_id` starts with its logical shard number. A request that names only an id can therefore go straight to the right shard.

**Data model:**

The shard key is `calendar_id`. Every view asks for a calendar and a time range, so one calendar's rows should sit together.

```text
calendar     (calendar_id PK, owner_id, title, tz, head_seq)
acl          (calendar_id, user_id, role)            -- owner | writer | reader | free_busy
                                                     -- a user_id index lists a user's calendars

event        (organizer_calendar_id, event_id PK, title, description, location,
              kind,                                   -- timed | all_day
              start_local, end_local, tz,             -- what the user typed
              start_utc, end_utc,                     -- computed, for one-time events
              rrule, series_until, version, status)

event_guest  (organizer_calendar_id, event_id, guest_id, response)

override     (calendar_id, event_id, original_start,  -- one changed occurrence
              new_start, new_end, title, cancelled)

entry        (calendar_id, entry_id PK, event_id, organizer_calendar_id,
              title, start_utc, end_utc, source_version,
              kind, start_local, end_local, tz, rrule,  -- copied, to expand a series
              my_response, my_color, my_reminder)     -- private to this calendar

entry_month  (calendar_id, month, start_utc, entry_id) -- one row per month touched
entry_long   (calendar_id, entry_id)                   -- repeating or very long entries

change_log   (calendar_id, seq, entry_id, op)          -- kept for 30 days
outbox       (id, calendar_id, payload)
```

**Event and entry:** The event is the single true record, and it lives with the organizer. An entry is a small copy in each person's calendar. A view reads only entries, so it never visits the shards of other people. The entry also holds private fields such as the color. For a repeating event, the entry also copies the rule, the local times and the zone. The overrides are copied into the same calendar.

**Why the month index exists:** An event belongs in a view when `start < view_end AND end > view_start`. A plain index on the start time cannot answer this well, because a long event may start far before the view. The month index writes one row for each month that the event touches. The reader fetches the months of the view, removes duplicates and applies the exact overlap test.

**Long entries:** Repeating series, and events longer than three months, go to `entry_long`. Every view reads this list, and most people have only tens of such rows.

**Store choice:** I would use a sharded relational database such as PostgreSQL. One write must change the entry, the month rows, the sequence number, the log and the outbox together, and a single-shard transaction does this. A wide-column store also fits the range reads, but it makes that atomic step harder.

**Architecture:**

```text
 +--------------------+    HTTPS     +-------------+
 | Client             |------------->| API service |
 |  local store       |              +--+-------+--+
 |  (nearby months)   |          reads |       | writes
 +---------^----------+                v       v
           |                   +---------+   +---------------------------+
           | {cal, seq}        | Cache   |   | Calendar DB               |
           |                   | (month  |<--| sharded by calendar_id    |
 +---------+----------+        | buckets)|   | entry + log + outbox in   |
 | WebSocket gateways |        +----^----+   | one transaction           |
 +---------^----------+             |        +-------------+-------------+
           |                        | marker               | outbox relay
           |                        |                      v
           |                  +-----+--------+      +-------------+
           +------------------| Consumers:   |<-----| Message log |
                              | cache, push, |      +-------------+
                              | guest copies |
                              +--------------+
```

**Write path:**

1. The API checks the permission and the version, and it locks the calendar row.
2. One transaction adds 1 to `head_seq`. It also writes the event, the entry, the month rows, the log row and the outbox row.
3. The API returns the new version and the new `seq`. The device updates its local store.
4. The relay publishes the outbox row to the message log.
5. Consumers update the cache, copy the entry to each guest's calendar and signal the online devices.
6. Each guest copy is its own transaction on the guest's shard. It has its own `seq`, so guest devices learn of it in the same way.

**Read path:**

1. The device draws the view from its local store at once.
2. If the range is not stored locally, the device calls `/view`.
3. The API reads the month buckets and the long list from the cache, and it reads the database on a miss.
4. The API expands the repeating events inside the range and applies the overlap test.
5. The API hides details from a viewer who has only `free_busy` access, and then it returns the entries.

**Deep dives:**

**1. Fast reads for each view**

| View | Months read per calendar | Detail returned |
|---|---|---|
| Day | 1, or 2 at a month edge | full entries |
| Week | 1 or 2 | full entries |
| Month | up to 3, because a six-week grid can touch three months | short entries |
| Year | up to 13, because the local year is shifted from UTC | one count per day |

- The device keeps the past 3 months and the next 12 months. Switching between day, week and month then needs no network call.
- After a load, the client fetches the previous and next periods in advance.
- The year view does not need titles. The server computes the counts from the month buckets and caches them by calendar, year and time zone. The time zone is in the key because an event at 23:00 can fall on a different day elsewhere.
- Several calendars are read in parallel and merged by start time.

**2. Cache keys and invalidation**

- The keys are `cal:{id}:{YYYY-MM}` and `cal:{id}:long`. The value holds the rows and the `seq` at which they were read.
- A month bucket fits all views, so one cached value serves the day, week and month screens. Caching whole views would store the same event many times.
- A delete alone has a race. A slow reader can load old rows, and then it can fill the cache after the delete. The consumer therefore writes a marker that holds the new `seq`. A fill is accepted only when its `seq` is at least as high as the marker.
- A time limit of about 10 minutes on each value bounds any error that remains.
- For a user's own writes, the client sends the last `seq` that it saw. If the cached value is older, the API reads the primary and refills the key.
- The cache holds unredacted rows, so permissions are checked on every request after the cache read.

**3. Updates across devices**

- Each device stores the last `seq` for each calendar.
- The gateway sends `{calendar_id, seq}`. If that number is higher than the stored one, the device calls `changes?since=`.
- A lost signal does no lasting harm. The next signal, a reconnect or a check every few minutes exposes the gap.
- The `seq` is assigned under the calendar's row lock, in the same transaction as the change. A reader can therefore never see number 12 before number 11.
- A phone in the background has no open connection. The mobile push service can wake it, but delivery is not guaranteed, so the app always syncs when it opens.
- The log keeps 30 days, including deletes. An older device gets a 410 response and reloads its window.
- **Delay budget:** The relay takes about 100 ms, the message log and gateway about 200 ms, and the pull about 200 ms. The total is about half a second, which leaves room under the 2 second target.

**4. Conflicts and offline edits**

- An offline edit waits in a queue on the device. Each edit has an id and the version that it started from.
- When the version still matches, the server applies the edit.
- When it does not match, the server returns 412 with the current event. The client merges changes to different fields, for example a new title and a new location. It asks the user when both edits changed the same field.
- A version number is safer than a device clock, because device clocks can be wrong.

**5. Repeating events**

- Store one rule, such as "weekly on Monday". Do not store every occurrence, because a rule may have no end.
- Expand the rule only inside the requested range. Jump close to the range by arithmetic, and do not step from the first occurrence.
- **Edit this one:** Write an override with the original start time as its key. A cancelled occurrence is also an override.
- **Edit this and following:** End the old series before the chosen date, and create a new series from that date. Move the later overrides to the new series.
- **Edit all:** Update the rule. Keep an override only when its original start still exists under the new rule.
- An override can move an occurrence into a different month. The reader therefore checks overrides by their new time as well as by their original time.

**6. Time**

- Store the local time and the zone name, such as `America/New_York`, for every timed event. Also store UTC for one-time events, because the index needs it.
- A repeating event is expanded in local time and then converted to UTC. The 09:00 Monday meeting is at 14:00 UTC on 8 March 2027 and at 13:00 UTC on 15 March 2027.
- An all-day event is a date with no zone. A birthday stays on the same date when the user travels. The server widens the range by one day on each side, and it compares dates for these events.
- Governments change clock rules. When the time zone data changes, a job recomputes UTC for future events in the affected zones.

**7. Sharding and hot calendars**

- Hash `calendar_id` into 1,024 logical shards, and place them on about 200 primaries. Moving a logical shard is simpler than hashing everything again.
- A normal calendar has few writes, so the row lock is not a bottleneck.
- A public calendar, such as national holidays, has many readers and few writers. Serve it from a content delivery network, and let clients poll it.
- For a shared calendar with many open devices, add a random delay of a few seconds to the signals. Cache the `changes` answer by calendar and `seq`, because most devices ask for the same range.

**Trade-offs:**

| Choice | Benefit | Cost | When I would switch |
|---|---|---|---|
| Copy entries to each guest | A view reads one shard per calendar | More writes, and guests lag briefly | Read from the organizer when an event has thousands of guests |
| Month buckets | One key design serves every view | An event across months has several rows | Use a range type with an overlap index at small scale |
| Expand rules on read | Endless rules cost one row | More processor time per read | Store the next few months when queries need them |
| Signal, then pull | Lost or repeated signals are harmless | One more round trip | Put small changes in the signal if delay matters more |
| WebSocket | One connection carries all calendars | Gateways hold state | Server-sent events also work, since data flows one way |
| Reject on version mismatch | No silent lost update | The user sometimes sees a conflict | Use last write wins for private fields such as color |
| Local copy on the device | Views draw at once and work offline | Sync logic, and data stored on the device | Use server reads only on shared computers |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Cache is down | Reads move to the database | Limit concurrent misses, merge identical requests, and serve from replicas |
| Relay or message log is slow | Other devices and guests see old data | The write is safe in the outbox. Devices still catch up through `changes`. |
| Gateway crashes | About 100,000 devices reconnect | Clients wait a random time, then send their `seq` numbers |
| Primary database fails | Writes on that shard stop for a short time | Promote a synchronous replica, so confirmed writes survive |
| Copy job runs twice or out of order | An old title could replace a new one | Apply a copy only when its `source_version` is higher, and keep the version of a deleted entry so that a late copy cannot bring it back |
| Copy job keeps failing | One guest misses a change | Move it to a dead-letter queue, alert, and let a repair job compare versions |
| Bad rule from an import | Expansion runs too long | Validate rules, and cap the number of occurrences per request |

**Main measures:**

- View latency at the 95th and 99th percentiles, split by view type and by cache hit.
- The time from commit to the moment when another online device applies the change.
- The age of the oldest outbox row and the lag of each consumer.
- The rate of 412 and 410 responses.
- A sampled comparison between events and guest entries. This check finds silent drift that latency charts cannot show.

**Alerts:** Page someone when the write error rate rises, or when the update delay stays above 10 seconds for 5 minutes. Lower-priority problems should open a ticket.

**Follow-ups:**

1. **How do you store an endless repeating event?** Store one rule and expand it inside the range. Deep dive 5 covers edits to one occurrence.
2. **How does the year view stay fast?** Return a count per day, which is a few kilobytes. Load the full entries only when the user opens a day.
3. **How does an offline device catch up?** It sends its last `seq` and gets only the later changes. After 30 days it reloads the window.
4. **What if two devices edit together?** The first write raises the version. The second gets a 412, and the client merges or asks.
5. **How do you invite 10,000 people?** Split the guest list into chunks of about 500 and copy in the background. The organizer sees success once the event is saved. A separate queue keeps this job from delaying small meetings. For a whole company, share one calendar and skip the copies.
6. **How do you find a free slot for eight people?** Read the busy intervals for each person in parallel. Sort them, merge them, and return the gaps that are long enough. With n intervals in total, this takes O(n log n) time. Show only free or busy, unless the viewer has more access.
7. **How do you prevent a double booking?** Treat the room as a calendar on one shard. Lock its row, test for an overlap and insert the booking in one transaction. The guest copy to a room must therefore be synchronous or stay "pending" until the room accepts. For a repeating booking, check each occurrence up to a fixed horizon, such as one year.
8. **How do you send reminders?** A job writes the reminders for the next 48 hours into a table keyed by minute. Workers claim the due rows and send them. When an event moves, its old row is replaced. The worker checks the event version before it sends, and each reminder has an id that blocks duplicates.
9. **How do you handle time zones?** Keep the local time and the zone name as the truth, as deep dive 6 explains.
10. **How do you run in several regions?** Give each calendar a home region that takes its writes. Other regions hold read replicas and gateways. This keeps `seq` simple, and a traveling user pays more delay on writes. Two writable regions would need a merge rule for every field.

**What a strong answer shows at each level:**

- **Mid level:** The candidate defines the four views as one range query and gets the overlap test right. The schema has sensible keys. There is a cache and a WebSocket, and the main flows work from end to end.
- **Senior:** The candidate explains the month index, the cache race and the change number without help. They handle repeating events, clock changes and conflicts. They tie each choice to a number from the scale section.
- **Staff:** The candidate cuts the scope early and says why. They move most reads to the device, separate the true record from the copies, and plan how to detect and repair drift. They also cover a move between shards, regional failure and the cost of storage, and they say what they would build first.

**A 60-minute plan:** This assumes a 60-minute round, because the listing shows no length for this question. Spend 8 minutes on scope and numbers, 7 on the API, 10 on the schema and 10 on the diagram. Spend 20 minutes on two deep dives, and keep 5 for failures and questions. Choose fast reads and device updates as the deep dives, because the report names them.
