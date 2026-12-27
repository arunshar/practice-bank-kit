# u076 answer: Uber payout system

**Short version:** Finished trips become entries in an append-only ledger. A settlement job claims the open entries of one recipient, creates one payout, and reserves the money, all in one database transaction. A worker then calls the provider with a fixed key. A timeout means "unknown", so the system asks the provider for the truth and never creates a second transfer. A daily job compares the ledger, the provider report and the bank statement.

**Order of topics:** Start with the invariants and the payout states. Then draw the transaction that creates a payout, because it carries most of the correctness. Leave sharding until the end, since the load here is moderate.

## **Clarify:**

Ask these questions first, and state the default when the interviewer has no preference.

| Question | Default used here | Why it matters |
|---|---|---|
| Who gets paid? | Drivers, couriers and merchants, as one recipient type | Merchants can have very large payouts. |
| How often? | Weekly, plus instant payouts on request | Both paths compete for the same balance. |
| When is a trip eligible? | It is completed, its fare is final, and its hold time has passed | It decides what the job may select. |
| Does charging the rider belong to us? | No | It keeps the scope to money going out. |
| Does the provider remove duplicates by key? | Yes, for a limited time | It decides how a timeout is resolved. |
| Can the provider look up a transfer by our reference? | Yes | Without it, we must wait for a report. |
| Do we convert currency? | Rarely, and only once per payout | It adds a rate record and a rounding rule. |

Write these invariants on the board, because every later choice serves one of them.

1. One change to one trip affects the ledger at most once.
2. Each open entry belongs to at most one live payout.
3. Each payout has at most one transfer whose result is not a definite failure.
4. Every journal balances, and no ledger line is ever edited.
5. An unknown result stays unknown until there is evidence.

## **Scale:**

All inputs are practice values from the question page, and the byte sizes are my estimates.

| Quantity | Arithmetic | Result |
|---|---|---|
| Finished trips and orders | 40M / 86,400 s | about 463 per second |
| Peak | 463 x 5 | about 2,300 per second |
| Ledger lines | 40M x 6 lines | 240M per day |
| Ledger storage | 240M x 200 B | 48 GB per day |
| Seven years, one copy | 48 GB x 365 x 7 | about 123 TB |
| Scheduled run | 5M / 14,400 s | about 347 payouts per second |
| Shortest possible run | 5M / 500 per second | 10,000 s, or about 2.8 hours |
| Calls in flight | 500 per second x 1 s per call | about 500 |
| Instant payouts at peak | 1M / 86,400 s x 10 | about 116 per second |
| Entries per weekly payout | 40M x 3 recipient lines x 7 days / 5M | at most 168 on average |
| Claimed entries during the run | 347 x 168 | about 58,000 rows per second |

- **Main lesson:** The request rate is small. The hard part is correctness, so a relational database with real transactions is the right base.
- **Shards:** I would use 32 shards. The run then claims about 58,000 / 32 = 1,800 rows per second on each one.
- **Hot data:** The last 90 days take 48 GB x 90 = 4.3 TB, or about 135 GB per shard. Older lines move to a write-once archive.
- **Real limit:** The provider sets the speed of the run. A one-hour provider outage stretches the shortest run to 13,600 s, or about 3.8 hours, which barely fits in the window.

## **API:**

| Call | Caller | Purpose |
|---|---|---|
| Event `earning.finalized` | trip and order services | It carries the full current earnings of one recipient for one trip, with a revision number. |
| `POST /v1/adjustments` | support tools | It adds a correction, with a reason and an idempotency key. |
| `GET /v1/recipients/{id}/balance` | driver and merchant apps | It returns pending, available and reserved amounts per currency. |
| `POST /v1/recipients/{id}/instant-payouts` | driver app | It requests a payout now, with an idempotency key. |
| `GET /v1/payouts/{id}` | apps and support | It returns the status, the entries and the history. |
| `POST /v1/provider-events` | payment provider | It accepts signed status callbacks. |
| `POST /v1/payout-holds` | risk and operations | It stops payouts for a recipient, a market or a provider. |

```json
{"event_id": "ev_91", "source_type": "trip", "source_id": "t_7", "recipient_id": "d_3",
 "revision": 1, "currency": "USD", "rule_version": "us-ca-2026-07",
 "components": {"fare": 2000, "service_fee": -500, "tip": 300},
 "completed_at": "2026-07-06T18:04:00Z"}
```

- **Instant payout:** The first call returns `202` with a `payout_id`. A repeated call with the same key returns the same payout. The same key with a different body returns `422`.
- **Status wording:** The app shows "processing" while a result is unknown. It never shows "failed" before there is proof.

## **Data model:**

A shard is chosen by `recipient_id`, so one local transaction can touch everything that one recipient owns.

| Table | Main fields | Rule that protects money |
|---|---|---|
| `earning_statement` | source_type, source_id, recipient_id, revision, components, rule_version | The first three fields are the primary key, and an older revision is ignored. |
| `ledger_entry` | journal_id, line_no, account, recipient_id, side, amount, currency, reason, eligible_at | The pair (journal_id, line_no) is unique, and rows are append-only. |
| `open_item` | entry_id, recipient_id, currency, signed amount, eligible_at, claimed_by | One row exists per unpaid entry, and `claimed_by` names at most one payout. |
| `payout_account` | recipient_id, currency, destination_token, hold flag | Payout creation locks this row. |
| `payout` | payout_id, recipient_id, currency, amount, period, version, idempotency_key, status, destination_token | The key is unique. A partial unique index allows one row per recipient, currency and period that is not `failed` or `canceled`. |
| `payout_item` | payout_id, entry_id, amount | It is the permanent record of what a payout covered. |
| `provider_transfer` | payout_id, provider, provider_transfer_id, request, raw response, status, sent_at | `payout_id` is unique. |
| `outbox` and `inbox` | event or message ID, payload | The ID is unique, so a repeated message has no second effect. |
| `audit_event` | actor, action, old state, new state, time, reason | Rows are append-only. |

- **Balance:** `AccountBalance` is a derived view with three numbers. Pending is the sum of open items that are not eligible yet. Available is the sum of eligible, unclaimed items. Reserved is the sum of live payouts. The view can be a second late, and it never decides a payout.
- **Why `open_item` exists:** Ledger lines must not change, so the claim mark needs another home. This small table also makes unpaid entries fast to find. The system deletes its rows when a payout is paid, and `payout_item` keeps the history.
- **Frozen fields:** The amount and the destination are copied into the payout. A retry must send exactly the same request, even if the driver changes the bank account in between.
- **Sensitive data:** The destination is a token from the provider or a vault. The payout tables never hold a bank account number.

This is how the first example looks in the ledger. The rider's money sits in `marketplace_clearing` after the charging system collects it.

| Moment | Debit | Credit |
|---|---|---|
| Trip is final | marketplace_clearing 2,300 | recipient_payable 1,800 and service_fee_revenue 500 |
| Weekly incentive | incentive_expense 400 | recipient_payable 400 |
| Tax withheld | recipient_payable 90 | tax_payable 90 |
| Fare correction | recipient_payable 200 | marketplace_clearing 200 |
| Payout is created | recipient_payable 1,910 | recipient_reserved 1,910 |
| Provider confirms | recipient_reserved 1,910 | provider_cash 1,910 |

The check works out. The clearing account supplied 2,300 - 200 = 2,100 cents. Uber kept 500 in fees, spent 400 on the incentive and owes 90 in tax. The driver received 1,910, and 500 - 400 + 90 + 1,910 = 2,100.

## **Architecture:**

```text
 Trip service --+
 Order service -+--> Event log --> Earnings service --> +---------------------------+
 Support tools -+    (durable)     rules, revisions     | Payout shards             |
                                                        | by recipient              |
 Scheduler ---- weekly tasks ----> Settlement workers ->| ledger, open items,       |
 Driver app --- instant request -> Payout API --------->| payouts, transfers,       |
                                                        | outbox, inbox, audit      |
                                                        +---------------------------+
                                                             |              ^
                                                     PayoutRequested        | guarded updates
                                                             v              |
                                                        Payment workers ----+
                                                             |              |
                                                  same key   v              |
                                                        Provider adapter    |
                                                             |              |
                                                             v              |
                                                        Payment provider    |
                                                         |  callbacks ------+
                                                         |                  |
                                                         +- daily report -> Reconciliation
                                    Bank statement -----------------------> and resolver
```

These are the payout states.

```text
 requested --> submitted --> paid --> returned
     |            |  ^
     |            v  |
     |          unknown --> paid or failed
     |
     +--> canceled          submitted --> failed
```

One successful payout takes these steps.

1. The trip service publishes the final earnings of a trip.
2. The earnings service posts a balanced journal and one open item for each recipient line.
3. The scheduler creates one task per recipient, currency and period.
4. A settlement worker claims the eligible items and creates the payout, the reservation and the outbox row in one transaction.
5. A payment worker commits the state `submitted`, and then it calls the provider with the payout's key.
6. The provider confirms. A second transaction stores the provider ID, posts the final journal, deletes the open items and sets `paid`.
7. The next day, reconciliation matches the payout with the provider report and the bank statement.

## **Deep dives:**

### 1. Turning trips into exact entries

An event ID removes repeated deliveries of one message. It does not catch two different messages about the same trip, so the design also uses a revision number.

- Each event carries the full current earnings for one trip and recipient. It does not carry a change.
- The service locks the `earning_statement` row and compares revisions. It ignores an old or equal revision.
- For a newer revision, it posts the difference between the new amounts and the posted amounts. A fare that moves from 1,800 to 1,650 posts a line of -150.
- A canceled trip has zero earnings, or it has a cancellation fee. The same difference rule covers both cases.
- If revision 3 arrives before revision 2, the result is still right, because revision 3 is complete.
- The statement update, the journal and the open items commit together.

Money rules also live here. Each statement stores the `rule_version` that produced it, so an auditor can run the same rule again. Percentages use exact decimal math, and each rule names one rounding method. When an amount is split, the leftover cent goes to a party that the rule names.

### 2. Creating a payout once

This transaction is the heart of the design.

```sql
BEGIN;
SELECT destination_token FROM payout_account
 WHERE recipient_id = :r AND currency = :c AND NOT on_hold FOR UPDATE;
-- No row: ROLLBACK, because the account is frozen.
-- Under this lock, set :dest from the row and :v from the failed or canceled payouts.

INSERT INTO payout (payout_id, recipient_id, currency, period, version,
                    idempotency_key, status, amount, destination_token)
VALUES (:pid, :r, :c, :period, :v, :key, 'requested', 0, :dest)
ON CONFLICT DO NOTHING;
-- Zero rows: another worker made this payout, so ROLLBACK.

UPDATE open_item SET claimed_by = :pid
 WHERE recipient_id = :r AND currency = :c
   AND claimed_by IS NULL AND eligible_at <= :cutoff
RETURNING entry_id, amount;
-- Sum the amounts. If the sum is below the minimum, ROLLBACK, and the items stay open.

-- Insert payout_item rows, set payout.amount, post the reservation journal,
-- and insert the PayoutRequested outbox row.
COMMIT;
```

- **Key:** The key is built from (recipient, currency, period, version). A crashed and restarted worker builds the same key and meets the unique constraint.
- **Version:** The version is one more than the number of failed or canceled payouts for that period. The partial index blocks a new version while an older one is alive or paid. A careless version bump would otherwise be an easy way to pay twice.
- **Negative items:** A correction to an item that is already eligible is eligible at once. A hold time on the correction would pay the driver too much first.
- **Account lock:** Two different payouts, such as weekly and instant, can run together. Without the lock, one could claim the positive items while the other claims the negative ones. The driver would then be paid too much. The lock makes one payout see the whole set.
- **New entries:** Posting a trip does not take this lock. An entry that commits during settlement simply waits for the next payout.
- **Outbox:** The event row commits with the payout. A publisher sends it later and may send it twice, and the worker's inbox handles the repeat.

### 3. Calling the provider

The worker records its intent before the call. It runs `UPDATE payout SET status = 'submitted' WHERE payout_id = :p AND status = 'requested'` and inserts the `provider_transfer` row. Only the worker that changed one row may call. The call happens outside any database transaction, because a slow call would hold locks.

| Provider answer | Meaning | Action |
|---|---|---|
| Accepted, still processing | The transfer exists. | Keep `submitted` and wait for a callback or a query. |
| Success | The money was sent. | Store the provider ID and set `paid`. |
| Definite rejection, such as a closed account | No money moved. | Set `failed`, reverse the reservation and release the items. |
| Rate limit with a clear "not processed" | No money moved. | Keep `submitted`, store the answer and a retry time, and send again later with the same key. |
| Timeout, dropped connection or server error | We do not know. | Set `unknown` and start the resolver. |

### 4. Resolving an unknown result

1. The resolver queries the provider by our key, with growing delays.
2. If the provider finds the transfer, its status decides the next state.
3. If the provider does not find it, the resolver sends the same request again with the same key. This is safe only while the provider still remembers keys. We store that limit per provider and stop well before it.
4. After that limit, the resolver only queries and reads reports. A person decides the remaining cases with evidence.

The system never does three things while a result is unknown. It does not make a new key, it does not release the items, and it does not switch to another provider.

**A provider without idempotency keys:** "Not found" is weak evidence, because the first request may still be on its way. The system waits for the provider's final report for that day. If the report does not contain our reference, the payout is marked `failed`, and a new version is allowed. This is slower, and it is the right price for safety. If the provider offers no reference at all, a timeout goes to a person.

### 5. Crash recovery

| Crash point | What is saved | Recovery |
|---|---|---|
| During payout creation | Nothing is saved. | The task runs again. |
| After creation, before the event is sent | The payout and the outbox row are saved. | The publisher sends the row. |
| After `submitted`, before the call | The state is `submitted`. | A sweeper finds payouts in `submitted` with no saved provider answer after 60 s. It marks them `unknown`, and the resolver queries and sends again with the same key. |
| After the provider paid, before our commit | The state is `submitted`. | The query or the callback finds the success. |
| After `paid` is committed | Everything is saved. | A repeated callback changes zero rows. |

The third and fourth cases look the same in our database. This is why the resolver asks before it acts. Direct answers, callbacks and the resolver all use the same conditional update, so only the first one posts the final journal.

### 6. Refunds, debts and returned transfers

- **Refund before payout:** The negative item is in the same open set, so the payout is smaller.
- **Refund after payout:** The paid payout stays as it is. The negative item lowers the next one.
- **Negative total:** The items stay open, and the debt moves forward. A policy decides when to collect it another way or write it off, and a write-off is also a journal.
- **Returned transfer:** A bank can send the money back days after success. The payout becomes `returned`. A journal debits `provider_cash` and credits `recipient_payable`, and a new open item appears. The original items stay settled. The money goes out in a later payout, after the recipient fixes the destination.

### 7. Currency conversion

Convert once, on the payout total. Suppose a driver has 1,910 euro cents and is paid in dollars at an example rate of 1.0837. The product is 2,069.867, and half-even rounding gives 2,070 cents.

- The payout stores the rate as a decimal string, with its source, its time and the rounding rule.
- One journal moves 1,910 EUR from `recipient_reserved` to `fx_clearing`. Another journal moves 2,070 USD from `fx_clearing` to `provider_cash`. Each journal balances in its own currency.
- Any gain, loss or rounding difference collects in `fx_clearing`, and finance closes that account with its own entries.
- Converting every trip separately would round thousands of times, and the total would drift.

### 8. Reconciliation

The job compares three records each day: our payouts and ledger, the provider's settlement report, and the bank statement.

| Finding | Likely cause | Action |
|---|---|---|
| We say paid, and the provider has no record | A wrong status or a delayed report | Wait one report cycle, and then open a case. |
| The provider paid, and we say unknown | A lost answer | Set `paid` with the report as evidence. |
| The provider paid, and we say failed | A wrong failure code | Page someone, because a newer version may also be paid. |
| Two provider transfers share one payout | A provider fault or a broken key | Page someone, stop that provider, and recover the money. |
| The amounts differ | A fee or a conversion | Put the difference in a suspense account and assign an owner. |
| The bank total differs from the report | Timing or bank fees | Match by settlement batch. |

It also checks our own books. Debits must equal credits. The `recipient_payable` account must equal the sum of open items that no payout has reserved yet. The `recipient_reserved` account must equal the sum of live payouts.

### 9. Very large recipients

A merchant with a million orders cannot settle in one long transaction. The worker creates the payout in an extra state, `building`, and claims items in groups of about 5,000. Each group is a short transaction that takes the account lock. Under that lock, every payout creation first checks that the account has no other payout in `building`, so an instant request must wait. A final transaction checks the count and the sum, posts the reservation and moves the payout to `requested`. A crashed build resumes, because its claimed items carry its payout ID.

## **Trade-offs:**

| Decision | Choice | Alternative and its cost |
|---|---|---|
| Database | Sharded relational database | A key-value store scales further, but it makes the claim transaction hard. |
| Shard key | Recipient | Sharding by trip spreads writes evenly, but one payout would then span shards. |
| Work across systems | Local transactions, an outbox and a resolver | Two-phase commit is not possible, because the provider does not join it. |
| Unknown result | Wait for evidence | A fast second transfer pays some people sooner, and it pays some people twice. |
| Balance | Derived from entries | A stored counter is quick to read, but it can drift without a trace. |
| Corrections | New entries | Editing old rows is simpler, but it destroys the audit trail. |
| Schedule | Weekly batch plus instant requests | Paying every trip at once is faster for drivers, but it multiplies transfer fees and failures. |
| Consistency or availability | Stop payouts when the database is in doubt | A late payout can be fixed, and a double payout is hard to recover. |

Replication must be synchronous to at least one other zone. If a failover lost a committed `submitted` row, the new leader could send the money again. The fixed key protects against that only while the provider remembers it.

## **Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| The provider is down | A circuit breaker opens, and payouts wait in `requested`. Sent ones stay `unknown`. |
| 1% of a run times out | 5M x 1% = 50,000 unknown payouts. At 50 queries per second, they take 1,000 s, or about 17 minutes. |
| The event log is down | Trips wait in the sources' own outboxes. Entries arrive late, and no payout is wrong. |
| A shard fails over | Its workers pause and then continue from the saved states. |
| A bad pricing rule ships | The run compares totals with a forecast before it sends, and it stops when a market is far outside its normal range. |
| A driver account is stolen | A changed destination starts a waiting period, and instant payouts pause. |

- **Page at a single case:** These cases are a duplicate transfer, an unbalanced journal, an entry in two live payouts, or a reserved balance that does not match live payouts.
- **Age alerts:** Watch the oldest payout in `requested`, `submitted` and `unknown`. The age shows a stuck payout better than a count does.
- **Provider health:** Track latency, error rate, timeout rate, retry count and callback delay for each provider.
- **Business health:** Track payouts created per minute, the share of the run finished against the clock, the total outstanding balance, and the return rate.
- **Reconciliation:** Track the number, value and age of open mismatches.
- **Audit:** Every state change stores who did it, why, and the old and new states. A manual payout or adjustment above a limit needs two people.
- **Rollout:** Send a new version to one small market first. Run it in shadow mode, where it computes payouts and sends nothing, and compare the totals. Fault tests should stop a worker at each point in the crash table.

## **Follow-ups:**

1. **What happens on a timeout?** The payout becomes `unknown`, and the items stay claimed. The resolver queries by key and sends again only with the same key. It never creates a new transfer.
2. **What if the provider has no idempotency keys?** We wait for its final report and look for our reference. Only that report can allow a new version.
3. **What if two workers settle one driver?** The account lock puts them in order. The second insert meets the unique key, and the transaction rolls back.
4. **What about a refund after the payout?** A negative item joins the next payout. The old payout does not change.
5. **What if an adjustment arrives before the completion event?** Trip revisions carry full amounts, so order does not matter. A separate support adjustment has its own ID. It posts at once and waits as an open item, and a payout is created only when the net total is high enough.
6. **What if the bank returns the money?** The payout becomes `returned`, and a new open item restores the balance. A later payout sends it again.
7. **How do instant payouts fit?** The period value is `instant:{request_id}`, and the same transaction creates the payout. It takes the same account lock, so it cannot reuse items from the weekly run. It has its own provider budget of 150 calls per second, so the weekly run cannot slow it down.
8. **How do you convert currency?** The system converts the payout total once, stores the rate and the rounding rule, and posts one balanced journal per currency.
9. **What breaks for a huge merchant?** One long transaction would hold locks for too long. The `building` state claims items in groups.
10. **How do you prove one payout was right?** Start at the bank line and follow the provider ID to the payout. Its items lead to ledger lines, trip statements and rule versions. Running each rule again must give the same cents.
11. **How do you fix a pricing bug?** Publish new revisions with the corrected rule. The difference rule posts the corrections. Policy and legal teams decide whether to collect an overpayment or forgive it, and forgiveness is an expense entry.
12. **Is this exactly once?** Messages and calls happen at least once. Inside our database, unique keys give each one a single effect. Across the provider, the guarantee depends on its key support or on our wait for a report. Reconciliation is the check on both.
13. **What if the interviewer raises the load ten times?** Trips reach about 23,000 per second at peak, so add shards by recipient. The weekly run would need 100,000 s at the current provider limit. It would need more provider capacity, or payout days spread across the week.

## **What a strong answer shows at each level:**

These levels are my estimate. The report covers only a Senior loop.

- **Mid level (L4):** The candidate uses integer cents, a ledger, a payout table and a unique key. They know that a timeout is not a failure. They may need hints for refunds after a payout and for the outbox.
- **Senior level (L5):** The candidate states the invariants first and writes the claim transaction without help. They explain the unknown state, the crash points, the version rule and the three-way reconciliation. They show with arithmetic that the provider is the limit.
- **Staff level (L6):** The candidate questions the provider contract, including how long keys last and what "not found" means. They catch the split of positive and negative items between two payouts. They also cover rollout in shadow mode, staff controls, returned transfers and which team owns each mismatch.

**Common mistakes:** These errors cost the most.

- The candidate creates a new payout after a timeout.
- The candidate removes duplicates by event ID only, and two different events for one trip both post.
- The candidate calls the provider inside a database transaction.
- The candidate edits a paid payout when a refund arrives.
- The candidate stores money as floating-point numbers.
- The candidate trusts callbacks and has no reconciliation.

**Plan for a 45-minute round:** Use 5 minutes for questions and invariants, 4 for arithmetic, and 6 for tables. Use 8 for the diagram and the states, and 17 for payout creation, timeouts and reconciliation. Keep 5 for monitoring and your questions. For a 60-minute round, give the extra time to refunds, currency and large merchants.
