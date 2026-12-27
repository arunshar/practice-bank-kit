# x007 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `LongestUniqueStream.feed`, lines 136 and 137, moves the window start backward.

- **What is wrong:** The code sets the start to one past the last copy of the item, even when that copy lies before the current window. The window then grows to the left again and takes in a repeat that it had already dropped. The function `_find_window` has the correct check, so the stream disagrees with `longest_unique_length` on the same items.
- **Minimal input:** `LongestUniqueStream().feed([1, 2, 2, 1])`
- **Wrong output:** `3`, which counts the block `[2, 2, 1]`.
- **Right output:** `2`
- **Caught by:** `Stream.test_random_batches_match_every_prefix`. The hand-written test `test_block_crosses_batches` does not catch it, because its only repeated item is still inside the window.
- **Fix:**

```diff
             if item in self._last_seen:
-                self._start = self._last_seen[item] + 1
+                self._start = max(self._start, self._last_seen[item] + 1)
```

- **Why an LLM makes this mistake:** The model writes the follow-up as a fresh rewrite of the main loop. The short form "jump past the last copy" reads well and works on the usual examples, so the rule that the start never moves back gets lost.

**Bug 2:** `longest_unique_block_alt`, line 57, copies the block at every improvement.

- **What is wrong:** The slice `items[left:right + 1]` runs each time the best length grows. With $u$ different items in a row, the copies add up to $1 + 2 + \dots + u = u(u+1)/2$ items. The time is quadratic, although the docstring says O(n) and the question asks for about $O(n)$ time with the building of the block included.
- **Minimal input:** `longest_unique_block_alt([1, 2, 3, 4])` shows the pattern. The returned block is correct, so the proof must count the copied items.
- **Wrong output:** The slices copy 10 items for this input, and they copy 2,001,000 items for `range(2000)`.
- **Right output:** One slice at the end copies 4 items for this input, and it copies 2,000 items for `range(2000)`.
- **Caught by:** `BlockForm.test_total_copying_stays_linear`
- **Fix:**

```diff
-    best = items[:0]
-    left = 0
+    left = best_start = best_length = 0
     for right, item in enumerate(items):
         while item in window:
             window.remove(items[left])
             left += 1
         window.add(item)
-        if len(window) > len(best):
-            best = items[left:right + 1]
-    return best
+        if len(window) > best_length:
+            best_start, best_length = left, len(window)
+    return items[best_start:best_start + best_length]
```

After this change `right` is not used, so the loop can also become `for item in items`.

- **Why an LLM makes this mistake:** Saving the best answer as a value is the shortest code. The model counts the set operations, states O(n), and does not count the hidden cost of a slice.

**Bug 3:** `answer_for_input`, lines 74 and 75, checks only one line after line 2.

- **What is wrong:** Assumption 9 allows blank lines after line 2 and says that any other text raises `ValueError`. The code looks at line 3 alone. If line 3 is blank, text on line 4 or later is ignored without an error.
- **Minimal input:** `answer_for_input("1\nA\n\nB")`
- **Wrong output:** `1`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. The test `ProgramForm.test_rejected_input` puts its extra text directly on line 3.
- **Fix:**

```diff
-    trailing = lines[2] if len(lines) > 2 else ""
-    if trailing.strip(" "):
+    if any(line.strip(" ") for line in lines[2:]):
         raise ValueError("unexpected text after line 2")
```

- **Why an LLM makes this mistake:** The model copies the safe pattern that it just used for line 2, which reads one line by its index. It pictures the simple bad input with one extra line and does not combine the two parts of the rule.
- **Test that catches it:** Add this method to the class `ProgramForm`.

```python
    def test_text_after_a_blank_line_is_rejected(self):
        for text in ("1\nA\n\nB", "0\n\n\nA", "2\r\nA B\r\n\r\n\r\nC\r\n"):
            with self.assertRaises(ValueError, msg=repr(text)):
                answer_for_input(text)
```

**Missing tests:** Besides the method above, a good answer adds the stream case `[1, 2, 2, 1]` as a small named test, because only a random test covers it now. It can also compare the stream with `longest_unique_length` on the same items.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- 1 point is for finding the bug and naming the line.
- 1 point is for a proof with a concrete input, the actual result and the expected result. For Bug 2, a count of copied items or a timing at two sizes is the proof.
- 1 point is for a correct and small fix that keeps the other tests green.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. The reviewer found the silent bug by reading the assumptions. |
| 6 to 7 | This is a passing result. The reviewer found the two tested bugs and explained both of them well. |
| 3 to 5 | This is a partial result. The reviewer followed the failing tests but missed a cause or a proof. |
| 0 to 2 | This is a weak result. Study `solution.md` and try the card again. |

Take away 1 point for each correct line that the reviewer reports as a bug without a failing input.
