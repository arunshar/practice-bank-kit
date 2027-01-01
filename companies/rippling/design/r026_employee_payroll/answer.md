# r026 answer: Employee payroll system

**Core idea:** Computing pay is repeatable, and moving money is not. I make the computation a pure function that can run many times. I then put one approval step and one payment step behind database constraints, so each of them takes effect once.

**Plan for 60 minutes:** Spend 7 minutes on scope and 5 on numbers. Spend 10 on the API and tables, 8 on the diagram, and 22 on the four deep dives. Keep 8 for failures and questions.

**First sentence to say:** "Payday looks like one spike, but it is really three: computing before approval, sending bank files, and employees opening payslips. I will treat each one separately."

---

**Clarify:** Ask these questions first, and state a default for each one.

| Question | Default in this answer |
|---|---|
| Do we move the money, or only compute it? | We create bank instructions, and a partner bank moves the funds. |
| Which countries, and who supplies the tax rates? | 10 countries. A provider or tax team supplies rates, and we own the engine. |
| Does a person approve each run? | Yes. Nothing is paid before approval. |
| Are hours and bonuses in scope? | They are inputs that other systems send to us. |
| Do we wait for the employer's money first? | Yes. We collect it before we pay employees. |
| Which is worse, a late payment or a double payment? | A double payment, because it is hard to take back. A late payment still pages a person. |

The design keeps five rules, and each later choice protects one of them.

1. A workday is paid by at most one regular paycheck.
2. An approved paycheck never changes. A correction is a new record.
3. Each payment instruction has at most one live attempt at the bank.
4. Every paycheck can be computed again from saved inputs and saved rules, with the same result.
5. The ledger always balances, and nobody edits a ledger row.

**Targets:** A preview for a 50-person company returns in under 5 seconds. A payslip opens in under 300 ms at p99. All approved money reaches the bank before its cutoff.

---

**Scale:** The report gives no numbers. These inputs are planning assumptions that a load test must confirm.

| Quantity | Arithmetic | Result |
|---|---|---|
| Paychecks per employee per year | 0.3 x 12 + 0.2 x 24 + 0.4 x 26 + 0.1 x 52 | 24 |
| Paychecks per year | 1 million x 24 | 24 million |
| Paychecks on the busiest pay date | 1 million x 60% | 600,000 |
| Compute time for that date | 600,000 x 0.2 s | 120,000 CPU seconds |
| Cores to finish in 30 minutes | 120,000 / 1,800 s | 67 at full use, so plan 96 at 70% use |
| Paychecks written per second | 600,000 / 1,800 s | about 333 |
| Rows per paycheck | 1 header + 20 lines + 6 ledger rows + 1.5 instructions | 28.5 |
| Row writes if all of it lands in one window | 333 x 28.5 | about 9,500 rows/s, in bulk inserts |
| Database bytes per paycheck | (1,000 + 20 x 150 + 6 x 150 + 1.5 x 400) x 1.5 for indexes | about 8 KB |
| Database growth per year | 24 million x 8 KB | 192 GB, or about 580 GB with 3 copies |
| Payslip files per year | 24 million x 50 KB | 1.2 TB in object storage |
| Bank instructions on the busiest date | 600,000 x 1.5 split deposits | 900,000 |
| Payslip reads in the first hour | 600,000 x 50% x 5 requests / 3,600 s | about 420/s on average, so plan 2,100/s at 5 times that |

- **Reading of the numbers:** This is a small data problem. One PostgreSQL primary with replicas can hold it for years. Correctness and deadlines are the hard parts.
- **Reading of the peak:** The compute splits perfectly by employee, so more workers solve it. The bank's cutoff time is fixed, so work must finish early.

---

**API:** Every write from an employer needs authentication, a role check and an `Idempotency-Key` header. Bank updates carry a signature and their own event ID.

```text
POST /v1/companies/c_9/pay-schedules
{"frequency": "biweekly", "anchor_pay_date": "2026-07-03",
 "timezone": "America/Chicago", "holiday_rule": "previous_business_day"}

POST /v1/pay-runs                        Idempotency-Key: k_1
{"schedule_id": "s_4", "period_end": "2026-07-10", "type": "regular"}
202 {"run_id": "r_88", "state": "calculating"}

GET  /v1/pay-runs/r_88
200 {"state": "ready", "revision": 3, "employees": 50, "errors": 0,
     "gross": 11538450, "net": 9038500, "currency": "USD"}

POST /v1/pay-runs/r_88/approve           Idempotency-Key: k_2
{"revision": 3}
200 {"state": "approved"}
409 {"error": "revision_changed", "revision": 4}
```

| Call | Purpose |
|---|---|
| `POST /v1/pay-runs/{id}/recalculate` | It builds a new revision after an input changes. |
| `GET /v1/pay-runs/{id}/paychecks?cursor=` | It lists results and errors for review. |
| `POST /v1/paychecks/{id}/void` | It asks to cancel a paycheck and starts the correction flow. |
| `GET /v1/me/payslips?cursor=` | It lists the employee's own payslips. |
| `GET /v1/paychecks/{id}/explain` | It shows each line, its inputs and the rule version that produced it. |
| `POST /v1/bank-events/{bank}` | It takes signed bank updates and answers `200` after a durable write. |

- **Revision on approval:** The approver signs the exact numbers they saw. If a salary changed in between, the call fails with `409`, and the approver reviews again.
- **Amounts:** The API sends integers in the smallest unit of the currency. It never uses floating point.

---

**Data model:** I choose PostgreSQL. One transaction can change the run, the paychecks, the yearly totals, the ledger and the payment instructions together. Constraints then block bad states even when the code has a bug.

```sql
CREATE TABLE compensation (              -- a new row for each change
  employment_id  bigint NOT NULL,
  valid_from     date   NOT NULL,        -- when the change applies in real life
  valid_to       date,
  recorded_at    timestamptz NOT NULL DEFAULT now(),  -- when we learned of it
  annual_amount  bigint NOT NULL,
  currency       char(3) NOT NULL,
  PRIMARY KEY (employment_id, valid_from, recorded_at)
);

CREATE TABLE pay_run (
  run_id       bigint PRIMARY KEY,
  company_id   bigint NOT NULL,
  schedule_id  bigint NOT NULL,
  batch_no     int    NOT NULL DEFAULT 1,   -- a very large run is split into batches
  type         text   NOT NULL CHECK (type IN
                 ('regular','off_cycle','bonus','correction')),
  period_start date   NOT NULL,
  period_end   date   NOT NULL,
  pay_date     date   NOT NULL,
  state        text   NOT NULL CHECK (state IN
                 ('calculating','ready','approved','paying','paid','cancelled')),
  revision     int    NOT NULL DEFAULT 1,
  expected     int    NOT NULL,          -- employees in the current revision
  approved_by  bigint,
  approved_at  timestamptz
);
CREATE UNIQUE INDEX one_regular_run ON pay_run (schedule_id, period_end, batch_no)
  WHERE type = 'regular' AND state <> 'cancelled';

CREATE TABLE paycheck (
  paycheck_id   bigint PRIMARY KEY,
  run_id        bigint NOT NULL REFERENCES pay_run,
  revision      int    NOT NULL,
  employment_id bigint NOT NULL,
  currency      char(3) NOT NULL,
  gross         bigint NOT NULL,
  net           bigint NOT NULL CHECK (net >= 0),
  inputs        jsonb  NOT NULL,         -- frozen salary, hours, address, elections
  rule_set_id   bigint NOT NULL,         -- frozen tax rules
  ytd_version   int    NOT NULL,         -- yearly totals that this result used
  error         text,                    -- set when it failed, with gross and net 0
  UNIQUE (run_id, revision, employment_id)
);

CREATE TABLE paid_range (                -- blocks paying the same workday twice
  employment_id bigint NOT NULL,
  days          daterange NOT NULL,
  paycheck_id   bigint NOT NULL REFERENCES paycheck,
  EXCLUDE USING gist (employment_id WITH =, days WITH &&)   -- needs btree_gist
);

CREATE TABLE payment_instruction (
  instruction_id bigint PRIMARY KEY,
  paycheck_id    bigint NOT NULL REFERENCES paycheck,
  split_no       int    NOT NULL,
  amount         bigint NOT NULL CHECK (amount > 0),
  account_token  text   NOT NULL,        -- never a raw account number
  UNIQUE (paycheck_id, split_no)
);

CREATE TABLE payment_attempt (
  attempt_id     bigint PRIMARY KEY,     -- also the reference that we give the bank
  instruction_id bigint NOT NULL REFERENCES payment_instruction,
  file_id        bigint NOT NULL,
  state          text   NOT NULL CHECK (state IN
                   ('batched','sending','unknown','accepted','settled',
                    'returned','rejected','cancelled'))
);
CREATE UNIQUE INDEX one_live_attempt ON payment_attempt (instruction_id)
  WHERE state NOT IN ('returned','rejected','cancelled');
```

| Table | Main columns | Why it exists |
|---|---|---|
| `pay_schedule` | frequency, anchor date, time zone, holiday rule | It produces the pay dates. |
| `pay_period` | schedule_id, period_start, period_end, pay_date | It holds future periods before a run exists. Its unique key is (schedule_id, period_end). |
| `paycheck_line` | paycheck_id, code, jurisdiction, base, amount, rule_id | It explains every number on a payslip. |
| `ytd_total` | legal_entity_id, employment_id, tax_year, code, amount | It holds yearly totals for tax limits. |
| `ytd_version` | legal_entity_id, employment_id, tax_year, version | It is one row to lock for each person and year. |
| `tax_rule` | jurisdiction, code, valid_from, valid_to, version, body | It stores the rates, brackets and limits as data. |
| `ledger_entry` | event_id, line_no, account, side, amount | It is append-only, and each event balances. |
| `bank_file` | file_id, bank, file_date, seq, checksum, state | It makes one file a single, fixed object. Its state goes from `sealed` to `sending`, and then to `unknown`, `accepted`, `rejected` or `cancelled`. |
| `bank_event` | bank, event_id, payload, received_at | Its unique key (bank, event_id) drops repeated bank updates. |
| `idempotency_key` | company_id, operation, key, request_hash, response | It returns the saved answer for a repeated request. |
| `outbox` | event_id, topic, payload | It sends events only after the transaction commits. |

- **Two times on salary:** `valid_from` says when a raise applies, and `recorded_at` says when we heard about it. Both are needed to explain an old paycheck and to compute a late correction.
- **Tax year:** Yearly totals use the pay date and the legal employer. Many tax limits follow those two facts.
- **Drafts:** Each recalculation makes a new revision. It copies the unchanged paychecks in one bulk statement and computes only the changed employees. Old draft revisions are deleted after the run is approved.
- **Off-cycle runs:** A person who was left out of a regular run is paid in an `off_cycle` run. That run also writes `paid_range`, so the same workday still cannot be paid twice.

---

**Architecture:**

```text
 HR data, hours, bonuses                 employer admin        employee
        |                                      |                  |
        v                                      v                  v
 +--------------+   run due   +-----------------------+   +----------------+
 | Pay calendar |------------>|  Payroll API          |   |  Payslip API   |
 +--------------+             |  runs and approval    |   +-------+--------+
                              +---+---------------+---+           |
                       employee   |               | approve    replica, cache,
                       chunks     v               | (one txn)  object storage
                         +----------------+       |               ^
                         | Queue by due   |       v               |
                         | time, fair by  |   +------------+  outbox events
                         | employer       |   | PostgreSQL |-------+
                         +-------+--------+   +--+------+--+
                                 v               ^      |
   +-------------+      +----------------+       |      | ready instructions
   | Tax rules   |----->| Calc workers   |-------+      v
   | (versioned) |      | (pure function)|        +-----------+   one file   +------+
   +-------------+      +----------------+        | Payout    |------------->| Bank |
                                                  | service   |<-------------|      |
                                                  +-----+-----+ acks,returns +------+
                                                        v
                                                 Reconciliation
```

**Timeline for one pay date:** Let T be the pay date, counted in business days.

| Day | Step |
|---|---|
| T-5 | The calendar opens the run, and workers compute a draft. |
| T-4 | The employer approves by the cutoff, and we collect the employer's money. |
| T-2 | The money is treated as good, and the bank file goes out. |
| T | Employees receive the money and open their payslips. |

This timeline spreads the load over a week. On the pay date itself, almost all traffic is reads. A returned collection after T-2 is still possible on some payment methods, so risky employers need a longer lead time or a wire.

---

**Deep dives:**

**1. Pay frequencies:** I treat a frequency as a small calendar rule, and the rest of the system only sees a period and a pay date.

| Frequency | Next pay date | Salary per period |
|---|---|---|
| Monthly | A fixed day, moved back to the last day in short months | Yearly salary / 12 |
| Twice a month | The 15th and the last day | Yearly salary / 24 |
| Every two weeks | Anchor date plus 14 days times n | Yearly salary / 26 |
| Weekly | Anchor date plus 7 days times n | Yearly salary / 52 |

- **Generate ahead:** A daily job creates the next 12 months of periods in the `pay_period` table. Its unique key on schedule and period end makes the job safe to repeat. The `pay_run` row is created later, when the calendar opens the run.
- **Compute from the anchor:** The next date is always `anchor + 14 * n`. If I added 14 days to a date that a holiday had moved, the whole schedule would drift.
- **Extra pay date:** Some years hold 27 pay dates for pay every two weeks, or 53 for weekly pay. The employer chooses in advance whether to pay 27 full amounts or divide the salary by 27. Rounding also leaves a few cents, because 26 checks of 2,307.69 add up to 59,999.94. The last check of the year can add the 0.06.
- **Joining or leaving mid-period:** Pay is a fraction of the period. The fraction rule (workdays or calendar days) is a setting for each country.
- **Moving between schedules:** `paid_range` rejects a second regular paycheck that covers an already paid day. The new schedule then pays only the remaining days. A void removes the range only after we know that the money did not move or came back.

**2. Tax rules:** The calculator is a pure function: `paycheck = calc(inputs, rule_set, yearly_totals)`. It reads no clock and calls no network.

- **Find the places:** The first step turns the work address, home address and legal employer into a list of jurisdictions. Agreements between regions are handled here.
- **Run steps in order:** Each country has a fixed order of steps, such as gross pay, deductions before tax, taxes, deductions after tax, and net pay. A country plug-in supplies the order.
- **Rules as data:** Brackets, rates, limits and dates are rows. Only a few rule shapes need code: flat rate, brackets, yearly limit and lookup table. An unusual rule gets its own tested plug-in.
- **Frozen versions:** Each paycheck saves its `rule_set_id`. We can compute it again years later and get the same result.

```python
from decimal import Decimal, ROUND_HALF_UP

def money(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def bracket_tax(gross, periods, brackets):
    """brackets: (upper limit or None, rate), in rising order."""
    yearly, low, tax = gross * periods, Decimal(0), Decimal(0)
    for high, rate in brackets:
        top = yearly if high is None else min(yearly, high)
        tax += max(top - low, Decimal(0)) * rate
        if high is None or yearly <= high:
            break
        low = high
    return money(tax / periods)

def capped_tax(gross, ytd, cap, rate):
    return money(min(gross, max(cap - ytd, Decimal(0))) * rate)
```

- **Worked example:** With the invented rules, a monthly gross of 5,000 becomes 60,000 a year. The tax is 2,000 + 8,000 = 10,000 a year, or 833.33 a month. Social tax is 250.00, so net pay is 3,916.67.
- **Limit example:** With 98,000 of a 100,000 limit used, a gross of 5,000 has 2,000 left to tax. The social tax is 100.00.
- **Rounding:** I round each tax line once, with the rule that the jurisdiction requires. Net pay is a subtraction of rounded lines, so the payslip always adds up.
- **Build or buy:** For 10 countries, I would buy tax content and hide it behind this interface. Tracking the law is a job for tax experts. We keep the calculation order, the saved versions and the tests.

**3. Payday load:**

- **Move work earlier:** Drafts start at T-5. When a salary changes, the run gets a new revision, and only that employee is computed again.
- **Split by employee:** One message holds about 50 employees. A worker inserts its results with `ON CONFLICT (run_id, revision, employment_id) DO NOTHING`. A repeated message therefore cannot overwrite a saved paycheck, even when the salary changed or the run was approved in between.
- **Count completion safely:** The run becomes `ready` when the number of saved paychecks in the current revision equals `expected`. A failed employee is saved with the `error` column set, so it counts too. A message counter would be wrong after a repeat.
- **Check after the commit:** Two final workers cannot see each other's open transactions. Each one therefore commits first and then checks the count in a new transaction. A sweep every minute catches a worker that dies between the two steps.
- **Order the queue:** The queue sorts by bank cutoff. Each employer also gets a limit, so one employer with 50,000 people cannot block 1,000 small ones.
- **Protect the database:** Workers write in bulk through a connection pool, and the queue absorbs the rest. At 200 ms per paycheck, 96 cores give about 480 paychecks per second at full use.
- **Shed load:** Near a cutoff, reports and "what if" previews wait. Work for approved runs goes first.
- **Serve payslips cheaply:** Payslips never change after approval, so a job creates them before the pay date. Reads use a replica and object storage, and downloads use short-lived signed links.

**4. No double payment:** A bank cannot join our database transaction. "Exactly once" therefore needs unique keys on our side, a stable reference at the bank, and a rule for unknown answers.

**Step A, approve once:** One transaction does all of this work.

1. Lock the `pay_run` row, and check that the state is `ready`, the revision matches and no paycheck has an open error.
2. Lock the `ytd_version` rows in employee order, which avoids deadlocks. Stop with `409` if any version differs from the one that the paycheck used.
3. Insert the ledger rows and the payment instructions. Update the yearly totals and raise their versions. Insert `paid_range` only for a paycheck that pays workdays. A bonus, or a correction that pays only a difference, inserts none.
4. Set the run to `approved`, and write an outbox event.

A second click finds the state `approved` and returns the saved answer. For a run of 10,000 people this writes roughly 100,000 rows, so I would split a larger employer into batches of 10,000 and measure the lock time. Each batch is its own `pay_run` row with its own `batch_no`, and it is approved in its own transaction. An employer can then have some batches approved and others waiting, so the screen must show each one.

**Step B, build the file once:** The payout service locks ready instructions and inserts one attempt for each. The `one_live_attempt` index rejects a second one. The file is built from those rows, stored with a checksum, and never changed.

**Step C, send once:** The states below belong to the bank file, and its attempts follow it. The sender commits `sealed -> sending` with a compare-and-set before it opens the connection. Only one process can win that change.

| What happens | State | Next action |
|---|---|---|
| The bank confirms the file | `accepted` | Wait for settlement or returns. |
| The bank rejects the whole file | `rejected` | Fix it and build new attempts. |
| The connection drops, or the sender crashes | `unknown` | Ask the bank about the file reference. Do not build a new file. |
| The bank still says that it has no such file after its stated processing delay | Back to `sealed` | Send the same file with the same reference. |
| The bank gives no clear answer by the alert time | `unknown` | Page a person, who calls the bank. |

- **Why the same file matters:** If the bank checks for repeated references, a resend is harmless. If the bank does not, we depend on the status check, so I would make this check part of choosing a bank.
- **Step D, compare:** A daily job matches bank reports with attempts by reference and amount. It also checks that the net pay of each approved run equals the sum of its instructions.
- **Why a queue alone is not enough:** A queue can deliver a message once, but the worker can still crash between the bank call and its own commit. The saved intent and the bank reference cover that gap.

---

**Trade-offs:**

| Choice | Benefit | Cost | When I would change it |
|---|---|---|---|
| PostgreSQL as the single source of truth | One transaction and strong constraints | One primary limits writes | I would shard by employer when one primary stays above 60% load. |
| Pure calculator with saved inputs | Repeatable results and easy audits | More storage | I would keep it at any scale. |
| Rules as data plus a few plug-ins | New rates need no code release | The rule format needs care and tests | I would use more plug-ins for a country with unusual rules. |
| Batch bank files | Low cost and one unit to track | Slow, with fixed cutoffs | I would add instant payments for late or corrected pay. |
| Collect money first | We do not lend money to employers | Earlier approval | I would shorten it for employers with a strong record. |
| Database state machine for runs | Few moving parts | We write our own retries and timers | I would use a workflow engine when country flows gain many steps. |
| Single service for runs and payouts | Simple to build and test | Teams share one release | I would split payouts first, because its access rules are stricter. |

---

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| A calculation worker dies | The message returns after its lease ends, and the unique key makes the repeat safe. |
| One employee has bad data | That paycheck shows an error, and the rest of the run continues. The employer fixes it before approval, or moves the person to an off-cycle run. |
| The primary database fails | A synchronous replica takes over with no lost commits. Attempts in `sending` become `unknown`. |
| The employer's money does not arrive | The run waits, and the employer and our support team are told at once. |
| The bank is down near the cutoff | Files stay sealed. If a file was never sent, we may change it from `sealed` to `cancelled` with a compare-and-set. Only then do we create new attempts at a second bank, so a sender cannot win at the same time. |
| A wrong tax rule is released | We stop approvals for that place, compute again with the fixed rule, and list every affected paycheck by `rule_set_id`. |
| An event arrives twice or out of order | The unique key on `bank_event` drops repeats, and the state machine ignores backward steps. A move from `settled` to `returned` is allowed, because returns can come after settlement. |

**Alerts that page a person:**

- An approved run has no accepted bank file one hour before the cutoff.
- An attempt stays `unknown` for more than 15 minutes.
- Any ledger event does not balance, or any instruction has two settled attempts.
- The oldest queue message cannot finish before its cutoff at the current speed.

**Dashboards:** I would track paychecks per second, errors by country, the share of runs approved on time, returned payments, reconciliation differences and payslip latency.

**Security:** Bank account numbers live in a separate vault, and other tables hold tokens. Every read of pay data is checked by role and logged. The person who edits pay should not be the only person who approves it.

---

**Follow-ups:**

**1. Several pay frequencies:** A frequency only creates periods and pay dates. The calculator receives the number of periods per year, so the same code serves all of them. See deep dive 1.

**2. Tax in many places:** Rules are versioned data, a pure function applies them, and each paycheck saves the version. See deep dive 2.

**3. Payday load:** Work starts days early, splits by employee and is ordered by bank cutoff. Payslips are prepared before anyone asks. See deep dive 3.

**4. No double payment:** Unique keys cover the run, the workdays and the live attempt. An unknown bank answer stops new attempts until we learn the result. See deep dive 4.

**5. Late salary change:** We never edit the paid paycheck. We compute the old period again with the new salary, and the difference becomes a correction line in the next run. The tax on the difference follows the rule for back pay in that country. When the difference is negative, local law may limit how much we take back from one paycheck.

**6. Bonus and regular run together:** Both drafts used the same yearly totals. The first approval raises `ytd_version`, so the second approval fails with `409`. The second run is computed again with the new totals, and the yearly tax limit stays right.

**7. New tax rate:**

1. Load the rule with its future `valid_from` date, reviewed by a second person.
2. Run fixed test cases from the tax authority or the tax team.
3. Compute last period's paychecks again in the background with the old and the new rules.
4. Review the differences by place and size, and then release. The pay date selects the rule in most places, so nobody has to deploy at midnight.

**8. Returned payment:** The bank's return moves the attempt to `returned`, and only then does the index allow a new one. We record the returned money in the ledger, ask the employee for a new account, and create a second attempt on the same instruction.

**9. Changed bank account:** A change needs a fresh login check and a message to the old email and phone. A change shortly before the cutoff applies from the next run, unless the employer confirms it through a separate channel. We also alert when many employees switch to the same account.

---

**What a strong answer shows at each level:** The report comes from an SDE-2 loop. The other rows are coaching judgments, and no report states them.

| Level | What the interviewer should see |
|---|---|
| SDE-2 | The candidate draws clear tables with unique keys, splits calculation from payment, uses workers and a queue, and handles repeated requests with an idempotency key. |
| Senior | The candidate raises the unknown bank answer without a hint. They also cover yearly totals under concurrent runs, late corrections, bank cutoffs and safe rule releases, with numbers. |
| Staff | The candidate also decides what to buy, plans the move to more countries and banks, sets controls for fraud and audit, and explains the order in which to build the system. |

**Common mistakes:**

- The candidate claims "exactly once" because the queue supports it.
- The candidate retries the bank call after a timeout with a new reference.
- The candidate stores one current salary and overwrites it.
- The candidate uses floating point for money.
- The candidate spends the hour on scaling, although 333 paychecks per second is a modest load.

---
