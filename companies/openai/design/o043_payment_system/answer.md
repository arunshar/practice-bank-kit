# o043 answer: Payment system or coffee-shop ordering

**Core idea:** The system saves its intent before it calls the PSP, and it treats a missing answer as unknown. The hold is synchronous, because the merchant needs a real answer. The batch is asynchronous, and it only reads rows that a charge has finalized.

**Plan for 60 minutes:** Spend 7 minutes on scope and 3 on numbers. Spend 5 on the state machine, 10 on the API and tables, and 7 on the diagram. Spend 20 on retries, timeouts, the batch and reconciliation. Keep 8 for scale and questions.

**First sentence to say:** "Before I draw, I want to fix the trigger and the response of three steps: hold, charge and batch." Reports say that candidates with a prepared generic design often blur these three steps.

| Step | Trigger | Response to the caller | Durable effect |
|---|---|---|---|
| Hold | The customer taps or places an order. | Approved, declined, or `pending` when the PSP gives no answer | The payment is `authorized`. |
| Charge | The shop knows the final amount. | Accepted at once, with no PSP call | The payment is `captured`. |
| Batch | The 10pm cutoff | None to the shop, but a webhook reports the result | The payment is `settling` and then `settled`. |

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Is this a shop counter, an online store, or transfers between people? | It is merchant payments, with the coffee shop as the example. |
| Do you want ordering and inventory, or only merchant to PSP? | Only merchant to PSP. Ordering is an extra section. |
| Is the charge a separate request? | Yes. If not, we charge as soon as the hold is approved. |
| Can the final amount differ from the hold? | Yes, for a tip or a missing item. |
| Can we approve part of the amount? | No, unless the merchant turns it on. |
| How long does a hold last? | 24 hours on our side, and always less than the PSP's limit. |
| How many PSPs are there, and can they deduplicate on our reference? | Two or more. We ask for deduplication, and we stay safe without it. |

The design keeps five rules, and each later choice protects one of them.

1. One merchant request key gives at most one payment.
2. A payment has at most one live approval attempt.
3. The charged amount never exceeds the allowed limit, and one hold gives at most one charge.
4. A payment is in at most one open batch.
5. The ledger always balances, and nobody edits a ledger row.

**Scale:** The peak of 10,000 TPS comes from the reports. The other inputs are planning assumptions that a load test must confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Payments per day | 3,000/s x 86,400 s | 259.2 million |
| Bytes per payment | payment 700 + attempt 300 + 2 keys x 250 + 5 ledger rows x 120 + 4 events x 225 | 3,000 B |
| Logical data per day | 259.2 million x 3,000 B | 778 GB |
| Data per day with 3 copies | 778 GB x 3 | 2.3 TB |
| Hot data for 90 days, one copy | 778 GB x 90 | 70 TB |
| Peak commits | 10K holds x 2 + 10K charges x 1 | 30,000/s |
| Shards needed | 30,000 / 2,000 commits/s per shard | 15, so use 32 |
| Load and data per shard | 30,000 / 32, and 70 TB / 32 | about 940 commits/s and 2.2 TB |
| PSP calls in flight | 10,000/s x 0.5 s average latency | 5,000 |
| Batch rate if all work waits for the cutoff | 259.2 million / 4 hours (14,400 s) | 18,000 items/s |
| Batch files | 259.2 million / 1 million items per file | about 260 per day |
| Batch file bytes | 259.2 million x 200 B | 52 GB per day |
| Status reads | 10,000/s x 3 reads | 30,000/s |

- **Reading of the numbers:** 10,000 TPS is a moderate database load. Correctness is the hard part, so spend the time there.
- **PSP limit:** The contract with the PSPs must allow 10,000 approvals per second. More shards cannot fix a lower limit.
- **Slow PSP:** If every call waits for an 8 s timeout, 10,000 x 8 = 80,000 calls are in flight. Each PSP therefore gets its own connection pool and its own limit.

**API:** Every write needs merchant authentication and an `Idempotency-Key` header.

```text
POST /v1/holds                         Idempotency-Key: k_77
{"store_id": "s_12", "account_token": "tok_9", "amount": 500, "currency": "USD",
 "merchant_order_id": "o_55", "allow_partial": false}

201 {"hold_id": "p_07_abc", "state": "authorized", "approved_amount": 500,
     "expires_at": "2026-10-04T15:00:00Z", "version": 2}
201 {"hold_id": "p_07_abc", "state": "failed", "failure_code": "insufficient_funds"}
202 {"hold_id": "p_07_abc", "state": "pending", "retry_after_ms": 1000}

POST /v1/holds/p_07_abc/charge         Idempotency-Key: k_78
{"final_amount": 600}
200 {"hold_id": "p_07_abc", "state": "captured", "captured_amount": 600, "version": 3}
409 {"error": "hold_expired"}          422 {"error": "amount_over_limit", "max_amount": 600}
```

| Call | Purpose |
|---|---|
| `POST /v1/holds/{id}/void` | It releases a hold before it enters a batch. |
| `POST /v1/refunds` | It returns money after the batch, with its own key and record. |
| `GET /v1/payments/{id}` | It returns the state, amounts, version and failure code. |
| `GET /v1/payments?store_id=&state=&cursor=` | It lists payments for a merchant. |
| `POST /v1/psp-callbacks/{psp}` | It takes signed PSP events and answers `200` after a durable write. |

- **Same key and same body:** The call returns the saved result. If the first call still runs, the answer is `202` with the same `hold_id`.
- **Same key and different body:** The call returns `422`, because the client has a bug.
- **Decline:** A decline is a saved result. The customer needs a new key to try another card.
- **Lost connection or `5xx`:** The client repeats the call with the same key, with backoff and jitter.

**Data model:** I choose PostgreSQL, split into shards. One local transaction can change the payment, the key, the ledger and the event together, and constraints can block bad states. The downside is that we must run the sharding ourselves.

```sql
CREATE TABLE payment (
  payment_id        text PRIMARY KEY,           -- the shard number is inside the id
  merchant_id       bigint NOT NULL,
  store_id          bigint NOT NULL,
  merchant_order_id text,
  account_token     text NOT NULL,              -- never a card number
  currency          char(3) NOT NULL,
  hold_amount       bigint NOT NULL CHECK (hold_amount > 0),
  approved_amount   bigint,
  max_capture       bigint,                     -- set from the tip rule at approval
  captured_amount   bigint,
  state             text NOT NULL CHECK (state IN ('pending','authorized','captured',
                      'settling','settled','settle_failed','failed','expired','voided')),
  psp               text NOT NULL,
  psp_ref           text,
  failure_code      text,
  expires_at        timestamptz,
  captured_at       timestamptz,
  batch_id          text,
  version           int NOT NULL DEFAULT 1,
  created_at        timestamptz NOT NULL DEFAULT now(),
  CHECK (captured_amount > 0 AND captured_amount <= max_capture),
  CHECK (state NOT IN ('captured','settling','settled')
         OR (captured_amount IS NOT NULL AND max_capture IS NOT NULL
             AND captured_at IS NOT NULL))
);
CREATE INDEX payment_to_batch  ON payment (psp, currency, captured_at) WHERE state = 'captured';
CREATE INDEX payment_to_expire ON payment (expires_at)                 WHERE state = 'authorized';
CREATE INDEX payment_by_store  ON payment (merchant_id, store_id, created_at DESC);

CREATE TABLE auth_attempt (
  attempt_id    text PRIMARY KEY,               -- also our PSP reference, with the shard number inside
  payment_id    text NOT NULL REFERENCES payment,
  psp           text NOT NULL,
  status        text NOT NULL CHECK (status IN ('sent','unknown','approved','declined','voided')),
  next_check_at timestamptz
);
CREATE UNIQUE INDEX one_live_attempt ON auth_attempt (payment_id)
  WHERE status IN ('sent','unknown','approved');
CREATE INDEX attempt_to_resolve ON auth_attempt (next_check_at) WHERE status IN ('sent','unknown');
```

| Table | Main columns | Key that protects money |
|---|---|---|
| `idempotency` | merchant_id bigint, store_id bigint, operation text, key text, request_hash bytea, payment_id text, response jsonb | primary key (merchant_id, store_id, operation, key) |
| `ledger_entry` | payment_id text, event_type text, line_no smallint, account text, side char(1), amount bigint, currency char(3), created_at timestamptz | primary key (payment_id, event_type, line_no), append-only |
| `batch` | batch_id text, psp text, currency char(3), business_date date, seq int, item_count bigint, total bigint, checksum text, state text, psp_batch_ref text | unique (psp, currency, business_date, seq) |
| `batch_item` | batch_id text, payment_id text, amount bigint, result text, reason text | primary key (batch_id, payment_id) |
| `psp_inbox` | psp text, event_id text, payload jsonb, received_at timestamptz | primary key (psp, event_id) |
| `outbox` | event_id bigserial, payment_id text, type text, body jsonb | written in the same transaction as the state change |

- **State changes:** A CHECK sees only one row version, so it cannot see the old state. A trigger compares the old and new state against a list of allowed moves, and it rejects a skipped step.
- **Batch tables:** `batch` rows live in one small coordinator database. `batch_item` rows live on the same shard as their payments.
- **Partial index:** `payment_to_batch` holds only rows that wait for the batch. The builder never scans the full table, and the index stays small. Say this aloud, because the source reports that leaving it out often costs credit.

**DynamoDB version:** The interviewer may ask for it, so know the exact keys.

| Item | Partition key | Sort key |
|---|---|---|
| Payment | `merchant_id#store_id` | `payment_id` |
| Idempotency record | `merchant_id#store_id` | `IDEM#operation#key` |
| Local index (LSI) on state | `merchant_id#store_id` | `state#captured_at` |
| Sparse global index (GSI) for the batch | `psp#currency#date#bucket` | `captured_at` |

- **What the LSI gives:** It finds the captured rows of one store without reading the whole store. It allows strongly consistent reads. It must be created with the table, and it limits one partition key to 10 GB.
- **What the LSI does not give:** It cannot list all captured rows for one PSP, because every query needs a store. A batch would need one query per store.
- **Sparse GSI:** Only captured rows carry the GSI key, so the index holds only batch work. One index partition takes about 1,000 small writes per second, so 10,000 charges per second need at least 10 buckets. I would use 32. This index is eventually consistent, so each claim is a conditional write on the base item, and a later pass picks up rows that appeared late.
- **Choice:** DynamoDB removes the work of managing shards. I still prefer SQL here, because the constraints and the ledger checks are easier to prove.

**Architecture:** The top path is synchronous, and everything below the database is asynchronous.

```text
 Terminal or merchant server
        |  hold, charge, status
        v
 API gateway (auth, rate limit) --> Payment service --> PSP adapters <--> PSP A, PSP B --> networks, banks
                                      |        ^         (own pool, limit      |
                                      v        |          and breaker each)    | callbacks
        +---------------------------------------------------+                  v
        | Payment shards: 1 leader + 2 replicas, 3 zones    | <-- inbox -- Callback receiver
        | payment, attempt, idempotency, ledger, outbox     |
        +---------------------------------------------------+
           |  outbox feed                 ^           ^
           v                              |           |
      Event stream                  Resolver and   Batch builder --> object store --> file sender --> PSPs
        |-> merchant webhooks       expiry sweeper     |                                            |
        |-> merchant balances -> payouts               +--- Reconciler <--- PSP reports, bank statements
        |-> statements and audit archive                        |
                                                                +--> operations queue
```

This is the payment state machine.

```text
 pending --approved--> authorized --charge--> captured --in sealed batch--> settling --item accepted--> settled
    |                     |    |                 |                             |
    | declined, or        |    +--void--> voided <+ (before the batch)          +--rejected--> settle_failed
    | deadline passed     |                                                                       |
    v                     +--no charge in time--> expired              captured <--fixable reason-+
  failed
```

One normal coffee payment takes these steps.

1. The terminal sends a hold of 500 cents with key `k_77`.
2. The first commit saves the key, the payment as `pending`, the attempt as `sent`, and an event.
3. The adapter calls the PSP with `attempt_id` as the reference.
4. The PSP approves. The second commit sets `authorized`, `max_capture = 600` and `expires_at`. The terminal shows "approved".
5. The customer adds a tip of 100 cents. The charge commit sets `captured` with 600 cents and writes the ledger entry.
6. The batch builder puts the payment into a file, and the payment becomes `settling`.
7. The PSP report accepts the item. The payment becomes `settled`, and the ledger records the cash.

**Deep dives:**

1. **Repeated requests:** The database decides who may call the PSP.

   ```sql
   BEGIN;
   INSERT INTO idempotency (merchant_id, store_id, operation, key, request_hash, payment_id)
   VALUES (:m, :s, 'hold', :k, :hash, :pid) ON CONFLICT DO NOTHING;
   -- One row inserted: insert payment, attempt('sent') and outbox, COMMIT, then call the PSP.
   -- No row inserted: ROLLBACK, read the saved row, and never call the PSP.
   COMMIT;
   ```

   - The PSP call happens outside the transaction, so no lock stays open during a slow call.
   - A cache in front can answer repeated reads. It never decides ownership, because it can lose a key in a failover.
   - Each boundary has its own key: the hold, the charge, the PSP attempt, the callback event, the ledger event and the batch.

2. **Charge against expiry:** Both actions update the same row, so only one can win.

   ```sql
   UPDATE payment SET state = 'captured', captured_amount = :final, captured_at = now(),
                      version = version + 1
   WHERE payment_id = :p AND state = 'authorized' AND expires_at > now() AND :final <= max_capture;
   ```

   - Zero changed rows mean that the hold expired, was charged already, or has a lower limit. The service reads the row and returns the exact error.
   - The sweeper sets `expired` with the same type of update. It then sends a release to the PSP and retries it until the PSP confirms.
   - Our expiry comes before the PSP's expiry by more than one full batch cycle. A charge at the last minute therefore still settles in time.
   - If the final amount is above the limit, the merchant asks for an extra hold where the PSP supports it. Otherwise it makes a second payment.
   - If the final amount is lower, the file carries the lower amount. The issuer then releases the rest under its own rules, and an explicit partial release is sent where the PSP offers one.

3. **PSP timeout:** A timeout means that the result is unknown. The PSP may have approved the hold.
   - After 8 s the attempt becomes `unknown`, and the merchant gets `202` with `pending`.
   - The resolver asks the PSP by `attempt_id`, with growing delays and jitter. A callback can also bring the answer.
   - A repeat to the same PSP with the same reference is safe only if that PSP documents deduplication.
   - "Not found" is weak proof, because the request may still be on its way. The resolver sends a reversal and waits for its confirmation before a new attempt starts.
   - After 15 minutes the payment becomes `failed`. Any later approval gets a reversal, and an alert counts it.

4. **PSP or bank unreachable:** Use three layers, and keep their order clear.
   - **Retry with backoff:** Retry only when the call surely did not reach the PSP, or when the same reference is deduplicated.
   - **Circuit breaker:** After repeated errors, stop calling that PSP for a short time and fail fast.
   - **Fallback PSP:** Send new payments to another PSP. An old payment with an unknown result stays with the first PSP, because two PSPs could both approve it.
   - **Charges still work:** A charge makes no PSP call, so shops can finalize holds during the outage. The batch file waits in the object store.

5. **Synchronous hold or a queue:** I keep the hold synchronous.
   - If we write the hold to a queue and answer at once, the merchant knows only that we received it. The merchant has no approval, so the barista cannot safely hand over the coffee.
   - The merchant would then poll or wait for a webhook, and any queue delay adds to the time at the counter.
   - Tap-to-pay has the strictest limit, so its approval never passes through a message bus. Only the batch and settlement work is deferred.
   - A queue also needs care with throughput. A consumer that makes one 0.5 s call at a time handles 2 per second. A rate of 10,000 per second needs 5,000 calls in parallel either way.
   - The first commit already gives the benefit that people want from the queue, because an accepted request is never lost.
   - Online merchants that can wait may choose an asynchronous mode. That mode returns `202` and uses workers behind the outbox.
   - Deduplication lives in the database before any queue. Consumers also need guarded updates, because a queue can deliver a message twice.

6. **Callbacks:** The receiver checks the signature, inserts into `psp_inbox`, and answers `200`.
   - A repeated `event_id` hits the primary key and has no effect.
   - A worker applies the event with a guarded update, such as `WHERE status IN ('sent','unknown')`. A late or old event changes zero rows.
   - The direct answer, the callback and the resolver all use this same update, so their order does not matter.
   - If the receiver fails before the insert, the PSP sends the event again. The resolver covers an event that never comes.

7. **Batch design:** The builder prepares small segments all day and finishes at 10pm.
   - **Claim:** Every 5 minutes, a worker per shard, PSP and currency takes captured rows that are older than 30 minutes. The delay leaves time for a cheap void.

     ```sql
     WITH picked AS (
       SELECT payment_id FROM payment
       WHERE state = 'captured' AND psp = :psp AND currency = :cur AND captured_at < :limit
       ORDER BY captured_at LIMIT 5000 FOR UPDATE SKIP LOCKED)
     UPDATE payment p SET state = 'settling', batch_id = :batch, version = version + 1
     FROM picked WHERE p.payment_id = picked.payment_id
     RETURNING p.payment_id, p.captured_amount;
     ```

   - The same transaction inserts the `batch_item` rows. One shard collects about 3,000 x 300 / 32 = 28,000 captured rows in 5 minutes, so the worker repeats this query until it returns no rows. `SKIP LOCKED` lets several workers run without waiting for each other.
   - **Write:** Each worker writes its segment to the object store. The segment name comes from the batch, the shard and a sequence number, so a rerun writes the same object from the saved items.
   - **Seal:** After the cutoff, the workers claim the remaining rows. The coordinator checks that every shard reported, and then it saves the count, the total and the checksum. A sealed batch never changes.
   - **One file per PSP:** If a PSP wants a single file, the sender joins the segments in order. If it limits the file size, the manifest lists several files under one batch.
   - **Late rows:** The builder selects by state, so a charge that commits after the last claim goes into the next batch.
   - **Work left at 10pm:** At the average rate, 35 minutes of charges remain. That is 35 x 60 x 3,000 = 6.3 million rows, or 350 s at 18,000 rows per second. After a full peak it is 21 million rows, or about 19 minutes.
   - **Send:** The sender uses `batch_id` as the PSP reference. The batch moves through `open`, `sealed`, `submitted`, `acknowledged` and `completed`.
   - **Timeout on sending:** The sender asks the PSP for the state of `batch_id`. It sends the same file again only when the PSP does not have it or deduplicates on the id.
   - **Partial failure:** The PSP returns a result for each item. Accepted items become `settled`. An item with a fixable rejection returns to `captured` and joins a new batch. Items with an unknown result stay in `settling`.

8. **Ledger:** Each event adds rows with equal debits and credits. The fees below are illustrative numbers for the 6.00 payment.

   | Moment | Debit | Credit |
   |---|---|---|
   | Hold | No entry | No entry, because no money has moved |
   | Charge | user_funds 6.00 | merchant_payable 6.00 |
   | PSP settles | bank_cash 5.85 and psp_fee 0.15 | user_funds 6.00 |
   | Payout to the merchant | merchant_payable 6.00 | bank_cash 5.80 and fee_revenue 0.20 |

   - `user_funds` is the amount that the customer's side owes us, and it returns to zero at settlement.
   - The remaining cash is 5.85 - 5.80 = 0.05, which equals our fee of 0.20 minus the PSP fee of 0.15.
   - The charge and settlement entries have 2 + 3 = 5 rows per payment. The payout is one summed entry per merchant and day.
   - Some teams also record holds in the ledger. In that case, use two separate memo accounts, such as customer holds and held funds, and reverse the entry at charge or expiry.
   - An error is fixed with a new reversing entry. The merchant balance is a sum over the ledger, so we can rebuild it at any time.
   - If an item has a final rejection, a reversing entry removes the charge entry, and the merchant gets a webhook.

9. **Reconciliation:** State who writes each report and how its rows are identified.

   | Report | Producer | Key | What we compare |
   |---|---|---|---|
   | Transaction report | PSP | `attempt_id` and the PSP reference | approvals and declines against `auth_attempt` |
   | Settlement report | PSP or acquirer | `batch_id` and `payment_id` | item results, amounts and fees against `batch_item` |
   | Bank statement | our bank | deposit reference and value date | the net deposit against the total of `bank_cash` entries |

   - The acquirer is the bank that processes cards for merchants. If the interviewer frames the task at that level, the report has the acquirer's reference, so we must store that reference too.
   - The job loads each report into a table and joins it with our items. It runs in parallel by a hash of `payment_id`.

   | Difference | Likely cause | Action |
   |---|---|---|
   | We have it, and the PSP does not | late item or lost file | Wait one cycle, ask the PSP, then return it to `captured`. |
   | The PSP has it, and we do not | lost result or bug | Open an urgent case and look for the attempt. |
   | The amounts differ | fee, currency or tip error | Hold the payout for that item and correct it with a new entry. |
   | It appears twice | duplicate at the PSP | Ask the PSP for a refund, and page the owner. |

10. **Coffee-shop orders:** Add this part only when the prompt includes ordering.

    ```text
    order: created -> awaiting_payment -> accepted -> preparing -> ready -> picked_up
                              |               |
                              +-- declined ---+-- shop cancels --> cancelled
    ```

    - **Tables:** Use `orders(order_id, store_id, status, payment_id, total, version)`, `order_item(order_id, item_id, qty, unit_price)` and `stock(store_id, item_id, on_hand, reserved)`.
    - **Price:** The server computes the total from the menu and copies each price into the order. It never trusts a price from the phone.
    - **Inventory:** Reserve stock with `UPDATE stock SET reserved = reserved + :q WHERE on_hand - reserved >= :q`, together with the store and item keys. A decline or a timeout job releases the reservation.
    - **Order of steps:** Create the order, reserve stock, hold the payment, and then send the order to the barista screen. An `accepted` event in the outbox feeds that screen.
    - **When to charge:** Charge at pickup, because the shop then knows the tip and any missing item. A cancelled order voids the hold.
    - **Unknown payment:** The screen says that we are checking. Staff should wait for the result before they take the card again.
    - **Online store:** Charge when a package ships. Several packages need several charges, so a `capture` table replaces the single captured amount. A counter on the payment row keeps their sum within the approved amount.

11. **Card data:** The terminal or a hosted page sends the card to a separate vault, and we store only a token. This keeps most services outside the strictest PCI-DSS scope. Encrypt data at rest, limit staff access by role, and log each access.

**Trade-offs:**

| Decision | Choice and reason | Cost, or when I would switch |
|---|---|---|
| Hold path | Synchronous, because the merchant gets a true answer. | It keeps connections open. An online merchant that can wait may use the queue. |
| Database | Sharded PostgreSQL, for constraints and multi-row transactions. | We run the shards. DynamoDB is better if the team wants no database operations. |
| Shard key | `hash(merchant_id, store_id)`, so keys, payments and store statements stay together. | A report for a whole chain reads many shards, so a separate read store serves it. |
| Batch work | Segments all day, so little is left at 10pm. | A void after 30 minutes can become a refund. |
| Ledger place | On the payment shard, in the same commit. | Accounting teams need a feed to a central store. |
| Unknown result | Stay `pending`, because a guess can hold funds twice. | The customer may wait at the counter. |
| Replicas | Wait for one of two replicas in another zone before each commit returns. | It adds a few milliseconds, but one zone can fail without losing a key. |

**Shard key options:** This choice is a likely discussion point.

| Key | Good for | Problem |
|---|---|---|
| `transaction_id` | It spreads writes evenly. | The request key cannot be unique on one shard, unless the id is derived from that key. Merchant reports read every shard. |
| `merchant_id` | Statements and reconciliation stay local. | A large chain with 20% of the traffic makes 6,000 commits per second, which is three times the limit of one shard. |
| `merchant_id` and `store_id` | It keeps most locality, and one shop is always small. | A large online merchant has one store, so it gets a fixed set of virtual stores chosen by a hash of the request key. |
| Bank or acquirer | It fits only work that belongs to one bank. | A few banks take most of the traffic. |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Our server stops after the first commit | The attempt stays `sent`. After 30 s the resolver asks the PSP. The merchant's retry reads the saved row. |
| Our server stops after the PSP approves | The state is the same as above, so the resolver or the callback finds the approval. |
| A PSP with half the traffic stops | The breaker opens after about 10 s. Up to 5,000 x 10 = 50,000 attempts are unknown. At 500 queries per second they clear in 100 s after the PSP returns. |
| A shard leader fails | A replica that has every commit takes over. Clients retry with the same key. |
| The event stream stops | Payments continue. Outbox rows wait, and webhooks are late. |
| A batch worker stops | Its transaction rolls back, or its saved items let another worker write the same segment. |
| The PSP rejects the whole file | The batch is marked `rejected` and kept. Its items return to `captured` after the PSP confirms that it processed none. |

- **Page at the first case:** Two approved attempts for one payment, an unbalanced ledger event, or a payment in two accepted batches.
- **Hold path:** Track approval rate, latency and timeout rate per PSP. Separate our own time from the PSP's time.
- **Stuck work:** Track the count and the age of `pending` payments, unknown attempts, old `captured` rows and undelivered webhooks.
- **Batch:** Alert when a batch is not sealed 30 minutes after the cutoff, or not acknowledged before the PSP deadline.
- **Reconciliation:** Track the number and the value of differences, and the age of each open case.
- **Holds:** Track the share of holds that expire. A sudden rise suggests that a merchant's charge calls fail.
- **Audit:** Keep every state change and staff action in append-only storage. Two people approve a manual correction.

**Follow-ups:**

1. **What changes at 10 times the traffic?** Peak commits grow to 300,000 per second. That needs 300,000 / 2,000 = 150 shards, so use 256. Start with many logical shards, so a move copies whole logical shards. A pooler lets many app servers share few database connections. A cache answers repeated keys, and the unique key still decides. PSP calls in flight grow to 50,000, so the real work is new PSP contracts, limits per PSP and fair limits per merchant.
2. **How do you launch worldwide?** Give each merchant a home region, and write its payments only there. Use a PSP connection near that region, so an approval does not cross an ocean. Keep EU personal data in the EU, and keep payment records as long as financial law requires, even after a deletion request. Run a separate batch and cutoff for each region. If a whole region fails, a copy without the last commits could miss a request key. The second region therefore checks unknown attempts with the PSP before it accepts retries.
3. **What happens when the PSP is unreachable in the middle?** The attempt becomes `unknown`, and the resolver finds the truth. The breaker protects the PSP, and new payments use another PSP.
4. **What does the merchant have after a queued hold?** The merchant has a receipt and no approval. It must not release the goods until the final state arrives.
5. **Where does deduplication live?** It lives in the shard, in unique keys that commit with the state change. A cache or a queue feature can reduce work, but neither one is the guarantee.
6. **How does the batch scale?** Work splits by PSP, currency and shard, and segments are prepared all day. Each part can be repeated safely, because its items are saved first.
7. **Can we approve part of an amount?** Yes, if the merchant allows it and the PSP returns a lower amount. The response shows `approved_amount`, and the merchant asks for the rest with another method. If the merchant does not allow it, we reverse the partial approval.
8. **How long does a hold last?** The issuer and network set the outer limit, so we store it for each payment. Our own limit is shorter. A long hold blocks the customer's money, and a short one risks an expired charge.
9. **Is this exactly once?** Delivery is at least once. Unique keys and guarded updates give each message one effect on our side. The PSP needs a status query or a reversal to complete the guarantee.
10. **How do refunds work?** A refund has its own key, state and ledger entry. A guarded update keeps the sum of refunds within the captured amount. A refund timeout follows the same unknown path.

**What a strong answer shows at each level:** The reports give no official rubric, so this table is a coaching estimate. One report is tagged L5.

| Level | Evidence in the answer |
|---|---|
| L3 | The candidate separates hold, charge and batch, draws the states, and uses a request key. |
| L4 | The candidate writes real endpoints and tables with types. The candidate adds the partial index, the outbox, repeated callbacks and a balanced ledger entry. |
| L5 | The candidate leads the scope discussion and defends a synchronous hold. The candidate handles unknown results, partial batch failure, expiry races and the shard key without hints. |
| L6 and above | The candidate finds the PSP contract limit, separates the report producers, plans region failure, and explains ownership, audit and rollout. |

**Common mistakes:** These errors lose the most credit.

- The candidate presents a prepared payment design before reading the prompt.
- The candidate leaves out idempotency, which the source calls the most common fatal gap.
- The candidate accepts eventual consistency for money records.
- The candidate says "a database" without naming it, its schema and its downside.
- The candidate says that a job sends the captured rows, but gives no index, grouping or plan for a partial failure.
- The candidate sends a timed-out hold to a second PSP.

One reported candidate was told that the answer covered almost everything and still did not pass. Aim for clear answers on each step, and do not read the result from comments during the loop.
