# w003 AI review answers

The line numbers refer to the original `ai_candidate.py`. The seeded outputs below come from that file with all of its bugs still in place.

## Bug 1

**Bug 1:** `_build_from_path`, line 220. The column walk does not reverse direction on every second column.

**What is wrong:** The fallback cuts a path into runs, so consecutive path cells must touch. The row walk turns around at the end of each row. The column walk jumps from the bottom of one column to the top of the next, so a run that crosses this jump can be split. The mixing step then merges a region that is already split. Its spanning tree reaches only part of the merged cells, so the mixing step can also break the token counts. Mixing often repairs a bad start by luck, and this hides the bug on many small boards.

**Minimal input:** Take a board with 3 rows and 2 columns and the quotas `[2, 2, 2]`. The column walk with token order 1, 2, 3 gives this board before any mixing:

```
wrong    right
1 2      1 3
1 3      1 3
2 3      2 2
```

The two 2s in the wrong board do not touch. The mixing step repaired this small board in every seed I tried, so a proof through the public API needs a larger one. The smallest one I found for the base problem is `random_board(4, 3, random.Random(147), 0)`:

```
2 1 1
2 1 3
4 4 3
4 4 3
```

Token 2 fills 2 cells and token 4 fills 4 cells. The right output is any board where each token fills 3 connected cells, so `is_valid_board(board, [3, 3, 3, 3])` must be `True`. With other equal quotas, a board of 10 cells is enough. The call `random_board_with_quotas(5, 2, [2] * 5, random.Random(24), 0)` returns this board, which breaks the size rule and splits token 5:

```
5 5
4 2
4 5
3 5
1 1
```

Token 5 fills 4 cells and token 2 fills 1 cell, but each token must fill 2 connected cells.

**Caught by:** `QuotaBoardTests.test_many_small_regions`.

**Fix:**

```diff
-        path = [(r, c) for c in range(cols) for r in range(rows)]
+        path = [
+            (r if c % 2 == 0 else rows - 1 - r, c)
+            for c in range(cols)
+            for r in range(rows)
+        ]
```

**Why an LLM makes this mistake:** It writes the first branch with care and then adds the second branch as a quick variation. The short comprehension looks like a normal way to visit a grid by columns, and the docstring calls it a path without checking that property.

## Bug 2

**Bug 2:** `_mix_pair`, lines 269 to 278. The split ignores which token owns which quota.

**What is wrong:** The code accepts a subtree whose size matches either quota. It then picks at random which token goes inside the cut. When the two quotas differ, the tokens can receive each other's sizes. Equal quotas hide the bug, so the base problem still works.

**Minimal input:** `random_board_with_quotas(1, 3, [1, 2], random.Random(9), 0)`.

```
wrong: 1 1 2
right: 1 2 2 or 2 2 1
```

Token 1 must fill 1 cell and token 2 must fill 2 cells.

**Caught by:** `QuotaBoardTests.test_random_quotas`.

**Fix:** Keep the token together with the cut that fits its quota.

```diff
-    targets = (quotas[first - 1], quotas[second - 1])
     cuts = [
-        cell
+        (cell, token)
         for cell, source in parent.items()
-        if source is not None and subtree[cell] in targets
+        for token in (first, second)
+        if source is not None and subtree[cell] == quotas[token - 1]
     ]
     if not cuts:
         return
-    cut = rng.choice(cuts)
-    inside, outside = rng.sample((first, second), 2)
+    cut, inside = rng.choice(cuts)
+    outside = second if inside == first else first
```

**Why an LLM makes this mistake:** It designs the split for the base problem, where both sizes are equal and a random label is correct. It then passes `quotas` through for the follow-up and does not check that the old label choice still holds.

## Bug 3

**Bug 3:** `random_board_with_quotas`, lines 48 to 55. The loop makes one attempt even when `max_attempts` is 0.

**What is wrong:** The loop checks the budget after the first attempt. Follow-up 2 says that `max_attempts` is the largest number of attempts that one call may make, so a budget of 0 must go straight to the fallback. Budgets of 1 or more work correctly.

**Minimal input:** Count the calls to `try_build_board` during `random_board_with_quotas(2, 2, [1, 1, 1, 1], random.Random(0), 0)`.

```
wrong: 1 call
right: 0 calls
```

The returned board is still valid, so checking only the board cannot reveal this bug.

**Caught by:** silent: no existing test catches it. The tests that pass `max_attempts=0` check only the boards that come back.

**Fix:**

```diff
-    attempts = 0
-    while True:
+    for _ in range(max_attempts):
         board = try_build_board(rows, cols, quotas, rng)
         if board is not None:
             return board
-        attempts += 1
-        if attempts >= max_attempts:
-            break
     return _build_from_path(rows, cols, quotas, rng)
```

**Missing test:** Add `from unittest import mock` to the imports and put this method in `QuotaBoardTests`. It replaces the attempt function with one that always fails, and then it counts the calls.

```python
def test_attempt_budget_is_respected(self):
    namespace = random_board_with_quotas.__globals__
    for budget in (0, 1, 3):
        with mock.patch.dict(namespace), self.subTest(budget=budget):
            blocked = mock.Mock(return_value=None)
            namespace["try_build_board"] = blocked
            board = random_board_with_quotas(2, 2, [1] * 4, random.Random(0), budget)
            self.assertEqual(blocked.call_count, budget)
            self.assertTrue(is_valid_board(board, [1] * 4))
```

**Why an LLM makes this mistake:** The "try, count, then check the limit" loop is a common retry pattern, and most retry limits start at 1. Zero is legal here, and the validation above the loop accepts it, so the code looks as if it handles that case.

## Scoring

**Scoring:** There are 3 bugs. Give up to 3 points for each one, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a failing input with the expected output.
- Give 1 point for a correct fix that does not break another test.

A score of 8 or 9 is strong. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card. The two bugs that the tests catch are the minimum. The silent bug shows whether you compared the code with the statement or only followed the failing tests.
