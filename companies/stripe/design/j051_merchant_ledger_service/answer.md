# j051 answer: Design a ledger service with transaction recording and merchant balance

**Core idea:** Each business event becomes one immutable transaction with balanced debit and credit entries. The same database commit saves the `txn_id`, the entries and the new balance. A read of the balance row on the leader therefore includes every acknowledged write.

**Plan for 60 minutes:** Spend 5 minutes on scope and 20 on money, signatures and entries, because reports say that this part takes about half of the round. Spend 5 on numbers, 10 on the write path and concurrency, and 10 on history and sharding. Keep 10 for reconciliation, failures and migration.

**First sentence to say:** "I will fix the money type and the meaning of available and pending first, because every later choice depends on them."

**Note on the code:** The SQL below is interview-style PostgreSQL. It was not run against a server for this bank.

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Does the ledger move money, or only record movements? | It only records. A payout service talks to the bank. |
| What moves money from pending to available? | An `available_on` date. Without a date the money is already settled. |
| Must every reader see an acknowledged write, or only the writer? | Every reader must see it. |
| Is `as_of` the recorded time or the event time? | It is the recorded time. A slower report uses the event time. |
| Can a balance be negative? | Yes after a refund or a dispute, and never because of a payout. |
| Can one merchant hold several currencies? | Yes, with one balance per currency and no automatic conversion. |
| Is `txn_id` unique per merchant or globally? | It is unique per merchant. |

The design keeps five rules, and each later choice protects one of them.

1. One `(merchant_id, txn_id)` gives at most one ledger transaction.
2. The entries of each transaction add up to zero in its currency.
3. Nobody updates or deletes a transaction or an entry.
4. At every commit, the stored balance equals the credits minus the debits on that merchant's accounts.
5. An acknowledged write is on a quorum of replicas and is visible to the next balance read.

**Scale:** The source gives "thousands of TPS" and "millions per day". The exact inputs below are planning assumptions.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average writes | 50 million / 86,400 s | about 579 TPS |
| Peak writes | chosen as 5,000 TPS, and 5,000 / 579 | 8.6 times the average |
| Peak balance reads | 5,000 x 5 | 25,000/s |
| Bytes per transaction | transaction 300 + key 100 + 2.5 entries x 160 + indexes 200 | 1,000 B |
| Data per day, one copy | 50 million x 1,000 B | 50 GB |
| Data per year, one copy and three copies | 50 GB x 365, then x 3 | 18.25 TB and 54.75 TB |
| Seven years, one copy | 18.25 TB x 7 | about 128 TB |
| Hot data for 395 days, one copy | 50 GB x 395 | 19.75 TB |
| Load per leader with 16 shards | 5,000 / 16 and 25,000 / 16 | about 313 writes/s and 1,563 reads/s |
| Hot data per shard | 19.75 TB / 16 | about 1.2 TB |

- **Reading of the numbers:** The write rate is moderate, so storage growth sets the shard count. Correctness and one hot merchant are the hard parts.
- **Room to grow:** Use 1,024 logical shards on 16 physical ones, which is 64 each. Growth then moves logical shards and does not rehash merchants.

**API:** Settle the signatures and the money type before you draw anything.

```text
POST /v1/ledger/transactions
{"merchant_id": "m_1", "txn_id": "pay_2", "type": "payment_received",
 "amount": {"minor_units": 2000, "currency": "USD"},
 "occurred_at": "2026-08-29T10:00:00Z", "available_on": "2026-08-31",
 "related_txn_id": null}

201 {"merchant_id": "m_1", "txn_id": "pay_2", "seq": 2, "recorded_at": "...",
     "balance": {"currency": "USD", "available": 5000, "pending": 2000}}
200  the same body as the first result, for an exact repeat
409  {"error": "txn_id_reused_with_different_body"}
422  {"error": "insufficient_available" | "refund_exceeds_original" | "unknown_currency"}

GET /v1/ledger/merchants/m_1/balance?currency=USD&as_of=2026-08-30T00:00:00Z
200 {"balances": [{"currency": "USD", "available": 5000, "pending": 1500, "seq": 3}],
     "as_of": "2026-08-30T00:00:00Z"}

GET /v1/ledger/merchants/m_1/transactions?currency=USD&before_seq=900&limit=100
```

- **Fixed-signature form:** `recordTransaction` returns nothing, so success means "durable and visible". A conflict or a rejected payout raises an error. I would argue for returning the stored record, because a caller can then log `seq`.
- **`getBalance(merchantId)` without currency:** One pair of numbers cannot describe two currencies. I return a list, and I never add USD to EUR.
- **Positive amounts:** The type decides the direction. A caller who sends `-500` as a refund gets an error, so a sign mistake cannot create money.

**Money type:** `Money = {minor_units: int64, currency: ISO code}`. These are the points that the interviewer is likely to push on.

| Push-back | Answer |
|---|---|
| Why not a float? | Binary floats cannot store 0.10 exactly, so sums drift and equality checks fail. |
| Why not a decimal? | A decimal is also exact. Integers make the smallest unit explicit, and no hidden rounding can happen on a write. |
| Is "cents" enough? | No. JPY has 0 decimal places, USD has 2 and KWD has 3. A versioned currency table holds the exponent, and the field is called `minor_units`. |
| Can int64 overflow? | The limit is about 9.22 x 10^18, which is about 92 quadrillion dollars in cents. I cap one transaction far below that, check each addition, and use a wider type for platform totals. |
| Is JSON safe? | JavaScript numbers are exact only up to 2^53, about 9.0 x 10^15. The cap on one amount stays below it. Large totals go out as strings. |
| Is a price the same as money? | No. A price is a rate, such as 0.0125 cents per call. I store it as a decimal string. I multiply by the quantity, add the line, and round once to get Money. |
| How do you round? | The rule is named and versioned, for example half-even for fees. The entry stores the rate and the rule version, so an auditor can repeat the result. |
| How do you split 1000 cents three ways? | I give 334, 333 and 333. The leftover unit goes out in a fixed order, so the parts always add up to the whole. |
| How do fees work on partial refunds? | I compute the fee share on the total refunded so far and subtract what earlier refunds returned. Rounding errors then cannot build up. |
| What about conversion? | A conversion is two linked transactions, one per currency. Each one balances against an `fx_clearing` account in its own currency. The rate and the quote ID are stored. |

Adding two Money values with different currencies is a type error. The database repeats this check, because each balance row has one currency.

**Data model:** I choose PostgreSQL split into shards. One local transaction can change the key, the entries and the balance together, and constraints block bad states. The cost is that we run the sharding ourselves. A distributed SQL database is a fair alternative, and it trades that work for higher commit latency.

```sql
CREATE TABLE balance (                       -- the running result, and the lock for a merchant
  merchant_id text, currency char(3),
  available bigint NOT NULL DEFAULT 0,       -- may be negative after a dispute
  pending   bigint NOT NULL DEFAULT 0,
  seq       bigint NOT NULL DEFAULT 0,       -- number of the last transaction
  last_recorded_at timestamptz NOT NULL DEFAULT '-infinity',
  PRIMARY KEY (merchant_id, currency)
);
CREATE TABLE txn_key (                       -- kept forever, never split by time
  merchant_id text, txn_id text,
  request_hash bytea NOT NULL, currency char(3) NOT NULL, seq bigint NOT NULL,
  PRIMARY KEY (merchant_id, txn_id)
);
CREATE TABLE ledger_txn (                    -- append-only
  merchant_id text, currency char(3), seq bigint,
  txn_id text NOT NULL, type text NOT NULL,
  amount bigint NOT NULL CHECK (amount > 0),
  occurred_at timestamptz NOT NULL,          -- time in the outside world
  recorded_at timestamptz NOT NULL,          -- time in our books
  available_on date, related_txn_id text,
  available_after bigint NOT NULL, pending_after bigint NOT NULL,
  PRIMARY KEY (merchant_id, currency, seq)
);
CREATE INDEX txn_by_time ON ledger_txn (merchant_id, currency, recorded_at);
CREATE TABLE ledger_entry (                  -- append-only, debit > 0 and credit < 0
  merchant_id text, currency char(3), seq bigint, line_no smallint,
  account text NOT NULL, amount bigint NOT NULL CHECK (amount <> 0),
  PRIMARY KEY (merchant_id, currency, seq, line_no)
);
CREATE TABLE pending_bucket (
  merchant_id text, currency char(3), available_on date,
  amount bigint NOT NULL CHECK (amount >= 0), released boolean NOT NULL DEFAULT false,
  PRIMARY KEY (merchant_id, currency, available_on)
);
CREATE TABLE refund_total (                  -- stops refunds above the original
  merchant_id text, original_txn_id text, currency char(3) NOT NULL,
  original bigint NOT NULL, refunded bigint NOT NULL,
  PRIMARY KEY (merchant_id, original_txn_id), CHECK (refunded <= original)
);
-- plus an outbox table, written in the same commit
```

- **Why `txn_key` is separate:** `ledger_txn` is split by month so that old months can move to cheap storage. PostgreSQL requires a unique key on a split table to include the split column. A repeat in the next month would then pass the check, so the key lives in its own table. The split version of `ledger_txn` also adds `recorded_at` to its primary key, and the balance lock keeps `seq` unique. At 100 B per row it grows by about 114 GB per shard per year.
- **Two times:** `occurred_at` comes from the caller and can be late. `recorded_at` comes from the ledger and only moves forward for one merchant and currency.

**Accounts and entries:** The merchant's money is a debt that the platform owes, so a credit raises the merchant balance. The table repeats the example from the question.

| Event | Debit | Credit | Available | Pending |
|---|---|---|---|---|
| Settled payment 5000 | processor_receivable 5000 | merchant_available 5000 | 5000 | 0 |
| Payment 2000, clears later | processor_receivable 2000 | merchant_pending 2000 | 5000 | 2000 |
| Refund 500 of it | merchant_pending 500 | processor_receivable 500 | 5000 | 1500 |
| Release | merchant_pending 1500 | merchant_available 1500 | 6500 | 0 |
| Payout 6000 | merchant_available 6000 | payout_in_transit 6000 | 500 | 0 |
| Dispute 5000 | merchant_available 5000 | processor_receivable 5000 | -4500 | 0 |
| Dispute won | processor_receivable 5000 | merchant_available 5000 | 500 | 0 |

- **Fee:** A payment of 5000 with a fee of 175 has three lines: debit receivable 5000, credit merchant 4825, and credit fee_revenue 175. The fee amount is only an illustration.
- **Bank deposit:** When the processor pays us, a platform transaction debits `cash` and credits `processor_receivable`.
- **Payout result:** A paid payout debits `payout_in_transit` and credits `cash`. A failed payout credits the merchant again with a new transaction.

**Architecture:** The path from the API to the shard is synchronous. Everything after the outbox is asynchronous and never decides a balance.

```text
 Payments, refunds, disputes, payouts            Dashboard, payout service
            | record_transaction                          | merchant_balance
            v                                             v
   +----------------------------- Ledger API -----------------------------+
   | auth, money checks, posting rules (event -> balanced entries), router |
   +----------------------------------------------------------------------+
            | shard = map[hash(merchant_id) % 1024]       | leader read
            v                                             v
   +----------------------------------------------------------------------+
   | Shard (x16): 1 leader + 2 replicas in 3 zones, quorum commit          |
   | txn_key | ledger_txn | ledger_entry | balance | pending_bucket | outbox|
   +----------------------------------------------------------------------+
        ^              | outbox feed                         | old months
        |              v                                     v
  Release job     Event stream --> webhooks, statements,   Locked object store
  (available_on)       |           analytics rollups       (audit archive)
                       v
                  Reconciler <--- processor reports, bank settlement files
                       |
                       v
                  Break queue --> person approves --> adjustment transaction
```

One write takes these steps inside a single database transaction.

```sql
BEGIN;
-- 1. Lock the merchant balance. All writers of this merchant and currency queue here.
INSERT INTO balance (merchant_id, currency) VALUES (:m, :c) ON CONFLICT DO NOTHING;
SELECT * FROM balance WHERE merchant_id = :m AND currency = :c FOR UPDATE;

-- 2. Claim the transaction ID.
INSERT INTO txn_key VALUES (:m, :txn, :hash, :c, :seq_plus_1) ON CONFLICT DO NOTHING;
-- No row inserted: ROLLBACK, read the saved key, compare the hash,
-- then return the first result (200) or a conflict (409).

-- 3. Apply rules: payout needs available >= amount, refund must fit refund_total
--    and use the currency of the original payment.
-- 4. Insert ledger_txn (with the balances after it), ledger_entry rows and outbox.
-- 5. Update balance, seq, last_recorded_at, and pending_bucket when it applies.
COMMIT;   -- returns after a quorum has the log record. Only then answer 201.
```

`recorded_at` is the later of the clock and `last_recorded_at` plus one microsecond. It is taken after the lock, so it follows `seq`.

**Deep dives:**

1. **Two transactions on one merchant:** The row lock puts them in order.
   - Suppose the balance is 6500, and payouts of 6000 and 4000 arrive together. The first one leaves 500. The second one waits, reads 500, and gets `422`.
   - A version check also works: `UPDATE ... WHERE version = :v`, then retry on zero rows. It suits rare conflicts. On a busy merchant most tries fail and repeat, so I prefer the lock here.
   - Plain `available = available + 5000` avoids lost credits. It is not enough for a payout, because the limit check and the update must be one step.

2. **Idempotency:** Two different keys solve two different problems.
   - **`txn_id`:** It names the business event, and it never expires. The key is saved in the same commit as the entries. If it were saved in an earlier commit, a crash between the two would leave a key with no money recorded, and each retry would look finished.
   - **`Idempotency-Key` header:** It names one request to an endpoint, and it can expire. It matters most when the server creates the object ID. The stored response is sent again for a repeat.
   - **Scope:** The unique index covers `(account, key)`. The request fingerprint is a stored column that we compare. If the fingerprint were part of the unique index, the same key with a new body would insert a second row and succeed.
   - **Fingerprint:** It hashes the parsed fields and an API version. Hashing the raw bytes would reject a harmless change in JSON field order.
   - **Client retry:** The client keeps the same key and waits a random time up to `min(cap, base x 2^n)`. It retries timeouts and `5xx`, and it does not retry `409` or `422`.
   - **Limit to state:** A `txn_id` reused under another merchant passes, because uniqueness is per merchant. The upstream service must own the link between a payment and a merchant.

3. **Which way to compute the balance:** I keep a stored running balance and update it in the write commit.

   | Option | Read cost | Is it correct for the rule? | Use |
   |---|---|---|---|
   | Scan all events | It grows with history. | Yes | Checks and rebuilds |
   | Snapshot plus tail | At most N rows | Yes, if the tail is read from the leader | Archive queries and rebuilds |
   | Row updated in the same commit | One row | Yes | The main path |
   | Stream processor sum | One row | No, because it lags behind the write | Dashboards of trends and platform totals |

   - The stream design uses event-time windows and watermarks. It is a good way to build analytics, but a watermark is a guess about late data. It cannot promise that an acknowledged write is visible, so it never approves a payout.
   - Reads go to the leader. One primary-key lookup at 1,563 reads per second per shard is a small load.
   - A replica may answer only if it has applied the leader's latest commit position. A caller can pass the `seq` from its own write to read its own data from a replica.

4. **Balance at time T:** Each `ledger_txn` row stores the balances after it, so history needs one index lookup.

   ```sql
   SELECT available_after, pending_after, seq FROM ledger_txn
   WHERE merchant_id = :m AND currency = :c AND recorded_at <= :t
   ORDER BY recorded_at DESC LIMIT 1;
   ```

   - This costs 16 bytes per transaction, and the write lock already makes the values correct.
   - No row means that the balance was zero. A `T` in the future is rejected.
   - A `T` in the last few seconds has a race, because a writer may hold an earlier `recorded_at` and not have committed. For such a `T` the reader first takes a shared lock on the balance row, which waits for that writer.
   - The report by `occurred_at` adds entries up to `T` with another index. Its answer can change when a late event arrives, so it is labeled with the time it was made.

5. **Snapshot plus tail with numbers:** The interviewer may insist on this form, so defend N.
   - With N = 10,000, a read replays 5,000 rows on average and 10,000 at worst. At 150 B per row the worst case reads 1.5 MB.
   - Storage is small: 50 million / 10,000 = 5,000 snapshots per day. At 100 B each this is 0.5 MB per day.
   - With N = 1,000 the worst read drops to 150 KB, and the snapshots take 5 MB per day. Storage is not the real limit, so I would pick N = 1,000 or lower.
   - The limiting case is N = 1. That is the running balance on each row, and it costs 50 million x 16 B = 0.8 GB per day.
   - Snapshots still help when old months sit in the archive. One closing balance per merchant and month avoids reading the months before it.

6. **Pending to available:** The release is a real transaction, so a balance is always explained by entries.
   - A payment with an `available_on` date adds to that date's bucket. If the bucket is already released, the money goes directly to `available`.
   - The release job locks the balance row, marks the bucket as released, and posts one transaction with the ID `release:USD:2026-08-31`. A repeat of the job does nothing. The API refuses caller IDs that start with `release:` or `reversal:`. An empty bucket, for example after a full refund, is only marked, because `ledger_txn` does not allow a zero amount.
   - One release covers all payments of a merchant for that day, so it adds few writes. If the job is late, the merchant sees less available money for a while and never too much.
   - A refund looks at the bucket of its original payment. It takes money from `pending` before the release and from `available` after it.

7. **Hot merchant:** One balance row handles one commit at a time. If the lock is held for 3 ms through the quorum commit, the limit is about 1,000 / 3 = 333 TPS.
   - **First step:** A single writer per hot merchant groups waiting transactions. With 50 per commit and 5 ms per commit, it reaches 10,000 TPS in theory. Each caller gets its answer only after its group commits. A savepoint or a check before the insert isolates one bad item.
   - **Second step:** Split the balance into K slots on the same shard. A credit locks one slot. A read adds all slots in one database snapshot, and a payout locks all slots in a fixed order. Each slot then needs its own `seq` and its own running balance, so the slot number joins the primary key. An `as_of` query adds one lookup per slot, and those K lookups replace the single lookup of deep dive 4.
   - **Random suffix keys across shards:** Keys such as `merchant_id:0..N` spread the load further. A strong read must then combine several shards at one consistent time, and a payout becomes a distributed transaction. I use this only for the analytics stream.
   - **Platform accounts:** `processor_receivable` appears in almost every transaction. It has no stored balance row, so no lock exists for it. Each shard holds its own part, and a job adds the parts.

8. **Enforcing double entry:** Producers send events, because a hundred producers would write a hundred versions of the refund rule.
   - A versioned posting rule in the ledger service maps each type to its entries.
   - A deferred constraint trigger checks at commit that the entries of each `seq` add up to zero.
   - The service account cannot update or delete ledger rows. A raw posting call exists only for finance tools, and it needs two people to approve.
   - Balanced entries do not prove that the accounts are the right ones. Reconciliation finds that kind of mistake.

9. **Transfers between merchants:** Two merchants can live on two shards, so I use two local transactions with an account between them.
   - On shard A, transaction `xfer_9:out` debits merchant A and credits `transfer_in_transit`. The outbox row is part of that commit.
   - A worker posts `xfer_9:in` on shard B. It debits `transfer_in_transit` and credits merchant B. It retries until it succeeds, and `txn_id` makes the retry safe.
   - If merchant B is closed, the worker posts `xfer_9:return` on shard A.
   - The money is always visible in one place, and an alert watches the age of the transit balance. Two-phase commit would remove the gap, but both shards would hold locks while the coordinator is down.

10. **Reconciliation:** Balanced books can still be wrong, so compare them with the outside world.
    - **Inside:** A job recomputes each balance from entries and compares it with `balance` and with the last `available_after`. It also checks that each currency adds up to zero.
    - **Outside:** Match three sources: ledger entries, processor reports and bank settlement files. Match by processor reference first, and then by batch, amount and date.
    - **Example:** The processor report says 100,000 cents, and the bank deposit shows 99,700. The job opens a break of 300 cents with an owner and an age. It is probably a fee that we did not record.
    - **Types of breaks:** A row is missing in the ledger, missing in the file, different in amount, duplicated, or only late. Late rows get a waiting period before an alert.
    - **Fix:** Money without a match goes to a `suspense` account. A person approves an adjustment transaction, and nobody edits a row to make the totals match.

11. **Audit and retention:** The append-only rule needs several layers.
    - Database rights remove `UPDATE` and `DELETE` for the service. Each day's rows are exported to object storage with a write-once lock.
    - Each exported file stores the hash of the file before it, so a later change is visible.
    - Each transaction records the caller, the posting rule version and the related transaction.
    - The legal team sets the retention period per country. The plan uses seven years for sizing only.
    - The ledger keeps references and no card numbers or names. This keeps it out of most PCI scope, and a privacy deletion can happen in another system.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Balance row in the write commit | Reads are fast and always current. | Writers of one merchant wait for each other. | A merchant passes about 300 TPS. |
| Leader reads | Each acknowledged write is visible. | Replicas do not share the read load. | Read load passes the leader's capacity. |
| Shard by `merchant_id` | Every normal write and read uses one shard. | Reports across merchants touch all shards. | I send those reports to the analytics store and accept some delay. |
| Quorum commit | One zone can fail with no lost write. | Each write waits for another zone. | I would not change it for money. |
| Explicit release entries | History is exact and easy to audit. | A job must run on time. | Funds must clear at an exact second. |
| Refuse writes without a quorum | Two leaders cannot both accept money. | Writes stop for a short time. | I would not change it. Producers keep the event and retry. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Crash before the commit | Nothing is recorded, because the database rolls back. | The caller retries with the same `txn_id`. |
| Crash after the commit, before the answer | The money is recorded, and the caller does not know. | The retry returns the first result. |
| Leader failure | Writes stop during the change of leader. | The new leader has all quorum commits. The old leader loses its lease and stops serving reads before the new one starts. |
| Payout sent to the bank with no answer | The result is unknown. | Money stays in `payout_in_transit`. The payout service asks the bank by reference and never guesses. |
| Wrong event recorded | A balance is wrong. | Post a reversal that points to the original, then post the correct event. |
| Release job is late | Pending money stays pending. | An alert fires on buckets that are past their date and not released. |
| Stream or webhook outage | Dashboards are old. | Balances are not affected. The outbox keeps the events. |
| Wrong posting rule in a deploy | Entries balance but use the wrong account. | A shadow run compares old and new entries before release. Reversals are posted by rule version. |

- **Alerts that wake a person:** Any transaction that does not add up to zero, any stored balance that differs from its entries, and any unmatched amount above its age limit.
- **Service targets to propose:** 99.9% of writes finish in 100 ms or less, and 99.9% of balance reads finish in 20 ms or less. A load test must confirm both.
- **Other metrics:** Watch lock wait per merchant, replica lag, outbox age, `409` rate per caller, age of transit money, and the number of negative balances.

**Follow-ups:** These are short answers in the order of the question file.

1. **Double entry:** The API takes a business event, the service creates the entries, and the database rejects an unbalanced set.
2. **Idempotency:** The key is `(merchant_id, txn_id)`, and it is saved in the same commit as the entries.
3. **Request keys:** The scope is the account and the key, and a fingerprint is compared. A different body fails with `409`. Clients use exponential backoff with jitter.
4. **History:** One index lookup finds the last transaction at or before `T`, and it holds the running balance.
5. **Snapshots:** Storage is cheap at every N, so choose N from the read latency. N = 1,000 beats N = 10,000 here.
6. **Concurrency:** A lock on the balance row orders all writers of one merchant and currency.
7. **Hot merchant:** Group commits first, and then use slots on the same shard.
8. **Partitioning:** Hash the merchant into 1,024 logical shards. A query across merchants touches 16 leaders, so it runs in the analytics store.
9. **Transfers:** Use two local transactions and a transit account.
10. **Reconciliation:** Match the ledger, the processor report and the bank file each day, and track each break until it closes.
11. **Audit trail:** Use database rights, write-once exports and linked hashes.
12. **Failures:** The commit is all or nothing. A reversal is a new linked transaction with opposite entries. The service gives it the ID `reversal:<original txn_id>`, so the primary key of `txn_key` allows one per original.
13. **Live migration:** Use four phases, with a way back until the third one is stable.
    - **Dual write:** Write the old and new layout in one database transaction, or through the outbox if they are in different stores. Backfill old rows by `txn_id`, so a repeat is harmless. One year has 18.25 billion rows, and 200,000 rows per second takes about 25 hours.
    - **Move reads:** Serve the old result, compute the new one for a sample, and log each difference. Move traffic from 1% to 100% only while the difference count is zero.
    - **Move writes:** The new layout becomes the source of truth. The old one still receives copies, so a return is possible.
    - **Remove:** Stop the copies when no caller reads the old table. Archive the old data first, because audit rules still apply.
14. **Money edge cases:** Addition needs equal currencies and an overflow check. Refunds use `refund_total`, so two refunds of 3000 on a payment of 5000 cannot both pass. An open dispute reserves its amount in the same row, and a won dispute releases it. The customer then cannot receive both a refund and a dispute for the same money. Rounding happens once with a stored rule.

**What a strong answer shows at each level:** The source gives no level rubric, so this table is coaching judgment.

| Level | Signals |
|---|---|
| Mid-level | The answer uses integer minor units, a unique `txn_id` and an append-only table. It updates the balance in the same transaction and explains one race. |
| Senior | The answer gives debit and credit lines for refunds, payouts and disputes. It separates recorded time from event time, defends the balance method with numbers, and handles a hot merchant and a lost answer. |
| Staff | The answer also explains why a stream sum cannot meet the read rule. It owns posting rules across teams, reconciliation with banks, live migration, and the order in which to build these parts. |

**Common ways to lose credit:**

- The candidate calls the field `cents` and has no answer for JPY.
- The candidate checks for a duplicate with a read and then inserts, so two requests can both pass.
- The candidate serves the balance from a cache or a stream and still claims that reads are current.
- The candidate fixes a mistake by editing a row.
- The candidate never says how pending money becomes available.
