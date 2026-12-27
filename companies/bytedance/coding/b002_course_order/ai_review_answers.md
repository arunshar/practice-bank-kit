# b002 AI review answers

Do not read this file before you finish the review in `ai_review.md`. Line numbers refer to the original `ai_candidate.py`.

The original candidate passes 36 of the 43 tests. Bugs 1 and 2 cause all 7 failures. Bug 3 causes none of them.

**Bug 1:** A repeated pair is counted twice but stored once (`_build_graph`, lines 37 and 38).

- **What is wrong:** The successors are kept in a set, so a second copy of an edge disappears. The indegree is a plain counter, so it still goes up for the second copy. Removing the prerequisite lowers the count only once. The count never reaches 0, and the code reports a cycle that does not exist. Assumption 3 in `question.md` says that a repeated pair has the same effect as one copy.
- **Minimal input:** `find_order(2, [[1, 0], [1, 0]])`
- **Wrong output:** `[]`, and `can_finish` returns `False` for the same input.
- **Right output:** `[0, 1]`, and `can_finish` returns `True`.
- **Other functions with the same fault:** `find_order_reversed`, `smallest_topological_order` and `text_has_cycle` share this helper. For example, `text_has_cycle("a->b\na->b")` returns `True`, but the right answer is `False`. The depth-first functions build their own lists, so they are correct here.
- **Caught by:** `CourseForm.test_repeated_pairs`, `SmallestOrder.test_repeated_edges` and `TextForm.test_spacing_blank_lines_and_repeats`. The three random tests also fail, because they generate repeated edges.
- **Fix:** Keep both sides consistent. The simplest way is to store every copy.

```diff
-    successors: list[set[int]] = [set() for _ in range(count)]
+    successors: list[list[int]] = [[] for _ in range(count)]
     indegree = [0] * count
     for u, v in edges:
-        successors[u].add(v)
+        successors[u].append(v)
         indegree[v] += 1
```

  Change the return annotation to `tuple[list[list[int]], list[int]]` as well, and change "successor sets" in the docstring to "successor lists". A second good fix keeps the sets and raises the indegree only when `v` is not yet in `successors[u]`.

- **Why an LLM makes this mistake:** Sets and lists are both common in published versions of Kahn's algorithm. A model can mix the set from one version with the counter from another. The set also looks like careful handling of duplicates, so the code seems safer than it is.

**Bug 2:** The smallest-order variant sorts one wave at a time (`smallest_topological_order`, lines 119 to 129, with the sort on line 123).

- **What is wrong:** The code outputs every ready vertex in sorted order before it looks at the vertices that they unlock. A newly unlocked vertex must compete at once with the vertices that are still waiting. The output is a valid order, but it is not always the smallest one.
- **Minimal input:** `smallest_topological_order(3, [[0, 1]])`
- **Wrong output:** `[0, 2, 1]`
- **Right output:** `[0, 1, 2]`
- **Caught by:** `SmallestOrder.test_new_ready_vertex_beats_an_older_one` and `SmallestOrder.test_random_against_permutations`. The example in `question.md` still passes, so a check of that example alone does not reveal the bug.
- **Fix:** Use one min-heap for all the ready vertices. The first list is ascending, so it is already a valid heap.

```diff
+from heapq import heappop, heappush
@@
     while ready:
-        unlocked: list[int] = []
-        for u in sorted(ready):
-            order.append(u)
-            for v in successors[u]:
-                indegree[v] -= 1
-                if indegree[v] == 0:
-                    unlocked.append(v)
-        ready = unlocked
+        u = heappop(ready)
+        order.append(u)
+        for v in successors[u]:
+            indegree[v] -= 1
+            if indegree[v] == 0:
+                heappush(ready, v)
```

- **Why an LLM makes this mistake:** Processing a graph level by level is a very common pattern, and "sort each level" sounds like the same thing as "smallest order". The two agree on many small examples, including the one in the prompt.

**Bug 3:** The depth-first search rescans a prerequisite list from its start (`_depth_first`, line 85).

- **What is wrong:** Each time the search returns to a course, `next(...)` starts again at the first entry of `needs[course]` and skips all the finished entries. A course with $d$ prerequisites can cost about $d^2 / 2$ steps. The docstring promises O(V + E), but the worst case is quadratic. The results of `find_order_dfs` and `find_cycle` are always correct, so only the running time shows the bug.
- **Minimal input:** One course needs many others, and the search visits that course first. Use `find_order_dfs(d + 1, [(0, i) for i in range(1, d + 1)])`. With $d = 4$ the scan looks at 14 entries, and a linear scan looks at 4. The label matters. If the wide course has the last label, all its prerequisites are finished before the search reaches it, and one scan is enough.
- **Wrong result:** With 100,000 courses, which is within the stated limits, the call took about 46 seconds on the machine that built this card.
- **Right result:** The same correct order came back in about 0.07 seconds after the fix. Your times will differ, but doubling $d$ should double the time and not multiply it by four.
- **Caught by:** silent: no existing test catches it. The long-chain test gives each course at most one prerequisite, and the random graphs are tiny. The large random graph runs only against `smallest_topological_order`.
- **Fix:** Keep one iterator for each course on the path, so that each prerequisite is read once.

```diff
         path = [start]
+        remaining = [iter(needs[start])]
         while path:
             course = path[-1]
-            required = next((r for r in needs[course] if state[r] != DONE), None)
+            required = next((r for r in remaining[-1] if state[r] != DONE), None)
             if required is None:
                 state[course] = DONE
                 order.append(path.pop())
+                remaining.pop()
             elif state[required] == ACTIVE:
                 return [], path[path.index(required):][::-1]
             else:
                 state[required] = ACTIVE
                 path.append(required)
+                remaining.append(iter(needs[required]))
```

- **Test that catches it:** Add `import time` at the top of the test file and put this method in `CourseForm`. It compares a wide course with a chain that has the same number of pairs, so it does not depend on the speed of the machine. The ratio was about 140 or more with the bug and below 3 after the fix.

```python
    def test_wide_course_costs_about_the_same_as_a_chain(self):
        size = 20_000
        chain = [(i, i + 1) for i in range(size)]
        wide = [(0, i) for i in range(1, size + 1)]

        def seconds(function, pairs):
            start = time.perf_counter()
            function(size + 1, pairs)
            return time.perf_counter() - start

        for function in (find_order_dfs, find_cycle):
            with self.subTest(function=function.__name__):
                baseline = min(seconds(function, chain) for _ in range(3))
                self.assertLess(seconds(function, wide), 20 * baseline)
```

- **Why an LLM makes this mistake:** A recursive search keeps its place in the loop for free. When a model rewrites it with an explicit stack, it often keeps the vertex and forgets the position in the neighbor list. The answers stay correct, so nothing in the output warns the author.

**Scoring:** Count one bug as found only when you gave a failing input and the expected result. For Bug 3, a measured time or a clear step count is the proof.

- **3 bugs:** This is a strong pass. You found the silent bug by reading the code and checking the complexity claim, because the tests do not show it.
- **2 bugs:** This is a pass if both fixes are correct and small, and you said that green tests are not enough. Practice checking the cost of every scan inside a loop.
- **1 bug:** This is borderline. Run the tests earlier, and then trace each failing input by hand.
- **0 bugs:** This is a rework. Study `solution.md`, and then try the card again after a few days.

Take one level off if a fix broke a test that passed before. Take one level off if you rewrote whole functions without explaining the fault. Reporting a correct part as a bug also costs credit, unless you withdrew the claim after a check.
