# h008 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `tag_review_many_tokens`, line 186, in the breadth-first loop that builds the fail links.

- **What is wrong:** The loop sets the fail links but never passes outputs along them. A state on the path of a long token has no output of its own. A shorter token may still match there, and the state must take that token from its fail state. Without this step, the function misses a short token whenever the scan is partway through a longer one.
- **Minimal input:** `tag_review_many_tokens("ab", {"xab": "long", "a": "short"})`
- **Wrong output:** `ab`
- **Right output:** `[short]{a}b`
- **Caught by:** `RandomTests.test_against_brute_force`. No hand-written test catches it, so the input above is worth adding as a named test.
- **Fix:** Breadth-first order finishes the fail state first, because it is always shallower.

```diff
     while queue:
         state = queue.popleft()
+        if output[state] is None:
+            output[state] = output[fail[state]]
         for ch, child in children[state].items():
```

- **Why an LLM makes this mistake:** The fail links are the famous part of Aho-Corasick, and the code looks complete once they exist. Most simple examples also pass without the output step.

**Bug 2:** `tag_review_whole_words`, lines 153 and 154, together with `_longest_match`.

- **What is wrong:** The code picks the longest token first and checks its end afterwards. When that end cuts a word, the code gives up on this start. Assumption 5 says that a shorter token at the same start may still win.
- **Minimal input:** `tag_review_whole_words("spa days", {"spa": "x", "spa day": "y"})`
- **Wrong output:** `spa days`
- **Right output:** `[x]{spa} days`
- **Caught by:** `WholeWordTests.test_shorter_token_when_longer_one_cuts_a_word` and `RandomTests.test_against_brute_force`.
- **Fix:** Check the boundary inside the trie walk, before a token end is recorded.

```diff
-def _longest_match(text: str, start: int, root: _TrieNode) -> Optional[_Span]:
+def _longest_match(
+    text: str, start: int, root: _TrieNode, whole_words: bool = False
+) -> Optional[_Span]:
...
-        if node.label is not None:
+        if node.label is not None and not (
+            whole_words and _splits_word(text, index + 1)
+        ):
             best = _Span(start, index + 1, node.label)
...
-            span = _longest_match(text, index, root)
-        if span is None or _splits_word(text, span.end):
+            span = _longest_match(text, index, root, whole_words=True)
+        if span is None:
             index += 1
```

- **Why an LLM makes this mistake:** It reuses the finished base helper and adds the new rule as a filter on the result. That is a natural way to extend code, but the filter runs after the other choices are lost.

**Bug 3:** `_splits_word`, line 111, with the constant `_WORD_CHARS` on line 20.

- **What is wrong:** The set of word characters holds only ASCII letters, digits and the underscore. Assumption 5 says letters and digits, and assumption 8 makes clear that the review may hold any Unicode letter. An accented letter therefore counts as a word edge, and the function cuts the word there.
- **Minimal input:** `tag_review_whole_words("café", {"caf": "x"})`
- **Wrong output:** `[x]{caf}é`
- **Right output:** `café`
- **Caught by:** silent: no existing test catches it. The random test uses ASCII text only, and the Unicode tests have spaces around their words.
- **Fix:** Use the string method that knows Unicode. The `string` import is then unused, so remove it too.

```diff
-_WORD_CHARS = frozenset(string.ascii_letters + string.digits + "_")
+def _is_word_char(ch: str) -> bool:
+    return ch.isalnum() or ch == "_"
...
-    return text[cut - 1] in _WORD_CHARS and text[cut] in _WORD_CHARS
+    return _is_word_char(text[cut - 1]) and _is_word_char(text[cut])
```

- **Test that catches it:** Add this method to `WholeWordTests` in `test_solution.py`.

```python
    def test_accented_letters_are_word_characters(self):
        self.check_words("café", {"caf": "x"}, "café")
        self.check_words("école", {"cole": "x"}, "école")
        self.check_words("un café", {"café": "x"}, "un [x]{café}")
```

- **Why an LLM makes this mistake:** The phrase "letters, digits and the underscore" sounds like the ASCII set `[A-Za-z0-9_]`, which appears in a great deal of code. The rest of the file handles Unicode with care, so the gap is easy to miss.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the broken rule.
- Give 1 point for a failing input with the correct expected output.
- Give 1 point for a small fix that keeps the other tests green.

A score of 8 or 9 is a strong pass. A score of 6 or 7 is a pass, and it usually means that the silent bug was missed. A score of 5 or less means that the candidate relied on the test output and should practice reading the code against the Assumptions section.

Take away 1 point for each false alarm that the candidate insists on after checking it. Two correct choices often draw false alarms. Folding one character at a time is deliberate, because folding a whole string can change its length. Building the automaton from reversed tokens is also deliberate, because the scan needs the longest token that starts at each position.
