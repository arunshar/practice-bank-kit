# u116 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate fails 8 of the 22 tests, and each bug fails at least one of them.

## The bugs

**Bug 1:** `_key_letters`, lines 13 and 18, accepts digits from other scripts.

- **What is wrong:** `str.isdigit` is true for every Unicode digit, and `int` converts many of them. The full-width digit `"２"` therefore passes as 2. The question allows only the ASCII digits 2 to 9.
- **Minimal input:** `letter_combinations("２")`
- **Wrong output:** `["a", "b", "c"]`
- **Right output:** `ValueError`
- **Caught by:** `TestCombinations.test_bad_digits`, `TestIterator.test_bad_digits_fail_at_the_call` and `TestKnownWords.test_bad_input`
- **Fix:** Compare with a fixed set of characters.

```diff
-    if digits and not digits.isdigit():
+    if any(digit not in "0123456789" for digit in digits):
```

- **Why an LLM makes this mistake:** `isdigit` reads like the exact check that the task needs, and it is right for every ASCII input.

**Bug 2:** `letter_combinations_without_recursion`, lines 45 to 48, returns `[""]` for an empty number.

- **What is wrong:** The loop never runs for an empty input, so the function returns its starting list. The recursive version in the same file has the early return, and this version does not.
- **Minimal input:** `letter_combinations_without_recursion("")`
- **Wrong output:** `[""]`
- **Right output:** `[]`
- **Caught by:** `TestCombinations.test_source_examples`, `TestCombinations.test_list_forms_return_an_empty_list` and `TestCombinations.test_random_against_brute_force`
- **Fix:** Return early.

```diff
-    partial = [""]
-    for letters in _key_letters(digits):
+    groups = _key_letters(digits)
+    if not groups:
+        return []
+    partial = [""]
+    for letters in groups:
```

- **Why an LLM makes this mistake:** One empty string is the right starting value for the loop, and mathematically an empty number has exactly one spelling. The question asks for a different result.

**Bug 3:** `words_for_number`, line 81, accepts words that are shorter than the number.

- **What is wrong:** The test `len(word) > len(letters)` rejects only the longer words. `zip` then stops at the end of a shorter word, so a word that spells only the first digits counts as a match.
- **Minimal input:** `words_for_number("22", ["a"])`
- **Wrong output:** `["a"]`
- **Right output:** `[]`
- **Caught by:** `TestKnownWords.test_whole_number_only` and `TestKnownWords.test_random_against_the_digits_of_each_word`
- **Fix:** Require equal lengths.

```diff
-        if word in seen or len(word) > len(letters):
+        if word in seen or len(word) != len(letters):
```

- **Why an LLM makes this mistake:** The length test looks like a guard against an index error, and `zip` hides the missing half of the condition.

## Not bugs

- The candidate lists the strings in alphabetical order. The question allows any order, so this is fine.
- `iter_letter_combinations` is a plain function that returns a generator. This is on purpose, because the check then runs at the call.
- `seen` also stores words that do not match. This costs memory and does not change the result.

## Scoring

Give up to 3 points for each bug, for a total of 9. Give one point for finding the cause, one for a failing input with both outputs, and one for a correct fix with a test that covers it. Subtract one point for each correct piece of code that is reported as a bug and not withdrawn after testing. A score of 8 or 9 is strong, and 5 to 7 is a pass with gaps.
