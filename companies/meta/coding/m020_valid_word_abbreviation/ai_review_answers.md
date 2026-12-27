# m020 AI review answers

Read this file only after you finish the review card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `valid_word_abbreviation`, line 33. The bounds check before the letter comparison is off by one.

- **What is wrong:** The valid positions in the word are 0 to `n - 1`. The check `pos > n` lets `pos == n` through, so `word[pos]` reads one place past the end and raises `IndexError`. This happens when the word is fully covered and `abbr` still has a letter.
- **Minimal input:** `valid_word_abbreviation("a", "aa")` raises `IndexError`. The right output is `False`. The input `("apple", "5e")` fails in the same way after a number.
- **Caught by:** `BaseTests.test_end_of_word` catches it with `"5e"` and `"applee"`. These tests also catch it: `test_empty_strings`, `test_exhaustive_small`, `test_more_non_ascii_digits_and_signs` and `test_random_against_regex` in `BaseTests`, and `JsonTests.test_round_trip`.
- **Fix:** Reject the position that equals the length.

```diff
-            if pos > n or word[pos] != ch:
+            if pos >= n or word[pos] != ch:
```

- **Why an LLM makes this mistake:** The value `pos == n` is legal at the end of the scan, where it means success. The model carries that idea into the loop, where the code is about to read a letter and `n` is no longer legal. All the examples in the statement still pass.

**Bug 2:** `words_matching`, lines 101 and 102. The variant drops the leading zero rule.

- **What is wrong:** The base function rejects a number that starts with `0`. This function parses `abbr` again with its own loop, and that loop has no such check. It reads `01` as 1 and `a0` as `a`.
- **Minimal input:** `words_matching(["a"], "01")` returns `["a"]`. The right output is `[]`, because `01` is not a valid short form of any word.
- **Caught by:** `WordsMatchingTests.test_edges` catches it with `"02"`, and so does `WordsMatchingTests.test_random`.
- **Fix:** Repeat the check from the base function.

```diff
         if ch in _DIGITS:
+            if count == 0 and ch == "0":
+                return []
             count = count * 10 + int(ch)
```

- **Why an LLM makes this mistake:** The model rewrites the parser for a new purpose, which is to collect a length and fixed letters. It keeps the steps that build the result and forgets the step that only rejects input. The example for the variant contains no zero, so nothing reminds it.

**Bug 3:** `valid_word_abbreviation`, line 29. The number grows without a limit, so a long run of digits takes quadratic time.

- **What is wrong:** The code never compares `count` with the letters that are left while it reads digits. A run of `d` digits builds an integer with `d` digits, and each multiplication walks over the whole integer. The run costs `O(d^2)` time and `O(d)` space. The module docstring promises `O(len(abbr))` time and `O(1)` extra space. The returned value is still correct, so only the cost is wrong.
- **Minimal input:** `valid_word_abbreviation("abc", "9" * 100_000)` returns `False` in both versions. In one run the candidate took 0.07 seconds for 25,000 digits, 0.27 seconds for 50,000 and 1.10 seconds for 100,000. The time grows about four times when the length doubles. The fixed code took less than 0.001 seconds each time. Inputs within the stated limit of 10 characters show no difference.
- **Caught by:** silent: no existing test catches it. `BaseTests.test_very_long_inputs` uses 100,000 digits, but it checks only the returned value, so it passes slowly.
- **Fix:** Stop as soon as the number passes the end of the word.

```diff
             count = count * 10 + int(ch)
+            if count > n - pos:
+                return False
```

- **Why an LLM makes this mistake:** Python integers never overflow, so the short code gives correct answers. The model counts one step for each character and treats every arithmetic step as constant time.

This test method catches Bug 3. Add it to `BaseTests`. It measures peak memory, so it does not depend on the speed of the machine.

```python
    def test_long_number_needs_constant_memory(self):
        import tracemalloc

        abbr = "9" * 20_000
        tracemalloc.start()
        try:
            self.assertIs(valid_word_abbreviation("abc", abbr), False)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 4_000)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **One point for finding it:** The candidate names the function and explains the cause.
- **One point for proving it:** The candidate gives a concrete input with the wrong and right outputs. For Bug 3, a timing or memory comparison is the proof.
- **One point for fixing it:** The fix is correct, and the candidate names or writes a test that covers it.

A score of 8 or 9 is strong, and it requires finding Bug 3 without help. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card on another day. Subtract one point for each correct piece of code that the candidate reports as a bug and does not withdraw after testing.
