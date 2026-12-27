# s004 AI review answers

The candidate has three planted bugs. The existing tests catch Bug 2 and Bug 3, and Bug 1 is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `longest_with_limit`, line 87, hides a scan of the whole count map inside the loop.

- **What is wrong:** The loop condition calls `max(counts.values())` at every step. This reads one count for each different character in the window, so the cost is $O(n \cdot A)$ for $A$ different characters. The docstring promises $O(n)$. With many different characters the work becomes quadratic.
- **Minimal input:** Use 20,000 different characters with `limit = 1`. The returned value is 20,000 in both versions, so only the cost is wrong. The loop reads about $n^2 / 2$ = 200 million counts, and it took between 3 and 6 seconds on the machine that built this card. The right version does one lookup per character and took less than 0.03 seconds. A text of the maximum assumed length, $10^5$, could need 25 times as much work as this one.
- **Caught by:** silent: no existing test catches it. The tests for this function use at most four different characters, and `test_large_inputs` never calls it.
- **Fix:** Only the new character can be over the limit, because the window was valid before it arrived. Watch that one count.

```diff
-        while max(counts.values()) > limit:
+        while counts[character] > limit:
```

- **Why an LLM makes this mistake:** The condition is a direct translation of "every character occurs at most `limit` times". It is correct and short, and a call to `max` does not look like a loop. The usual small examples never show the cost.

This test method catches it. Add it to `LimitTests`, and add `import time` at the top of the file.

```python
    def test_many_different_characters_stay_linear(self):
        text = "".join(chr(code) for code in range(0x4E00, 0x4E00 + 20_000))
        started = time.perf_counter()
        self.assertEqual(longest_with_limit(text, 1), 20_000)
        self.assertLess(time.perf_counter() - started, 1.0)
```

**Bug 2:** `DistinctStream.add`, line 116, lets the window start move backward.

- **What is wrong:** The code jumps to one past the last copy of the character, even when that copy already lies before the window. The start then moves left, and the window takes in a repeat again. The batch function `_longest_window` has the needed check, but the stream lost it.
- **Minimal input:** Add `a`, `b`, `b`, `a` and call `best()`. The wrong output is 3, and the right output is 2. At the last step the start falls from 2 to 1, so the code counts `"bba"`.
- **Caught by:** `StreamTests.test_every_prefix`. Its first text is `abbacd`, which begins with this input.
- **Fix:** Never let the start move back.

```diff
-            self._start = self._last_index[character] + 1
+            self._start = max(self._start, self._last_index[character] + 1)
```

- **Why an LLM makes this mistake:** The line "if seen, jump past the old copy" is the common short form of the idea. It works on `abcabcbb`, `bbbbb` and `pwwkew`, which are the examples that people quote most. A follow-up is often written again from memory, so a guard in the first function does not always reach the second one.

**Bug 3:** `_merge`, line 171, marks a merged block as distinct when its two halves share a character.

- **What is wrong:** The flag `all_distinct` becomes true when each half is distinct on its own. The halves can still have a character in common. A later merge trusts the flag and glues a cut prefix or suffix to the neighboring block, so it builds a piece that does not exist in the text.
- **Minimal input:** Call `longest_distinct_in_blocks(["a", "a", "b", "b", "c"])`. The wrong output is 3, and the right output is 2, because the text is `aabbc` and its longest pieces are `ab` and `bc`. The first round marks `aa` and `bb` as distinct. The second round then builds the suffix `ab`, and the last round joins it with `c` to get `abc`. The error needs a later round of merges, so two blocks alone never show it.
- **Caught by:** `BlockTests.test_random_cuts` and `BlockTests.test_every_way_to_cut_a_text`. The hand-written cases in `BlockTests` all pass.
- **Fix:** The merged block is distinct only when the merged prefix covers all of it.

```diff
-        all_distinct=left.all_distinct and right.all_distinct,
+        all_distinct=left.all_distinct
+        and right.all_distinct
+        and len(prefix) == len(left.prefix) + len(right.prefix),
```

- **Why an LLM makes this mistake:** Many merge summaries combine a flag with a plain `and`, for example "all values are positive". Distinctness does not combine this way, because it depends on both halves together. The formula looks symmetric and natural, and the main result of a single merge is still right.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the exact line.
- Give 1 point for the proof. Bug 2 and Bug 3 need an input with the wrong and the right output. Bug 1 needs an input with a measured time or a count of the steps.
- Give 1 point for a correct small fix and a test that would have caught the bug.
- A score of 8 or 9 is strong, and it requires finding the silent bug. A score of 5 to 7 is a pass with gaps. A score below 5 means you should repeat the card.
- Take away 1 point for each false alarm that you defend after a test disproves it. For example, `longest_distinct_substring_first_version` has a nested loop, but it is linear.
