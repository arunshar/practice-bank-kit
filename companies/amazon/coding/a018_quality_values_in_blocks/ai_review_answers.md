# a018 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_build_groups`, line 26. The end of the group can move backward.

- **What is wrong:** `group_end` must be the furthest last position of any value in the current group. The code overwrites it with the last position of the newest value. A short span inside a long one then pulls the end back, and the next new value wrongly opens its own group. The error reaches `get_min_amount`, `replacement_plan` and `get_min_weighted_amount`, because all three use these groups.
- **Minimal input:** `get_min_amount([1, 2, 3, 1])` returns 1. The right output is 2. `replacement_plan([1, 2, 3, 1])` returns `[(2, 1)]`, which leaves `[1, 1, 3, 1]`, and that row is not acceptable. The right plan is `[(2, 1), (3, 1)]`.
- **Caught by:** `AdversarialTests.test_long_span_covers_several_short_ones` and `RandomTests.test_against_brute_force`. It also breaks `AdversarialTests.test_running_join_keeps_an_inner_winner` and `RandomTests.test_running_answers_match_each_prefix`, which compare the running answers with `get_min_amount`. Bug 2 breaks those two tests as well, so they stay red until both bugs are fixed.
- **Fix:** Keep the larger of the two ends.

```diff
-        group_end = last_index[value]
+        group_end = max(group_end, last_index[value])
```

- **Why an LLM makes this mistake:** The code follows the usual pattern for merging intervals, and a plain assignment is right when a new group opens. The case where the new span ends earlier than the group needs `max`. The source example hides the slip, because each new span there ends later than the one before it.

**Bug 2:** `running_min_amounts`, line 87. The code handles a tie for the largest count wrongly.

- **What is wrong:** After the groups are joined, the new product is free only when it raises the largest count of its group. If its count only equals the largest count, the group gained one product and keeps the same number, so the cost must rise by 1. The strict `<` treats that tie as free, and every later answer is then too low by at least 1.
- **Minimal input:** `running_min_amounts([1, 2, 1, 2])` returns `[0, 0, 1, 1]`. The right output is `[0, 0, 1, 2]`.
- **Caught by:** `SizeTests.test_largest_inputs`, `AdversarialTests.test_running_join_keeps_an_inner_winner` and `RandomTests.test_running_answers_match_each_prefix`. Only the first of these isolates this bug, because Bug 1 also breaks the other two.
- **Fix:** Charge for the tie too.

```diff
-            if counts[value] < group_best[-1]:
+            if counts[value] <= group_best[-1]:
                 cost += 1
```

- **Why an LLM makes this mistake:** The branch reads naturally as "pay when the value is behind the leader, otherwise it is the leader". A value that ties with the leader looks like a leader too. The cost depends on whether the maximum grew, and the code never says that rule in words.

**Bug 3:** `replacement_plan`, line 45. A hidden scan makes the function quadratic.

- **What is wrong:** `quality.count` reads the whole row, and `max` calls it once for each distinct value. The time is $O(k \cdot n)$ for $k$ distinct values, which is quadratic when $k$ grows with $n$. The module docstring promises linear time, and `question.md` allows $2 \cdot 10^5$ products. The returned plan is correct, so only the running time is wrong.
- **Minimal input:** A small row cannot show this through its output, so count the reads. On the row 0, 1, ..., 999, 999, ..., 1, 0 with 2,000 products, the candidate reads 2,005,002 items. The fixed code reads 6,003 items. Both return the same 999 edits. In one run on a nested row of 20,000 products, the candidate took about 1.2 seconds and the fixed code took about 0.002 seconds. Quadratic growth would put the full 200,000 products near two minutes, which is an estimate and not a measurement.
- **Caught by:** silent: no existing test catches it. `SizeTests.test_largest_inputs` calls `get_min_amount` and `running_min_amounts`, and it never calls `replacement_plan`.
- **Fix:** Count every value once, before the loop.

```diff
+    counts = Counter(quality)
     plan: list[tuple[int, int]] = []
     for group in _build_groups(quality):
-        keep = max(group, key=quality.count)
+        keep = max(group, key=counts.__getitem__)
```

- **Why an LLM makes this mistake:** `max(items, key=items.count)` is a common short idiom for the most frequent item. It is correct on every small example, and the scan is hidden inside a method name.
- **Missing test:** Add this method to `PlanTests`, and add `from collections.abc import Sequence` to the imports. It counts reads and not seconds, so it does not depend on the speed of the machine.

```python
    def test_plan_reads_the_row_a_constant_number_of_times(self):
        class CountingRow(Sequence):
            def __init__(self, values):
                self.values, self.reads = list(values), 0

            def __len__(self):
                return len(self.values)

            def __getitem__(self, i):
                self.reads += 1
                return self.values[i]

        half = 1000
        row = CountingRow([*range(half), *reversed(range(half))])
        self.assertEqual(replacement_plan(row), [(v, 0) for v in range(1, half)])
        self.assertLessEqual(row.reads, 10 * len(row))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the rule that it breaks.
- Give 1 point for a small failing input with the expected output. For Bug 3, a read count or a timing on a large row earns this point.
- Give 1 point for a correct fix that keeps the $O(n)$ expected time.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug by checking the cost of each call, because no test points to it. |
| 5 to 7 | This is a fair review. You probably fixed the failing tests and stopped there. |
| 0 to 4 | Practice again. Trace a long span that covers two short ones, and trace a tie, before you run the tests. |

Take away 1 point for each reported problem that is not real, down to a total of 0. One example is a claim that `if i > group_end` should use `>=`. Spans of different values never share a position, so a new value never starts exactly at `group_end`.
