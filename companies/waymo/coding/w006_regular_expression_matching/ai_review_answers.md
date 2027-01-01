# w006 AI review answers

This file is the answer key, so finish [ai_review.md](ai_review.md) first. The candidate has 3 planted bugs. The tests catch all three. Two of them give wrong answers, and the third gives right answers at the wrong cost, so only a timed test shows it. The candidate passes 27 of the 31 tests under `practicebank test w006 --target candidate`. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The parse cache ignores the set of marks (`_parse`, lines 79, 80 and 90, with the dictionary on line 11).

- **What is wrong:** `_PARSED` is shared by all the regex functions, and its key is the pattern alone. The parse also depends on `marks`. In the base problem `a+` means two literal characters, and in the extended variant it means one or more copies of `a`. The first caller decides the meaning for every later caller. A cached pattern also skips validation, so `is_full_match_extended("a", "a+?")` returns False without a `ValueError` if `is_full_match` has parsed `a+?` before.
- **Minimal input:** In a fresh process, call `is_full_match_extended("aa", "a+")` and then `is_full_match("aa", "a+")`. The second call returns True, and the right answer is False. In the other order, `is_full_match("b+", "b+")` followed by `is_full_match_extended("bb", "b+")` gives False for the second call, and the right answer is True.
- **Caught by:** `TestFullMatch.test_plus_question_and_other_symbols_are_literal` fails under `practicebank test w006 --target candidate`, because that command runs the classes in alphabetical order, so `TestExtended` runs earlier and fills the cache. The same test passes when you run `TestFullMatch` alone. The Test Explorer uses pytest, which runs the classes in file order. In that order `TestFullMatch` passes, and three tests of `TestExtended` fail: `test_examples_and_edges`, `test_random_against_two_references` and `test_text_symbols_case_and_newline`. A test that passes alone and fails in the full run is a strong sign of shared state.
- **Fix:** Put both inputs in the key.

```diff
-_PARSED: dict[str, list[Element]] = {}
+_PARSED: dict[tuple[str, str], list[Element]] = {}
...
-    if pattern in _PARSED:
-        return _PARSED[pattern]
+    key = (pattern, marks)
+    if key in _PARSED:
+        return _PARSED[key]
...
-    _PARSED[pattern] = elements
+    _PARSED[key] = elements
```

Removing the cache is also a good fix. Parsing is linear and cheap, and this cache never drops an entry, so its memory grows with every new pattern.

- **Missing test:** The existing tests catch this bug only because one class happens to fill the cache before another class runs. A direct test uses the same pattern under both rule sets and does not depend on the order. Add this method to `TestFullMatch`.

```python
    def test_same_pattern_under_both_rule_sets(self):
        self.assertIs(is_full_match("cc", "c+"), False)
        self.assertIs(is_full_match_extended("cc", "c+"), True)
        self.assertIs(is_full_match("cc", "c+"), False)
```

- **Why an LLM makes this mistake:** It adds a cache as a familiar improvement while it thinks about one function. It then reuses the helper for a variant with an extra parameter, and it does not revisit the key.

**Bug 2:** The file-name matcher tests for a literal before it tests for a star (`is_glob_match`, lines 59 to 65).

- **What is wrong:** The first branch accepts `pattern[j] == text[i]`. When the text itself contains `*`, a star in the pattern is used up as a literal character. The code never records it as a wildcard, so it cannot cover more characters later.
- **Minimal input:** `is_glob_match("*a", "*")` returns False, and the right answer is True.
- **Caught by:** `TestGlob.test_examples_and_edges` fails on (`*a`, `*`) and (`*xb`, `*b`). `TestGlob.test_random_against_reference` also fails, because its random texts contain `*`.
- **Fix:** Test for the star first.

```diff
-        if j < len(pattern) and pattern[j] in ("?", text[i]):
-            i += 1
-            j += 1
-        elif j < len(pattern) and pattern[j] == "*":
+        if j < len(pattern) and pattern[j] == "*":
             star = j
             resume = i
             j += 1
+        elif j < len(pattern) and pattern[j] in ("?", text[i]):
+            i += 1
+            j += 1
```

- **Why an LLM makes this mistake:** This branch order is common in published versions of the greedy method. It is safe there when the text holds only letters. The model copies the order and does not check that assumption, which `question.md` rejects.

**Bug 3:** The search restarts the table at every position of the text (`contains_match`, lines 39 to 46).

- **What is wrong:** The answers are correct, but the cost is wrong. For each start, the inner loop may read the rest of the text. The worst case is O(n² · m) time, while the module docstring claims O(n · m). The `break` on a dead row helps only when attempts die early. A starred element at the front keeps the row alive to the end of the text.
- **Minimal input:** `contains_match("a" * 400, "a*" * 200 + "b")` returns the right value, False, but it took about 2.3 seconds on the machine that checked this card. The reference solution took about 0.01 seconds. The statement asks for well under a second at this size. The shorter pattern `a*b` on 3,000 copies of `a` took about 2.7 seconds, and the reference solution took about 0.002 seconds.
- **Caught by:** `TestContains.test_starred_front_on_a_long_text_finishes_quickly` fails on its time limit of 1 second, and its check of the answer passes. No other test shows this bug. `test_overlapping_starts_and_long_input` uses 20,000 characters, but its pattern `ab` has no star, so each attempt dies after at most two characters.
- **Fix:** Keep one row, and allow a new piece to start before every character.

```diff
-    first = _initial_row(elements)
-    if first[-1]:
+    row = _initial_row(elements)
+    if row[-1]:
         return True
-    for start in range(len(text)):
-        row = first
-        for i in range(start, len(text)):
-            row = _advance(row, elements, text[i])
-            if row[-1]:
-                return True
-            if not any(row):
-                break
+    for char in text:
+        row = _advance(row, elements, char, may_start=True)
+        if row[-1]:
+            return True
     return False
...
-def _advance(row: list[bool], elements: list[Element], char: str) -> list[bool]:
+def _advance(row: list[bool], elements: list[Element], char: str,
+             may_start: bool = False) -> list[bool]:
...
-    new_row = [False]
+    new_row = [may_start]
```

- **Why an LLM makes this mistake:** "Try every start" is the most direct way to turn a full matcher into a search. The early `break` looks like enough of an optimization, and the model carries the cost claim over from the base function without a new analysis.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the right lines.
- Give 1 point for proof: a concrete input, the wrong output and the right output. For Bug 1, the proof must include the order of the calls. For Bug 3, a measured time or a clear cost argument counts.
- Give 1 point for a correct fix that keeps all the other tests green.

| Score | Reading |
|---|---|
| 8 to 9 | This is a strong review. You explained the slow test with a cost argument, and you proved all three bugs. |
| 5 to 7 | This is a fair review. You probably fixed the wrong answers and missed the cost problem or one of the proofs. |
| 0 to 4 | Repeat the card. Read the code against the assumptions in `question.md` before you run anything. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
