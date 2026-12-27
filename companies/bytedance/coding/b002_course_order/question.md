# b002: Course prerequisites: feasibility and a valid order

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE, Infra Eng | **Level:** mostly untagged, one report is 2027 new-grad SWE | **Round:** phone screen and onsite coding, 60 min | **Reported month:** Aug to Nov 2026 | **Mentions:** 10

**Source:** a reported ByteDance interview (Aug to Nov 2026). The question page was available without its approach section, and the listing card gave only a short summary. The onsite report named only "topological sort", so its detailed rules come from a practice version and not from the interviewer.

## Problem

A program has `num_courses` courses, labeled 0 to `num_courses - 1`. You also get a list of pairs `[a, b]`. Each pair says that course `b` has to be finished before course `a` can start.

Solve two forms of the problem.

1. **Feasibility:** `can_finish(num_courses, prerequisites) -> bool` tells whether a student can complete all the courses.
2. **Order:** `find_order(num_courses, prerequisites) -> list[int]` returns all the courses in an order that respects every pair. Any valid order is accepted. Return an empty list when no valid order exists.

## Examples

These two pair lists come from the source. The source gives only the pairs and whether a cycle exists, so the course counts and the outputs are mine.

| num_courses | prerequisites | can_finish | find_order |
|---|---|---|---|
| 2 | `[[1,0],[0,1]]` | `False` | `[]` |
| 3 | `[[1,0],[2,1]]` | `True` | `[0,1,2]` |

These examples are mine.

| num_courses | prerequisites | can_finish | find_order |
|---|---|---|---|
| 4 | `[[1,0],[2,0],[3,1],[3,2]]` | `True` | `[0,1,2,3]` or `[0,2,1,3]` |
| 3 | `[[1,1]]` | `False` | `[]` |
| 3 | `[]` | `True` | any arrangement of 0, 1, 2 |

This example comes from the source and belongs to the smallest-order variant below, where an edge `[u, v]` puts `u` before `v`.

- Input: `{"n":4,"edges":[[0,2],[1,2],[2,3]]}`
- Output: `[0,1,2,3]`

## Constraints

- The source gives no limits for the course form. Aim for a method that handles the limits of the next line.
- The practice version of the onsite report uses $1 \le n \le 10^5$ and $0 \le$ `len(edges)` $\le 2 \cdot 10^5$. Every endpoint is a valid vertex. Self-loops can appear, repeated edges cannot, and the graph can be disconnected.

## Variants

1. **Smallest order (onsite, Oct 2026):** `smallest_topological_order(n, edges) -> list[int]` takes edges `[u, v]` that mean `u` comes before `v`. When several orders are valid, return the lexicographically smallest one. Return `[]` when the graph has a directed cycle. The smallest-order rule comes from the practice version and is not confirmed by the report.
2. **Custom edge format (SRE coding round):** The task is a cycle check on a directed graph whose edges arrive in a custom format. The source does not describe the format. This bank uses `text_has_cycle(text) -> bool` with one `u -> v` edge per line.
3. **Execution order, then DFS:** Print a valid execution order of a dependency graph, and then detect a cycle with depth-first search. This bank uses `find_order_dfs(num_courses, prerequisites)` for the order and `find_cycle(num_courses, prerequisites)` for the courses of one cycle.
4. **Two pairings in a USDS loop:** The order form appears in round one beside a sliding-window string problem. A changed feasibility form appears in round two, before questions on monitoring, tracing and telemetry. The source does not say what was changed.
5. **2027 new-grad SWE first round:** A feasibility-style problem of moderate difficulty opens the loop, and a system design round comes next.
6. **USDS first round on HackerRank:** The task is the order form at medium level (LeetCode 210), and either edge direction is accepted. It sits between a project discussion and questions on ML foundations.
7. **Reversed graph (a practice suggestion in the source):** Build the arrows from each course to its prerequisites, and explain how the ordering logic changes. This bank uses `find_order_reversed(num_courses, prerequisites)`.

## Follow-ups

1. Write both algorithms, Kahn's algorithm and three-color DFS. When would you choose each one?
2. Return a valid order after you have answered the yes or no question.
3. Print the courses that form the cycle.
4. What happens when the same dependency is listed twice? Walk through a small input by hand.
5. The course problem can be only a warm-up for word ladder. Given two words and a word list, produce a shortest sequence of one-letter changes from the first word to the second. This bank uses `shortest_ladder(begin, end, words) -> list[str]`. Entry b007 covers that problem in full.

Follow-ups 1 to 3 and 5 come from the source. Follow-up 4 is my wording of the source's advice to practice duplicate dependencies and a dry run.

## Round notes

- **Slow start:** In one USDS screen, the candidate got stuck early and the interviewer supplied an outline of a topological sort. The finished code was accepted without a test run, but the rejection arrived later that day.
- **Practice plan from the source:** Write Kahn's algorithm from a blank file, practice three-color DFS separately, and switch between the two on request. Then go straight on to BFS shortest path on a word graph.
- **Dates:** The onsite report was posted in Oct 2026 for an interview between Apr and Jun 2026.

## Assumptions

1. **Edge direction:** A course pair `[a, b]` means that `b` comes before `a`. A graph edge `[u, v]` in the smallest-order variant means that `u` comes before `v`.
2. **Which order:** The course form accepts any valid order. Only `smallest_topological_order` has a tie rule, and it compares two orders at the first position where they differ.
3. **Repeated pairs:** A repeated pair is allowed and has the same effect as one copy.
4. **Self-loops:** A pair `[a, a]` is a cycle, so the answer is `False` or `[]`.
5. **Zero courses:** `can_finish(0, [])` is `True` and `find_order(0, [])` is `[]`. An empty list is therefore ambiguous only for zero courses.
6. **Bad input:** A negative or non-integer count, a label outside the range, a label that is not a plain integer, or a pair without exactly two labels raises `ValueError`.
7. **Cycle output:** `find_cycle` returns distinct courses, where each one comes before the next and the last comes before the first. It may return any cycle and may start at any course on it. It returns `[]` when there is no cycle, and a self-loop gives one course.
8. **Text format:** Each non-blank line has exactly one `->` with a non-empty name on both sides. Spaces around names are ignored, and names are compared exactly, including case. Any other line raises `ValueError`. Empty text has no cycle.
9. **Word ladder:** Each step changes exactly one position and keeps the length. Every word after the first one must be in the list, so a missing end word gives `[]`. The first word does not need to be listed. When both words are equal, the answer is that one word, even if the list lacks it. Any alphabet is allowed, and any shortest sequence is accepted.
