# r006 solution: Schedule future-dated employee changes in an HR system

**Clarifying questions:**

1. What are the columns of `EmployeeHistory`, and does it already store one row per changed field or a full copy of the employee?
2. Are the hire date and the termination date allowed as effective dates? I assume that both are allowed.
3. Must the date be after today, or can it be today? I assume after today, because today is an ordinary edit.
4. Which time zone decides what "today" is? I assume the payroll time zone of the company.
5. Does "later" mean the order of submission? I assume yes, and the database assigns that order.
6. Do immediate edits also go through the history table? I assume yes. Otherwise an old history row could hide a newer edit.
7. For the salary-only form, does a second change on the same day replace the first or fail? The card says that it must fail.

**Brute force:** Load all $n$ history rows of the employee, sort them by effective date and then by submission number, and apply every row with a date up to the asked date. One lookup costs $O(n \log n)$ time and $O(n)$ space. This is correct, and the random test uses the same idea as its reference. A second simple design runs a job at midnight that copies due changes into the employee row. It gives wrong answers whenever the job is late, and it cannot answer questions about other dates.

**Optimal approach:** Treat the history as the truth, and compute the state when someone reads it.

The key insight is that the four fields never affect each other. The rule "same field, later wins, and different fields combine" only says that each field has its own timeline. So I store one row per changed field:

```text
submission_id | employee_id | field  | new_value | effective_date | idempotency_key
1             | ann         | salary | 120       | 2026-02-01     | null
2             | ann         | title  | "Manager" | 2026-02-01     | null
```

The value of one field on date $D$ is the row with the greatest pair (effective date, submission number) among rows dated on or before $D$. If there is no such row, the value comes from the employee row. An index on `(employee_id, field, effective_date, submission_id)` places that row at the end of a range, so the database reads one entry per field:

```sql
SELECT new_value FROM EmployeeHistory
WHERE employee_id = ? AND field = ? AND effective_date <= ?
ORDER BY effective_date DESC, submission_id DESC
LIMIT 1;
```

The write path validates the input and inserts rows in one transaction. It never updates old rows. The History tab groups the rows by date and lets later rows overwrite the same field.

**Why it is optimal:**

- **Correctness:** Replaying all rows in the order (date, submission) leaves each field with the last row that touched it. That row is exactly the maximum pair that the query selects. The two methods therefore agree for every field and date.
- **Lookup bound:** Suppose the index compares keys. The answer for one field can be any of its $n$ rows or the baseline, so there are $n + 1$ possible results. A comparison has a constant number of outcomes, so $\Omega(\log n)$ comparisons are needed in the worst case. The index holds the history rows of all employees, so its lookup takes $O(\log N)$ comparisons, with $N$ as defined below. The cost above $\log n$ pays for finding the employee and the field.
- **Write bound:** A submission with $k$ fields has $k$ values to store, so it needs at least $\Omega(k)$ work.

**Complexity:** Let $n$ be the history rows of one employee, $N$ all rows in the employee and history tables together, and $k \le 4$ the fields in a change.

| Operation | Time | Notes |
|---|---|---|
| `schedule_change` | $O(k \log N)$ | $k$ inserts into the table and its indexes |
| `state_as_of` | $O(\log N)$ | four index lookups |
| `state_as_of` with a small `known_through` | $O(\log N + n)$ worst case | the lookup steps over newer submissions |
| `history` | $O((n + 1) \log N)$ | looks up each row of one employee and sorts the rows |
| `due_changes` | $O((r + 1) \log N)$ | looks up each of the $r$ rows in the date range and sorts them |
| `retroactive_effect` | $O(\log N + n)$ worst case | it also reads earlier versions |

The table takes $O(N)$ space.

**Variants:**

**Variant 1, salary-only API:** The amount, currency and pay type change together, so one row holds a complete record. `SalarySchedule` implements it.

| Request | Purpose | Success |
|---|---|---|
| `POST /v1/employees/{id}/compensation-changes` | create, with an `Idempotency-Key` header | 201 with version 1 |
| `GET /v1/employees/{id}/compensation?as_of=2025-07-01` | salary on a date | 200 |
| `GET /v1/employees/{id}/compensation-changes` | history and schedule, with `from`, `to` and `include_cancelled` filters | 200 |
| `PATCH /v1/compensation-changes/{change_id}` | edit, with `If-Match: "1"` | 200 |
| `DELETE /v1/compensation-changes/{change_id}` | cancel, with `If-Match` | 200 |
| `POST /v1/compensation-changes/{change_id}/corrections` | correct a record in effect | 201 |
| `GET /v1/compensation-changes/{change_id}/audit-events` | audit trail | 200 |

| Code | Meaning | In the Python model |
|---|---|---|
| 400 | bad date, amount, currency or pay type | `ValueError` |
| 401, 403 | not signed in, or no permission | outside the model |
| 404 | no such employee or change | `NotFoundError` |
| 409 | date taken, key reused with other input, or stale version | `ConflictError` |
| 422 | the record is already in effect or cancelled | `NotEditableError` |
| 422 | the date is outside the employment, so the employee is not eligible | `ValueError` |

- **Same-day rule:** A partial unique index on `(employee_id, effective_date)` for active rows lets only one change win. Two administrators can race, and the loser gets 409. In a database without partial indexes, a separate table of active changes with a normal unique constraint does the same job.
- **Status:** The table stores only `active`, `cancelled` or `superseded`. The reader derives `scheduled` or `effective` from the date, so no job has to flip a flag at midnight.
- **Edits:** The caller sends the version it last saw. A stale version is refused, so one editor cannot silently overwrite another.
- **Cancellation:** The row stays, and the lookup ignores it. The older salary therefore stays in force without any repair step.
- **Correction:** The old row becomes `superseded`, and a linked row takes its date. Auditors can see both.
- **Extra columns:** A production row also holds the tenant id, a reason code, a note, and who created or edited it and when. The audit row adds the values before and after, the request id and the time. The Python model keeps only the action, the actor and the version.
- **Access:** Roles decide who may read or write pay, and the tenant id comes from the login. Salaries are encrypted at rest and stay out of the logs. Saved idempotency responses get an expiry time.
- **Events:** The change and its event row commit in one transaction. A publisher then sends the events to payroll. It can send one twice after a crash, so consumers drop repeated event ids.
- **Scale:** Partition by tenant and employee, because every hot query names one employee. With 10,000 changes, an index lookup touches only a few pages. In `SalarySchedule`, the index by employee and date covers only active changes, and only `salary_on` reads through it. The `timeline` and `events` methods scan the whole table of changes or audit rows. A real system also needs an index on `(employee_id, effective_date)` for all changes and an index on `change_id` for the audit rows.

**Frontend part:** The Edit tab needs an effective date and must send only the fields that the user changed. This React sketch was not run.

```tsx
async function submitChange(id: string, before: Employee, form: Employee, day: string, key: string) {
  const fields = ["manager", "department", "salary", "title"] as const;
  const changes = Object.fromEntries(
    fields.filter((f) => form[f] !== before[f]).map((f) => [f, form[f]]));
  const res = await fetch(`/api/employees/${id}/scheduled-changes`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": key },
    body: JSON.stringify({ effective_date: day, changes }),
  });
  if (!res.ok) throw new Error((await res.json()).message);
}

function HistoryTab({ entries }: { entries: HistoryEntry[] }) {
  return (
    <ul>
      {entries.map((e) => (
        <li key={e.effective_date}>
          {e.effective_date} ({e.status}):{" "}
          {Object.entries(e.changes).map(([f, v]) => `${f} = ${v ?? "none"}`).join(", ")}
        </li>
      ))}
    </ul>
  );
}
```

The form creates `key` when it opens and keeps it for every retry. After a success it creates a new key, because a second change with the old key would get 409. It disables the button while it sends, and it reloads the History tab after success. The date input can set `min` and `max`, but the server still checks both limits.

**Follow-ups:**

1. **Backdated changes:** The lookup needs no change, because it already orders by effective date. A salary dated 1 December and entered in January holds from 1 December until the next salary change after that date.
   - **What we knew then:** There are two time axes. The effective date says when a value holds, and the submission number says when we learned it. `known_through` filters on the second axis, so we can reproduce an old payslip.
   - **Money already paid:** `retroactive_effect` gives the past period, the old value and the new value. Payroll turns it into an adjustment in the next run. It does not rewrite a closed pay period.
   - **Controls:** I would require a separate permission and a reason, and limit how far back a change can go.
2. **Taking effect on time:** A read compares dates, so the change holds from the first moment of its day even if every background job is down. This works only when all readers use the lookup, so I would put it behind one service method or a database view.
   - **Other systems:** Payroll or access control may need a push. A job calls `due_changes(last_done, today)`, sends the results, and then saves the new `last_done`. After an outage, the next run covers the missed days. Consumers must accept repeats. The job must also send backdated rows when they are entered, because their dates are already behind `last_done`.
   - **Company-wide list:** One query returns the latest row of every field for all employees. I ran this query on SQLite with a small example:

     ```sql
     WITH ranked AS (
       SELECT employee_id, field, new_value,
              ROW_NUMBER() OVER (PARTITION BY employee_id, field
                                 ORDER BY effective_date DESC, submission_id DESC) AS pick
       FROM EmployeeHistory WHERE effective_date <= :day)
     SELECT employee_id, field, new_value FROM ranked WHERE pick = 1;
     ```

     If this becomes slow, I would keep a table of current values as a cache. The history stays the truth, and the cache can be rebuilt.
   - **Read or write time:** Applying on read is right by construction and answers any date. Applying on write makes current reads cheaper, but it depends on a job and needs repair after a backdated change. I would say this in two sentences and return to the code.
3. **Production:**
   - **Repeated submissions:** The client sends one key per form. The same key with the same input returns the first number, and other input gets 409. The key check runs before the check on today, so a retry after midnight still succeeds.
   - **Errors:** Validation runs before any insert, and a failure rolls back the whole transaction. The API returns the codes in the table above with a message per field. Logs hold ids and never salaries.
   - **Security:** The server takes the company id from the login and adds it to every query. Salary edits need their own permission, and large raises may need approval.
   - **Rollout:** Backfill a baseline for every employee, compare the new lookup with the old employee row, and then switch the readers behind a flag.
   - **Monitoring:** I would track the 409 rate, the age of `last_done` and the lookup latency.
4. **Two users at once:** The write transaction takes the lock before it reads, so submissions get one clear order. If both set the salary for one day, the later number wins, as the rules say. If they set different fields, both survive. Nothing is lost, because both rows stay in the history. If the product wants a warning, the client can send the last submission number that it saw, and the server can answer 409 when a newer one touches the same field and date.

**PostgreSQL differences:**

- Use `DATE` for dates, `JSONB` for values and `timestamptz` for audit times. SQLite stores the dates as ISO text here, which sorts correctly.
- `BEGIN IMMEDIATE` locks the whole SQLite file. In PostgreSQL, lock only the employee row with `SELECT ... FOR UPDATE`, and take the number from a sequence after the lock. Then the numbers follow the commit order for each employee.
- With only a row lock per employee, two requests for different employees can use one key at the same time. A small requests table with a unique key closes that gap.

**Pitfalls:**

- A full copy of the employee in each change erases earlier scheduled edits to other fields, and nobody sees a warning.
- Sorting by submission number alone lets a change for February override one for April.
- A null `new_value` column cannot tell "no manager" from "not changed". One row per field with a JSON value avoids the problem.
- `datetime` is a subclass of `date` in Python, and `True` is an `int`. An `isinstance` check lets both through.
- The form must compare its fields with the state on the chosen date. Suppose the salary is 100 today and a change to 120 is scheduled for February. A user who sets it back to 100 from April has a real change, but a comparison with today's values drops it. The caller of the sketch must therefore load `before` for that date.
- The termination date can move earlier after a change was scheduled. The lookup returns nothing after the last day, but the History tab should mark those changes as void. The code does not support a change of the termination date.
- Two scheduled manager changes can form a cycle on some future date. The code checks only for self-management, so a real system needs a check at each affected date.
- One reported candidate spent most of the round moving from a polling job to a read-time design and had no time for bugs. Another debated the design and never reviewed the AI code. Settle the model in the first minutes, and leave time to read the diff.

**How to say it in the interview:**

1. "I will first read the schema and the Edit and History code, and then confirm the boundary dates, the time zone and the same-day rule with you."
2. "I will store only the changed fields, one row per field, in the existing table. A full copy would erase other scheduled edits."
3. "I will compute the state when it is read. The latest effective date wins, and the submission number breaks a tie. No job has to run at midnight."
4. "I will ask the assistant for the migration and the backend with tests first, read that diff, and then ask for the form and the History tab."
5. "I will test the same-day override, the same-day combination, the day before and the day of the change, and both employment limits. Then I will run one change through the browser."
6. "For production I will add an idempotency key, a transaction with a lock per employee, and a catch-up feed for payroll. Backdated changes already work in the lookup, and payroll gets the affected period."
