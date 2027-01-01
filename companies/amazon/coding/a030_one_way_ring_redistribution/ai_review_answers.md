# a030 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 19 of the 24 existing tests. The five failures come from Bug 1 and Bug 2.

**Bug 1:** `_edge_surplus`, lines 32 and 33. The running surplus is stored one position too late.

- **What is wrong:** Entry `i` should include warehouse `i`, because it describes the edge that leaves warehouse `i`. The code appends the running value before it adds warehouse `i`, so entry `i` describes the edge that enters warehouse `i`. The list holds the right values, but it is turned by one place. Costs that treat all edges alike do not change, so `min_cost_one_way`, `min_cost_best_direction` and `min_cost_two_way` hide the error. `edge_transfers` and `min_cost_weighted` depend on the position, so they are wrong.
- **Minimal input:** `edge_transfers([2, 0])`.
- **Wrong output:** `[0, 1]`. This plan asks warehouse 1 to send a product, although it is the warehouse that is short.
- **Right output:** `[1, 0]`.
- **Second input:** `min_cost_weighted([1, 0, 5], [2, 1, 3])` returns 8, and the right answer is 13.
- **Caught by:** `ExampleTests.test_transfers`, `ExampleTests.test_weighted`, `EdgeCaseTests.test_two_warehouses`, `RandomTests.test_transfers_form_a_valid_plan` and `RandomTests.test_against_search`.
- **Fix:** Add the warehouse first, and then store the value.

```diff
     for count in counts:
-        surplus.append(running)
         running += count - target
+        surplus.append(running)
```

- **Why an LLM makes this mistake:** Many prefix-sum templates store the sum before the current item, with a leading 0. That form is correct for range sums. Here the base answer is also correct with it, so a quick check of the main function does not show the shift.

**Bug 2:** `min_cost_two_way`, line 80. The code centers the surplus values on their mean, and the cost needs their median.

- **What is wrong:** The cost is a sum of absolute distances, and a median minimizes that sum. The mean minimizes the sum of squared distances. The two centers often give the same cost on small examples, so all the examples in `question.md` still pass.
- **Minimal input:** `min_cost_two_way([0, 2, 4])`.
- **Wrong output:** 3. The surplus values are 0, -2 and -2 in some order, their mean rounds to -1, and each edge then carries 1.
- **Right output:** 2. Warehouse 2 sends two products straight to warehouse 0.
- **Caught by:** `RandomTests.test_against_search` only.
- **Fix:** Use a middle value of the sorted list.

```diff
-    center = round(sum(surplus) / len(surplus))
+    center = sorted(surplus)[len(surplus) // 2]
```

- **Why an LLM makes this mistake:** The problem is about reaching the average count, so "average" is already in the context. A model can carry that idea over to the surplus values, where it no longer applies.

**Bug 3:** `edge_transfers`, line 61. The code computes the minimum again for every edge, so the function takes quadratic time.

- **What is wrong:** `min(surplus)` sits inside the list comprehension, so it scans the whole list once for each of the `n` entries. The values are right, but the time is $O(n^2)$ where $O(n)$ is possible. `min_cost_weighted` calls this function, so it is slow as well. The constraints allow 100,000 warehouses, which means about 10 billion steps.
- **Minimal input:** `edge_transfers([20_000] + [0] * 19_999)`.
- **Wrong output:** The values are not at fault here (Bug 1 turns them by one place), but the call took about 3 seconds when this card was built. The time grows by a factor of about 25 at 100,000 warehouses.
- **Right output:** The list `[19_999, 19_998, ..., 0]`, in about 2 milliseconds on the same machine.
- **Caught by:** silent: no existing test catches it. The two large tests with an even total call only `min_cost_one_way`, which computes the minimum once. The large test with an uneven total does call `edge_transfers`, but that call returns `None` before it reaches the slow line.
- **Fix:** Compute the minimum once, before the loop.

```diff
-    return [value - min(surplus) for value in surplus]
+    lowest = min(surplus)
+    return [value - lowest for value in surplus]
```

- **Why an LLM makes this mistake:** The one-line comprehension looks clean and reads like the formula. A call inside a comprehension does not look like a nested loop, and small examples run at once.

**Missing test:** This method goes in `EdgeCaseTests`, and it needs `import time` at the top of the file. It fails on the original candidate and on a copy where only Bug 3 is left. It passes on `solution.py` and on the fixed candidate. The limit is far above the linear time and well below the quadratic time that I measured.

```python
    def test_transfers_are_linear_on_a_large_ring(self):
        n = 20_000
        counts = [n] + [0] * (n - 1)
        start = time.perf_counter()
        moved = edge_transfers(counts)
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, 0.5)
        self.assertEqual(moved[:2] + moved[-2:], [n - 1, n - 2, 1, 0])
```

A small fixed test for Bug 2, such as `min_cost_two_way([0, 2, 4]) == 2`, is also worth adding, because only a random test catches that bug now.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output. For Bug 3, a large input with a measured time counts.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the contract first and check each function against it. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
