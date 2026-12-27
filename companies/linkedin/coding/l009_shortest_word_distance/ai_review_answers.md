# l009 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`. The original fails 3 of the 26 existing tests.

**Bug 1:** `_gap_by_searching`, line 65. The bounds check skips index 0 of the common list.

- **What is wrong:** The check `0 < neighbor` was meant to stop `split - 1` from becoming -1. It also rejects index 0, which is a valid position. The starting value of `best` covers `common[0]` only for the first rare position. A later rare position that is closest to `common[0]` gets a wrong answer.
- **Failing input:** `SkewedWordDistance(["a", "a", "b", "b", "b"]).shortest("a", "b")` returns 2. The right answer is 1, from positions 1 and 2. The counts 2 and 3 matter, because they send the query to the binary search path.
- **Caught by:** `AdversarialTest.test_every_short_list` and `DifferentWordsTest.test_randomized_against_brute_force`. The hand-written example tests all pass.
- **Fix:**

```diff
-            if 0 < neighbor < len(common):
+            if 0 <= neighbor < len(common):
```

- **Why an LLM makes this mistake:** The usual guard is `split > 0`, applied to the split point. The model merged two guards into one loop and kept the strict sign, but the variable is now the neighbor's own index. The starting value of `best` then hides the error in simple examples.

**Bug 2:** `shortest_distance_once`, line 120. The function accepts two equal words.

- **What is wrong:** `question.md` says that every interface except `shortest_distance_allow_same` raises `ValueError` when the words are equal. This function passes the query straight to the version that allows equal words, so it drops the rule. Its docstring does not mention the rule either.
- **Failing input:** `shortest_distance_once(["a", "b", "a"], "a", "a")` returns 2. The right result is a `ValueError`.
- **Caught by:** `ValidationTest.test_equal_words_are_rejected`.
- **Fix:**

```diff
+    if word1 == word2:
+        raise ValueError("the two words must be different")
     return shortest_distance_allow_same(words, word1, word2)
```

- **Why an LLM makes this mistake:** The model sees that one variant generalizes the other and reuses the code. The reuse is good, but the narrower function has a stricter contract. The model checks that valid queries work and forgets the queries that must fail.

**Bug 3:** `SkewedWordDistance.shortest`, line 103. Two different pairs can share one cache key.

- **What is wrong:** The key joins the two words with `|`, but a word may contain that character. The pairs `("a|b", "c")` and `("a", "b|c")` both become `a|b|c`. The second query then returns the stored answer of the first.
- **Failing input:** Build `finder = SkewedWordDistance(["a", "a|b", "c", "b|c"])`. The call `finder.shortest("a|b", "c")` correctly returns 1. The next call `finder.shortest("a", "b|c")` returns 1, but the right answer is 3, from positions 0 and 3. A new object answers the second query correctly, so the order of the queries matters.
- **Caught by:** silent: no existing test catches it.
- **Fix:** The annotation of `_cache` should change to `Dict[Tuple[str, ...], int]` as well.

```diff
-        key = "|".join(sorted((word1, word2)))
+        key = tuple(sorted((word1, word2)))
```

- **Why an LLM makes this mistake:** Joined string keys are common in code from languages without hashable tuples. The model pictures plain English words, so the separator looks safe. The statement allows any string as a word.
- **Missing test:** Add this method to a `unittest.TestCase` class in `test_solution.py`.

```python
def test_cached_pairs_with_a_separator_do_not_collide(self):
    finder = SkewedWordDistance(["a", "a|b", "c", "b|c"])
    self.assertEqual(finder.shortest("a|b", "c"), 1)
    self.assertEqual(finder.shortest("a", "b|c"), 3)
```

This test targets the separator `|`. A review should also ask for a tuple key, because a different separator would only move the problem.

**Code that is correct:** These parts look unusual, but they are not bugs.

- `_gap_by_merging` may stop when one list ends, because every position in that list has already met its best partner.
- `shortest_distance_allow_same` tracks only the latest matching position. The closest pair of different words always has no other copy of either word between them, so that position is enough.
- The cache stores nothing for a bad query, because `pair` raises an error first.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a concrete failing input with the wrong and right results.
- Give 1 point for a small fix that keeps all other tests green.
- Take away 1 point for each correct part that you reported as a bug.

| Score | Meaning |
| --- | --- |
| 8 to 9 | You found all three bugs, including the silent one. This is a strong result. |
| 5 to 7 | You found the bugs that the tests show. Practice looking for inputs that the tests never try. |
| 0 to 4 | Repeat the card after a few days. Compare each function with the rules in `question.md` one at a time. |
