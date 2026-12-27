# a013 AI review answers

Do not read this file before you try the card. The candidate has three planted bugs. Two of them fail existing tests, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `find_word_path`, lines 34 to 36, searches the reversed word and so breaks the tie-break rule.

- **What is wrong:** When the last letter is rarer than the first, the code traces the word backward and then flips the path. The path is valid, but it is the first one found from the far end. Assumption 7 asks for the smallest list of `(row, column)` pairs, and only the forward search finds that list first. `word_exists` is not affected, because it needs only a yes or no answer.
- **Minimal input:** `find_word_path(["AA", "AB"], "AAAB")` returns `[(1, 0), (0, 0), (0, 1), (1, 1)]`. The right answer is `[(0, 1), (0, 0), (1, 0), (1, 1)]`.
- **Caught by:** `RandomTests.test_against_brute_force` catches it. `EdgeTests.test_smallest_path_wins` does not, because none of its boards has a last letter that is rarer than the first.
- **Fix:**

```diff
-    # Fewer starting cells match when the search begins at the rarer end.
-    if counts[word[-1]] < counts[word[0]]:
-        path = _trace(board, word[::-1])
-        return path[::-1] if path is not None else None
     return _trace(board, word)
```

The reversal is still a good speedup for `word_exists`. A fuller fix moves it there, so that `word_exists` calls `_trace` itself.

- **Why an LLM makes this mistake:** Starting from the rarer end is a well-known trick for the yes or no version of this problem. The model puts it in the shared function and checks that the path is still valid. It does not check that the path is still the smallest.

**Bug 2:** `_search_trie`, line 88, uses a mutable default argument, so found words leak from one call to the next.

- **What is wrong:** Python creates the default `set()` once, when it defines the function. `find_words` never passes its own set, so every call adds to the same one. A word that any earlier board could spell is then reported for later boards.
- **Minimal input:** Call `find_words(["AB"], ["AB"])` and then `find_words(["CD"], ["AB"])` in the same process. The second call returns `["AB"]`, and the right answer is `[]`. A single call in a fresh process gives the right answer.
- **Caught by:** `ExhaustiveTests.test_every_small_two_letter_board` fails only because of this bug. `RandomTests.test_against_brute_force` also catches it once Bug 1 is fixed.
- **Fix:**

```diff
-def _search_trie(board: Board, trie: Trie, found: Set[str] = set()) -> Set[str]:
+def _search_trie(board: Board, trie: Trie) -> Set[str]:
     """Walk the board and the trie together and return the words reached."""
+    found: Set[str] = set()
     for start in _all_cells(board):
```

- **Why an LLM makes this mistake:** Many recursive solutions pass a result collection through the calls, and a default value makes the first call look tidy. Each worked example is checked alone, so the shared state does not show.

**Bug 3:** `_END = "$"`, line 16, is a trie end marker that can also be a letter on the board.

- **What is wrong:** The trie stores child nodes and the end marker in the same dictionary. Assumption 1 allows any character in a cell, so `"$"` can be a real letter. Then `node.pop(_END, None)` on line 100 can remove a child node and treat it as a finished word. A word can also overwrite the child node of a longer word.
- **Minimal input:** `find_words(["A$"], ["A$"])` raises `TypeError`, and the right answer is `["A$"]`. The call `find_words(["A$"], ["A$", "A"])` gives no error, but it returns `["A"]` when the right answer is `["A$", "A"]`.
- **Caught by:** This bug is silent: no existing test catches it. The tests use letters, digits, a hyphen, a space and some non-ASCII characters, but they never use `"$"`.
- **Fix:** Use a key that no cell can hold. Every cell is a string of exactly one character, so the empty string is safe.

```diff
-_END = "$"
+_END = ""
```

A small node class with separate `children` and `word` fields also fixes it.

- **Why an LLM makes this mistake:** The `"$"` marker appears in many published trie solutions, where the input is limited to English letters. The model copies the idiom and does not compare it with the wider alphabet in this statement.

This test catches Bug 3. Add the method to `ManyWordTests` in `test_solution.py`:

```python
    def test_any_character_can_be_a_letter(self):
        for mark in "$#*.\0":
            board = ["A" + mark]
            for words in (["A" + mark], ["A" + mark, "A"], ["A", "A" + mark], [mark]):
                with self.subTest(mark=mark, words=words):
                    self.assertEqual(find_words(board, words), words)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for proof, which is a failing input with the wrong and the right output. Bug 2 needs two calls in one process.
- Give 1 point for a correct small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs Bug 3. A score of 5 to 7 is a pass if Bugs 1 and 2 are both fixed. A score below 5 means that you should practice this card again. Take off 1 point for each false alarm that you insist on after checking it. A candidate who only makes the failing tests pass can earn at most 6 points, because the tests do not show Bug 3.
