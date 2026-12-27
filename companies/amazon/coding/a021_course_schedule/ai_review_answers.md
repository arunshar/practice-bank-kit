# a021 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 8 of the 10 existing tests. The two failing tests are `test_named_cases` and `test_random_against_brute_force`. Bug 1 and Bug 2 each break both of them, so both tests stay red until both bugs are fixed.

**Bug 1:** `smallest_order`, lines 106 to 113. The function takes the ready courses in waves, so the result is not always the smallest order.

- **What is wrong:** The code adds every ready course to the order before it looks at the courses that they release. A course released by the first member of a wave can have a smaller label than the next member. That course should go first, but it must wait for the next wave. The order is still valid, so only a test of the exact list shows the mistake.
- **Minimal input:** Call `smallest_order(3, [[1, 0]])`.
- **Wrong output:** `[0, 2, 1]`
- **Right output:** `[0, 1, 2]`
- **Caught by:** `test_named_cases`, in the case "course released early goes first", and `test_random_against_brute_force`.
- **Fix:** Keep all ready courses in one min-heap, and take one course at a time.

```diff
+import heapq
 from collections import deque
```

```diff
     while ready:
-        order.extend(ready)
-        released: list[int] = []
-        for done in ready:
-            for course in unlocks[done]:
-                unmet[course] -= 1
-                if unmet[course] == 0:
-                    released.append(course)
-        ready = sorted(released)
+        done = heapq.heappop(ready)
+        order.append(done)
+        for course in unlocks[done]:
+            unmet[course] -= 1
+            if unmet[course] == 0:
+                heapq.heappush(ready, course)
```

- **Why an LLM makes this mistake:** Processing a graph level by level is a very common pattern, and it is correct for the number of terms. Sorting each level looks like a natural way to add "smallest" to it. The result is right on the diamond and on simple chains, so a quick check passes.

**Bug 2:** `courses_on_cycles`, line 159. A course that needs itself is left out.

- **What is wrong:** The contract says that the pair `[a, a]` is a cycle with one course. The code keeps only components with at least two courses, and a course with only a self-need is a component of size one.
- **Minimal input:** Call `courses_on_cycles(1, [[0, 0]])`.
- **Wrong output:** `[]`
- **Right output:** `[0]`
- **Caught by:** `test_named_cases`, in the cases "course needs itself" and "self-need beside free courses", and `test_random_against_brute_force`.
- **Fix:** Check a lone course for an edge to itself.

```diff
-        if len(component) > 1:
+        if len(component) > 1 or start in needs[start]:
```

- **Why an LLM makes this mistake:** The usual summary of this method is "a component with more than one node contains a cycle". That sentence is true, but it does not cover self-loops. The other functions handle `[a, a]` without special code, so nothing in the file points to the missing case.

**Bug 3:** `find_cycle`, line 86. The search restarts the list of edges each time it returns to a course, so the time can be quadratic.

- **What is wrong:** The `for` loop starts again at the first edge of `unlocks[path[-1]]` after each child is finished. A course that unlocks d other courses has its list read d + 1 times, which costs about d²/2 steps. The docstring claims $O(V + E)$, and the constraints say that both counts can be large. The returned cycle is still correct.
- **Minimal input:** Use one course that unlocks all the others: `find_cycle(30_000, [[c, 0] for c in range(1, 30_000)])`. With only 4 courses, `find_cycle(4, [[1, 0], [2, 0], [3, 0]])` already reads 9 edges when 3 are enough.
- **Wrong output:** The call returns `[]` after about 450 million edge reads. It took about 5 seconds on the machine that built this card.
- **Right output:** The call returns `[]` after 29,999 edge reads. The fixed version took about 0.01 seconds on the same machine.
- **Caught by:** silent: no existing test catches it. The long tests use chains and rings, where each course unlocks at most one other. The dense test has only 60 courses.
- **Fix:** Keep one iterator per course on the path, so that each edge is read once.

```diff
         path = [start]
+        pending = [iter(unlocks[start])]
         while path:
-            for course in unlocks[path[-1]]:
+            for course in pending[-1]:
                 if color[course] == gray:
                     return path[path.index(course):]
                 if color[course] == white:
                     color[course] = gray
                     path.append(course)
+                    pending.append(iter(unlocks[course]))
                     break
             else:
                 color[path.pop()] = black
+                pending.pop()
```

- **Why an LLM makes this mistake:** A recursive search remembers its place in each edge list without any extra code. When a model rewrites the recursion as a loop, it must save that place itself. Forgetting it changes only the speed, because the colors still stop repeated visits.

**Missing test:** This method goes in `CourseScheduleTest`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate. The time limit is far above the correct running time, so a slow machine should not cause a false failure.

```python
    def test_one_course_that_unlocks_many(self):
        import time

        n = 30_000
        pairs = [[course, 0] for course in range(1, n)]
        began = time.perf_counter()
        self.assertEqual(find_cycle(n, pairs), [])
        self.assertLess(time.perf_counter() - began, 1.0)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong result and the right result. For Bug 3, the result is the running time or the number of edge reads.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice checking the stated complexity as well. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
