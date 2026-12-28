# n015: Four-level employee time tracking with promotions and double pay

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, MLE | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** last asked May 2026 | **Difficulty:** medium | **Mentions:** 3 (a separate trend count gives 2 for May to Oct 2026, and the two counts overlap)

**Source:** a reported Anthropic interview (May 2026). The source gives the method signatures, the rules of each level and one example. It gives no size limits and no failure values. Part of the answer is reused from the Airbnb bank (h014), which has a different double-pay rule.

## Problem

You write one in-memory class, `TimeTracker`, for an office. The levels unlock one at a time, and each level keeps the behavior of the earlier ones. The class name is ours. The method names, the arguments and the return types below come from the source, except where a line says "ours".

**Level 1:** Work sessions.
- `add_employee(name, position, hourly_salary) -> None` registers an employee with a starting rate. The first employee gets the id `"e1"`, the second gets `"e2"`, and so on. The numbering rule is ours.
- `clock_in(employee_id, timestamp) -> None` starts a work session.
- `clock_out(employee_id, timestamp) -> None` ends it. A clock-in and its clock-out form one finished session.
- A second `clock_in` before any `clock_out` is ignored. In some versions of the question this rule is missing, so read the visible tests.

**Level 2:** Totals and ranking.
- `get_total_work_time(employee_id) -> int` returns the summed length of the finished sessions.
- `top_k_workers(k) -> list[str]` returns the ids of the `k` employees with the most finished time, largest first. Equal totals are ordered by employee id, ascending.

**Level 3:** Promotions and pay.
- `set_promotion(employee_id, new_position, new_hourly_salary) -> None` plans a new position and a new rate. Nothing changes at the time of the call. Both start at the employee's next clock-in.
- `calculate_pay(employee_id, start, end) -> int` returns the money earned between `start` and `end`. Only clocked-in time counts, and each part is paid at the rate that was active then.
- `current_role(employee_id) -> tuple[str, int]` (ours) returns the position and the rate as they are now.

**Level 4:** Double pay.
- `set_double_pay(start, end) -> None` declares a window in which every employee earns twice the normal rate. Windows may overlap each other. Time that lies in several windows is still paid at two times the rate, and never at four times.
- `calculate_pay` now includes double pay. When only a part of a session lies in a window, only that part is doubled. The doubled rate is the rate active in that part, so a promotion applies first and the factor of two applies second.

## Examples

Example 1 comes from the source. The total of 4000 and the row before the double-pay call are ours, because the source shows only the three parts. Examples 2, 3 and 4 are ours.

**Example 1:** A promotion and a double-pay window. Employee `e1` starts with rate 10.

| Call | Result |
|---|---|
| `clock_in("e1", 100)`, then `clock_out("e1", 200)` | this session is paid at 10 |
| `set_promotion("e1", "Senior", 20)` | the promotion waits |
| `clock_in("e1", 300)` | the rate is now 20 |
| `clock_out("e1", 400)` | this session is paid at 20 |
| `calculate_pay("e1", 0, 500)` | `3000` |
| `set_double_pay(350, 450)` | |
| `calculate_pay("e1", 0, 500)` | `4000` |

| Part | Length | Rate | Pay |
|---|---|---|---|
| 100 to 200 | 100 | 10 | 1000 |
| 300 to 350 | 50 | 20 | 1000 |
| 350 to 400 | 50 | 40 | 2000 |

**Example 2:** Sessions and ranking. There are three employees, `e1`, `e2` and `e3`.

| Call | Result |
|---|---|
| `clock_in("e1", 0)`, then `clock_in("e1", 4)` | the second call is ignored |
| `get_total_work_time("e1")` | `0` |
| `clock_out("e1", 10)`, then `clock_out("e1", 12)` | the second call is ignored |
| `get_total_work_time("e1")` | `10` |
| `e1` works from 20 to 25, and `e2` works from 5 to 20 | both totals are now 15 |
| `top_k_workers(2)` | `["e1", "e2"]` |
| `top_k_workers(5)` | `["e1", "e2", "e3"]` |

**Example 3:** Overlapping windows. Employee `e1` has rate 10 and works from 0 to 100.

| Call | Result | Reason |
|---|---|---|
| `set_double_pay(20, 60)`, then `set_double_pay(50, 80)` | | |
| `calculate_pay("e1", 0, 100)` | `1600` | 60 units are doubled and 40 are not. |
| `calculate_pay("e1", 55, 90)` | `600` | 25 units are doubled and 10 are not. |

**Example 4:** The older `get_total_grant` call (variant 2). Employee `e1` has rate 10 and works from 0 to 100.

| Call | Result |
|---|---|
| `set_double_pay(20, 40)`, then `set_double_pay(60, 70)` | |
| `get_total_grant(30, 100)` | `200` |

## Constraints

- The source states no limits.
- `timestamp`, `hourly_salary`, `new_hourly_salary`, `k`, `start` and `end` are whole numbers of at least 0.
- Names and positions are non-empty strings.
- `start` is at most `end`.
- A bad argument or an unknown employee id raises `ValueError`.

## Variants

Variants 1, 2 and 3 come from the source. Variant 4 covers a point that the source leaves open.

1. **One rate per window:** Some recent versions promise that no promotion starts inside the window of `calculate_pay`, so a single rate covers the whole window. Write `calculate_single_rate_pay(employee_id, start, end)`, and raise `ValueError` when the promise is broken.
2. **Total grant:** Older versions had `get_total_grant(start, end)`, which returns the total bonus payout in the window. They promised that double-pay windows do not overlap. Our version accepts overlapping windows too.
3. **Ties by name:** Some versions order equal totals by name, ascending. `TimeTracker(tie_break="name")` selects this order.
4. **Open sessions:** `calculate_pay(employee_id, start, end, include_open=True)` also pays the session that is still running, as if it lasted until `end`.

## Follow-ups

The source shows no follow-ups. We added these.

1. `calculate_pay` is called millions of times, and new double-pay windows are rare. What do you change?
2. The ranking is read after almost every clock-out. How do you avoid looking at every employee?
3. Timestamps are in seconds and the salary is per hour. How do you return a whole number?
4. Windows can have different factors, such as 2 and 3. What does an overlap mean, and how do you compute it?
5. An event arrives late, with a timestamp in the past. What breaks, and how do you fix it?
6. How would you turn this class into a service that keeps its data and handles many callers?

## Assumptions

Each choice is ours unless a line says otherwise. Ask about these points in a live round, and check them against the visible tests in the assessment.

1. **Employee ids:** `add_employee` takes no id and returns `None` in the source, although other methods refer to an employee by id. The source example uses `"e1"`, so we number employees from 1 in the order they are added. Two employees may share a name.
2. **Id order:** Ids are compared as strings, so `"e10"` comes before `"e2"`.
3. **Unknown id:** Every method raises `ValueError`.
4. **Pay unit:** The rate counts per time unit. The source calls it an hourly salary, but its example multiplies the rate by plain time units.
5. **Events that do not fit:** A second `clock_in` and a `clock_out` without a `clock_in` are ignored, whatever their timestamp is. They do not start a promotion.
6. **Time order:** An event that fits must not be earlier than the employee's last recorded event. If it is, the method raises `ValueError` and changes nothing. Each employee has a separate clock.
7. **Edges:** The source describes windows as `[start, end]`, and its example uses half-open parts such as `[300, 350)`. We use half-open parts. Pay is measured by length, so both readings give the same amount.
8. **Touching and zero-length cases:** A clock-in may have the same timestamp as the last clock-out. A session, a pay window or a double-pay window of length 0 is allowed and adds nothing. Two touching double-pay windows act like one long window.
9. **Open session:** It adds nothing to the total time, the ranking, the pay or the grant until the clock-out. Variant 4 changes this for `calculate_pay`.
10. **Second promotion:** A new call replaces the promotion that waits.
11. **Promotion during a session:** The open session keeps its old rate to the end.
12. **Late double pay:** A window also applies to sessions that finished before the call. The source example works this way.
13. **Ranking size:** Employees with a total of 0 are listed. When `k` is larger than the number of employees, all of them are returned.
14. **Total grant:** The result covers all employees and holds only the part above the normal pay. The other reading counts the full doubled pay, which is exactly two times our result.
15. **One rate per window:** A promotion that starts exactly at `start` or at `end` is not inside. A promotion that starts at the employee's first clock-in is never inside, because no work came before it.
