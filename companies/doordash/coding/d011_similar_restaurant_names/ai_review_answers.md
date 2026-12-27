# d011 AI review card, answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `are_similar`, line 29, accepts a single mismatch.

- **What is wrong:** The code handles two mismatches and then returns `True` for everything else. The remaining cases are zero mismatches and one mismatch. One mismatch means that a character was replaced, and no swap can do that.
- **Minimal input:** `are_similar("a", "b")` returns `True`. The right output is `False`. The question's own example `"cafe"` and `"cave"` fails in the same way.
- **Caught by:** `OneSwapTests.test_question_examples`, `OneSwapTests.test_shortest_names`, `OneSwapTests.test_case_space_and_punctuation_count`, `OneSwapTests.test_repeated_letters_around_the_swap` and `SharedTests.test_random_swaps_and_positions_against_brute_force`.
- **Fix:**

```diff
     if len(mismatches) == 2:
         i, j = mismatches
         return first[i] == second[j] and first[j] == second[i]
-    return True
+    return not mismatches
```

- **Why an LLM makes this mistake:** The model writes the interesting case of two mismatches with care. It then treats the last line as the "names are equal" case and does not list what else can reach it.

**Bug 2:** `are_similar_within_swaps`, line 79, prunes the search with a bound that is too high.

- **What is wrong:** The search drops a state when the swaps used plus a lower bound go over `k`. The code uses `m - 1` as the bound for `m` arrows. That is the cost of one single cycle. The arrows may form several separate cycles, and each cycle saves one swap. No mirrored pair is left at this point, so every cycle has at least three arrows and there are at most `m // 3` cycles. The correct lower bound is `m - m // 3`.
- **Minimal input:** `are_similar_within_swaps("abcdef", "bcaefd", 4)` returns `False`. The right output is `True`, because two separate rotations of three letters need two swaps each. Six is the shortest length that can fail, because two cycles of three arrows are needed.
- **Caught by:** `ManySwapTests.test_question_examples`, `ManySwapTests.test_same_shape_with_other_letters`, `ManySwapTests.test_two_separate_rotations` and `ManySwapTests.test_many_swaps`. The random test does not catch it, because it still passes when only this bug remains.
- **Fix:**

```diff
-        # A cycle of m arrows is closed by m - 1 swaps.
-        if swaps + len(state) - 1 > k:
+        # Every cycle left has three or more arrows, so there are at most m // 3 cycles.
+        if swaps + len(state) - len(state) // 3 > k:
             continue
```

- **Why an LLM makes this mistake:** The fact that a cycle of `m` arrows costs `m - 1` swaps is true and well known. The model applies it to all the arrows together and forgets that they may form disconnected parts. The comment above the line is correct about one cycle, so the line looks justified.

**Bug 3:** `are_k_anagrams`, lines 38 to 42, assumes that every character is a lowercase English letter.

- **What is wrong:** The code counts characters in a list with 26 slots. The question allows any Unicode character, and it says that case, spaces and punctuation count. A space, an apostrophe or an accented letter gives an index outside the list and raises `IndexError`. The capital letters from `G` to `Z` are worse. Their index is negative but still valid in Python, so they silently share a slot with a lowercase letter. For example, `"T"` gives index -13, which is the slot of `"n"`.
- **Minimal input:** `are_k_anagrams("T", "n", 0)` returns `True`. The right output is `False`. A more realistic input is `are_k_anagrams("joe's bar", "bar joe's", 0)`, which raises `IndexError`. The right output is `True`.
- **Caught by:** silent: no existing test catches it. Every k-anagram test uses only lowercase English letters. The Unicode tests cover only `are_similar`.
- **Fix:**

```diff
-    balance = [0] * 26
-    for a, b in zip(first, second):
-        balance[ord(a) - ord("a")] += 1
-        balance[ord(b) - ord("a")] -= 1
-    return sum(count for count in balance if count > 0) <= k
+    surplus = Counter(first) - Counter(second)
+    return sum(surplus.values()) <= k
```

- **Test that catches it:** Add this method to `KAnagramTests`.

```python
    def test_names_outside_lowercase_ascii(self):
        self.assertIs(are_k_anagrams("T", "n", 0), False)
        self.assertIs(are_k_anagrams("Taco", "naco", 0), False)
        self.assertIs(are_k_anagrams("Taco", "naco", 1), True)
        self.assertIs(are_k_anagrams("joe's bar", "bar joe's", 0), True)
        self.assertIs(are_k_anagrams("caf\u00e9", "\u00e9fac", 0), True)
```

- **Why an LLM makes this mistake:** Many published anagram problems promise lowercase English letters, and the 26-slot list is the usual answer there. The model repeats the familiar pattern and misses that this question has a wider constraint.

**Other missing tests:** The random test uses names of at most six characters, so it rarely builds two separate cycles of three. A random test with names of eight or nine characters would cover more cases, but the brute force would then need a faster method. Each variant should also run on the capital letters, spaces and accents that real names contain.

**Scoring:** Give one point for each part below, for a total of 12 points over 3 bugs.

| Part | Points for each bug |
|---|---|
| You found the bug and named the line. | 1 |
| You proved it with an input, the wrong output and the right output. | 1 |
| Your fix is correct and keeps the stated complexity. | 1 |
| You named the test that catches it, or wrote the missing test. | 1 |

- **10 to 12 points:** This is a strong review. It includes the silent bug with a failing input.
- **7 to 9 points:** This is a passing review. Practice comparing each function with the constraints, because green tests do not prove that a function is right.
- **0 to 6 points:** Repeat the card after you study [solution.md](solution.md).

Take away one point for each correct line that you report as a bug without a failing input. For Bug 2, removing the pruning altogether gives right answers but can make the search much slower, so it does not earn the point for the fix.
