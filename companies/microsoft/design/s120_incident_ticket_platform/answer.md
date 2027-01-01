# s120 answer: Ticket platform linked to users and system status

**Opening line for the interview:** Two kinds of data have very different shapes here. Tickets are small, relational and changed by people. Status data is large, append-only and read by time range. I store them separately and join them at read time through the system ID and the incident window.

**Clarify:**

I would ask these questions first. Each one has the answer that I assume if the interviewer leaves it to me.

- Who uses this platform? Customers open tickets, and support staff and engineers work on them.
- What does "relevant tickets" mean? It means the tickets that the user owns. Related tickets are a second relation.
- Do we collect the health data ourselves? Existing monitoring tools send it to us.
- Can an incident still be open? Yes, so the end time can be empty.
- How fresh must the status view be? A delay of a few seconds is fine.
- What must never go wrong? We must not lose an accepted ticket, overwrite another person's change or show data to the wrong user.

**Targets:** A ticket read takes less than 100 ms at p99. A ticket write takes less than 300 ms at p99. The status view takes less than 1 second at p99 for a normal incident. The ticket path is available 99.95% of the time, and it keeps working when the status path is down.

**Scale:**

All inputs below are assumptions, because the report gives none.

| Quantity | Arithmetic | Result |
|---|---|---|
| Ticket creates, average | 2,000,000 / 86,400 s | about 23 per second |
| Ticket creates, outage peak | 23 x 50 | about 1,160 per second |
| Ticket updates, average | 2,000,000 x 5 / 86,400 s | about 116 per second |
| Ticket updates, peak | 116 x 10 | about 1,160 per second |
| Ticket reads, average | 200,000,000 / 86,400 s | about 2,300 per second |
| Ticket reads, peak | 2,300 x 10 | about 23,000 per second |
| Ticket storage | 2,000,000 x 5.3 KB | 10.6 GB per day, about 3.9 TB per year |
| Health summaries | 50,000 systems / 30 s | about 1,670 per second |
| Raw health storage | 144,000,000 per day x 200 B | 28.8 GB per day, 864 GB for 30 days |
| Five-minute rollups | 50,000 x 288 x 100 B | 1.44 GB per day, 576 GB for 400 days |
| Alerts and status changes | 50,000 x 10 x 1 KB | 0.5 GB per day, 365 GB for two years |

The 5.3 KB per ticket is 2 KB for the ticket, 0.3 KB for three system links and 3 KB for six audit rows. Every storage figure is for one copy, so three replicas need three times as much.

These numbers lead to three conclusions.

1. Outages cause the peak. Many users open tickets about the same system in the same minutes, so the ticket load and the status load rise together.
2. Reads outnumber writes by about ten to one at peak, so replicas and a cache help.
3. The write rate is modest. Storage growth and failure isolation are stronger reasons to shard than raw write speed.

**API:**

```
POST  /v1/tickets                         header Idempotency-Key
      {title, description, severity, incident_start, incident_end?, system_ids[]}
      -> 201 {ticket_id, version: 1}
GET   /v1/tickets/{id}                    -> 200, ETag: "7"
PATCH /v1/tickets/{id}                    header If-Match: "7"
      -> 200 with version 8, or 412 with the current version
GET   /v1/users/{user_id}/tickets?status=&from=&to=&cursor=&limit=50
POST  /v1/tickets/{id}/comments           header Idempotency-Key
POST  /v1/tickets/{id}/systems            {system_id}
DELETE /v1/tickets/{id}/systems/{system_id}
GET   /v1/tickets/{id}/systems
GET   /v1/tickets/{id}/system-status?start=&end=&resolution=auto
GET   /v1/tickets/{id}/related
GET   /v1/search/tickets?q=&system_id=&status=&cursor=
POST  /internal/v1/status-events:batch    {events: [{event_id, system_id, ...}]}
```

- The caller's identity comes from the token. The server never trusts a user ID in the request body.
- The status endpoint uses the ticket's own window when the caller gives no start or end. It limits each response to seven days. If the ticket window is longer, the first response covers the latest seven days, and the caller asks for earlier ranges.
- When the ticket has no end time, the service uses the current time as the end and marks the result as provisional.
- The status response reports a result for each system. One system can return data while another returns `unavailable`.
- Lists use a cursor that holds the last sort key and ticket ID. An offset gets slower on each later page.

**Data model:**

Tickets live in a relational database.

```sql
users(user_id PK, tenant_id, display_name, ...)
systems(system_id PK, tenant_id, name, owner_team, criticality, visibility)

tickets(ticket_id PK, user_id, title, description, status, severity, assignee_id,
        incident_start, incident_end NULL, created_at, updated_at, version)
  INDEX (user_id, updated_at DESC, ticket_id DESC)

ticket_systems(ticket_id, system_id, source, added_by, created_at,
               PRIMARY KEY (ticket_id, system_id))     -- source: user, staff, suggested
  INDEX (system_id, created_at DESC, ticket_id)        -- reverse lookup

ticket_links(ticket_id, related_ticket_id, link_type, created_at,
             PRIMARY KEY (ticket_id, related_ticket_id))
comments(ticket_id, comment_id, author_id, body, created_at,
         PRIMARY KEY (ticket_id, comment_id))
ticket_audit(ticket_id, audit_id, version, actor_id, action, diff, created_at,
             PRIMARY KEY (ticket_id, audit_id))
idempotency_keys(user_id, key, request_hash, ticket_id, expires_at,
                 PRIMARY KEY (user_id, key))
outbox(event_id PK, ticket_id, version, event_type, payload, created_at, published_at NULL)
```

Status data lives in a wide-column or time-series store.

```
health_samples   partition (system_id, day)    cluster (event_time, event_id)
                 state, error_rate, latency_p99               keep 30 days
health_5m        partition (system_id, month)  cluster (bucket_start)
                 worst_state, sample_count, max_error_rate    keep 400 days
health_1h        partition (system_id, year)   cluster (bucket_start)
                 same columns as health_5m                    keep 400 days
status_changes   partition (system_id, month)  cluster (event_time, event_id)
                 old_state, new_state, alert_id, severity     keep 2 years
```

- **Relations:** One user owns many tickets. Tickets and systems have a many-to-many relation through `ticket_systems`. One system has many status events. A ticket has no stored link to each status event, because the system ID and the window already define that set.
- **Event key:** The event ID is part of the key. A key of only system and time would let two alerts at the same instant overwrite each other.
- **Audit key:** Each audit row has its own ID. A new comment does not change the ticket version, so a key of ticket and version would reject the audit row of the second comment.
- **Partition size:** One system writes 86,400 / 30 = 2,880 samples per day, which is about 576 KB. Each partition stays small, and a short window reads one or two partitions.

**Architecture:**

```
 clients ──> gateway (auth, rate limit)
               │
     ┌─────────┴───────────┐
     v                     v
 Ticket service       Status query service <──── resolves ticket, window, systems
     │   │                 │            │            through the Ticket service
     │   └─> Redis         │            └─> Redis (closed windows)
     v                     v
 Relational DB        Status store (samples, rollups, changes)
 (primary + replicas)      ^
     │ outbox              │ idempotent batch writes
     v                     │
 Event bus            Status writers + rollup job
  ├─> search index         ^
  ├─> cache updater        │
  ├─> audit archive   Durable queue (partition key: system_id)
  └─> suggestion job       ^
        ^                  │
        └──── alerts ──────┤
                           │
                    Ingestion API <── monitoring tools
```

**Create path:** The ticket service checks the caller and the idempotency key. One transaction writes the ticket, its system links, the audit row, the idempotency row and the outbox row. The service then returns the ID. Search and cache updates happen later from the outbox, so a slow search cluster cannot block a new ticket.

**Status view path:** The status service loads the ticket and checks access. It gets the linked system IDs and queries each system in parallel with a limit of 16 calls at once. It merges the results by time and returns one timeline per system.

**Deep dives:**

**1. Correct concurrent updates:**

Two engineers can open the same ticket and save different changes. The update checks the version that the client read.

```sql
UPDATE tickets
   SET status = :status, version = version + 1, updated_at = now()
 WHERE ticket_id = :id AND version = :expected;
```

If this statement changes zero rows, the service returns 412 with the new version. The client reloads and asks the user to merge the change. This method holds no lock while a person thinks.

Optimistic locking works poorly when many people write to one row. I therefore store comments as separate rows, and a comment does not change the ticket version. Two people can comment at the same moment without a conflict. A bot that must set one field retries a few times with a short random delay.

**2. The status view for an incident window:**

A simple range query has a hidden bug. Suppose a system failed at 09:50 and the incident starts at 10:00. No status change falls inside the window, so the view would look empty. The service needs two reads for each system.

1. It reads the latest status change at or before the start. This gives the state at the start of the window.
2. It reads all status changes after the start and before the end.

The first read may have to look back over several monthly partitions. A daily job writes one snapshot of the current state per system into `status_changes`, so the look-back never goes past about one day. A snapshot row has the same old and new state, and the second read skips it.

The service picks the resolution from the window length. These round limits keep each system under 1,000 points.

| Window | Resolution | Points per system |
|---|---|---|
| Up to 8 hours | 30 seconds | at most 960 |
| Up to 3 days | 5 minutes | at most 864 |
| Up to 7 days | 1 hour | at most 168 |

A normal ticket has three systems and a four-hour window. That query reads 3 x 480 = 1,440 rows, which is about 288 KB. Raw samples expire after 30 days, so older windows use the five-minute rollups. Alerts and state changes keep their exact times for two years.

Missing data does not mean that a system is healthy. If no sample arrives for 90 seconds, the timeline shows `unknown` for that gap.

**3. Evidence that does not change:**

Late events can change an old timeline, and old raw samples expire. When a ticket closes, a job waits 15 minutes for late data and then saves the timeline as a snapshot in object storage. The ticket stores a pointer to it. A later review sees the data as it was at closing time, and the live query stays available for comparison.

**4. Scaling the ticket store:**

I start with one primary, two replicas and time-partitioned audit rows. The peak is about 2,300 write transactions per second, and I would load test this before I promise that one primary is enough. Storage grows by about 3.9 TB per year, so I plan for shards from the first day.

- The shard key is a hash of `user_id` into 1,024 logical buckets. All tickets of one user share a shard, so the most common list query touches one shard.
- The ticket ID contains the bucket number, so a read by ticket ID also goes to one shard.
- The create transaction stays on one shard. The `systems` table is small, so each shard gets a copy for validation.
- The query for all tickets on one system would touch every shard. The outbox stream builds a separate view keyed by `system_id` for that query. The search index can serve it too.
- A link between tickets of two different users crosses shards. The stream writes the reverse link, so that direction may appear a few seconds late.

**5. Caching and reading your own writes:**

Redis holds hot tickets, the first page of each active user and system metadata. Each ticket entry stores its version. A cache write succeeds only if its version is newer than the stored one, so a slow reader cannot put an old ticket back. Entries expire after 60 seconds as a second safeguard.

Replicas can lag. After a write, the client sends back the version that it received. If the replica has an older version, the service reads from the primary. A list request goes to the primary for a few seconds after the same user writes.

The access check runs on every request, and it runs before a cached ticket is returned.

**6. Status ingestion:**

The ingestion API checks each batch and appends it to a durable queue. Writers read the queue and store events under a key that includes the event ID, so a repeated event overwrites itself. The queue absorbs bursts during an outage. Alerts and state changes use a separate topic from samples, so a flood of samples cannot delay an alert.

**7. Finding related tickets and suggesting systems:**

Related tickets of the same user need one query on one shard. The query ranks tickets that share a system and whose windows overlap. Two windows overlap when each one starts before the other one ends.

```sql
SELECT o.ticket_id, count(*) AS shared_systems
  FROM tickets t
  JOIN ticket_systems a ON a.ticket_id = t.ticket_id
  JOIN tickets o        ON o.user_id = t.user_id AND o.ticket_id <> t.ticket_id
  JOIN ticket_systems b ON b.ticket_id = o.ticket_id AND b.system_id = a.system_id
 WHERE t.ticket_id = :id
   AND o.incident_start < coalesce(t.incident_end, now())
   AND t.incident_start < coalesce(o.incident_end, now())
 GROUP BY o.ticket_id
 ORDER BY shared_systems DESC
 LIMIT 20;
```

For the streaming version, a job reads ticket events and alert events, both keyed by system. When many tickets name one system within ten minutes and that system has an active alert, the job suggests one parent incident. A person confirms it. The job marks its links as `suggested`, so a guess never looks like a fact.

**8. Access control and audit:**

- A customer sees only their own tickets. Support staff see tickets in their queue. Engineers see tickets for systems that their team owns.
- A ticket link does not grant access to the raw health data of a system. Customers see a simple public state, and staff see alerts and metrics.
- Each mutation writes its audit row in the same transaction, so no change can exist without a record. The bus copies audit rows to append-only storage.
- Reads of sensitive tickets are logged through an asynchronous stream, because a write on every read would slow the main path.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Relational store for tickets | It gives transactions, joins and unique keys | It needs planned sharding | A key-value store fits if access is only by user and by ticket ID |
| Wide-column store for status | It handles append-heavy writes and time ranges | It has no joins and needs a fixed query shape | One relational database with time partitions is enough for a few hundred systems |
| Search index as a copy | It gives text search and filters | It lags by seconds and must be rebuilt after faults | Skip it until users need text search |
| Cache in front of tickets | It removes most repeated reads | It can serve old data | Skip it if replicas meet the latency target |
| Outbox and event bus | A committed ticket always produces its event | It adds a relay and duplicate events | Direct calls are fine for one consumer that may fail |
| Optimistic locking | It holds no locks | A loser must retry | Use a short row lock for a single hot counter |
| Shard by user | The main list is fast | System-wide queries need another view | Shard by tenant if large customers need isolation |
| Join at read time | Late status data appears on its own | Each view fans out to several systems | Save a snapshot at closing time, as in deep dive 3 |

**Why creates are not queued:** I could accept a ticket into a queue and write it later. That handles a higher burst, but the user could get an ID that does not work yet. About 1,160 creates per second does not need this, so I keep the write synchronous. If the database fails, the client retries with the same idempotency key.

**Failure modes and monitoring:**

| Failure | What happens | What I do |
|---|---|---|
| Status store is down | The status view fails | The ticket still loads, and the panel shows `unavailable` |
| One system query is slow | The view could wait on it | Each query has a 500 ms limit, and the response marks the missing system |
| Primary database fails | Writes stop for a short time | A synchronous replica takes over, and clients retry with the same key |
| Relay sends an event twice | A consumer sees a duplicate | Consumers compare ticket ID and version and ignore old ones |
| Search index falls behind | New tickets are missing from search | The user's own list reads the database, and an alert watches the lag |
| A mass outage occurs | Creates and reads jump together | Rate limits apply per user, and the form shows the known incident first |
| Redis fails | Database reads rise | Requests for one key are merged, and optional features are shed first |
| Monitoring source stops | The timeline has a gap | The gap shows as `unknown`, and an alert fires for that source |

This platform must not depend on the systems that it reports on. I would run it in a separate failure domain, because its busiest hour is during an outage of something else.

**Metrics to watch:**

- API latency and error rate for each endpoint
- The rate of 412 conflicts, which shows contention on tickets
- Replica lag and cache hit rate
- The age of the oldest unpublished outbox row
- Queue lag and the delay between event time and storage time
- The number of systems per status query and the share of partial results
- The difference between tickets in the database and tickets in the search index, checked by a daily job

**Follow-ups:**

**Which database design trade-offs matter when concurrency is high? (reported)** I would name five.

1. Each index speeds up one read and slows down every write. I keep only the indexes that serve a named query.
2. Optimistic locking is best when conflicts are rare. Splitting comments out of the ticket row keeps them rare.
3. Normalized tables keep one true copy of each fact. I copy data only into views that can be rebuilt from the event stream.
4. Replicas and caches add read capacity but can return old data. I send a user to the primary right after that user writes.
5. A shard key makes one query cheap and another one expensive. I choose the user, because the list by user is the main query, and I build a second view for the system.

The remaining questions are practice probes that I added. The report does not contain them.

**What if one system appears on 100,000 tickets?** The view keyed by system would have a hot partition. I add a time bucket to its key, and I show a count and a parent incident first. The status data for that system is the same for everyone, so a short cache with merged requests protects the store.

**What if the user changes the window later?** The status view needs no repair, because it runs from the current window on each request. The audit row keeps the old window.

**Why not put everything in one NoSQL document per ticket?** It works for reading one ticket. The reverse lookup by system, the unique idempotency key and atomic changes across several records become harder.

**How does the cursor behave when tickets change?** The list is sorted by update time, so an updated ticket moves to the top. A reader who is moving down the pages may miss it on this pass. The reader sees it after a refresh of the first page, and the client then replaces its old copy by ID. An export sorts by creation time, because that value never changes.

**How do you delete a user's data?** The ticket service removes or masks the personal fields and publishes an event. The search, cache and archive consumers apply the same change. A job checks each store and reports what is left.

**What a strong answer shows at each level:**

- **SDE (59 to 60):** The candidate draws the four entities and the many-to-many table. The API is clear, and each of the three lookups has a matching index.
- **SDE II (61 to 62, the reported level):** The candidate separates ticket data from status data and explains why with numbers. The answer covers version checks, idempotent creates, cursor lists, replicas and the outbox. It also compares the storage options under load.
- **Senior (63 to 64):** The candidate finds the hidden cases without help. These include the state before the window, missing data, late events, hot tickets and partial results. The shard key comes with its cost.
- **Principal (65 and above):** The candidate treats an outage as the design load and isolates the platform from the systems it reports on. The answer includes a small first version, a path to shards, data rules and clear ownership between teams.

These level notes are coaching judgment. The report does not include a scoring guide.

**Plan for a short slot:** I assume about 30 minutes for the design. I would spend 4 minutes on questions, 3 on scale, 8 on the data model and API, 5 on the diagram, 7 on concurrency and the status window, and 3 on failures.
