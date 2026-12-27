# u069 answer: Calendar service like Google Calendar

**Summary:** Store each event once on the organizer's calendar, and copy a small entry to each guest's calendar. Keep the recurrence rule as a rule and expand it when someone reads a time range. Shard by `calendar_id`, so that one calendar view reads one shard. Send invitations, reminders and search updates through an outbox after the commit.

**Clarify:**

I would ask these questions first, and I would state the default if the interviewer has no preference.

1. Does a conflict block the save or only warn? I choose a warning for people.
2. Which repeat rules matter? I choose daily, weekly and monthly, with one-occurrence edits.
3. Can guests see each other's calendars? I choose explicit sharing, with a free-busy role that hides details.
4. How fast must a guest see a change? I choose 5 seconds.
5. How many users are active, and how large can one event be? I choose 100 million daily users and guest lists of up to 50,000 people.

The core is event storage, range views, recurrence, invitations and reminders. I would design those first and leave search and offline sync for the deep dives.

**Scale:**

All inputs are assumptions, because the report has no numbers.

| Quantity | Arithmetic | Result |
|---|---|---|
| Range reads | 100M users x 10 per day / 86,400 s | about 11,600 per second |
| Peak reads | 5 x 11,600 | about 58,000 per second |
| Writes | 100M x 1 per day / 86,400 s | about 1,160 per second |
| Peak writes | 5 x 1,160 | about 5,800 per second |
| Peak entry writes | 5,800 x 4 calendars (upper bound) | about 23,000 rows per second |
| New events | 40% of 100M writes | 40M per day |
| Event storage | 40M x 1 KB | 40 GB per day |
| Entry storage | 40M x 4 x 200 bytes | 32 GB per day |
| Storage per year | 72 GB x 365 | about 26 TB, or 79 TB with 3 copies |
| Reminders | 100M x 4 per day / 86,400 s | about 4,600 per second on average |
| Busiest reminder minute | 1% of 400M in one minute | 4M, or about 67,000 per second |

These numbers lead to three conclusions:

- Reads outnumber writes by 10 to 1, so a cache helps.
- The data needs sharding. With 64 databases, each one takes about 360 entry writes per second at peak and about 410 GB of new data per year. Both are comfortable.
- Reminders are the sharpest burst, because meetings start on the hour and the half hour.

**API:**

I use REST for clients. Every write carries an `Idempotency-Key`, and every update carries `If-Match` with the version that the client last saw.

| Call | Request fields | Response fields |
|---|---|---|
| `POST /calendars/{cal}/events` | `event_id` (made by the client), `title`, `description`, `location`, `start`, `end`, `recurrence`, `attendees[]`, `reminders[]`, `visibility`, `busy` | `event`, `version`, `conflicts[]` |
| `GET /calendars/{cal}/events/{id}` | none | `event`, `my_response`, `attendee_counts`, `version` |
| `PATCH /calendars/{cal}/events/{id}` | changed fields, `scope` (`one`, `following`, `all`), `original_start` | `event`, `version`, `conflicts[]` |
| `DELETE /calendars/{cal}/events/{id}` | `scope`, `original_start` | `version` |
| `GET /events` | `calendar_ids[]`, `from`, `to`, `tz`, `page_token` | `occurrences[]`, `conflict` flag on each, `next_page_token` |
| `PUT /calendars/{cal}/events/{id}/response` | `status` (`accepted`, `declined`, `tentative`), `original_start` (optional), `time_version` | `my_response` |
| `PUT /calendars/{cal}/events/{id}/reminders` | `reminders[]` with `minutes_before` and `channel` | `reminders[]` |
| `GET /search` | `q`, `calendar_ids[]`, `from`, `to`, `page_token` | `results[]`, `next_page_token` |
| `PUT /calendars/{cal}/acl/{principal}` | `role` | `acl_entry` |
| `GET /calendars/{cal}/changes` | `sync_token` | `changes[]`, `deleted[]`, `next_sync_token` |

A `start` value takes one of two shapes. A timed event sends `{"local": "2026-10-26T09:00", "tz": "America/New_York"}`. An all-day event sends `{"date": "2026-12-24"}`.

The response to a range read holds occurrences and not rules, so a simple client never needs recurrence logic. The sync call returns rules, because an offline client must expand them itself.

**Data model:**

I choose a relational database such as PostgreSQL. One write touches the event, the entry, the change counter and the outbox, and all four must commit together. The shard key is `calendar_id`, and 4,096 logical shards map onto 64 databases.

```sql
-- On the shard of the organizer's calendar: the source of truth.
event(
  event_id        uuid PRIMARY KEY,
  calendar_id     bigint,
  title, description, location  text,
  is_all_day      boolean,
  start_local, end_local  timestamp,    -- timed events: wall clock
  tz              text,                 -- IANA name, such as America/New_York
  start_date, end_date    date,         -- all-day events, exclusive end
  rrule           text NULL,
  status          text,                 -- confirmed or canceled
  visibility      text,
  version         bigint,               -- grows on every change
  time_version    bigint                -- grows only when the time changes
)

event_exception(                        -- a changed or removed occurrence
  event_id, original_start,             -- the start that the rule produced
  is_canceled, new_start, new_end, title, location, ...,
  PRIMARY KEY (event_id, original_start)
)

attendee(
  event_id, user_id, original_start,    -- original_start '-infinity' = whole series
  response, response_version,
  PRIMARY KEY (event_id, user_id, original_start)
)

-- On the shard of every calendar that shows the event.
calendar_entry(
  calendar_id, event_id, original_start,  -- '-infinity' = one-time event or series
  title, location, is_all_day,
  start_local, end_local, start_date, end_date, tz, rrule,
  is_canceled     boolean,
  span            tstzrange,            -- one event, or the whole life of a series
  my_response, busy,
  source_version  bigint,               -- event.version that made this row
  change_seq      bigint,               -- position in this calendar's change list
  tzdb_version    text,
  PRIMARY KEY (calendar_id, event_id, original_start)
)
-- GiST index on (calendar_id, span) with the btree_gist extension, and a B-tree on (calendar_id, change_seq)
-- B-tree on (calendar_id, original_start), which finds exceptions that left the window

calendar(calendar_id PRIMARY KEY, owner_id, name, default_tz, change_seq)
calendar_acl(calendar_id, principal_id, role, PRIMARY KEY (calendar_id, principal_id))
reminder(calendar_id, event_id, minutes_before, channel)
reminder_due(partition_id, due_minute, due_at, reminder_key, entry_version)
idempotency(calendar_id, key, response, expires_at)
outbox(id, topic, payload, created_at)

-- On the user's shard: the list of calendars in the sidebar.
calendar_list(user_id, calendar_id, color, is_hidden)
```

Three choices need a reason.

- **One event plus entries:** A guest's month view reads only the guest's shard. The cost is that a change must be copied to every guest.
- **The `span` column:** For a one-time event it is the event itself. For a series it runs from the first start to the last end, or to infinity. One overlap query on `span` therefore finds both kinds, and it also finds a long event that began before the window.
- **All-day events as dates:** A birthday must stay on the same date in every zone, so it has no UTC time. Its `span` is widened to cover that date in every zone. That is 14 hours earlier and 12 hours later than the UTC day. The read code then compares the dates exactly.

**Architecture:**

```text
 Web / mobile client (local store, local alarms)
        |
   API gateway (auth, rate limits)
        |
   Calendar service ------------------> Redis
   (ACL check, expansion, conflicts)    (range data, ACL, change_seq)
        |
   Sharded PostgreSQL, key = calendar_id
   event | exception | attendee | entry | acl | outbox
        |
   Change stream (reads the outbox)
        |
   Durable log, partitioned by calendar_id
        |
   +----+-------------+----------------+----------------+
   |                  |                |                |
 Invite fan-out   Reminder planner  Search indexer   Sync notifier
 (writes guest        |                |             ("calendar changed")
  entries)        reminder_due     Search index
                      |            (routed by calendar_id)
                  Reminder sender
                      |
                 Push / email / SMS
```

**Create path:** The service checks the role and reads possible conflicts. One transaction on the organizer's shard then writes the event, the organizer's entry, the new `change_seq` and an outbox row. The call returns the event together with any conflicts. Guests receive their entries a moment later.

**Read path:** The service checks access to each requested calendar and loads the entries whose `span` meets the window. It expands the rules, applies exceptions, marks conflicts and returns occurrences in order of start time. A request for ten shared calendars runs ten small reads in parallel.

**Deep dives:**

### 1. Recurrence

I store the rule and expand it on read. A daily event with no end has infinite occurrences, so storing every one is impossible. Expansion is cheap, because a user with 30 series has at most 30 x 31, or 930, occurrences in a month.

```text
range_view(calendar, from, to):
  rows = entries where span overlaps [from, to)
         plus exceptions whose original_start lies in (from - D, to),
              where D is the longest occurrence among the series found
  for each one-time row: emit it
  for each series row:
      for each occurrence that overlaps [from, to):
          skip it if an exception exists for (event_id, original_start)
          otherwise emit it
  for each changed occurrence whose NEW time overlaps [from, to): emit it
  sort by start
```

The second line of the query matters. Suppose that someone moves one meeting from this week to next month. This week's view must still load that exception, or it would show the meeting at its old time. The lookup reaches back by `D`, because an overnight occurrence can start before the window and still overlap it.

- **Old series:** A daily rule that began ten years ago should not loop over 3,650 days. The code computes the first occurrence at or after the window by arithmetic. For a rule with a count, the service computes the end once at write time and stores it in `span`.
- **Edit one occurrence:** Write a row in `event_exception` under the original start.
- **Edit this and later ones:** End the old series just before the chosen start, and create a second series that points back to the first. Exceptions after the split move to the second series. Both live on the same shard, so one transaction covers them.
- **Edit all:** Change the rule. If the times change, the old exceptions no longer line up with real occurrences. I would drop them after a warning to the user.

### 2. Time zones

A repeating event stores the local wall time and the IANA zone name. A fixed UTC time would be wrong, because 09:00 in New York is 13:00 UTC on 26 October 2026 and 14:00 UTC on 2 November 2026.

- **The expansion order:** Apply the rule in local time first, and convert each result to UTC afterwards.
- **A missing local time:** When clocks jump forward, 02:30 may not exist. I use the offset from before the change, which gives 03:30.
- **A repeated local time:** When clocks go back, 01:30 occurs twice. I use the first one.
- **The viewer's zone:** The client sends `tz` with the range, so the server knows where the viewer's day begins. That day can have 23 or 25 hours.
- **A government changes its rules:** The new zone database gets a new version. A background job recomputes `span` for future entries in the affected zones, and the local times stay as the user typed them.

### 3. Conflict detection

Two half-open events overlap when `a.start < b.end AND b.start < a.end`.

**When a user views a range:** The occurrences are already in memory. The code drops free, declined and canceled ones, and sorts the rest by start. It keeps the event with the latest end so far. If the next event starts before that end, it flags both events. This flags every event that has a conflict in O(n log n) time, without listing every pair.

Conflicts belong to one person. The check therefore uses all calendars that this person owns, and it leaves out a colleague's shared calendar that is only open in the same view. An event that sits on two of the person's calendars counts once.

**When a user saves:** The service loads the entries around the new event from the user's own calendars and returns the ones that overlap. For a new series it expands both sides for the next year only, because two endless rules cannot be compared occurrence by occurrence. The response says that the check covers one year.

**When an invitation arrives:** The fan-out worker does not need to check. The guest's next range view computes the conflict. Two simultaneous writes can therefore miss each other's warning at save time, but the next view still shows the conflict.

**For meeting rooms:** A room needs a hard rule. I would store real occurrences in a `room_booking` table for a limited period, such as one year. A database exclusion constraint on `(room_id, span)` makes the second overlapping insert fail.

The organizer can see a guest's conflict only as "busy", unless the guest has shared details.

### 4. Invitations and responses

The outbox row leads to one message for each guest. The worker writes the guest's entry only when the message has a higher `source_version` than the stored row. A repeated or late message then changes nothing.

A canceled event leaves a tombstone, which is a row marked canceled that keeps its version. Without it, a late "create" message could bring the event back.

A response goes in the opposite direction. The guest's shard saves `my_response` first, so the guest sees it at once. An outbox message then updates the `attendee` row on the organizer's shard. The response carries `time_version`. If the organizer has moved the event since then, the service keeps the state "needs action" and asks the guest again.

**A large event:** An event with 50,000 guests needs 50,000 entry writes. I would send them through a separate lane that is limited to 5,000 rows per second, so they finish in about 10 seconds. That misses the 5 second goal, so I would state it as an exception for large events. Small invitations never wait behind them. The event page shows response counts and loads the guest list in pages.

### 5. Reminders

The planner stores only the next due time for each reminder of an event. When that reminder fires, the same transaction inserts the next one. An endless series therefore needs one row for each reminder.

1. Rows go into 1,024 partitions by a hash of the calendar. The busiest minute has 4M rows, or about 3,900 for each partition.
2. A sender owns a partition through a lease. It loads rows five minutes early, which spreads 4M reads over 300 seconds, or about 13,000 per second.
3. At the due time, the sender compares `entry_version` with the current entry. A moved, declined or deleted event produces no reminder.
4. The message carries a key made of the user, event, original start, offset and channel. The sender records that key, and the device uses it to drop repeats.

An event created or moved to start inside the five-minute load period goes straight to the sender as well, because the early load has already passed.

Phones also set local alarms for the next two days of events. A user without a network connection still gets the alert, and the shared key stops a second one from appearing. After an outage, the sender skips a reminder whose event has already ended.

### 6. Offline use and sync

Each calendar has a counter named `change_seq`. A write locks the calendar row, adds one, and stamps the new value on each changed entry. The lock makes commit order match the counter order, so a client that has read up to 500 cannot miss a later commit of 499.

- **Download:** The client sends its last token and receives entries with a higher `change_seq`, including deletions. Deletions stay for 30 days. An older token gets a `410 Gone` answer, and the client loads the calendar again.
- **Upload:** The client queues its changes with its own event ids and idempotency keys. A retry after a lost response does not create a second event.
- **Two people changed the same event:** The `If-Match` check fails with `412`. The client compares its base copy, its own copy and the server copy. Changes to different fields merge. If both changed the same field, the server copy stays and the user sees both values.
- **One person deleted it and another edited it:** The deletion wins, and the app offers to save the edit as a new event.

I would not use a CRDT here. An event has a few short fields, and merging two start times automatically could create a time that nobody chose.

### 7. Sharing and permissions

| Role | Sees busy times | Sees details | Changes events | Changes sharing |
|---|---|---|---|---|
| Free-busy | yes | no | no | no |
| Read | yes | yes | no | no |
| Edit | yes | yes | yes | no |
| Owner | yes | yes | yes | yes |

Every call checks the role on the server. A write reads the role from the primary database, and a read may use a cached role for up to 30 seconds. A private event appears as "busy" to anyone below the edit role. The server removes the hidden fields before the response leaves, because hiding them in the client would leak them.

A guest list and a calendar share are separate grants. An invitation gives access to one event, and a share gives access to the whole calendar.

A shared calendar is read by reference. Its events are not copied to each reader, so revoking a share needs no clean-up.

### 8. Keyword search

The search index holds one document for each calendar entry, and it is routed by `calendar_id`. A series has one document, and the result shows its next occurrence. If each user searches once in ten days, the load is about 116 queries per second, or 580 at peak.

The service computes the calendars that the caller may read, and it passes them as a filter. A revoked share then disappears from results as soon as the role check sees it. The search also skips details of private events for callers who may see only busy times.

A smaller product could use full-text search inside PostgreSQL. I would start there if the interviewer lowered the scale.

### 9. Caching and high concurrency

The cache key is `(calendar_id, month, change_seq)`. A write raises `change_seq`, so the next read uses a new key and old data expires by itself. The cached value holds entries before expansion and before any role filter. The service applies both on each request, so one cached value serves viewers with different zones and roles.

The current `change_seq` is a small separate cache key. The service updates it after each commit, and it lives for 5 seconds. A client also sends the highest `change_seq` that it has seen. If the cache is behind that number, the service reads the primary, and the user always sees their own write. On a cache miss, the service may read a replica only if that replica has reached the wanted `change_seq`. Otherwise it could store old rows under the new key.

At a 90% hit rate, 58,000 reads per second become 5,800 database reads. That is about 91 per second for each of the 64 databases.

- **Many readers of one calendar:** A public holiday calendar may have millions of readers. Requests for the same key share one database read, and the content can also sit in a content delivery network.
- **Many writers to one calendar:** The counter lock makes these writes take turns. At an assumed 5 ms for each transaction, one calendar can take about 200 writes per second. This is enough for a team, and rate limits protect it from scripts.
- **A busy shard:** A logical shard can move to another database, because the map from logical to physical shards is data and not code.

### 10. Drawing overlapping events

This part fits a front-end loop. The client groups events that overlap directly or through a chain. In each group it gives every event the first column that is free at its start time. The event's width is the group width divided by the number of columns. A multi-day or all-day event goes in a band above the hours. The month screen shows a few events for each day and a "more" link.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Expand rules on read | Small storage, and a rule edit is one write | Processor time on each read | Rooms, which need stored occurrences for a hard constraint |
| Copy entries to guests | A view reads one shard | Fan-out and a short delay | Very large events could be read by reference |
| Warn about conflicts | People can double-book on purpose | A race can miss the warning at save time | Rooms and other scarce resources |
| Relational shards | Transactions across the event, entry and outbox | The team must manage shards | A distributed SQL database, if the company already runs one |
| Shard by calendar | Fast views and a clear sync order | A view of ten calendars makes ten reads | Never for the main path |
| Version in the cache key | No deletion of old keys | One extra small lookup | Traffic low enough to skip the cache |
| Store only the next reminder | One row for each series | The firing step must insert the next row | A need to list all future reminders |

**Failure modes and monitoring:**

| Failure | What users see | Response |
|---|---|---|
| Primary database fails | Writes on that shard pause | A synchronous replica in another zone takes over. Reads continue from replicas and the cache. |
| Fan-out falls behind | Invitations arrive late | The log keeps the messages, and workers scale on lag. The organizer's own event is safe. |
| A message arrives twice or late | Nothing | The version check ignores it. |
| Redis fails | Views become slower | The service reads replicas, limits load and shares identical reads. Client copies still work. |
| Reminder sender dies | A reminder may be late | The lease expires in 10 seconds, and another sender takes the partition. |
| Push provider fails | Alerts are missing | Retry until the event starts, use the next channel, and rely on local alarms. |
| Search index fails | Search is unavailable | Views and edits do not depend on it. The index can be rebuilt from the entries. |
| A zone data update is wrong | Meetings shift by an hour | Release it to a small set first, compare the results, and roll back by version. |

I would watch these measures:

- The 99th percentile latency of range views, split by cached and uncached reads.
- The time from an organizer's commit to the guest's entry, with an alert above 5 seconds.
- The delay between the due time of a reminder and its send time, with an alert above 30 seconds.
- The number of sent reminders compared with the number that were due.
- The rate of `412` and `410` answers, which shows trouble in sync.
- The number of mismatches that a nightly job finds between events and guest entries. The job also repairs them.

**Follow-ups:**

1. **How do you handle time zones?** Store local time with an IANA zone name, expand in local time, and convert each occurrence to UTC. All-day events are plain dates. Deep dive 2 covers the clock changes.
2. **How does offline use work?** The device keeps a local copy and a queue of changes. It downloads by change number, uploads with idempotency keys, and merges by field. Deep dive 6 covers conflicts.
3. **How do you share with read or edit access?** An access list on the calendar holds a role for each person or group. The server checks it on each call and removes hidden fields. Deep dive 7 has the table.
4. **How do you scale and cache?** Shard by calendar, cache a month under a versioned key, and move slow work behind the outbox. Deep dive 9 has the numbers.
5. **What if the load grows tenfold?** Reads reach about 580,000 per second at peak, and entry writes reach about 230,000. I would split users into cells, each with its own databases, cache and workers. Client sync would also replace most range reads.
6. **What about users in several regions?** Each calendar has one home region that accepts its writes. Other regions keep read replicas. Invitations between regions use the same versioned messages.
7. **How would you find a time that suits everyone?** Read the busy intervals of each guest, merge them into one sorted list, and return the gaps that are long enough. The caller needs at least the free-busy role.

**What a strong answer shows at each level:**

The report does not state a grading standard. The design round usually helps to set the level, and the candidate should lead the discussion.

- **SDE II:** The candidate writes a clear data model and API, stores a rule instead of every occurrence, and gets the overlap test right. The design has a sensible index and a cache.
- **Senior (L5a):** The candidate raises time zones, exceptions and changes to part of a series without a prompt. Numbers support the shard key. The outbox, version checks and reminder burst are all explained.
- **Staff (L6):** The candidate settles scope quickly and names which promises are strict and which can lag. The answer covers sync order, zone data releases, regions, privacy of shared details and the repair job. It also gives a rollout plan and says which parts to build first.
