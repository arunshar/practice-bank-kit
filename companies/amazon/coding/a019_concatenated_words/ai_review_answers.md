# a019 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 18 of the 27 existing tests. The nine failures come from Bug 1 and Bug 2. `Randomized.test_against_brute_force` fails for both bugs, so it passes only after you fix both.

**Bug 1:** `_generate`, line 111. A split with exactly `max_parts` parts is thrown away.

- **What is wrong:** `len(starts)` already counts the part that is being taken, and `fewest[end]` is the smallest number of parts still needed. Their sum is the smallest total for this path. The contract allows a total that equals `max_parts`, but the comparison `>=` rejects it. The error reaches `concatenated_words`, `splits_from_dictionary` and `iter_splits`, because all three use this walk.
- **Minimal input:** `concatenated_words(["a", "aa"], 2)`.
- **Wrong output:** `{}`.
- **Right output:** `{"aa": [["a", "a"]]}`.
- **Caught by:** `Variants.test_max_parts`, `Variants.test_separate_dictionary`, `Variants.test_iterator`, `Scale.test_tight_part_limit_finishes_quickly`, `Adversarial.test_limit_applies_to_the_whole_path` and `Randomized.test_against_brute_force`.
- **Fix:** Reject a path only when its smallest total is above the limit.

```diff
-        if max_parts is not None and len(starts) + plan.fewest[end] >= max_parts:
+        if max_parts is not None and len(starts) + plan.fewest[end] > max_parts:
```

- **Why an LLM makes this mistake:** The usual stop test in a search is `if len(path) >= limit`, and it runs before the next part is added. This check runs with the next part already counted, so the familiar comparison is off by one. A quick proof is that `two_word_splits(["a", "aa"])` finds the pair that `concatenated_words` misses with a limit of 2.

**Bug 2:** `concatenated_words_without_reuse`, lines 166 and 185. A word that is listed twice can still be used only once in a split.

- **What is wrong:** Assumption 7 says that a word listed twice may be used twice in one split. Line 166 removes the repeats, and the set `used` can record only that a part was taken. The number of copies is lost before the search starts.
- **Minimal input:** `concatenated_words_without_reuse(["a", "a", "aa"])`.
- **Wrong output:** `{}`.
- **Right output:** `{"aa": [["a", "a"]]}`.
- **Caught by:** `Variants.test_without_reuse`, `Scale.test_deep_split`, `Adversarial.test_copies_are_given_back_between_branches_and_words` and `Randomized.test_against_brute_force`.
- **Fix:** Count the copies, and compare the number used with the number listed.

```diff
+from collections import Counter
 from collections.abc import Iterable, Iterator
```

```diff
-    unique = list(dict.fromkeys(_normalize(words)))
-    root = _build_trie(unique)
+    copies = Counter(_normalize(words))
+    root = _build_trie(copies)
     result: dict[str, list[list[str]]] = {}
-    for word in unique:
+    for word in copies:
```

```diff
-        used: set[str] = set()
+        used: Counter[str] = Counter()
```

```diff
-                    used.remove(chosen.pop())
+                    used[chosen.pop()] -= 1
```

```diff
-            if part in used:
+            if used[part] == copies[part]:
```

```diff
-            used.add(part)
+            used[part] += 1
```

A `Counter` keeps the order of first appearance, so the order of the result does not change.

- **Why an LLM makes this mistake:** The phrase "without reuse" suggests a `used` set, which is the standard pattern in backtracking code. The set is correct when every entry is different. The rule about repeated entries appears only in the assumptions, and every other function in the file is right to remove repeats.

**Bug 3:** `_normalize`, line 45. Words that hold only whitespace are dropped as if they were empty.

- **What is wrong:** Assumption 8 ignores empty strings only. Assumption 9 says that matching is exact and that any Unicode character is allowed, so `" "` is an ordinary word of length 1. `word.strip()` is empty for `" "`, and the word is lost as a target and as a part. Every public function calls `_normalize`, so every one of them is affected.
- **Minimal input:** `concatenated_words(["a", " ", "a "])`.
- **Wrong output:** `{}`.
- **Right output:** `{"a ": [["a", " "]]}`.
- **Caught by:** silent: no existing test catches it. No test uses a word that holds whitespace, and the random tests use only the letters `a`, `b` and `c`.
- **Fix:** Test for the empty string itself.

```diff
-        if word.strip():
+        if word:
```

- **Why an LLM makes this mistake:** `if text.strip()` is the common way to skip blank lines in form input and text files. A model applies that habit to "ignore empty strings" without checking whether whitespace has a meaning here. The code looks careful, so a reviewer can easily read past it.

**Missing test:** This method goes in `EdgeCases`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate.

```python
    def test_whitespace_words_are_ordinary_words(self):
        words = ["new", " ", "york", "new york", "  "]
        expected = {"new york": [["new", " ", "york"]], "  ": [[" ", " "]]}
        self.assertEqual(concatenated_words(words), expected)
        self.assertEqual(count_splits(words), {"new york": 1, "  ": 1})
        self.assertEqual(two_word_splits(words), {"  ": [(" ", " ")]})
        self.assertEqual(list(iter_splits("new york", words)), [["new", " ", "york"]])
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
