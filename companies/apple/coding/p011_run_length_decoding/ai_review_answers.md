# p011 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** A count of zero is treated as a missing count. The bug is in `decode_run_length`, line 42, `count = count or 1`.

- **What is wrong:** The variable `count` starts at 0, so 0 means both "no digits were read" and "the number was 0". The `or` turns both cases into one copy. The rules say that `a0` means no copies.
- **Minimal input:** `decode_run_length("a0")` returns `"a"`, and the right output is `""`. In the same way, `"a0b2"` returns `"abb"`, and the right output is `"bb"`.
- **Caught by:** `DecodeTests.test_examples`, `DecodeTests.test_zero_counts`, `DecodeTests.test_largest_inputs` and `DecodeTests.test_random_against_brute_force`. `decode_json` has the same fault because it calls this function, but no JSON test uses a zero.
- **Fix:** Compare positions to learn whether any digit was read.

```diff
+        digits_start = i
         count = 0
         while i < n and s[i] in _DIGITS:
             ...
-        count = count or 1
+        if i == digits_start:
+            count = 1
```

- **Why an LLM makes this mistake:** `x or default` is a very common Python idiom, and it is safe when 0 is not a real value. The model copies the idiom and does not ask whether 0 has its own meaning here.

**Bug 2:** The open count is lost at every chunk boundary. The bug is in `decode_stream`, line 106, where `count: int | None = None` sits inside the loop over chunks.

- **What is wrong:** The open letter survives from one chunk to the next, but its count does not. Digits that arrived in an earlier chunk are forgotten, even when the number was already complete.
- **Minimal input:** `"".join(decode_stream(["a2", "b"]))` returns `"ab"`, and the right output is `"aab"`. When a number is split, `["a1", "2"]` returns `"aa"`, and the right output is twelve copies of `a`. An empty last chunk also triggers it, because `["a2", ""]` returns `"a"` and the right output is `"aa"`.
- **Caught by:** `StreamTests.test_every_split_of_one_string`, `StreamTests.test_piece_sizes` and `StreamTests.test_random_chunks`.
- **Fix:** Start the count once, before the loop, next to the letter.

```diff
     letter = ""
+    count: int | None = None
     for chunk in chunks:
-        count: int | None = None
         for ch in chunk:
```

- **Why an LLM makes this mistake:** Models often set up variables at the top of the nearest loop, and that is the right habit for state that belongs to one chunk. The docstring says that the letter is carried, so the code looks as if someone thought about the boundary. The model did not list all the state that must survive it.

**Bug 3:** The encoder takes quadratic time when the text has many short runs. The bug is in `encode_run_length`, lines 81 to 84, where `remaining.lstrip(letter)` builds a new string for each run.

- **What is wrong:** Each pass copies the whole rest of the text. A text of $L$ letters with $r$ runs costs $O(rL)$ time, which is $O(L^2)$ when neighboring letters differ. The brief asks for time linear in the input plus the output, and `solution.md` reaches $O(L)$. The returned string is always right, so only the running time shows the bug.
- **Minimal input:** Use `"ab" * (n // 2)` and double `n`. The right output is the same text, and both versions return it. The table shows the best of three runs on one laptop, so your times will differ. Look at the growth. When `n` grows by a factor of 8, the candidate takes about 68 times as long, and the fixed version takes about 8 times as long.

| Letters | Candidate, wrong growth | Fixed version, right growth |
|---|---|---|
| 50,000 | 0.019 s | 0.003 s |
| 100,000 | 0.108 s | 0.007 s |
| 200,000 | 0.400 s | 0.014 s |
| 400,000 | 1.252 s | 0.028 s |

- **Caught by:** silent: no existing test catches it. The encoder tests use only short texts, and `test_largest_inputs` covers only the decoder.
- **Fix:** Scan with an index, and close a run when the next letter differs or the text ends.

```diff
-    remaining = text
-    while remaining:
-        letter = remaining[0]
+    start = 0
+    for i, letter in enumerate(text):
         if letter not in _LETTERS:
-            index = len(text) - len(remaining)
-            raise ValueError(f"expected a letter at index {index}, got {letter!r}")
-        rest = remaining.lstrip(letter)
-        run = len(remaining) - len(rest)
-        parts.append(letter if run == 1 else f"{letter}{run}")
-        remaining = rest
+            raise ValueError(f"expected a letter at index {i}, got {letter!r}")
+        if i + 1 == len(text) or text[i + 1] != letter:
+            run = i + 1 - start
+            parts.append(letter if run == 1 else f"{letter}{run}")
+            start = i + 1
```

- **Why an LLM makes this mistake:** "Take the first run off the front and repeat" is short and easy to read. The call to `lstrip` hides the copy, so the loop looks linear.

**Missing test for Bug 3:** Add this method to `EncodeTests`, and add `import time` at the top of the file. It compares two sizes, so it does not depend on the speed of the machine. Linear growth gives a ratio near 8, quadratic growth gives a ratio near 64, and the limit of 24 leaves room for noise.

```python
def test_many_short_runs_take_linear_time(self):
    def best_time(size):
        text = "ab" * (size // 2)
        times = []
        for _ in range(3):
            begin = time.perf_counter()
            encoded = encode_run_length(text)
            times.append(time.perf_counter() - begin)
            self.assertEqual(encoded, text)
        return min(times)

    self.assertLess(best_time(400_000) / best_time(50_000), 24)
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for the proof. Bugs 1 and 2 need a small failing input with the wrong and the right output. Bug 3 needs times at two or more sizes, or a clear argument about the copies.
- Give 1 point for a correct fix and a test that would catch the bug again.

| Score | Reading |
|---|---|
| 8 to 9 | This is a strong round. You found the silent bug and proved it. |
| 5 to 7 | This is a fair round. You probably fixed what the tests showed and stopped when they passed. |
| 0 to 4 | Practice again. Read each function against the rules before you run the tests. |

Take away 1 point for each reported bug that is not real, because false alarms cost a team time. The behavior of `decode_json` on extra keys and the error in the middle of a stream both follow the Assumptions, so they are not bugs.
