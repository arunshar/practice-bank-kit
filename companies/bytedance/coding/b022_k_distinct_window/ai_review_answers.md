# b022 AI review answers

Do not read this file before your timed attempt at [ai_review.md](ai_review.md).

The candidate has 3 planted bugs. Two existing test methods fail at the start, `test_counts` and `test_against_brute_force`. The summary line reports -404/16 because the runner counts each failing subtest separately, and the random test has 419 failing subtests.

| Bug | Function | Kind | Existing tests |
|---|---|---|---|
| 1 | `KDistinctStream.push` | wrong ordering | caught |
| 2 | `count_exactly_k` | missed edge case | caught |
| 3 | `longest_at_most_k_text` | hidden quadratic step | silent |

The shared helper `_sliding_windows` is correct, and so are `longest_at_most_k`, `longest_exactly_k` and `count_at_most_k`.

**Bug 1:** `KDistinctStream.push`, line 86 (`self._last_seen[char] = self._position`).

- **What is wrong:** Line 88 evicts the first key of the dictionary and treats it as the character whose latest use is oldest. A Python dictionary keeps the order of first insertion, and a new value for an existing key does not move that key. A repeated character therefore stays at the front, and the code evicts it although it was used recently. The left edge then lands in the wrong place, and the reported length can be too small.
- **Minimal input:** Push the characters of `"abaccc"` with `K = 2`. No shorter string over the letters `a`, `b` and `c` shows the bug for `K = 1` or `K = 2`.
- **Wrong output:** The results are `[1, 2, 3, 3, 3, 3]`. At the first `c`, the code evicts `a` (latest index 2) and sets the left edge to 3.
- **Right output:** The results are `[1, 2, 3, 3, 3, 4]`, because `"accc"` has two different characters. The code should evict `b` (latest index 1) and set the left edge to 2.
- **Caught by:** `RandomTests.test_against_brute_force` (19 subtests). `test_stream` does not catch it. That test has a comment about refreshing a repeated character, but its input `"abacaa"` gives `[1, 2, 3, 3, 3, 4]` with or without the bug.
- **Fix:** Remove the old entry first, so that the character goes back in at the end.

```diff
+        self._last_seen.pop(char, None)
         self._last_seen[char] = self._position
```

- **Why an LLM makes this mistake:** Reference code for this method often uses `OrderedDict` with `move_to_end`. A plain dictionary looks like a safe shortcut, because dictionaries keep their order in modern Python. The shorter form loses the `move_to_end` step, and "insertion order" is easy to confuse with "order of latest use".

**Bug 2:** `count_exactly_k`, line 68 (`count_at_most_k(s, k - 1)`).

- **What is wrong:** When `K` is 0, the second call receives -1. `count_at_most_k` rejects negative values, so a valid request raises an error. The assumptions in question.md say that both counts are 0 when `K` is 0.
- **Minimal input:** `count_exactly_k("", 0)`. The call `count_exactly_k("aba", 0)` fails in the same way.
- **Wrong output:** `ValueError: k must be non-negative`.
- **Right output:** `0`.
- **Caught by:** `VariantTests.test_counts` and `RandomTests.test_against_brute_force` (400 subtests, all of them with `K = 0`).
- **Fix:**

```diff
     _validate_k(k)
+    if k == 0:
+        return 0
     return count_at_most_k(s, k) - count_at_most_k(s, k - 1)
```

- **Why an LLM makes this mistake:** The identity "exactly K equals at most K minus at most K - 1" is well known, and it is usually stated for `K` of at least 1. The model adds input checks to every public function, and it does not check how the identity and the new check work together at 0.

**Bug 3:** `longest_at_most_k_text`, line 42 (`best = s[left:right + 1]`).

- **What is wrong:** A slice copies its characters. The code makes a new slice every time the best length grows, and the best length can grow at each of the n steps. The copies then add up to n(n + 1)/2 characters, so the function takes O(n²) time. The module docstring promises linear time. The returned text is always correct.
- **Minimal input:** `"a" * n` with `K = 1`. For n = 4 the input is `"aaaa"`.
- **Wrong output:** The return value `"aaaa"` is right, but the function copies 1 + 2 + 3 + 4 = 10 characters. For n = 2,000 it copies 2,001,000 characters.
- **Right output:** The return value is `"aaaa"` after one slice of 4 characters. For n = 2,000 the reference copies 2,000 characters.
- **Measured time:** One run on one laptop gave 0.08, 0.29 and 1.20 seconds for n = 100,000, 200,000 and 400,000. The time grows by about four when n doubles. The reference in `solution.py` took 0.04 seconds for n = 400,000. The delay is small at the practice limit of 100,000, so describe this as a broken complexity promise and not as a wrong answer.
- **Caught by:** silent: no existing test catches it. `test_all_characters_differ` calls this function on 20,000 characters, but it has no time limit and the copies finish quickly.
- **Fix:** Store the start and the length, and slice once at the end.

```diff
-    best = ""
+    best_start, best_length = 0, 0
     for left, right, _ in _sliding_windows(s, k):
-        if right - left + 1 > len(best):
-            best = s[left:right + 1]
-    return best
+        length = right - left + 1
+        if length > best_length:
+            best_start, best_length = left, length
+    return s[best_start:best_start + best_length]
```

- **Why an LLM makes this mistake:** The function must return text, so keeping the best text seems natural and reads well. The slice looks like one simple step, and its cost does not show in the code. The model counts the moves of the window and forgets the cost of the copy.
- **Test that catches it:** This method counts the copied characters, so it does not depend on the speed of the machine. Add it to `VariantTests`.

```python
    def test_text_copies_linear_work(self):
        class SliceCountingStr(str):
            """A string that counts the characters copied by slicing."""

            copied = 0

            def __getitem__(self, key):
                part = super().__getitem__(key)
                if isinstance(key, slice):
                    self.copied += len(part)
                return part

        count = 2_000
        s = SliceCountingStr("a" * count)
        self.assertEqual(longest_at_most_k_text(s, 1), "a" * count)
        self.assertLessEqual(s.copied, 2 * count)
```

**Other tests worth adding:** Only the random test catches bug 1 today. Add this direct test to `VariantTests`, so that the failure names the cause.

```python
    def test_stream_refreshes_a_repeated_character(self):
        self.assertEqual(stream_results("abaccc", 2), [1, 2, 3, 3, 3, 4])
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **1 point:** You found the bug and named the function and the line.
- **1 point:** You proved it with a concrete input, the wrong output and the right output. For bug 3, a count of copied characters or a timing at two sizes is a proof.
- **1 point:** Your fix is correct and small, and it breaks no other test.

Read the total this way:

- **8 to 9 points:** This is a strong review. You found the silent bug and proved it.
- **5 to 7 points:** This is a passing review. You probably fixed both bugs that the tests catch, and you missed the cost of the slice or did not prove it.
- **0 to 4 points:** Repeat the card after a few days. Trace the stream by hand on a string with a repeated character, and try `K = 0` on every function.

Subtract 1 point for each correct line that you reported as a bug without a failing input. The test output points to bug 2 directly and to bug 1 less directly, so finding bug 3 shows the most about your review skill.
