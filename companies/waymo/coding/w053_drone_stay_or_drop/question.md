# w053: Drone stay or drop assignment

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** not stated | **Round:** phone screen | **Reported:** Dec 2026 | **Difficulty:** not stated | **Mentions:** 1

**Source:** a reported Waymo interview (Dec 2026).

## Problem

Some drones hover over a grid. You get their start cells as `positions`, a list of `(row, col)` pairs. All start cells are different. A larger row number is lower down.

Every drone takes exactly one command:

- `stay` leaves the drone at `(row, col)`.
- `drop` moves the drone to `(row + 1, col)`.

The commands must satisfy two rules.

- **Final layout rule:** No two drones may end in the same cell. No two drones may end in the same row with columns that differ by exactly 1.
- **Drop rule:** A drone that starts at `(r, c)` may drop only if no drone starts at `(r+1, c-1)`, `(r+1, c)` or `(r+1, c+1)`. This rule looks at start cells and ignores where drones end.

Write `can_assign(positions)`. It returns `True` when some choice of commands satisfies both rules, and `False` otherwise.

The source also gives a text input form. The first line holds `n`, and each of the next `n` lines holds `r c`. The output is the word `True` or `False`. Write `solve_text(text)` for that form.

## Examples

Examples 1 to 3 come from the source. I wrote examples 4 to 7.

| # | Start cells | Output | Note |
|---|---|---|---|
| 1 | (0,0), (0,1) | True | One drone stays and one drops. |
| 2 | (0,0), (0,1), (1,0), (1,1) | False | No choice works. |
| 3 | (0,0) | True | A single drone can stay. |
| 4 | (0,0), (0,2) | True | The columns differ by 2, so both can stay. |
| 5 | (0,0), (0,1), (0,2), (1,3) | True | The middle drone of row 0 drops. |
| 6 | (0,0), (0,1), (1,-1), (1,2) | False | Neither drone of row 0 may drop. |
| 7 | (0,0), (0,1), (0,2), (0,3), (1,-1), (1,4) | False | The drones at columns 0 and 3 of row 0 may not drop. |

Example 1 in the text form is `"2\n0 0\n0 1\n"`.

## Constraints

- $1 \le n \le 10^5$
- $|r|, |c| \le 10^9$
- All coordinates are integers, and all start cells are distinct.

## Variants

The source shows no variants. I wrote these three for practice.

1. **Return the commands:** `plan_commands(positions)` returns `"stay"` or `"drop"` for each drone, in input order. It returns `None` when no valid choice exists. Any valid list is accepted.
2. **Fewest drops:** `fewest_drops(positions)` returns the smallest number of drones that must drop, or `None` when no valid choice exists.
3. **Count the choices:** `count_assignments(positions)` returns the number of valid command lists, modulo $10^9+7$.

## Follow-ups

The source shows no follow-ups. I wrote these.

1. Do you need a general constraint solver for this problem? Explain why or why not.
2. Remove the drop rule and keep only the final layout rule. Write `can_assign_without_drop_rule(positions)`.
3. Why is your method fast enough, and can any method be asymptotically faster?
4. Drones arrive one at a time, and you must answer after each arrival. What do you keep?

## Assumptions

- Rows may be negative. `drop` always adds 1 to the row.
- "Adjacent" means the same row and a column difference of exactly 1. Diagonal neighbors in the final layout are allowed.
- The drop rule covers all three cells under a drone, and it uses start cells only.
- A list with no drones is valid. `can_assign` returns `True`, `plan_commands` returns `[]`, `fewest_drops` returns `0` and `count_assignments` returns `1`.
- A repeated start cell breaks the input contract, so the functions raise `ValueError`.
- A cell that is not a pair of plain integers also raises `ValueError`. Booleans do not count as integers here.
- The functions do not enforce the $10^9$ bound, because larger integers work the same way.
- `solve_text` accepts blank lines at the end. It raises `ValueError` for a wrong line count, a wrong field count or a bad number. A number is made of ASCII digits with an optional leading minus sign.
