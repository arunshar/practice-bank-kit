# a025 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 15 of the 27 existing tests. The 12 failures come from Bug 1 and Bug 2. Fixing Bug 1 alone leaves 2 failures, and fixing Bug 2 alone leaves 11.

**Bug 1:** `_build_trie`, line 56. A word that needs every cell of the board is skipped.

- **What is wrong:** A walk can visit each cell once, so a word may be as long as the number of cells. The contract says that a word that uses every cell is allowed. The comparison `>=` also rejects this equal case, and the word never enters the trie.
- **Minimal input:** Call `find_words(["AB"], ["AB"])`.
- **Wrong output:** `[]`
- **Right output:** `["AB"]`
- **Caught by:** Eleven tests catch it. The clearest ones are `EdgeTests.test_single_cell`, `ExampleTests.test_example_3_no_diagonal` and `ScaleTests.test_word_longer_than_the_recursion_limit`. `VariantTests.test_random_against_brute_force` catches it too.
- **Fix:** Skip only the words that are longer than the board.

```diff
-        if len(word) >= cell_count:
+        if len(word) > cell_count:
```

- **Why an LLM makes this mistake:** The cut is an extra optimization, so the model writes it from habit and does not test its boundary. The pattern `index >= length` is very common in bounds checks, and there it is correct. The comment above the line is true, which makes the wrong comparison look checked.

**Bug 2:** `_explore`, line 108. The search deletes a trie node as soon as its own word is found, even when longer words remain below it.

- **What is wrong:** A trie node may be deleted only when no unfound word remains below it. The test `node.get(END) in found` looks at one word and ignores the other children. The first walk still looks for longer words before it leaves the node. A later start cell can no longer enter the branch, so a longer word that exists only there is lost.
- **Minimal input:** Call `find_words(["AXAB"], ["A", "AB"])`. The first `A` spells only `A`, and the second `A` also spells `AB`.
- **Wrong output:** `["A"]`
- **Right output:** `["A", "AB"]`
- **Caught by:** `EdgeTests.test_longer_word_only_from_a_later_start` and `VariantTests.test_random_against_brute_force`. The random test also fails because of Bug 1, so it passes only after both fixes.
- **Fix:** Delete the node when it is empty or when the end mark is its only entry. The search records a word when it enters the node, so that word is already found at this point.

```diff
-            if not node or node.get(END) in found:
+            if not node or (len(node) == 1 and END in node):
```

- **Why an LLM makes this mistake:** Many published solutions remove the end mark when they record a word, and then delete the node if it is empty. This code keeps the end mark, so the usual test for an empty node no longer works. The model replaces it with "the word is found", which sounds the same but is a weaker condition. Tests with a single matching start cell do not show the difference.

**Bug 3:** `END`, line 13, used in `_build_trie` and `_explore`. The end mark `"$"` is also a legal cell character.

- **What is wrong:** The end mark and the letters are keys of the same dictionary. The contract says that a cell holds one character of any kind. When a cell or a word contains `$`, the code confuses the letter with the end mark. It then treats a stored word as a trie node, or a trie node as a stored word.
- **Minimal input:** Call `find_words(["A$B"], ["A$"])`. The third cell keeps Bug 1 out of this example.
- **Wrong output:** The call raises `TypeError`, because the code uses a trie node (a dictionary) as a key of `found`. A `$` on the board alone is enough to cause a crash: `find_words(["A$B"], ["A"])` raises `AttributeError`. The second crash happens on line 108, so the fix for Bug 2 hides it. The first crash remains after that fix.
- **Right output:** The first call returns `["A$"]`, and the second call returns `["A"]`.
- **Caught by:** silent: no existing test catches it. The tests use letters, digits and characters from other scripts, but they never use `$`.
- **Fix:** Use a key that can never equal a cell. The empty string works, because every cell holds exactly one character.

```diff
-END = "$"
+END = ""
```

A small node class with a separate `word` field also works, and `solution.py` does it that way.

- **Why an LLM makes this mistake:** The nested dictionary with a `"$"` or `"#"` end mark is a standard short trie in example code. The public version of this problem allows only lowercase letters, so the mark is safe there. The model copies the pattern and does not check it against the wider alphabet in this contract.

**Missing test:** This method goes in `EdgeTests`. It fails on the original candidate and on a candidate with only Bug 1 and Bug 2 fixed. It passes on `solution.py` and on the fully fixed candidate.

```python
    def test_every_character_is_an_ordinary_letter(self):
        for mark in "$#*.!":
            with self.subTest(mark=mark):
                board = ["A" + mark + "B"]
                words = ["A", "A" + mark, mark + "B"]
                self.assertEqual(find_words(board, words), words)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled most of the bugs, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
