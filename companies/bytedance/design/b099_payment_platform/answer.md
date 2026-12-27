# b099 answer: Payment platform with holds, settlement and safe retries

**Core idea:** The platform durably records its intent before it calls the bank, and it allows only one live attempt per payment. An unknown outcome is resolved before any new attempt starts. Settlement reads the same records that the hold wrote.

**Plan for 60 minutes:** Spend 5 minutes on scope, 3 on numbers, and 5 on the state machine. Spend 10 on the APIs, data and diagram. Spend 25 on idempotency, timeouts, the ledger and settlement. Use the rest for scale, monitoring and questions.

**Plan for 10 to 15 minutes:** Draw the state machine in under 3 minutes. Then explain the idempotency insert, the live-attempt rule and the ledger entries for one charge. Mention sharding and reconciliation in one sentence each.

**Order of topics:** Present the state machine first, then durability, then idempotency, and then scaling. The reports name an early jump to database sharding as a common mistake. They also say that the full round moves past the success path into consistency and failure cases, with no fixed checklist.

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Does "transaction" mean a charge or a database write? | It means one confirmed charge. |
| When does the merchant see success? | The merchant sees success when the bank approves the hold. |
| Do we move the money ourselves? | External banks and providers move it, and we orchestrate. |
| What does 99.99% cover? | It covers durable acceptance and truthful status. It does not cover an issuer's decline. |
| Can the bank deduplicate on our reference? | Some banks can. The design must be safe when a bank cannot. |
| Must payment data stay in one country? | We assume yes for USDS, so all three regions are in the United States. |
| Which capacity did the bank network agree to? | We must ask, because this number can be lower than our peak. |

The design keeps five invariants, and every later choice serves one of them.

1. A merchant, operation and key map to at most one result.
2. A payment has at most one live attempt.
3. Captured plus released money never exceeds the authorized amount.
4. Every ledger journal balances, and no journal is ever edited.
5. The platform never reports a guess, so an unknown outcome stays `processing`.

**Scale:** All capacity figures below are planning assumptions, and a load test must confirm them.

| Quantity | Arithmetic | Result |
|---|---|---|
| Daily charges | 50,000/s x 86,400 s | 4.32 billion |
| Bytes per charge | payment 800 + attempt 700 + idempotency 400 + hold and capture 300 + 8 ledger lines x 100 + 2 events x 250 | 3,500 B |
| Logical data per day | 4.32 billion x 3,500 B | 15.1 TB |
| Raw data per day with 5 replicas | 15.1 TB x 5 | 75.6 TB |
| Peak commits | 1M/s x 2 commits on the charge path | 2M/s |
| Shards needed | 2M/s / 5,000 commits/s per shard | 400, so use 512 |
| Load per shard | 2M/s / 512 | about 3,900 commits/s |
| Hot data per shard | 15.1 TB x 90 days / 512 | about 2.7 TB |
| Bank calls in flight | 1M/s x 1 s average latency | 1M |
| Adapter hosts | 1M / 5,000 calls per host, then x 1.5 for the loss of one of three regions | 300 |
| Settlement rate | 4.32 billion / 4 hours (14,400 s) | 300,000 items/s |
| Settlement files | 4.32 billion / 1M items per file | 4,320 files per day |

- **Bank capacity is the real limit:** Suppose the bank contract allows 100K authorizations per second. A 10-minute peak then leaves 900K/s x 600 s = 540M requests waiting. They need at least 540M / 100K = 5,400 s, or 90 minutes, even with no new arrivals. A payer will not wait that long.
- **Consequence:** The platform needs contracts with several acquirers, meaning the banks that process charges for merchants. It also needs a merchant-side waiting room and admission control before the hold. More database shards do not solve this limit.
- **Webhook backlog:** The workers deliver 200K events per second. During the peak they fall behind by 800K/s x 600 s = 480M events. After the peak, they drain at 200K - 50K = 150K/s, so the backlog clears in 3,200 s, or about 53 minutes. Merchants use the direct response or the status API during that time.
- **Availability:** A 99.99% target allows 86,400 s x 0.0001 = 8.64 s of full outage per day, which is about 4.3 minutes in 30 days. Manual failover is too slow for this budget.

**API:** All write calls need an `Idempotency-Key` header and merchant authentication.

| Call | Purpose | Main result |
|---|---|---|
| `POST /v1/payments` | It creates a payment, and `confirm=true` also starts the charge. | `payment_id`, `status`, `client_secret`, and `redirect_url` when the payer must act |
| `POST /v1/payments/{id}/confirm` | It starts an attempt with a payment token. | `200` with a final state, or `202` with `processing` |
| `POST /v1/payments/{id}/capture` | It captures all or part of a manual hold. | `funds_status` |
| `POST /v1/payments/{id}/cancel` | It releases a hold before capture. | `canceled`, or `202` while a reversal runs |
| `POST /v1/refunds` | It refunds all or part of a captured payment. | `refund_id`, `status` |
| `GET /v1/payments/{id}` | It returns the state, the version and the attempt history. | the payment |
| `POST /v1/provider-callbacks/{provider}` | It accepts signed provider events. | `200` after a durable write |
| `POST /v1/events/{id}/redeliver` | It sends a webhook again. | `202` |

```json
{"merchant_order_id": "o_55", "amount": 10000, "currency": "USD",
 "payment_token": "tok_9", "capture_method": "automatic", "confirm": true}
```

- **Same key and same body:** The call returns the stored result. If the first call is still running, the answer is `202` with the same `payment_id`.
- **Same key and different body:** The call returns `422`, because the client has a bug and we must not guess.
- **Decline:** A decline is a stored result, so the same key returns the same decline. The payer needs a new key to try another card. A voided attempt works the same way: the old key returns `requires_confirmation`, and the next confirm call needs a new key.
- **Status codes:** A `5xx` or a dropped connection tells the client to retry with the same key. The SDK does this automatically with backoff and jitter.

**Data model:** One relational shard holds every row that a charge must change together.

| Table | Main fields | Rule that protects money |
|---|---|---|
| `idempotency` | merchant_id, scope, key, request_hash, payment_id, state, response | primary key (merchant_id, scope, key) |
| `payment` | payment_id, merchant_id, merchant_order_id, amount, currency, status, funds_status, version, confirm_deadline | every update checks the old status and version |
| `attempt` | attempt_id, payment_id, provider, provider_ref, provider_auth_code, status, failure_code, sent_at, request and response details with sensitive data removed | a partial unique index allows one live attempt per payment |
| `hold` | attempt_id, authorized, captured, released, expires_at | CHECK (captured + released <= authorized) |
| `capture` | capture_id, payment_id, amount, status, batch_id | one capture belongs to at most one open batch |
| `batch` | batch_id, provider, cutoff, item_count, total, file_hash, status | a sealed batch never changes |
| `ledger_line` | journal_id, line_no, account, side, amount, currency | unique (journal_id, line_no), and rows are append-only |
| `provider_inbox` | provider, provider_event_id, payload_ref | unique (provider, provider_event_id) |
| `payment_event` | payment_id, sequence, type, data | append-only history, which also serves as the outbox |
| `webhook_delivery` | event_id, merchant_id, payment_id, endpoint_id, status, retry_count, next_retry_at, last_response | unique (event_id, endpoint_id) |

- **Attempt states:** The states are `awaiting_payer`, `sent`, `approved`, `declined`, `unknown` and `voided`. The live states are `awaiting_payer`, `sent`, `unknown` and `approved`.
- **Payer action:** Some payments need the payer to approve them on a bank page first. The attempt then waits in `awaiting_payer`, the payment stays `processing`, and the response carries a redirect. The attempt moves to `sent` when the payer finishes. The 30-second sweeper skips this state. At the confirm deadline, the resolver asks the provider before it closes the attempt.
- **Other state names:** One report uses a second set of names. `CREATED` covers the first two states here, and `PENDING` is `processing`. `UNKNOWN` lives on the attempt in this design. The names for success, failure and cancellation match directly.
- **Scope of a key:** The scope is `create` for a new payment. For confirm, capture and refund, the scope is the operation plus the payment ID.
- **Shard choice:** A new payment goes to logical shard `hash(merchant_id, key) mod 4096`, and each of the 512 physical shards holds 8 logical shards. The payment ID contains that shard number, so later calls route directly. A retry always reaches the shard that holds its key.
- **Hot merchant:** This hash spreads one large merchant over all shards. Sharding by merchant ID alone would send a whole flash sale to one shard.
- **Sensitive data:** These tables hold a token, the card brand and the last four digits. They never hold the card number or the security code.

**Architecture:** The charge path is short, and all slow work starts from the event log.

```text
 Payer SDK ---- card data ----> Card vault (PCI zone) --+
    | token                                             | detokenize
    v                                                   v
 Merchant --> API gateway --> Payment service --> Provider adapters <--> Banks
              auth, limits      |         ^            (PCI zone)          |
                                v         |                                |
              +------------------------------------------+                 |
              | Payment shards (quorum over 3 regions)   |  signed         |
              | keys, payments, attempts, holds,         |<- callbacks ----+
              | captures, ledger, events, inbox          |
              +------------------------------------------+
                 | change feed                  ^
                 v                              | read rows, apply guarded updates
            Event queue                         |
                 |                              +-- Unknown resolver ---> banks: query, reverse
                 +--> Webhook workers           +-- Settlement batcher -> banks: sealed files
                 |        --> merchants         +-- Reconciliation <----- banks: daily reports
                 +--> Merchant accounts
                 |        --> payouts
                 +--> Merchant view store
                 +--> Audit archive
```

This is the payment state machine.

```text
 requires_payment_method --token--> requires_confirmation --confirm--> processing
        ^                                   ^                            | | | |
        |                                   +---- attempt proven void ---+ | | |
        +------------------ declined, another try is allowed --------------+ | |
                      succeeded (hold approved) <----------------------------+ |
                      failed (final decline or deadline passed) <--------------+

 canceled: from the first two states, from processing when a requested cancel is resolved,
           or from succeeded while the hold is not captured
 funds_status: none -> held -> captured -> submitted -> settled
                         \-> released or expired    submitted -> rejected
```

One successful charge takes these steps.

1. The SDK sends the card to the vault and receives a token.
2. The payment service commits the key, the payment, the attempt in state `sent`, and an event. This is the first commit.
3. The adapter calls the bank with `provider_ref = attempt_id`.
4. The bank approves. The second commit sets the attempt to `approved` and the payment to `succeeded`. It also creates the hold and the capture, and it stores the response and an event.
5. The merchant gets the direct answer, and a webhook follows.
6. The batcher seals captures into a file and submits it.
7. The bank report confirms each item, and the ledger moves the money to the merchant's available balance.

**Deep dives:**

1. **Safe retries:** The first commit decides who may call the bank.

   ```sql
   BEGIN;
   INSERT INTO idempotency (merchant_id, scope, key, request_hash, payment_id, state)
   VALUES (:m, 'create', :k, :hash, :pid, 'in_progress')
   ON CONFLICT DO NOTHING;
   -- One inserted row: insert payment, attempt('sent') and event, then COMMIT and call the bank.
   -- Zero inserted rows: ROLLBACK, read the row, and never call the bank.
   COMMIT;
   ```

   - Two equal requests can arrive together. The second insert waits for the first transaction, and then it reports a conflict.
   - A retry never takes over a bank call. If the first server crashed, the resolver finishes the attempt, and the retry only reads the result.
   - A second key for the same payment meets the live-attempt index, so the confirm call returns the current payment.
   - Two keys on two new payments for the same order are a different risk. The merchant can turn on an order guard, which reserves (merchant_id, merchant_order_id) before the charge. The reservation stores a payment ID that is derived from the merchant and key, so a true retry finds its own reservation. If everyone uses it, the peak becomes 3M commits per second and needs 768 shards for the same load per shard.
   - A short key lifetime would break the promise, because a late retry would look new. The full response can expire after 30 days, but the key and payment ID stay as long as the payment does. The key moves to the archive with its payment, and a Bloom filter tells the service when it must check the archive.
   - A cache can speed up repeated reads, but it never decides ownership. A cache can lose a key during failover.

2. **Durability of the key:** An acknowledged commit must survive the loss of a region.
   - Suppose replication is asynchronous and a leader fails. The new leader may not have the key, so a retry would charge again.
   - The design uses five replicas in three nearby regions (2, 2 and 1) with a commit quorum of 3. The loss of any one region leaves at least 3 replicas.
   - This choice adds roughly 10 to 30 ms per commit. That cost is small next to a bank call of about one second.

3. **Bank timeout:** A timeout means that the outcome is unknown. It does not mean that the charge failed.

   ```text
   sent --no answer in 8 s--> unknown --status query--> approved | declined
                                 |
                                 +-- not found --> wait for the bank's processing window
                                                   --> send reversal --> voided
   ```

   - The merchant receives `202` with `processing`. A resolver then queries the bank by `attempt_id`, with backoff and jitter.
   - A "not found" answer is not proof, because the original request may still be on its way. The resolver waits, sends a reversal, and gets an acknowledgment before it sets `voided`.
   - The payment then returns to `requires_confirmation`, and a new attempt can start.
   - The service never switches to a second bank while the first outcome is unknown. Two banks could both approve.
   - A resend to the same bank with the same reference is safe only if that bank documents deduplication.
   - Each payment has a confirm deadline, such as 15 minutes. An approval that arrives after the deadline is reversed, and the payment becomes `failed`.
   - If a bank approves an attempt that is already `voided`, the service sends another reversal and raises an alert.

4. **Crash in the middle of a charge:** The saved state always shows the next safe step.

   | Crash point | What is saved | Recovery |
   |---|---|---|
   | Before the first commit | Nothing is saved. | The client retries with the same key and starts normally. |
   | After the first commit, before the bank call | The attempt is `sent`. | A sweeper marks it `unknown` after 30 s, and the resolver runs. |
   | After the bank approves, before the second commit | The attempt is `sent`. | The status query or the callback finds the approval. |
   | After the second commit, before the reply | The result is saved. | A retry returns the stored response. |
   | After the second commit, before the event is published | The event row is saved. | The change feed resumes from its last position. |

   The second and third cases look the same in our database, because both show only a `sent` attempt. This is why the resolver always asks the bank before it acts.

5. **Guarded updates:** Direct answers, callbacks and the resolver can race, so each one uses the same conditional update.

   ```sql
   UPDATE attempt SET status = 'approved', provider_auth_code = :code
   WHERE attempt_id = :a AND status IN ('sent', 'unknown');
   ```

   If the update changes zero rows, the transaction writes no payment, hold or ledger change. The service then reads the current status, and a late approval of a `voided` attempt goes to the reversal path. If it changes one row, the same transaction updates the payment, the hold, the capture and the event. Callbacks also insert into `provider_inbox`, so a repeated event has no second effect.

6. **Ledger:** The ledger uses double entry, so every journal has equal debits and credits. The example is a charge of 10,000 cents with an illustrative fee of 320 and an illustrative network cost of 180.

   | Moment | Debit | Credit |
   |---|---|---|
   | Hold | No journal, because no money has moved. | The `hold` row records the promise. |
   | Capture is batched | network_receivable 10,000 | merchant_pending 9,680 and fee_revenue 320 |
   | Bank confirms settlement | bank_cash 9,820 and network_cost 180 | network_receivable 10,000 |
   | Funds move to the merchant account | merchant_pending 9,680 | transfer_clearing 9,680 |
   | Merchant shard receives them | transfer_clearing 9,680 | merchant_available 9,680 |
   | Payout | merchant_available 9,680 | bank_cash 9,680 |

   - The remaining cash is 9,820 - 9,680 = 140, which equals the fee of 320 minus the cost of 180.
   - The first three journals live on the payment shard, and they have 3 + 3 + 2 = 8 lines. A ledger module writes each one in the same local transaction as its status change, so no journal needs a distributed transaction.
   - A deterministic journal ID, such as `capture:{capture_id}`, makes a repeated posting harmless.
   - Nobody updates one global balance row, because 1M updates per second on one row would fail. Workers sum the lines per account and shard.
   - The merchant account lives on its own shard. It receives one summed journal per batch and merchant, and `transfer_clearing` must return to zero.
   - Staff correct an error with a reversing journal. They never edit or delete a line.

7. **Hold and settlement agreement:** The batch job builds its items only from approved holds.
   - A worker claims rows with `UPDATE capture SET batch_id = :b WHERE status = 'ready' AND batch_id IS NULL`. The `hold` check stops the platform from capturing more than the approved amount.
   - The worker then seals the batch with an item count, a total and a file hash. A sealed file never changes.
   - If the submission times out, the worker queries by batch ID. It resends the same file only when the bank confirms that it does not have the batch, or when the bank deduplicates batches.
   - The bank accepts or rejects each item. A rejected item can enter a new batch only after a definite rejection.
   - A final rejection after `succeeded` sets `funds_status` to `rejected`, and the merchant receives a separate webhook. The merchant accepts this small risk when it ships at hold time.
   - The platform settles within one day. It alerts on any hold that is older than 3 days, because holds expire. The expiry time depends on the network, so it is stored per hold.
   - A daily check compares three records: the holds and captures, the ledger, and the bank report. It checks each item, and then it checks counts and totals.

8. **Saga view:** The saga is the ordered set of local steps, and each step has a defined way back.

   | Step | Local record | Compensation |
   |---|---|---|
   | Authorize | attempt and hold | Send a reversal, which releases the hold. |
   | Capture and settle | capture and batch | Remove the item before sealing, or refund after submission. |
   | Ledger | journal | Post a reversing journal. |
   | Webhook | event and delivery | Send a newer event, because a sent message cannot be recalled. |

9. **Declines and retries:** The failure code selects the policy.
   - A hard decline, such as a stolen card or a closed account, is never retried with the same card.
   - A soft decline, such as insufficient funds, can be retried later for subscriptions. An example policy uses days 1, 3 and 5, and it must respect the card network's limits.
   - When the payer is present, the payment returns to `requires_payment_method`, and the payer chooses another method.
   - Every try is a new attempt under the same payment, so the history stays complete.

10. **Webhooks:** Delivery is at least once, and events can arrive out of order.
    - Each event has an ID and the payment version. The merchant ignores a repeated ID or an older version.
    - The platform signs the body and a timestamp. It retries with growing delays for up to 3 days, and then the event waits for manual redelivery.
    - Each merchant has its own limit, so one slow endpoint cannot block the others.

11. **Chargebacks:** A dispute can arrive weeks after settlement.
    - The service replays `payment_event` rows to rebuild the exact timeline and to collect evidence. External calls and webhooks stay off during a replay.
    - The dispute posts a new journal that moves money from `merchant_available` to `dispute_reserve`. A won dispute posts the reverse.
    - A replay that posts journals uses the same journal IDs, so it cannot post twice.

12. **Card data:** The SDK sends the card directly to the vault, so merchants and the payment service handle only tokens. The vault and the adapters run in a separate network with strict access and audit logs. The vault encrypts each card with managed keys, and it never stores the security code after authorization. This separation makes the PCI-DSS audit scope smaller.

The gateway, payment service, adapters and workers keep no local state, so any server can take over from another. All durable state lives in the shards and the queue.

**Trade-offs:**

| Decision | Choice | Alternative and its cost |
|---|---|---|
| Ledger location | It shares the shard with the payment. | A separate ledger service gives cleaner ownership, but it needs an asynchronous step and a consistency check. |
| Multi-step work | A saga uses local transactions. | Two-phase commit does not work, because banks do not join our transactions. |
| Replication | A quorum spans three regions. | Asynchronous replication is faster, but it can lose a key and charge twice. |
| Shard key | It hashes the merchant and the key. | Hashing the merchant alone makes merchant reports easy, but it creates hot shards. |
| Unknown outcome | The payment stays `processing`. | An early failure answer feels faster, but the payer may be charged for a failed order. |
| Events | The outbox uses the database change feed. | Writing to the database and the queue separately can lose an event. |
| Success at hold time | The merchant can ship sooner. | Success at settlement is safer for the merchant, but it arrives hours later. |

The shard key makes merchant lists and reports hard, because one merchant's rows are on all shards. An event consumer therefore builds a merchant view in a separate store. That view can be a few seconds late, and it never decides a charge.

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| One bank is slow or down | A circuit breaker opens for that bank. New attempts use another bank, and old unknown attempts stay with the first one. |
| A full bank outage for 60 s at peak | Without a breaker, 60M attempts become unknown. At 50K status queries per second, they need 1,200 s, or 20 minutes. The first calls time out after 8 s, so assume that a breaker opens at 10 s. This cuts the total to 10M attempts and 200 s. |
| A shard leader fails | A replica takes over after an election. Writes to that shard fail for a few seconds, and clients retry with the same key. |
| The event queue is down | Charges continue, because events are saved in the shards. Webhooks arrive late. |
| The bank capacity is full | Admission control rejects a new charge before the first commit with `429` and a retry time. It never drops an accepted charge. |
| The settlement file is rejected | The sealed batch is marked as rejected and never edited. After the bank confirms the rejection, the captures return to `ready` with an empty `batch_id`, so a worker can claim them for a new batch. No ledger line claims that they settled. |
| A provider sends a false callback | The signature and timestamp checks reject it. |

- **Money invariants:** Page someone when a payment has two approved attempts, when a journal does not balance, or when captures exceed a hold. The threshold for each one is a single case.
- **Service health:** Track accepted requests, latency without bank time, and commit latency per shard.
- **Bank health:** Track the authorization success rate, error rate, timeout rate and latency per bank and per card issuer. Also track callback lag, which is the delay between a provider event and our stored update.
- **Unfinished work:** Track the count and age of `processing` payments, unknown attempts, unsettled holds and undelivered webhooks. Track the webhook retry rate too. Age shows a stuck item better than count does.
- **Reconciliation:** Track mismatches by type and amount. Put unexplained money in a suspense account, and give each case an owner.
- **Audit:** Write every state change and staff action to an append-only store. Two people must approve a manual money movement.
- **Release safety:** Send a new version to a small share of shards first. Run fault tests that stop a server at each point in the crash table.

**Follow-ups:**

1. **Why can a retry not charge twice?** The key and the attempt are committed together before the bank call. A retry finds the key and only reads the result. The live-attempt index blocks a second attempt under another key, and the quorum keeps the key through a failover. This guarantee has one external limit: the bank must support a status query, a reversal or deduplication. Reconciliation catches a bank error and triggers a refund.
2. **How do the hold and the batch agree?** Each capture comes from one approved hold, and a database check limits its amount. Each capture enters one sealed batch. The bank report then confirms every item, and only that report posts the settled journal.
3. **What happens on a bank timeout?** The attempt becomes `unknown`, and the payment stays `processing`. The resolver queries the bank, and it reverses the attempt if the bank cannot find it. No new attempt starts before that work ends.
4. **What happens when a component fails midway?** The last commit shows the state. The sweeper finds old attempts, the change feed resumes, and every repeated action uses the same ID.
5. **How do refunds work?** A refund has its own record, key and states: `pending`, `succeeded` and `failed`. A conditional update keeps the sum of refunds at or below the captured amount. The service first reserves the merchant's balance, and then it calls the bank with `refund_id`. A definite failure releases the reserve. A timeout follows the same unknown path as a charge.
6. **What if the payer cancels while the charge is processing?** The service records the cancel request. If the bank approves later, the service reverses the hold and sets `canceled`.
7. **How do status reads scale?** Assume 3 reads per charge, which gives 3M reads per second at peak. Replicas serve them with a staleness limit of about one second. An old read can show `processing` for too long, but it cannot invent a success. The SDK uses one long request instead of fast polling.
8. **Is this exactly once?** Network delivery is at least once. The unique keys make repeated deliveries have one effect inside our system.

**What a strong answer shows at each level:** The level map comes from the reported guide, and it is approximate.

| Level | Evidence in the answer |
|---|---|
| 1-1 to 1-2 (new grad) | The candidate draws the states, explains the unique key, and separates payments from attempts. The candidate knows that a timeout does not mean failure. |
| 2-1 to 2-2 | The candidate adds the outbox, guarded updates, callback deduplication and a correct ledger example. The candidate handles most crash points with small hints. |
| 3-1 to 3-2 (senior) | The candidate leads the discussion and states invariants first. The candidate explains reversal after "not found", sealed batches, hot merchants, and why key durability needs a quorum. |
| 4-1 and above | The candidate questions the 1M target and finds the bank capacity limit. The candidate also covers multi-region cost, audit scope, staff controls, rollout and team ownership. |

**Common mistakes:** These errors lose the most credit.

- The candidate starts with sharding before the states are clear.
- The candidate retries a timed-out charge at another bank.
- The candidate keeps idempotency keys only in a cache.
- The candidate calls the bank inside an open database transaction, which holds locks for a second or more.
- The candidate marks a payment as settled when the file is sent.
