# h054: Design a support ticket routing and claiming system, design answer

The numbers in this answer are assumptions made for practice, because the source gives no scale. Say your own numbers aloud and confirm them before you use them.

**Main idea:** Three thin adapters turn every request into one ticket record and put it on a durable queue. Rules stored as data place each ticket in one agent queue. One conditional update in the ticket database decides who owns a ticket. State changes feed hourly totals of duration and count, and managers read those totals.

**Clarify:**

Spend about ten minutes here, then write the scope down and stop adding to it.

| Question | Choice here |
|---|---|
| Which channels exist? | Email, a public API and a web form. New channels should be cheap to add. |
| Do agents choose tickets, or does the system assign them? | Agents choose. Automatic assignment can come later. |
| Which attributes do rules use? | Language, region, channel, category and priority. |
| Can one ticket sit in several queues? | No. The first matching rule picks one queue, and agents join many queues. |
| Can an owner give a ticket back? | Yes. A manager can also reassign it, and an idle claim expires. |
| What counts as a first response? | The first message from a human agent counts. An automatic reply does not. |
| Which tickets fall in a metric window? | Those whose response or close happened inside it. |
| How fresh must each part be? | Claims are always current. Metrics can lag by one minute. |

The quality targets are no lost request after acceptance, a claim p99 under 200 ms, a queue list p99 under 300 ms, and a 90-day metric query under 1 second.

**Scale:**

One day has 86,400 seconds, and the peak factor is 10.

| Quantity | Arithmetic | Result |
|---|---|---|
| New tickets | 5,000 agents x 40 tickets per day | 200,000 per day |
| Ticket rate | 200,000 / 86,400, then x 10 | 2.3/s average, 23/s peak |
| Email flood | 100 times the average | about 230/s for a short time |
| Claims | about 1 per ticket | 2.3/s average, 23/s peak |
| Queue list reads | 2,000 online agents / 10 s refresh | 200/s |
| Unclaimed backlog | 200,000 per day x 4 h wait / 24 h | about 33,000 tickets |
| Ticket rows | 200,000 x 2 KB | 0.4 GB per day, 146 GB per year |
| Messages | 200,000 x 6 x 4 KB | 4.8 GB per day, 1.75 TB per year |
| Attachments | 20% of tickets x 1 MB | 40 GB per day, 14.6 TB per year |

The numbers lead to three conclusions:

1. One relational primary handles the writes easily, so sharding is not needed at the start.
2. The unclaimed set is tiny next to the history, so a partial index over it keeps lists and claims fast.
3. A 90-day report covers 200,000 x 90 = 18 million tickets. Reading them on every dashboard load is the real cost problem.

**API:**

```text
Customer side
POST /v1/tickets                     API key + Idempotency-Key -> 202 {ticket_id}
POST /contact-form                   rate limit + bot check    -> 202 {ticket_id}
POST /internal/email-inbound         signed call from the mail provider -> 200

Agent side (agent_id always comes from the login session, never the body)
GET  /v1/queues/{queue_id}/tickets?cursor=...     unclaimed tickets, by priority and then oldest first
POST /v1/tickets/{id}/claim          200 {version} | 409 taken | 403 not eligible
POST /v1/queues/{queue_id}/claim-next  Idempotency-Key -> 200 {ticket} | 204 empty
POST /v1/tickets/{id}/release        {version}  -> 200 | 409
POST /v1/tickets/{id}/messages       {version, body, Idempotency-Key} -> 201 | 409
POST /v1/tickets/{id}/close          {version}  -> 200 | 409

Manager side
POST /v1/tickets/{id}/reassign       {to_agent_id, version}
PUT  /v1/routing-rules               {rules, base_version} -> {version} | 409
POST /v1/routing-rules/dry-run       {rules} -> tickets that would move, per queue
GET  /v1/metrics?from=&to=&language=&region=&source=
     -> {avg_first_response_s, responded_count, avg_close_s, closed_count,
         waiting_count, oldest_wait_s, data_through}
```

The API returns 202 because the ticket is durable on the queue but may not be in the database yet. The adapter derives the ticket id from a hash of `source` and `external_id`, so the caller gets it at once. A repeated request gets the same id. A random id would point a retrying caller at a ticket that was never inserted.

**Data model:**

PostgreSQL holds the working state. Object storage holds raw payloads and attachments.

| Table | Key | Main columns |
|---|---|---|
| `tickets` | `id` | source, external_id, requester, subject, language, region, priority, queue_id, rule_version, status, owner_id, version, created_at, claimed_at, first_response_at, closed_at |
| `messages` | `id` | ticket_id, direction, author, body, attachment links, created_at |
| `queues` | `id` | name, SLA target |
| `queue_members` | (`agent_id`, `queue_id`) | added_at |
| `rule_sets` | `version` | rules as JSON, author, created_at, active flag |
| `ticket_events` | `event_id` | ticket_id, type, actor, old and new values, occurred_at |
| `metric_hourly`, `metric_daily` | (bucket, metric, language, region, source) | sum_seconds, count |

The table needs four important indexes:

- A unique index on (`source`, `external_id`) removes duplicate deliveries.
- A partial index on (`queue_id`, `priority`, `created_at`) covers rows where `status = 'open' AND owner_id IS NULL`. It serves the queue lists.
- An index on (`owner_id`, `status`) serves an agent's own work list.
- Indexes on `first_response_at` and on `closed_at` serve the partial hours at the edges of a metric window.

The states are `open`, `claimed`, `closed`. A release moves `claimed` back to `open`. A reopen clears `closed_at`. It moves `closed` to `claimed` if the owner is still active, and otherwise to `open`. The `ticket_events` table is both the audit log and the outbox that feeds the metrics.

**Architecture:**

```text
 email --> [mail provider] --> [Email adapter] --+
 software ------------------> [API adapter]   ---+--> [Ingest queues] -> [Ticket worker]
 browser -------------------> [Form adapter]  ---+        |               | clean, dedupe,
                                    |                 [dead letter]       | detect language,
                                    v                                     | apply rules
                             [Object storage]                             v
                              raw payloads                      +--------------------+
                                                                | PostgreSQL primary |
 Agent UI ----> [Ticket service: claim, reply, close] --------> | tickets + events   |
     |                                                          +--------------------+
     +--------> [Queue list reads] <--------- replica <-----------------+   |
                                                                            | outbox relay
 Admin UI ----> [Rule service] --> rule_sets --> [Re-route job]             v
                                                                     [Event stream]
 Manager UI --> [Metrics API] <-- metric_hourly, metric_daily <-- [Rollup consumer]
                      |                                                     |
                      +--> raw rows for partial edge hours      [Outbound email sender]
```

The ingest box holds one queue per channel. One ticket takes this path:

1. The adapter checks the caller, stores the raw payload, records the receive time and publishes a common message.
2. The worker inserts the ticket. A duplicate `external_id` makes the insert do nothing.
3. The worker evaluates the active rules and saves `queue_id` and `rule_version` on the row.
4. An agent in that queue sees the ticket and claims it with one conditional update.
5. The first human reply sets `first_response_at`. The close sets `closed_at`. Each change writes an event in the same transaction.
6. The rollup consumer adds each duration to the matching hour and day.

**Deep dives:**

### 1. One ticket model for three channels

Each adapter does only the work that differs by channel. Everything after the queue is shared, so a fourth channel needs one new adapter.

| Channel | `external_id` | Special work |
|---|---|---|
| Email | the Message-ID header | Match replies to a ticket, strip quoted text, drop bounces and automatic mail |
| Public API | client id plus Idempotency-Key | Check the key, enforce a quota, validate the schema |
| Web form | a token created when the page loads | Rate limit, bot check, read the page language |

- **Email threads:** The system replies from an address that contains a signed ticket token. A customer's answer to that address joins the old ticket. The In-Reply-To header is the backup.
- **Missing attributes:** Email has no language field, so the worker runs a language detector. A low-confidence result becomes `unknown`, and a rule sends it to a triage queue.
- **Receive time:** `created_at` is the time the channel received the request. If the worker used its insert time, a slow queue would make the response times look better than they were.

### 2. Rules that change without a deployment

A rule is data. Each one has a priority, a condition on ticket fields and a target queue.

```json
{"priority": 10,
 "when": {"all": [{"field": "language", "op": "in", "value": ["es"]},
                  {"field": "region", "op": "eq", "value": "LATAM"}]},
 "queue": "es-latam"}
```

The system allows a small set of fields and operators, so a rule cannot run arbitrary code. Saving creates a new immutable version. A dry run first shows how many waiting tickets would move. Workers check for a new active version every few seconds, and a rollback simply activates the old version.

I evaluate rules when a ticket arrives and store the queue. The other choice is to evaluate every rule on each agent's list request.

| | Route on arrival (chosen) | Evaluate on read |
|---|---|---|
| List query | One index lookup per queue | A filter built from every rule |
| Rule change | Waiting tickets must be routed again | Takes effect at once |
| Explaining a decision | The row stores the rule version | Hard to rebuild later |

Routing again is cheap here. The backlog is about 33,000 tickets, and a job that handles 2,000 per second finishes in about 17 seconds. Its updates require `owner_id IS NULL` and an older `rule_version`, so it never moves a ticket that somebody owns. A ticket inserted under the old version during the switch is caught by a second pass a minute later.

### 3. The claim

The claim is one statement, and the database decides the winner.

```sql
UPDATE tickets t
SET    owner_id = :agent, status = 'claimed',
       claimed_at = now(), version = version + 1
WHERE  t.id = :id
  AND  t.owner_id IS NULL
  AND  t.status = 'open'
  AND  EXISTS (SELECT 1 FROM queue_members m
               WHERE m.queue_id = t.queue_id AND m.agent_id = :agent)
RETURNING t.version;
```

Suppose agents A and B run it together. A's update locks the row. B's update waits. After A commits, PostgreSQL checks B's condition again on the new row, finds an owner and changes zero rows. B gets a 409 and the UI drops the ticket from the list. The event row is written in the same transaction as the claim.

- **Retries:** After zero rows, the service reads the ticket. If the owner is already the caller, it returns success, so a lost reply does no harm. `claim-next` stores the chosen ticket under its idempotency key in the same transaction. Without that key, a retry would take a second ticket.
- **Stale lists:** The list can come from a replica that is slightly behind. This is safe because the claim always runs on the primary and checks everything again.
- **Crowding:** Many agents click the oldest ticket. `claim-next` avoids the collisions. It selects the first open row with `FOR UPDATE SKIP LOCKED LIMIT 1`, in the order of the queue list, so each agent locks a different ticket.
- **Hoarding:** A limit on active tickets per agent needs its own check. The transaction first locks the agent's row, counts active tickets and then claims. Otherwise, two claims by one agent could both pass the limit.

A distributed lock is the common alternative. It adds a second system that can fail. A paused client can also outlive its lock and write late, so the database would still need a version check. The ticket row already lives in one database, so the conditional update is simpler and enough. A lock service becomes useful when one claim must cover resources in several systems.

### 4. Release and late writes

Every ownership change raises `version`. Reply, release and close all require the current owner and version.

A sweeper runs each minute and releases claims older than 30 minutes that have no first response. Its update repeats those conditions, so an agent who replies at the last moment keeps the ticket. If A's ticket was released and claimed by B, A's delayed reply carries an old version and gets a 409. The UI keeps A's draft. A release never resets `created_at`, so the customer's full wait stays in the metric.

### 5. Metrics without a full scan

The first reply runs an update with the condition `first_response_at IS NULL`, so only one message can set it. The same transaction writes an event with the duration and the language, region and source. A relay publishes the event, and the consumer adds it to the totals.

- **Store sum and count:** With 1 ticket at 60 minutes and 9 tickets at 10 minutes, the true average is 150 / 10 = 15 minutes. The average of the two hourly averages is 35 minutes, which is wrong.
- **Repeated events:** The consumer inserts `event_id` into a processed table and updates the totals in one transaction. A repeated event changes nothing.
- **Reopened tickets:** A reopen event carries the old close time and duration. The consumer subtracts them from the old bucket, and the next close adds the new value. Past averages can therefore change slightly, and the dashboard should say so.

A window query has up to three parts. Daily totals cover the full days, hourly totals cover the remaining full hours, and raw rows cover the partial hours at the two ends.

| 90-day query | Arithmetic | Rows read |
|---|---|---|
| Raw tickets | 200,000 x 90 | 18,000,000 |
| Hourly totals only | 600 combinations x 24 x 90 | up to 1,296,000 |
| Daily totals | 600 x 90 | up to 54,000 |
| Plus edge hours | 600 x 46 hourly rows, and 2 x 8,333 raw rows | about 44,300 at the average ticket rate |

The 600 combinations are 25 languages x 8 regions x 3 channels. Buckets use UTC. A window in a zone with a half-hour offset works, because its ends are read from raw rows.

These averages hide tickets that nobody has answered. A team could look fast while old tickets wait. The API therefore also returns the number of waiting tickets and the age of the oldest one.

**Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Ownership | Conditional update | Distributed lock | One source of truth and no lock expiry |
| Work model | Agents pull | System pushes | Simple and matches the prompt. Agents may avoid hard tickets, so I track the oldest age. |
| Routing time | On arrival | On read | Fast lists, with a small job after each rule change |
| Store | One PostgreSQL primary | Sharded key-value store | 23 writes per second need transactions more than scale |
| Metric update | Asynchronous totals | Update totals inside the reply | A shared total row would make unrelated replies wait for each other |
| Window rule | By event time | By creation time | Past windows settle quickly. Creation cohorts suit a study of one group of tickets. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Email flood | The queue grows | Workers drain at a fixed rate. Each channel has its own queue, so email cannot delay the API. |
| Worker crash after the insert | The message is delivered again | The unique index makes the second insert do nothing. |
| Message that always fails | It blocks progress | It moves to the dead letter queue after 5 attempts, and an alert fires. |
| Bad rule set | Tickets pile up in the wrong queue | The dry run warns first. Rollback activates the last version, and the default queue catches tickets with no match. |
| Queue with no members | Tickets are invisible to agents | An alert fires, and the ticket moves to an overflow queue. |
| Primary database failure | Claims stop for a short time | A synchronous standby takes over, so a confirmed claim is not lost. Intake continues on the queue. |
| Rollup consumer stops | Reports are old | `data_through` shows the lag. Claims are not affected. |
| Reply loop between two mail robots | Tickets multiply | Automatic mail is dropped by its headers, and each sender has a limit. |

I would watch these signals:

- **Customer health:** the age of the oldest unclaimed ticket per queue, and the share of tickets past their target.
- **Claim health:** the 409 rate, the p99 latency and the number of expired claims.
- **Pipeline health:** queue lag per channel, dead letter count, outbox lag and the share of tickets in the default queue.
- **Correctness:** a nightly job recomputes yesterday's totals from raw tickets and compares them with the stored totals.

Tickets hold personal data. Access follows queue membership, every read of a ticket is logged, attachments are scanned, and old message bodies are deleted on a schedule.

**Follow-ups:**

1. **Conditional update or lock?** The conditional update wins while the ticket lives in one database. A lock helps only when a claim must cover several systems, and it still needs a version check.
2. **The owner goes home:** The sweeper releases the ticket if no first response was sent. If the agent already replied, a manager or an end-of-shift job reassigns it.
3. **A late reply after release:** The version check rejects it with a 409, and the draft is kept.
4. **A rule change moves 30,000 tickets:** Run the dry run, activate the version, and update in small batches that skip owned tickets. It takes about 15 seconds at 2,000 per second.
5. **09:17 to 16:42:** Read hourly totals for the full UTC hours inside the window. Read raw rows by index for the two ends. Add all sums and counts, then divide once.
6. **A reopened ticket:** The old close is subtracted from its bucket. The next close adds the full time since the ticket was created.
7. **Median and 95th percentile:** Sums and counts are not enough. Store a histogram of durations per bucket, because histograms can be added together. The result is approximate, and the bucket widths set the error.
8. **Automatic assignment:** A matcher picks the agent with the right queue and the most free capacity, then runs the same conditional update. The agent must accept within a short time, or the ticket returns to the queue.
9. **100 times the volume:** That is about 2,300 tickets per second at peak and 40 GB of ticket rows per day. Move closed tickets to an archive first, then partition by region, because agents mostly work inside one region. Queues that serve many regions then need a merged list.

**What a strong answer shows at each level:**

The source does not state a level, so these bars are this bank's judgment.

- **Mid level:** The design has one ticket schema, three adapters, a queue and a correct conditional update. The candidate stores the two timestamps and knows that reports need precomputed totals.
- **Senior:** The candidate fixes the scope in about ten minutes and explains why the losing claim changes zero rows. The answer covers retries, release, versioned rules, and sum with count.
- **Staff:** The candidate also questions the metrics. The answer covers hidden waiting tickets, reopened tickets and agents who avoid hard work. It keeps the design small because the numbers are small, and it says which limit would force a change.
