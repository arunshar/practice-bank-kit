# h053: Notification system for events and batches, design answer

The source gives tens of millions of notifications per day, a batch of 10 million rows, 100 SMS per second for one provider account and a seven-day audit log. Every other number here is an assumption for practice, so say your own numbers aloud and confirm them.

**Main idea:** Build two front halves and one shared delivery layer. The event pipeline is built for speed and correctness for one person. The batch pipeline is built for control and pacing over millions of people. They meet at the channel workers, where separate queues and reserved capacity stop a promotion from delaying a lock code.

**Plan for 60 minutes:** Spend 6 minutes on scope, 5 on arithmetic, 6 on the API and data model, and 13 on the diagram and the two paths. Use 22 minutes for deep dives, and keep 8 for failures and questions.

**Clarify:**

| Question | Choice here |
|---|---|
| Which messages are urgent? | Lock codes and login codes are critical. Confirmations are normal. Promotions are bulk. |
| How large is a batch? | The largest one has 10 million rows, and it must not delay a booking confirmation. |
| Is a duplicate worse than a loss? | A booking confirmation must never arrive twice, which the source states. A lost lock code is worse than a second copy of it. A duplicate promotion is worse than a lost one. |
| What does X delivery mean? | It is a direct message to a linked account that opted in, or one public post from a company account. |
| Who controls consent? | Users set it by category and channel. Promotions need an opt-in. |
| Do quiet hours apply to every message? | One global rule holds back promotions and reminders. Lock codes, login codes and fresh confirmations go out at once. |
| Must a campaign be stoppable? | Yes. Its owner can pause or cancel it while it runs. |

The functional scope covers event sends, scheduled sends, campaigns, templates in many languages, preferences with quiet hours, and delivery status. The quality targets are no silent loss after acceptance, a p99 handoff of 5 seconds for critical and 60 seconds for normal messages, and strict isolation from bulk work.

**Scale:**

One day has 86,400 seconds, and the event peak is 10 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Event notifications | 2M bookings x 10 + 10M others | 30M per day |
| Event notification rate | 30M / 86,400, then x 10 | 350/s average, 3.5k/s peak |
| Event deliveries | 30M x 1.5 channels = 45M per day | 520/s average, 5.2k/s peak |
| Batch deliveries | 20M per day, one channel each | 2 batches of 10M rows |
| Largest batch, one hour | 10M / 3,600 s | 2.8k/s |
| Largest batch, five minutes | 10M / 300 s | 33.3k/s |
| Notification rows | 30M x 1 KB x 7 days | 210 GB |
| Rows that wait for a later send | 2M bookings x 3 rows x 30 days x 1 KB | 180 GB |
| Delivery rows | (45M + 20M) x 300 bytes x 7 days | 137 GB |
| Status audit log | 65M x 4 changes x 200 bytes x 7 days | 364 GB |

The four storage rows add up to about 0.9 TB, or 2.7 TB with three copies. The waiting rows assume that three of the ten booking notifications are sent near the stay, and that a booking is made 30 days ahead on average.

These numbers lead to four conclusions:

- **Pacing decides the peak:** The largest batch in five minutes needs about 6 times the event peak. Over one hour, it needs about half of the event peak.
- **The worker fleet is small:** Peak events and one paced batch need 5.2k + 2.8k = 8.0k sends per second. At 100 ms per call, about 800 calls are open. With 200 open calls per worker, 4 workers are enough. Running 6 across three zones survives the loss of one zone.
- **Provider quotas are the real limit:** One SMS account allows 100 messages per second. A batch of 10 million rows would need 100,000 seconds there, which is about 28 hours. SMS is therefore the wrong channel for large promotions.
- **Scheduled sends make spikes:** Check-in times cluster on the hour. Suppose that 200,000 of 2 million daily codes share one release minute. A spread over 10 minutes needs 333 sends per second, so four SMS accounts are needed if all of them go by SMS.

SMS cost also matters. At an assumed price of $0.01 per message, a promotion to 10 million hosts costs $100,000. Email or push should therefore be the default for campaigns.

**API:**

```text
Event pipeline
  topic domain-events: {event_id, type: "booking.confirmed", booking_id, version, occurred_at}
  POST   /v1/notifications                 -> 202 {notification_id}
         idempotency_key, type, recipient_id, params_ref, send_at, expires_at
  DELETE /v1/notifications/{id}            -> cancels sends that have not started
  GET    /v1/notifications/{id}            -> status for each channel

Batch pipeline
  POST /v1/campaigns                       -> 201 {campaign_id, state: "DRAFT"}
       cohort_query, channels, window {start, end, local_time}, max_rate, schedule (optional)
       variants [{template_id, share}], test_share, holdout_share
  POST /v1/campaigns/{id}/test             -> sends to named employees
  POST /v1/campaigns/{id}/approve | start | pause | resume | cancel
  GET  /v1/campaigns/{id}                  -> state, planned, sent, skipped by reason, failed

Shared
  GET | PUT /v1/preferences                {category, channel, enabled}
  PUT  /internal/templates/{id}/versions   {locale, channel, body, parameters} -> new version
  POST /internal/callbacks/{provider}      delivered, bounced, invalid token, STOP reply
  GET  /internal/audit?user_id=            status changes of the last 7 days
```

- Product teams publish domain events, and a rules table maps each event type to notifications. The booking service then does not need to know about templates or channels.
- The direct call exists for senders that have no domain event, such as login codes.
- A repeated idempotency key with the same body returns the first ID. A different body returns 409.
- The notification type sets the class. A caller cannot mark a promotion as critical.
- A campaign needs approval from a second person before it can start.

**Data model:**

| Data | Key | Main fields | Store and reason |
|---|---|---|---|
| Notification | notification_id | type, class, recipient, params reference, send_at, expires_at, state | Sharded relational store, because the row and its outbox entry share one transaction |
| Schedule index | minute bucket, shard, notification_id | state | Same store, because due rows are read by time |
| Campaign | campaign_id | cohort query, snapshot path, template version, window, rate, state, approver | Relational store, because volume is low and state changes need transactions |
| Campaign chunk | campaign_id, chunk_id | file range, status, lease, counts | Key-value store for checkpoints |
| Cohort snapshot | campaign_id | user IDs, time zones | Files in object storage |
| Delivery | source_id, user_id, channel, destination | status, attempts, lease, provider message ID, test variant | Partitioned key-value store with conditional writes. A row expires seven days after its final state |
| Status audit log | user_id, time, delivery key | old status, new status, reason | Append-only log with a seven-day expiry |
| Template | template_id, version, locale, channel | body, parameter list, author | Relational store, because rows are few and a version never changes |
| Preference | user_id | category and channel switches, channels that bounced, language, time zone, version | Strongly consistent store, because it records consent |
| Destination | user_id, channel | email, phone, push tokens, linked X account, verified flag | Key-value store with encryption |

- **Deterministic IDs:** An event notification ID is a hash of event ID, notification type and recipient. For a campaign, the source ID is the campaign ID. The delivery key adds the channel and the destination, so a repeated job finds the same delivery row. The source builds one ID from the event, the user and the channel, which has the same effect.
- **No secrets in the pipeline:** The row holds a reference to the booking and the code version. It never holds the lock code, so queues, logs and dead letters cannot leak it.

**Architecture:**

```text
 EVENT PIPELINE                                BATCH PIPELINE
 [booking DB + outbox]   [direct API]          [campaign API: draft, test, approve]
          |                   |                              |
          v                   |                              v
   log: domain-events         |                [snapshot job] --> [object storage]
          |                   |                              |
          v                   v                              v
   [rules + planner] --> [notification DB]     [chunk scheduler: variant, window, rate, pause]
                          |  ^                               |
                   outbox |  | due rows                      v
                          v  |                 [chunk workers: consent, caps, dedupe]
                  [publisher / scheduler]                    |
                          |                                  |
                          v                                  v
            queue: {channel}.critical | {channel}.normal | {channel}.bulk
                                      |
                                      v
        [channel workers: email | SMS | push | X]  <-- [preferences, destinations]
            1 claim  2 recheck consent and state  3 render  4 rate limit  5 send
                 |                    |                       |
                 v                    v                       v
          [delivery store]     [outside providers]    [retry queues -> dead letters]
                 ^                    |
                 +---- callbacks -----+
```

The source uses other names for some boxes. Its event path is Kafka, then a notification router, then channel workers. The router is the planner here. Its batch path is a scheduler such as Airflow or cron, then a fan-out service, then channel workers. The scheduler starts the snapshot job for a planned campaign, and the chunk workers are the fan-out service.

**Only the batch path does these jobs:** It expands a cohort into users, it slows its own send rate on purpose, and it samples users for an A/B test. The event path knows its one user at the start and sends as soon as the message is due. Its only planned wait is a short random delay for lock codes.

**Path of a booking confirmation:**

1. The booking service saves the booking and an outbox row in one transaction. A confirmation cannot be lost between the two.
2. The outbox publisher appends `booking.confirmed` to the event log.
3. The planner applies the rules and creates one notification for the guest and one for the host. It reads preferences to pick the channels.
4. The publisher puts one job for each channel on the normal queue.
5. A channel worker claims the delivery row, checks consent, renders the template in the user's language and calls the provider.
6. The worker saves the result and then acknowledges the job. Callbacks later update the final status.

**Path of a lock code (the reported walkthrough):**

1. The planner sees the confirmed booking and writes a row with `send_at` equal to one hour before check-in.
2. When the row is due, the scheduler puts an event for it on the critical path.
3. The planner, in its role as router, reads the current preferences and picks the channel. This guest chose SMS. Reading them now and not at booking time respects a later change.
4. An SMS worker claims the delivery row, and a second copy of the job finds the claim and stops.
5. The worker checks the booking state and the code version, takes a token from the SMS rate limiter, and calls the provider with the delivery key.
6. The provider accepts, and the row becomes SENT. A later callback changes it to DELIVERED or BOUNCED. A bounce starts the next channel at once.

**Path of a promotion:**

1. A marketer creates a draft, sends a test, and gets approval.
2. A job runs the cohort query once and writes a fixed snapshot. Later changes to the cohort do not add or repeat users.
3. The snapshot is split into chunks of 1,000 users, so 10 million rows make 10,000 chunks.
4. The scheduler releases 1% of the chunks first, which is 100,000 users. It releases the rest at a set rate if errors and opt-outs stay low.
5. Chunk workers drop users who opted out, who lack a destination or who reached their weekly cap. They put the remaining jobs on the bulk queue.
6. The same channel worker code sends them, using bulk capacity only.

**Deep dives:**

### 1. What the two pipelines share

| Part | Event | Batch | Shared? |
|---|---|---|---|
| Trigger | Domain event or API call | Approved campaign | No |
| Audience | One user, known at once | Snapshot of a cohort | No |
| Main goal | Low latency | Steady throughput and control | No |
| Queue and worker pool | Critical and normal | Bulk | No |
| Templates, preferences, provider adapters, delivery states | Same | Same | Yes |

One shared adapter for each channel means that consent, retries and deduplication are written once. Separate queues and pools keep the workloads apart.

Queues alone are not enough, because both pipelines call the same providers. Three more limits are needed:

- **Quota split:** Each provider quota has a reserved part for critical and normal messages. Bulk work uses the rest, and its rate drops when event traffic rises. Deep dive 4 shows the limiter.
- **Sender split:** Promotions use a different email domain and a different SMS number from booking messages. Spam complaints about a promotion then do less harm to the delivery of confirmations.
- **Backlog location:** Unreleased campaign work stays in the chunk table and not in the queue. A pause or cancel takes effect quickly there.

### 2. The check-in lock code

This message is the hardest event, because a guest may be standing outside the door.

- **Timing:** The planner writes a row with `send_at` equal to one hour before check-in in the listing's time zone. It recomputes the row when the booking dates change. A random delay of up to 10 minutes spreads the spike, so the code arrives at least 50 minutes before check-in when nothing fails.
- **Late bookings:** If a guest books after the release time, the row is due at once and skips the random delay.
- **Fresh state:** Just before sending, the worker reads the booking state and the code version from their owner services. A canceled booking or an old version ends in SUPPRESSED. If the check-in has moved to a later time, the worker puts the row back on the schedule and does not send early.
- **Changed code:** A new code version creates a new event ID. The new message says that it replaces the earlier one.
- **Privacy:** Push shows only that check-in details are ready, because a phone can show it while locked. Email also links to the signed-in booking page.
- **Escalation:** If the guest has not opened the details 30 minutes before check-in, the system sends an SMS with the code. If that fails, it alerts support while time remains. Ask whether a release three hours before check-in is allowed, because it leaves more time for this step.
- **Fallback:** The booking page shows the code after the release time even when every message fails. Notifications are a convenience and the booking page is the record.

A cancellation can still arrive just after the last check. A sent message cannot be recalled, so the lock service must revoke the code itself. The notification system must not act as the access control.

### 3. Duplicates and the crash window

| Point | Cause | Guard |
|---|---|---|
| Event log to planner | The event is delivered twice | The notification ID is a hash of event, type and recipient |
| Chunk worker to queue | A chunk is leased again after a crash | The delivery key holds campaign, user, channel and destination |
| Queue to channel worker | The queue delivers a job twice | A conditional write claims the delivery row |
| Worker to provider | The worker dies after the provider accepts | Provider idempotency key, or a policy by class |

```text
PENDING --claim with lease--> SENDING --accepted--> SENT --callback--> DELIVERED | BOUNCED
                                 |--temporary error--> RETRY_WAIT --> SENDING
                                 |--permanent error--> FAILED
                                 |--lease expired----> UNKNOWN
PENDING or RETRY_WAIT --> EXPIRED | SUPPRESSED | CANCELED
```

The claim carries an attempt number, so a slow old worker cannot overwrite a newer attempt. The claim does not close the last gap. When a row becomes UNKNOWN, the system first uses the provider's idempotency key or status lookup, if one exists. Otherwise it follows the class:

- **Critical:** Send again. A second copy of the same code is harmless, and a missing code can leave a guest outside.
- **Booking confirmation:** The source rules out a second copy, so the worker does not send again blindly. It waits for the callback or asks the provider for the status. It repeats the send only when the provider says that it has no record of the first one. This class should therefore use a provider that supports idempotency keys or status lookup. If no answer comes, the row stays UNKNOWN and goes to a review list. The guest still sees the confirmed trip on the trip page.
- **Bulk:** Do not send again, because a repeated promotion costs money and annoys the host.

**At-least-once against exactly-once (the reported deep dive):**

| Order of steps in the worker | If it crashes between them | Name |
|---|---|---|
| Record the send, then call the provider | The message may be lost. | At most once |
| Call the provider, then record the send | The message may go out twice. | At least once |
| Claim with a lease, call with an idempotency key, then record | The retry uses the same key, and the provider drops the copy. | At least once, with one visible message |

The worker and the provider share no transaction. After a crash, the worker's own store looks the same whether or not the provider accepted the message. No local write can settle that question, so the provider has to help, either with a key or with a lookup. I therefore promise at-least-once processing with deduplication, and I do not promise exactly-once delivery.

**Where the keys live:** The source suggests Redis with an expiry for the deduplication keys. Redis is fast, but a failover can lose a recent key, and then a second copy can go out. I keep the claim in the durable delivery store and use Redis only as a first filter. In both stores the expiry must be longer than the longest time in which a job can be replayed. Seven days covers that here.

### 4. Rate limits, retries and fallback

**Token bucket:** Each provider account has one bucket in a shared store. For the example account, it gains 100 tokens per second. A worker takes a small group of tokens at a time, such as 10, so that it does not call the store for every message.

- **Shares:** Critical jobs take tokens first and may use all of them. Normal and bulk jobs share the rest, and normal jobs get at least three quarters of it.
- **Delay queue:** When no token is free, the worker does not wait in a loop. It gives up its claim, puts the job on a delay queue with the time at which a token should be free, and takes the next job. With a backlog of 6,000 normal jobs and 60 tokens per second for them, the last job waits 100 seconds.
- **Critical overflow:** A critical job that would wait more than 5 seconds goes to another account or to the next channel.

**Settings for each channel:** Retry rules live in configuration, and a change needs no release. These values are examples.

| Channel | First delay | Growth | Most retries | Stop after |
|---|---|---|---|---|
| SMS, critical | 1 s | 1, 5, 30 s | 3 | 1 minute, then the next channel |
| SMS, other | 30 s | doubles, up to 10 minutes | 5 | 1 hour |
| Push | 5 s | doubles, up to 5 minutes | 6 | `expires_at` |
| Email | 1 minute | doubles, up to 1 hour | 8 | 24 hours |
| X | 5 minutes | doubles, up to 1 hour | 4 | 24 hours |

**Rules for all channels:**

- Timeouts, provider 5xx errors and 429 responses are retried with exponential backoff and jitter.
- Invalid tokens, hard bounces and malformed messages are permanent, so they are not retried.
- Every attempt checks `expires_at` first. A login code that arrives an hour late is useless.
- Waiting jobs move to delay queues, so they do not block the jobs behind them.
- A circuit breaker stops calls to a failing provider. Email and SMS each have a second provider. A clear rejection can fail over at once, but a timeout follows the class policy above.
- Jobs that use up their attempts go to a dead letter queue. Replay keeps the same delivery key and checks expiry and consent again.

### 5. Campaign control

- **States:** A campaign moves through DRAFT, APPROVED, SNAPSHOTTED, RUNNING, PAUSED, and then DONE or CANCELED.
- **Pause:** The scheduler stops releasing chunks. Channel workers also read a cached campaign flag before each bulk send, so queued jobs stop within seconds.
- **Local time:** The snapshot groups users by time zone. Each group has its own release time, so 10 a.m. means 10 a.m. for every host.
- **Frequency cap:** An atomic counter for each user and week limits promotions across all campaigns. The reservation uses the delivery key, so a retry does not count twice.
- **Consent:** The chunk worker checks consent to avoid useless jobs. The channel worker checks it again, because hours may pass between the two.
- **Holdout:** A stable hash of user and campaign keeps a small group out, so that the team can measure the effect of the promotion.

**Sampling for an A/B test:** Only the batch path does this, because it holds the full audience before it sends.

1. The snapshot job hashes the campaign ID and the user ID into 10,000 slots. The slot decides whether the user is in the holdout, in the test or in the rest.
2. For a batch of 10 million rows, a 10% test gives two versions 500,000 users each. The variant is stored in the chunk file, so a restart cannot move a user to the other version.
3. The system sends the test group first and counts a user only when a send really starts. Users who opted out or reached their cap are not counted in either version.
4. After a fixed time, the team picks the better version and releases the other 90%.

The test size is enough for small differences. To see a click rate move from 2.0% to 2.1% with 80% power at the 5% level, each version needs about $16 \times 0.0205 \times 0.9795 / 0.001^2 \approx 321{,}000$ users.

### 6. Channel differences

| Channel | Destination | Special handling |
|---|---|---|
| Email | Verified address | Handle bounces and complaints, and include an unsubscribe link in promotions. |
| SMS | Verified phone number | Obey rates for each sender number and country, record STOP replies, and watch cost. |
| Push | One token for each device | Remove invalid tokens, and use a collapse key so that a newer alert replaces an older one. |
| X | Linked account, or one company account | Expect tight quotas and policy limits, so use it only for optional messages. |

Each provider sits behind one small adapter with `send`, `lookup` and `parse_callback`. The source's examples are SendGrid for email, Twilio for SMS, and APNs and FCM for push. Each channel has its own queue, so an SMS outage does not block email.

A public post on X is one delivery with no recipient list. It suits a broad announcement and does not go through cohort fan-out. A direct message needs a linked account and an opt-in. Lock codes, addresses and booking details never go to X. Check the current rules and quotas of the X API before you promise volume, because they can change.

### 7. Templates, languages and quiet hours

- **Versioned rows:** A template has one row for each version, language and channel. A published version never changes. An edit creates a new version, and a campaign pins the version that was approved.
- **Cache:** The worker compiles a template once and keeps the result in memory. The cache key holds the version, so the entry can never be out of date. Only the pointer to the active version has a short expiry. With 300 templates, 60 languages, 4 channels and 4 KB each, all of them take 288 MB, so a cache of the recently used ones is enough.
- **Language:** The worker uses the user's language, for example `fr-CA`. It falls back to `fr` and then to English. Dates, prices and times follow the same setting, and check-in times use the time zone of the listing.
- **Checks before publishing:** A test renders every language with sample values, so a missing parameter fails at publish time and not at send time.
- **Quiet hours:** The router computes the next allowed time in the user's zone and stores it as `send_at`. The channel worker checks again, because a job may have waited in a queue until after 9 p.m.

### 8. Status and the audit log

- **Public states:** The user of the API sees four states. PENDING and RETRY_WAIT are shown as queued, SENT as sent, DELIVERED as delivered, and a hard bounce as bounced. Other ends, such as SUPPRESSED, carry a reason.
- **Audit log:** Every state change appends one row with the time and the reason. Support can then answer why a guest got no message. Rows expire after seven days.
- **Bounce feedback:** A hard bounce or an invalid token writes to the preference store and turns that channel off for the user. The record says that the system did it. It stays apart from the user's own choice, so a newly verified address turns the channel on again.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Two pipelines with one delivery layer | Each path fits its goal, and channel logic is written once. | The shared layer needs careful isolation. | Split the delivery layer if one path needs its own release cycle or region. |
| Domain events with a rules table | The booking service stays simple. | One more hop, and rules need owners and tests. | Login codes use the direct API because every second counts. |
| Fixed cohort snapshot | Counts are exact and restarts are safe. | A user who joins later is missed. | A long-running campaign can use daily snapshots. |
| Fresh state check before a lock code | It avoids stale and canceled codes. | Sending depends on the booking service. | If that service is down, retry until close to check-in and then alert support. |
| Pacing over an hour | Peak capacity is 12 times lower than a five-minute send. | Some hosts hear later. | A safety notice needs a short window and the normal class. |
| Resend after an unclear result for critical messages | A guest is not locked out. | A rare duplicate appears. | Use a provider with idempotency keys. |
| No blind resend for a booking confirmation | The guest never gets a second copy. | A rare one is late or missing on that channel. | If the provider offers keys, a repeat is safe and the rule is not needed. |
| Claim in a durable store | A failover does not lose the key. | Each send costs one slower write. | Redis alone is fine for messages where a rare copy does no harm. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The planner stops | Event notifications are late. | The log keeps the events, and another planner resumes from the last offset. |
| The scheduler stops | Lock codes are not released. | Another scheduler takes the shard lease and reads overdue rows first. |
| A push provider is down | Push jobs wait. | Critical messages move to SMS, normal ones use email, and bulk pauses. |
| The preference store is down | Consent is unknown. | Bulk work waits. Critical messages follow a policy agreed with legal. |
| A template is broken | Many users get bad text. | The 1% first wave, a stop switch and template rollback limit the harm. |
| A producer loops | One user gets many messages. | A limit for each user and type stops it and alerts the owner. |
| A region fails | Its users wait. | A second region takes ownership with a higher epoch and resumes from copied state. |

Watch these signals:

- **Latency:** Track the time from event to provider handoff at p99 by class and channel. Page the team when critical messages miss 5 seconds.
- **Lock code coverage:** Count check-ins in the next hour whose code was not sent. This is the best single alert, because it measures real harm to guests.
- **Completeness:** Compare confirmed bookings with their notification rows, and compare accepted jobs with final states.
- **Queues:** Track the age of the oldest job, the retry volume and the dead letter count.
- **Providers:** Track errors, throttling, callback delay, bounces and spam complaints. Alert when the delay queue of one account grows for more than a few minutes.
- **Campaign health:** Track opt-outs, skips by reason and cost. Pause a campaign automatically when a limit is crossed.
- **Synthetic checks:** Send a test message on each channel every minute to accounts that the team owns.

**Follow-ups:**

1. **How do you make sends idempotent?** Every delivery has a fixed key from the event, the user, the channel and the destination. A conditional write lets one worker claim it, and the same key goes to the provider. This is at-least-once processing. Exactly-once delivery would need a transaction that includes the provider, and providers do not offer one.
2. **What does only the batch path do?** It expands the cohort, paces itself and samples users for A/B tests. To test two versions, I hash users into fixed groups, send a 10% test first, and release the better version to the rest.
3. **Why not one queue?** A batch of 10 million rows would sit in front of a lock code. Separate queues, worker pools and quota shares prevent that.
4. **What if a worker crashes after the SMS is accepted?** The row becomes UNKNOWN. The system checks with the provider if it can. Otherwise it resends a lock code, because a second copy does no harm. It does not resend a booking confirmation, because the guest must not get two.
5. **What if the booking is canceled while the job waits?** The worker reads the booking state just before sending and suppresses the job. If the message already left, the lock service still revokes the code.
6. **How do you stop a bad campaign?** The owner pauses it. The scheduler stops new chunks, and workers skip queued jobs. Messages already at the provider cannot be recalled, which is why the first wave is only 1%.
7. **What does a host who opts out get?** Every send that starts after the change is saved is skipped. A message already handed to the provider may still arrive.
8. **What if push is down for 30 minutes?** The breaker opens. Lock codes move to SMS, confirmations go by email, and promotions pause. On recovery, expired jobs are dropped and the backlog drains at a controlled rate.
9. **How do you use X?** Use direct messages for linked accounts that opted in, or one public post. Private details never go there.
10. **How do you send at 10 a.m. local time?** Group the snapshot by time zone and release each group separately. Users with no known zone use the zone of their listing.
11. **How do you prove that no confirmation was lost?** Run a job every few minutes that joins confirmed bookings to notification rows. It recreates any missing row with the same deterministic ID, so the repair is safe to repeat.

**What a strong answer shows at each level:**

The source tags no level. The split below is a coaching estimate.

- **G7:** The candidate draws both pipelines with queues, workers, retries and preferences. They separate urgent and bulk work, they name what only the batch path does, and they deduplicate with an idempotency key.
- **G8:** The candidate uses arithmetic to justify pacing. They find the crash window without help, recheck booking state for lock codes, and treat provider quotas as a shared resource.
- **G9 and above:** The candidate also covers sender reputation, campaign approval, regional ownership, cost for each channel and clear contracts with product teams. They say what to build first and what to leave out.

**Common mistakes:** Some candidates design only one pipeline and call the batch a loop over it. Others put the lock code in the message payload, promise exactly-once delivery, forget the provider's rate limit, or treat X like email.
