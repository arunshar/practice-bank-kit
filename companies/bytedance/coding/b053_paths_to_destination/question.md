# b053: Does every walk from a source end at the destination

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE (TikTok infrastructure) | **Level:** untagged | **Round:** third coding question of a four-round loop | **Reported month:** Oct 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported ByteDance interview (Oct 2026). The candidate's own text is one sentence, which asks whether every path ends at the destination. The three conditions, the text format and the example come from the question card in the source. The card matches the standard problem "All Paths from Source Lead to Destination", and its hints and test cases were not available. A quarterly trend table also lists the question, but it gives only a title and two keywords.

## Problem

You get a directed graph with `n` vertices, labeled 0 to `n - 1`, and a list of `m` edges `(u, v)`. You also get two vertices, `source` and `destination`.

A walk starts at `source` and follows one outgoing edge at each step. It may choose any outgoing edge, and it stops only at a vertex that has none. Decide whether every such walk stops after a finite number of steps, and stops at `destination`.

The question card lists three conditions, and the answer is true only when all of them hold.

- Every vertex that `source` can reach and that has no outgoing edge is `destination`.
- `source` cannot reach any directed cycle, because a walk could go around it forever.
- `destination` has no outgoing edge.

Write `leads_to_destination(n, edges, source, destination) -> bool`.

The program on the card reads text and prints `true` or `false`. Line 1 holds `n` and `m`. Each of the next `m` lines holds one edge `u v`. The last line holds `source` and `destination`. Write `solve(text) -> str` for this form.

## Examples

This example comes from the source.

| n | edges | source | destination | answer |
|---|---|---|---|---|
| 4 | `[(0,1),(0,2),(1,3),(2,3)]` | 0 | 3 | `True` |

These examples are mine.

| n | edges | source | destination | answer | reason |
|---|---|---|---|---|---|
| 3 | `[(0,1),(0,2)]` | 0 | 2 | `False` | The walk 0, 1 stops at the wrong vertex. |
| 4 | `[(0,1),(1,2),(2,1),(1,3)]` | 0 | 3 | `False` | A walk can go between 1 and 2 forever. |
| 2 | `[(0,1),(1,1)]` | 0 | 1 | `False` | The destination has a self-loop. |
| 5 | `[(0,1),(2,3),(3,2)]` | 0 | 1 | `True` | The source cannot reach the cycle or vertex 4. |
| 1 | `[]` | 0 | 0 | `True` | The walk has zero steps and is already at the destination. |

The first example in the text form is my layout of the source example:

- Input: `"4 4\n0 1\n0 2\n1 3\n2 3\n0 3\n"`
- Output: `"true"`

## Constraints

- $1 \le n \le 10^4$ and $0 \le m \le 10^4$.
- Self-loops and repeated edges can occur.
- The source rebuilt these limits from the standard problem, so the interviewer did not confirm them.

## Variants

The source shows no variant. The trend row gives only the title, so it adds no new rule. These two variants are mine, for practice.

1. **Stop at the first visit:** The walk now ends as soon as it reaches `destination`, even when that vertex has outgoing edges. Decide whether every walk must reach `destination` in a finite number of steps. This bank uses `every_walk_visits(n, edges, source, destination) -> bool`.
2. **All sources at once:** Return every vertex that would give `True` as the source, under the base rules. This bank uses `sources_that_lead(n, edges, destination) -> list[int]`.

## Follow-ups

The source shows no follow-up. All of these are mine.

1. When the answer is false, return a walk that proves it. This bank uses `find_bad_walk(n, edges, source, destination) -> list[int] | None`.
2. Why does the search need three states, and not only a visited set?
3. Is the third condition necessary, or do the first two already imply it?
4. The number of different walks can grow exponentially. Why is the running time still linear?
5. Solve the problem without depth-first search.
6. Edges are now added one at a time. When can the answer change?

## Assumptions

1. **Source equals destination:** The source does not discuss this case. The conditions still decide it, so the answer is `True` exactly when that vertex has no outgoing edge.
2. **Destination not reachable:** The answer is `False`. Every walk then stops elsewhere or never stops.
3. **Self-loops:** A self-loop is a cycle of length one. It makes the answer `False` only when the source can reach it.
4. **Repeated edges:** A repeated edge has the same effect as one copy.
5. **Unreachable parts:** Cycles and dead ends that the source cannot reach do not matter.
6. **Bad input:** These inputs raise `ValueError`: `n` below 1, a label outside `0..n-1`, a value that is not a plain integer, and an edge without exactly two labels. The whole edge list is checked, even the part that the source cannot reach.
7. **Text form:** Blank lines are ignored. Every other line must hold exactly two numbers made of the ten ASCII digits, and there must be exactly `m + 2` such lines. Any other text raises `ValueError`. The output has no newline.
8. **Limits:** The code does not enforce the upper limits, because they are not confirmed.
9. **Stop at the first visit:** When the source equals the destination, the walk ends at once and the answer is `True`.
10. **All sources:** The list is in increasing order. It is empty when `destination` has an outgoing edge.
11. **Bad walk:** The list starts at `source` and follows real edges. Either its last vertex is a dead end other than `destination`, or its last vertex is the first repeat and closes a cycle. Any such walk is accepted, and `None` means that the base answer is `True`.
