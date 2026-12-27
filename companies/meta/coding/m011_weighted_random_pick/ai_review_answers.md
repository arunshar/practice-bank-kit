# m011 AI review answers

This file is the answer key for `ai_candidate.py`. Finish the review card before you read it. Line numbers refer to the original file.

**Bug 1:** `_validate_ticket`, line 36. The range check accepts a ticket that equals the count.

- **What is wrong:** Tickets run from 0 up to `count - 1`, so the range excludes its right end. The test `ticket > count` treats the range as closed and lets `ticket == count` through. All four public names share this helper, so all of them are affected. Random draws are not affected, because `randrange` never returns the count.
- **Minimal input:** `WeightedPicker([2, 3]).index_for_ticket(5)`
- **Wrong output:** It returns `2`, which is not an index of the list.
- **Right output:** It raises `ValueError`.
- **Other symptoms:** `FastWeightedPicker([2, 3]).index_for_ticket(10)`, `CityPicker(["A", "B"], [1, 2]).city_for_ticket(3)` and `run_city_draws("1\nA 5\n1\n5\n")` raise `IndexError`, and the statement asks for `ValueError`.
- **Caught by:** `WeightedPickerTest.test_ticket_out_of_range`, `FastWeightedPickerTest.test_ticket_out_of_range`, `CityPickerTest.test_bad_ticket` and `RunCityDrawsTest.test_malformed_input`.
- **Fix:**

```diff
-    if ticket < 0 or ticket > count:
+    if ticket < 0 or ticket >= count:
```

- **Why an LLM makes this mistake:** The phrase "below 0 or above the limit" is the most common form of a range check, and it is right for closed ranges. The model writes the familiar form and does not check it against the half-open range in the statement.

**Bug 2:** `FastWeightedPicker.__init__`, lines 93 to 100. A donor that falls below the capacity never becomes a receiver.

- **What is wrong:** The alias build moves mass from a donor bucket to a receiver bucket. After the move, the donor can hold less than the capacity. It must then go to `small`, so that another bucket can top it up. The candidate leaves it in `large` until its mass reaches zero. Its threshold stays at the full capacity, so the donor's index keeps tickets that belong to another index.
- **Minimal input:** `FastWeightedPicker([1, 2, 2])`, with the owners counted over all 15 tickets. No list with fewer than three weights shows the bug.
- **Wrong output:** The indices own 3, 5 and 7 tickets. For example, ticket 14 goes to index 2.
- **Right output:** The indices own 3, 6 and 6 tickets, because `15 * 2 / 5 = 6`.
- **Trace:** The capacity is 5 and the scaled weights are `[3, 6, 6]`. Index 2 gives 2 units to index 0 and keeps 4 units. It is now 1 unit short, and index 1 has 1 unit too many. The candidate stops here.
- **Caught by:** `FastWeightedPickerTest.test_exact_shares_on_examples` (on `[1, 3, 4, 2]`), `FastWeightedPickerTest.test_exact_shares_random` and `FastWeightedPickerTest.test_draw_frequencies` (on `[1, 3, 4, 2]`).
- **Fix:**

```diff
             receiver = small.pop()
-            donor = large[-1]
+            donor = large.pop()
             self._threshold[receiver] = scaled[receiver]
             self._alias[receiver] = donor
             scaled[donor] -= capacity - scaled[receiver]
-            if scaled[donor] <= 0:
-                large.pop()
+            (small if scaled[donor] < capacity else large).append(donor)
```

- **Why an LLM makes this mistake:** The loop looks like a common two-list greedy, where a source is used until it is empty. The rule that moves a donor between the lists is easy to drop. The result still runs, returns valid indices and is exact on two weights and on equal weights, so a quick check such as `[1, 3]` passes.

**Bug 3:** `run_city_draws`, lines 171 and 172. The early return for `q == 0` skips the rest of the format check.

- **What is wrong:** The statement says that a malformed input raises `ValueError`. When `q` is 0, the function returns before it checks for extra lines and before it compares the number of tickets with `q`. Any text after the 0 is ignored without an error.
- **Minimal input:** `run_city_draws("1\nA 2\n0\n1\n")`, which promises 0 tickets and then gives one.
- **Wrong output:** It returns `""`.
- **Right output:** It raises `ValueError`.
- **Caught by:** silent: no existing test catches it. `test_zero_draws` uses only valid inputs, and the wrong ticket counts in `test_malformed_input` all have `q` of at least 1.
- **Fix:**

```diff
-    if q == 0:
-        return ""
-    if len(rows) != n + 3:
-        raise ValueError("expected exactly one line of tickets")
-    tickets = rows[n + 2]
+    if len(rows) > n + 3:
+        raise ValueError("unexpected lines after the tickets")
+    tickets = rows[n + 2] if len(rows) == n + 3 else []
```

The existing comparison of `len(tickets)` with `q` then covers every value of `q`, and an empty ticket list gives `""`.

- **Missing test:** Add this method to `RunCityDrawsTest`.

```python
    def test_zero_draws_rejects_extra_input(self):
        for text in ("1\nA 2\n0\n1\n", "1\nA 2\n0\n\n5\n", "1\nA 2\n0\nx y\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_city_draws(text)
```

- **Why an LLM makes this mistake:** The statement says that the code accepts `q = 0` and returns an empty string. The model turns that sentence into a guard clause as soon as it knows `q`. The guard makes the stated case pass, and the model does not notice that later checks no longer run.

**Scoring:** Give one point for each part of each bug, for a total of 9 points.

| Part | Points per bug |
|---|---|
| You found the bug and named the rule that it breaks | 1 |
| You proved it with a small input, the wrong output and the right output | 1 |
| You fixed it, and the existing tests and your new test pass | 1 |

- **8 or 9 points:** This is a strong result. You found the silent bug and wrote its test.
- **5 to 7 points:** This is a passing result. You probably fixed what the tests reported and missed the silent bug.
- **4 points or fewer:** Repeat the card in a week. Read the statement one rule at a time, and find the line of code that enforces each rule.

Take off one point for each correct part of the code that you reported as a bug. Take off one point if you replaced the code with a full rewrite, because the round tests review and repair.
