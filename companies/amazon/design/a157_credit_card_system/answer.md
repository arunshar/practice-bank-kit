# a157 answer: Object-oriented credit card system

The source is one short summary, so all numbers and rules here are the assumptions listed in `question.md`. The core idea is that one account object owns the credit limit. Every change to money goes through that account, one change at a time.

**Plan for 45 minutes:** Spend 5 minutes on questions, 10 on classes and states, 15 on authorization and capture, 10 on repayment and statements, and 5 on extensions. If behavioral questions come first, shorten the statement part and keep authorization.

**Clarify:**

Ask these questions first, and state a default for each one.

1. Are we the issuer, or are we the merchant's payment processor? I assume the issuer.
2. Does a swipe charge the account at once, or does it place a hold that is captured later? I assume a hold and a capture.
3. Can several cards share one credit limit? I assume yes, so the limit lives on the account.
4. Which business rules matter? I propose card status, card expiry, account status and available credit.
5. Does the statement need interest and late fees? I put both behind a policy interface and start with one simple rule for each.
6. Do you want class code in memory, or storage and services as well? I start with classes, then show how they map to a database.

The design protects four invariants:

- An authorization is approved only if `limit - posted balance - open holds` covers its amount.
- A retried request changes money at most once.
- The posted balance always equals the sum of the account's ledger entries.
- Each ledger entry appears on at most one statement, and an issued statement never changes.

**Scale:**

The prompt asks for a light design. This arithmetic checks whether one relational database is enough.

| Quantity | Arithmetic | Result |
|---|---|---|
| Purchases per month | 1,000,000 accounts x 30 | 30 million |
| Average purchase rate | 30,000,000 / 30 days / 86,400 s | about 11.6 per second |
| Peak purchase rate | 11.6 x 10 (assumed peak factor) | about 116 per second |
| Peak money transactions | 116 x 2 (authorize and capture) | about 232 per second |
| New data per month | 30 million x about 1 KB per purchase | about 30 GB |
| New data per year with indexes | 30 GB x 12 x 2 | about 720 GB |
| Statements per day | 1,000,000 / 28 cycle days | about 35,700 |
| Statement run time | 35,700 x 20 ms / 10 workers | about 71 seconds |

One primary database with a standby can handle this load. The accounts are independent of each other, so the system can later be split by `account_id`. One busy account is the only real hot spot, and a person rarely swipes many times in one second.

**API:**

Every call that moves money carries an idempotency key, which is a unique ID that the caller repeats on a retry.

| Call | Main inputs | Result |
|---|---|---|
| `POST /accounts/{id}/cards` | cardholder, key | card ID, last four digits, status `ISSUED` |
| `POST /cards/{id}/activate`, `/freeze`, `/close` | key | new card status |
| `POST /authorizations` | card token, amount, currency, merchant, key | `APPROVED` with an ID, or `DECLINED` with a reason |
| `POST /authorizations/{id}/capture` | amount, key | ledger entry ID |
| `POST /authorizations/{id}/void` | key | status `VOIDED` |
| `POST /accounts/{id}/payments` | amount, bank reference, key | new balance and available credit |
| `GET /accounts/{id}` | none | limit, balance, holds, available credit |
| `GET /accounts/{id}/statements?month=2026-11` | month | the stored statement |

- A decline is a normal business result, so it returns a success status code with a reason. The reasons include `CARD_NOT_ACTIVE`, `CARD_EXPIRED`, `ACCOUNT_NOT_OPEN` and `INSUFFICIENT_CREDIT`.
- The same key with the same body returns the first result. The same key with a different body returns a conflict error.
- Customers can see only their own accounts. Only the network gateway can call authorize, capture and void.

**Data model:**

The main classes are small, and each has one job.

| Class | Job |
|---|---|
| `Customer` | It holds the identity and owns accounts. |
| `Account` | It holds the limit, posted balance, held amount and status. It protects the credit invariant. |
| `Card` | It is a way to reach an account. It holds the token, last four digits, expiry and status. |
| `Authorization` | It is one hold with an amount, a status and an expiry time. |
| `LedgerEntry` | It is one posted change that never gets edited. Its type is purchase, payment, refund, fee or interest. |
| `Statement` | It is a stored snapshot of one billing cycle. |
| `AuthorizationRule` | It is an interface that returns a decline reason or nothing. |
| `InterestPolicy`, `FeePolicy`, `MinimumPaymentPolicy` | They are interfaces for rules that differ between card products. |

A customer has many accounts, and an account has many cards. A replacement card is a new `Card` on the same account, so the balance does not move.

```
Card:           PENDING -> ISSUED -> ACTIVE <-> FROZEN
                any state -> CLOSED (final)

Authorization:  APPROVED -> CAPTURED
                         -> VOIDED
                         -> EXPIRED
                DECLINED is final from the start
```

The database tables follow the classes.

```sql
account(id PK, customer_id, currency, limit_cents, posted_cents, held_cents,
        status, cycle_day, CHECK (held_cents >= 0))
card(id PK, account_id FK, token UNIQUE, last4, expires_on, status)
authorization_hold(id PK, account_id FK, card_id FK, amount_cents, merchant,
        status, reason, created_at, expires_at)
    INDEX (status, expires_at)
ledger_entry(id PK, account_id FK, type, amount_cents, authorization_id,
        for_statement_id, bank_reference UNIQUE, posted_at)
    INDEX (account_id, posted_at)
    UNIQUE (authorization_id) WHERE type = 'PURCHASE'
    UNIQUE (for_statement_id) WHERE type = 'LATE_FEE'
statement(id PK, account_id FK, cycle_end, opening_cents, closing_cents,
        minimum_due_cents, due_on, UNIQUE (account_id, cycle_end))
statement_line(entry_id PK, statement_id FK)
idempotency(account_id, operation, key, request_hash, response,
        PRIMARY KEY (account_id, operation, key))
outbox(id PK, account_id, message, created_at, sent_at)
```

- A positive ledger amount raises the debt. Purchases, fees and interest are positive, while payments and refunds are negative.
- `posted_cents` is a stored copy of the ledger sum, and it makes authorization fast. The same transaction updates the copy and the ledger.
- `statement_line` uses the entry ID as its primary key, so the database itself refuses to bill an entry twice.
- The table has no check that debt stays under the limit, because interest and fees can push the balance over it.

**Architecture:**

```
 card network gateway        customer app         daily scheduler
          |                       |                      |
          v                       v                      v
 +-------------------+   +----------------+   +--------------------+
 | Authorization     |   | Card and       |   | Billing worker     |
 | service           |   | Payment service|   | close, fee, expiry |
 | rules -> hold     |   | issue, repay   |   | one account a time |
 +---------+---------+   +-------+--------+   +---------+----------+
           |                     |     \                |
           |                     |      v               |
           |                     |   card number vault  |
           v                     v                      v
      +-----------------------------------------------------+
      | relational database: account row lock, holds,       |
      | ledger, statements, idempotency keys, outbox        |
      +--------------------------+--------------------------+
                                 v
                    outbox sender -> email, push
```

The three services are modules in one deployable program at this scale. They share the `Account` rules, so splitting them early would add network failures and give little benefit.

This sketch shows the core classes in memory. A lock on each account plays the role of the database row lock. The sketch leaves out card activation, the card vault, refunds, voids, hold expiry, late fees and permission checks. The caller passes in the interest and the unpaid earlier minimum.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from itertools import count
from threading import RLock

def round_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))

@dataclass
class Card:
    id: int
    account: "Account"
    expires_on: date
    status: str = "ISSUED"

@dataclass
class Hold:
    id: int
    amount: int
    status: str
    reason: str | None = None

@dataclass(frozen=True)
class Entry:
    kind: str
    amount: int          # positive raises the debt
    posted_on: date

@dataclass(frozen=True)
class Statement:
    cycle_end: date
    opening: int
    closing: int
    minimum_due: int
    entries: tuple[Entry, ...]

@dataclass
class Account:
    limit: int
    status: str = "OPEN"
    posted: int = 0
    held: int = 0
    entries: list[Entry] = field(default_factory=list)
    billed: int = 0      # how many entries are already on a statement
    statements: list[Statement] = field(default_factory=list)
    results: dict = field(default_factory=dict)
    lock: RLock = field(default_factory=RLock)

    @property
    def available(self) -> int:
        return self.limit - self.posted - self.held

    def post(self, entry: Entry) -> None:
        self.entries.append(entry)
        self.posted += entry.amount

class AuthorizationRule(ABC):
    @abstractmethod
    def check(self, card: Card, amount: int, today: date) -> str | None:
        """Return a decline reason, or None when the rule passes."""

class CardUsable(AuthorizationRule):
    def check(self, card, amount, today):
        if card.status != "ACTIVE":
            return "CARD_NOT_ACTIVE"
        return "CARD_EXPIRED" if today > card.expires_on else None

class AccountOpen(AuthorizationRule):
    def check(self, card, amount, today):
        return None if card.account.status == "OPEN" else "ACCOUNT_NOT_OPEN"

class EnoughCredit(AuthorizationRule):
    def check(self, card, amount, today):
        return None if amount <= card.account.available else "INSUFFICIENT_CREDIT"

class CreditCardService:
    def __init__(self, rules: list[AuthorizationRule]):
        self.rules = rules
        self.ids = count(1)
        self.holds: dict[int, tuple[Account, Hold]] = {}

    def issue_card(self, account: Account, expires_on: date) -> Card:
        if account.status != "OPEN":
            raise ValueError("account is not open")
        return Card(next(self.ids), account, expires_on)

    def _once(self, account, operation, key, request, action):
        """Run action once per key, while holding the account lock."""
        with account.lock:
            saved = account.results.get((operation, key))
            if saved is None:
                saved = (request, action())
                account.results[(operation, key)] = saved
            elif saved[0] != request:
                raise ValueError("key reused with a different request")
            return saved[1]

    def authorize(self, card: Card, amount: int, key: str, today: date) -> Hold:
        if amount <= 0:
            raise ValueError("amount must be positive")

        def action():
            for rule in self.rules:
                reason = rule.check(card, amount, today)
                if reason:
                    return Hold(next(self.ids), amount, "DECLINED", reason)
            hold = Hold(next(self.ids), amount, "APPROVED")
            card.account.held += amount
            self.holds[hold.id] = (card.account, hold)
            return hold

        return self._once(card.account, "authorize", key, (card.id, amount), action)

    def capture(self, hold_id: int, amount: int, key: str, today: date) -> Entry:
        account, hold = self.holds[hold_id]

        def action():
            if hold.status != "APPROVED" or not 0 < amount <= hold.amount:
                raise ValueError("cannot capture this hold")
            hold.status = "CAPTURED"
            account.held -= hold.amount      # release the whole hold
            entry = Entry("PURCHASE", amount, today)
            account.post(entry)
            return entry

        return self._once(account, "capture", key, (hold_id, amount), action)

    def repay(self, account: Account, amount: int, key: str, today: date) -> Entry:
        if amount <= 0:
            raise ValueError("amount must be positive")

        def action():
            entry = Entry("PAYMENT", -amount, today)
            account.post(entry)
            return entry

        return self._once(account, "repay", key, amount, action)

    def close_cycle(self, account: Account, cycle_end: date,
                    interest: int = 0, past_due: int = 0) -> Statement:
        """Assumes this runs before any entry of the next cycle is posted."""
        with account.lock:
            for old in account.statements:
                if old.cycle_end == cycle_end:
                    return old               # a rerun is harmless
            if interest:
                account.post(Entry("INTEREST", interest, cycle_end))
            lines = tuple(account.entries[account.billed:])
            opening = account.statements[-1].closing if account.statements else 0
            closing = opening + sum(e.amount for e in lines)
            percent = round_cents(Decimal(closing) * 2 / 100)
            minimum = min(max(closing, 0), max(2500, percent) + past_due)
            statement = Statement(cycle_end, opening, closing, minimum, lines)
            account.billed = len(account.entries)
            account.statements.append(statement)
            return statement
```

**Worked example:** The numbers are made up, and the account starts with a limit of 1,000.00.

| Step | Result | Posted | Held | Available |
|---|---|---|---|---|
| Authorize 600.00 | approved | 0.00 | 600.00 | 400.00 |
| Authorize 500.00 | declined, `INSUFFICIENT_CREDIT` | 0.00 | 600.00 | 400.00 |
| Capture 580.00 of the first hold | the unused 20.00 is released | 580.00 | 0.00 | 420.00 |
| Repay 200.00 | accepted | 380.00 | 0.00 | 620.00 |
| Repeat the repayment with the same key | same result, no change | 380.00 | 0.00 | 620.00 |
| Close cycle 1 | balance 380.00, minimum 25.00 | 380.00 | 0.00 | 620.00 |
| Miss the due date | late fee of 30.00 | 410.00 | 0.00 | 590.00 |
| Close a 30-day cycle 2 | interest 7.50, balance 417.50 | 417.50 | 0.00 | 582.50 |

The interest is 380.00 x 0.24 / 365 x 30 = 7.4959, which rounds to 7.50. The late fee stays out of the interest base. The second minimum is 25.00 plus the unpaid 25.00, so it is 50.00.

**Deep dives:**

**1. Authorization under concurrency:** Two swipes of 600.00 on a limit of 1,000.00 can both read 1,000.00 of available credit. Both would pass if the check and the update were separate steps. The database version runs one short transaction:

1. Read the card by its token to find the account ID.
2. Lock the account row with `SELECT ... FOR UPDATE`.
3. Look up the idempotency key. If it exists, compare the request hash and return the saved response.
4. Read the card again, because its status may have changed before the lock.
5. Run the rules in order. The cheap status rules run first, and the credit rule runs last.
6. Insert the authorization. If it is approved, add the amount to `held_cents`.
7. Save the response under the key, and commit.

The second card read must see the latest committed status, so the transaction uses the `READ COMMITTED` level. Under PostgreSQL's `REPEATABLE READ`, step 4 could return the old status from the snapshot taken in step 1.

The transaction makes no network call while it holds the lock. Freezing a card takes the same account lock, so a swipe that starts after the freeze commits is always declined. A capture for an older approved hold still posts, because the issuer already promised that money.

**2. Retries and unclear results:** A gateway can time out after our commit. It then retries with the same key and gets the same answer. A saved decline also stays a decline for that key, so a new attempt by the customer needs a new key. Capture has a second guard, because the status must be `APPROVED` and the unique index allows one purchase entry per authorization.

**3. Hold expiry:** A worker finds approved holds whose `expires_at` has passed. It locks the account, checks the status again, marks the hold `EXPIRED` and lowers `held_cents`. A capture and an expiry can race, but both need the same lock. The first one wins, and the second one sees a status that is no longer `APPROVED`. The capture must also check `expires_at`, so a slow worker does not extend a hold.

**4. Repayment:** The bank reference is unique, so one bank transfer cannot count twice even if the caller changes the key. The entry lowers the posted balance and restores available credit at once. If the bank later returns the payment, the system posts an opposite entry. It never deletes the first one.

**5. Statement generation:** The job must not miss an entry or bill it twice.

1. After the cutoff time, the scheduler creates one task per account whose cycle ended.
2. The worker locks the account row. This waits for any money transaction that is still running.
3. It returns early if a statement exists for `(account_id, cycle_end)`.
4. It selects entries with `posted_at` before the cutoff and no `statement_line` row.
5. It calculates interest, and posts it as an entry of its own.
6. It inserts the statement, one line per entry including the interest, and an outbox row for the email.

The `posted_at` time must be read from the database clock after the lock is taken. A transaction start time could fall before the cutoff even though the entry commits after the statement closes. A late job is safe, because purchases made after the cutoff wait for the next cycle. The in-memory sketch does not filter by the cutoff, and its docstring says so.

Statements close in order for each account, because each opening balance is the previous closing balance. Open holds are not on the statement, since they are not yet charges.

**6. Rules that can grow:** A new check, such as a daily limit, is a new `AuthorizationRule` in the list. This is the Strategy pattern for one rule and a chain for the whole list. Card products choose their interest, fee and minimum policies in the same way. Do not add a rule engine or a rule language until non-engineers need to edit rules.

**7. Card data safety:** The full card number goes only to a vault service. The core tables keep a token and the last four digits, which keeps most of the system away from the raw number. Logs must never contain the number or the security code. Issuance first saves the card row as pending, then calls the vault with the card ID as the key, and then sets `ISSUED`. A retry can finish a half-done issuance without creating a second number.

**Trade-offs:**

| Choice | Benefit | Cost | When to change |
|---|---|---|---|
| Limit on the account | Several cards share one correct limit | Every swipe needs a card lookup first | Add an optional limit per card for family members |
| Row lock per account | It is simple, and it is correct for a check followed by an update | Requests for one account wait in line | Use a conditional update if lock waits grow |
| Stored balance plus ledger | Authorization reads one row | The two copies can disagree after a bug | Keep both, and reconcile them daily |
| One signed ledger per account | It is small enough for this round | It does not show where the other side of the money went | Use double-entry records when finance needs a full set of books |
| Hold and capture | It matches purchases whose final amount changes | It adds states and an expiry job | Use one step if the interviewer asks for a plain swipe |
| One program | Money changes stay in one transaction | All parts are deployed together | Split out billing or authorization when teams or load require it |
| Stored statements | The customer always sees the same document | They use extra storage | Keep this choice, because a legal record must not change |

**Failure modes and monitoring:**

- **Database primary fails:** The standby takes over. It must be a synchronous replica, because losing a committed hold or payment is not acceptable. Swipes are declined or time out during the switch.
- **Our service is unreachable:** The card network may approve small amounts for us under agreed rules. We must record those approvals later, even if they push the account over its limit.
- **Billing worker crashes:** The transaction rolls back, and the task runs again. The unique key on the statement makes the second run safe.
- **Email fails:** The statement is already saved. The outbox sender retries with a delay, and it moves repeated failures to a queue for review.
- **Ledger and balance disagree:** A daily job compares `posted_cents` with the ledger sum, and `held_cents` with the sum of open holds. Any difference raises an urgent alert, and an engineer posts a correcting entry.

Watch these measures:

- Track authorization latency at the 99th percentile, with an example target of 200 ms.
- Track the error rate separately from the decline rate, and split declines by reason.
- Track lock wait time, and count key conflicts.
- Track the age of the oldest unexpired hold that is past its limit.
- Track the number of statements due but not closed, and the age of the oldest outbox row.
- Track the number of accounts with a reconciliation difference. The target is zero.

A sudden rise in `INSUFFICIENT_CREDIT` often means that holds are not being released, so that chart is an early warning.

**Follow-ups:**

The source reports no follow-ups. These are practice questions that an interviewer could reasonably ask.

1. **How do refunds work?** A refund is a negative ledger entry linked to the original purchase. Under the account lock, the system checks that total refunds do not exceed the captured amount. A refund after the statement closes appears on the next statement.
2. **What changes if a repayment takes days to settle?** Add a payment object with the states `PENDING`, `SETTLED` and `FAILED`. Post the ledger entry only on `SETTLED`. The product can choose to release some credit early for trusted customers.
3. **How do you add a limit for each card?** Add an optional limit and a spent amount to `Card`, and add one rule. The account lock already protects both, since every card change takes it.
4. **How do you add fraud checks?** Call the fraud scorer before the transaction, with a short time limit. Pass its score in as input to one more rule. If the scorer times out, use a fallback such as approving only small amounts.
5. **How do you support several currencies?** Store the original amount, the converted amount and the rate on the authorization. The account still holds one billing currency.
6. **How do you handle 100 times more load?** The peak becomes about 23,200 money transactions per second. Partition the tables by `account_id`, so each transaction still stays inside one partition. Keep a token-to-account lookup table that can be cached, because that mapping rarely changes.
7. **What if the credit limit is lowered below the balance?** Available credit becomes negative and new swipes are declined. Existing holds can still be captured.
8. **How would you test this?** Run many authorizations at once on one account, and assert that approved holds never exceed the limit. Add tests for retries, for a capture that races with an expiry, and for entries on each side of the cutoff. A property test can apply random operations and compare the balance with the ledger sum.

**What a strong answer shows at each level:**

- **SDE I:** The candidate separates `Card`, `Account` and `Transaction`, puts the limit on the account, and uses integers for money. The four operations work, and declines carry a reason.
- **SDE II:** The candidate also separates holds from posted charges and explains the double-swipe race. Retries are safe, statements are stored snapshots, and new rules need no edits to existing classes.
- **SDE III:** The candidate also names the invariants first and shows which lock or unique key protects each one. The answer covers the cutoff time, late captures, reconciliation and standby behavior. It keeps the design as small as the prompt asked for, and it says when to grow it.

**Common mistakes:**

- The candidate stores the balance on the card, and a replacement card then loses it.
- The candidate uses floating-point numbers for money.
- The candidate checks credit first and updates it in a separate step.
- The candidate edits or deletes old transactions to fix an error.
- The candidate builds many services before the classes are clear.
