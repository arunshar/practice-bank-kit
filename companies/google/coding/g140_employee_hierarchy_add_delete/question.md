# g140: Employee hierarchy class with add, delete and manager replacement by seniority

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level early career (full-time), round onsite coding (Round 2), 45 minutes, last asked Jun 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (Jun 2026). The page rates the frequency as a single report. It gives the two main method signatures, the rules and the follow-ups, but no examples.

## Problem

Write a class that stores who reports to whom in a company. Everyone except the CEO has exactly one direct manager.

- **`addEmployee(employee_id, manager_id)`:** Add a new employee under a manager. The caller guarantees that the manager was added earlier.
- **`deleteEmployee(employee_id)`:** Remove the employee with this id.

The class must keep working in three harder cases.

1. The deleted employee is a manager.
2. The deleted employee is the CEO. The source leaves the rule open and names three choices: refuse the call, promote a direct report, or create a new root. You must choose one rule, say it and keep to it.
3. Somebody asks for an invalid structure, such as a loop in which two people are each other's manager.

Write this as `EmployeeHierarchy`. My version also has `moveEmployee(employee_id, new_manager_id)`, `getManager(employee_id)`, `getDirectReports(employee_id)` and `getCeo()`, because a loop needs a move and the tests need to read the chart. `getDirectReports` lists the earliest joiner first. `getManager` returns `None` for the CEO, and `getCeo` returns `None` for an empty chart. `len(chart)` gives the number of employees, and `employee_id in chart` tells whether the id is present.

## Examples

The source gives no examples, so all of these are mine. `addEmployee(1, None)` adds employee 1 as the CEO.

**Example 1:** deleting a manager and then the CEO.

| # | Call | Chart after the call |
|---|---|---|
| 1 | `addEmployee(1, None)` | 1 is the CEO |
| 2 | `addEmployee(2, 1)`, `addEmployee(3, 1)` | 2 and 3 report to 1 |
| 3 | `addEmployee(4, 2)`, `addEmployee(5, 2)` | 4 and 5 report to 2 |
| 4 | `deleteEmployee(2)` | 3, 4 and 5 report to 1 |
| 5 | `deleteEmployee(1)` | 3 is the CEO, and 4 and 5 report to 3 |

**Example 2:** loops. Start from the chart after step 3.

| Call | Result |
|---|---|
| `moveEmployee(2, 4)` | `ValueError`, because 4 reports to 2 |
| `moveEmployee(2, 2)` | `ValueError`, because nobody manages themselves |
| `moveEmployee(4, 3)` | 4 now reports to 3 |

## Constraints

The source gives no limits. I design for up to $10^5$ employees and for chains as long as the company, so nothing may depend on recursion depth.

## Variants

1. **Replacement by seniority (from the source):** Each employee also has a level, and a larger number means more senior. When a manager is deleted, the most senior person in that manager's group takes the manager's place. Equal levels go to the person who joined first. Write `SeniorityHierarchy` with `addEmployee(employee_id, manager_id, level)` and `getLevel(employee_id)`.
2. **Group means everybody below (mine):** The source does not say whether the group is the direct reports or the whole subtree. The main reading is direct reports. Use `SeniorityHierarchy(group="subtree")` for the other one.
3. **Refuse to delete the CEO (from the source's list of choices):** Use `EmployeeHierarchy(ceo_policy="reject")`.
4. **Check imported data (mine):** You receive a finished map from each person to their manager, and it may contain a loop. Write `find_reporting_cycle(manager_of)`, which returns the people on one loop, or an empty list when there is none. Each person in the list reports to the next one, and the last reports to the first. The list may start at any person on the loop.

**Example 3 (mine), for variants 1 and 2:** The CEO is 1 with level 9. Employees 2 (level 5), 3 (level 7) and 4 (level 7) join under 1 in that order. Then 5 (level 8) joins under 2.

| Call | Group is the direct reports | Group is the whole subtree |
|---|---|---|
| `deleteEmployee(1)` | 3 becomes CEO, because 3 and 4 tie and 3 joined first. 2 and 4 report to 3, and 5 still reports to 2. | 5 becomes CEO. 2, 3 and 4 report to 5. |

## Follow-ups

The source asks for manager deletion, CEO deletion, loops and seniority, which are covered above. The questions below are mine.

1. A manager has 50,000 direct reports. Can a delete avoid touching all of them?
2. An employee's level changes often. What has to change?
3. How would you list everybody below a manager, and how would you answer "is A above B" quickly?
4. Two threads call the class at once. What can break?
5. HR wants to undo the last delete. What would you store?

## Assumptions

- **CEO:** `manager_id` is `None` only for the first person in an empty chart. A second person without a manager raises `ValueError`.
- **Deleting a manager in the base version:** The direct reports move to the deleted person's own manager.
- **Deleting the CEO in the base version:** The direct report who joined first becomes the CEO, and the other direct reports now report to them. Deleting the last person leaves an empty chart.
- **Refuse policy:** The call raises `ValueError` only while the CEO still has direct reports.
- **Replacement:** The person who moves up keeps their own direct reports and also receives the deleted manager's other direct reports. A deleted person without reports is simply removed.
- **Errors:** An unknown id, a repeated id, an unknown manager or an id of `None` raises `ValueError`, and the chart does not change.
- **Joining order:** It is the order of the `addEmployee` calls. A person who was deleted and added again counts as a new joiner.
- **Ids and levels:** An id is any hashable value except `None`, and I use integers. Levels are integers, a missing level is 0, and the code does not check their type.
