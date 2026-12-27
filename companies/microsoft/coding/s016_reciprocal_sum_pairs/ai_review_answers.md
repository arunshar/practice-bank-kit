# s016 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `_smallest_prime_factors`, seen through `count_ordered_pairs_many` | 40 | yes |
| 2 | `count_ordered_pairs_factorial` | 127 | yes |
| 3 | `_solutions` and `list_ordered_pairs` | 49 and 87 | no |

**Bug 1:** `_smallest_prime_factors`, line 40, stops the sieve one number too early.

- **What is wrong:** `range(2, isqrt(limit))` leaves out `isqrt(limit)` itself. When that number is a prime $p$, the sieve never marks the multiples of $p$. The table then says that $p^2$ is its own smallest prime factor, so the code treats $p^2$ as a prime. The same thing happens to any other number in the table whose smallest prime factor is $p$, such as 6 and 8 for $p = 2$, or 15 for $p = 3$. The error appears only when the integer square root of the largest value is a prime and the list holds one of these numbers.
- **Minimal input:** `count_ordered_pairs_many([4])` returns `[3]`, and the right output is `[5]`. A second example is `[4, 6, 8]`, which returns `[3, 3, 3]`, and the right output is `[5, 9, 7]`.
- **Caught by:** `test_maximum_is_a_prime_square` and `test_range_matches_brute_force`. The test at the upper limit misses it, because the square root of 1,000,000 is 1,000, which is not a prime.
- **Fix:**

```diff
-    for p in range(2, isqrt(limit)):
+    for p in range(2, isqrt(limit) + 1):
```

- **Why an LLM makes this mistake:** The usual rule is "sieve up to the square root", and `range(2, isqrt(limit))` reads like that sentence. The end of a Python `range` is open, so the code needs the extra 1. Most limits still give right answers, so a quick trial does not show the error.

**Bug 2:** `count_ordered_pairs_factorial`, line 127, returns a value that is not reduced when $n = 1$.

- **What is wrong:** The code reduces the count only inside the loop over primes. For $n = 1$ there are no primes, so the function returns the starting value 1. The assumptions say that a modulus of 1 gives 0. For $n \ge 2$ the loop reduces the value at least once, so the result is right.
- **Minimal input:** `count_ordered_pairs_factorial(1, 1)` returns `1`, and the right output is `0`. This is the only input that fails, because 1 is already reduced for every larger modulus.
- **Caught by:** `test_matches_direct_count`, in the subtest with `n=1` and `modulus=1`.
- **Fix:**

```diff
-    count = 1
+    count = 1 % modulus
     for p in range(2, n + 1):
```

- **Why an LLM makes this mistake:** A product starts at 1 by habit, and the reduction sits next to the multiplication. The model checks the loop body and does not ask what happens when the loop never runs.

**Bug 3:** `_solutions` and `list_ordered_pairs`, lines 49 and 87, give every caller the same cached list.

- **What is wrong:** `lru_cache` stores the list object that `_solutions` returns, and line 87 passes that object to the caller. A caller that changes its result also changes the cached copy. Later calls with the same $n$ then return the changed list.
- **Minimal input:** Run `pairs = list_ordered_pairs(2)`, then `pairs.pop()`, and then call `list_ordered_pairs(2)` again. The second call returns `[(3, 6), (4, 4)]`, and the right output is `[(3, 6), (4, 4), (6, 3)]`.
- **Caught by:** silent: no existing test catches it. The tests compare the returned lists, but they never change one and call the function again.
- **Fix:** Return a new list on each call. Removing the cache also works, because the statement does not ask for one.

```diff
     _check_positive_int(n, "n")
-    return _solutions(n)
+    return list(_solutions(n))
```

- **Why an LLM makes this mistake:** A cache decorator is one line and looks like a free speedup. It is safe for functions that return integers or tuples, and most examples of it do that. The model does not notice that this function returns a list, which a caller can change.
- **Missing test:** Add this method to `ListPairsTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_result_belongs_to_the_caller(self):
        first = list_ordered_pairs(6)
        expected = list(first)
        first.clear()
        self.assertEqual(list_ordered_pairs(6), expected)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `count_unordered_pairs` returns `count // 2 + 1`, and the reference uses `(count + 1) // 2`. Both are right, because the ordered count is always odd.
- `_prime_factors` writes `factors[n] = 1` after the loop. That is right, because the number that remains is a prime that the loop has not recorded.
- `_prime_factors` steps by 1 from 2 and then by 2. That is right, because it tests 2 and every odd number.
- The inner loops start at `p * p`. That is right, because a smaller prime has already marked every smaller multiple.
- The cache sits behind the input check, so `True` and `2.0` still raise `ValueError` even though they compare equal to 1 and 2.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. For Bug 3, the proof is a sequence of two calls with a change between them. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate checked shared state as well as the returned values.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice checking loop ends, empty loops and shared objects before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
