# l046: Order tasks by prerequisites, then find the distance between two nodes

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE, infrastructure | **Level:** Senior | **Round:** virtual onsite coding | **Reported month:** Oct 2026 | **Mentions:** 1 report, also named in the trends report

**Source:** a reported LinkedIn interview (Oct 2026). The report was posted in October 2026 and labels its interview window as July to September 2026. It gives only one short sentence for the main problem and one for the follow-up. The source adds a formal version of the main problem and says that its input format, limits and cycle rule are assumptions.

## Problem

You have `n` tasks, numbered `0` to `n - 1`. You also have a list of rules. A rule `[u, v]` says that task `u` has to come before task `v`.

Return a list that holds every task exactly once and respects every rule. When several lists work, any one of them is accepted. When the rules contradict each other because they form a cycle, return an empty list.

Write `valid_order(n, edges)`. The source passes both values in one JSON object with the keys `n` and `edges`, and it returns the order as a JSON array.

## Examples

Examples 1 and 2 come from the source's formal version. Examples 3 and 4 are mine.

**Example 1:** Input `n = 4`, `edges = [[0, 1], [1, 2], [2, 3]]`. Output `[0, 1, 2, 3]`.

**Example 2:** Input `n = 2`, `edges = [[0, 1], [1, 0]]`. Output `[]`.

**Example 3:** Input `n = 4`, `edges = [[2, 0], [2, 0], [0, 3]]`. One accepted output is `[1, 2, 0, 3]`. The repeated rule changes nothing, and task 1 can stand anywhere.

**Example 4:** Input `n = 3`, `edges = [[1, 1]]`. Output `[]`, because task 1 would have to come before itself.

## Constraints

These limits come from the source's formal version, and they are not confirmed as interview wording:

- $1 \le n \le 10^5$
- There are 0 to $2 \cdot 10^5$ rules.
- $0 \le u, v < n$
- The graph may be disconnected. Repeated rules and rules of the form `[u, u]` are allowed.

## Variants

The source shows no variants. These readings of the follow-up are mine, because "distance" was not defined:

1. **Direction ignored:** Edges can be walked both ways. Use `fewest_edges_between(n, edges, source, target, ignore_direction=True)`.
2. **Longest route:** The graph has no cycle, and you want the largest number of edges on a route. Write `most_edges_between(n, edges, source, target)`.
3. **Costs on edges:** The graph has no cycle, and each edge is `[u, v, cost]`, where a cost may be negative. Return the smallest total cost. Write `least_cost_between(n, weighted_edges, source, target)`.

## Follow-ups

**From the source:** Find the distance between two given nodes. The report says to do this with DFS, while the trends report lists BFS among the keywords. Neither one defines the distance. This entry asks for two functions:

- `fewest_edges_between(n, edges, source, target)` works on any directed graph, including one with cycles.
- `fewest_edges_acyclic(n, edges, source, target)` works on a graph without cycles. Write this one with DFS, as the report asks.

My examples for the distance use the edges `[[0, 1], [1, 2], [2, 3], [0, 3]]` with `n = 5`:

| source | target | fewest edges | most edges |
|---|---|---|---|
| 0 | 3 | 1 | 3 |
| 0 | 2 | 2 | 2 |
| 3 | 0 | `None` | `None` |
| 4 | 4 | 0 | 0 |

**Likely next questions (mine):**

1. Why is a plain DFS with a visited set wrong for the fewest edges?
2. What changes when there are many distance queries?
3. How would you report the tasks that form the cycle?
4. How would you return the smallest order when several are valid?
5. How would you run the tasks on many workers, and how many rounds are needed?

## Assumptions

- **Edge direction:** `[u, v]` means that `u` comes first, and a route goes from `u` to `v`.
- **Order choice:** Any valid order is accepted, so the tests check the rules and not one fixed list.
- **Empty list:** `n` must be at least 1, so an empty list can only mean a cycle.
- **Distance:** The base meaning is the fewest directed edges from `source` to `target`.
- **Same node:** The distance from a node to itself is 0, even when the node has an edge to itself.
- **No route:** Every distance function returns `None`. The value -1 could be a real cost in variant 3.
- **Cycles in the distance functions:** `fewest_edges_between` accepts cycles. The other three raise `ValueError` when the graph has a cycle anywhere, even one that no route touches.
- **Repeated edges:** They count as one connection. With costs, the cheaper copy decides the answer.
- **Bad input:** A label outside `0` to `n - 1`, a label that is not an integer, a boolean, an edge of the wrong length or a cost that is not a finite number raises `ValueError`.
- **Cost arithmetic:** Integer costs are exact at any size. Decimal costs are added as floats, so they can round, and every total must stay within the float range.
- **Input data:** The functions do not change the caller's lists.
