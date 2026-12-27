# x039 answer: Billing system

**Core idea:** The database decides that a charge is owed, and it can record that decision only once. The worker saves an attempt before it calls the PSP, and it treats a missing reply as unknown. A ledger that only grows records every money change, and a daily comparison with the PSP finds what the other checks missed.

**Plan for 60 minutes:** Spend 7 minutes on scope and 4 on numbers. Spend 15 on the data model, because the round is paired with data modeling. Spend 5 on the API and 8 on the diagram. Spend 16 on charge-once logic, plan changes and failed payments. Keep 5 for reconciliation and monitoring.

**First sentence to say:** "Is this billing for member subscriptions or for advertisers? I will assume subscriptions, paid in advance, unless you want the other one."

**Clarify:** Ask these questions, and offer a default for each one.

| Question | Default | Why it matters |
| --- | --- | --- |
| Is it subscriptions or ads? | It is subscriptions. | Ads billing starts from usage events. |
| Do customers pay before or after the period? | They pay before. | Prepaid plans need credits when the plan changes. |
| Who holds the card data? | The PSP holds it. | Card numbers stay out of our systems. |
| Do partners such as app stores also collect money? | A few do. | We must never charge a customer whom a partner charges. |
| When do upgrades and downgrades start? | Upgrades start after payment, and downgrades start at renewal. | This decides when money moves. |
| How long does access last after a failed payment? | It lasts 7 days. | This sets the retry schedule. |
| Which error is worse, a late charge or a double charge? | The double charge is worse. | This lets us pause when the state is unknown. |
| Who owns tax and accounting? | Other teams own them. | We store the tax result and export journal entries. |

**Scale:** These are planning assumptions, and they are not Netflix figures.

- **Normal day:** 300M subscriptions / 31 possible billing days is about 9.7M renewals per day. Over 20 hours (72,000 seconds), that is about 134 per second.
- **Worst day:** On 28 February of a normal year, the customers of days 28, 29, 30 and 31 all renew together. That is 4 x 9.7M = 38.7M renewals, or about 538 per second over 20 hours.
- **With retries:** If 10% of first charges fail and each gets 4 more tries, the upper bound is 1 + 0.1 x 4 = 1.4 attempts per renewal. The worst day then needs about 753 attempts per second.
- **Capacity target:** I provision 1,500 attempts per second, which is about twice the worst day. If the PSP takes 1 second per call, about 1,500 calls are open at once. The PSP must agree to that rate.
- **Recovery:** A 4-hour outage on the worst day leaves 753 x 14,400 = 10.8M attempts waiting. Spare capacity is 1,500 - 753 = 747 per second, so the queue clears in about 4 hours.
- **Storage:** One renewal writes about 4 KB across the invoice, lines, payment, attempts, ledger and events. That gives 300M x 4 KB = 1.2 TB per month, or 14.4 TB per year before replicas. Seven years is about 101 TB, so old partitions move to cheaper storage.
- **Database load:** At 538 renewals per second and about 15 rows each, the peak is about 8,000 row writes per second. I use 64 shards, which gives about 126 rows per second and 225 GB per year for each shard. Storage and repair time drive the shard count here, because the write rate is small.

The numbers show that throughput is modest. Correct money handling is the hard part, so I spend the time there.

**API:** Every write needs an authenticated caller and an `Idempotency-Key` header. The same key with the same body returns the saved result. The same key with another body returns 409.

```text
POST /v1/subscriptions
     {account_id, price_id, payment_method_id}      -> 201 {subscription_id, status, first_invoice_id}

POST /v1/subscriptions/{id}/change-preview
     {new_price_id}                                 -> 200 {quote_id, credit, charge, tax, total,
                                                            effective_at, expires_at}
POST /v1/subscriptions/{id}/changes
     {quote_id}                                     -> 202 {change_id, status: PENDING_PAYMENT}
                                                       409 when the quote is old or the plan has moved

POST /v1/subscriptions/{id}/cancel   {when: PERIOD_END | NOW}  -> 200 {ends_at}
PUT  /v1/accounts/{id}/payment-method   {provider_token}       -> 200, and it triggers a new try
GET  /v1/accounts/{id}/invoices?cursor=...                     -> 200 {items, next_cursor}
POST /v1/payments/{id}/refunds   {amount, reason}              -> 202 {refund_id, status}

POST /v1/provider-events/{provider}   signed callback          -> 200 after it is stored
GET  /internal/entitlements/{account_id}                       -> {plan, access_until, version}
```

The preview matters because the customer must see the same amount that we later charge. The quote stores the price, the change date and the subscription version. The commit fails if any of them moved.

**Data model:** I choose PostgreSQL, split into 64 shards by `account_id`. One local transaction can then change the subscription, the invoice, the ledger and the event together. Constraints also protect money when the code has a bug.

```text
account 1---n payment_method
account 1---n subscription n---1 price n---1 plan
subscription 1---n billing_period 1---1 recurring invoice
subscription 1---n subscription_change 1---0..1 proration invoice
invoice 1---n invoice_line
invoice 1---0..1 payment 1---n payment_attempt
payment 1---n refund
journal 1---n ledger_entry        (one journal per money event)
```

This schema shows the columns that matter. Every table in a shard also carries `account_id`, and time columns hold UTC.

```sql
CREATE TABLE plan (
  plan_id TEXT PRIMARY KEY, name TEXT NOT NULL
);
CREATE TABLE price (                      -- a price row never changes
  price_id TEXT PRIMARY KEY,
  plan_id TEXT NOT NULL REFERENCES plan,
  country TEXT NOT NULL, currency TEXT NOT NULL,
  amount_minor BIGINT NOT NULL CHECK (amount_minor >= 0),
  period_unit TEXT NOT NULL CHECK (period_unit IN ('MONTH','YEAR')),
  valid_from TIMESTAMP NOT NULL, valid_to TIMESTAMP
);
CREATE TABLE account (
  account_id BIGINT PRIMARY KEY, country TEXT NOT NULL,
  currency TEXT NOT NULL, time_zone TEXT NOT NULL,
  default_method_id BIGINT
);
CREATE TABLE payment_method (
  method_id BIGINT PRIMARY KEY,
  account_id BIGINT NOT NULL REFERENCES account,
  provider TEXT NOT NULL, provider_token TEXT NOT NULL,   -- never a card number
  brand TEXT, last4 TEXT, status TEXT NOT NULL
);
CREATE TABLE subscription (
  subscription_id BIGINT PRIMARY KEY,
  account_id BIGINT NOT NULL REFERENCES account,
  price_id TEXT NOT NULL REFERENCES price,
  collected_by TEXT NOT NULL CHECK (collected_by IN ('US','PARTNER')),
  status TEXT NOT NULL CHECK (status IN
    ('INCOMPLETE','ACTIVE','PAST_DUE','ON_HOLD','CANCELED')),
  anchor_day INT NOT NULL CHECK (anchor_day BETWEEN 1 AND 31),
  current_period_no INT NOT NULL,
  next_billing_at TIMESTAMP,
  cancel_at_period_end BOOLEAN NOT NULL DEFAULT FALSE,
  version BIGINT NOT NULL DEFAULT 0
);
CREATE INDEX subscription_due ON subscription (next_billing_at)
  WHERE collected_by = 'US' AND status IN ('ACTIVE','PAST_DUE');
CREATE TABLE billing_period (
  period_id BIGINT PRIMARY KEY,
  account_id BIGINT NOT NULL,
  subscription_id BIGINT NOT NULL REFERENCES subscription,
  period_no INT NOT NULL,
  starts_at TIMESTAMP NOT NULL, ends_at TIMESTAMP NOT NULL,
  CHECK (starts_at < ends_at),
  UNIQUE (subscription_id, period_no),
  UNIQUE (subscription_id, starts_at)
);
CREATE TABLE subscription_change (
  change_id BIGINT PRIMARY KEY,
  account_id BIGINT NOT NULL,
  subscription_id BIGINT NOT NULL REFERENCES subscription,
  from_price_id TEXT NOT NULL, to_price_id TEXT NOT NULL,
  effective_at TIMESTAMP NOT NULL,
  status TEXT NOT NULL CHECK (status IN
    ('PENDING_PAYMENT','SCHEDULED','APPLIED','EXPIRED'))
);
CREATE UNIQUE INDEX one_open_change ON subscription_change (subscription_id)
  WHERE status IN ('PENDING_PAYMENT','SCHEDULED');
CREATE TABLE invoice (
  invoice_id BIGINT PRIMARY KEY,
  account_id BIGINT NOT NULL,
  subscription_id BIGINT NOT NULL REFERENCES subscription,
  period_id BIGINT NOT NULL REFERENCES billing_period,
  change_id BIGINT REFERENCES subscription_change,
  kind TEXT NOT NULL CHECK (kind IN ('RECURRING','PRORATION')),
  status TEXT NOT NULL CHECK (status IN ('OPEN','PAID','VOID','UNCOLLECTIBLE')),
  currency TEXT NOT NULL,
  subtotal_minor BIGINT NOT NULL, tax_minor BIGINT NOT NULL,
  total_minor BIGINT NOT NULL CHECK (total_minor = subtotal_minor + tax_minor),
  issued_at TIMESTAMP NOT NULL,
  CHECK ((kind = 'PRORATION') = (change_id IS NOT NULL))
);
CREATE UNIQUE INDEX one_recurring_invoice ON invoice (period_id)
  WHERE kind = 'RECURRING';
CREATE UNIQUE INDEX one_invoice_per_change ON invoice (change_id)
  WHERE kind = 'PRORATION';
CREATE TABLE invoice_line (
  invoice_id BIGINT NOT NULL REFERENCES invoice, line_no INT NOT NULL,
  description TEXT NOT NULL, price_id TEXT,
  service_from TIMESTAMP, service_to TIMESTAMP,
  amount_minor BIGINT NOT NULL,             -- a credit line is negative
  PRIMARY KEY (invoice_id, line_no)
);
CREATE TABLE payment (                      -- the intent to collect one invoice
  payment_id BIGINT PRIMARY KEY,
  account_id BIGINT NOT NULL,
  invoice_id BIGINT NOT NULL UNIQUE REFERENCES invoice,
  amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
  refunded_minor BIGINT NOT NULL DEFAULT 0,
  status TEXT NOT NULL CHECK (status IN ('PENDING','SUCCEEDED','FAILED','CANCELED')),
  next_attempt_at TIMESTAMP,
  CHECK (refunded_minor BETWEEN 0 AND amount_minor)
);
CREATE TABLE payment_attempt (
  attempt_id TEXT PRIMARY KEY,              -- also the key that we send to the PSP
  account_id BIGINT NOT NULL,
  payment_id BIGINT NOT NULL REFERENCES payment,
  attempt_no INT NOT NULL, method_id BIGINT NOT NULL, provider TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('SENDING','UNKNOWN','SUCCEEDED','DECLINED')),
  provider_ref TEXT, decline_code TEXT, lease_until TIMESTAMP,
  UNIQUE (payment_id, attempt_no),
  UNIQUE (provider, provider_ref)
);
CREATE UNIQUE INDEX one_live_attempt ON payment_attempt (payment_id)
  WHERE status IN ('SENDING','UNKNOWN','SUCCEEDED');
CREATE TABLE refund (
  refund_id TEXT PRIMARY KEY, account_id BIGINT NOT NULL,
  payment_id BIGINT NOT NULL REFERENCES payment,
  amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
  reason TEXT NOT NULL, requested_by TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('PENDING','SUCCEEDED','FAILED'))
);
CREATE TABLE journal (
  journal_id BIGINT PRIMARY KEY, account_id BIGINT NOT NULL,
  event_type TEXT NOT NULL, event_ref TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL,
  UNIQUE (event_type, event_ref)            -- one event is booked once
);
CREATE TABLE ledger_entry (                 -- insert only
  journal_id BIGINT NOT NULL REFERENCES journal, entry_no INT NOT NULL,
  ledger_account TEXT NOT NULL, currency TEXT NOT NULL,
  amount_minor BIGINT NOT NULL,             -- debit is positive, credit is negative
  PRIMARY KEY (journal_id, entry_no)
);
CREATE TABLE provider_event (
  provider TEXT NOT NULL, event_id TEXT NOT NULL,
  payload TEXT NOT NULL, received_at TIMESTAMP NOT NULL, processed_at TIMESTAMP,
  PRIMARY KEY (provider, event_id)
);
CREATE TABLE idempotency_key (
  account_id BIGINT NOT NULL, idem_key TEXT NOT NULL,
  request_hash TEXT NOT NULL, response TEXT, expires_at TIMESTAMP NOT NULL,
  PRIMARY KEY (account_id, idem_key)
);
CREATE TABLE outbox (
  event_id BIGINT PRIMARY KEY, account_id BIGINT NOT NULL,
  topic TEXT NOT NULL, payload TEXT NOT NULL, published_at TIMESTAMP
);
```

These choices deserve a sentence each in the interview:

- **Prices are rows that never change:** A subscription points to a price, so an old invoice always shows what the customer agreed to.
- **An invoice, a payment and an attempt are three things:** The invoice says what is owed. The payment is the intent to collect it. The attempt is one call to the PSP.
- **The billing period has its own row:** The unique pair of subscription and period number is the rule that stops a second renewal.
- **The invoice copies its amounts:** A final invoice is never edited. A correction is a new record.
- **The refund total sits on the payment row:** A refund locks that row, adds its amount and passes the check. Two agents cannot return more than was paid. If the PSP rejects the refund, the same transaction that marks it FAILED subtracts the amount again.
- **A zero invoice needs no payment:** A free period or a full credit marks the invoice PAID in the same transaction, and no payment row is created.
- **Plans and prices are copied to every shard:** They are small and change rarely.
- **Attempt ids contain the shard number:** A provider callback can then go straight to the right shard.

The two most common queries are the due scan and the invoice history.

```sql
-- Each scheduler worker claims a small batch on its shard.
SELECT subscription_id FROM subscription
WHERE collected_by = 'US' AND status IN ('ACTIVE','PAST_DUE')
  AND next_billing_at <= now()
ORDER BY next_billing_at LIMIT 100 FOR UPDATE SKIP LOCKED;

-- The history page needs an index on invoice (account_id, issued_at DESC, invoice_id DESC).
SELECT * FROM invoice
WHERE account_id = :a AND (issued_at, invoice_id) < (:t, :id)
ORDER BY issued_at DESC, invoice_id DESC LIMIT 20;
```

**Architecture:** The database transaction is the center. Everything that talks to the outside world runs after a commit.

```text
 member app / support tool                         PSP
          |                                      ^     |
          v                                      |     | signed callbacks
   +--------------+     +------------------+     |     v
   | Billing API  |     | Renewal          |     |  +----------------+
   | quotes, plan |     | scheduler, one   |     |  | Callback       |
   | change,      |     | per shard        |     |  | receiver       |
   | cancel       |     +--------+---------+     |  +-------+--------+
   +------+-------+              |               |          |
          |      one local transaction           |          | store, then apply
          v                      v               |          v
   +---------------------------------------------+----------------------+
   |  PostgreSQL, 64 shards by account_id                               |
   |  subscription | period | invoice | payment | attempt | ledger      |
   |  outbox                                                            |
   +----+-----------------------------+----------------------------+----+
        | outbox relay                | due payments               | daily snapshot
        v                             v                            v
   +----------+               +----------------+          +------------------+
   | Event    |               | Payment workers|--> PSP   | Reconciliation   |
   | log      |               | rate limited   |          | PSP report, bank |
   +--+--+--+-+               +----------------+          | deposit, ledger  |
      |  |  |                                             +--------+---------+
      |  |  +--> email and in-app notices                          |
      |  +-----> finance warehouse                                 v
      +--------> entitlement view (read by playback)       review queue
```

**Renewal path:**

1. The scheduler claims a due subscription and locks its row.
2. It checks the status and the cancel flag again, because they may have changed.
3. In one transaction, it inserts the next period, the invoice, the lines, the payment and the journal. It also adds an outbox event and moves `next_billing_at` forward.
4. A payment worker claims the payment, inserts an attempt in state SENDING, and commits.
5. The worker calls the PSP with `attempt_id` as the idempotency key.
6. The result handler updates the attempt, the payment, the invoice and the ledger in one transaction.
7. The outbox relay publishes the event, and the entitlement view extends the access date.

Tax comes from another service, so the scheduler must not wait for it inside the transaction. A small job fetches the tax amount a day before renewal and stores it as a draft. The transaction uses the draft only if the price and address still match. Otherwise the job fetches it again first.

**Deep dives:**

**1. Charge once per period:** A single mechanism is not enough, so each layer covers one kind of repeat.

| Repeat | Protection |
| --- | --- |
| The renewal job runs twice. | The second insert breaks the unique `(subscription_id, period_no)` rule and rolls back. |
| Two workers take the same payment. | `one_live_attempt` allows only one attempt that is open or successful. |
| The reply from the PSP is lost. | The worker repeats the call with the same `attempt_id`, and the PSP returns the first result. |
| The callback arrives twice, or before the reply. | `provider_event` stores each event once, and the update applies only from an open state. |
| The client presses the button twice. | `idempotency_key` returns the saved response. |
| All of these fail. | Reconciliation finds two PSP charges for one payment and refunds one of them. |

Exactly-once delivery over a network is not possible to promise. The honest claim is that we may call the PSP many times, but one key leads to one money movement. That claim depends on the PSP honoring its keys.

The result handler is the same function for a direct reply, a callback and a status check.

```python
def apply_result(tx, attempt_id, outcome, provider_ref, decline_code=None):
    pay = tx.lock_payment_of(attempt_id)           # always lock the payment first
    att = tx.get_attempt(attempt_id)
    if att.status in ("SUCCEEDED", "DECLINED"):
        if att.status != outcome:
            tx.open_review_case(att, outcome)      # never flip a final state silently
        return
    tx.update_attempt(attempt_id, outcome, provider_ref, decline_code)
    if outcome == "DECLINED":
        tx.schedule_next_try_or_fail(pay, decline_code)
        return
    tx.mark_payment_succeeded(pay)
    tx.book_journal("PAYMENT_SUCCEEDED", attempt_id, pay)
    if tx.invoice_status(pay.invoice_id) == "OPEN":
        tx.mark_invoice_paid(pay.invoice_id)       # also applies a pending upgrade
    else:
        tx.request_refund(pay, reason="paid after void")
    tx.add_outbox("payment.succeeded", pay)
```

**2. A crash around the PSP call:** The attempt row has a lease. When the lease ends without a result, a sweeper marks the attempt UNKNOWN. It asks the PSP for the status of that `attempt_id`.

- If the PSP reports a result, the sweeper applies it.
- If the PSP has no record, the sweeper sends the same request again with the same key.
- PSP keys can expire, so ask how long they last. After that time, only a status check or the daily report may settle the attempt.
- No new attempt starts while the old one is UNKNOWN. The customer keeps access during this wait, because the delay is our problem.

**3. The renewal date:** Store `anchor_day`, and compute each date from it. The renewal day is the smaller of the anchor and the last day of the month. A start on 31 January gives 28 February, 31 March and 30 April. If you add one month to the previous date, February moves the customer to the 28th forever.

The local midnight of the account's time zone is converted to UTC and stored. Renewals are then spread over the day with a stable hash of the account id, so midnight does not create a spike. The paid access date includes this delay, so nobody loses access while waiting.

**4. Plan changes:** The upgrade example works as follows. The old price is 1000, the new price is 2000, and 20 of 30 days remain.

```text
credit for unused old plan   = round(1000 x 20 / 30) =  667
charge for new plan          = round(2000 x 20 / 30) = 1333
subtotal                     = 1333 - 667            =  666
tax at 8%                    = round(666 x 0.08)     =   53
customer pays now                                    =  719
```

- The API creates a `subscription_change` in state PENDING_PAYMENT and a PRORATION invoice in one transaction.
- When the payment succeeds, the same transaction moves the subscription to the new price.
- When the payment fails, the change expires, its invoice is voided, and the old plan stays. A failed upgrade must never remove access that is already paid.
- The retry schedule in deep dive 5 does not apply to an upgrade. One clear decline ends the change, and the subscription stays ACTIVE.
- A PENDING_PAYMENT change also expires at the next renewal, so an old quote cannot apply to a new period. If its payment succeeds later, the result handler finds a void invoice and refunds it.
- A downgrade is a SCHEDULED change. The renewal transaction applies it before it picks the price.
- A second change in the same period uses the plan that is active now. The credit can never be larger than what was charged for the remaining days.

**5. Failed payments:** The industry name for this process is dunning. The decline code picks the next step.

| Decline type | Example | Action |
| --- | --- | --- |
| Temporary | The bank balance is too low. | Try again on days 1, 3, 5 and 7. |
| Permanent | The card is reported stolen. | Do not retry. Ask for a new card. |
| Needs the customer | The bank wants a confirmation. | Send a link, and pause the retries. |
| PSP fault | The PSP returns an error. | Check the status first, and do not count it as a customer failure. |

The states move from ACTIVE to PAST_DUE at the first failure of a renewal invoice. After the day 7 try fails, the subscription becomes ON_HOLD and access stops. The unpaid invoice is voided, and a reversing journal clears its receivable. If the customer returns later, a new period starts on that day with a new anchor. The customer then does not pay for days without service. A new payment method triggers a try at once. Card networks limit repeated tries, so the schedule is configuration that the payments team owns.

**6. Ledger and audit trail:** Each money event writes one journal, and its entries must add up to zero. A database trigger or the only write procedure checks this at commit. Debits are positive here. This is the life of one 1080 invoice with an example PSP fee of 31.

| Event | Entries |
| --- | --- |
| Invoice issued | receivable +1080, deferred revenue -1000, tax payable -80 |
| Payment succeeded | PSP clearing +1080, receivable -1080 |
| PSP pays the bank | cash +1049, processing fee +31, PSP clearing -1080 |
| Service delivered over the period | deferred revenue +1000, revenue -1000 |
| Refund for 20 unused days (instead of delivering them) | deferred revenue +667, tax payable +53, PSP clearing -720 |

- Nobody updates or deletes an entry. A mistake is fixed with a reversing journal and a new one.
- The database role of the service has insert and select rights only on the ledger tables.
- Revenue is booked per day for groups of country, plan and period start. One row per customer per day would add 300M rows a day for no benefit.
- An operator action also stores who did it, why, and who approved it.
- The finance team must confirm these accounts, because accounting rules are their decision.

**7. Reconciliation:** Each day, a batch job joins three sources: our attempts and refunds, the PSP report, and the bank deposits. It joins on `attempt_id` or `refund_id`, and then on the payout id.

| Finding | Likely cause | Repair |
| --- | --- | --- |
| The PSP has a charge, and our attempt is UNKNOWN. | We lost the reply. | Run `apply_result` with SUCCEEDED. |
| We have a success, and the PSP has none. | The report is late, or we have a bug. | Wait one cycle, then open a case. |
| The PSP has two charges for one payment. | A key expired or was ignored. | Refund one, and stop that code path. |
| The amounts differ. | There is a currency or fee error. | Open a case, and do not change the ledger by hand. |
| The clearing account does not return to zero. | A payout is missing or late. | Escalate with the list of open items. |

Safe cases are repaired by code. A person reviews every other case.

**8. Access for playback:** Playback must not call the billing database. Billing publishes events, and an entitlement service keeps the plan, `access_until` and a version for each account. An update applies only if its version is higher, so an old event cannot overwrite a new one. If billing is down, the view still answers, and access lasts until the stored date plus the grace period.

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
| --- | --- | --- | --- |
| Sharded PostgreSQL | It gives transactions and constraints for each account. | Work across shards needs the warehouse. | I would pick a distributed SQL database if the company already runs one well. |
| Shard by account | All money rows of a customer are together. | A merchant-wide total is slower. | I would keep it, because reports can run elsewhere. |
| Outbox and events | A commit and its event cannot disagree. | Readers lag by seconds and may see repeats. | A single small service could skip the event log. |
| Database state plus workers | It has few parts and is easy to query. | We write the timers and leases ourselves. | A durable workflow engine helps when the retry steps grow in number. |
| Pause on UNKNOWN | It prevents a second charge. | Some money arrives late. | I would not change it for cards. |
| Upgrade after payment | We never give away the higher plan. | The customer waits for the bank. | I could grant it at once for small amounts. |
| Own billing logic | It fits our pricing, scale and partners. | The team must maintain it. | A small company should buy a billing product. |

**Failure modes and monitoring:**

| Failure | Effect | Response |
| --- | --- | --- |
| The PSP is down. | Attempts pile up. | Open a circuit breaker, keep access, and drain slowly after recovery. |
| A database primary fails. | One shard stops for a short time. | Fail over to a synchronous replica, so no committed charge is lost. |
| The scheduler stops. | Renewals are late. | The due index still holds them, so any worker can continue. |
| A bad price or tax setting ships. | Many invoices are wrong. | Start with a small group, compare totals, and use a stop switch. |
| The event relay stops. | Access data grows old. | Alert on lag, then replay from the outbox. |
| Callbacks stop. | Slow results stay UNKNOWN. | The sweeper checks the PSP directly. |
| A forged callback arrives. | An invoice could look paid. | Check the signature, the amount and the currency before any update. |

These metrics matter most:

- **Money safety:** Watch periods with two successful charges, journals that do not add to zero, and the value of open mismatches. The target for the first two is zero, and any case pages the team.
- **Progress:** Watch the age of the oldest due renewal, the UNKNOWN count by age, and the queue length per PSP.
- **Business health:** Watch the first-try success rate by PSP, country and card brand. Watch the share of failed payments that later succeed.
- **Before each large run:** Compare the expected invoice count and total with the last cycle. Stop the run if the change is larger than a set limit.

Access control is part of the design. The PSP token is encrypted, logs never contain it, and large refunds need a second approver.

**Follow-ups:**

1. **Proof of one charge per period:** One period row exists per subscription and number. One recurring invoice exists per period, one payment per invoice, and one live or successful attempt per payment. Each step is a unique constraint. The last step relies on the PSP key, and reconciliation checks that promise daily.
2. **Crash after the PSP takes the money:** The attempt was saved before the call. The sweeper finds the ended lease, asks the PSP with the same id, and applies the success once.
3. **Price increase:** Insert a new price row and schedule a change for each subscription at its first renewal after the notice period. Record that the notice was sent. Roll out by country, and leave the current period alone.
4. **Cancel during renewal:** Both actions lock the subscription row, so one goes first. If the cancel wins, the renewal sees the flag and creates no invoice. If the renewal wins, the cancel applies to the end of the new period. The policy team can also choose an automatic refund within a short window.
5. **A second PSP:** Put a common adapter in front of both, and choose the PSP per attempt. Switch only after a clear decline or an error that proves no charge happened. An UNKNOWN attempt stays with its first PSP. Card tokens may belong to one PSP, so plan for tokens that both can use.
6. **Dates:** Compute from the anchor day, use the account's time zone, and store UTC. Test 29, 30 and 31 as anchors, leap years, and clock changes. A yearly plan that starts on 29 February renews on 28 February in normal years.
7. **Mismatch:** Use the table in the seventh deep dive. Code repairs lost replies, and people handle the rest with reversing journals.
8. **Wrong final invoice:** Do not edit it. Issue a credit note that points to it, book a reversing journal, and issue a new invoice if needed. My schema would add a `credit_note` table for this step.
9. **Ads billing:** Usage replaces the fixed price. A stream job removes duplicate impressions and writes hourly totals per campaign. A monthly invoice reads a closed set of totals, and late events become an adjustment on the next invoice. Budgets and credit limits need a fast counter in ad serving. The invoice, payment, ledger and reconciliation parts stay the same.
10. **Migration:** Run the new system in shadow mode, where it computes invoices and never charges. Compare every amount with the old system for at least one full cycle. Then move accounts in small groups right after a renewal. One owner flag per account decides which system may charge it. Rolling back means changing that flag before the next renewal.

**Partner billing in brief:** `collected_by = 'PARTNER'` keeps these customers out of the due index. The partner's signed reports extend the access date, and a separate reconciliation checks the partner's payout.

**What a strong answer shows at each level:** The reports name no level and no rubric, so this table is a coaching estimate.

| Level | What to show |
| --- | --- |
| Mid level | The tables are correct, the invoice and payment are separate, and a retry uses an idempotency key. |
| Senior | Constraints enforce one charge per period. The candidate handles UNKNOWN results, proration, failed payments and the outbox without being asked. |
| Staff | The candidate adds the ledger, three-way reconciliation, migration, a stop switch for bad runs, and clear ownership with finance and tax. The scope and the trade-offs are stated early. |

**Common mistakes:** These errors lose the most credit.

- The candidate draws services for 30 minutes and leaves the tables for the end.
- The candidate stores money as a floating point number.
- The candidate uses a new PSP key after a timeout.
- The candidate edits a paid invoice or deletes a ledger row.
- The candidate promises exactly-once delivery and does not name the assumption.
- The candidate stays silent about a missing part. Netflix reports say that interviewers may notice a gap and not mention it.
