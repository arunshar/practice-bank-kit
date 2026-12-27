# s010 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `max_disjoint_occurrences` | 115 | yes |
| 2 | `max_occurrences_exact_unique` | 131 | yes |
| 3 | `max_occurrences_large_lengths` | 156 | no |

**Bug 1:** `max_disjoint_occurrences`, line 115, rejects an occurrence that touches the last counted one.

- **What is wrong:** Line 117 stores `start + min_length`, which is the first index after the counted copy. A new copy that starts exactly there shares no index with the old one, so it must count. The test `start > last_end[piece]` treats the stored end as if it belonged to the copy. Assumption 8 in `question.md` says that two occurrences may touch.
- **Minimal input:** `max_disjoint_occurrences("aa", 1, 1, 1)` returns 1, and the right output is 2. The example from the assumptions fails too: `max_disjoint_occurrences("abab", 2, 2, 2)` returns 1, and the right output is 2.
- **Caught by:** `test_disjoint` and `test_at_most_rules`.
- **Fix:**

```diff
-        if piece not in last_end or start > last_end[piece]:
+        if piece not in last_end or start >= last_end[piece]:
```

- **Why an LLM makes this mistake:** Interval code appears in two styles. With an inclusive end, the right test is `start > end`. With an exclusive end, the right test is `start >= end`. The model mixes the end from one style with the comparison from the other.

**Bug 2:** `max_occurrences_exact_unique`, line 131, checks only one length.

- **What is wrong:** The base problem needs only the shortest length, because every prefix of a qualifying piece also qualifies. That argument fails here, because a prefix can have fewer different characters than the whole piece. The code still picks one length, the larger of `min_length` and `exact_unique`, and it never reads the longer lengths up to `max_length`. The docstring states the false argument with confidence.
- **Minimal input:** `max_occurrences_exact_unique("abbc", 1, 4, 3)` returns 0, and the right output is 1. The pieces of length 3 are `abb` and `bbc`, and each has two different characters. The whole string has three.
- **Caught by:** `test_exact_rule`, which compares the code with a brute force on random strings. The hand-written `test_exact_unique_needs_longer_pieces` misses the bug. In two of its cases the best piece already has the one length that the code checks, and in the third case no piece qualifies.
- **Fix:** Check every length from that starting point, with a new map for each length.

```diff
-    length = max(min_length, exact_unique)
-    if length > max_length:
-        return 0
-    counts: dict[str, int] = {}
-    for start, unique in _windows(s, length):
-        if unique == exact_unique:
-            piece = s[start : start + length]
-            counts[piece] = counts.get(piece, 0) + 1
-    return max(counts.values(), default=0)
+    best = 0
+    for length in range(max(min_length, exact_unique), min(max_length, len(s)) + 1):
+        counts: dict[str, int] = {}
+        for start, unique in _windows(s, length):
+            if unique == exact_unique:
+                piece = s[start : start + length]
+                counts[piece] = counts.get(piece, 0) + 1
+        best = max(best, max(counts.values(), default=0))
+    return best
```

- **Why an LLM makes this mistake:** The shortest-length shortcut is the well-known trick for this problem. The model carries it over to the variant and adjusts the starting length, which looks like careful work. It does not prove the shortcut again under the new rule.

**Bug 3:** `max_occurrences_large_lengths`, line 156, copies the whole window at every step.

- **What is wrong:** Follow-up 2 in `question.md` says that `min_length` can be close to the length of `s` and asks what changes. This function changes nothing that matters. Let $n$ be the length of `s` and $m$ be `min_length`. The slice and its hash cost $O(m)$ for each of the $n - m + 1$ windows, so the time is $O((n - m + 1)m)$. This is quadratic when $m$ is about $n/2$. The map also keeps every different window, so the memory can be quadratic too. The returned value is always correct.
- **Minimal input:** This bug shows up as cost, so the input must be long. Take a random string of 20,000 letters from `ab`, with both lengths equal to 10,000 and `max_unique` equal to 2. The code returns the right answer, which is 1, but its peak memory was about 101 MB in my run. The right behavior is a peak that grows about linearly with $n$, and the fixed version used about 3.5 MB. Time shows the same problem. For `"abc" * 66_000` with both lengths equal to 99,000, the candidate took about 6 seconds and the fixed version took about 0.4 seconds.
- **Caught by:** silent: no existing test catches it. `test_very_long_pieces` has 10,001 windows of 20,000 characters, but it sets no time limit. Its string has only three different windows, so the memory stays small as well.
- **Fix:** Give each block an integer label, and double the block length until it reaches `min_length`. Two equal labels then mean two equal pieces. The expected time is $O(n \log m)$ and the space is $O(n)$.

```diff
     _validate(min_length, max_length, max_unique)
-    counts: dict[str, int] = {}
+    if min_length > len(s):
+        return 0
+    labels: dict[str, int] = {}
+    names = [labels.setdefault(ch, len(labels)) for ch in s]
+    size = 1
+    while size < min_length:
+        next_size = min(2 * size, min_length)
+        shift = next_size - size
+        pairs: dict[tuple[int, int], int] = {}
+        names = [
+            pairs.setdefault((names[i], names[i + shift]), len(pairs))
+            for i in range(len(s) - next_size + 1)
+        ]
+        size = next_size
+    counts: dict[int, int] = {}
     best = 0
     for start, unique in _windows(s, min_length):
         if unique > max_unique:
             continue
-        window = s[start : start + min_length]
-        counts[window] = counts.get(window, 0) + 1
-        best = max(best, counts[window])
+        name = names[start]
+        counts[name] = counts.get(name, 0) + 1
+        best = max(best, counts[name])
     return best
```

- **Why an LLM makes this mistake:** A slice looks like one cheap operation, and the code has a single visible loop. The model calls that "one pass" and does not count the cost of the slice. The habit is harmless in the base problem, because there the length is at most 26.
- **Missing test:** Add this method to `SizeTests` in `test_solution.py`, and add `import tracemalloc` at the top of that file. It measures memory, because a time limit depends on the machine. It fails on the original candidate and passes on the reference solution.

```python
    def test_large_lengths_do_not_store_every_long_piece(self):
        rng = random.Random(5)
        s = "".join(rng.choice("ab") for _ in range(20_000))
        tracemalloc.start()
        try:
            self.assertEqual(max_occurrences_large_lengths(s, 10_000, 10_000, 2), 1)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 20_000_000)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `max_occurrences` uses `max_length` only in the check of the limits. That is right, because a longer qualifying piece never occurs more often than its prefix of length `min_length`.
- `_count_pieces` also copies each window. That is acceptable for the base problem, because the length is at most 26.
- `most_frequent_substring` has no code for ties. That is right, because the map keeps the order of first occurrence and `max` returns the first of several equal entries.
- `longest_most_frequent_substring` uses binary search on the length. That is right, because the best count never rises as the length grows.
- `_windows` runs `inside[entering] += 1` without a check for a missing key. That is right, because a `Counter` returns 0 for a missing key.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with an input, the wrong result and the right result. For Bug 3, a measured time or memory use counts as the result. |
| 1 | Fixed it with a change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by asking what each line costs.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because every returned value is correct.
- **0 to 4 points:** This is not a pass yet. Practice checking each shortcut against the changed rule before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
