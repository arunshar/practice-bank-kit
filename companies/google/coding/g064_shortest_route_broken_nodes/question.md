# g064: Shortest graph route that avoids broken nodes

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE, level L4, round onsite coding round 1, reported Sep 2026 (interview between Jul and Sep 2026), mentions 1. Source: a reported Google interview (Sep 2026).

## Problem

You get an undirected graph with `n` nodes labeled `0` to `n-1`, stored as an adjacency list. Some nodes are broken, and you get them as a set. You also get a start node and a destination node.

Find the shortest route from the start to the destination that never steps on a broken node. Report its length as the number of nodes on the route, with the start and the destination both counted. Every edge has the same cost, and the graph may contain cycles.

Return `-1` when no such route exists. Also return `-1` when the start or the destination is broken. When the start and the destination are the same working node, the answer is `1`.

## Input format in the practice version

The first line holds `n m`. The next `m` lines each hold one edge `u v`. Then comes `b`, the count of broken nodes, followed by a line with the `b` broken ids (this line is empty when `b` is 0). The last line holds `start destination`.

## Examples

**Example 1:** `n = 5`, edges `0-1, 1-2, 0-3, 3-4, 4-2`, broken `[1]`, start `0`, destination `2`. The answer is `4`. Node 1 is broken, so the route 0, 1, 2 is closed. The best open route is 0, 3, 4, 2, which has 4 nodes.

**Example 2 (derived):** The same graph with no broken nodes gives `3`, through 0, 1, 2.

**Example 3 (derived):** The same graph with broken `[1, 4]` gives `-1`, because both routes are closed.

## Constraints

- `1 <= n <= 2 * 10^5` and `0 <= m <= 2 * 10^5`.
- The edge list may contain parallel edges and self-loops.

## Variants

- **Return the route:** Return one shortest valid route as a list of nodes, or nothing when none exists.
- **Read the practice format:** Parse the text input above and print the answer.

## Follow-ups

- **Broken nodes become passable:** The interviewer asked what changes if the route may pass through broken nodes. The report does not state the exact rule, so this bank covers three readings.
  - Reading A: broken nodes are ordinary nodes, with no limit.
  - Reading B: use as few broken nodes as possible, and break ties by route length.
  - Reading C: use at most `k` broken nodes, and minimize route length under that budget.

## Assumptions

- **Length unit:** Length counts nodes, so a route with `e` edges has length `e + 1`.
- **Same start and destination:** A working node that is both start and destination gives `1`. If it is broken, the answer is `-1`.
- **Broken list:** The broken list may repeat an id, and every id lies in `0` to `n-1`.
- **Self-loops and parallel edges:** These never shorten a route, so the solver keeps them and BFS skips them naturally.
- **Follow-up endpoints:** In readings B and C, a broken start or destination counts toward the broken total, the same as any other node on the route.
- **Follow-up output for reading B:** The function returns the pair (broken count, node count), or `(-1, -1)` when the destination is unreachable.
- **Single query:** Each call answers one start and destination pair. Many queries are discussed in the solution, not coded.
