# p006 AI review answers

The candidate has three planted bugs, and `test_solution.py` catches all of them. Line numbers refer to the original `ai_candidate.py`. The original candidate fails 9 of the 34 tests. The function `can_finish` has no bug of its own, but it uses the graph builder that holds Bug 1.

**Bug 1:** `_build`, lines 38 and 39. The code removes repeated edges from the successor sets, but it still counts every copy in `indegree`.

- **What is wrong:** Two copies of `[u, v]` add two to the count of `v`. The set holds `v` once, so placing `u` subtracts only one. The count never reaches zero, and the code reports a cycle that does not exist. Every function that uses the counts is affected. Only `is_valid_order` is safe, because it ignores them.
- **Minimal input:** `topological_order(2, [[0, 1], [0, 1]])`
- **Wrong output:** `[]`
- **Right output:** `[0, 1]`
- **Second symptom:** `find_cycle(2, [[0, 1], [0, 1]])` returns `[-1]`, which is not even a label. The right output is `[]`.
- **Third symptom:** `can_finish(2, [[0, 1], [0, 1]])` returns `False`. The right output is `True`. The limits of Problem 2 rule out a repeated pair, but the assumptions in `question.md` say that repeats count once.
- **Caught by:** `Base.test_own_examples`, `Base.test_uneven_repeats_from_two_predecessors`, `CourseForm.test_repeated_pair_counts_once`, `Variants.test_find_cycle`, `Large.test_deep_chain_at_the_limits` and `AgainstBruteForce.test_random_graphs` catch it.
- **Why an LLM makes this mistake:** The prompt says that a repeated edge counts as one rule, and a set looks like a complete answer to that. The usual Kahn template then adds one to the count without checking whether the set changed.

```diff
-        successors[u].add(v)
-        indegree[v] += 1
+        if v not in successors[u]:
+            successors[u].add(v)
+            indegree[v] += 1
```

It is also correct to store successors in lists and keep every copy in both structures, as `solution.py` does.

**Bug 2:** `smallest_labels_earliest`, line 179. The starting list is not a valid heap.

- **What is wrong:** The list holds negated labels in the order `0, -1, -2, ...`, which is decreasing. A min-heap needs its smallest value at index 0, so the first `heappop` returns label 0 when it should return the largest ready label. The function then puts label 0 last. The base function builds its list in increasing order, and a sorted list is already a heap, so the same pattern is safe there.
- **Minimal input:** `smallest_labels_earliest(2, [])`
- **Wrong output:** `[1, 0]`
- **Right output:** `[0, 1]`
- **Caught by:** `Variants.test_smallest_labels_earliest` catches it with `n = 3` and no edges, where the candidate returns `[1, 2, 0]`. `AgainstBruteForce.test_every_graph_on_three_vertices` and `AgainstBruteForce.test_random_graphs` also catch it.
- **Why an LLM makes this mistake:** It copies the working pattern from the base function and negates the labels to get a max-heap. The negation reverses the sorted order, and nothing in the code shows that the first version depended on that order.

```diff
     ready = [-v for v in range(n) if outdegree[v] == 0]
+    heapq.heapify(ready)
     backwards: list[int] = []
```

**Bug 3:** `is_valid_order`, line 102. The code calls `order.index` twice for every edge, which makes the check quadratic.

- **What is wrong:** `order.index(u)` scans the list from the front, so the check costs $O(V \cdot E)$ in the worst case. The answers are right, but the module docstring claims that every function scales to $10^5$ vertices. The right cost is $O(V + E)$.
- **Minimal input:** Correctness never fails, so the proof is a timing. Use a chain with `n = 20_000`, `edges = [[v, v + 1] for v in range(n - 1)]` and `order = list(range(n))`.
- **Wrong output:** The candidate returns `True` after about 2.3 seconds on the machine that built this card. The time grows about four times when `n` doubles (0.14, 0.59 and 2.27 seconds for 5,000, 10,000 and 20,000 vertices).
- **Right output:** The function should return `True` in about 0.01 seconds. The fixed version takes less than 0.1 seconds at `n = 100_000`.
- **Caught by:** only `Variants.test_order_checker_reads_each_label_a_few_times` catches it. That test passes a sequence that counts how often its items are read. For a chain of 400 vertices it allows fewer than 4,000 reads, and the candidate needs 160,801. No other test sees the bug, because every returned value is right.
- **Why an LLM makes this mistake:** The one-line check reads like the definition of a valid order, and it passes every small test. The scan is hidden inside a method call, so the line looks like constant work per edge.

```diff
+    position = {v: index for index, v in enumerate(order)}
     return all(
-        order.index(u) < order.index(v) for u in range(n) for v in successors[u]
+        position[u] < position[v] for u in range(n) for v in successors[u]
     )
```

**Other tests to consider:** A timing test on a chain of $10^5$ vertices would also expose Bug 3, but a slow machine can make such a test fail without a bug. Counting the reads gives the same verdict on every machine.

**Scoring:** There are 3 bugs. Give one point for finding each bug, one point for a failing input or timing that proves it, and one point for a correct small fix. The total is 9 points.

- **8 to 9 points:** This is a strong result. It includes the slow check in Bug 3 and a measurement that proves it.
- **5 to 7 points:** This is a passing result. The usual gap is Bug 3, which never returns a wrong value, or a fix without a proof.
- **0 to 4 points:** Practice this card again. Trace a repeated edge by hand, check what each heap starts with, and state the cost of every line inside a loop.

Take away one point for each correct piece of code that you report as a bug. The list in `topological_order` that skips `heapify` is one example, because it is already sorted.
