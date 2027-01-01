# g003: Course scheduling and dependency variants (topological ordering family)

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles engineering (untagged on the family summary), level early-career L3 and PhD intern for the merge variant, an engineering onsite for the damaged-node variant and an L4 onsite with no variant named, round onsite coding (the merge variant was the final onsite round, and the damaged-node variant was Round 1 of four), linked reports from Dec 2025 to Nov 2026 (last asked 13 Nov 2026), mentions 3, difficulty medium.

**Sources:** a reported Google interview (Aug 2026), which described a loop from Jan to Mar 2026, and a reported Google interview (Nov 2026). The question page links 6 related reports. That number covers every month, so it is not comparable with the mention count, which covers only the Aug to Oct 2026 window. The merge problem also has its own page, marked as a single report. It comes from a PhD intern interview, in a 45-minute onsite coding round last asked in Nov 2026, with medium difficulty.

## Problem

This family has three problems. In each one, some items must come before others.

### Part 1: Course ordering

You have `n` courses labeled `0` to `n - 1` and a list of prerequisite pairs. A pair `(c, p)` says that course `p` must be finished before course `c`. Return one order in which a student can take every course. If no such order exists because the rules form a cycle, return an empty list. Explain how you check that an order is valid, state the complexity, and write test cases.

### Part 2: Damaged nodes and a valid path

You have a directed dependency graph and a set of damaged nodes. A damaged node fails, and its failure spreads to everything that depends on it. Remove the damaged nodes and their downstream effects. Then produce a valid result on what survives. The interviewer wants either a valid processing order of the surviving nodes or a path between two given nodes that uses only surviving nodes. The candidate is expected to clarify the edge direction, the path endpoints, and what "broken" means before choosing an algorithm.

### Part 3: Merging two ordered sequences

You get two integer arrays `a` and `b`. The order inside each array is a precedence rule. For example, `a = [1, 3, 5]` says 1 comes before 3 and 3 comes before 5. A value that appears in both arrays is the same item. Decide whether the two arrays can merge into one sequence that keeps the relative order from both arrays. Return `false` when the rules conflict and `true` otherwise. The merged sequence holds no duplicates, so a value from both arrays appears once. Any valid merged order is acceptable if you also return it.

## Examples

Part 3, from the reports:

- `a = [1, 2, 3]`, `b = [2, 4, 5]` gives `true`. One valid merge is `[1, 2, 3, 4, 5]`.
- `a = [1, 6, 4]`, `b = [4, 1]` gives `false`. Array `a` puts 1 before 4, and array `b` puts 4 before 1.
- The PhD intern page uses the sequences `1, 2, 15, 8` and `2, 4, 7, 8`. The page gives no answer. By my own check they can merge, for example as `[1, 2, 15, 4, 7, 8]`. The merge is not unique, and the smallest one in list order is `[1, 2, 4, 7, 15, 8]`.
- The same page asks for a spoken walk through `[[1, 2], [1, 2]]`. By my own check the only merge is `[1, 2]`.

Part 1, added for practice:

- `n = 4`, pairs `[(1, 0), (2, 0), (3, 1), (3, 2)]` gives a valid order such as `[0, 1, 2, 3]`. The semester grouping is `[[0], [1, 2], [3]]`.
- `n = 3`, pairs `[(1, 0), (2, 1), (0, 2)]` gives `[]` because the pairs form a cycle.
- `n = 3`, pairs `[(2, 0)]` gives an order that includes the isolated course 1, and the grouping is `[[0, 1], [2]]`.

Part 2, added for practice. The edges are `0->1, 1->3, 3->5, 0->2, 2->4, 4->5, 2->3`.

- With node 1 damaged, nodes 1, 3 and 5 are unusable. The surviving order is `[0, 2, 4]`, and no clean path exists from 0 to 5.
- With nodes 1, 3 and 4 damaged, the path from 0 to 5 that crosses the fewest damaged nodes crosses exactly 1 (for example `0 -> 2 -> 4 -> 5`).

## Variants

1. Course ordering with a cycle check (Part 1).
2. Course ordering with a nested-list output (Part 1 follow-up).
3. Damaged nodes with downstream spread, then a surviving order or a clean path (Part 2).
4. Merging two ordered sequences (Part 3), which generalizes to `k` sequences.

## Follow-ups

1. Return the course order as a nested list. You must first ask what each inner list represents.
2. In the damaged-node problem, assume some damaged nodes must be passed through. Find a path that crosses the fewest damaged nodes.
3. For the merge problem, handle more than two arrays, and say what happens when one value repeats inside a single array.

The PhD intern page lists the next three follow-ups for the merge problem.

4. When is there only one possible merge? Show the one line of your main loop that has to change so that the code tests this. The practice function is `has_unique_merge(*sequences)`.
5. Among all valid merges, return the one that comes first in lexicographic order, and change your code to do it. The practice function is `smallest_merge(*sequences)`, and it returns `None` when no valid merge exists.
6. Trace your code out loud on `[[1, 2], [1, 2]]`.

**Advice from that page:** The short prompt leaves two points open, so ask about them. Can the same number occur twice in one input, and can there be more than two inputs? Describe your model in words before you write code, because an unusual model is hard to follow at first.

## Assumptions

- **Labels:** Courses and graph nodes are integers `0` to `n - 1`. A label outside that range is an input error and raises `ValueError`.
- **Pair direction:** A course pair `(c, p)` means `p` comes before `c`. A dependency edge `(u, v)` in Part 2 means `v` depends on `u`.
- **Cycle convention:** Part 1 returns an empty list when no full order exists. With `n = 0` it also returns an empty list, and `can_finish` reports true.
- **Duplicates and self-loops:** Repeated pairs are harmless. A self-loop `(c, c)` is a cycle.
- **Nested-list rule:** Inner list `k` holds every course whose longest prerequisite chain has length `k`. This takes each course in the earliest possible semester, which gives the minimum number of semesters with no per-semester cap. Each inner list is sorted.
- **Downstream effects:** A node is unusable when it is damaged or reachable from a damaged node along dependency edges.
- **Damaged path cost:** In Part 2 the clean path is the one with the fewest edges among paths that use only usable nodes. In the follow-up, damage does not spread, and the cost of a path is the number of damaged nodes on it, including the source and the target.
- **Merge semantics:** Equal values are the same item. A value repeated inside one array would have to come before itself, so the answer is `false`. Empty arrays merge trivially, and the empty sequence then counts as the one and only merge.
- **Comparing merges:** Lexicographic order compares two sequences at the first position where they differ, and the smaller number there wins. This follow-up needs values that can be compared, so the inputs are integers.
- **Ties:** Any valid order is a correct answer. Tests check validity and do not check one fixed order, except where only one order is valid.
