# f031: SQL: long projects and budget share per employee (solution)

**Clarifying questions:**

- What are the tables and their keys? I assume employees, projects and an assignment table that links them.
- Can one employee have two assignment rows on the same project? I assume yes, so I count distinct people.
- Does "more than 90 days" exclude a project of exactly 90 days? I read it as strict, and I do not add the end day on top.
- What does "completed" mean? I require an end date that is not after the report date, because an end date can be a plan.
- What is the grain of the second result? It can be one row per project, one row per employee, or one number for the company. I ask, and I say which one I write first.
- Should I show projects without people and people without projects? I keep them with a null, so that the gap is visible.

**Brute force:** For each employee, scan every project and every assignment row, and test the match. For the shares, count the people again for every pair of employee and project. With $E$ employees, $P$ projects and $A$ assignment rows, this takes $O(E \cdot P \cdot A)$ time. The tests use this method as the oracle.

**Optimal approach:** Settle the grain of each step first, and then aggregate. The key insight is that the headcount belongs to a project, while the average belongs to an employee. These are two different groupings, so they need two separate steps.

Prompt 1 is a filter with an existence test:

```sql
SELECT e.name
FROM employees AS e
WHERE EXISTS (
    SELECT 1
    FROM project_assignments AS a
    JOIN projects AS p ON p.project_id = a.project_id
    WHERE a.employee_id = e.employee_id
      AND p.end_date <= :as_of
      AND julianday(p.end_date) - julianday(p.start_date) > :min_days
)
ORDER BY e.name, e.employee_id;
```

`EXISTS` keeps one row per employee, even when several projects match. A plain join would repeat the name. `SELECT DISTINCT name` would merge two different people called Ben. A null end date makes the comparison null, and `WHERE` drops that row.

Prompt 2, reading A, needs one grouping:

```sql
SELECT p.project_id,
       1.0 * p.budget / NULLIF(COUNT(DISTINCT a.employee_id), 0) AS share
FROM projects AS p
LEFT JOIN project_assignments AS a ON a.project_id = p.project_id
GROUP BY p.project_id, p.budget
ORDER BY p.project_id;
```

Prompt 2, reading B, needs the two steps:

```sql
WITH members AS (
    SELECT DISTINCT project_id, employee_id FROM project_assignments
),
headcount AS (
    SELECT project_id, COUNT(*) AS people FROM members GROUP BY project_id
),
shares AS (
    SELECT m.project_id, m.employee_id, 1.0 * p.budget / h.people AS share
    FROM members AS m
    JOIN headcount AS h ON h.project_id = m.project_id
    JOIN projects AS p ON p.project_id = m.project_id
)
SELECT e.employee_id, e.name, AVG(s.share) AS average_share
FROM employees AS e
LEFT JOIN shares AS s ON s.employee_id = e.employee_id
GROUP BY e.employee_id, e.name
ORDER BY e.employee_id;
```

On the example, project 11 has three people after the duplicates are removed, so each share is $1000/3$. Ana's average is $(450 + 1000/3)/2 \approx 391.67$.

**Why it is optimal:** Suppose that no index or precomputed summary exists.

- For reading A, changing the budget of any staffed project changes the answer, so every such project must be read. Any unread assignment row could add a person to a project and change its headcount, so every assignment row must be read too.
- For prompt 1, take data where nobody qualifies yet and one long finished project is empty. Any unread assignment row could point to that project and add a name. In data where every project is short, any unread staffed project could be a long one.

So both prompts need $\Omega(P + A)$ time in the worst case. Hash joins and hash grouping reach this bound in expectation, apart from reading the employees and sorting the output.

**Complexity:** These figures assume an engine that uses hash joins and hash grouping. SQLite uses B-trees, which add a logarithmic factor.

| Query | Expected time | Extra space |
|---|---|---|
| Prompt 1 | $O(E + P + A)$, plus sorting the names | $O(E + P)$ |
| Reading A | $O(P + A)$, plus sorting the output | $O(P + A)$ |
| Reading B | $O(E + P + A)$, plus sorting the output | $O(E + P + A)$ |

**Variants:**

1. **Share rows:** This is the `shares` step on its own. It is a good table to keep, because reading A, reading B and the company number all follow from it.
2. **One company number:** `SELECT AVG(share) FROM shares` weights each person on each project equally. The example gives $3000/7 \approx 428.57$. The average of the project figures from reading A is $(450 + 333.33 + 600 + 500)/4 \approx 470.83$, which weights each project equally. Neither number is wrong, so I name the weighting when I report one.
3. **Exact cents:** Let a project have $c$ cents and $n$ people. Everyone gets $\lfloor c/n \rfloor$ cents, and the first $c \bmod n$ people by id get one more. The total is $n \lfloor c/n \rfloor + (c \bmod n) = c$. `ROW_NUMBER` picks who gets the extra cent. The limit of $10^{15}$ on a budget matters here, because SQLite turns an integer product above $2^{63} - 1$ into a rounded float without a warning. This is the only variant that uses window functions, and the two prompts do not need them.
4. **Plain Python:** A dictionary from project to a set of employee ids replaces the join and the distinct count. The code sums the shares as `Fraction` values and converts to a float once at the end.

**What differs in other engines:** I ran the SQL only in SQLite. These notes for PostgreSQL and Snowflake come from knowledge of the dialects, and I did not run them.

| Point | SQLite | PostgreSQL | Snowflake |
|---|---|---|---|
| Days between dates | `julianday(b) - julianday(a)` | `b - a` on `DATE` columns | `DATEDIFF(day, a, b)` |
| Integer / integer | Cuts to an integer | Cuts to an integer | Keeps decimals |
| Division by zero | Returns null | Raises an error | Raises an error |
| Key constraints | Foreign keys need a pragma | Enforced | Primary and foreign keys are not enforced on standard tables |

In PostgreSQL, subtracting two `TIMESTAMP` values gives an interval, so cast to `DATE` first. For money, cast the budget to `NUMERIC` there. In variant 3, Snowflake needs `FLOOR(total_cents / people)`, because its division keeps decimals.

**Follow-ups:**

1. **Unequal split:** Divide each percentage by the total percentage of its project. This also works when the percentages do not add up to 100. I ran this query in SQLite on a small case. It assumes one row per employee and project.

   ```sql
   SELECT a.project_id, a.employee_id,
          1.0 * p.budget * a.allocation_pct
              / NULLIF(SUM(a.allocation_pct) OVER (PARTITION BY a.project_id), 0) AS share
   FROM project_assignments AS a
   JOIN projects AS p ON p.project_id = a.project_id;
   ```

2. **Split by days worked:** Give each assignment a `joined_on` and a `left_on` date, and use the person's days as the weight. An open assignment ends at the project end, or at the report date when the project has no end date. A planned end date in the future therefore counts planned days. I ran this query in SQLite on a small case too.

   ```sql
   WITH worked AS (
       SELECT a.project_id, a.employee_id, p.budget,
              SUM(julianday(COALESCE(a.left_on, p.end_date, :as_of))
                  - julianday(a.joined_on)) AS days
       FROM project_assignments AS a
       JOIN projects AS p ON p.project_id = a.project_id
       GROUP BY a.project_id, a.employee_id, p.budget
   )
   SELECT project_id, employee_id,
          1.0 * budget * days
              / NULLIF(SUM(days) OVER (PARTITION BY project_id), 0) AS share
   FROM worked;
   ```

   Overlapping periods of one person would count twice, so merge them first.

3. **More than 90 days of personal work:** The duration must come from the assignment dates. Sum the days per employee and project, and put the 90-day test in `HAVING`. Ask whether separate periods may be added together.

4. **Hours next to each share:** A project member has many timesheet rows. Joining them before the headcount repeats the member, and joining them after the shares repeats the share. Sum the hours to one row per project and employee first, and then join the two results on both ids.

5. **Billions of rows in Snowflake:** Read only the needed columns, because storage is by column. Filter projects by `end_date` early, so that the engine can skip micro-partitions whose date range cannot match. The raw comparison on `end_date` helps that pruning, while the date difference alone does not. Think about a clustering key only when the table is very large and most queries filter on that column. Store the share rows as a table when many reports read them. Check the query profile for a join that produces more rows than expected, and for spilling to disk.

6. **Data checks:** I check that ids are unique and that every assignment finds its employee and project. I also check that no end date is before its start date and that no budget is null or negative. I count the projects without people. The strongest check is a reconciliation, where the shares of each project add up to its budget.

7. **Data model for a daily report:** I use one dimension table for employees and one for projects, plus a bridge table with one row per project, employee and period. A fact table then holds one row per project and employee with the share. The daily job recomputes only the projects whose budget or staffing changed, and it replaces all rows of such a project together. One new member changes the share of everyone on the project, so updating a single row would be wrong. If the report must show past values, I keep history rows with valid-from and valid-to dates.

**Pitfalls:**

- `COUNT(*)` after a `LEFT JOIN` counts 1 for a project without people. Counting a column of the right table gives 0.
- Integer division turns a budget of 1 for two people into 0. Multiply by `1.0` or cast.
- SQLite hides a division by zero as null, so a test there does not prove that `NULLIF` is present. PostgreSQL and Snowflake raise an error without it.
- `SELECT DISTINCT name` merges different people with the same name.
- `AVG(budget)` per employee ignores the split and answers a different question.
- `end_date IS NOT NULL` alone lets in projects with a planned end in the future.
- `COALESCE(end_date, CURRENT_DATE)` would count running projects as completed.
- A filter on `shares` in the `WHERE` clause of reading B would drop employees without projects. Put such a filter in the `ON` clause.

**How to say it in the interview:**

1. "The schema is open, so let me write three tables and state the key of each one."
2. "I want to confirm three rules. Completed means an end date that has passed, 90 days is strict, and a person with two roles counts once."
3. "For the first query I need employees for whom a matching project exists. I use `EXISTS`, so nobody appears twice."
4. "For the second query I first ask about the grain. I count people per project, divide the budget, and then average per employee."
5. "Let me trace a small case with a 90-day project, a 91-day project, a project with no people and a person with two roles."
6. "To verify, I check that the shares of each project add up to its budget. For a real warehouse I would store the share table and rebuild only the projects that changed."
