# i037: Comment notification service for Pin owners, design answer

The numbers in this answer are assumptions made for practice, because the source gives none. Say your own numbers aloud and confirm them.

**Main idea:** Record every comment event once, and let one policy state machine decide what it becomes. The event becomes a single push, a line in a combined notice for its Pin, or a line in the recipient's digest. All three outcomes spend one push budget. Delivery is a separate stage that knows nothing about viral Pins.

**Clarify:**

Settle the product rules first, before you draw any component.

| Question | Choice here |
|---|---|
| Who is notified? | The Pin owner is notified, and never about their own comment. |
| What makes a Pin viral? | The 6th eligible comment within 10 minutes does. |
| When does a combined notice close? | It closes after 30 minutes, or after 10 minutes of silence if that comes first. |
| When do single pushes resume? | They resume if at most 2 comments arrived in the 10 minutes before a notice closes. A comment that arrives while no notice is open repeats this check. |
| What is the cap, and what does it cover? | It is 12 per hour and 40 per day across all of the owner's Pins. Single pushes may use only the first 10 hourly and 30 daily slots. |
| What happens above the cap? | The comments join a digest that is sent when a slot frees up. |
| May comments be lost? | No. Each one appears in the in-app list and is counted in exactly one notice, unless it is deleted first or its owner mutes the Pin or turns push off. |
| How fast is a single push? | It is handed to the provider within 10 seconds at p99. |

Two relations between these numbers matter:

- **The viral threshold sits below the hourly cap:** If a Pin became viral only at 100 comments, the cap would run out long before the combined path began.
- **The cap must cover all Pins:** A cap for each Pin does not protect an owner with 20 active Pins.

**Scale:**

One day has 86,400 seconds, and the peak is 5 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Comments | 50M / 86,400, then x 5 | 579/s average, 2,894/s peak |
| Eligible comments | 50M x 0.9 = 45M per day, then the peak | 2,604/s peak |
| Upper bound on pushes | 45M x 0.7 = 31.5M per day | 365/s average, 1,823/s peak |
| Open provider calls | 1,823/s x 100 ms per call | About 182 calls at once |
| Event rows | 45M x 200 bytes per day | 9 GB per day |
| Event rows for 7 days | 9 GB x 7, then x 3 copies | 63 GB, then 189 GB |
| Aggregate timers | 100,000 open notices / 1,800 s | About 56 closings per second |

These totals are small. The hard part is concentration, because one viral Pin sends 1,000 events per second to a single recipient. The usual word is fan-out, but the pressure here is many events reaching one owner.

Suppose that each event took its own transaction of 5 ms on the owner's row. Then 1,000 events would need 5 seconds of work every second, and the queue would never drain. If the worker commits a batch every 500 ms, the same load is 2 transactions per second with 500 events each. At an assumed 30 ms per batch, that is 60 ms of work per second.

The policy changes the push count much more. A burst of 30,000 comments in 10 minutes gives at most 5 single pushes and 1 combined notice, which is 6 pushes in place of 30,000. The count is lower when some single pushes are still unclaimed at the switch, because they join the notice.

**API:**

The main input is an event, so the public API stays small.

```text
Event from the comment service (through its outbox):
  comment.created {event_id, comment_id, pin_id, actor_id, occurred_at}
  comment.deleted {event_id, comment_id, pin_id, occurred_at}

GET  /v1/notifications?cursor=&limit=   -> in-app items, next_cursor, unread_count
POST /v1/notifications/read             {read_up_to}
GET  /v1/notification-settings
PUT  /v1/notification-settings          {comment_push: on|off, quiet_hours, time_zone}
PUT  /v1/pins/{pin_id}/mute             {muted: true|false}
PUT  /v1/devices/{device_id}            {platform, push_token}
```

- The comment service writes the comment and its outbox row in one transaction. A crash therefore cannot save a comment and lose its event.
- The `event_id` is stable across retries, because it is derived from the comment ID and the event type.
- User endpoints take the user ID from the login session and never from the request body.

**Data model:**

All policy tables are sharded by `recipient_id`. One local transaction can then update the event, the mode, the budget and the notice.

| Table | Key | Main fields |
|---|---|---|
| comment_event | recipient_id, event_id | pin_id, comment_id, actor_id, occurred_at, assigned_to, deleted |
| pin_policy | recipient_id, pin_id | mode, counts per minute for the last 10 minutes, current window_seq |
| aggregate | recipient_id, pin_id, window_seq | state, count, sample actors, opened_at, last_event_at, flush_at |
| digest | recipient_id, digest_seq | state, count, count for each Pin, flush_at |
| push_budget | recipient_id | notification ID and time of each grant in the last 24 hours, at most 40 |
| notification | recipient_id, notification_id | kind, payload, state, expires_at |
| delivery | notification_id, device_id | state, attempts, lease expiry, provider message ID |
| outbox | shard, sequence | notification_id, published flag |

- **Store:** I would use a sharded relational store, because the policy needs a short transaction over several rows of one recipient. At peak, 2,604 events per second with about 4 row writes each is 10,400 row writes per second. Over 16 shards that is about 650 per shard, before batching.
- **Window key:** The window is a sequence number that opens with the first combined comment. A clock-aligned window could close one minute after a burst starts.
- **Assignment:** `assigned_to` names the one notice that covers an event. The count in a notice must equal the number of live rows assigned to it, which gives us a direct correctness check.
- **Deterministic IDs:** The ID of a single notice is a hash of the event ID. The ID of a combined notice is a hash of recipient, Pin and window_seq.

**Architecture:**

```text
 [comment service: comment + outbox]
              |
              v
   log: comment.events (key = pin_id)
              |
              v
   [resolver] <---- Pin-to-owner cache <---- Pin service
     drops the owner's own comments
              |
              v
   log: policy.events (key = recipient_id)
              |
              v                                 due rows
   [policy workers, micro-batches] <------ [flush scheduler]
              |                                    |
              +------- one transaction ------------+
              v
   [policy DB, sharded by recipient: events, mode, aggregates,
    digest, budget, notifications, outbox]
        |                              |
        v                              v outbox publisher
   [in-app list API]            log: push.jobs (one per device)
                                       |
                                       v
                      [push workers] --> push providers --> phone
                             |
                             +--> delay topics --> dead letter queue
```

First trace one quiet comment through the system:

1. The comment service commits the comment, and its outbox publishes the event.
2. The resolver finds the owner of the Pin and republishes the event under the recipient's key.
3. A policy worker inserts the event row. It sees individual mode and a free slot, so it writes a grant, a notification and an outbox row in the same transaction.
4. A push worker claims the delivery row, checks the settings again and sends.

The viral path changes only step 3. The worker adds the event to a combined notice, and the scheduler later creates the push.

**Deep dives:**

### 1. The policy state machine

```text
                6th comment in the last 10 minutes
   INDIVIDUAL ------------------------------------> AGGREGATE
        ^                                             |    |
        |   a notice closes, and at most 2 comments   |    | a notice closes, and
        +------- came in the last 10 minutes ---------+    | more than 2 came:
                                                           v stay in this mode
```

One more edge leads back to INDIVIDUAL. It is taken when a comment arrives, no notice is open, and the last 10 minutes hold at most 2 comments, including the new one.

The worker handles a batch for one recipient like this:

```text
begin transaction, lock the push_budget row of the recipient
  insert the event rows and skip those that already exist
  for each newly inserted event, in time order:
      add it to the minute counts of its Pin
      if mode is INDIVIDUAL and the 10-minute count is at least 6:
          mode = AGGREGATE
          pull unclaimed single notices of this Pin into the aggregate
      elif mode is AGGREGATE, no aggregate is open, and the 10-minute count is at most 2:
          mode = INDIVIDUAL
      if mode is AGGREGATE:   add to the open aggregate, or open one
      elif a single slot is free (under 10 per hour and 30 per day):
                              grant a slot, create a single notice + outbox row
      else:                   add to the open digest, or open one
commit, then commit the log offset
```

**Hysteresis:** The mode starts at 6 and ends at 2, so a Pin that stays near one number does not flip back and forth. The mode never ends while a notice is open, which limits the number of switches further.

**A Pin that stops suddenly:** Suppose a notice closes after 30 busy minutes, so the mode stays AGGREGATE, and then no comment comes for five hours. Without the extra edge, the next lone comment would open a combined notice and wait 10 minutes. The check on arrival sends it as a single push at once.

**Late events:** After an outage, old comments should not arrive as a stream of fresh pushes. An event older than 15 minutes goes straight to the digest.

### 2. Closing a notice exactly once

Each aggregate stores `flush_at`, the earlier of `opened_at + 30 min` and `last_event_at + 10 min`. The scheduler scans an index on `flush_at`. It then runs one transaction:

1. Lock the recipient's budget row, and read the aggregate again.
2. Stop if the state is no longer OPEN, or if `flush_at` has moved to a later time.
3. Update the mode of the Pin with the return rule.
4. Ask for a slot. If one is free, create the notification and its outbox row, and mark the aggregate FLUSHED.
5. If no slot is free, move the comments to the digest and mark the aggregate MERGED.

Two schedulers may pick the same row, but only the first one finds it OPEN. The worker and the scheduler take the same lock, so a comment lands either before the close or in the next decision. State may expire only after the final notice and its outbox row are durable, so cleanup reads the FLUSHED or MERGED state first.

### 3. One budget after the path choice

The grant list holds at most 40 times, so an exact sliding window is cheap. A fixed hourly counter would allow 24 pushes in a few minutes around the top of the hour.

**Reserved slots:** A single push finds a free slot only while fewer than 10 grants fall in the last hour and fewer than 30 in the last day. Combined notices and digests may use all 12 and all 40. Without this rule, single pushes could use the whole budget and leave no room for the notices that cover many comments.

A grant is stored under the notification ID, so a retry never spends a second slot. The worker checks that push is enabled and that a device exists before it spends a slot. During quiet hours, the policy acts as if no slot is free, and the digest waits until the quiet hours end.

The digest waits at least 15 minutes after it opens. If no slot is free at that time, its `flush_at` moves to the moment when the oldest relevant grant leaves its window.

### 4. Switches with work in flight

**Going up:** A single notice may still be waiting when the Pin becomes viral. The policy worker changes it from PENDING to MERGED, assigns its comment to the aggregate and gives its slot back. A push worker that wants to send must change the same row from PENDING to SENDING. Both changes are conditional, so only one can win. A notice that is already SENDING stays a single push.

**Going down:** The closing notice covers everything that was waiting. It is sent once, or it moves to the digest. The next comment is judged in individual mode. Comments never go back to being single pushes, because a late flood of old alerts would defeat the cap.

### 5. Traces with counts

I checked the policy counts in the comment patterns below with a small simulation of the rules. It assumes that a push worker claims each single push at once. In each pattern, every distinct comment was covered by exactly one notice. The simulation covers the policy only, so the delivery row follows from the design.

| Case | Pushes | Explanation |
|---|---|---|
| 3 comments, 20 minutes apart | 3 | Each one is a single push. |
| The same event twice | 1 | The second insert finds an existing row and changes nothing. |
| 30,000 comments in 10 minutes | 6 | Five are single. One notice covers 29,995 and goes out 10 minutes after the last comment. |
| One comment per minute from minute 0 to 24, then one at minute 50 | 7 | Five are single. The mode rises at minute 5. A notice for 20 comments goes out at minute 34 and the mode falls. The comment at minute 50 is single. |
| 20 Pins with one comment each in 10 minutes | 11 | Ten are single, and one digest covers the other 10. |
| A provider timeout followed by a retry | 1 visible in most cases | The retry reuses the notification ID as the collapse ID. A rare second alert is possible. |

### 6. Delivery and the crash window

The unsafe moment comes after the provider accepts a push and before the worker saves that result. The next worker cannot know whether the push went out. It sends again with the same collapse ID, and a phone that still shows the first alert can replace it. The phone may alert twice, so the honest promise is one durable decision per comment and at-least-once delivery.

- **Temporary errors:** The job moves to a delay topic, with exponential backoff and jitter.
- **Invalid tokens:** The worker deletes the device row and does not retry.
- **Expiry:** A single push expires after one hour. The in-app list still holds the comment.
- **Final check:** The worker reads the settings, the mute flag and the deleted flag just before it sends.

### 7. The hot recipient

- Batching turns 1,000 events per second into 2 transactions per second.
- The owner of a hot Pin comes from the cache, so the Pin service does not see 1,000 reads per second.
- Other recipients on the same partition wait for at most a few batches. With 64 partitions, the average partition carries about 41 events per second at peak.
- If one Pin ever reaches 20,000 events per second, split its policy key into 16 parts. Each part removes duplicates and sends a subtotal every second. The final worker then adds 16 numbers, and it must skip a repeated subtotal by part and sequence number.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Combine from the 6th comment | Owners rarely hit the cap with single pushes | A fairly active Pin gets delayed notices |
| Close after 10 quiet minutes | A short burst does not wait for 30 minutes | `flush_at` changes with each batch |
| One cap across Pins | It limits the total for the person | A viral Pin can use slots that a quiet Pin wanted, so single pushes on the quiet Pin may move to the digest |
| Reserved slots for combined notices | A notice that covers many comments is less likely to wait | Single pushes stop at 10 per hour |
| Relational transaction for each recipient | The mode, the budget and the notice always agree | Work for one recipient runs in order on one shard |
| An event row for each comment | It gives exact counts, duplicate checks and audits | It costs 9 GB per day |

I considered counters in Redis for the mode and the budget. They are faster, but a crash between the counter and the durable notice could lose a slot or a comment. The load does not need that speed.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Policy worker crashes in the middle of a batch | The transaction rolls back, and the log sends the batch again | The event rows remove duplicates |
| Scheduler stops | Combined notices are late | Another instance scans the same index, because no timer lives only in memory |
| Pin service is down | Owners missing from the cache cannot be resolved | Events move to a delay topic and are not dropped |
| Push provider is down | Jobs pile up | A circuit breaker opens. Expired single pushes are not sent, and valid jobs drain at a limited rate |
| One policy shard is down | Its recipients get late notices | A replica takes over, and the log keeps the events. Log retention equals the 7-day life of event rows |
| A bad threshold is deployed | Owners get too many or too few pushes | Thresholds are versioned settings with a gradual rollout and a quick way back |

Watch these signals:

- **Correctness:** Compare the count in each closed notice with its assigned rows. Alert when any recipient exceeds 12 in an hour or 40 in a day, because both should be impossible.
- **Lag:** Track the age of the oldest policy event, the p99 time from comment to provider, and the number of notices that are more than 1 minute past `flush_at`.
- **Policy health:** Track mode switches per Pin per hour, the share of comments that go to each path, and the time that digests wait for a slot.
- **Product health:** Track the open rate, and the rate at which owners mute Pins or turn off comment pushes.

**Follow-ups:**

1. **What happens to comments that are waiting when the mode ends?** They leave in the closing notice, or they move to the digest when no slot is free. They never become single pushes again.
2. **Do pending single pushes join the first combined notice?** Yes, if no push worker has claimed them. Their slots are returned.
3. **How do you stop flapping?** The mode starts at 6 and ends at 2, and it never ends while a notice is open.
4. **How many notices come from a duplicate, a retry and both crossings?** The duplicate adds none. The retry reuses the same notice. The trace with both crossings gives 7 pushes for 26 comments.
5. **What gets hot at 1,000 comments per second?** The recipient's row does. Batching reduces it to 2 transactions per second.
6. **What if a comment is deleted before the notice goes out?** The delete event marks the row and lowers the count of the open notice. A notice with a count of zero closes without a push. A push that was already sent cannot be recalled from every phone.
7. **What if the provider is down for 30 minutes?** Single pushes that are under one hour old still go out, at a limited rate. They already hold their slots, so the number of pushes stays within budget. If that burst is a concern, move the waiting ones into the digest.
8. **What about eight viral Pins at once?** In the simulation, each Pin got a comment every 30 seconds. The first hour allowed 10 single pushes, one digest and one Pin summary, which makes 12. The other seven summaries joined one digest that went out as soon as a slot was free.
9. **What if a Pin stays viral all day?** With one comment every 5 seconds, the owner gets 5 single pushes and 35 summaries by about hour 17.5. The daily cap then holds everything until slots return at hour 24. That gap is poor, so I would lengthen the window from 30 minutes to 60 and then 120 minutes while the mode lasts.
10. **How would you tune the thresholds?** Run an experiment that is split by recipient. Compare open rate and return visits against mutes and opt-outs. Then consider thresholds that depend on how active the owner usually is.
11. **What if the interviewer wants only an in-app service?** Keep the event path, the notification table and the list API. The policy worker then writes one list item per comment, and the combining rules can come later.
12. **How is this different from a rate limiter?** The cap here is a product rule about one person, and refused items are kept in a digest. An infrastructure limiter protects servers, and it may reject requests with a retry time.

**A 45-minute plan:**

| Minutes | Work |
|---|---|
| 0 to 8 | Agree on the viral rule, the boundary, the cap and what happens above it |
| 8 to 12 | Do the arithmetic, and name the hot recipient as the hard part |
| 12 to 20 | Draw the quiet path from comment to Pin to owner to push |
| 20 to 33 | Add the state machine, the closing step and the budget |
| 33 to 40 | Trace a duplicate, a retry and both crossings |
| 40 to 45 | Cover failures, monitoring and trade-offs |

**What a strong answer shows at each level:**

The source gives no level, so this guide is my own reading.

- **Mid level:** You draw a working path with a queue, workers and a push provider. You choose clear thresholds, combine comments and remove duplicates by event ID.
- **Senior:** You place one policy between event intake and delivery. You put single and combined notices under one budget, use hysteresis, and close each notice exactly once. You trace the switches in both directions without a prompt, and you name the hot recipient early.
- **Staff:** You also connect the thresholds to each other and to user behavior. You find the weak spots of your own policy, such as the all-day viral Pin. You plan a safe rollout and define checks that prove the counts. You explain how other notification types could share the same budget.
