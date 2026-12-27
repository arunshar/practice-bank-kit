# m057: Longest run of houses after each build

**Metadata:** kind coding | topic graph traversal, topological order and union-find | difficulty medium | roles SWE, MLE | level not stated | round online assessment | reported month May 2026 | mentions 1

**Source:** a reported Meta interview (May 2026). Only a one-line summary was available. It lists this task among the themes that rotate through the online assessment. It has no signature, no examples and no size limits. The roles, the round and the month come from the source for the banking theme, where this summary appears.

## Problem

A long street has one lot at every integer position. All lots start empty. You receive a list `positions`, and step `i` builds a house on the lot `positions[i]`.

A run is a group of houses on neighboring lots with no empty lot between them. Houses at 4, 5 and 6 form a run of length 3 when lots 3 and 7 are empty.

After each step, record the length of the longest run on the street. Return these lengths in a list with one entry per step.

Write `longest_run_after_each_build(positions)`.

## Examples

The source shows no examples. All of these are mine.

| `positions` | Result | Reason |
|---|---|---|
| `[2, 1, 3]` | `[1, 2, 3]` | Each new house extends the same run. |
| `[1, 3, 2]` | `[1, 1, 3]` | The house at 2 joins the houses at 1 and 3. |
| `[5, 9, 6, 8, 7]` | `[1, 1, 2, 2, 5]` | The last house joins 5 to 6 with 8 to 9. |
| `[4, 4, 5, 4]` | `[1, 1, 2, 2]` | A repeated build changes nothing. |
| `[0, -1, 1]` | `[1, 2, 3]` | The run passes through zero. |
| `[10, 20, 30]` | `[1, 1, 1]` | No two houses are neighbors. |
| `[]` | `[]` | There are no steps. |

## Constraints

- The source gives no limits. I use up to $10^5$ steps as a working size, so rescanning the street after every step is too slow.
- Positions are integers. They may be negative, very large or repeated. This is my choice, because the source does not say.

## Variants

The source names no variants. These three are mine.

1. **Return the run:** Write `longest_run_bounds_after_each_build(positions)`. Each entry is the pair `(first, last)` of the longest run after that step. The run with the smaller first position wins a tie. For `[8, 2, 9, 1]`, the result is `[(8, 8), (2, 2), (8, 9), (1, 2)]`.
2. **Last step with an exact length:** Write `last_step_with_exact_run(order, length)`. The street has lots 1 to `n`, and `order` lists each lot exactly once. Return the last step, counted from 1, after which some run has exactly `length` houses. Return -1 when no step has one. For `order = [3, 5, 1, 2, 4]`, a length of 1 gives 4, a length of 2 gives -1, and a length of 3 gives 4.
3. **Houses can be removed:** Write a class `Street(lot_count)` with lots 0 to `lot_count - 1`. The methods `build(position)` and `demolish(position)` each return the length of the longest run after the change. On a street with 5 lots, building 1, 2 and 3 returns 1, 2 and 3. Demolishing 2 then returns 1.

## Follow-ups

The source names no follow-ups. These five are mine.

1. Compare two ways to store the runs. What does each one cost?
2. After all the builds, many callers ask for the first step at which the longest run reached `k`. How do you answer quickly?
3. One step can now build every lot from `a` to `b`. What changes?
4. Houses can be removed, and positions can be any integer up to $10^{18}$. What do you do?
5. The assessment tests many hidden cases. Which cases would you check before you submit?

## Assumptions

- **Input format:** The input is one list of positions, and the output is one list of lengths. The source gives neither format.
- **Touching rule:** Two houses are neighbors only when their positions differ by exactly 1. Houses at 3 and 5 with lot 4 empty are two runs of length 1.
- **Repeats:** Building on an occupied lot changes nothing, and the step still gets an entry in the result. Demolishing an empty lot also changes nothing.
- **Zero-length rule:** An empty `positions` list gives an empty result. A `Street` with no houses has a longest run of 0, so demolishing the last house returns 0.
- **Tie rule:** The base problem returns a length, so ties need no rule. The bounds variant returns the run with the smallest first position.
- **Exact-length variant:** `order` must hold each of 1 to `n` once, and `length` must be from 1 to `n`. Anything else raises `ValueError`. An empty `order` therefore raises `ValueError` for every `length`.
- **Street limits:** `lot_count` must be at least 1. A position below 0 or at least `lot_count` raises `ValueError` and leaves the street unchanged.
- **Input types:** Every position, length and count must be an `int`. A `bool`, a float, a string or `None` raises `ValueError`.
- **Side effects:** No function changes its input list.
