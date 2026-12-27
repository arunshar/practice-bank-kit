# u017 AI review answers

Read this only after your own review. The candidate has 3 planted bugs. It passes 16 of the 20 existing tests.

**Bug 1:** `_prime_flags`, line 27. The sieve loop is `range(2, isqrt(limit))`, so it never uses `isqrt(limit)` itself as a factor.

- **What is wrong:** A Python range leaves out its upper end. When `isqrt(limit)` is a prime `p`, the multiples of `p` that have no smaller factor stay marked as prime. For an odd `p` these are `p * p`, and also `p * (p + 2)` when `p + 2` is prime and the product fits under the limit. For `p = 2` they are 4, 6 and 8, up to the limit. The bug shows only for some array lengths.
- **Minimal input:** `can_reach_end_by_primes([4, 0, 0, 0, 0])` returns `True`, because the code treats 4 as prime. The right output is `False`.
- **Effect on the base problem:** `max_jump_score([0] + [-1] * 142 + [0])` returns `0`, because 143 = 11 * 13 is treated as prime. The right output is `-4`.
- **Caught by:** `ReachTests.test_edges` and `StepTests.test_every_short_length` (gaps 143 and 323).
- **Fix:**

```diff
-    for p in range(2, isqrt(limit)):
+    for p in range(2, isqrt(limit) + 1):
```

- **Why an LLM makes this mistake:** The rule is usually said as "sieve up to the square root", and that sentence hides whether the root is included. The `while p * p <= limit` form includes it, and the `+ 1` is easy to lose when the loop is rewritten with `range`.

**Bug 2:** `best_jump_path`, line 92. The rebuild accepts the nearest earlier index with the needed score, and it never checks that the move has a legal length.

- **What is wrong:** An equal score does not mean that the move exists. The returned indices add up to the right total, but the walk can contain a move of length 2 or 10. The score in the result is correct, so a check of the sum alone does not show the problem.
- **Minimal input:** `best_jump_path([1, 0, -5, 2])` returns `(3, [0, 1, 3])`, which has a move of length 2. The right output is `(3, [0, 3])`. It is the only best walk that is legal.
- **Caught by:** `PathTests.test_paths_are_legal_and_best` and `ScoreTests.test_only_good_legal_source_is_index_zero`.
- **Fix:**

```diff
     best = _best_scores(arr)
+    steps = set(allowed_steps(len(arr) - 1))
     path = [len(arr) - 1]
```

```diff
-        while best[j] != needed:
+        while best[j] != needed or i - j not in steps:
             j -= 1
```

- **A second good fix:** Store the chosen source of every index in `_best_scores` and follow those links back. The reference solution does this.
- **Why an LLM makes this mistake:** Rebuilding a path by matching scores is a standard trick that saves the parent array. The model remembers the score condition and drops the move condition, because the rule about legal moves was already applied in another function.

**Bug 3:** `_best_scores`, line 61, with the constant on line 20. The scan of the ranked list stops after 512 probes and has no fallback.

- **What is wrong:** The claim about one prime in four describes typical inputs and is not a guarantee. When more than 512 richer sources sit at composite distances, the code gives up and keeps the step of length 1. It then misses a legal prime move that scores more. No error is raised.
- **Failing input:** No short array can show this, because one last-digit group must hold more than 512 indices. The limits allow `n = 10^5`, where a group holds 10,000. The input below has 7,994 elements and its last index is 7993, which is prime, so one move covers the whole array. The candidate returns `-9456` and the right output is `0`.

```python
end = 7993
arr = [0] * (end + 1)
for step in range(3, end, 10):
    arr[end - step] = -5_000 if is_prime(step) else 1
arr[end - 1] = -10_000
max_jump_score(arr)
```

- **A simpler failing input at full size:** `[-1 if i % 3 == 0 else -10_000 for i in range(100_000)]` gives `-10027`. The right output is `-10003`.
- **Caught by:** silent: no existing test catches it. The adversarial tests use at most 3,001 elements, where a group has about 300 entries. The larger tests use inputs on which every scan ends early or the answer is not compared with an exact method.
- **Fix:** Count the probes, and check every legal step directly once the scan has used as many probes as there are legal primes. Remove `_MAX_PROBES` and the `islice` import, and import `bisect_right`.

```diff
     is_prime = _prime_flags(n - 1)
+    prime_steps = allowed_steps(n - 1)[1:]
     best = [arr[0]] * n
```

```diff
-        for value, j in islice(reversed(ranked[(i - 3) % 10]), _MAX_PROBES):
+        fitting = bisect_right(prime_steps, i)
+        for probes, (value, j) in enumerate(reversed(ranked[(i - 3) % 10])):
             if value <= top:
                 break
+            if probes == fitting:
+                top = max(top, max(best[i - s] for s in prime_steps[:fitting]))
+                break
             if is_prime[i - j]:
```

- **Another accepted fix:** Remove the cap and let the scan run to its natural stop. The answers are then correct, but one index may probe its whole group, so the candidate should state that cost.
- **Why an LLM makes this mistake:** A cap makes a slow worst case look solved, and the comment beside it sounds like a proof. The model tests the idea on random arrays, where the cap is never reached.

This test method catches the silent bug. Add it to `ScoreTests`, which already has the `check` helper.

```python
    def test_long_run_of_richer_illegal_sources(self):
        end = 7993  # prime, so one move covers the whole array
        arr = [0] * (end + 1)
        for step in range(3, end, 10):
            arr[end - step] = -5_000 if is_prime(step) else 1
        arr[end - 1] = -10_000
        self.assertEqual(brute_scores(arr)[-1], 0)
        self.check(arr, 0)
```

**Code that looks wrong but is right:** The backward scan in `best_jump_path` looks quadratic because it has a loop inside a loop. The index `j` only moves left and the next round starts from it, so the total work is O(n). The scan also cannot run past index 0, because every index after the first has a real source with the needed score.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a failing input with the wrong output and the right output. For Bug 3, a clear description of how to build the input earns this point if time runs out.
- Give 1 point for a correct fix that keeps the other tests green.
- Take away 1 point for each false alarm that the reviewer defends without a failing input.
- A score of 8 or 9 is a strong result, 5 to 7 is a pass, and 4 or less means that the card is worth repeating.
- Finding only the two bugs that the tests expose gives at most 6 points.
