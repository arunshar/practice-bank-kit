# p122 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 25 of the 31 existing tests. Five of the six failures come from Bug 1, and one comes from Bug 2.

**Bug 1:** `integer_key`, line 99. The bit field for each letter is one bit too small when `longest` is a power of two of at least 2.

- **What is wrong:** A count can be any value from 0 to `longest`, so a field must be able to hold `longest` itself. The code sizes the field for `longest - 1`. When `longest` is 2, 4, 8 and so on, a full count carries into the field of the next letter. `group_anagrams_integer` uses this key, so it merges words that are not anagrams.
- **Minimal input:** Call `group_anagrams_integer(["aa", "b"])`.
- **Wrong output:** The call returns `[["aa", "b"]]`, because `integer_key("aa", 2)` and `integer_key("b", 2)` are both 2.
- **Right output:** The call returns the two groups `["aa"]` and `["b"]`, in any order. With fields of two bits, the keys are 2 and 4.
- **Caught by:** `EdgeTests.test_batch_whose_longest_word_has_a_power_of_two_length`, `EdgeTests.test_same_letters_with_different_counts`, `IntegerKeyTests.test_equal_exactly_for_anagrams`, `IntegerKeyTests.test_full_count_does_not_spill_into_the_next_letter` and `RandomTests.test_against_brute_force`.
- **Fix:** Use the bit length of the largest possible count.

```diff
-    width = max(1, (longest - 1).bit_length())
+    width = longest.bit_length()
```

- **Why an LLM makes this mistake:** The expression `(n - 1).bit_length()` is the usual way to find the bits for `n` different values that start at 0. Here there are `longest + 1` different values. The `max(1, ...)` guard also makes the line look as if someone had checked its edge cases.

**Bug 2:** `LiveAnagramGroups.group_of`, line 144. A query about an unknown string stores an empty group.

- **What is wrong:** `self._groups` is a `defaultdict`, so reading a missing key with square brackets inserts an empty list. The contract says that `group_of` does not store the string that it is asked about. The empty group then appears in `groups()`. It also fixes the position of that group too early, and memory grows with every new query.
- **Minimal input:** Create `live = LiveAnagramGroups()`, call `live.group_of("ab")`, and then call `live.groups()`.
- **Wrong output:** `live.groups()` returns `[[]]`.
- **Right output:** `live.groups()` returns `[]`.
- **Second symptom:** After the same query, call `live.add("c")` and `live.add("ab")`. The code returns `[["ab"], ["c"]]` from `groups()`, and the right order is `[["c"], ["ab"]]`.
- **Caught by:** `LiveTests.test_add_and_query`.
- **Fix:** Read with `get`, which never inserts a key.

```diff
-        return list(self._groups[_signature(text)])
+        return list(self._groups.get(_signature(text), ()))
```

- **Why an LLM makes this mistake:** A `defaultdict` is the standard idiom for grouping, and it is correct in `_group` and in `add`. The model reuses the same expression for a read. The value that `group_of` returns is still right, so the damage shows only in a later call.

**Bug 3:** `_signature`, line 53. The key takes quadratic time for a string with many distinct characters.

- **What is wrong:** `text.count(char)` scans the whole string, and the code calls it once for each distinct character. The cost is $O(kd)$ for a string of length $k$ with $d$ distinct characters. That is $O(k^2)$ when most characters differ. The output is correct, but the counts should come from one scan in $O(k)$ expected time. Within the source limits there are at most 26 distinct letters, so the cost is small there. The assumptions in `question.md` go further: the function accepts any characters, and its time must stay in line with the total length. `LiveAnagramGroups` uses the same key, so `add` and `group_of` are slow too.
- **Minimal input:** Call `group_anagrams(["".join(map(chr, range(0x10000, 0x10000 + n)))])` and double `n` until the growth is clear. This is a performance bug, so the proof is a running time.
- **Wrong behavior:** The time grows about four times when `n` doubles. One run with Python 3.14 took 0.15 s for 20,000 characters, 0.59 s for 40,000 and 3.6 s for 100,000.
- **Right behavior:** The time grows about in line with `n`. The fixed code took 0.02 s for 100,000 characters in the same run. Both versions return one group that holds the string.
- **Caught by:** silent: no existing test catches it. `EdgeTests.test_long_strings` uses 40,000 characters, but only two of them are distinct, so two scans are enough.
- **Fix:** Count every character in one scan.

```diff
-from collections import defaultdict
+from collections import Counter, defaultdict
```

```diff
-    return frozenset((char, text.count(char)) for char in set(text))
+    return frozenset(Counter(text).items())
```

- **Why an LLM makes this mistake:** The one-line form is short and reads like the definition of the key. With 26 letters it is even fast, because `str.count` runs in C. The cost appears only when the alphabet is large, and the model does not connect "any characters" with the size of the alphabet.

This test catches Bug 3. It compares the code with the sorting baseline on the same machine, so the limit does not depend much on the speed of the computer. Add `import time` at the top of the test file, and put the method in `EdgeTests`.

```python
    def test_many_distinct_characters_do_not_cost_quadratic_time(self):
        text = "".join(map(chr, range(0x10000, 0x10000 + 100_000)))
        started = time.perf_counter()
        expected = group_anagrams_baseline([text])
        baseline = time.perf_counter() - started
        started = time.perf_counter()
        actual = group_anagrams([text])
        elapsed = time.perf_counter() - started
        self.assertEqual(actual, expected)
        self.assertLess(elapsed, 20 * baseline + 0.2)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong result and the right result. For Bug 3, accept measured times at two or more sizes, or a clear count of the scans.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
