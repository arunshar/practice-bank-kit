# u019: Minimum edge reversals to root a directed tree

- **Kind:** coding
- **Topic:** graph traversal, topological order and union-find
- **Difficulty:** hard
- **Roles:** SWE
- **Level:** not given
- **Round:** online assessment, 90 minutes
- **Reported month:** May 2026 (last asked 31 May 2026)
- **Mentions:** 1 between May and Oct 2026
- **Source:** a reported Uber interview (May 2026)

**What the source holds:** One question page gives the requirements, a signature, three examples with answers, and two variants. Its one-line introduction and its requirements disagree on the direction of the edges. The Assumptions section settles that point.

## Problem

You get a directed graph with `g_nodes` nodes, numbered from 1 to `g_nodes`. It has `g_nodes - 1` directed edges, and edge `i` goes from `g_from[i]` to `g_to[i]`. If you ignore the directions, the graph is a tree.

You may reverse any edge, and each reversal costs 1. For a chosen root `r`, the cost of `r` is the smallest number of reversals after which every edge points away from `r`. In other words, a walk that starts at `r` and follows the edge directions can reach every other node.

Return the smallest cost over all choices of `r`.

```python
def min_reversals(g_nodes: int, g_from: list[int], g_to: list[int]) -> int: ...
```

## Examples

These three examples come from the source.

| g_nodes | g_from | g_to | Answer | Reason |
|---|---|---|---|---|
| 4 | `[1, 2, 3]` | `[4, 4, 4]` | 2 | Root 2 needs 1→4 and 3→4 reversed. Roots 1 and 3 also cost 2. |
| 4 | `[1, 1, 3]` | `[2, 3, 4]` | 0 | Every edge already points away from node 1. |
| 4 | `[2, 2, 4]` | `[1, 3, 3]` | 1 | Root 2 only needs 4→3 reversed. |

These two examples are mine.

| g_nodes | g_from | g_to | Answer | Reason |
|---|---|---|---|---|
| 1 | `[]` | `[]` | 0 | A single node has no edges. |
| 5 | `[1, 3, 3, 5]` | `[2, 2, 4, 4]` | 2 | The path is 1→2←3→4←5. Root 3 needs 1→2 and 5→4 reversed, and no root does better. |

## Constraints

- `len(g_from) == len(g_to) == g_nodes - 1`.
- Hidden tests go up to `g_nodes = 10^5`. The source says that a simple solution passes the visible tests and then times out on the hidden ones.
- No edge joins a node to itself.
- The edges form a tree when directions are ignored.

## Variants

1. **Cost of every root:** Some versions ask for a list in which entry `r` is the cost of root `r`. The nodes are often numbered from 0. The source compares this version to LeetCode 2858.

   ```python
   def reversals_from_every_root(n: int, edges: list[list[int]]) -> list[int]: ...
   ```

2. **Fixed root, opposite direction:** There are `n` cities numbered 0 to `n - 1` and `n - 1` one-way roads that form a tree. Return the fewest roads to reverse so that every city can reach city 0. Here `n` is at most `5 * 10^4`. The source compares this version to LeetCode 1466.

   ```python
   def min_reorder(n: int, connections: list[list[int]]) -> int: ...
   ```

3. **Every root, opposite direction:** The introduction on the source page words the goal this way. For each node `r`, find the fewest reversals after which every node has a directed path to `r`. The source gives no signature, so the one below is mine.

   ```python
   def reversals_toward_every_root(n: int, edges: list[list[int]]) -> list[int]: ...
   ```

The source gives no examples for the variants. These examples are mine, with nodes numbered from 0.

| n | edges | Variant 1 | Variant 2 | Variant 3 |
|---|---|---|---|---|
| 4 | `[[0,3],[1,3],[2,3]]` | `[2, 2, 2, 3]` | 1 | `[1, 1, 1, 0]` |
| 4 | `[[1,0],[1,2],[3,2]]` | `[2, 1, 2, 1]` | 1 | `[1, 2, 1, 2]` |

## Follow-ups

The source lists no separate follow-ups. These are my own, and an interviewer could ask any of them.

1. Return every root that reaches the smallest cost: `cheapest_roots(g_nodes, g_from, g_to) -> list[int]`.
2. Each edge has its own reversal cost. What changes?
3. When is the answer 0, and can you check that case faster in practice?
4. One edge flips direction at a time, and you must report the new minimum after each flip. How do you avoid starting over?
5. The graph has more than `n - 1` edges, so it is no longer a tree. What changes?

## Assumptions

- **Direction:** Edges must point away from the root. The introduction on the source page says the opposite, but the requirements, the signature comment and all three examples use "away". In the first example the "toward" reading would give 0 for root 4, while the stated answer is 2.
- **Return shape:** The base problem returns one integer. The list is variant 1.
- **Numbering:** The base problem and `cheapest_roots` count nodes from 1. The three variants count from 0.
- **Ties:** Several roots may share the smallest cost. The base problem returns only the cost. `cheapest_roots` returns all of them in increasing order.
- **Smallest input:** One node with no edges is valid and costs 0. Zero nodes is invalid.
- **Bad input:** The functions raise `ValueError` for a node count that is not an integer of at least 1, lists of the wrong length, a label out of range, a label that is not an integer, a self-loop, or edges that do not form a tree. The source promises valid input, so these checks are my addition.
- **Input safety:** The functions do not change the input lists.
