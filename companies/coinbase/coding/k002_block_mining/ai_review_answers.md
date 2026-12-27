# k002 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

**Bug 1:** `_rank_key`, line 56. Rates are compared as floats, so different rates can look equal.

- **What is wrong:** The key divides the fee by the size, and the result is a float with about 16 significant digits. Fees can be larger than $10^{17}$, so two different rates can round to the same float. The tie rules then decide, and they can pick the lower rate. The assumption on exact comparison says that rounding must not create a tie. Both `fill_block` and `fill_block_with_parents` use this key.
- **Minimal input:**

```python
txs = [Transaction("a", 10**17, 1), Transaction("b", 10**17 + 1, 1)]
fill_block(txs, 1)
```

- **Wrong output:** `["a"]`
- **Right output:** `["b"]`
- **Caught by:** `test_rates_closer_than_float_precision`. No other test fails because of this bug, since the other tests use small fees.
- **Fix:** Compare by integer multiplication, which has no rounding. Both sizes are positive, so the direction of the comparison stays the same.

```diff
+from functools import cmp_to_key
+
+def _compare(a: tuple[int, int, str], b: tuple[int, int, str]) -> int:
+    left, right = a[0] * b[1], b[0] * a[1]
+    if left != right:
+        return -1 if left > right else 1
+    return (a[1:] > b[1:]) - (a[1:] < b[1:])
+
+_exact_key = cmp_to_key(_compare)
+
 def _rank_key(fee: int, size: int, tx_id: str):
     """Sort key: highest rate first, then the smaller size, then the smaller id."""
-    return (-fee / size, size, tx_id)
+    return _exact_key((fee, size, tx_id))
```

- **Why an LLM makes this mistake:** A sort key of `-fee / size` is the common one-line answer for greedy ratio problems. It is right for the small numbers in most examples, so nothing in a quick check points to rounding.

**Bug 2:** `fill_block_with_parents`, line 112. Package totals are computed once and never refreshed.

- **What is wrong:** The dictionary `packages` is created before the loop, so each total is kept for the whole run. When a parent enters the block, its other descendants should no longer pay for it. Their stored totals still include the parent's fee and size. The code then ranks them by an old rate, and it can also drop them for good because the old size does not fit.
- **Minimal input:**

```python
txs = [Transaction("p", 10, 1), Transaction("c", 1, 1, "p")]
fill_block_with_parents(txs, 2)
```

- **Wrong output:** `["p"]`
- **Right output:** `["p", "c"]`
- **Second input:** Example 4 shows the wrong ranking as well. The code returns `["p", "a", "q"]` with a fee of 48, and the right answer is `["p", "a", "b"]` with a fee of 52.
- **Caught by:** `test_example_4`, `test_parent_alone_can_beat_the_pair`, `test_package_tie_rules` and `test_random_matches_written_rule`. `test_very_long_chain` passes, because the whole chain enters the block in one step.
- **Fix:** Build the totals again in every step. The stated time of $O(nk)$ does not change, because each step already visits every pending transaction.

```diff
-    packages: dict[str, tuple[int, int]] = {}
     in_block: set[str] = set()
     chosen: list[str] = []
     room = capacity
 
     while True:
+        packages: dict[str, tuple[int, int]] = {}
         candidates: list[Transaction] = []
```

- **Why an LLM makes this mistake:** Saving a computed value looks like a free speed gain, and the first step is always correct. The model does not connect the saved value with `in_block`, which changes later and is one of its inputs.

**Bug 3:** `fill_block`, line 88. An empty parent id is accepted as if there were no parent.

- **What is wrong:** The check tests whether `parent_id` is truthy, and the empty string is not. Only `None` means "no parent". A transaction with `parent_id=""` names a parent that cannot exist, so `fill_block` must raise ValueError. The other two solvers do reject the same pool, so the functions disagree. The bad link is ignored silently, which is what the assumption on parents in Part 1 forbids.
- **Minimal input:**

```python
fill_block([Transaction("a", 1, 1, "")], 5)
```

- **Wrong output:** `["a"]`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. `test_parent_is_rejected` uses the parent id `"p"`, which is truthy. `test_bad_links` includes an empty parent id, but it runs only `fill_block_with_parents` and `best_possible_fee`.
- **Fix:**

```diff
-    if any(tx.parent_id for tx in transactions):
+    if any(tx.parent_id is not None for tx in transactions):
```

- **Why an LLM makes this mistake:** Testing an optional string by its truth value is a very common Python habit. It reads naturally, and it is wrong only for the empty string, which examples rarely use.
- **Missing test:** Add this method to `InvalidInput`. It fails on the candidate and passes after the fix.

```python
def test_empty_parent_id_is_rejected(self):
    for solve in (fill_block, fill_block_with_parents, best_possible_fee):
        with self.subTest(solve=solve.__name__):
            with self.assertRaises(ValueError):
                solve(pool(("a", 1, 1, "")), 5)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. The greedy rule does not always reach the largest fee, but the statement asks for that rule, so it does not count as a bug.
