# h014: Working hours register with promotions, salary and double pay

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** Aug 2026, and also Jul 2026 | **Mentions:** 2 | **Difficulty:** hard

**Source:** a reported Airbnb interview (Aug 2026). Only a short summary of the four levels was available. It gives no method signatures, no examples and no limits, so the interface below is ours.

## Problem

You write one in-memory `EmployeeRegister` class for an office. The levels unlock one at a time, and each level keeps the behavior of the earlier ones. Times and pay are whole numbers, and `pay` is the amount earned per time unit.

**Level 1:** Attendance.
- `add_employee(employee_id, position, pay)` adds an employee and returns `True`. It returns `False` when the id is already in use.
- `enter(employee_id, timestamp)` records that the employee comes in.
- `exit(employee_id, timestamp)` records that the employee leaves. An entry and its exit form one finished session.
- `total_time(employee_id)` returns the time spent in finished sessions, or `None` for an unknown id.

`enter` and `exit` return `True` when the event is recorded. They return `False` and change nothing when the id is unknown, when the event does not fit (a second entry in a row, or an exit without an entry), or when the timestamp is before the employee's last recorded event.

**Level 2:** Ranking.
- `top_employees(n)` returns the `n` employees with the most finished work time as pairs `(employee_id, time)`. Equal times are ordered by id, ascending.

**Level 3:** Promotions and salary.
- `schedule_promotion(employee_id, position, pay)` plans a new position and a new pay. Nothing changes yet. The promotion starts at the employee's next recorded entry. The method returns `False` for an unknown id, or when a promotion is already waiting.
- `current_role(employee_id)` returns `(position, pay)` as they are now, or `None` for an unknown id.
- `salary(employee_id)` returns the pay for all finished sessions, or `None` for an unknown id. Each session is paid at the pay that was active for it.

**Level 4:** Double pay.
- `add_grant_period(start, end)` registers a period that pays double, for all employees. A session is paid double only when the whole session lies inside one grant period. From this level on, `salary` includes the double pay.
- `double_pay_total()` returns the total double-pay compensation issued to all employees. This is the full doubled pay of every session that qualifies. `double_pay_total(extra_only=True)` returns only the part above the normal pay.

## Examples

The source gives no examples. All of these are ours, and they follow the choices in the Assumptions section.

**Example 1:** Attendance.

| Call | Result |
|---|---|
| `add_employee("ana", "engineer", 10)` | `True` |
| `add_employee("ana", "designer", 99)` | `False` |
| `enter("ana", 10)` | `True` |
| `enter("ana", 12)` | `False` |
| `total_time("ana")` | `0` |
| `exit("ana", 20)` | `True` |
| `exit("ana", 25)` | `False` |
| `total_time("ana")` | `10` |
| `enter("ana", 30)`, then `exit("ana", 45)` | `True`, `True` |
| `total_time("ana")` | `25` |
| `total_time("bob")` | `None` |

**Example 2:** Ranking. Bob worked 30, Ana worked 4 and then 6, Cal worked 10, and Dee never came in.

| Call | Result |
|---|---|
| `top_employees(2)` | `[("bob", 30), ("ana", 10)]` |
| `top_employees(10)` | `[("bob", 30), ("ana", 10), ("cal", 10), ("dee", 0)]` |
| `top_employees(0)` | `[]` |

**Example 3:** Promotion. Ana starts as an engineer with pay 10, and she has worked from 10 to 20.

| Call | Result |
|---|---|
| `schedule_promotion("ana", "lead", 20)` | `True` |
| `current_role("ana")` | `("engineer", 10)` |
| `salary("ana")` | `100` |
| `enter("ana", 30)` | `True` |
| `current_role("ana")` | `("lead", 20)` |
| `exit("ana", 40)` | `True` |
| `salary("ana")` | `300` |

**Example 4:** Double pay. This continues example 3.

| Call | Result | Reason |
|---|---|---|
| `add_grant_period(15, 25)`, then `salary("ana")` | `300` | The session from 10 to 20 is only partly inside. |
| `add_grant_period(30, 45)`, then `salary("ana")` | `500` | The session from 30 to 40 pays 400 in place of 200. |
| `double_pay_total()` | `400` | This is the full pay of that session. |
| `double_pay_total(extra_only=True)` | `200` | This is the part above the normal pay. |

## Constraints

- The source states no limits.
- `timestamp`, `pay`, `n`, `start` and `end` are whole numbers of at least 0.
- Ids and positions are non-empty strings.
- A bad argument, such as a negative number, raises `ValueError`. Ids are checked only in `add_employee`, and positions are checked only in `add_employee` and `schedule_promotion`. Anywhere else, an empty id counts as an unknown id, and an empty position matches nobody.
- A grant period has `start < end`. Any other pair raises `ValueError`.

## Variants

The source reports no variants. We added these four for practice.

1. **Ranking inside one position:** `top_employees(n, position)` lists only the employees who hold that position now.
2. **Promotion with a start date:** `schedule_promotion(employee_id, position, pay, not_before)` starts at the first recorded entry whose timestamp is at least `not_before`.
3. **Salary for a window:** `salary_between(employee_id, start, end)` pays only the part of each finished session that lies inside the window. For example, take pay 10 and sessions 10 to 20 and 30 to 40. The window from 15 to 32 pays 70. With a grant period from 10 to 20, the same window pays 120.
4. **One badge event:** The door sends the same event for entry and exit. `BadgeRegister.badge(employee_id, timestamp)` returns `"entry"`, `"exit"`, or `None` when nothing is recorded.

## Follow-ups

In the source, the later levels act as the follow-ups. It also advises you to test a second entry, an exit without an entry and totals over several sessions. It adds that pay should change only at the next entry, and that you should extend one model without rewriting earlier methods. We added these questions.

1. The register now has millions of sessions, and `salary` and `double_pay_total` are called all the time. What do you change?
2. The ranking is read after almost every exit. How do you avoid looking at every employee?
3. What changes if only the overlapping part of a session is paid double?
4. An employee forgets to badge out. How should the system handle it?
5. Events can arrive late or out of order. What breaks, and how do you fix it?
6. How do you make the class safe for several threads?

## Assumptions

The source leaves all of these points open. Each choice is ours, so ask about them in a real round.

1. **Double-pay total:** The total is the full doubled pay of the sessions that qualify. The other reading counts only the extra half, and `extra_only=True` returns it.
2. **Second promotion:** A second call to `schedule_promotion` returns `False` while the first promotion waits. It does not replace the first one.
3. **Promotion while inside:** The open session keeps its old pay. The promotion starts at the next entry after the exit.
4. **Rejected entry:** An entry that returns `False` does not start a promotion.
5. **Open session:** It counts for nothing until the exit is recorded. This holds for time, ranking and salary.
6. **Time order:** Timestamps of one employee never go down. Two employees have separate clocks.
7. **Touching and zero-length sessions:** An entry may have the same timestamp as the last exit. An exit may have the same timestamp as its entry, and that session has time 0 and pay 0.
8. **Ranking:** Employees with time 0 are listed. When `n` is larger than the number of employees, all of them are returned.
9. **Grant edges:** Both edges belong to the period, so a session from 10 to 20 lies inside a period from 10 to 20.
10. **Several grants:** A session that lies inside two periods is still paid double once. Two periods that touch or overlap do not join, so one single period must hold the whole session.
11. **Late grant:** A grant period also applies to sessions that finished before it was registered.
12. **Salary window:** The whole session decides whether double pay applies, and not the part inside the window.
