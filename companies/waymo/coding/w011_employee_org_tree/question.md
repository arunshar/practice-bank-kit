# w011: Employee tree with subtree score and capped insertion

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** software engineer | **Level:** not stated | **Round:** phone screen | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Aug 2026). The report itself is a short summary. The source page expands it into the full statement that is restated below.

## Problem

You keep the reporting lines of a company. Each employee has a unique number, the eid. Everyone has one direct manager, except the CEO, who has none. The CEO is therefore the root of the reporting tree.

The FTE score of an employee counts the people in that employee's organization. It includes the employee, their direct reports and all indirect reports.

Nobody may have more than `k` direct reports. Write a class that starts from a list of employees and supports three operations.

- **`SCORE eid`:** Print the FTE score of the employee.
- **`ADD new_eid manager_eid`:** Hire a new employee into the organization of `manager_eid`. The new employee reports to that manager when the manager has fewer than `k` direct reports. Otherwise go down through the manager's organization one level at a time, and use the first employee with fewer than `k` direct reports. Print the eid of the direct manager that was chosen.
- **`PARENT eid`:** Print the eid of the direct manager, or `-1` for the CEO.

**Text input:** The first line is `n k q`. The next `n` lines are `eid parent_eid`, and the CEO has `parent_eid = -1`. The last `q` lines are operations. Each operation prints one line.

**Interface for the exercise:**

- `OrgTree(records, k)` takes a list of `(eid, parent_eid)` pairs. It has the methods `score(eid)`, `add(new_eid, manager_eid)` and `parent(eid)`, and each one returns the value to print.
- `run_commands(text, tree_type=OrgTree)` parses the text input and returns the printed values as a list of integers.
- `FastAddOrgTree` and `DeepOrgTree` have the same interface as `OrgTree`. They belong to the follow-ups, so finish `OrgTree` first.

## Examples

**Example 1 (from the source, with one line restored):**

```text
Input
3 2 5
1 -1
2 1
3 1
SCORE 1
ADD 4 1
SCORE 1
PARENT 4
SCORE 2

Output
3
2
4
2
2
```

Employee 1 already has two reports, so employee 4 goes under employee 2. The source page prints only `3 2 4 2`, which is four values for five operations. The last value, `SCORE 2 = 2`, is missing there.

**Example 2 (added for this bank):** Start with `k = 2` and the pairs `(1,-1) (2,1) (3,1) (4,2) (5,2)`. `ADD 6 1` prints 3, because employee 2 is also full and employee 3 is on the next level. `ADD 7 1` prints 3 again. `ADD 8 1` prints 4.

**Example 3 (added for this bank):** Start with `k = 2` and the pairs `(1,-1) (9,1) (3,1)`. `ADD 5 1` prints 9. Employees 9 and 3 are on the same level, and 9 became a report first.

## Constraints

- `1 <= n, q <= 2 * 10^5`
- `1 <= k <= 2 * 10^5`
- The starting employees form a valid tree, and nobody starts with more than `k` direct reports.
- In `ADD`, `new_eid` does not exist yet and `manager_eid` does exist.

## Variants

1. **As asked in the interview:** The task was a class with no text input. The first part computed the score. The second part inserted a new employee under the limit `k`. The interviewer did not require any order among employees on the same level.
2. **As written on the source page:** The three operations arrive as text, and the order within a level is fixed so that the output has one correct value.

## Follow-ups

1. How would you find the insertion spot faster? Implement it as `FastAddOrgTree`.
2. How would you update the scores after an insertion? The report says that this was discussed and not coded.
3. (Added for this bank.) The reporting tree may be one very long chain. Can every operation stay fast? Implement it as `DeepOrgTree`.
4. (Added for this bank.) What changes if an employee can leave the company?

## Assumptions

- **Order within a level:** Direct reports are visited in the order in which they joined their manager. For the starting employees, this is the order of the input lines. A level is read by visiting the reports of the first employee on the level above, then those of the second, and so on.
- **The limit:** An employee with exactly `k` direct reports is full. An employee with `k - 1` has room for one more.
- **Input order:** An employee's line may come before the line of their manager.
- **Employee numbers:** An eid is a non-negative integer, and 0 is allowed. The source does not state a range. `-1` is only the marker for "no manager".
- **Bad input:** The source promises valid input. This bank still raises `ValueError` for an unknown or negative eid, a duplicate eid, a missing or second CEO, a cycle, `k < 1`, a starting employee over the limit, or a malformed text line. A rejected operation changes nothing.
- **Sizes:** The code does not enforce the upper bounds on `n`, `q` and `k`. The text parser also accepts `q = 0`.
