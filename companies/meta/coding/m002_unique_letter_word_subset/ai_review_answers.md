# m002 AI review answers

The candidate has three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `best_subset_large`, inner function `cover`, lines 181 to 187. The search never tries to leave the pivot letter uncovered.

- **What is wrong:** The search picks the rarest remaining letter and tries every word that holds it. It then records a failure and gives up. The best selection may use no word with that letter, so this second case must be searched too.
- **Minimal input:** `best_subset_large(["ab", "acd"])`
- **Wrong output:** `["ab"]`, which covers 2 letters. The letter `b` is the pivot, so the code only considers `ab`.
- **Right output:** `["acd"]`, which covers 3 letters.
- **Caught by:** `test_longest_word_is_a_trap`, `test_all_months`, `test_against_brute_force` and `test_against_brute_force_without_internal_repeats`. The test `test_a_letter_may_stay_uncovered` sounds like the right one, but it passes. In its input the letter `b` is tied with `z` as the rarest, and `b` comes first in the alphabet, so the code picks a pivot that the best selection does cover.
- **Fix:**

```diff
             if found is not None:
                 return found + [mask]
-        failed[letters] = target
-        return None
+        found = cover(others, target)
+        if found is None:
+            failed[letters] = target
+        return found
```

- **Why an LLM makes this mistake:** Branching on the rarest item is the standard method for exact cover, where every item must be covered. The model copies that pattern and misses that this problem does not require full coverage.

**Bug 2:** `best_subset_with_limit`, line 264. The `proven` flag is wrong when the search finishes on exactly the last allowed step.

- **What is wrong:** The code infers from `steps < max_steps` that the search finished. A search can use all of its steps and still be complete. An empty list with a limit of 0 is also complete.
- **Minimal input:** `best_subset_with_limit([], 0)`
- **Wrong output:** `([], False)`
- **Right output:** `([], True)`
- **Second input:** `best_subset_with_limit(["ab"], 1)` returns `(["ab"], False)`, and the right output is `(["ab"], True)`.
- **Caught by:** `test_zero_steps` and `test_exact_step_boundary`.
- **Fix:** Record the moment when the limit really cuts the search. Changing `<` to `<=` is not a fix, because `steps` never exceeds `max_steps` and the flag would then always be True.

```diff
     steps = 0
+    stopped = False
 
     def extend(start: int, used: int) -> None:
-        nonlocal best, best_size, steps
+        nonlocal best, best_size, steps, stopped
...
             if max_steps is not None and steps >= max_steps:
+                stopped = True
                 return
...
     extend(0, 0)
-    proven = max_steps is None or steps < max_steps
-    return _restore_words(words, first, best), proven
+    return _restore_words(words, first, best), not stopped
```

- **Why an LLM makes this mistake:** Deriving a status from a counter is shorter than passing the status up through the recursion. The shortcut is right except when the counter ends exactly at the limit, and a model rarely runs that boundary case.

**Bug 3:** `max_total_length`, line 201. The size-only variant returns an unproven total as if it were the largest one.

- **What is wrong:** The function runs the step-limited search with a budget of 1,000,000 steps and discards the `proven` flag. When the budget runs out, the total can be too small, and the caller gets no warning. `answer_from_text` calls this function, so it has the same fault.
- **Failing input:** This list has 255 words. It holds `abc`, `def` and `ghi`, all 126 four-letter choices from `a` to `i`, and all 126 four-letter choices from `j` to `r`. A much shorter list does not use up the budget easily.

```python
from itertools import combinations

words = ["abc", "def", "ghi"]
for group in ("abcdefghi", "jklmnopqr"):
    words += ["".join(letters) for letters in combinations(group, 4)]
max_total_length(words)
```

- **Wrong output:** 16
- **Right output:** 17. The words `abc`, `def` and `ghi` cover all nine letters of the first group. The second group has only four-letter words, so it adds at most 8 of its nine letters. The total is therefore 9 + 8.
- **Caught by:** silent: no existing test catches it. The tests call `max_total_length` on at most 200 words, and the budget is enough for those lists. The long-list tests call only `best_subset_large`.
- **Fix:** Use the exact solver for long lists. Fix Bug 1 as well, because this function then depends on `best_subset_large`. The constant `SEARCH_BUDGET` is no longer needed. Raising the budget only moves the failure to a harder list.

```diff
-    subset, _ = best_subset_with_limit(words, SEARCH_BUDGET)
-    return sum(len(word) for word in subset)
+    return sum(len(word) for word in best_subset_large(words))
```

- **Why an LLM makes this mistake:** A cap on the work looks like a sensible safety measure, and `subset, _ =` is a common way to unpack a pair. The discarded value is the one that says whether the answer can be trusted.
- **Missing test:** Add this method to `ScaleTests` in `test_solution.py`. The file already imports `itertools`.

```python
    def test_size_only_is_exact_when_the_search_is_long(self):
        # abc, def and ghi cover nine letters. The other nine letters have
        # only four-letter words, so they add at most eight.
        words = ["abc", "def", "ghi"]
        for group in ("abcdefghi", "jklmnopqr"):
            words += ["".join(q) for q in itertools.combinations(group, 4)]
        self.assertEqual(max_total_length(words), 17)
        self.assertEqual(answer_from_text(f"{len(words)}\n" + " ".join(words)), "17")
```

**Not a bug:** `best_subset_small` tries all subsets and recurses once per word. That is acceptable, because its contract covers only short lists of about 12 words.

**Also not a bug:** `max_alphabet_coverage` uses branch and bound over the word list. Its answers are correct, but it can be slow on hard inputs. The reference solution uses a different search, which `solution.md` explains.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the faulty line.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.

| Points | Meaning |
|---|---|
| 8 to 9 | You found all three bugs, including the silent one, and proved them. This is a strong result. |
| 5 to 7 | You handled the bugs that the tests show. Practice reading each discarded return value and each limit. |
| 0 to 4 | Work through the failing tests one at a time, and trace the smallest failing input by hand. |

Take away 1 point for each reported problem that is not real and that you could not support with a failing input.
