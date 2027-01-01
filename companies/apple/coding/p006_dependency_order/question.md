# p006: Topological order of a directed graph

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** Software Engineer on distributed systems and compute infrastructure (ordering report), and Software Engineer (course report). **Level:** not stated. **Round:** sixth and last interview, a virtual onsite round (ordering report), and phone screen (course report). **Difficulty:** medium for Problem 2, and not tagged for Problem 1. **Frequency:** single report for Problem 2. **Reported month:** Mar, Aug and Oct 2026. **Mentions:** 3.

**Source:** These are reported Apple interviews.

- **Oct 2026, onsite (Problem 1):** The candidate named only the topic and finished about ten minutes early. The exact wording, the input format and the tie-break of Problem 1 come from a practice version in the source.
- **Aug 2026:** Only a title was available, and it calls the question a variant without saying what changed.
- **Mar 2026, phone screen (Problem 2):** The source gives the full statement, two examples and the limits.

## Problem

**Problem 1, smallest valid order:** A directed graph has `n` vertices with the labels `0` to `n - 1`. Each edge `[u, v]` is a rule that says `u` has to come before `v`.

Return an ordering of all `n` vertices that obeys every rule. If several orderings work, return the lexicographically smallest one. That means the first position holds the smallest label it can, then the second position does, and so on. If the graph contains a directed cycle, no ordering works, so return an empty list.

The input arrives as one JSON object, `{"n": n, "edges": [[u, v], ...]}`. The output is a JSON array.

The edge list may repeat an edge, and a repeated edge counts as one rule. An edge may join a vertex to itself. The graph may fall into several separate pieces.

**Problem 2, can every course be finished:** You have to take `numCourses` courses, and their labels are `0` to `numCourses - 1`. You also receive a list `prerequisites`. Each pair `[a, b]` in it says that course `b` has to be finished before you take course `a`.

The answer is `true` when some order lets you finish every course. The answer is `false` when no order does.

The pair order is the reverse of the edge order in Problem 1. The edge `[u, v]` puts its first label first, and the pair `[a, b]` puts its second label first. The source gives no function name, so this bank uses `can_finish(num_courses, prerequisites)`.

## Examples

**Problem 1:** These two examples come from the source.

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

**Problem 2:** The first two rows come from the source, and the others are mine.

| `numCourses` | `prerequisites` | Output | Reason |
|---|---|---|---|
| 2 | `[[0,1]]` | `true` | Course 1 is free from the start, and it opens course 0. |
| 2 | `[[0,1],[1,0]]` | `false` | Each course waits for the other one. |
| 4 | `[[1,0],[2,0],[3,1],[3,2]]` | `true` | The order 0, 1, 2, 3 works. |
| 4 | `[[1,2],[2,3],[3,1]]` | `false` | Course 0 is free, but the other three wait for each other. |
| 3 | `[]` | `true` | No course needs another one. |
| 1 | `[[0,0]]` | `false` | A course cannot come before itself. |

## Constraints

**Problem 1:**

- `0 <= n <= 10^5`
- `0 <= len(edges) <= 2 * 10^5`
- Both endpoints of every edge are valid labels.

**Problem 2 (from the source):**

- `1 <= numCourses <= 1000`
- `0 <= len(prerequisites) <= 1000`
- Every pair holds exactly two labels from `0` to `numCourses - 1`.
- No pair appears twice.

## Variants

The source shows no concrete variant. I added these to Problem 1 for practice, and each one has a function in the module.

1. **Any order:** Return any valid ordering, with no tie-break (`any_topological_order`).
2. **Check an order:** Decide whether a proposed ordering is valid (`is_valid_order`).
3. **Name the cycle:** Return the vertices of one directed cycle, or an empty list when there is none (`find_cycle`).
4. **Parallel rounds:** Unlimited workers each finish one vertex per round. Return the vertices of each round, with every vertex in its earliest possible round (`parallel_rounds`).
5. **Exactly one order:** Decide whether the graph has exactly one valid ordering (`has_unique_order`).
6. **Small labels early:** Put label 0 as early as possible, then label 1 as early as possible, and so on (`smallest_labels_earliest`). For `n = 4` and edges `[[3,0],[2,1]]` the answer is `[3,0,2,1]`, which differs from the base answer.

## Follow-ups

The source shows no follow-up for either problem. I expect these from an infrastructure or phone screen interviewer.

1. How does the caller tell an empty graph from a graph with a cycle?
2. Could you solve it with depth-first search, and what would go wrong at $10^5$ vertices?
3. The vertices are jobs with different run times. How soon can all of them finish?
4. How would a pool of worker threads run the jobs?
5. Edges now arrive one at a time. How do you reject the edge that would close a cycle?
6. The edge list does not fit in memory. What changes?
7. In Problem 2, the interviewer now wants a valid course order, or the courses that block each other. What do you add?

## Assumptions

- **Tie rule:** Whenever more than one vertex could come next, the smallest label goes next.
- **Empty graph:** For `n = 0` the answer to Problem 1 is `[]`. This looks the same as the cycle answer, and `find_cycle` tells the two apart.
- **No courses:** The source promises at least one course. The code also accepts `numCourses = 0` and returns `True`, because nothing is left to finish.
- **Self-loop:** An edge `[v, v]` is a directed cycle of length one, so the answer to Problem 1 is `[]`. The limits of Problem 2 allow the pair `[a, a]`, and it gives `False`.
- **Repeated edges:** They count once and never change an answer. The source rules them out for Problem 2, and the code accepts them there too.
- **Bad input:** The source promises valid labels. The code still raises `ValueError` when `n` or `num_courses` is negative or not an integer. It does the same for a label outside the valid range, for a boolean label, and for an edge or pair that does not hold two labels. JSON that is malformed or nested too deeply also raises `ValueError`. It does not enforce the upper size limits.
- **JSON output:** The array is written without spaces, as in the source examples.
- **Cycle output:** `find_cycle` may return any directed cycle and may start at any of its vertices. The first vertex is not repeated at the end.
- **Rounds:** Labels inside one round are in increasing order. A graph with a cycle gives `[]`, and so does an empty graph.
- **Exactly one order:** An empty graph has exactly one ordering, the empty one. A graph with a cycle has none, so the answer is `False`.
