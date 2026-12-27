# p006: Topological order of a directed graph

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** Software Engineer on distributed systems and compute infrastructure. **Level:** not stated. **Round:** sixth and last interview, a virtual onsite round. **Reported month:** Oct 2026, with a second mention in Aug 2026. **Mentions:** 2.

**Source:** This is a reported Apple interview (Oct 2026). The candidate named only the topic and finished about ten minutes early. The exact wording, the input format and the tie-break below come from a practice version in the source. Only a title was available for the Aug 2026 mention, and that title calls the question a variant without saying what changed.

## Problem

A directed graph has `n` vertices with the labels `0` to `n - 1`. Each edge `[u, v]` is a rule that says `u` has to come before `v`.

Return an ordering of all `n` vertices that obeys every rule. If several orderings work, return the lexicographically smallest one. That means the first position holds the smallest label it can, then the second position does, and so on. If the graph contains a directed cycle, no ordering works, so return an empty list.

The input arrives as one JSON object, `{"n": n, "edges": [[u, v], ...]}`. The output is a JSON array.

The edge list may repeat an edge, and a repeated edge counts as one rule. An edge may join a vertex to itself. The graph may fall into several separate pieces.

## Examples

These two examples come from the source.

| Input | Output |
|---|---|
| `{"n":4,"edges":[[0,2],[1,2],[2,3]]}` | `[0,1,2,3]` |
| `{"n":2,"edges":[[0,1],[1,0]]}` | `[]` |

These examples are mine.

| Input | Output | Reason |
|---|---|---|
| `{"n":4,"edges":[[3,0],[2,1]]}` | `[2,1,3,0]` | Labels 2 and 3 can both go first, and 2 is smaller. |
| `{"n":3,"edges":[[2,0],[2,0]]}` | `[1,2,0]` | The repeated edge changes nothing. |
| `{"n":2,"edges":[[1,1]]}` | `[]` | A vertex cannot come before itself. |
| `{"n":3,"edges":[]}` | `[0,1,2]` | There are no rules, so the labels come out in order. |

## Constraints

- `0 <= n <= 10^5`
- `0 <= len(edges) <= 2 * 10^5`
- Both endpoints of every edge are valid labels.

## Variants

The source shows no concrete variant. I added these for practice, and each one has a function in the module.

1. **Any order:** Return any valid ordering, with no tie-break (`any_topological_order`).
2. **Check an order:** Decide whether a proposed ordering is valid (`is_valid_order`).
3. **Name the cycle:** Return the vertices of one directed cycle, or an empty list when there is none (`find_cycle`).
4. **Parallel rounds:** Unlimited workers each finish one vertex per round. Return the vertices of each round, with every vertex in its earliest possible round (`parallel_rounds`).
5. **Exactly one order:** Decide whether the graph has exactly one valid ordering (`has_unique_order`).
6. **Small labels early:** Put label 0 as early as possible, then label 1 as early as possible, and so on (`smallest_labels_earliest`). For `n = 4` and edges `[[3,0],[2,1]]` the answer is `[3,0,2,1]`, which differs from the base answer.

## Follow-ups

The source shows no follow-up. I expect these from a compute infrastructure interviewer.

1. How does the caller tell an empty graph from a graph with a cycle?
2. Could you solve it with depth-first search, and what would go wrong at $10^5$ vertices?
3. The vertices are jobs with different run times. How soon can all of them finish?
4. How would a pool of worker threads run the jobs?
5. Edges now arrive one at a time. How do you reject the edge that would close a cycle?
6. The edge list does not fit in memory. What changes?

## Assumptions

- **Tie rule:** Whenever more than one vertex could come next, the smallest label goes next.
- **Empty graph:** For `n = 0` the answer is `[]`. This looks the same as the cycle answer, and `find_cycle` tells the two apart.
- **Self-loop:** An edge `[v, v]` is a directed cycle of length one, so the answer is `[]`.
- **Repeated edges:** They count once and never change an answer.
- **Bad input:** The source promises valid labels. The code still raises `ValueError` for a negative or non-integer `n`, for a label outside `0` to `n - 1`, for a boolean label, for an edge that is not a pair, and for JSON that is malformed or nested too deeply to parse. It does not enforce the upper size limits.
- **JSON output:** The array is written without spaces, as in the source examples.
- **Cycle output:** `find_cycle` may return any directed cycle and may start at any of its vertices. The first vertex is not repeated at the end.
- **Rounds:** Labels inside one round are in increasing order. A graph with a cycle gives `[]`, and so does an empty graph.
- **Exactly one order:** An empty graph has exactly one ordering, the empty one. A graph with a cycle has none, so the answer is `False`.
