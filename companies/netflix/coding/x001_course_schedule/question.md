# x001: Order tasks that depend on each other

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: Software Engineer, Ads | level: L5 in one report, otherwise not stated | round: phone screen and onsite coding | reported month: Mar 2026 and Apr 2026 | mentions: 8 | difficulty: not stated

**Source:** This is a reported Netflix interview (Mar 2026 and Apr 2026). The Mar 2026 report names only the topic and some variants. The full statement below comes from the page of the Apr 2026 report, but that candidate's own text does not confirm the wording. A trend guide from the same source gives the count of 8 mentions. It also says that an Ads onsite coding round almost always uses either this question or x005.

## Problem

You have `n` tasks, and their labels are the integers from 0 to `n - 1`. You also have `m` dependencies. A dependency `u v` means that task `u` has to be finished before task `v` can start.

Find an order in which all `n` tasks can be done one after another without breaking any dependency. When more than one order works, any of them is accepted. When the dependencies form a cycle, no order works, and you must report that.

The reported version reads text and prints text.

- **Input:** The first line holds `n` and `m`. Each of the next `m` lines holds one dependency `u v`.
- **Output:** Print the `n` labels in a valid order, separated by spaces. Print `IMPOSSIBLE` when no order exists.

**Functions to write:**

- `task_order(n, edges) -> list[int] | None` returns a valid order, or `None` when no order exists. Each edge is a pair `(u, v)`.
- `solve(text) -> str` takes the whole input text and returns the line to print.

## Examples

**Example 1:** This example comes from the source.

```text
4 3
0 1
1 2
0 3
```

One valid output is `0 1 3 2`. The outputs `0 1 2 3` and `0 3 1 2` are also valid.

The other examples were written for this bank.

| `n` | Dependencies | Output | Reason |
|---|---|---|---|
| 2 | `0 1`, `1 0` | `IMPOSSIBLE` | Each task waits for the other. |
| 1 | none | `0` | One free task is a full order. |
| 3 | `2 0`, `2 0`, `0 1` | `2 0 1` | The repeated line changes nothing. |
| 2 | `1 1` | `IMPOSSIBLE` | A task cannot finish before itself. |

## Constraints

- $1 \le n \le 2 \times 10^5$. This limit comes from the source.
- $0 \le m \le 2 \times 10^5$. This limit also comes from the source.
- One chain of dependencies can be as long as `n`.

## Variants

The Mar 2026 report advises candidates to prepare Variants 1 and 2 and the running time of each. The trend guide also speaks of several variants and running time. The function names and the examples are this bank's.

1. **Several orders:** Return a few different valid orders. Write `several_orders(n, edges, limit)`. For Example 1 with limit 2, any two of the three valid orders are correct.
2. **Every order:** Print every valid order. Write `iter_orders(n, edges)`, which returns an iterator. For Example 1, it gives `[0,1,2,3]`, `[0,1,3,2]` and `[0,3,1,2]` in any sequence.
3. **Parallel courses:** Any number of tasks can run in the same round, and you want the fewest rounds. This is entry x022. The short form here is `parallel_rounds(n, edges)`, and it returns `[[0],[1,3],[2]]` for Example 1.

These variants were added for this bank and were not reported.

4. **Smallest order:** Return the valid order that is smallest when lists are compared from left to right. Write `smallest_order(n, edges)`. For Example 1, the answer is `[0,1,2,3]`.
5. **Count the orders:** Return the number of valid orders for a small `n` without listing them. Write `count_orders(n, edges)`. For Example 1, the answer is 3.
6. **Check an order:** Decide whether a proposed order is valid. Write `is_valid_order(n, edges, order)`.

The source also tags four public problems as related: Course Schedule, Course Schedule II, Alien Dictionary, and Sort Items by Groups Respecting Dependencies.

## Follow-ups

The first follow-up comes from the source. The others were written for this bank.

1. What is the running time of your method, and why? Give the running time of each variant too.
2. When no order exists, name the tasks of one cycle. Write `find_cycle(n, edges)`.
3. Can you solve the base problem in a second way? What can go wrong with it at the size limits?
4. A pool of worker threads runs the tasks. How do you hand them out?
5. Dependencies arrive one at a time. How do you reject one that would close a cycle?

## Assumptions

- **Direction:** `u v` means that `u` comes first. The source states this. Many public versions of the problem use the opposite direction.
- **Which order:** Any valid order is accepted. Only `smallest_order` has a tie rule.
- **Several orders:** The report's phrase for Variant 1 is short and unclear. This bank reads it as returning up to `limit` different valid orders. When fewer exist, return all of them. A limit of 0 gives an empty list.
- **Sequence of the listed orders:** The orders of Variants 1 and 2 may come in any sequence. Each order appears exactly once.
- **Self-loops:** The source does not exclude `u u`. It counts as a cycle with one task.
- **Repeated dependencies:** The source does not exclude them. A repeated line has no extra effect.
- **Zero tasks:** The functions accept `n = 0`, and its only order is the empty list. `solve` raises `ValueError` for it, because the source starts at 1.
- **No order:** `task_order`, `smallest_order` and `parallel_rounds` return `None`. `several_orders` returns `[]`, `iter_orders` gives nothing, and `count_orders` returns 0.
- **Bad graph input:** A negative or non-integer `n` or `limit`, an edge label that is not an integer from 0 to `n - 1`, or an edge that is not a list or tuple of two labels raises `ValueError`. A boolean does not count as an integer here.
- **Bad text input:** Tokens may be separated by any whitespace. Each token must use only the ten ASCII digits. A wrong number of pairs raises `ValueError`.
- **Upper limits:** `solve` raises `ValueError` when `n` or `m` is above $2 \times 10^5$. The other functions accept larger inputs.
- **Cycle output:** `find_cycle` may return any cycle and may start at any task on it. Each task has an edge to the next one, and the last has an edge to the first. The result is `[]` when there is no cycle.
- **Rounds:** Each task sits in its earliest possible round, and labels increase inside a round.
