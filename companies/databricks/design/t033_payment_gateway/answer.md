# t033 answer: Payment gateway for several card types

**Core idea:** The gateway saves its intent before it calls a processor, and it allows one live authorization attempt per payment. A missing answer is unknown, and it is never treated as a failure. Card differences live in adapters and a capability table, so the core state machine stays the same for every card.

**Plan for 60 minutes:** Spend 6 minutes on scope and 3 on numbers. Spend 6 on the state machine and card types, and 12 on the API, tables and diagram. Spend 25 on idempotency, unknown outcomes, capture and routing. Use the rest for scale, monitoring and questions.

**First sentence to say:** "I will list my topics first: card types, authorize, capture, retries, idempotency and failures. I will come back to this list after each question."

**Terms:** An *issuer* is the bank that gave the payer the card. A *card network* carries messages between banks. A *processor* is the outside company that we call, and it reaches the networks for us.

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Which card types are in scope? | Credit cards and debit cards, over several networks and two or more processors. |
| Does the merchant capture separately? | Yes. Automatic capture is an option. |
| Can the final amount differ from the authorized amount? | It can be smaller. It cannot be larger. |
| Do processors deduplicate on our reference? | Some do. The design must be safe when one does not. |
| What is the peak rate? | 2,500 payments per second. |
| Do we store card numbers? | Only the vault stores them. Every other service sees a token. |
| Are refunds and disputes in scope? | They are extensions with their own records. |

The design keeps five invariants, and every later choice serves one of them.

1. A merchant, operation and key map to at most one result. For a call on an existing payment, the operation includes the payment ID.
2. A payment has at most one live attempt.
3. Captured plus released money never exceeds the authorized amount.
4. Every ledger journal balances, and no journal is ever edited.
5. The gateway never reports a guess.

**Scale:** The source gives no numbers, so these are planning assumptions that a load test must confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average rate | 20M payments / 86,400 s | about 231/s |
| Peak rate | 231/s x 10 = 2,310/s | design for 2,500/s |
| Peak commits | 2,500 x 2 for authorize + 2,500 x 1 for capture | 7,500/s |
| Shards | 7,500 / 2,000 commits/s per shard = 3.75 | use 8, at about 940/s each |
| Bytes per payment | payment 800 + attempt 700 + 2 keys x 400 + authorization and capture 300 + 8 ledger lines x 100 + 3 events x 250 | 4,150 B |
| Logical data per day | 20M x 4,150 B | 83 GB |
| Raw data per day | 83 GB x 3 replicas | 249 GB |
| Hot data per shard | 83 GB x 90 days / 8 | about 0.93 TB |
| Processor calls in flight | 2,500/s x 1 s average latency | 2,500 |
| Calls in flight if every call times out | 2,500/s x 8 s | 20,000 |
| Adapter hosts | 20,000 / 2,000 calls per host x 1.5 for the loss of one of three regions | 15 |
| Status reads at peak | 2,500/s x 5 reads per payment | 12,500/s |
| Settlement | 20M items / 2 hours (7,200 s) | about 2,800 items/s |

- **Main conclusion:** The volume is moderate. Correctness is the hard part, so most of the hour should go to retries and unknown outcomes.
- **Processor limits:** Each processor contract has its own rate limit. Ask for it, because it can be lower than our peak.
- **Availability:** A 99.99% target allows 30 x 86,400 s x 0.0001 = about 259 s of outage in 30 days, or 4.3 minutes. Failover must therefore be automatic.

**API:** Every write call needs merchant authentication and an `Idempotency-Key` header.

| Call | Purpose | Main result |
|---|---|---|
| `POST /v1/payments` | It creates a payment and starts the authorization. | `201` with a final result, or `202` with `authorizing` |
| `POST /v1/payments/{id}/authorize` | It tries again after a decline, usually with another card. | same as above |
| `POST /v1/payments/{id}/capture` | It captures all or part of the authorized amount. | `202` with `capture_id` |
| `POST /v1/payments/{id}/void` | It releases an authorization that has no capture. | `202`, then `voided` |
| `POST /v1/payments/{id}/refunds` | It returns captured money. | `202` with `refund_id` |
| `GET /v1/payments/{id}` | It returns the state, the amounts, the version and the attempts. | the payment |
| `POST /v1/processor-events/{processor}` | It accepts signed processor events. | `200` after a durable write |

```json
{"merchant_order_id": "o_55", "amount": 10000, "currency": "USD",
 "card_token": "tok_9", "capture_method": "manual"}
```

- **Same key and same body:** The call returns the stored result. If the first call is still running, the answer is `202` with the same `payment_id`.
- **Same key and different body:** The call returns `422`, because the client has a bug and we must not guess.
- **Decline:** A decline is a stored result, so the same key returns the same decline. A new try needs a new key.
- **Unsupported mode:** The call returns `422` with `capture_method_not_supported` when no route for that card allows a later capture. No processor is called.
- **Client rule:** After a `5xx` or a dropped connection, the client retries with the same key, a growing delay and some random jitter.

**Data model:** One relational shard holds every row that a payment must change together.

| Table | Main fields | Rule that protects money |
|---|---|---|
| `idempotency` | merchant_id, scope, key, request_hash, payment_id, response | primary key (merchant_id, scope, key) |
| `payment` | payment_id, merchant_id, amount, currency, capture_method, status, version | every update checks the old status |
| `attempt` | attempt_id, payment_id, route, card_token, processor_ref, status, failure_code, sent_at | a partial unique index allows one live attempt per payment |
| `authorization` | authorization_id, attempt_id, authorized, captured, released, state, expires_at | CHECK (captured + released <= authorized) |
| `capture` | capture_id, authorization_id, amount, is_final, status, batch_id | a capture belongs to at most one open batch |
| `refund` | refund_id, payment_id, amount, status | a guarded update keeps total refunds at or below captured money |
| `ledger_line` | journal_id, line_no, account, side, amount, currency | unique (journal_id, line_no), and rows are append-only |
| `processor_inbox` | processor, event_id, payload_ref | unique (processor, event_id) |
| `payment_event` | payment_id, sequence, type, data | append-only history, which also feeds webhooks |

Two small configuration tables sit outside the shards, and every server caches them.

| Table | Main fields | Use |
|---|---|---|
| `bin_range` | first digits of the card number, issuer, networks, credit or debit, country | It tells us what kind of card we have. |
| `route_capability` | processor, network, funding type, separate_capture, multi_capture, status_query, deduplicates, authorization_lifetime, rate_limit | It tells us what a route can do. |

- **Attempt states:** The states are `sent`, `approved`, `declined`, `unknown` and `voided`. The live states are `sent`, `approved` and `unknown`. A payer check on the issuer's page adds one more live state, `awaiting_payer`, before `sent`.
- **Shard choice:** A new payment goes to logical shard `hash(merchant_id, key) mod 256`, and each physical shard holds 32 logical shards. The payment ID contains the logical shard, so later calls route directly. A retry always reaches the shard that holds its key. For later calls, `scope` contains the payment ID, for example `capture:{payment_id}`, because each shard can enforce uniqueness only for its own rows.
- **Large merchant:** This hash spreads one merchant over all shards, so a sale at one store does not overload one shard. Merchant reports then need a separate view, which the event stream builds.
- **Card data:** These tables hold the token, the brand and the last four digits. They never hold the card number or the security code.

**Architecture:** The authorization path is short, and all slow work starts from saved events.

```text
 Payer page ---- card data ----> Card vault (PCI zone) ---+
    | token                                               | card number
    v                                                     v
 Merchant --> API gateway --> Payment service ----> Router + adapters <--> Processor A --> networks
              auth, limits      |        ^           (PCI zone)       <--> Processor B --> networks
                                v        |                                     |
              +-------------------------------------------+                    |
              | Payment shards (quorum over 3 regions)    |<-- signed events --+
              | keys, payments, attempts, authorizations, |
              | captures, refunds, ledger, events, inbox  |
              +-------------------------------------------+
                 | change feed                 ^
                 v                             | guarded updates
            Event queue                        +-- Resolver -------> query or reverse
                 +--> Webhook workers          +-- Capture batcher -> files or capture calls
                 +--> Merchant view, audit     +-- Reconciler <------ daily processor reports
```

This is the payment state machine.

```text
 created --authorize--> authorizing --approved--> authorized --capture--> captured --report--> settled
    ^                     |   |  ^                  |     |
    +--- attempt voided --+   |  |                  |     +-- time limit --> expired
                              v  | new card         +-- void --> voided
                            declined

 One-step debit: authorizing --approved--> captured
```

One payment with manual capture takes these steps.

1. The payer's page sends the card to the vault and receives a token.
2. The payment service looks up the card range and picks a route. It then commits the key, the payment, the attempt in state `sent`, and an event.
3. The adapter calls the processor with `attempt_id` as the reference.
4. The processor approves. The second commit sets the attempt to `approved` and the payment to `authorized`. It also creates the `authorization` row and stores the response.
5. The merchant ships the order and calls capture. One commit saves the key and the `capture` row, and the gateway answers `202`.
6. The batcher sends the capture to the same processor. The daily report confirms it, and the payment becomes `settled`.

**Deep dives:**

1. **Several card types:** The core service knows only operations and results. Each adapter turns them into one processor's messages.

   ```python
   class CardAdapter(Protocol):
       def authorize(self, attempt) -> Result: ...   # APPROVED, DECLINED(code), NOT_SENT or UNKNOWN
       def capture(self, capture) -> Result: ...
       def reverse(self, attempt) -> Result: ...
       def refund(self, refund) -> Result: ...
       def query(self, reference) -> Result: ...
   ```

   | Card route | Typical behavior | Effect on our design |
   |---|---|---|
   | Credit card | The approval and the collection are two separate messages. | It uses the normal path, with an open authorization. |
   | Debit card on a two-message network | It works like credit, but the hold removes money from the payer's available balance. | We release unused money quickly. |
   | Debit card on a one-message network | The approval also collects the money. | The payment goes straight to `captured`. An undo is a reversal or a refund. |

   - These rules differ by contract and country, so they are data in `route_capability`. The code never checks a brand name.
   - Some debit cards work on two networks. The router can then choose the network that supports the requested capture mode, and compare cost and approval rate among the valid routes.
   - The `UNKNOWN` result is part of the interface. Every adapter must map its own timeout and error codes to one of the four results. An unmapped code becomes `UNKNOWN` and raises an alert.
   - A new card type needs new range rows, new capability rows and perhaps one adapter. A shared contract test suite runs against every adapter before release.

2. **Idempotent authorize:** The first commit decides who may call the processor.

   ```sql
   BEGIN;
   INSERT INTO idempotency (merchant_id, scope, key, request_hash, payment_id)
   VALUES (:m, 'create', :k, :hash, :pid)
   ON CONFLICT DO NOTHING;
   -- One inserted row: insert payment, attempt('sent') and event, then COMMIT and call the processor.
   -- Zero inserted rows: ROLLBACK, read the saved row, and never call the processor.
   COMMIT;
   ```

   - Two equal requests can arrive together. The second insert waits for the first transaction, and then it reports a conflict.
   - A retry never takes over a processor call. If the first server crashed, the resolver finishes the attempt, and the retry only reads the result.
   - A different key on the same payment meets the live-attempt index, so it cannot start a second authorization.
   - The processor call happens outside the transaction. An open transaction would hold locks for a second or more.
   - A cache can speed up repeated reads, but it never decides ownership, because a cache can lose a key.
   - Two different keys on two new payments for one order look like two real purchases. A merchant can turn on a unique rule for its order ID to block this. A unique index inside one payment shard cannot enforce the rule, because two keys can reach two shards. The service therefore first claims the order ID in a separate table that is sharded by merchant and order ID. The claim stores the key, so a retry of the same request still passes. The claim is released when the payment is voided or expires, so the merchant can then create a new payment for the order.

3. **Unknown outcome:** A timeout does not tell us whether the issuer approved.

   ```text
   sent --no answer in 8 s--> unknown --query--> approved | declined
                                 |
                                 +-- not found --> wait for the processor's time window
                                                   --> send reversal --> confirmed --> voided
   ```

   - The merchant receives `202` with `authorizing`. The resolver then queries by `attempt_id` with growing delays.
   - "Not found" is not proof, because the first message may still be on its way. The resolver waits, sends a reversal, and needs a confirmation before it sets `voided`.
   - The payment then returns to `created`, and the merchant can authorize again with a new key.
   - If a voided attempt is approved later, the service sends another reversal and raises an alert.
   - A route without a status query skips the query. It relies on the reversal and on the daily report.

4. **Retry rules by layer:** Each layer has one owner and one limit, so retries do not multiply.

   | Layer | When to retry | Limit |
   |---|---|---|
   | Merchant to gateway | After a dropped connection or `5xx`, with the same key | Growing delay with jitter |
   | Gateway to the same processor | After `NOT_SENT`, or after a timeout if the route documents deduplication | 1 extra try inside the time limit |
   | Gateway to a second processor | After `NOT_SENT`, or after a definite refusal such as "processor unavailable" | 1 new attempt, and never after `UNKNOWN` |
   | New try after a decline | Only for a temporary reason, such as low funds | The network's own limit on repeated tries |
   | Capture, void and refund | Until there is a definite answer, with the same record ID | Alert before the authorization expires |
   | Webhook | After any response that is not `2xx` | 3 days, then manual redelivery |

   `NOT_SENT` means that the connection failed before any byte of the request left our host. Before a second processor is tried, the first attempt is closed as `voided` or `declined`, because the index allows only one live attempt. A hard decline, such as a stolen card, is never tried again with the same card.

5. **Capture:** One guarded update reserves the amount, so parallel requests cannot collect too much.

   ```sql
   UPDATE "authorization"
   SET captured = captured + :amt,
       released = CASE WHEN :is_final THEN authorized - captured - :amt ELSE released END,
       state    = CASE WHEN :is_final THEN 'closed' ELSE state END
   WHERE authorization_id = :a AND state = 'open' AND expires_at > now()
     AND captured + released + :amt <= authorized;
   ```

   - The same transaction inserts the capture's idempotency key, the `capture` row and an event. Zero changed rows means that the request is rejected with the reason.
   - A void uses the same row with `WHERE state = 'open' AND captured = 0`. The database lets one of the two win, so a capture and a void cannot both succeed.
   - A capture must go to the processor that approved the authorization. The second processor does not know that approval.
   - Some routes take a capture call, and others take a file. A file is sealed with an item count, a total and a hash, and it never changes after that.
   - A capture that times out becomes `unknown`. The worker queries by `capture_id`, and it resends only if the route deduplicates or the processor confirms that it has no such capture.
   - A definite rejection returns the amount to the authorization if it is still valid. The same transaction posts a reversing journal, because the ledger recorded the capture when it was sent. The merchant receives an event. The unused remainder is released at the processor only after the capture is accepted.
   - Each authorization has an expiry time from its route. The gateway warns the merchant before that time. After it, the merchant creates a new payment with a new authorization, and that one can be declined.

6. **Crash in the middle of an authorization:** The saved state always shows the next safe step.

   | Crash point | What is saved | Recovery |
   |---|---|---|
   | Before the first commit | Nothing is saved. | The client retries and starts normally. |
   | After the first commit, before the call | The attempt is `sent`. | A sweeper marks it `unknown` after 30 s, and the resolver runs. |
   | After the approval, before the second commit | The attempt is `sent`. | The query or the processor's event finds the approval. |
   | After the second commit, before the reply | The result is saved. | A retry returns the stored response. |

   The second and third rows look the same in our database. This is why the resolver always asks the processor before it acts.

7. **Guarded updates:** The direct answer, the processor's event and the resolver can race. All three use the same conditional update.

   ```sql
   UPDATE attempt SET status = 'approved', processor_ref = :ref
   WHERE attempt_id = :a AND status IN ('sent', 'unknown');
   ```

   One changed row lets the transaction update the payment and create the authorization. Zero changed rows means that someone else finished first, so nothing else is written. The `processor_inbox` table also removes repeated events.

8. **Ledger:** The ledger uses double entry, so each journal has equal debits and credits. The example authorizes 10,000 cents and captures 8,000, with an illustrative fee of 260 and network cost of 150.

   | Moment | Debit | Credit |
   |---|---|---|
   | Authorization | No journal, because no money has moved. | The `authorization` row records the promise. |
   | Capture is sent | network_receivable 8,000 | merchant_pending 7,740 and fee_revenue 260 |
   | Report confirms it | bank_cash 7,850 and network_cost 150 | network_receivable 8,000 |
   | Money moves to the merchant account | merchant_pending 7,740 | transfer_clearing 7,740 |
   | Merchant's shard receives it | transfer_clearing 7,740 | merchant_available 7,740 |
   | Payout | merchant_available 7,740 | bank_cash 7,740 |

   - The remaining cash is 7,850 - 7,740 = 110, which equals the fee of 260 minus the cost of 150.
   - The first three journals have 3 + 3 + 2 = 8 lines, and each one commits with its status change on the payment shard.
   - A fixed journal ID, such as `capture:{capture_id}`, makes a repeated posting harmless.
   - A one-step debit payment posts the first journal at approval.

9. **Reconciliation:** A daily job compares each processor report with our captures, refunds and ledger. It matches items by our reference first, and then it checks counts and totals. A processor item that we do not have is the most serious case, because the payer may have paid for nothing.

10. **Card data:** The payer's page sends the card directly to the vault. Merchants and the payment service handle only tokens. The vault encrypts card numbers with managed keys, and it never keeps the security code after authorization. Only the vault and the adapters are in the restricted network, which keeps the audit scope small.

**Trade-offs:**

| Decision | Choice | Alternative and its cost |
|---|---|---|
| Card differences | Adapters and a capability table | Branches in the core service are quick for two cards, but every new card then risks the old ones. |
| Unknown outcome | The payment stays `authorizing`. | A quick failure answer feels faster, but the payer may be charged for a failed order. |
| Multi-step work | Local transactions with defined undo steps | Two-phase commit does not work, because processors do not join our transactions. |
| Database | A relational store with 8 shards | One large server is simpler and may handle this rate, but it leaves little room for growth. A store without transactions cannot protect the invariants easily. |
| Replication | 3 replicas in 3 nearby regions, and each commit needs 2 | Asynchronous copies are faster, but a failover can lose a key and allow a second charge. Quorum adds roughly 10 to 30 ms per commit. |
| Processors | At least two | One is simpler, but its outage stops every payment. |
| Capture answer | `202`, with the result by event | Waiting for the processor is simpler for merchants, but it ties up the call and fails when the processor is slow. |
| Events | The change feed reads saved event rows. | Writing to the database and the queue separately can lose an event. |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| One processor stops answering | A circuit breaker opens for that route. New attempts use another valid route, and unknown attempts stay with the first processor. |
| A 60 s processor outage at peak | Suppose that it carries half the traffic, or 1,250/s. Without a breaker, 75,000 attempts become unknown. At 500 queries per second, they need 150 s. If the breaker opens at 10 s, there are 12,500 attempts, and they need 25 s. |
| A card type has only one route | New payments for that card fail quickly with a clear code. Other cards continue. |
| A shard leader fails | A replica takes over. Writes to that shard fail for a few seconds, and clients retry with the same key. |
| The event queue is down | Payments continue, because events are saved in the shards. Webhooks arrive late. |
| The vault is down | New authorizations stop. Captures, voids and refunds continue when they use only the processor's reference. |
| A capability row is wrong | Contract tests and a small first rollout catch it. Configuration changes are versioned and can be rolled back. |

- **Money alerts:** Page someone for a single payment with two approved attempts, a journal that does not balance, or an approval on a voided attempt.
- **Route health:** Track the approval rate, timeout rate and latency per processor, network, card type and issuer. A total rate can hide a failure of one card type.
- **Unfinished work:** Track the count and age of unknown attempts, captures that are not accepted, and authorizations close to expiry. Age shows a stuck item better than count does.
- **Service health:** Track latency without processor time, commit latency per shard, and webhook delay.
- **Reconciliation:** Track mismatches by type and amount, and give each case an owner.
- **Tests:** Stop a server at each row of the crash table. Use a fake processor that delays, drops, repeats and reorders its answers.

**Follow-ups:** The source reports none, so these answer the likely questions in `question.md`.

1. **How do you add a card type?** Add its number ranges and capabilities, and write an adapter if the processor is new. The contract tests must pass first. Then send a small share of traffic to the new route and compare approval rates.
2. **When can we use a second processor?** We can use it when the first one never received the request or refused it definitely. After a timeout, we first need a confirmed reversal, because both processors could approve.
3. **What if a capture and a void race?** Both update the same authorization row with a condition. The first commit wins, and the other request gets `409` with the current state.
4. **What if the capture is too late?** The guarded update rejects it as expired. The merchant creates a new payment with the saved token, if the payer allowed that use. The old payment stays `expired`, so its history remains clear.
5. **How do refunds and disputes work?** A refund has its own record and key, and it follows the same unknown path. A guarded update keeps the refunds at or below the captured money. A dispute arrives later as a processor event. It posts a journal that moves money to a reserve, and the saved events supply the evidence.
6. **What changes at 100 times the traffic?** The peak becomes 250,000 payments per second and 750,000 commits per second. At 2,000 commits per shard, that needs 375 shards, so use 512. The number of logical shards must grow too, so I would start with 4,096 if this growth is likely. Processor rate limits probably bind first, so we need more contracts and a limit on accepted requests.
7. **Is this exactly once?** Messages can arrive more than once. Unique keys and guarded updates give them one effect in our system. Outside it, we depend on a query, a reversal or deduplication, and reconciliation finds what remains.

**What a strong answer shows at each level:** The report has no level tag. This map is general coaching judgment.

| Level | Evidence in the answer |
|---|---|
| Entry level | The candidate separates authorization from capture and draws the states. The candidate uses a unique key in the database and says that a timeout is not a failure. |
| Mid level | The candidate separates payments from attempts and uses adapters for card types. The candidate handles the crash points, repeated events and partial capture with small hints. |
| Senior | The candidate states the invariants first and leads the failure discussion. The candidate explains the reversal after "not found", the capture and void race, and safe use of a second processor. |
| Staff | The candidate asks whether sharding is needed at this rate and finds the processor limits. The candidate also covers key durability across regions, audit scope, rollout, reconciliation ownership and cost. |

**Common mistakes:** These errors lose the most credit.

- The candidate retries a timed-out authorization at another processor.
- The candidate keeps idempotency keys only in a cache, or deletes them after a day.
- The candidate calls the processor inside an open database transaction.
- The candidate assumes that every card supports a separate capture.
- The candidate starts with sharding before the states are clear.
