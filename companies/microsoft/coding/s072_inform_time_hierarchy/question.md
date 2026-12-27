# s072: Longest inform time in an employee hierarchy, with validation

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** Software Engineer | **Level:** untagged | **Round:** technical phone screen | **Difficulty:** untagged | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Sep 2026). The question write-up gives the full statement, two examples and the limits. A trend table lists the same question by title and keywords only. The report says that the question had five follow-up parts, and it does not describe any of them.

**Round context:** The report gives a length of 45 minutes, but its own time split adds up to more. The candidate spent about 15 minutes on past projects and then got two coding questions. The first was a variant of a simple string question, and this was the second. Time was tight, and the candidate added in a reply that it ended before the third follow-up. The reply also says that the question text was long, so reading it took time, and that all the code had to be written from scratch. The report compares the question to Course Schedule (LeetCode 207) combined with Time Needed to Inform All Employees (LeetCode 1376).

## Problem

A company has `n` employees with labels `0` to `n - 1`.

- `manager[i]` is the label of the person whom employee `i` reports to. The head of the company is the root and has `manager[i] = -1`.
- `inform_time[i]` is the time that employee `i` needs to pass a message on. All direct reports of `i` hear it together when that time is over.

The root knows some news at time 0, and everyone passes it down at once. An employee hears the news after the sum of `inform_time` over all managers on the path from the root to that employee. The employee's own `inform_time` is not part of that sum.

Write `max_inform_time(n, manager, inform_time) -> int`. Build the hierarchy and return the largest time at which any employee hears the news.

The input may be broken, so check it too. Return `-1` when at least one of these is true:

- The reporting lines contain a cycle.
- The number of roots is not exactly one.
- Some `manager[i]` lies outside the range from `-1` to `n - 1`.
- Some employee cannot be reached from the root.

Also write `solve(text) -> str` for the text form of the input. The text holds `n`, then the `n` manager values, then the `n` inform times. The result is the answer as text.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine.

| # | `n` | `manager` | `inform_time` | Result | Reason |
|---|---|---|---|---|---|
| 1 | 6 | `[2,2,-1,2,2,2]` | `[0,0,1,0,0,0]` | 1 | Employee 2 is the root and tells everyone after 1 unit |
| 2 | 4 | `[1,2,0,-1]` | `[0,0,0,0]` | -1 | Employees 0, 1 and 2 form a cycle |
| 3 | 6 | `[-1,0,0,1,1,2]` | `[3,5,1,9,9,9]` | 8 | Employees 3 and 4 hear at 3 + 5, and their own 9 is left out |
| 4 | 1 | `[-1]` | `[7]` | 0 | The root knows the news at the start |
| 5 | 3 | `[-1,0,-2]` | `[1,1,1]` | -1 | The value -2 is out of range |

Example 1 as text is `"6\n2 2 -1 2 2 2\n0 0 1 0 0 0\n"`, and `solve` returns `"1"`.

## Constraints

- `1 <= n <= 2 * 10^5`
- `0 <= inform_time[i] <= 10^4`
- The source warns that the answer may not fit in 32 bits.
- The hierarchy may be one long chain.

## Variants

The source gives no separate variant. The report itself mentions computing distances from the root to the nodes, so the first follow-up below covers that form.

## Follow-ups

The source does not say what the five follow-ups were. These five are my guesses at likely ones, and each has code.

1. **All times:** Return the time at which each employee hears the news. Write `arrival_times(n, manager, inform_time) -> list[int]`. Example 3 gives `[0,3,3,8,8,4]`.
2. **The slowest path:** Return the employees from the root to the last person who hears. Write `slowest_chain(n, manager, inform_time) -> list[int]`. Example 3 gives `[0,1,3]`.
3. **Name the problem:** Return the employees on a cycle, so that someone can fix the data. Write `find_cycle(n, manager) -> list[int]`. Example 2 gives `[0,1,2]`.
4. **One call at a time:** Employee `i` now needs `inform_time[i]` for each direct report and speaks to one report at a time. Everyone chooses their own calling order. Return the earliest possible finish. Write `one_at_a_time_inform_time(n, manager, inform_time) -> int`. Example 3 gives 13.
5. **Changing times:** The reporting lines stay fixed, but single inform times change often, and the longest time is read after each change. Write `InformTimeTracker(n, manager, inform_time)` with `set_time(employee, minutes)` and `longest()`. In example 3, `set_time(2, 10)` changes the longest time from 8 to 13.

## Assumptions

- **Wrong lengths:** A list that does not have `n` entries gives `-1`, and so does text with the wrong number of values. The statement does not mention this case, but the code in the source does the same.
- **Malformed values:** `n < 1`, a negative inform time, and a value that is not an `int` raise `ValueError`. `True` and `False` count as malformed. These inputs break the stated limits, so they are caller errors.
- **Upper limits:** The code does not reject an `n` or a time above the stated limits.
- **Text input:** Blank text gives an empty string, as in the source. Only ASCII digits with an optional sign are accepted, and any other token raises `ValueError`.
- **Zero times:** An inform time of 0 is valid, and the reports hear at the same moment as their manager. A valid company in which every time is 0 returns 0.
- **People without reports:** Their inform time may be above 0, and it never counts.
- **Self manager:** An employee who is their own manager is a cycle of length one.
- **Invalid input in follow-ups 1, 2, 4 and 5:** The two list functions return an empty list, `one_at_a_time_inform_time` returns `-1`, and `InformTimeTracker` raises `ValueError`.
- **Ties in `slowest_chain`:** The chain ends at the smallest label among the employees who hear last.
- **`find_cycle`:** Each employee in the result is followed by their own manager. The result is the cycle that holds the smallest label, and it starts at that label. No cycle gives an empty list. An out-of-range manager only ends a chain here. A list of the wrong length raises `ValueError`, because an empty list would wrongly say that the data has no cycle.
