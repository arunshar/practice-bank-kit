# f068: Exact three-coloring of an undirected graph

**Kind:** coding | **Topic:** backtracking and recursion | **Difficulty:** untagged | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported:** Jul 2026 | **Mentions:** 1

**Source:** a reported Snowflake interview (Jul 2026). Only a title and two topic keywords were available. The statement below follows the standard form of the problem. The signatures, examples, limits, variants and follow-ups are ours.

## Problem

You get an undirected graph and three colors. Give every node one color so that the two ends of each edge have different colors. Return one such coloring, or report that none exists.

Write `three_color(n, edges, use_all=False)`.

- The nodes are the integers 0 to `n - 1`.
- `edges` holds pairs `(a, b)`. Each pair joins node `a` and node `b` in both directions.
- The result is a list of `n` colors from {0, 1, 2}, where position `v` holds the color of node `v`. The result is `None` when no valid coloring exists.
- `use_all=True` switches to the second reading of the word "exact" in the title. Each of the three colors must then appear on at least one node.

The answer must be exact. A coloring that breaks one edge is wrong, and `None` is allowed only when no coloring exists.

## Examples

All of these examples are ours. The source shows none. Any valid coloring is accepted.

1. `n = 4`, edges `(0,1) (0,2) (1,2) (1,3) (2,3)`. One answer is `[0, 1, 2, 0]`. Nodes 0 and 3 must match, because both see nodes 1 and 2.
2. `n = 4` with all six edges. The answer is `None`, because four nodes that all touch each other need four colors.
3. `n = 6`, where nodes 0 to 4 form a ring and node 5 touches all of them. The answer is `None`. The ring has odd length, so it needs three colors by itself, and node 5 then has none left.
4. `n = 3`, edges `(0,1) (1,2)`. One answer is `[0, 1, 0]`. With `use_all=True`, that list is not allowed, and one answer is `[0, 1, 2]`.
5. `n = 2`, edge `(0,1)`. One answer is `[0, 1]`. With `use_all=True`, the answer is `None`, because two nodes cannot show three colors.

## Constraints

The source gives no limits. These limits are ours.

- `n` is at least 0, and `edges` may be empty.
- Dense or tricky graphs have up to a few dozen nodes.
- Easy graphs, such as a long path or a long ring, can have tens of thousands of nodes. The code must not crash on them.
- A bad `n` or an unknown node label raises `ValueError`.

## Variants

These variants are ours.

1. **All three colors must appear:** Solve the task with `use_all=True`.
2. **Count the colorings:** Write `count_three_colorings(n, edges, use_all=False)`. It returns how many different valid colorings exist. Colors are named, so example 1 has 6 colorings. Example 4 has 12, and 6 of them use all three colors.
3. **Any number of colors:** Write `k_color(n, edges, k)`, which returns a coloring with colors 0 to `k - 1` or `None`.
4. **Check a coloring:** Write `is_valid_coloring(n, edges, colors, k=3, use_all=False)`, which returns True or False.

## Follow-ups

These follow-ups are ours. They are the questions that an interviewer is likely to add.

1. What is the worst-case running time, and can it be polynomial?
2. Why is the same question easy with two colors?
3. Which large graphs can you still solve quickly?
4. Some nodes already have a fixed color. What changes?
5. The graph has thousands of nodes and your search does not finish. What do you do?
6. How would you use several cores?
7. How would you test this code?

## Assumptions

- **Meaning of exact:** The source does not define it. We read it as an exact answer with at most three colors. The other reading, in which all three colors must appear, is `use_all=True`.
- **Output:** The function returns one coloring or `None`. A yes or no answer follows from that, and the count is a variant.
- **Which coloring:** Any valid coloring is fine. The tests check the rules and do not expect a certain list.
- **Self-loop:** An edge from a node to itself is legal input. No coloring can satisfy it, so the result is `None` and the count is 0.
- **Repeated edges:** Repeated or reversed pairs mean the same edge.
- **Empty graph:** `three_color(0, [])` returns `[]`, and the count is 1. With `use_all=True`, the result is `None` and the count is 0.
- **Few nodes:** With `use_all=True` and fewer than three nodes, the result is `None`.
- **Unconnected parts:** The graph may have several separate parts and nodes without edges.
- **Zero colors:** `k_color(n, edges, 0)` returns `[]` for the empty graph and `None` for any other graph.
- **Bad input:** `ValueError` covers a negative or non-integer `n` or `k`, a boolean used as a number, an edge that is not a pair, and a label outside 0 to `n - 1`. A bad edge raises even when a self-loop came first.
- **Bad coloring:** The checker returns False for a list of the wrong length or a color out of range.
