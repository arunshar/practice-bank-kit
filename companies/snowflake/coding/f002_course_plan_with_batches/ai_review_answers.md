# f002 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 38 of the 41 tests. The three failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `find_cycle`, lines 120 and 121, returns the whole walk and not only the cycle.

- **What is wrong:** The walk starts at some blocked course and follows prerequisites until a course repeats. A blocked course may only depend on a cycle without being part of it. The walk then has a lead-in before it enters the cycle, and the function returns that lead-in too.
- **Minimal input:** `find_cycle(2, [[1, 0], [0, 0]])`
- **Wrong output:** `[0, 1]`. This claims that course 1 comes before course 0, but no pair says so.
- **Right output:** `[0]`
- **Caught by:** `BaseProblem.test_random_against_permutations`. The hand-written test with courses behind a cycle passes, because its walk happens to start on the cycle.
- **Fix:** Cut the path at the first visit of the repeated course, and then reverse it.

```diff
-    path.reverse()
-    return path
+    return path[path.index(course):][::-1]
```

- **Why an LLM makes this mistake:** The argument that the walk must repeat a course is correct, and it is easy to read it as "the walk is a cycle". Simple examples start on the cycle, so they give the right answer.

**Bug 2:** `any_prerequisite_time`, lines 146 to 161, uses a plain queue where it needs a heap ordered by finish time.

- **What is wrong:** The first prerequisite that leaves the queue fixes the start of a course. Queue order depends on labels and on the number of steps, so that prerequisite is not always the one that finishes first. The function can then return a total that is too large.
- **Minimal input:** `any_prerequisite_time(3, [[3, 1], [3, 2]], [5, 2, 4])`
- **Wrong output:** `9`. Course 3 waits for course 1, which ends at 5.
- **Right output:** `6`. Course 2 ends at 2, so course 3 runs from 2 to 6.
- **Caught by:** `TimedForms.test_random_against_simulation` and `TimedForms.test_random_graphs_with_cycles`. The fixed examples pass, because their earliest prerequisite also has the lowest label.
- **Fix:** Use Dijkstra's algorithm. The time becomes O(m + n log n), so correct the docstring as well.

```diff
+from heapq import heappop, heappush
...
-    queue: deque[int] = deque()
+    heap: list[tuple[int, int]] = []
...
-            queue.append(course)
+            heappush(heap, (finish[course], course))
...
-    while queue:
-        course = queue.popleft()
+    while heap:
+        _, course = heappop(heap)
...
-                queue.append(neighbor)
+                heappush(heap, (finish[neighbor], neighbor))
```

- **Why an LLM makes this mistake:** The other functions in this file use a queue, and the same pattern looks natural here. "The first prerequisite that finishes" sounds like "the first one that the search reaches". The two are sure to agree when all durations are equal, but not in general.

**Bug 3:** `run_courses`, lines 226 to 233, keeps one failure counter for the whole run.

- **What is wrong:** The question stops the run when one course has failed `max_attempts` times. This code adds the failures of all courses together. A long plan with a few scattered failures stops early, and the error message blames a course that did not reach the limit.
- **Minimal input:** Run the courses `[Course("a"), Course("b")]` with `max_attempts=2`, where each course fails its first attempt and passes its second one.
- **Wrong output:** `RuntimeError: course 'b' failed 2 times`, although course `b` has failed once.
- **Right output:** `["a", "b", "a", "b"]`
- **Caught by:** silent: no existing test catches it. The limit test lets only one course fail, and the random test uses a limit of 1000.
- **Fix:**

```diff
-    failures = 0
+    failures = [0] * len(plan)
...
-            failures += 1
-            if failures >= max_attempts:
+            failures[i] += 1
+            if failures[i] >= max_attempts:
```

- **Why an LLM makes this mistake:** Retry code is usually written for one task, where a single counter is enough. The model copies that pattern into a loop over many courses. The error message names one course, so the code reads as if the count belonged to that course.

This test catches Bug 3. Add it to `CourseObjects` in `test_solution.py`.

```python
def test_failure_limit_is_counted_per_course(self):
    failed_once = set()

    def did_fail(course):
        first_attempt = course.course_id not in failed_once
        failed_once.add(course.course_id)
        return first_attempt

    plan = [Course("a"), Course("b")]
    self.assertEqual(run_courses(plan, did_fail, 2), ["a", "b", "a", "b"])
```

## Code that looks suspicious but is correct

- `_build_graph` keeps repeated pairs. The count goes up twice and comes down twice, so the two sides agree.
- `minimum_time` uses a plain queue. This is correct, because a course enters the queue only after all its prerequisites were handled, and its start time is then final.
- `any_prerequisite_time` does not reject every cycle. A cycle is harmless under this rule when some course in it can start from outside.
- `find_order` returns an empty list both for a cycle and for zero courses. `can_finish` still separates the two cases, because it compares the length with `num_courses`.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
