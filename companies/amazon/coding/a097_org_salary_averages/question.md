# a097: Salary averages over an org chart

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** MLE | **Level:** MLE or Applied Scientist loop, exact level not stated | **Round:** onsite final-round coding, 30 minutes | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Jun 2026). A full question page was available. It does not say whether Part 2 covers only direct reports or everyone below the manager, so that choice below is mine and is not confirmed.

## Problem

You receive the staff list of a company as a list of records. Each record is `(employee, manager, salary)`. The `manager` field holds the ID of the person that the employee reports to, and it is `None` for a person at the top.

**Part 1:** Write `top_average_manager(records)`. For each manager, take the average salary of the people who report directly to that manager. Return the ID of the manager with the highest average. When two managers tie, return the ID that sorts first as a string. Return `None` when nobody has a direct report.

**Part 2:** Write `average_org_salary(records, manager)`. Return the average salary of everyone below the given manager at any depth, which means the direct reports, their reports, and so on. The manager's own salary is left out. Return `None` when the person has no reports.

The reported wording of Part 2 is thinner. It asks for the average salary of the manager's reports and does not say which ones. Ask the interviewer before you code.

## Examples

The source shows no examples, so all of these are mine. The rows that call `average_direct_salary` belong to Variant 1.

**Example 1:** This staff list is used in every row of the table.

| Employee | Manager | Salary |
|---|---|---|
| ana | None | 400 |
| bo | ana | 120 |
| cy | ana | 320 |
| di | bo | 100 |
| ed | bo | 140 |
| flo | cy | 210 |
| gus | flo | 200 |

| Call | Returns | Reason |
|---|---|---|
| `top_average_manager(records)` | `"ana"` | The direct averages are ana 220, bo 120, cy 210 and flo 200. |
| `average_org_salary(records, "ana")` | `181.666...` | The six people below ana earn 1090 in total. |
| `average_org_salary(records, "cy")` | `205.0` | flo and gus earn 410 in total. |
| `average_org_salary(records, "gus")` | `None` | gus has no reports. |
| `average_direct_salary(records, "ana")` | `220.0` | bo and cy earn 440 in total. |
| `average_direct_salary(records, "cy")` | `210.0` | flo is the only direct report. |
| `average_direct_salary(records, "gus")` | `None` | gus has no reports. |

**Example 2:** This is a tie. The records are `("root", None, 10)`, `("zed", "root", 10)`, `("amy", "root", 10)`, `("p", "zed", 50)` and `("q", "amy", 50)`. Both amy and zed have an average of 50, so `top_average_manager` returns `"amy"`.

**Example 3:** The records are `("solo", None, 70)`. `top_average_manager` returns `None`.

## Constraints

The source gives no limits, so I chose these.

- There are $0 \le n \le 2 \cdot 10^5$ records, and they can arrive in any order.
- A salary is an integer with $0 \le \text{salary} \le 10^{18}$.
- The reporting chain can be as long as $n$.
- Malformed input raises `ValueError`. The Assumptions section lists the cases.

## Variants

The source raises Variant 1 as the other reading of Part 2. I added the other four. `solution.py` covers all of them.

1. **Direct reports only in Part 2:** `average_direct_salary(records, manager)` returns the average salary of the people who report directly to the manager. It returns `None` when there are none.
2. **Manager included:** `average_org_salary(records, manager, include_manager=True)` also counts the manager's own salary. In Example 1 the result for ana is `1490 / 7`. A person with no reports then gets their own salary back.
3. **Every manager at once:** `all_org_averages(records)` returns a dictionary from each person with at least one report to the average from Part 2. In Example 1 it returns ana `1090 / 6`, bo `120.0`, cy `205.0` and flo `200.0`.
4. **Best whole organization:** `top_org_average_manager(records)` returns the manager with the highest average from Part 2, with the same tie rule as Part 1. In Example 1 the answer is `"cy"`, while Part 1 returns `"ana"`.
5. **Salaries that change:** `SalaryTracker(records)` offers `set_salary(employee, salary)` and `average(manager)`. Calls to the two methods are mixed, and the reporting lines stay fixed.

## Follow-ups

The source raises follow-ups 1 to 3. The others are mine.

1. In Part 2, do you mean only the direct reports, or the whole organization below the manager? How does your code change between the two?
2. What happens with a reporting cycle, or with a person listed as their own manager?
3. How do you treat people at the top, who have no manager?
4. What changes when you must answer Part 2 for many managers?
5. What changes when salaries are updated between queries?
6. What changes when people move to a new manager?
7. How do you handle other bad data, such as a manager with no record?
8. How do you solve both parts when the records do not fit on one machine?
9. How do you write both parts in SQL?

## Assumptions

- **Wider group in Part 2:** The source leaves the group open. I take it to be all direct and indirect reports, and Variant 1 covers direct reports only.
- **Manager's own salary:** It is left out by default, to match Part 1. Variant 2 counts it.
- **Ties:** Two averages tie only when they are exactly equal as fractions. The ID that sorts first as a Python string wins.
- **Zero salary:** A salary of 0 is valid, and the person still counts in the average.
- **Return value:** An average is a `float` with no rounding step added. Comparisons between managers are exact.
- **IDs:** An ID is a nonempty, case-sensitive string. Only `None` marks a person at the top, so an empty string raises `ValueError`.
- **Several people at the top:** This is allowed, and the company is then a set of separate trees.
- **Bad records:** These cases raise `ValueError`: a record that is not a tuple or list of three items, a repeated employee, a manager with no record of their own, a reporting cycle (including a person who manages themselves), and a salary that is negative or is not an integer. A `bool` is not an integer here.
- **When checks run:** Every function checks the whole list first, even when the bad record would not change the answer.
- **Unknown person:** A query or an update for an ID with no record raises `ValueError`.
- **Empty list:** Part 1 and Variant 4 return `None`, and Variant 3 returns an empty dictionary.
