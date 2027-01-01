# q039 answer: Wallet for virtual currency

**Core idea:** The ledger is the record of truth, and it only grows. Each change is a journal whose entries add up to zero. The stored balance is a fast copy that changes in the same database transaction. A transfer has two local steps, and a unique ID protects each step from a retry.

**Plan for 60 minutes:** Spend 6 minutes on scope and 4 on numbers. Spend 8 on the API and 10 on the tables. Spend 7 on the diagram and 20 on retries, shards and hot accounts. Spend the last 5 on reconciliation and fraud controls if they have not come up earlier.

**First sentence to say:** "I will design for correctness first, so I want to agree on what must never happen, and then on scale."

---

**Clarify:** Ask these questions, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Which movements are in scope? | Top-ups, item purchases, transfers between users, refunds and holds |
| Can currency leave as real money? | Yes for approved sellers, but only the interface is designed |
| Must the receiver see the credit at once? | No. The credit arrives within 5 seconds at p99. |
| Can a balance go negative? | Never for spendable currency. Debt is a separate account. |
| Who calls the API? | Trusted platform services call it. Game servers and clients go through them. |
| Is a limited-stock item part of the purchase? | Yes, so the wallet supports a hold. |

The design protects five rules, and every later choice serves one of them:

1. The entries of each journal add up to zero.
2. Spendable balance never drops below zero.
3. One request takes effect at most once, and an accepted transfer finishes or is reversed.
4. Nobody edits or deletes a ledger entry. A correction is a new journal.
5. Each stored balance equals the sum of its entries.

---

**Scale:** The report gives no numbers. These inputs are planning assumptions that a load test must confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average movements | 50,000,000 / 86,400 s | about 580 per second |
| Peak movements | 580 x 10 | about 5,800 per second |
| Local transactions at peak | 5,800 x 2 steps | about 11,600 per second |
| Shards | 11,600 / 1,000 per shard = 12, then x 2 for headroom = 24 | 32 shards |
| Average balance reads | 100,000,000 users x 20 / 86,400 s | about 23,000 per second |
| Peak balance reads | 23,000 x 5 | about 116,000 per second |
| Ledger entries | 50,000,000 x 5 entries per purchase | 250 million per day |
| Entry storage | 250 million x 200 bytes | 50 GB per day, about 18 TB per year |
| Entry storage with 3 copies | 18 TB x 3 | about 55 TB per year before indexes |
| Journal headers | 100 million x 100 bytes | 10 GB per day, about 114 GB per shard per year |

**What the numbers say:** The total write load is moderate, and storage is manageable. One hot account is the harder limit. If a transaction holds a row lock for 5 ms, that row accepts at most 1 / 0.005 = 200 updates per second. A sale with 5,000 purchases per second is 25 times over that limit.

---

**API:** Services authenticate to the wallet, and the wallet checks that the caller may act for the account owner.

```text
GET  /v1/wallets/{owner_id}
  -> { available, held, pending, versions }     (one version per account row)

POST /v1/transfers            Idempotency-Key: <UUIDv7>
  { from, to, amount, currency, type: "gift" | "purchase", reference }
  -> 201 { transfer_id, state: "accepted", available, version }
  -> 202 { transfer_id, state: "in_review" }
  -> 402 insufficient_funds      (stored, so a retry gets the same answer)
  -> 403 blocked_by_policy
  -> 409 key_reused_with_different_request

GET  /v1/transfers/{transfer_id}
  -> { state: in_review | accepted | completed | reversed | declined }

POST /v1/holds                Idempotency-Key: <UUIDv7>
  { owner, amount, reference, expires_at }
POST /v1/holds/{id}/capture   { to }
POST /v1/holds/{id}/release

POST /v1/transfers/{id}/refund
GET  /v1/wallets/{owner_id}/entries?cursor=...
POST /internal/topups         { provider_ref, owner, amount }
```

- **Key rules:** The client creates one key per user action and repeats it on every retry. A new attempt after a decline needs a new key.
- **Key age:** UUIDv7 contains a timestamp. The server rejects keys older than 7 days and keeps stored answers for 30 days. A very old retry therefore cannot run as a new request.
- **Entry pages:** The cursor is `(created_at, entry_id)`, so new entries do not shift the pages.
- **Meaning of accepted:** The sender's debit is durable. The receiver's credit will follow, or the money returns to the sender.

---

**Data model:** I choose PostgreSQL split by `owner_id`. One local transaction can change the key, the ledger, the balance and the outgoing event together. I use 1,024 logical partitions on 32 machines, so a partition can move without a change to the hash.

```sql
account(
  account_id PK, owner_id, currency,
  kind,                 -- available | held | pending | debt | system
  balance BIGINT,       -- unused for system accounts
  version BIGINT, status,               -- active | frozen | closed
  UNIQUE (owner_id, currency, kind),    -- user accounts
  CHECK (kind IN ('system','debt') OR balance >= 0))

journal(                 -- one row per local step, kept forever
  journal_id PK,         -- "debit:T1", "credit:T1", "topup:<provider_ref>"
  transfer_id, type, created_at)

entry(                   -- append only, partitioned by month
  entry_id, journal_id, account_id,
  amount BIGINT,         -- signed
  balance_after BIGINT,  -- null for system accounts
  lot_date,              -- the sale day, for pending earnings
  created_at)

transfer(transfer_id PK, from_owner, to_owner, amount, fee, type, state, created_at)
idempotency(owner_id, key, request_hash, status_code, response, created_at,
            PRIMARY KEY (owner_id, key))
hold(hold_id PK, owner_id, amount, state, expires_at)
spend_counter(owner_id, day, sent_amount, sent_count, PRIMARY KEY (owner_id, day))
outbox(event_id PK, partition_key, payload, created_at)
```

- **Signs:** A positive amount adds to an account, and a negative amount takes from it. The entries of each journal add up to zero.
- **System accounts:** Each shard has its own `issuance`, `fees` and `transit` accounts. The issuance account goes negative when currency is created, so all accounts together always add up to zero.
- **No lock on system accounts:** These accounts have no lower limit to enforce. The transaction only inserts an entry, and an hourly job adds up the totals.
- **Transfer ID:** It is the sender's logical partition number followed by a hash of the sender and the key. A read by ID, or the lookup that starts a refund, therefore goes straight to the right shard. The unique `journal_id` still blocks a duplicate after the stored answer has expired.
- **Why the journal table is not partitioned by month:** A PostgreSQL unique constraint on a partitioned table must include the partition column. Monthly partitions would allow the same `journal_id` in two months.
- **Old entries:** Recent months stay in the database. Older partitions move to object storage after their checks pass.

---

**Architecture:** The top path is synchronous. Everything after the outbox is asynchronous.

```text
 client -> platform service (shop, gifts)
                 |  Idempotency-Key
                 v
          +--------------+   short timeout   +------------------+
          |  Wallet API  |------------------>| Risk and policy  |
          +--------------+                   +------------------+
                 | route by sender
                 v
     +-------------------------------+
     | Sender shard, one transaction |
     | key + limits + debit journal  |
     | + balance + outbox            |
     +-------------------------------+
                 | change capture relay
                 v
     +-------------------------------+      +--------------------+
     | Event log, keyed by receiver  |----->| Risk scoring,      |
     +-------------------------------+      | history, analytics |
                 | batches                  +--------------------+
                 v
     +-------------------------------+
     | Receiver shard, one local tx  |
     | credit journals + balance     |
     | + "completed" event           |
     +-------------------------------+

 payment provider --webhook--> top-up worker --> issuance journal
 all shards --> reconciliation jobs --> alerts, review queue, adjusting journals
 balance display: Redis copy with a version. A spend never reads it.
```

**Purchase of 250 by A from creator C with a 30% fee:**

| Step | Shard | Journal | Entries |
|---|---|---|---|
| 1 | A's shard | `debit:T1` | A available -250, transit +175, fees +75 |
| 2 | C's shard | `credit:T1` | transit -175, C pending +175 |

Each journal adds up to zero by itself. The sum of `transit` over all shards equals the currency that is still moving.

---

**Deep dives:**

### 1. The debit and safe retries

The sender step is one transaction at the READ COMMITTED level.

```sql
BEGIN;
INSERT INTO idempotency (owner_id, key, request_hash, created_at)
  VALUES ('A', 'k2', :hash, now()) ON CONFLICT DO NOTHING;
-- 0 rows inserted: read the stored row in a new statement, then stop.
--   same hash      -> return the stored answer
--   different hash -> return 409

UPDATE spend_counter ... ;        -- applies only while under the daily limit
UPDATE account SET balance = balance - 250, version = version + 1
  WHERE owner_id = 'A' AND kind = 'available' AND currency = 'RBX'
    AND status = 'active' AND balance >= 250
  RETURNING balance, version;
-- 0 rows: undo the counter with a savepoint. Read the row to tell low funds (402)
--   from a frozen account (403). Store that decline and commit.

INSERT INTO journal ...;  INSERT INTO entry ...;   -- 3 entries
INSERT INTO transfer ...; INSERT INTO outbox ...;
UPDATE idempotency SET status_code = 201, response = :answer ...;
COMMIT;
```

- **Two copies at once:** The second insert waits on the unique key until the first transaction ends. It then finds the stored answer. If the first one rolled back, the second one runs normally.
- **Two different spends at once:** The row lock puts the updates in order. The second update checks `balance >= 250` against the new value, so an overdraft cannot happen.
- **Lost response:** The commit stored the answer, so a retry with the same key returns it. The caller can also read the transfer by ID.
- **Why Redis does not hold the key:** Redis and the database cannot commit together. A crash between them could lose the key and keep the debit.

### 2. A transfer across shards

With 32 shards, only about 1 transfer in 32 has both users on one shard. I use the same two-step path for every transfer, so there is one path to test.

1. The sender step commits the debit and an outbox row together.
2. A relay reads committed outbox rows and publishes them, keyed by receiver.
3. The receiver step inserts `credit:T1`. If the ID already exists, it skips the credit.
4. The consumer saves its log position only after the database commit.

| Crash point | State | Recovery |
|---|---|---|
| Before the debit commits | Nothing changed | The client retries. |
| After the debit, before publishing | The outbox row is durable | The relay publishes it after a restart. |
| After the credit, before the position is saved | The credit is done | The event arrives again, and the unique ID skips it. |

**Receiver cannot accept:** A frozen account still receives credits, because the freeze only blocks spending. A closed account cannot receive them. The receiver shard then records a permanent `rejected:T1` marker and sends a rejection. The sender shard posts `reversal:T1`, which returns the full amount, including the fee. The marker and the credit are written under one lock on the transfer ID, so a late event cannot credit after a rejection.

**Guarantee in plain words:** Delivery can happen more than once, but the effect happens once. The debit and credit do not appear at the same instant, and `transit` shows the gap.

### 3. Hot accounts

A limited sale sends 5,000 credits per second to one creator. The buyer transaction never touches the creator's row, so buyers do not wait for each other.

The consumer groups 100 events for the same creator into one transaction. The hot row then changes 5,000 / 100 = 50 times per second, which is under the limit of 200.

```sql
INSERT INTO journal (...) VALUES (... 100 rows ...)
  ON CONFLICT DO NOTHING RETURNING journal_id;
-- Insert entries and add up amounts only for the returned IDs.
UPDATE account SET balance = balance + :sum_of_new_credits ...;
```

Each new entry in the batch still gets its own `balance_after`, computed in order.

If one bad event fails a batch, the consumer retries the events one at a time and moves the bad one to a review queue. The reconciliation job still sees its open amount.

**A hot buyer:** One account that spends thousands of times per second is not normal for a person. A rate limit is the right answer. A business account that needs this can split its balance into several sub-accounts, but then one part can run out before the others.

### 4. Holds for limited items

A plain debit works when the item can always be delivered. A limited item can sell out, so the shop uses a hold.

1. The hold journal moves the price from A's `available` to A's `held`.
2. The inventory service reserves one unit with the same reference.
3. A capture moves the amount from `held` to `transit` and `fees`. A release moves it back to `available`.
4. A sweeper releases expired holds. A conditional update on `state = 'active'` lets only one of capture, release and expiry win.

### 5. Reconciliation

| Check | How often | What it finds |
|---|---|---|
| Entries of each journal add up to zero | At write time, and again on the event stream | A code error in a new journal type |
| `balance_after` equals the previous value plus the amount | Hourly on changed accounts | A lost or doubled balance update |
| Stored balance equals the last checkpoint plus later entries | Daily for every account, in one database snapshot | Drift between the balance and the ledger |
| Each `debit:T` has a `credit:T` or a `reversal:T` | Every minute, with an alert after 5 minutes | A stuck transfer |
| Provider payment report equals top-up journals, matched on `provider_ref` | Each time a report arrives | Missing top-ups, double credits and wrong amounts |
| All accounts on all shards add up to zero | Daily | Currency created or lost |

A total across running shards is not one exact moment. The global check therefore uses a cutoff time and counts transfers that were open at the cutoff.

**When a check fails:** Freeze spending on the affected account if the balance is too high. Find the first entry where the chain breaks. Stop the release that caused it. Then post an adjusting journal with a reason and approval from a second person. The original entries stay as they are.

### 6. Fraud controls

| Layer | Example | Where it runs |
|---|---|---|
| Hard limits | Daily amount and count, new-account limits, parental spending limits | In the debit transaction |
| Fast rules | New device plus a large gift, many senders to one receiver | Before the debit, with a 50 ms timeout |
| Slower scoring | Rings of linked accounts, prices far above normal used to move currency | On the event stream |
| Delay | Seller earnings stay pending, and new top-ups cannot be gifted for a few days | Account kinds and policy |
| Response | Allow, ask for a second login step, hold for review, or freeze | Wallet API and review tool |

- **Review state:** For `in_review`, the amount moves to `held` first. The user cannot spend it again while a reviewer decides.
- **Release of earnings:** A daily job moves one sale day from `pending` to `available` for each seller. The amount is that day's entries by `lot_date`, less any refunds. The journal ID is `release:<owner>:<lot_date>`, so the job can run again safely.
- **Fraud service is down:** Small purchases continue under the hard limits. Gifts above a set amount and all cash-outs go to review. I would confirm this rule with the product and risk owners.
- **Chargeback:** The wallet takes back what is still available and records the rest in the `debt` account. New currency pays the debt first. The debt blocks gifts and cash-out.
- **Insider risk:** Support staff cannot write balances. Every manual adjustment needs two people and leaves an audit record.
- **What to measure:** Track the amount lost to fraud, the share of good users who were blocked, and the review delay. Accuracy alone misleads, because fraud is rare.

---

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| Stored balance plus ledger | Spend checks are fast | Two records can disagree, so checks are required | Never at this scale |
| Two local steps with an outbox | No lock is held across shards | The credit is visible a little later | If the receiver must see it in the same instant |
| Sharded PostgreSQL | Simple local transactions and known tools | We own routing and shard moves | If a distributed SQL database meets the latency target, it removes much of this work |
| Two-phase commit across shards | Both sides commit together | A failed coordinator leaves rows locked, and hot rows get worse | For rare admin operations only |
| Row lock with a conditional update | Correct under contention | One row has a limited rate | Use sub-accounts for a proven hot spender |
| Pure event sourcing | Full history by design | Every spend needs a fresh projection | If many teams need to rebuild state from events |
| Failing closed when the shard is down | No false spends | Users cannot buy for a short time | Keep it, because a wrong balance is worse |

---

**Failure modes and monitoring:**

| Failure | What the user sees | Response |
|---|---|---|
| The shard primary dies | Writes for that shard fail for a short time | Promote the synchronous replica. Fencing stops the old primary from taking writes. |
| The relay or event log is down | Debits work, and credits arrive late | Outbox rows wait. Alert on the oldest row. |
| Redis is down | Balance reads are slower | Read from replicas, and limit the read rate to protect the shards. |
| The provider sends a webhook twice | Nothing | `topup:<provider_ref>` blocks the second credit. |
| The provider webhook never arrives | The top-up is late | A worker asks the provider about open payments. |
| A new release writes a bad journal | The write is rejected | The zero-sum check aborts the transaction. |

- **Page someone for:** any journal that does not add up to zero, any balance mismatch, and any transfer open for more than 5 minutes.
- **Service goals:** 99.99% of valid transfer requests succeed, p99 is under 200 ms, and p99 credit delay is under 5 seconds.
- **Watch for trends:** Track lock wait time per account, outbox age, decline rate by reason, duplicate-key rate, review queue age and issued currency per hour.
- **Balance cache:** The `available`, `held` and `pending` rows change at different times, so each cached value carries the version of its own row. A writer replaces it only with a higher version, so a late update cannot bring back an old balance.

---

**Follow-ups:**

1. **Timeout after a transfer:** The client repeats the request with the same key and gets the stored answer. If the first try never committed, the retry runs it.
2. **Two devices spend at once:** The conditional update runs under a row lock. The second request sees the lower balance and is declined if it is too small.
3. **Different shards and a crash:** Each step is a local transaction. The outbox keeps the second step alive, and unique journal IDs make repeats harmless.
4. **5,000 purchases per second for one creator:** The creator's row lock breaks first. Buyers do not touch it, and the consumer applies credits in batches of 100.
5. **Why store the balance:** A sum over years of entries is too slow for each spend, and it does not give a row to lock. The stored value solves both problems, and the ledger proves that it is right.
6. **A mismatch in reconciliation:** In the first ten minutes, find how many accounts are affected, freeze the ones with too much, and stop the suspect release. Fix the record later with an adjusting journal.
7. **Chargeback after spending:** Take back the available part and record the rest as debt. Do not take the amount from an honest seller by default, because the policy owner must decide that.
8. **Fraud service down:** Use the hard limits, allow small purchases, and send risky movements to review.
9. **Region failure:** Each owner has one home region that takes writes. A commit waits for a replica in another zone, so a zone loss loses nothing. Copies in another region are asynchronous, so a full region loss can lose the last few seconds. Then I pause spending for those owners and compare the event log before I promote the copy. If the business cannot accept that, commits must wait for a second region and pay its round trip.
10. **New features:** A scheduled transfer (q031) is a durable timer that calls this API with a key made from the schedule ID. A second currency uses the same tables, and an exchange is one journal per currency through a system account. A cash-out moves currency to `held`, calls the payout provider with a fixed reference, and treats a timeout as unknown until the provider answers.
11. **Refund:** A refund is a new transfer in the other direction with the ID `refund:<transfer_id>`, so it can happen only once. Partial refunds need a refund number in the ID and a check that their sum stays within the sale. The refund takes from the seller's pending balance first. The platform returns its fee from the `fees` account. If the seller has too little, policy decides between seller debt and platform cost.
12. **Testing:** Run random transfers with random crashes, repeats and reordering, and check the five rules after every run. Test the SQL on a real database under heavy concurrency. In production, run the reconciliation jobs on test accounts all the time.

**Moving a shard:** Copy one logical partition, follow its changes, and pause its writes briefly. Switch the routing table with a higher epoch, and make the old machine reject requests with the old epoch.

---

**What a strong answer shows at each level:** The report gives no rubric or level, so this table is a coaching estimate.

| Level | Signals |
|---|---|
| IC3 | The design has a ledger, a balance, an idempotency key and one atomic transaction. It prevents overdrafts and explains a retry. |
| IC4 | It also handles two shards with an outbox, sizes the load, finds the hot account and lists useful reconciliation checks. |
| IC5 | It leads the round, gives exact keys and constraints, walks through each crash point, and connects fraud holds to ledger accounts. |
| Staff and above | It also covers region loss with a stated data-loss window, migration, controls on staff access, ownership between teams, and when to buy a database that does more of the work. |

**Common mistakes:** These errors lose the most credit.

- The design checks the balance in one query and subtracts it in another.
- It keeps the idempotency key in a cache, away from the ledger transaction.
- It claims exactly-once delivery and cannot explain a crash after the commit.
- It publishes to the event log and writes to the database as two separate actions.
- It fixes a wrong balance with a direct update.
- It treats fraud as one model call and gives no limit, hold or fallback.

---
