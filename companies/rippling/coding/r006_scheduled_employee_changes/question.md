# r006: Schedule future-dated employee changes in an HR system

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium
- **Roles:** SWE
- **Level:** not given
- **Round:** onsite Web API round, AI use required
- **Reported month:** Aug to Nov 2026
- **Mentions:** 4 between May and Nov 2026, and 0 in the six months before
- **Source:** reported Rippling interviews (Aug to Nov 2026)

**What the source holds:** The question page gives the rules, two examples in words, one variant, and three follow-ups. Its approach section was not available, so nothing here comes from it. The salary-only form comes from a one-line report plus a question card in the same source. The report does not confirm the details on that card. No report shows the code of the provided app or the columns of its tables.

## Problem

You join a working HR web app that has a frontend, a backend and a database. The database holds the employee data and a table named `EmployeeHistory` with past changes. The page of an employee shows two tabs, one named Edit and one named History.

Extend the app so that users can enter a change today that starts on a later date. A promotion that begins next month is a typical case.

- One change can set any of the manager, the department, the salary and the title.
- After the user submits a change, it appears in the History tab.
- Scheduled changes are saved in the existing `EmployeeHistory` table. They do not live in memory, and you do not add a second store for them.
- The effective date cannot be before the hire date or after the termination date.
- Several changes can share one effective date. For the same field, the change submitted later wins. Changes to different fields are combined.
- The first version does not need a way to cancel a scheduled change.

In the real round you use the built-in AI assistant to learn the code, to change both the frontend and the backend, and to test the result. The focus is on the backend, but backend candidates still edit the frontend.

This bank tests the backend core in Python with `sqlite3` as the database. You choose the columns. The names below are choices of this bank.

Write a class `HRSystem(db_path=":memory:")` with these methods:

- `add_employee(employee_id, hire_date, department, salary, title, manager=None, termination_date=None)` stores an employee with the values that hold from the hire date.
- `schedule_change(employee_id, changes, effective_date, today)` saves a dict such as `{"salary": 120}`. It returns a submission number, and later submissions get larger numbers.
- `state_as_of(employee_id, on_date)` returns a dict with the four field values in force on that date. It returns `None` when the person is not employed on that date.
- `history(employee_id, today)` returns one entry per effective date, earliest first. Each entry has the keys `effective_date`, `status` (`"scheduled"` or `"effective"`), `changes` and `submission_ids`.
- `close()` closes the database.

Dates are `datetime.date` values, and money is an integer in minor units such as cents. `FIELDS` lists the four field names. Raise `ValueError` for bad input, `NotFoundError` for an unknown employee and `ConflictError` for a duplicate employee.

## Examples

The source describes examples 1 and 2 in words. The numbers in them are mine. Example 3 is mine.

Ann is hired on 2024-01-01 with manager `boss`, department `Sales`, salary 100 and title `Analyst`. Her termination date is 2026-12-31. Today is 2026-01-15.

**Example 1:** Two salary changes share one day.

```text
schedule_change("ann", {"salary": 120}, 2026-02-01, today)
schedule_change("ann", {"salary": 130}, 2026-02-01, today)
state_as_of("ann", 2026-02-01)["salary"]  ->  130
```

**Example 2:** A salary change is followed by a title change for the same day.

```text
schedule_change("ann", {"salary": 120}, 2026-02-01, today)        ->  1
schedule_change("ann", {"title": "Manager"}, 2026-02-01, today)   ->  2
history("ann", today)  ->  [{"effective_date": 2026-02-01, "status": "scheduled",
                             "changes": {"salary": 120, "title": "Manager"},
                             "submission_ids": [1, 2]}]
```

**Example 3:** The later date is submitted first.

```text
schedule_change("ann", {"salary": 140}, 2026-04-01, today)
schedule_change("ann", {"salary": 120}, 2026-02-01, today)
state_as_of("ann", 2026-01-31)["salary"]  ->  100
state_as_of("ann", 2026-03-31)["salary"]  ->  120
state_as_of("ann", 2026-04-01)["salary"]  ->  140
state_as_of("ann", 2027-01-01)            ->  None
```

## Constraints

- The full-stack form states no size limits.
- The salary card gives at most about 10,000 changes per employee and tens of millions of employees. Payroll, reporting and audit systems read the data.
- A submitted change must still exist after the process restarts.

## Variants

**Variant 1, salary-only API:** In an older and smaller version of this round, salary is the only thing that can be scheduled, and the candidate builds just the API. The rules on dates and storage stay the same. Agree on the fields before you design the payload.

The question card adds these requirements, which the report does not confirm:

- An employee has a current salary and any number of scheduled salary changes.
- A change has at least an employee id, an amount, a currency, a pay type (`annual` or `hourly`) and an effective date.
- A change can be created, updated and cancelled until it takes effect.
- The system returns the salary in force on any date, plus the full past and future schedule.
- One person never has two salary records that differ and start on the same day.
- A record that has taken effect cannot be edited. A correction uses an audited correction flow or a new record.
- The design covers authentication, authorization, idempotency, validation, concurrent writes and an audit trail.
- You explain the REST resources, the endpoints, the request and response formats and the error codes.
- You explain the tables, the indexes and the lookup for an arbitrary date.
- You explain what happens on a retry, on a cancellation, when two edits overlap in time, and when two changes ask for the same day.
- You explain how salary events reach systems such as payroll reliably.

The card gives this example. Today is 2025-01-01, and employee `emp_123` earns USD 100,000 a year. An administrator sends the body below, with the amount in cents.

```json
{"amount": 12000000, "currency": "USD", "pay_type": "annual", "effective_date": "2025-07-01"}
```

The salary is USD 100,000 on 2025-06-30 and USD 120,000 on 2025-07-01.

Write a class `SalarySchedule(db_path=":memory:")` with these methods:

- `add_employee(employee_id, hire_date, termination_date=None)`
- `create(employee_id, amount, currency, pay_type, effective_date, today, actor, idempotency_key=None)`
- `update(change_id, expected_version, today, actor, *, amount=None, currency=None, pay_type=None, effective_date=None)`
- `cancel(change_id, expected_version, today, actor)`
- `correct(change_id, expected_version, today, actor, *, amount=None, currency=None, pay_type=None)` replaces a record that is in effect, and returns the replacement.
- `salary_on(employee_id, on_date)` returns a dict with `amount`, `currency` and `pay_type`, or `None`.
- `timeline(employee_id, today, include_inactive=False)` lists the changes by effective date and then by id.
- `events(change_id)` returns the audit steps as `(action, actor, version)`. The actions are `created`, `updated`, `cancelled` and `superseded`.
- `close()`

A change is a dict with `change_id`, `employee_id`, `amount`, `currency`, `pay_type`, `effective_date`, `status`, `version` and `supersedes_id`. The status is `scheduled`, `effective`, `cancelled` or `superseded`. The version starts at 1 and grows by 1 with each update, cancellation or replacement. Raise `NotEditableError` when the status does not allow the request, and `ConflictError` for a taken date, a stale version or a reused key.

## Follow-ups

1. How would you support backdated changes, whose effective date is in the past?
   - Code: `schedule_change(..., allow_past=True)` accepts any date within the employment.
   - Code: `state_as_of(employee_id, on_date, known_through=n)` answers as if only submissions 1 to n existed.
   - Code: `retroactive_effect(submission_id, today)` returns, for each changed field, a dict with `first_day`, `last_day`, `before` and `after`. It covers days up to today whose value the submission replaced when it was entered. A field is left out when it has no such day or when its value stays the same.
2. How do you guarantee that a scheduled change takes effect on its date?
   - Code: `due_changes(after, through)` returns `(effective_date, employee_id, changes)` for every employee and every date with `after < date <= through`, by date and then by employee id.
3. How do you make the feature ready for production? Cover concurrent users, repeated submissions and error handling.
   - Code: `schedule_change(..., idempotency_key="k")` returns the first submission number when the same request is sent again. It raises `ConflictError` when the key comes with other input.
4. How would two users who schedule conflicting changes at the same moment be handled?

The source asks follow-ups 1 to 3 in words and lists point 4 as a topic to expect. The code contracts are mine.

## Assumptions

- **Employment limits:** Both limits are inclusive. A change can take effect on the hire date or on the termination date. The termination date is the last employed day. The source leaves the boundary day open.
- **Future date:** `schedule_change` needs an effective date strictly after `today`. With `allow_past=True`, today and earlier dates are also allowed.
- **Salary create date:** `SalarySchedule.create` accepts today, because the card describes creation of a current or future change. An update or a cancellation needs a change that is still after today, and an updated date must stay after today.
- **Start of the day:** A change holds from its effective date onward, including that date. The caller passes `today` as the calendar date in the payroll time zone.
- **Two forms, two same-day rules:** `HRSystem` combines changes by field, as the main form says. `SalarySchedule` refuses a second active change for a date, even when the values are equal.
- **Order of submissions:** The submission number set by the database defines "later". Clock times are not used.
- **Baseline:** The stored employee row holds the values from the hire date and is never overwritten. An immediate edit is a history record dated today.
- **Same value:** A change that sets a field to the value it already has is accepted and shown in the history.
- **Field rules:** A salary is a positive integer up to $2^{63} - 1$, and a boolean is refused. The department and the title are non-blank text. The manager is an existing employee other than the person, or `None` for no manager.
- **Currency:** Three capital ASCII letters are accepted. A real system would check a list of supported currencies.
- **All or nothing:** One bad field rejects the whole change.
- **Failed requests:** A rejected request does not use up its idempotency key.
- **Salary retry:** A repeated salary creation returns the stored first response, even if the change was edited later.
- **Correction:** A correction keeps the effective date. The old record becomes `superseded`, and the new one points to it.
