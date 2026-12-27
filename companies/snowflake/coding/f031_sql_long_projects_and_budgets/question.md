# f031: SQL: long projects and budget share per employee

- **Kind:** coding (SQL)
- **Topic:** arrays, hashing and prefix sums
- **Roles:** DS tag on the report, and its text describes a Data Engineer technical screen
- **Level:** untagged
- **Round:** phone screen, 60 minutes
- **Reported month:** Jun 2026
- **Mentions:** 1
- **Difficulty:** medium
- **Source:** a reported Snowflake interview (Jun 2026).

**Source coverage:** The full page was available, but it is short. It gives the two prompts in one sentence each and says that the exact schema is not known. It shows no sample data. The tables, function names, examples and variants below are mine, unless a line says otherwise.

## Problem

A company keeps its employees, its projects and the link between them in three tables. The source expects these three tables. The column names here are mine.

```sql
CREATE TABLE employees (
    employee_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL
);

CREATE TABLE projects (
    project_id INTEGER PRIMARY KEY,
    start_date TEXT NOT NULL CHECK (start_date IS date(start_date)),
    end_date   TEXT CHECK (end_date IS date(end_date)),
    budget     INTEGER NOT NULL CHECK (budget >= 0),
    CHECK (end_date >= start_date)
);

CREATE TABLE project_assignments (
    project_id  INTEGER NOT NULL REFERENCES projects (project_id),
    employee_id INTEGER NOT NULL REFERENCES employees (employee_id),
    role        TEXT NOT NULL
);
```

Dates are stored as `YYYY-MM-DD` text, because SQLite has no date type. `end_date` is null while no end is known, and it can also be a planned date in the future. One employee can have several rows on one project, with one row per role.

Answer the prompts with SQL. Each function receives an open `sqlite3` connection and returns the rows of your query.

**Prompt 1:** Find every employee who worked on a finished project that lasted more than 90 days, and return their names. Write `names_on_long_projects(connection, as_of, min_days=90)`. It returns a list of names, with one entry per employee, ordered by name and then by `employee_id`. `as_of` is the `datetime.date` on which the report runs.

**Prompt 2:** The budget of a project is divided equally among the employees on it. Report the average budget per employee per project. The wording allows two readings, so write both.

- **Reading A, one row per project:** `budget_per_employee(connection)` returns `(project_id, share)` for every project, ordered by `project_id`. The share is the budget divided by the number of employees on the project.
- **Reading B, one row per employee:** `average_share_by_employee(connection)` returns `(employee_id, name, average_share)` for every employee, ordered by `employee_id`. The average runs over the shares that the employee gets from each of their projects.

## Examples

The source has no examples. All of these are mine, and they share one data set.

```text
employees                projects
id  name                 id  start_date  end_date    budget
1   Ana                  10  2026-01-01  2026-04-01     900
2   Ben                  11  2026-01-01  2026-04-02    1000
3   Chen                 12  2025-03-01  null           600
4   Dia                  13  2026-02-01  2026-12-31     500
5   Ben                  14  2026-01-01  2026-05-01     400
6   Eli

project_assignments (project_id, employee_id, role)
(10, 1, dev)  (10, 2, dev)
(11, 1, dev)  (11, 3, dev)  (11, 5, dev)  (11, 5, lead)
(12, 4, dev)
(13, 2, dev)
```

**Example 1:** `names_on_long_projects(connection, date(2026, 6, 30))`

```text
["Ana", "Ben", "Chen"]
```

Project 11 lasted 91 days, so it counts. Project 10 lasted exactly 90 days, so it does not. Project 12 has no end date, and project 13 has not ended yet. The Ben in the answer is employee 5.

**Example 2:** `budget_per_employee(connection)`

```text
[(10, 450.0), (11, 333.33...), (12, 600.0), (13, 500.0), (14, None)]
```

Employee 5 has two roles on project 11 and counts once. Nobody works on project 14.

**Example 3:** `average_share_by_employee(connection)`

```text
[(1, "Ana", 391.66...), (2, "Ben", 475.0), (3, "Chen", 333.33...),
 (4, "Dia", 600.0), (5, "Ben", 333.33...), (6, "Eli", None)]
```

Ana gets 450 from project 10 and 333.33 from project 11.

## Constraints

- The source states no limits.
- `min_days` is an integer of at least 0. It has no upper limit.
- A budget is at most $10^{15}$.
- Every assignment points to an employee and a project that exist.
- Any table can be empty.

## Variants

The source lists no variants. These are mine.

1. **Share rows (`employee_project_shares`):** Return `(project_id, employee_id, share)` for every employee on every project, ordered by both ids.
2. **One company number (`overall_average_share`):** Return the average of all the rows of variant 1 as one number, or `None` when there are no rows. The example gives `428.57...`, which is 3000 / 7.
3. **Exact cents (`employee_project_cents`):** Return `(project_id, employee_id, cents)` with integer cents, so that the cents of a project add up to its budget exactly. When the cents do not divide evenly, the employees with the lowest ids each get one extra cent. Project 11 gives 33334, 33333 and 33333.
4. **Plain Python (`names_on_long_projects_rows`, `average_share_by_employee_rows`):** Answer prompt 1 and reading B without SQL. The input is three lists of tuples in the column order of the tables, with dates as `datetime.date`. The source says that the same round also had a Python data manipulation task, but it gives no details of that task.

## Follow-ups

The source lists no follow-ups. These are mine.

1. The assignment table gains an `allocation_pct` column. How do you split the budget by it?
2. People join and leave during a project. How do you split the budget by days worked?
3. The interviewer wants employees who personally worked more than 90 days on a project. What changes?
4. You must also show hours from a `timesheets` table next to each share. What can go wrong with the join?
5. The tables hold billions of rows in Snowflake. How do you keep the queries fast?
6. Which data checks do you run before you trust the result?
7. The second technical round, according to the source, added data modeling and pipeline design. How would you model this data for a daily report?

## Assumptions

- **Schema:** The column names, the types and the `role` column are my choice. The source only names the three tables, the two dates and the budget.
- **Duration:** It is `end_date` minus `start_date` in days, which is what a date difference function returns. The end day is not added on top. A project that starts and ends on the same day lasts 0 days.
- **More than 90 days:** The test is strict. A project of exactly 90 days does not count.
- **Completed:** The project has an end date, and that date is on or before `as_of`. An end date equal to `as_of` counts as finished. A null or later end date does not.
- **Who completed it:** Every employee assigned to the project counts, because the table has no join or leave dates.
- **Same name:** Two employees who share a name are two entries. One employee with several long projects is one entry.
- **Several roles:** An employee with more than one row on a project counts once in the split.
- **Project with no employees:** Reading A still lists it, with `None` as the share. It adds nothing to reading B or to the variants.
- **Employee with no projects:** Reading B still lists the employee, with `None` as the average. The value is not 0, because there is no share to average.
- **Which projects are split:** Prompt 2 uses all projects, finished or not. The 90-day rule belongs to prompt 1 only.
- **Budget:** It is a whole number of currency units. Shares are floating-point numbers and are not rounded. Variant 3 gives exact cents.
- **Name order:** Names are compared by code point, which is the default in SQLite and in Python.
- **Bad arguments:** `as_of` must be a `datetime.date` and not a `datetime`. `min_days` must be an `int` of at least 0, and `bool` is refused. Anything else raises `ValueError`.
- **Bad rows:** The table constraints refuse them in SQL. SQLite checks the two foreign keys only after `PRAGMA foreign_keys = ON`. The Python versions raise `ValueError` for a repeated id, an unknown id in an assignment, a negative budget, or an end date before the start date.
