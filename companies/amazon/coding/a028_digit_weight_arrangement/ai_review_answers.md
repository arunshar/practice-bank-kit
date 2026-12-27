# a028 AI review answers

`ai_candidate.py` has three planted bugs. Two of them make existing tests fail, and one is silent. The line numbers refer to the original candidate.

**Bug 1:** The yes or no check ignores the packages that are neither blockers nor separators (`can_arrange`, line 66).

- **What is wrong:** With $k$ blockers, the code accepts $k - 1$ separators in every case. That number is enough only when no other package remains. If a middle package exists, every gap between blockers is already filled, and the middle package cannot stand beside a blocker at either end. One more separator is then needed.
- **Minimal input:** `can_arrange([9, 1])`
- **Wrong output:** `True`
- **Right output:** `False`, because the only neighbor sum is 10.
- **Second input:** `can_arrange([9, 9, 0, 1])` also returns `True`, and the right output is `False`. On both inputs `arrange_weights` correctly returns `None`, so comparing the two functions exposes the bug quickly.
- **Caught by:** `TestArrange.test_every_pair_of_digits`, `TestCanArrange.test_known_answers`, `TestCanArrange.test_accepts_an_iterator`, `TestAgainstBruteForce.test_all_small_inputs`, `TestAgainstBruteForce.test_random_digits`, `TestAdversarial.test_methods_agree_on_all_larger_multisets` and `TestAdversarial.test_exact_number_of_separators`.
- **Fix:**

```diff
-        if blockers > separators + 1:
+        middle = sum(counts) - blockers - separators
+        allowed = separators if middle else separators + 1
+        if blockers > allowed:
             return False
```

- **Why an LLM makes this mistake:** "At most one more blocker than separators" is the familiar rule for problems with two groups. This problem has three groups, and the familiar rule sounds complete when it is said aloud.

**Bug 2:** A weight that is exactly half of the limit is treated as heavy (`arrange_with_limit`, line 92).

- **What is wrong:** The rule allows a neighbor sum equal to `limit`, so two weights of `limit / 2` fit together and are light. The strict comparison puts them in the heavy group. The code then demands separators between them and can return `None` although a valid order exists.
- **Minimal input:** `arrange_with_limit([5, 5], 10)`
- **Wrong output:** `None`
- **Right output:** `[5, 5]`
- **Caught by:** `TestLimit.test_examples` and `TestAdversarial.test_limit_around_zero_and_odd_negative_limits`. `TestLimit.test_random_limits` does not catch it with its fixed seed.
- **Fix:**

```diff
-    light = [w for w in items if 2 * w < limit]
+    light = [w for w in items if 2 * w <= limit]
```

- **Why an LLM makes this mistake:** The main problem uses the limit 9. No integer is half of 9, so `<` and `<=` give the same groups there, and `arrange_weights_baseline` stays correct. The boundary matters only for an even limit, which appears only in the follow-up.

**Bug 3:** The main function loses its input when the input is an iterator (`arrange_weights`, lines 32 and 36).

- **What is wrong:** The signature accepts any `Iterable[int]`, but the code loops over `weights` twice. The first loop checks the values, and the second loop counts them. A generator is empty after the first loop, so every counter stays 0. The function then returns an empty order and drops every package without an error.
- **Minimal input:** `arrange_weights(iter([9]))`
- **Wrong output:** `[]`
- **Right output:** `[9]`
- **Second input:** `arrange_weights(iter([5, 5]))` also returns `[]`. The right output is `None`, so the code claims success on an input that has no valid order.
- **Caught by:** silent: no existing test catches it. `TestCanArrange.test_accepts_an_iterator` passes an iterator only to `can_arrange`, which reads its input once. Every test of `arrange_weights` passes a list.
- **Fix:** Check and count in the same loop.

```diff
-    for weight in weights:
-        _require_weight(weight)
-
     counts = [0] * (MAX_WEIGHT + 1)
     for weight in weights:
+        _require_weight(weight)
         counts[weight] += 1
```

- **Why an LLM makes this mistake:** Checking all input first and working on it second is a tidy pattern, and it is safe for a list. The type hint says `Iterable`, but the examples all show lists, so the second loop looks harmless. Calling `list(weights)` first also fixes the output, but it stores all $n$ weights when ten counters are enough.
- **Missing test:** Add this method to the `TestArrange` class.

```python
def test_accepts_a_one_shot_iterator(self):
    for solve in (arrange_weights, arrange_weights_baseline):
        with self.subTest(solve=solve.__name__):
            self.check_order([9, 0, 8, 1, 7], solve(iter([9, 0, 8, 1, 7])))
            self.assertIsNone(solve(iter([5, 5])))
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 5 to 7 | This is a passing review. You probably fixed what the tests showed and missed or did not prove the silent bug. |
| 0 to 4 | Repeat the card after a week. Read the Follow-ups and Assumptions sections of `question.md` against the code, one rule at a time. |

Subtract 1 point for each reported bug that is not real, because false alarms cost a reviewer trust. Fixing bugs 1 and 2 turns the whole suite green, so a candidate who stops there has missed bug 3.
