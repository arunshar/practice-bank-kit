# d030 answer: Three-day charity donation service

**Core idea:** Save the donation first, answer the user quickly, and charge the card in a background worker. Every step can be repeated safely, because each step has its own stable key and a database constraint. A ledger records the money, and reconciliation with the provider finds anything that was missed.

**Plan for 50 minutes:** Spend 5 minutes on questions, 3 on scale, 7 on the API and data, and 10 on the main drawing. Use 15 for idempotency and failures, and 10 for refunds, payouts and totals.

**Clarify:**

I would ask these questions first. The answers used here come from the Assumptions list in `question.md`.

| Question | Answer used here |
|---|---|
| Does "confirmed" mean received or charged? | The app shows "received" at once and "charged" after the provider agrees. |
| Who pays the card fees? | DoorDash pays them. |
| When does a refund stop being possible? | The campaign sets the window, and the default is 7 days. |
| Who holds the money before the payout? | DoorDash collects it and transfers it through the provider. |
| How fresh are the daily totals? | They may be a few minutes old. |
| What is out of scope? | Guest donors, recurring gifts and many currencies are out of scope. |

The most important requirement is correct charging. If the system must choose between a slow answer and a second charge, it gives the slow answer.

**Scale:**

*Average load:*

- Three days hold 3 x 86,400 = 259,200 seconds, or 4,320 minutes.
- $100M / $25 = 4M donations.
- 4M / 259,200 = about 15 donations per second, or about 926 per minute. This agrees with the stated 1,000 per minute.

*Peak load:*

- 10,000 per minute / 60 = about 167 donations per second. That is about 11 times the average.
- The brief says "10,000 or more", so I design and test for 3 times the peak, or 500 per second.

*Check of the figures against each other:*

- Three hours at the peak give 180 x 10,000 = 1.8M donations.
- The other 69 hours at 1,000 per minute give 4,140 x 1,000 = 4.14M donations.
- The total is about 5.9M, so $100M would need a mean of about $17. The stated figures therefore fit a mean between $17 and $25. I use 6M donations for storage.

*Database:*

- One donation needs about 4 short transactions: create, claim, record the result and update the totals.
- 167 x 4 = about 670 transactions per second at the peak, and 500 x 4 = 2,000 at the tested limit.
- About 4 KB per donation covers the donation, attempts, events and ledger rows. 6M x 4 KB = 24 GB.
- One SQL primary with a standby can hold this, and a load test must confirm it. The design does not need sharding.

*Workers:*

- If a provider call takes 1.5 seconds, then 167 x 1.5 = about 250 calls are open at the peak. At 500 per second, 750 calls are open.

*Provider quota:*

- The provider's rate limit is the real bottleneck. Suppose it allows 100 charges per second.
- The backlog then grows by 67 per second, which is about 241,000 donations after one hour. The last donor would wait about 40 minutes.
- I would therefore agree on a quota of at least 500 per second before the event. I would also spread the push notification over about an hour.

*Reads:*

- Suppose 1M users open the page within 10 minutes and make 3 calls each. That is 3M / 600 = 5,000 reads per second.
- The charity list rarely changes, so a CDN serves almost all of these reads.

**API:**

| Call | Purpose |
|---|---|
| `GET /v1/campaigns/{id}/charities` | It returns the chosen charities, and the CDN caches it for 60 seconds. |
| `POST /v1/donations` | It creates a donation and needs an `Idempotency-Key` header. |
| `GET /v1/donations/{id}` | It returns the status, so the app can recover after a lost connection. |
| `POST /v1/donations/{id}/attempts` | It tries another card after a decline, with a new attempt key. |
| `POST /v1/donations/{id}/refund` | It asks for a full refund. |
| `GET /v1/charities/{id}/daily-totals?from=&to=` | It serves the charity portal, and a charity can read only its own rows. |
| `POST /webhooks/payments` | It receives signed events from the provider. |

Example request and reply:

```text
POST /v1/donations
Idempotency-Key: 7d0c...          (one UUID per confirm screen)
{ "campaign_id": "c1", "charity_id": "ch9", "amount_cents": 2500,
  "currency": "USD", "payment_method_id": "pm_saved_1" }

202 Accepted
{ "donation_id": "d_123", "status": "CREATED", "status_url": "/v1/donations/d_123" }
```

- The server returns 202 because it has accepted the work and has not charged the card yet.
- The same key with the same body returns the first donation again.
- The same key with a different body returns 409, because this is a client bug.
- The card number never reaches our servers. The app sends only a token from the provider.

**Data model:**

```text
donation(
  id PK, user_id, campaign_id, charity_id, amount_cents, currency,
  intent_key, request_hash,
  status, lease_until, provider_payment_id UNIQUE NULL,
  created_at, succeeded_at, refundable_until,
  release_state,                        -- HELD | REFUNDING | REFUNDED | RELEASED
  UNIQUE (user_id, intent_key))

payment_attempt(id PK, donation_id, attempt_no, provider_key UNIQUE,
  status, error_code, created_at, UNIQUE (donation_id, attempt_no))

webhook_event(provider_event_id PK, type, object_id, raw_body, received_at, processed_at)

refund(id PK, donation_id UNIQUE, status, provider_refund_id, reason, created_at)

ledger_txn(id PK, kind, source_id, created_at, UNIQUE (kind, source_id))
ledger_entry(id PK, txn_id, account, charity_id, direction, amount_cents)   -- append only

outbox(id PK, topic, key, payload, created_at, sent_at)

charity_daily_total(charity_id, day, gross_cents, refund_cents, donation_count,
  updated_at, PK (charity_id, day))
applied_event(consumer, event_id, PK (consumer, event_id))

charity_balance(charity_id PK, available_cents, reserved_cents, paid_cents)
payout(id PK, charity_id, batch_date, amount_cents, status, provider_transfer_id,
  replaces_payout_id NULL, UNIQUE (charity_id, batch_date))
```

Donation states:

```text
CREATED --> PROCESSING --> SUCCEEDED --> REFUND_PENDING --> REFUNDED
   |          |   |   ^
   |          |   |   +---- REQUIRES_ACTION   (the bank asks the donor to verify)
   |          |   +-------> FAILED            (definite decline, a new card may retry)
   |          +-----------> UNKNOWN           (timeout, must be resolved)
   +----------------------> EXPIRED           (the provider accepted no call for this attempt)
```

`UNKNOWN` is a real state. It means that we do not know whether money moved. It leaves that state only after the provider gives a definite answer.

**Architecture:**

```text
 App (embedded payment form)
   | 1. POST /donations + key                 GET status / push update
   v                                                   ^
 [API gateway: auth, rate limit] ---> [Donation service]
                                            | 2. ONE transaction:
                                            |    donation + outbox row
                                            v
                                     (SQL: donations, ledger)
                                            | 3. outbox relay
                                            v
                                   [Kafka: donation.created]
                                            | 4. at least once
                                            v
                                     [Charge worker] == 5. charge, same key ==> [Payment provider]
                                            |                                     |        |
                                            | 6. apply_result()                   |        | card networks
                                            v                                     |        v
                                     (SQL: status + ledger + outbox)              |   donor's bank
                                            ^                                     |
                                            | apply_result()                      | 7. signed webhook
                                     [Webhook processor] <-- (webhook_event) <-- [Webhook receiver]

 [Kafka: donation.succeeded] --> [Email and push]   --> donor
                             --> [Totals consumer]  --> (charity_daily_total) --> charity portal

 [Sweeper, each minute]      --> asks the provider about old PROCESSING and UNKNOWN rows
 [Daily reconciliation]      --> compares the settlement report with donations and ledger
 [Release job] --> [Payout service] == transfer, key = payout id ==> [Payment provider] --> charity bank
```

A double line (`==`) is a call that moves money across the network. Round brackets mark saved state.

The normal path has these steps:

1. The confirm screen creates a UUID and stores it on the phone before the first request.
2. The service writes the donation and the outbox row in one transaction. It then returns 202, with a target of 300 ms at the 99th percentile.
3. The app shows "We received your donation and are processing it." This text is true at that moment.
4. A worker charges the card. The app polls each second or receives a push update, and most donors should see "Payment complete" within a few seconds.
5. The email receipt goes out only after the charge succeeds. A decline or an expiry also writes an outbox row, so the email service can tell the donor that no charge was made.

**Deep dives:**

*1. Idempotency at each hop*

Exactly-once delivery across a network cannot be promised. The system gets one effect from three parts: delivery that repeats until it succeeds, a stable key from the sender, and a dedupe record at the receiver.

| Hop | What can repeat | Stable key | What stops the second effect |
|---|---|---|---|
| App to service | double tap, retry | `intent_key` | `UNIQUE (user_id, intent_key)` |
| Database to Kafka | the relay sends twice | outbox id | the consumer checks the donation state |
| Worker to provider | redelivery, timeout | `provider_key` | the provider returns the first result |
| Provider to webhook | redelivery | `provider_event_id` | primary key on `webhook_event` |
| Result to ledger | worker and webhook both report | charge id | `UNIQUE (kind, source_id)` |
| Event to totals | consumer restart | event id | `applied_event` |
| Payout to provider | retry | `payout.id` | the provider returns the first transfer |

The key identifies the donor's intent, so the phone creates it once per confirm screen. A second gift on a new screen gets a new key. A hash of user, charity and amount would be a bad key, because it would block a real second gift.

One gap remains. If the app loses its stored key, a retry looks like a new donation. The service therefore checks for the same user, charity and amount in the last two minutes, and the app asks "Do you want to give again?"

The database decides which request wins:

```sql
INSERT INTO donation (id, user_id, intent_key, request_hash, ...)
VALUES (...)
ON CONFLICT (user_id, intent_key) DO NOTHING
RETURNING id;
-- No row came back: read the existing donation, compare request_hash,
-- then return that donation or 409.
```

A "read first, then insert" check fails here, because two requests can both read nothing. A Redis lock alone also fails, because the lock can expire while a request is still running.

*2. The outbox*

The service must save a donation and publish an event. If it does these as two separate writes, a crash between them loses the charge. The outbox row commits with the donation, and a relay publishes it later. The relay may publish twice, and the consumers accept that.

*3. The charge worker*

```sql
UPDATE donation
SET status = 'PROCESSING', lease_until = now() + interval '60 seconds'
WHERE id = :id
  AND (status = 'CREATED' OR (status = 'PROCESSING' AND lease_until < now()));
```

- One updated row means that this worker owns the job. Zero rows mean that another worker has it or that it is finished.
- The same transaction saves the attempt row and its `provider_key`. The worker commits before it calls the provider, and it holds no database lock during the call.
- If the worker crashes, Kafka may redeliver the message while the lease is still active. That claim updates zero rows, and the message is dropped. The sweeper therefore finds the row after the lease ends and asks the provider about the payment. If the provider has no record, the sweeper publishes the message again, and a worker repeats the call with the same key.
- One provider payment object belongs to one donation. A new card adds an attempt to that object, so two cards cannot both be charged. The service accepts a new card only while the donation is `FAILED`, and it refuses one while the result is `UNKNOWN`. The new attempt sets the donation back to `CREATED`, and a worker claims it again.

The worker reacts to each result as follows:

| Result | Action |
|---|---|
| Success | Call `apply_result`. |
| Definite decline | Mark `FAILED` and ask for another card. Do not retry automatically. |
| The bank wants verification | Mark `REQUIRES_ACTION`, and the app opens the bank's step. |
| 429 or connection refused | Retry with the same key, exponential backoff and random jitter. |
| Timeout or 5xx | Mark `UNKNOWN`, then look up the payment. |

The backoff starts at 1 second, doubles each time and never exceeds 60 seconds. Between tries the donation returns to `CREATED`, so any worker can claim it again. After 10 failed tries, or about 4 minutes of waiting, the message goes to a dead-letter queue. A 429 slows all the workers and does not count as a failed try, because a long backlog is not an error. A donation in the dead-letter queue still has a visible status, and an alert fires.

A charge that arrives long after the tap would surprise the donor. If the provider has not accepted any call for the current attempt after 30 minutes, a `CREATED` donation becomes `EXPIRED`. The donor is told that no charge was made. If the donor abandons the bank's verification step, the sweeper cancels the payment at the provider after 30 minutes and then marks the donation `FAILED`.

*4. One function applies every charge result*

The worker, the webhook processor and the sweeper all call `apply_result` for a charge result. Refund results take a separate path, which follow-up 3 describes. The function runs one transaction:

1. It locks the donation row.
2. It returns at once if the status is `SUCCEEDED`, `REFUND_PENDING` or `REFUNDED`.
3. It updates the status.
4. After a success, it inserts the ledger transaction under a unique key.
5. If the status changed, it inserts an outbox row. The event is `donation.succeeded` after a success and `donation.failed` after a decline.

The order of arrival therefore does not matter. A webhook may come before the worker's own reply. A late "failed" event cannot undo a success. A failure also applies only if it names the current attempt, so an old decline cannot fail a new card that is still in progress. A real success may replace `FAILED`, because the provider's record of the money is the truth.

*5. Webhooks*

- The receiver checks the HMAC signature over the raw body and uses a constant-time comparison.
- It rejects a signature timestamp that is more than 5 minutes old, which limits replay.
- It accepts two secrets during a key change.
- It stores the event under its provider id, returns 200 and leaves the work to a processor. A slow handler would make the provider send more retries.
- The amount and currency in the event must match the donation. A mismatch raises an alert.

*6. Ledger*

Each money movement adds balanced entries, and no entry is ever edited. This is a $25 example:

| Event | Debit | Credit |
|---|---|---|
| Charge succeeds | provider clearing 2500 | charity pending 2500 |
| Provider settles, with an example fee of $1.03 | bank cash 2397, fee expense 103 | provider clearing 2500 |
| Refund inside the window | charity pending 2500 | provider clearing 2500 |
| Window closes and the money is settled | charity pending 2500 | charity available 2500 |
| Payout is reserved | charity available 2500 | charity reserved 2500 |
| Payout is confirmed | charity reserved 2500 | bank cash 2500 |

The fee is a real cost. At an illustrative rate of 2.9% plus $0.30, 4M donations of $25 cost $2.9M + $1.2M = $4.1M. I would raise this with the product owner early.

*7. Payouts*

```text
settled --> window closed --> available --> reserved --> transfer sent --> confirmed
 (save)        (save)          (save)       (save)       (NETWORK)       (NETWORK, then save)
```

The reservation is one transaction, and it finishes before the network call:

```sql
UPDATE charity_balance
SET available_cents = available_cents - :amt,
    reserved_cents  = reserved_cents  + :amt
WHERE charity_id = :c AND available_cents >= :amt;   -- must update exactly one row
INSERT INTO payout (id, charity_id, batch_date, amount_cents, status)
VALUES (:payout_id, :c, :day, :amt, 'RESERVED');
```

- **Crash after the reservation:** A payout worker scans for old `RESERVED` rows, so a crash before the transfer call loses nothing.
- **Two payouts at the same time:** The row lock makes them run in turn. The second one sees the lower balance. The unique pair of charity and batch date also blocks a second daily payout.
- **Transfer timeout:** The money stays reserved. The service looks up the transfer by payout id, or sends it again with the same id while the provider still remembers that key. After the key expires, only the lookup and a person may settle it. The service never creates a new payout for an unknown one.
- **Repeated callback:** The change from reserved to paid happens only when the payout is not yet `PAID`. A second callback changes nothing.
- **Definite failure:** The money moves from reserved back to available. A later payout gets a new id and points to the failed one through `replaces_payout_id`. If the failed payout already used today's date, the replacement waits for the next batch.

The pending amount comes from the ledger, so a popular charity has no single row that every donation updates. The `charity_balance` row changes only during releases and payouts.

This equation must always hold for each charity:

```text
pending + available + reserved + paid = captured - refunded
```

| Step (in dollars) | Pending | Available | Reserved | Paid | Sum |
|---|---|---|---|---|---|
| Captured 10,000 and refunded 500 | 9,500 | 0 | 0 | 0 | 9,500 |
| 7,500 is released | 2,000 | 7,500 | 0 | 0 | 9,500 |
| The payout is reserved | 2,000 | 0 | 7,500 | 0 | 9,500 |
| The transfer times out | 2,000 | 0 | 7,500 | 0 | 9,500 |
| The transfer is retried and confirmed twice | 2,000 | 0 | 0 | 7,500 | 9,500 |

*8. Fraud*

Donation forms attract thieves who test stolen cards with small amounts. The service sets a $1 minimum, limits attempts per user, device and card, and uses the provider's risk score. A sudden rise in declines triggers an alert.

**Trade-offs:**

| Decision | Choice | Cost | When I would change it |
|---|---|---|---|
| Charge timing | Asynchronous | The donor sees two steps, and the system has more states. | At low traffic, a direct call with a short timeout is simpler. |
| Payment form | Embedded | We manage the asynchronous steps and bank verification in our app. | A redirect is faster to launch and keeps more duty on the provider, but the donor leaves the app. |
| Queue | Kafka with an outbox | Delayed retries need extra topics. | A database job table can handle 167 per second. I would use it if Kafka were not already in place. |
| Kafka key | Donation id | Totals for one charity are spread over partitions. | Charity id would send a popular charity to one partition. |
| Database | SQL | One primary limits the write rate. | At many times this load, I would shard by donation id. |
| Daily totals | Consumer that updates a table | It adds a consumer and a dedupe table. | A query each minute on a replica is enough for a small drive. |
| Payout delay | Wait for the refund window | Charities wait about a week. | Early payouts need a reserve or an agreement on who covers refunds. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Phone loses its connection | The donor does not know the result. | The app sends the same key again or reads the status. |
| Database is down | No donation can be saved. | The API returns 503, and nothing is charged. The app retries with the same key. |
| Kafka is down | Charges are delayed. | Donations still save, and the outbox holds the events. |
| Provider is slow or down | Calls time out. | A circuit breaker slows the workers, and the queue grows. The app states that there is a delay. |
| Webhooks stop | Some results are late. | The sweeper asks the provider about old rows each minute. |
| Worker has a bug | Messages reach the dead-letter queue. | The team fixes the bug and replays the messages. The keys make the replay safe. |
| Traffic exceeds the plan | The queue delay grows. | Operations pause the next push notification and slow new donations at the gateway. |

*Reconciliation* compares three records each day: our donations, our ledger and the provider's settlement report. It looks for a charge that we do not know, a success that the provider does not know, and amounts that differ. Each mismatch opens a case for a person.

*Alerts and targets:*

- Two successful charges for one donation must never happen. One case pages the team.
- The ledger must always balance, and one failure stops the payouts.
- 99% of `POST /donations` calls finish within 300 ms.
- The team watches the age of the oldest `CREATED`, `PROCESSING` and `UNKNOWN` rows. An `UNKNOWN` row that is 15 minutes old raises an alert.
- The team also watches the decline rate, provider errors, queue delay, dead-letter count, webhook delay and the age of the totals.

*Before the event,* I would load test at 500 donations per second against a provider stub. I would also kill workers during the test and count the charges per donation. A switch to pause new donations must be ready.

**Follow-ups:**

*1. The provider times out in the middle of a charge.*

The charge may or may not have happened, so I mark it `UNKNOWN`. I look up the payment by our donation id. If the provider has a result, I apply it. If the provider has no record, I send the charge again with the same key. A new key could charge the donor twice.

Provider keys often expire, for example after a day. After that time I do not send the charge again. I use the lookup and the settlement report, and then a person decides.

*2. Two webhooks for one charge arrive 10 minutes apart.*

- If both have the same event id, the primary key on `webhook_event` rejects the second one. The receiver still returns 200, so the provider stops sending.
- If the event ids differ, `apply_result` sees that the donation already succeeded. The unique ledger key also blocks a second entry.
- The 5-minute replay limit applies to the signature timestamp. I assume that the provider signs each delivery again, so a real retry after 10 minutes passes. If it does not sign again, a strict limit would reject real retries. The dedupe table must then do most of the work, and the limit must be longer.

*3. How do refunds work?*

1. The service checks that the time is before `refundable_until`.
2. One transaction changes `release_state` from `HELD` to `REFUNDING`, sets `REFUND_PENDING` and inserts the refund with its outbox row.
3. A worker calls the provider with the refund id as the key. A timeout follows the same path as a charge timeout.
4. The webhook confirms the refund, and the ledger gets reverse entries. The original entries stay.
5. If the provider refuses the refund for good, for example because the card account is closed, the money stays held and a person contacts the donor.

The release job changes `HELD` to `RELEASED` with the same kind of conditional update. Only one of the two can win, so refunded money is never paid out. If the donor cancels while the charge is unknown, the service records the wish and refunds after the charge is resolved.

A card dispute can arrive months later, after the payout. I assume that DoorDash covers it from a loss account, and the charity keeps the money. The contract with the charity should state this rule.

*4. How do the daily totals scale?*

A direct update for each donation would make one row very busy. If one charity gets half of the peak, its row would take about 83 updates per second. A consumer therefore reads successes and refunds in batches of up to 500 events or 10 seconds. One transaction does this work:

1. It inserts the event ids into `applied_event` and keeps only the new ones.
2. It adds up the new amounts for each charity and day.
3. It updates one row for each charity and day, in a fixed order to avoid deadlocks.

A crash rolls back the whole batch, so no event counts twice. Each night a job rebuilds the totals from the ledger and reports any difference. The portal shows the last update time. Refunds have their own column on the day when they happen.

*5. How would you audit one donation?*

I start with the donation id. It links to the attempts, the provider payment id, the raw webhooks, the ledger entries, the refund, the email record and the payout batch. A support page shows these on one timeline. The ledger is append only, and each manual change records the person and the reason. The same trace id appears in the logs of every service.

*6. SQL or NoSQL?*

I choose SQL. The design needs unique constraints, conditional updates and transactions that cover the donation, the ledger and the outbox. The load is about 670 transactions per second at the peak, so SQL is enough.

NoSQL could also work, because some stores offer conditional writes and limited transactions. It would make the ledger checks and reconciliation queries harder, and we do not need its extra scale. The charity list and cached status can live in a key-value store.

*7. What does exactly-once mean here?*

"Delivery happens at least once. The sender puts a stable key on each request, and the receiver keeps a table of the keys that it has handled. Together they give one effect." Deep dive 1 lists the key for each hop.

*8. Redirect or embedded form?*

I choose the embedded form. The donor stays in the app, and we control the screen and the error messages. The cost is that our backend must handle the asynchronous steps. A redirect is quicker to launch, but the donor may not come back after paying.

*9. How do you secure the webhook endpoint?*

I check the HMAC signature on the raw body, limit the age of the signed timestamp and store each event id once. Deep dive 5 gives the details.

*10. How does the drawing extend to payouts?*

Deep dive 7 shows the path from settlement to confirmation. It marks the steps that save state and the two steps that cross the network.

*11. Do the balances survive parallel payouts, a timeout and repeated callbacks?*

They do, because money moves between the four amounts and never leaves the sum. The table in deep dive 7 walks through each case, and a retry keeps the original payout id.

*12. How does the generic variant change the design?*

The charge path, keys, outbox, retries and dead-letter queue stay the same. I would replace the charity with a merchant or an item, and drop the daily totals unless they are requested. If the event sells limited stock, I would add a stock reservation before the charge.

**Practice plan:** The source suggests these timed drills.

1. In 5 minutes, draw the client, API, donation database, Kafka, worker, provider, webhook receiver and status update.
2. In under 2 minutes, say the scale arithmetic aloud. Go from $100M to donations per second and then to the peak.
3. In 10 minutes, add settlement, the charity's balance, the reserved payout, the transfer and the confirmation.
4. In 15 minutes, walk through parallel payouts, a transfer timeout and repeated callbacks.

**What a strong answer shows at each level:**

The source does not tag this question with a level. These bands are coaching guidance.

| Level | What a strong answer shows |
|---|---|
| E4 | The candidate draws the main flow, derives the peak rate and uses one key from the app to the provider. They explain a double tap, a timeout and a repeated webhook without help. |
| E5 | The candidate also explains the outbox, the `UNKNOWN` state, the ledger, refunds, reconciliation and safe payouts. They name the provider quota as the bottleneck and give a reason for each choice. |
| Staff | The candidate questions the requirements. They raise fees, legal ownership of the money, disputes, fraud and launch plans, and they say which parts to leave out of a three-day product. |
| EM | The candidate sets the order of work and names the owners in payments, legal, finance and support. They define launch criteria, the on-call plan and the reasons to pause the drive. |
