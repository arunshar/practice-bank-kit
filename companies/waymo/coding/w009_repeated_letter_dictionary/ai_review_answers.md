# w009 AI review card, answer key

Do not read this file before you finish the review. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `is_stretched`, line 73, forgets the letters that are left over in the word.

- **What is wrong:** The loop stops when either string ends. The return line checks only that the typed string ended, so a word with extra letters at its end is accepted. `stretched_words` and `StretchLookup` use other code and stay correct, so the functions disagree with each other.
- **Minimal input:** `is_stretched("", "a")` returns `True`, and the right output is `False`. A more natural input is `is_stretched("hel", "help")`, which also returns `True` in place of `False`.
- **Caught by:** `StretchedTests.test_cases_in_every_form`, `StretchedTests.test_same_letter_in_two_separate_groups` and `RandomizedTests.test_all_short_pairs_against_expansion`.
- **Fix:**

```diff
-    return i == len(text)
+    return i == len(text) and j == len(word)
```

- **Why an LLM makes this mistake:** Many two-pointer matchers end with a check on one pointer, because a subsequence test needs only one. The model copies that familiar ending, although this problem must use up both strings.

**Bug 2:** `StretchLookup.__init__`, lines 92 and 93, sorts each group by word length and loses the dictionary order.

- **What is wrong:** The sort lets `matches` stop at the first word that is longer than the typed string (lines 101 and 102). The results then come out shortest first. The statement asks for the same list as `stretched_words`, which keeps the dictionary order.
- **Minimal input:** `StretchLookup(["aa", "a"]).matches("aa")` returns `["a", "aa"]`, and the right output is `["aa", "a"]`.
- **Caught by:** `StretchedTests.test_dictionary_examples` and `RandomizedTests.test_random_dictionaries`. The exhaustive test does not catch it, because its dictionary is already ordered by length.
- **Fix:** Remove the sort and the early exit together.

```diff
-        for group in self._groups.values():
-            group.sort(key=lambda entry: len(entry[0]))
```

```diff
-            if len(word) > len(text):
-                break
```

If you remove only the sort, the `break` skips valid words. For example, `StretchLookup(["aaa", "a"]).matches("aa")` would return `[]` in place of `["a"]`.

- **Why an LLM makes this mistake:** Sorting for an early exit is a common speedup, and the set of matches stays correct. The model improves the speed and forgets that the order is part of the contract.

**Bug 3:** `matching_words`, line 27, shrinks the typed string again for every dictionary word.

- **What is wrong:** The call `collapse_runs(text)` sits inside the comprehension condition, so Python runs it once per word. The cost is $O(kn + L)$ for $k$ words, a string of length $n$ and $L$ dictionary characters. It should be $O(n + k + L)$. At the limits of $10^5$ for both $n$ and $k$, this is about $10^{10}$ steps. `solve` calls this function and has the same problem.
- **Minimal input:** The returned list is always right, so the wrong output here is the running time. The smallest proof is a count: with `matching_words("a", ["b", "b"])`, `collapse_runs` runs 2 times, and the right number is 1. For a visible failure, use `matching_words("ab" * 50_000, ["cat"] * 2_000)`. It returns the correct `[]`, but it took between 17 and 26 seconds in our runs. The fixed version took less than 0.01 seconds.
- **Caught by:** silent: no existing test catches it. The existing speed test covers only `stretched_words`.
- **Fix:**

```diff
-    words = _load_words(dictionary)
-    return [word for word in words if word == collapse_runs(text)]
+    target = collapse_runs(text)
+    return [word for word in _load_words(dictionary) if word == target]
```

- **Why an LLM makes this mistake:** The one-line comprehension reads like the problem statement, and it gives the right answer on every small example. The repeated call hides the extra loop.

This test method catches the bug. Add it to `MatchingWordsTests` in `test_solution.py`, which already imports `time`.

```python
    def test_long_string_with_many_words(self):
        text = "ab" * 50_000
        words = ["cat"] * 500
        started = time.perf_counter()
        self.assertEqual(matching_words(text, words), [])
        self.assertLess(time.perf_counter() - started, 1.0)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the right function and saying what is wrong.
- Give 1 point for a concrete input with the expected and the actual result. For Bug 3, a timing or a call count is enough.
- Give 1 point for a correct fix that breaks nothing else. For Bug 2, the fix must handle the `break` as well as the sort.

A score of 8 or 9 is strong. A score of 5 to 7 is a pass that needs practice. A score below 5 means you should repeat the card after a few days. Bug 3 separates the strong results, because a green test run does not reveal it. Subtract 1 point for each reported problem that is not real.
