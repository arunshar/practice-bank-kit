# b032 AI review card: answer key

Read this file only after your 30 minutes are over. The line numbers refer to the original `ai_candidate.py`. The unfixed candidate passes 7 of the 23 existing test methods. Many tests loop over inputs with `subTest`, so the runner prints far more than 16 failures.

**Bug 1:** Manacher's algorithm copies a mirror radius that it should still grow (`palindrome_radii`, line 73).

- **What is wrong:** The mirror radius is final only when the mirrored palindrome stops strictly inside the known palindrome. When `mirrored` equals `edge - i`, the palindrome at `i` touches the edge, and the text beyond the edge can still extend it. The candidate uses `<=`, so it copies the radius and skips the growth loop in that case.
- **Minimal input:** Call `palindrome_radii("aaa")`. At position 3 the mirror radius is 1 and the edge is 1 step away.
- **Wrong output:** `[0, 1, 2, 1, 2, 1, 0]`
- **Right output:** `[0, 1, 2, 3, 2, 1, 0]`
- **Effect on other functions:** Every function that uses the radii is wrong for `aaa`. `longest_palindrome_manacher` returns `aa` and should return `aaa`. `longest_palindrome_starts` returns `(2, [0, 1])` and should return `(3, [0])`. `count_palindromic_substrings` returns 5 and should return 6. `PalindromeChecker("aaa").is_palindrome(0, 3)` returns `False` and should return `True`. The stream returns 2 and should return 3.
- **Caught by:** `RadiiTests.test_radii_match_the_definition` is the clearest test. The hand-traced radii test passes, because none of its strings reaches this case. These tests also fail because of this bug:
  - `RadiiTests.test_manacher_on_a_long_input`
  - Both tests in `AllLongestTests` and both tests in `CountTests`
  - `CheckerTests.test_every_range_of_random_texts`
  - `StreamTests.test_every_prefix_of_random_texts`, `test_chunk_borders_do_not_matter` and `test_long_stream`
  - The `longest_palindrome_manacher` cases of `test_examples`, `test_all_short_strings`, `test_random_against_brute_force` and `test_nested_mirrors` in `BaseAndManacherTests`
- **Fix:**

```diff
-            if mirrored <= edge - i:
+            if mirrored < edge - i:
```

- **Why an LLM makes this mistake:** The shortcut "copy the mirror when it fits inside" is a common way to explain the algorithm. A palindrome that ends exactly at the edge does fit inside, so `<=` sounds right. The boundary case needs a separate argument about the next character, and the short explanation leaves it out.

**Bug 2:** The table version returns the rightmost longest piece on a tie (`longest_palindrome_dp`, line 50).

- **What is wrong:** Assumption 4 says that the leftmost longest piece wins. The candidate fills the rows from the bottom up, so `left` goes from high to low. The strict comparison keeps the first longest piece that the loop meets, and in this order that piece is the rightmost one.
- **Minimal input:** Call `longest_palindrome_dp("ab")`.
- **Wrong output:** `b`
- **Right output:** `a`
- **Caught by:** `BaseAndManacherTests.test_leftmost_piece_wins_a_tie` is the clearest test. `test_code_points_are_not_normalized` also fails only because of this bug. The `longest_palindrome_dp` cases of `test_examples`, `test_all_short_strings`, `test_random_against_brute_force` and `test_nested_mirrors` fail as well.
- **Fix:**

```diff
-                if length > best_length:
+                if length >= best_length:
```

The new comparison is safe. For one value of `left`, the lengths only increase, so an equal length can come only from a smaller `left`. Filling the table by increasing length with the strict comparison is another correct fix.

- **Why an LLM makes this mistake:** The bottom-up row order is a standard way to fill this table, and the strict comparison is a standard way to keep the leftmost piece. Each habit is correct alone. The strict comparison needs a scan from left to right, and the row order reverses the scan.

**Bug 3:** The stream runs the whole algorithm again on every chunk (`PalindromeStream.feed`, line 146).

- **What is wrong:** `feed` calls `palindrome_radii` on all characters received so far. The class docstring on lines 133 and 134 promises $O(n)$ total time for any split into chunks. With one character in each chunk, the calls process $1 + 2 + \dots + n$ characters, so the total time is $O(n^2)$. This bug does not change any returned value.
- **Minimal input:** Feed 400 copies of `a`, one character at a time, and count the character comparisons.
- **Wrong output:** The candidate makes 79,800 comparisons, which is $n(n-1)/2$. The count is the same before and after the fix for bug 1.
- **Right output:** The fixed stream makes 399 comparisons. The bound for a linear method is $3n+1 = 1201$, from follow-up 2 in `solution.md`.
- **Caught by:** This bug is silent: no existing test catches it. `test_long_stream` sends 20,001 characters in only three chunks, so the repeated work stays small. The tests that feed single characters use short strings and check only values.
- **Fix:** Keep the padded list, the radii and the current center between calls. `_center` is the smallest center whose palindrome reaches the end of the text. This change alone also makes the three failing stream tests pass, because the stream no longer calls the function that has bug 1.

```diff
         self._chars: list[str] = []
+        self._padded: list[object] = [None]
+        self._radii: list[int] = [0]
+        self._center = 0
         self._best_start = 0
         self._best_length = 0
 
     def feed(self, chunk: str) -> int:
         """Add a chunk and return the greatest palindrome length so far."""
-        if chunk:
-            self._chars.extend(chunk)
-            radii = palindrome_radii(self._chars)
-            self._best_length = max(radii)
-            self._best_start = (radii.index(self._best_length) - self._best_length) // 2
+        for ch in chunk:
+            self._chars.append(ch)
+            self._append(ch)
+            self._append(None)
+            length = len(self._padded) - 1 - self._center
+            if length > self._best_length:
+                self._best_length = length
+                self._best_start = (self._center - length) // 2
         return self._best_length
 
+    def _append(self, entry: object) -> None:
+        padded, radii, c = self._padded, self._radii, self._center
+        edge = len(padded) - 1
+        padded.append(entry)
+        radii.append(0)
+        while c <= edge:
+            before = 2 * c - edge - 1
+            if before >= 0 and padded[before] == entry:
+                break  # the palindrome at c now reaches the new entry
+            old = c
+            radii[old] = edge - old  # this radius is final
+            c += 1
+            while c <= edge and radii[2 * old - c] < edge - c:
+                radii[c] = radii[2 * old - c]
+                c += 1
+        self._center = c
+
```

- **Why an LLM makes this mistake:** Calling a finished and tested function again is the shortest code that returns correct values. One call is linear, so the model writes "linear" in the docstring and does not add up the cost of many calls.

This test method catches the silent bug. Add it to `StreamTests` in `test_solution.py`, which already defines `CountingItem`. Each chunk is a list with one counting item, because `feed` only iterates over its chunk.

```python
    def test_single_character_feeds_stay_linear(self):
        n = 400
        for text in ("a" * n, "ab" * (n // 2), "a" * (n // 2) + "b" * (n // 2)):
            stream = PalindromeStream()
            CountingItem.comparisons = 0
            for ch in text:
                stream.feed([CountingItem(ch)])
            with self.subTest(text=text[:6]):
                self.assertLessEqual(CountingItem.comparisons, 3 * n + 1)
```

The test counts comparisons, so it does not depend on the speed of the machine. The reference solution and the fixed candidate both make 399, 399 and 797 comparisons on the three texts.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9. Award 1 point for naming the broken rule and the place, 1 point for a failing input with the wrong and right results, and 1 point for a correct fix. For bug 3, a measured growth in time or in comparisons counts as the failing input. A clear description of the state to keep between calls earns the fix point when time runs out.

- **8 or 9 points:** This is a strong result. You found the silent bug, and you checked the complexity claim as well as the answers.
- **5 to 7 points:** This is a passing result. You probably fixed the two bugs that the tests show, and you missed all or part of the silent one.
- **0 to 4 points:** Practice more. Start from the first failing test, reduce it to the shortest input, and trace the loop by hand at the boundary.

Add 1 bonus point if you said which test was missing, namely many small chunks with a count of the work. Take away 1 point for each correct piece of code that you reported as a bug and could not support with a failing input.
