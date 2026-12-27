# a002 AI review answers

`ai_candidate.py` has three planted bugs. Two of them make existing tests fail, and one is silent. The line numbers refer to the original candidate.

**Bug 1:** A service that was shut down can appear in the result (`_spread`, line 53).

- **What is wrong:** The search starts from the seeds, but it never marks them as seen. When one seed depends on another seed, or when the seeds sit on a cycle, the search reaches a seed and adds it to `affected`. The rule in `question.md` says that shut-down services are never in the result. The bug reaches `affected_services`, `affected_from_dependents` and `ServiceRegistry.shutdown`, because all three call `_spread`. `affected_services_alternative` is correct, so comparing the two functions exposes the bug quickly.
- **Minimal input:** `affected_services([("A", "B")], ["A", "B"])`
- **Wrong output:** `{"A"}`
- **Right output:** `set()`
- **Caught by:** `AffectedServices.test_shut_down_service_that_depends_on_another_is_left_out`, `AffectedServices.test_cycle_and_self_dependency_still_finish`, `AffectedServices.test_every_seed_in_a_cycle_is_left_out`, `AffectedServices.test_random_against_brute_force` and `MapInput.test_source_example`.
- **Fix:**

```diff
-            if consumer not in affected:
+            if consumer not in affected and consumer not in seeds:
```

- **Why an LLM makes this mistake:** The result set also serves as the visited set, which looks tidy. It gives the right answer on the main example, where the only seed is B and B needs nothing. The rule about seeds that depend on other seeds is a separate line in the statement, and it is easy to drop.

**Bug 2:** The returned cycle can include courses that only lead into it (`find_course_cycle`, line 180).

- **What is wrong:** The walk follows one unmet prerequisite at a time until a course repeats. The walk may start outside the cycle, so its first courses can be a tail. The code reverses and returns the whole path. It must first drop everything before the first visit to the repeated course.
- **Minimal input:** `find_course_cycle(2, [[1, 0], [0, 0]])`. Course 0 needs itself, and course 1 only waits for course 0.
- **Wrong output:** `[0, 1]`
- **Right output:** `[0]`
- **Second input:** `find_course_cycle(3, [[2, 0], [0, 1], [1, 0]])` returns `[1, 0, 2]`. A right output is `[1, 0]`, and `[0, 1]` is also accepted.
- **Caught by:** `Courses.test_cycle_leaves_out_courses_that_only_wait_for_it` and `Courses.test_random_against_brute_force`. The long-cycle test passes, because its walk starts on the cycle.
- **Fix:**

```diff
+    path = path[path.index(course):]
     path.reverse()
     return path
```

- **Why an LLM makes this mistake:** Most small cycle examples contain only the cycle, so the walk starts on it and the whole path is correct. The loop also stops at the right moment, which makes the function look finished.

**Bug 3:** A caller can corrupt later answers from the registry (`ServiceRegistry.shutdown`, line 113).

- **What is wrong:** The method returns the same set object that it keeps in `_cache`. If the caller changes that set, the next call with the same shut-down names returns the changed set. The rule says that `shutdown` answers a what-if question and does not change the registry, so an earlier caller must not affect a later answer.
- **Minimal input:**

```python
registry = ServiceRegistry([Service("A", ("B",)), Service("B")])
registry.shutdown(["B"]).clear()
registry.shutdown(["B"])
```

- **Wrong output:** The last call returns `set()`.
- **Right output:** The last call returns `{"A"}`.
- **Caught by:** silent: no existing test catches it. `Registry.test_source_example_and_repeat_calls` repeats a call, but it never changes a returned set.
- **Fix:**

```diff
-        return self._cache[seeds]
+        return set(self._cache[seeds])
```

- **Why an LLM makes this mistake:** A cache looks like a helpful extra for a class that answers many questions. The usual cache pattern returns the stored value, which is safe for numbers and strings but unsafe for a mutable set. Removing the cache is also a valid fix, because the statement never asked for one.
- **Missing test:** Add this method to the `Registry` class.

```python
def test_changing_a_result_does_not_change_later_answers(self):
    registry = self.build()
    first = registry.shutdown(["B"])
    first.clear()
    self.assertEqual(registry.shutdown(["B"]), {"A", "C", "D"})
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 5 to 7 | This is a passing review. You probably fixed what the tests showed and missed or did not prove the silent bug. |
| 0 to 4 | Repeat the card after a week. Read the Assumptions section of `question.md` against the code, one rule at a time. |

Subtract 1 point for each reported bug that is not real, because false alarms cost a reviewer trust. Fixing bugs 1 and 2 turns the whole suite green, so a candidate who stops there has missed bug 3.
