# h053: Notification system for events and batches, design answer

The source gives no scale. Every number here is an assumption for practice, so say your own numbers aloud and confirm them.

**Main idea:** Build two front halves and one shared delivery layer. The event pipeline is built for speed and correctness for one person. The batch pipeline is built for control and pacing over millions of people. They meet at the channel workers, where separate queues and reserved capacity stop a promotion from delaying a lock code.

**Plan for 60 minutes:** Spend 6 minutes on scope, 5 on arithmetic, 6 on the API and data model, and 13 on the diagram and the two paths. Use 22 minutes for deep dives, and keep 8 for failures and questions.

**Clarify:**

| Question | Choice here |
|---|---|
| Which messages are urgent? | Lock codes and login codes are critical. Confirmations are normal. Promotions are bulk. |
| How large is a cohort? | A host cohort has about 5 million users, and the limit is 50 million. |
| Is a duplicate worse than a loss? | A lost lock code is worse than a duplicate. A duplicate promotion is worse than a lost one. |
| What does X delivery mean? | It is a direct message to a linked account that opted in, or one public post from a company account. |
| Who controls consent? | Users set it by category and channel. Promotions need an opt-in. |
| Must a campaign be stoppable? | Yes. Its owner can pause or cancel it while it runs. |

The functional scope covers event sends, scheduled sends, campaigns, preferences and delivery status. The quality targets are no silent loss after acceptance, a p99 handoff of 5 seconds for critical and 60 seconds for normal messages, and strict isolation from bulk work.

**Scale:**

One day has 86,400 seconds, and the event peak is 10 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Event notifications | 2M bookings x 10 + 80M others | 100M per day |
| Event notification rate | 100M / 86,400, then x 10 | 1.2k/s average, 11.6k/s peak |
| Event deliveries | 100M x 1.5 channels = 150M per day | 1.7k/s average, 17.4k/s peak |
| Host campaign, one channel | 5M / 3,600 s | 1.4k/s over one hour |
| Largest campaign, one hour | 50M / 3,600 s | 13.9k/s |
| Largest campaign, five minutes | 50M / 300 s | 167k/s |
| Notification rows | 100M x 1 KB x 90 days | 9 TB, or 27 TB with 3 copies |
| Delivery rows | (150M + 100M) x 300 bytes x 90 days | 6.75 TB, or about 20 TB with 3 copies |

These numbers lead to four conclusions:

- **Pacing decides the peak:** The largest campaign in five minutes needs almost 10 times the event peak. Over one hour, it needs less than the event peak.
- **The worker fleet is small:** Peak events and one paced campaign need 17.4k + 13.9k = 31.3k sends per second. At 100 ms per call, about 3,130 calls are open. With 200 open calls per worker, 16 workers are enough. Running 24 across three zones survives the loss of one zone.
- **Provider quotas are the real limit:** SMS and X limits are usually far below what the workers can send. Ask for the contract limits early.
- **Scheduled sends make spikes:** Check-in times cluster on the hour. If 200,000 of 2 million daily codes share one release minute, a spread over 10 minutes needs only 333 sends per second.

SMS cost also matters. At an assumed price of $0.01 per message, a promotion to 5 million hosts costs $50,000. Email or push should therefore be the default for campaigns.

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
       cohort_query, template_id, channels, window {start, end, local_time}, max_rate
  POST /v1/campaigns/{id}/test             -> sends to named employees
  POST /v1/campaigns/{id}/approve | start | pause | resume | cancel
  GET  /v1/campaigns/{id}                  -> state, planned, sent, skipped by reason, failed

Shared
  GET | PUT /v1/preferences                {category, channel, enabled, quiet_hours}
  POST /internal/callbacks/{provider}      delivered, bounced, invalid token, STOP reply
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
| Delivery | source_id, user_id, channel, destination | status, attempts, lease, provider message ID | Partitioned key-value store with conditional writes and a 90-day expiry |
| Preference | user_id | category and channel switches, quiet hours, time zone, version | Strongly consistent store, because it records consent |
| Destination | user_id, channel | email, phone, push tokens, linked X account, verified flag | Key-value store with encryption |

- **Deterministic IDs:** An event notification ID is a hash of event ID, notification type and recipient. For a campaign, the source ID is the campaign ID. A repeated job therefore finds the same delivery row.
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
   [rules + planner] --> [notification DB]     [chunk scheduler: window, rate, pause]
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

**Path of a booking confirmation:**

1. The booking service saves the booking and an outbox row in one transaction. A confirmation cannot be lost between the two.
2. The outbox publisher appends `booking.confirmed` to the event log.
3. The planner applies the rules and creates one notification for the guest and one for the host. It reads preferences to pick the channels.
4. The publisher puts one job for each channel on the normal queue.
5. A channel worker claims the delivery row, checks consent, renders the template in the user's language and calls the provider.
6. The worker saves the result and then acknowledges the job. Callbacks later update the final status.

**Path of a promotion:**

1. A marketer creates a draft, sends a test, and gets approval.
2. A job runs the cohort query once and writes a fixed snapshot. Later changes to the cohort do not add or repeat users.
3. The snapshot is split into chunks of 1,000 users, so 5 million hosts make 5,000 chunks.
4. The scheduler releases 1% of the chunks first. It releases the rest at a set rate if errors and opt-outs stay low.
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

- **Quota split:** Each provider quota has a reserved part for critical and normal messages. Bulk work uses the rest, and its rate drops when event traffic rises.
- **Sender split:** Promotions use a different email domain and a different SMS number from booking messages. Spam complaints about a promotion then do less harm to the delivery of confirmations.
- **Backlog location:** Unreleased campaign work stays in the chunk table and not in the queue. A pause or cancel takes effect quickly there.

### 2. The check-in lock code

This message is the hardest event, because a guest may be standing outside the door.

- **Timing:** The planner writes a row with `send_at` equal to 3 hours before check-in in the listing's time zone. It recomputes the row when the booking dates change. A random delay of up to 10 minutes spreads the spike.
- **Late bookings:** If a guest books after the release time, the row is due at once and skips the random delay.
- **Fresh state:** Just before sending, the worker reads the booking state and the code version from their owner services. A canceled booking or an old version ends in SUPPRESSED. If the check-in has moved to a later time, the worker puts the row back on the schedule and does not send early.
- **Changed code:** A new code version creates a new event ID. The new message says that it replaces the earlier one.
- **Privacy:** Push shows only that check-in details are ready, because a phone can show it while locked. Email also links to the signed-in booking page.
- **Escalation:** If the guest has not opened the details one hour before check-in, the system sends an SMS with the code. If that fails, it alerts support while time remains.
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
PENDING --claim with lease--> SENDING --accepted--> SENT --callback--> DELIVERED
                                 |--temporary error--> RETRY_WAIT --> SENDING
                                 |--permanent error--> FAILED
                                 |--lease expired----> UNKNOWN
PENDING or RETRY_WAIT --> EXPIRED | SUPPRESSED | CANCELED
```

The claim carries an attempt number, so a slow old worker cannot overwrite a newer attempt. The claim does not close the last gap. When a row becomes UNKNOWN, the system first uses the provider's idempotency key or status lookup, if one exists. Otherwise it follows the class:

- **Critical and normal:** Send again, because a second lock code or confirmation is harmless.
- **Bulk:** Do not send again, because a repeated promotion costs money and annoys the host.

This gives at-least-once processing with few visible duplicates. It is not exactly-once delivery.

### 4. Retries and fallback

- Timeouts, provider 5xx errors and 429 responses are retried with exponential backoff and jitter.
- Invalid tokens, hard bounces and malformed messages are permanent. The worker also marks that destination as invalid.
- Critical jobs retry after about 1, 5 and 30 seconds, and then they move to the next channel. Normal jobs can wait minutes.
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

### 6. Channel differences

| Channel | Destination | Special handling |
|---|---|---|
| Email | Verified address | Handle bounces and complaints, and include an unsubscribe link in promotions. |
| SMS | Verified phone number | Obey rates for each sender number and country, record STOP replies, and watch cost. |
| Push | One token for each device | Remove invalid tokens, and use a collapse key so that a newer alert replaces an older one. |
| X | Linked account, or one company account | Expect tight quotas and policy limits, so use it only for optional messages. |

A public post on X is one delivery with no recipient list. It suits a broad announcement and does not go through cohort fan-out. A direct message needs a linked account and an opt-in. Lock codes, addresses and booking details never go to X. Check the current rules and quotas of the X API before you promise volume, because they can change.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Two pipelines with one delivery layer | Each path fits its goal, and channel logic is written once. | The shared layer needs careful isolation. | Split the delivery layer if one path needs its own release cycle or region. |
| Domain events with a rules table | The booking service stays simple. | One more hop, and rules need owners and tests. | Login codes use the direct API because every second counts. |
| Fixed cohort snapshot | Counts are exact and restarts are safe. | A user who joins later is missed. | A long-running campaign can use daily snapshots. |
| Fresh state check before a lock code | It avoids stale and canceled codes. | Sending depends on the booking service. | If that service is down, retry until close to check-in and then alert support. |
| Pacing over an hour | Peak capacity is 12 times lower than a five-minute send. | Some hosts hear later. | A safety notice needs a short window and the normal class. |
| Resend after an unclear result for critical messages | A guest is not locked out. | A rare duplicate appears. | Use a provider with idempotency keys. |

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
- **Providers:** Track errors, throttling, callback delay, bounces and spam complaints.
- **Campaign health:** Track opt-outs, skips by reason and cost. Pause a campaign automatically when a limit is crossed.
- **Synthetic checks:** Send a test message on each channel every minute to accounts that the team owns.

**Follow-ups:**

1. **Why not one queue?** A 5-million-user promotion would sit in front of a lock code. Separate queues, worker pools and quota shares prevent that.
2. **What if a worker crashes after the SMS is accepted?** The row becomes UNKNOWN. The system checks with the provider if it can. Otherwise it resends, because a second copy of a lock code does no harm.
3. **What if the booking is canceled while the job waits?** The worker reads the booking state just before sending and suppresses the job. If the message already left, the lock service still revokes the code.
4. **How do you stop a bad campaign?** The owner pauses it. The scheduler stops new chunks, and workers skip queued jobs. Messages already at the provider cannot be recalled, which is why the first wave is only 1%.
5. **What does a host who opts out get?** Every send that starts after the change is saved is skipped. A message already handed to the provider may still arrive.
6. **What if push is down for 30 minutes?** The breaker opens. Lock codes move to SMS, confirmations go by email, and promotions pause. On recovery, expired jobs are dropped and the backlog drains at a controlled rate.
7. **How do you use X?** Use direct messages for linked accounts that opted in, or one public post. Private details never go there.
8. **How do you send at 10 a.m. local time?** Group the snapshot by time zone and release each group separately. Users with no known zone use the zone of their listing.
9. **How do you prove that no confirmation was lost?** Run a job every few minutes that joins confirmed bookings to notification rows. It recreates any missing row with the same deterministic ID, so the repair is safe to repeat.

**What a strong answer shows at each level:**

The source tags no level. Reports about the process say that candidates at G7 and above get one design round, and those at G9 and above get two. The split below is a coaching estimate.

- **G7:** The candidate draws both pipelines with queues, workers, retries and preferences. They separate urgent and bulk work, and they deduplicate with an idempotency key.
- **G8:** The candidate uses arithmetic to justify pacing. They find the crash window without help, recheck booking state for lock codes, and treat provider quotas as a shared resource.
- **G9 and above:** The candidate also covers sender reputation, campaign approval, regional ownership, cost for each channel and clear contracts with product teams. They say what to build first and what to leave out.

**Common mistakes:** Some candidates design only one pipeline and call the batch a loop over it. Others put the lock code in the message payload, promise exactly-once delivery, or treat X like email.
