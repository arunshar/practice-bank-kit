# q031 answer: Scheduled transfer of virtual currency

**Core idea:** The schedule row and the sender's balance live on the same database shard. One local transaction therefore marks the transfer as executed and takes the currency, so a retry finds the row already changed and does nothing. The receiver's credit is a second local transaction that dedupes on the transfer ID. Together these two steps make the effect happen exactly once, although every message may arrive many times.

**Plan for 60 minutes:** Spend 6 minutes on scope, 4 on numbers, 8 on the API and tables, and 10 on the main flow. Spend 22 on the two deep dives that the report names. Use the last 10 for bursts, failures and questions.

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Do we reserve the currency at scheduling time? | No. We check at run time, and `RESERVE` is an option. |
| How late may a transfer be? | 99% finish within 60 seconds, and none run early. |
| What happens if the balance is too low? | The transfer fails once, and the sender gets a notice. |
| May the sender cancel or edit? | Yes, until the debit commits. |
| Does the wallet already exist? | The balance and ledger tables are ours to change. If another team owns them, see deep dive 7. |
| Which transfers are allowed? | A risk service decides. We ask it at scheduling and again before execution. |

I would then write down five invariants, because every later choice protects one of them.

1. An accepted schedule always reaches a final state that the user can see.
2. A transfer debits the sender at most once and credits the receiver at most once.
3. A transfer ends as completed or refunded after a debit. It is never both.
4. An available balance never goes below zero because of a transfer.
5. The ledger lines of every journal add up to zero.

**Scale:** All inputs are assumptions. I would confirm the per-primary limit with a load test.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average rate | 10M / 86,400 s | about 116 per s |
| Normal peak | about 10 x average | 1,160 per s |
| Transfers in one popular minute | 5% x 10M | 500,000 |
| Rate to finish them in 60 s | 500,000 / 60 s | about 8,333 per s |
| Row writes per execution | debit 5 + credit 5 + complete 2 | 12 |
| Row writes for the burst | 8,333 x 12 | 100,000 per s |
| Row writes for normal peak traffic | 1,160 x (2 create + 1 risk result + 12) | 17,400 per s |
| Database primaries | 117,400 / 5,000 per primary = 23.5, raised to a power of two | 32 |
| Time to drain the burst | 500,000 x 12 / (160,000 - 17,400) | about 42 s |
| Waiting transfers | 10M per day x 7 days | 70M rows |
| Storage for waiting rows | 70M x 500 B x 2 for indexes | 70 GB |
| Bytes per finished transfer | transfer 500 + 4 ledger lines x 150 + 4 events x 200 + inbound row 200 | 2,100 B |
| Growth | 10M x 2,100 B | 21 GB per day, or about 7.7 TB per year before replicas |

The average load is small, and one database could carry it. The popular minute sets the size of the system. It needs about 72 times the average rate, because 8,333 / 116 = 72. This tells me to spend the design time on the burst and on correctness.

**API:** The sender always comes from the login session. The request body never names the sender.

```
POST   /v1/scheduled-transfers         create. Header: Idempotency-Key
GET    /v1/scheduled-transfers/{id}    read the state and the reason for any failure
GET    /v1/scheduled-transfers?status=SCHEDULED&cursor=...
PATCH  /v1/scheduled-transfers/{id}    change time or amount. Header: If-Match: <version>
DELETE /v1/scheduled-transfers/{id}    cancel
```

```json
{"receiver_id": "u_88", "amount": 250,
 "execute_at": "2027-01-15T18:00:00Z", "display_tz": "America/Chicago",
 "funding_mode": "CHECK_AT_RUN"}
```

- **Success:** The call returns `201` with the transfer ID only after the row is committed to a quorum of replicas.
- **Repeated create:** The same key and body return the first transfer. The same key with a different body returns `409`.
- **Invalid input:** A time in the past, a zero amount or a transfer to oneself returns `422`.
- **Late cancel:** A cancel after the debit returns `409` with the current state. The user must never see "canceled" for currency that has moved.
- **Stale edit:** An old version in `If-Match` returns `412`.

**Data model:** I use a relational store with 1,024 logical shards on 32 primaries. The shard is `hash(account_id) mod 1024`. A schedule is stored on the sender's shard, and the transfer ID contains that shard number for direct routing.

| Table | Shard | Main fields | Rule that protects currency |
|---|---|---|---|
| `scheduled_transfer` | sender | transfer_id, sender_id, receiver_id, amount, execute_at, expires_at, status, funding_mode, version, risk_decision, risk_checked_at, idempotency_key, request_hash, failure_reason, display_tz, updated_at | primary key (transfer_id), unique (sender_id, idempotency_key), CHECK (amount > 0) |
| `account_balance` | account | account_id, available, reserved, status | CHECK (available >= 0 AND reserved >= 0) |
| `ledger_line` | the shard that posts it | journal_id, line_no, ledger_account, signed_amount, created_at | primary key (journal_id, line_no), append-only |
| `inbound_transfer` | receiver | transfer_id, receiver_id, amount, outcome | primary key (transfer_id), outcome is `CREDITED` or `REJECTED` and never changes |
| `transfer_event` | the shard that writes it | event_id, transfer_id, type, body, published_at | append-only, and it also serves as the outbox |

- **Due index:** `(logical_shard, execute_at) WHERE status = 'SCHEDULED'`. It holds only waiting rows, so it stays small as history grows.
- **Held index:** `(logical_shard, expires_at) WHERE status = 'HELD'`. The due index skips held rows, so a sweeper uses this index to expire a review that nobody finished. Without it, a held transfer could wait forever and break invariant 1.
- **Recovery index:** `(logical_shard, updated_at) WHERE status = 'DEBITED'`. It finds transfers that stopped halfway.
- **Journal ID:** It is `transfer_id` plus the kind: `HOLD`, `RELEASE`, `DEBIT`, `CREDIT` or `REFUND`. A second posting of the same kind breaks the primary key.
- **Transit account:** The debit moves currency from the sender to a ledger account named `in_transit`. The credit moves it from `in_transit` to the receiver. I store only its ledger lines and no balance row, so it never becomes a hot row.

These are the states of a transfer.

```text
                      +--> CANCELED   (sender cancels first)
                      +--> FAILED     (low balance, risk denied, sender locked)
                      +--> EXPIRED    (more than 24 h late)
                      |
 create --> SCHEDULED +--> DEBITED --+--> COMPLETED  (receiver shard says CREDITED)
               ^  |                  +--> REFUNDED   (receiver shard says REJECTED)
               |  v
               HELD  (risk review, then released, failed, expired or canceled)
```

**Architecture:**

```text
 Client --> API gateway --> Transfer API ----create, edit, cancel----+
            auth, limits         |                                   |
                                 +--> Risk service                   v
                                          ^          +---------------------------+
                          check 10 min    |          | SENDER SHARD              |
                          before due      |          | scheduled_transfer        |
                                          |          | account_balance           |
                                    Executors <----->| ledger_line, outbox       |
                                (own shards by lease)+---------------------------+
                                  scan due rows,        | relay: "credit T"   ^
                                  run debit txn         v                     |
                                                  Durable queue               | "credited" or
                                                        |                     | "rejected"
                                                        v                     |
                                                  Credit workers       Durable queue
                                                        |                     ^
                                                        v                     | relay
                                                     +---------------------------+
                                                     | RECEIVER SHARD            |
                                                     | inbound_transfer          |
                                                     | account_balance           |
                                                     | ledger_line, outbox       |
                                                     +---------------------------+

 Outbox events --> notifications, history view, audit archive, reconciliation
```

1. The API checks the request and the risk decision, and then it commits the row as `SCHEDULED`.
2. About 10 minutes before the due time, an executor asks the risk service again and stores the answer. This early step spreads 500,000 checks over 600 seconds, or about 833 per second.
3. When the time arrives, the executor runs the debit transaction on the sender's shard.
4. A relay reads the outbox and sends "credit transfer T" to the queue.
5. A credit worker runs the credit transaction on the receiver's shard, and its outbox sends the outcome back.
6. The sender's shard marks the transfer `COMPLETED`, or it posts a refund.

The database itself acts as the queue for due work. At 8,333 per second over 32 primaries, each one hands out about 260 rows per second, so a separate ready queue would add a failure point and little benefit.

**Deep dives:**

**1. A schedule that survives failures:** No timer in memory is ever the source of truth. The committed row is the timer, and executors only look for rows whose time has come.

- Each executor holds a 15-second lease on some logical shards and scans the due index every second. If it dies, another executor takes the shard after the lease ends and finds the same rows.
- Two executors may own one shard for a few seconds. This is safe, because the lease only avoids duplicate scans. The debit transaction protects the currency.
- A commit needs a quorum of replicas in at least two zones, so an acknowledged schedule survives the loss of a primary.
- The executor compares `execute_at` with the database clock. A worker with a fast clock therefore cannot run a transfer early.
- A database scan delays each transfer by about one second. That is small next to the 60-second target.

I do not put the transfer in a delay queue at creation. Many queues limit the delay, and a message is hard to edit or cancel a month later.

**2. Exactly-once debit:** The state change and the currency movement share one transaction.

```sql
BEGIN;
SELECT * FROM scheduled_transfer
 WHERE transfer_id = :t FOR UPDATE;
-- Stop with ROLLBACK unless status = 'SCHEDULED' and execute_at <= now().
-- If expires_at <= now(), set status = 'EXPIRED', insert an event, COMMIT.
-- If the risk service denied it, set status = 'FAILED' with a reason,
-- insert an event, COMMIT.
-- Stop with ROLLBACK if there is no fresh approval. A later scan tries again.

SELECT available, status FROM account_balance
 WHERE account_id = :sender FOR UPDATE;
-- If the balance is too low or the account is locked:
--   set status = 'FAILED' with a reason, insert an event, COMMIT.

UPDATE account_balance SET available = available - :amount
 WHERE account_id = :sender;
INSERT INTO ledger_line VALUES
  (:t || ':DEBIT', 1, 'user:' || :sender, -:amount, now()),
  (:t || ':DEBIT', 2, 'in_transit',        :amount, now());
UPDATE scheduled_transfer
   SET status = 'DEBITED', version = version + 1, updated_at = now()
 WHERE transfer_id = :t;
INSERT INTO transfer_event (...) VALUES (...);   -- "credit T", the outbox message
COMMIT;
```

- **Two workers, one transfer:** The second worker waits for the row lock. It then reads `DEBITED` and stops.
- **Crash before commit:** The database rolls back, and the row is still `SCHEDULED`. The next scan runs it.
- **Unknown commit result:** The worker may lose its connection during the commit. It simply tries the same transfer again, and the status shows whether the first try worked.
- **Lock order:** Every transaction that needs both rows locks the transfer row first and the sender's balance second. The credit transaction in deep dive 3 never touches a `scheduled_transfer` row, so the two kinds cannot deadlock with each other.

A generic job scheduler needs leases and fencing tokens around each run, because its work happens in some other system. Here the work is in the same database as the schedule, so the row lock is enough.

**3. Exactly-once credit:** The receiver is usually on another shard, so one local transaction cannot cover both accounts.

```sql
BEGIN;
SELECT available, status FROM account_balance
 WHERE account_id = :receiver FOR UPDATE;     -- the status decides :outcome

INSERT INTO inbound_transfer (transfer_id, receiver_id, amount, outcome)
VALUES (:t, :receiver, :amount, :outcome)
ON CONFLICT (transfer_id) DO NOTHING;
-- Zero rows inserted: read the stored outcome, send it again, and stop.
-- Outcome CREDITED: raise the balance and insert the two CREDIT ledger lines.
-- Outcome REJECTED: change no balance.
INSERT INTO transfer_event (...) VALUES (...);   -- the outcome message
COMMIT;
```

The worker holds the receiver's balance lock while it chooses the outcome, so the account cannot close in between. The outcome is final once it commits.

- A lost message is harmless. A sweeper finds rows that stay `DEBITED` for more than 2 minutes and sends the same message again.
- A repeated message is harmless, because `inbound_transfer` already holds the transfer ID.
- A timeout never causes a refund. The sender's shard refunds only after it receives a stored `REJECTED`. Otherwise a slow credit and an early refund could create currency.
- The refund uses the same guard. It moves the status from `DEBITED` to `REFUNDED` and posts the `REFUND` journal in one transaction.

The user sees `DEBITED` as "in progress". It normally lasts well under a second, and the screen never claims that the receiver has the currency before `COMPLETED`.

**4. Crash points:** I would walk through this table on the whiteboard, because it proves the two claims.

| Crash happens | Saved state | Recovery |
|---|---|---|
| Before the create commit | Nothing | The client retries with the same key. |
| After the create commit, before the reply | `SCHEDULED` | The retry returns the same transfer. |
| During the debit transaction | `SCHEDULED` | The next scan runs it. |
| After the debit, before the message is sent | `DEBITED` with an unsent event | The relay resumes from the outbox. |
| After the credit, before the outcome is sent | `CREDITED` on the receiver shard | The relay resumes there. |
| After the outcome arrives, before the final update | `DEBITED` | The queue delivers the outcome again. |

**5. Reserve or check at run time:** This is the main product choice.

| | Check at run time (default) | Reserve at scheduling |
|---|---|---|
| Sender's experience | The currency stays usable until the due time. | The currency is locked, perhaps for months. |
| Failure at the due time | A low balance is possible. | A low balance is not possible. |
| Extra work | A reminder one day before helps the sender. | Creation posts a `HOLD` journal. Every exit without a debit (cancel, failure or expiry) must post a `RELEASE` journal in the same transaction as the state change. |
| Best fit | A gift planned far ahead | A promise that the receiver depends on |

The debit transaction handles both modes. In `RESERVE` mode it lowers `reserved` and does not check `available`. The amount of a reserved transfer cannot be edited, because each transfer has only one `HOLD` journal ID. The sender cancels it and creates a new one. The receiver should not see "currency is coming" in the default mode, because that promise may fail.

**6. Cancel and edit races:** A cancel locks the same transfer row and changes `SCHEDULED` or `HELD` to `CANCELED`. The first transaction to get the lock wins, and the loser sees the new state. An edit works the same way and also raises `version`. In the default mode, an edit of the amount clears the stored risk decision, so the new amount is checked again. A new receiver needs a new transfer. A schedule moved to a near time gets its risk check at once.

**7. When another team owns the wallet:** The balance is then behind a service call, and one local transaction is not possible. The executor first claims the row by setting it to `EXECUTING`, with a lease and a fencing token. It then calls `transfer(idempotency_key = transfer_id)`.

- The wallet must store that key in the same transaction as its ledger entry, and keep it for at least as long as we may retry.
- After a timeout, the executor calls again with the same key. It never creates a new key for the same transfer.
- A cancel is refused once the row is `EXECUTING`, because the outcome may be unknown.

This version gives cleaner ownership between teams. It depends on the wallet's dedupe, so I would write a contract test for it.

**8. The popular minute:** Users like round times such as midnight or a launch time.

- Hashing by account spreads the due rows over all shards. An index by time alone would send all of this work to one place.
- Executors run many small transactions at once. With 20 ms per transaction, 8,333 x 3 steps x 0.02 s is about 500 in progress, or 16 per primary.
- Notifications go to a separate queue at a lower priority, so they cannot slow the ledger.
- The interface can suggest a nearby minute. I would not move the time without telling the user.

**9. A hot receiver:** Suppose that 100,000 transfers to one creator are due in the same minute. They all need one balance row. If each transaction holds the lock for 5 ms, the row accepts 200 per second, and the work takes 100,000 / 200 = 500 seconds.

A credit worker can group up to 100 transfers for the same receiver. It inserts 100 `inbound_transfer` rows and all their ledger lines, but it updates the balance once with the sum of the new rows. At about 20 ms per group, 1,000 groups take 20 seconds. Each transfer keeps its own dedupe row, so the guarantee does not change. Splitting the balance into sub-rows is the next step if grouping is not enough.

**10. Abuse and account safety:** A delay gives an attacker time to hide a theft, but it also gives us time to stop one.

- New receivers, large amounts and recent password changes can require a fresh login step or move the transfer to `HELD`.
- If the sender's account is reported as stolen, one action holds all of its waiting transfers.
- If the risk service is down, transfers wait. They do not run without a decision, and the lateness alert fires.
- Per-sender limits cover both the number of waiting transfers and the total amount per day.

**Trade-offs:**

| Decision | Choice | What I give up | When I would change |
|---|---|---|---|
| Location of schedules | Same shard as the sender's balance | A clean split between scheduler and wallet | Another team owns the wallet |
| Cross-shard transfer | Two local transactions with a transit account | A short "in progress" state | A distributed SQL store already runs here. One transaction could then cover both accounts, at a higher latency. |
| Two-phase commit | Not used | Atomic visibility across shards | I would avoid it, because a stopped coordinator can leave balances locked |
| Finding due work | Scan an index every second | About one second of delay | A target under one second needs an in-memory timing wheel that is rebuilt from the table |
| Low balance | Fail once | Some transfers that a later deposit could cover | The product adds an opt-in retry window |
| Consistency or availability | Consistency | Transfers stop on a shard that has lost its quorum | I would not change this for currency |

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| An executor dies | Another one takes its shards in about 15 seconds. |
| A primary fails | A quorum replica takes over. Transfers on that shard run late. |
| Replication is asynchronous (not used here) | A failover could forget a cancel and send the currency anyway. It could also forget a credit that the sender's shard already recorded. This is why commits need a quorum. |
| The queue is down | Debits would pile up in transit. Executors pause new debits when the oldest unsent event passes 5 minutes. |
| A message fails again and again | It moves to a dead-letter queue and pages the owner. The transfer stays `DEBITED`, and nobody guesses the outcome. |
| An outage of five hours | Waiting rows are safe. Executors work through them at a limited rate, oldest first. |
| An outage longer than 24 hours | Affected transfers become `EXPIRED`, and the senders are asked to confirm. |

**Alerts on correctness:** One case is enough to page someone.

- The lines of a journal do not add up to zero, or a balance differs from the sum of its ledger lines.
- A transfer is `COMPLETED` without a `CREDITED` row, or `REFUNDED` with one.
- The `in_transit` total over all shards does not equal the sum of transfers that are debited but not yet credited or refunded.

The third check reads several shards at different moments. The job therefore compares only transfers older than 10 minutes.

**Alerts on service health:**

- Track lateness from due to debited and from due to completed, at the 50th and 99th percentiles.
- Track the age of the oldest due row per shard. An average hides one stuck shard.
- Track the count and age of `DEBITED` rows, the outbox delay and the dead-letter count.
- Track failures by reason. A jump in "low balance" may be a bug in our own reads.
- Schedule a small test transfer every minute between two internal accounts, and alert when it does not finish.

**Follow-ups:**

1. **How does the schedule survive a failure?** The committed row is the timer, and any executor can find it. Deep dive 1 gives the details.
2. **Is this truly exactly once?** Delivery is at least once, and the effect is exactly once. The debit is guarded by the status change, and the credit is guarded by the primary key of `inbound_transfer`.
3. **Reserve or check?** I check at run time and offer a reserve mode. Deep dive 5 compares them.
4. **Who wins when a cancel meets the execution?** The first transaction to lock the row wins. The other side gets a clear answer.
5. **What if the credit fails after the debit?** A temporary failure is retried with the same ID until it works. A final rejection by the receiver's shard leads to one refund.
6. **What breaks first at the popular minute?** Row writes on the primaries break first. The 32 primaries drain the burst in about 42 seconds by the estimate above.
7. **What changes for a popular creator?** Credits are grouped, so 100,000 transfers need about 1,000 balance updates.
8. **What happens after a five-hour outage?** The transfers run late, because five hours is inside the 24-hour limit. The sender's notice shows the real time.
9. **How would you add monthly transfers?** I add a `transfer_plan` table with the rule, the time zone and the next date. A job inserts one ordinary `scheduled_transfer` per month, with a unique key on (plan_id, planned_date). A plan for the 31st runs on the last day of shorter months. The money path does not change.
10. **Would you use Temporal?** A workflow per transfer fits well, because timers and retries are durable. Its activities may still run more than once, so the debit and the credit need the same keys. For one timer and two steps, the tables above are enough. I would choose Temporal if the company already runs it, or if the flow gains approvals and more steps.
11. **Two transfers from one sender are due together, and only one can be paid. Which one runs?** An executor groups due rows by sender and runs them in order of `execute_at` and then creation time. During a shard handover two executors may briefly change that order, so I would describe it as normal behavior and not as a guarantee.
12. **How would you test it?** I would stop the process at every row of the crash table, deliver each message twice and in the wrong order, and run cancels against executions. After each run, the invariants must hold.

**What a strong answer shows at each level:**

- **Mid-level:** The candidate stores schedules in a database, uses an idempotency key for creation, and has a due-time index. The debit checks the balance inside a transaction.
- **Senior:** The candidate also walks through every crash point and separates delivery from effect. They handle the cross-shard credit with a transit account and an outbox. They settle the reserve question and the cancel race without being asked.
- **Staff:** The candidate also places the schedule next to the balance on purpose and explains when that is wrong. They size the popular minute, handle hot receivers, and define reconciliation checks that would catch their own bugs. They cover account theft and late execution as product decisions.

**Common mistakes:**

- A candidate uses a timer in memory or a distributed lock as the guarantee.
- A candidate marks the transfer as done in one transaction and moves the currency in another.
- A candidate refunds the sender after a timeout, while the credit may still succeed.
- A candidate says "exactly-once delivery" and cannot explain the dedupe key.
