# m096: Large-scale notification system, design answer

The numbers in this answer are assumptions made for practice. The source gives no scale. Say your own numbers aloud and confirm them before you use them.

**Main idea:** Accept each request durably, expand it asynchronously, and give every delivery a deterministic key. Separate the work by channel and priority so that one slow provider or one large campaign cannot delay urgent messages.

**Clarify:**

Ask these questions in the first five minutes, and state the choice if the interviewer leaves it to you.

| Question | Choice here |
|---|---|
| Who calls the platform? | Internal product services call it, and each one has an identity and a quota. |
| Which channels are needed? | In-app, push, email and SMS are needed. |
| How large is an audience? | It ranges from 1 user to 100 million users. |
| What does success mean for the caller? | The request is durable. Delivery status is available later. |
| Are duplicates or losses worse? | It depends on the message class, so the class carries a policy. |
| Which priorities exist? | Critical (login codes, security), normal (social activity) and bulk (campaigns) exist. |
| Do users control what they get? | Yes. They set channel and category choices and quiet hours. |

The functional scope is to create, schedule, cancel and track a notification, to read an inbox and to manage preferences. The quality targets are durability after acceptance, isolation between priorities, and p99 handoff times of 5 seconds for critical and 60 seconds for normal messages.

**Scale:**

The peak factor is 5 times the average, and one day has 86,400 seconds.

| Quantity | Arithmetic | Result |
|---|---|---|
| User notifications | 500M users x 10 per day | 5B per day |
| User notification rate | 5B / 86,400, then x 5 | 58k/s average, 290k/s peak |
| Create requests | 5B / 5 recipients per request | 1B per day, 11.6k/s average, 58k/s peak |
| Deliveries by channel | 5B in-app + 2.2B push + 0.28B email + 0.02B SMS | 7.5B per day |
| Delivery rate | 7.5B / 86,400, then x 5 | 87k/s average, 434k/s peak |
| Inbox reads | 500M x 5 opens = 2.5B per day | 29k/s average, 145k/s peak |

Storage follows from the row sizes and the retention periods.

| Data | Arithmetic | One copy | Three copies |
|---|---|---|---|
| Inbox rows | 5B x 300 bytes = 1.5 TB per day, for 90 days | 135 TB | 405 TB |
| Notification metadata | 1B x 1 KB = 1 TB per day, for 90 days | 90 TB | 270 TB |
| Delivery state | 7.5B x 200 bytes = 1.5 TB per day, for 14 days | 21 TB | 63 TB |

The numbers lead to three conclusions:

- **Large sends need pacing:** A push to 100M users in 10 minutes needs 100M / 600 = 167k sends per second. The normal push peak is 2.2B / 86,400 x 5 = 127k per second. One campaign can therefore exceed all other push traffic. Spread over 60 minutes, it needs only 28k per second.
- **Provider calls set the push fleet size:** At 294k sends per second (127k + 167k) and 100 ms per call, about 29,400 calls are in flight. A worker that holds 200 open calls means about 147 workers. A push topic with 256 partitions leaves room to grow.
- **Log bandwidth is modest:** 434k jobs per second x 500 bytes is about 217 MB per second before replication and before any campaign. Provider latency and storage writes are the harder limits.

**API:**

```text
POST /v1/notifications                    -> 202 {notification_id}
  idempotency_key, template_id, category, recipient {type, id or ids},
  channels, payload, priority, scheduled_at, expiry_at, collapse_key

GET    /v1/notifications/{id}             -> state and counts by status
DELETE /v1/notifications/{id}             -> cancels work that has not been sent

GET  /v1/inbox?cursor=&limit=             -> items, next_cursor, unread_count
POST /v1/inbox/read                       {notification_ids} or {read_up_to}

GET  /v1/preferences
PUT  /v1/preferences                      {category, channel, enabled, quiet_hours}

POST /internal/provider-callbacks/{provider}   delivered, bounced, invalid token
```

- The create call returns 202 only after the request is durable.
- A repeated key with the same body returns the original ID. The same key with a different body returns 409.
- The platform returns 429 with a retry time when a producer is over quota.
- The platform takes the producer identity from service authentication. It does not trust a field in the body.
- The template registry decides the highest priority that a producer may use. Otherwise every team would mark its messages critical.

**Data model:**

| Data | Key | Main fields | Store and reason |
|---|---|---|---|
| Notification | notification_id | producer, body hash, template version, payload, audience reference, priority, scheduled_at, expiry_at, state | Sharded relational store, because the row and its outbox entry need one transaction |
| Outbox | shard, sequence | notification_id, event type, published flag | Same shard as the notification |
| Preference | user_id | category and channel switches, quiet hours, time zone, version | Strongly consistent key-value or relational store, because it records consent |
| Device | user_id, device_id | push token, platform, last seen | Key-value store |
| Delivery | notification_id, recipient_id, channel, destination_id | status, attempts, lease owner, lease expiry, provider message ID | Partitioned wide-column store with conditional writes and a 14-day TTL |
| Inbox | user_id, created_at descending, notification_id | template ID, small parameters, read flag | Wide-column store, because the main query reads one user's newest rows |
| Broadcast | segment_id, created_at descending | notification_id, expiry_at | Small replicated table that is easy to cache |
| Fan-out chunk | notification_id, chunk_id | audience version, cursor, status, lease | Key-value store for checkpoints |

Three details prevent common bugs:

- **Notification ID:** The ID is a hash of the producer ID and the idempotency key. A retry then reaches the same shard and the same row. The uniqueness check, the metadata and the outbox entry stay in one local transaction. A random ID would put the check and the row on different shards.
- **Inbox key:** The key uses the creation time saved in the notification. If a worker used its own clock, a repeated job would write a second row.
- **Push delivery key:** The key includes the device. One failed phone can then retry without a second alert on the tablet.

**Architecture:**

```text
 product services
       |
       v
 [gateway: auth, quota] --> [ingestion] --one transaction--> [notification DB + outbox]
                                                                      |
                             [scheduler: due rows] --> [outbox publisher]
                                                                      |
                                                                      v
                                                    log: accepted.{critical|normal|bulk}
                                                                      |
 [preferences] --\                                                    v
 [segments]    ----------------------------------------------> [fan-out workers]
 [policy]      --/                                                    |  checkpoints
                                                                      v
                            log: deliver.{channel}.{priority}, keyed by recipient
                 |                    |                     |                    |
                 v                    v                     v                    v
          [in-app worker]      [push worker]         [email worker]        [SMS worker]
                 |                    \                     |                    /
                 v                     +------- [delivery state store] ---------+
          [inbox store]                                     |
                 |                                          v
                 v                              outside providers --callbacks--> state
        [inbox API + live socket]
                                   failures --> retry topics --> dead letter queue
```

One normal notification takes this path:

1. The gateway authenticates the producer and checks its quota.
2. Ingestion validates the template and writes the notification and the outbox entry in one transaction. It then returns the ID.
3. The publisher reads the outbox and appends an event to the log for that priority. It may publish twice after a crash, and later steps tolerate that.
4. A fan-out worker resolves the audience, loads preferences in batches and applies policy. It emits one job per recipient, channel and destination.
5. A channel worker checks the expiry and a list of canceled notifications that have not expired yet. It then claims the delivery record, renders the template in the user's language and sends. Workers refresh the list every few seconds, so a cancel can miss sends in that short gap.
6. The worker saves the result and then commits its log offset. Provider callbacks later update the final status.

**Deep dives:**

### 1. Fan-out

Use three modes, and choose by audience size and by whether each user needs a record.

| Audience | Mode | Reason |
|---|---|---|
| Up to about 10,000 | Expand at once | The work is small and latency matters. |
| Larger, with push, email or SMS | Expand in paced chunks | Every recipient needs an outside send, so the work cannot be avoided. |
| Larger, in-app only, low priority | Keep one broadcast row and merge it at read time | It avoids up to 100M rows that many users never read. |

The threshold of 10,000 is a starting value. Tune it from measured lag and cost.

A large audience is split into chunks of 1,000 users, so 100M users become 100,000 chunks. Each chunk reads a fixed version of the segment, so membership changes do not skip or repeat users. A worker leases a chunk, emits its jobs, and then marks the chunk done. If it crashes first, another worker emits the same jobs again. The deterministic delivery keys make these repeats harmless.

The pacing service releases chunks at a rate that matches the provider quota and the campaign window. This keeps the backlog in the chunk table, where a cancel request can still stop it.

At read time, the inbox API merges the user's own rows with recent broadcasts for the user's segments. It caches the broadcast list, because many users share it. A small per-user record holds which broadcasts were read. The unread badge counts rows newer than the last visit and stops at 99, which avoids an exact global counter.

### 2. Duplicates and the crash window

Duplicates enter at four points, and each point needs its own guard.

| Point | Cause | Guard |
|---|---|---|
| Producer to API | The reply was lost and the producer retried | Hash of producer ID and idempotency key |
| Outbox to log | The publisher crashed before it saved progress | Consumers accept repeated events |
| Log to channel worker | The worker crashed or the partition moved | Conditional claim on the delivery key |
| Worker to provider | The provider accepted, and then the worker crashed | Provider idempotency key, or a policy by message class |

The delivery record moves through these states:

```text
PENDING --claim with lease--> SENDING --accepted--> SENT --callback--> DELIVERED
                                 |--temporary error--> RETRY_WAIT --> SENDING
                                 |--permanent error--> FAILED
                                 |--lease expired----> UNKNOWN
PENDING or RETRY_WAIT --> EXPIRED | SUPPRESSED | CANCELED
```

The claim is a conditional write that succeeds only when no valid lease exists. It carries an attempt number, and an old worker cannot overwrite a newer attempt.

The claim does not solve the fourth point. A worker can crash after the provider accepts the message and before the state is saved. The next worker sees an expired lease and cannot know whether the send happened. The answer depends on the channel:

- **In-app:** The write uses a deterministic key, so repeating it is safe.
- **Provider with an idempotency key:** Send again with the delivery key, and the provider drops the repeat.
- **Push with a collapse identifier:** Send again with the same identifier. A device can then replace the visible alert, although it may still alert twice.
- **Provider without either feature:** Query the provider by reference if it allows that. Otherwise apply the class policy. A login code is sent again, because a missing code locks the user out. A marketing SMS is not sent again, because a duplicate costs money and annoys people.

This is why the honest promise is at-least-once processing with user-visible effects that are close to once.

### 3. Retries

- **Temporary errors:** Timeouts, provider 5xx errors and 429 responses are retried. The delay uses exponential backoff with full jitter, and it respects a retry time from the provider.
- **Permanent errors:** An invalid token, a hard bounce or a malformed message is never retried. An invalid token also removes the device row.
- **Expiry:** Every attempt checks the expiry first. A login code that arrives an hour late has no value.
- **Placement:** Failed jobs move to delay topics such as 10 seconds, 1 minute, 10 minutes and 1 hour. A worker that slept in place would block every job behind it in the partition.
- **Limit:** After a set number of attempts, the job goes to a dead letter queue with its error. Operators fix the cause and replay it. Replay uses the same delivery key and checks expiry again.
- **Retry budget:** Retries may use at most about 20% of the traffic to a provider. A circuit breaker stops calls when the provider is clearly down. Without these limits, retries can keep an overloaded provider down.

Provider failover needs care. The second provider does not know the first provider's idempotency key. A clear rejection can fail over at once. A timeout is ambiguous, so only message classes that tolerate duplicates fail over after one.

### 4. Bursts and isolation

- The log absorbs a spike, so ingestion does not depend on provider speed.
- Each channel and priority pair has its own topic and worker pool. A bulk backlog cannot sit in front of a login code.
- Workers scale on the age of the oldest message as well as on lag. CPU is a poor signal, because workers mostly wait for the network.
- Quotas act at three levels: producer, user and channel, and provider.
- When a provider slows down, workers lower their concurrency. The scheduler then pauses bulk chunks first and delays normal messages next. Critical capacity is reserved.
- Preference reads are batched. At 290k recipients per second and 100 users per batch, the store sees about 2,900 batch calls per second.

One user can also become a hot spot. If a post gets 50,000 likes, the author should not get 50,000 alerts. The platform groups events by user and collapse key over a short window. It updates one inbox row and sends a push at growing intervals. The 50,000 events have different notification IDs, so the grouped row cannot use them in its key. It uses the collapse key in place of the notification ID and the start of the window as its creation time. The key then stays fixed while the count grows. The worker records which events it has counted, so a repeated job does not raise the count twice.

### 5. Preferences and consent

The fan-out worker checks preferences early, because this avoids useless jobs. The channel worker checks consent again just before sending, because a bulk job may wait for an hour. The second check reads the authoritative store or a cache that is invalidated by version. If consent cannot be read, optional messages wait and are not sent. Critical security messages follow a separate policy that legal and product teams own.

Quiet hours use the user's time zone. A normal message is deferred to the end of quiet hours, and it is dropped if it expires first.

### 6. Scheduling

Scheduled rows are indexed by minute bucket and shard. Scheduler workers lease a shard, read the due buckets and add outbox entries. Many campaigns start on the hour, so the shard number spreads that load. Because the notification state changes with a conditional write, two schedulers cannot both release the same row.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| At-least-once with deduplication | It never silently drops accepted work. | A rare duplicate is possible at a provider. | A marketing SMS can use at-most-once after an unclear result. |
| Expand on write for small audiences | Inbox reads are fast and simple. | Each recipient costs a write. | Large in-app broadcasts use a merge at read time. |
| Outbox in the database | The row and the event cannot disagree. | It adds a publisher and a short delay. | Change data capture can replace polling at higher volume. |
| Separate topics by channel and priority | Failures and backlogs stay contained. | There are more topics and some idle capacity. | Low-volume channels can share a pool. |
| Strong consistency for consent | An opt-out takes effect quickly. | Writes are slower and depend on one home region. | Analytics and delivery counts can be eventually consistent. |
| Rendering in the channel worker | Log messages stay small, and the text is current. | Each send does more work. | A large campaign can render once per language and variant. |
| Longer window for bulk sends | It needs about 6 times less peak capacity (60 minutes against 10). | Some users hear later. | Breaking news needs a short window and reserved capacity. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| An ingestion server dies before the commit | The producer gets no reply. | The producer retries with the same key. |
| The outbox publisher dies | New events are delayed, and none are lost. | Another publisher takes the shard lease. |
| A fan-out worker dies in a chunk | Some jobs are emitted twice. | The chunk is leased again, and delivery keys remove repeats. |
| A channel worker dies during a send | The result is unknown. | The channel and class policy from deep dive 2 applies. |
| A provider is down | One channel builds a backlog. | The breaker opens, bulk work pauses, and safe classes fail over. |
| One job always crashes its worker | It blocks a partition. | The attempt count sends it to the dead letter queue. |
| A bad template reaches production | Many users get broken text. | Staged rollout, a stop switch per template and a version rollback limit the harm. |
| A producer has a loop | Users get spam. | Producer quotas and per-user caps stop it. |
| A region fails | Its users wait or get rare duplicates. | Another region takes ownership after fencing. |

For regions, each user has one home region that owns fan-out and delivery for that user. Durable data is copied to a second region. During failover, an ownership epoch increases and workers with an older epoch lose the right to claim. Asynchronous copies can miss the last few seconds of state, so the message class again decides whether to resend.

Watch these signals:

- **User-facing latency:** Track accept-to-handoff time at p50 and p99 by channel and priority. Alert on this first.
- **Completeness:** Compare accepted jobs with the sum of all final states. A growing gap means that work is stuck or lost.
- **Queues:** Track the oldest message age, lag, retry volume and dead letter count.
- **Providers:** Track error rate, timeouts, throttling and callback delay.
- **Duplicates:** Count suppressed repeats and deliveries in the UNKNOWN state.
- **User harm:** Track opt-outs, spam reports and notifications per user. A technically healthy campaign can still be a bad one.
- **Synthetic checks:** Send test notifications to owned accounts on every channel each minute.

Long-term upkeep also matters at E5. Give each template an owner, test replay in regular drills, and publish cost per producer. Privacy deletion must reach the inbox, metadata and logs, and payloads should not hold secrets.

**Follow-ups:**

1. **Which storage, and why?** Use a sharded relational store for metadata with its outbox, because they need a transaction. Use a wide-column store for inbox and delivery rows, because the volume is high and the access is by key. Use a strongly consistent store for consent. Use a durable log for work in motion, but do not treat it as the long-term record.
2. **Which fan-out?** Expand small audiences at once, pace large external sends in chunks, and merge large in-app broadcasts at read time.
3. **How do you handle high traffic?** Buffer in the log, isolate by channel and priority, scale on message age, pace bulk work, and shed in the order bulk and then normal.
4. **How do you make it reliable?** Use the outbox, leases, deterministic keys, bounded retries with jitter, a dead letter queue and tested replay.
5. **What if a worker crashes after the provider accepts?** The state becomes UNKNOWN. A provider key makes a resend safe. Without one, the message class decides between a possible duplicate and a possible loss.
6. **What if a user opts out during a campaign?** The second consent check stops every send that has not started. A message already handed to the provider cannot be recalled.
7. **What about 50,000 likes?** Group them under one collapse key, update a single inbox row and limit the push rate.
8. **What if a region fails during a send?** Move ownership with a higher epoch, resume from the copied chunk checkpoints and accept rare duplicates for classes that allow them.
9. **How do you add a channel?** Add a topic, a worker that implements the shared claim and send interface, templates and a preference switch. Ingestion and fan-out logic stay the same.

**What a strong answer shows at each level:**

The report confirms only the E5 emphasis on upkeep, trade-offs and live problems. The rest is a coaching estimate.

- **E4:** The candidate draws a correct asynchronous pipeline with queues, stores, retries and basic deduplication. They need some prompts to find failure cases.
- **E5:** The candidate narrows the scope early and uses numbers to choose. They find the crash window without a hint, isolate priorities, explain what to monitor, and say how the team would run and change the system for years.
- **E6:** The candidate also covers regional ownership, producer governance, cost attribution, migration of existing teams and a staged plan. They set clear contracts between teams.
