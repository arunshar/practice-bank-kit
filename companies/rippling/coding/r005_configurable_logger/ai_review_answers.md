# r005 AI review answers

This key covers `ai_candidate.py`. It has 3 planted bugs. Two of them make an existing test fail, and one is silent. The line numbers refer to the original file.

**Bug 1:** `Logger.log`, lines 167 and 168. The loop returns as soon as one handler refuses printing.

- **What is wrong:** A refusal should only stop the final print. Assumption 2 in `question.md` says that every later handler still runs. The early return skips them, so a second store never receives the message.
- **Minimal input:** `a, b = StoreHandler(), StoreHandler()` and then `Logger([a, b]).log("hi")`.
- **Wrong output:** `b.store.messages()` is `[]`.
- **Right output:** `b.store.messages()` is `["hi"]`. The call returns `None` in both cases.
- **Caught by:** `Chain.test_later_handlers_still_run_after_a_refusal`.
- **Fix:**

```diff
+        allowed = True
         for handler in self._handlers:
             message, should_print = handler.handle(message)
-            if not should_print:
-                return None
+            allowed = allowed and should_print
+        if not allowed:
+            return None
         self._sink(message)
         return message
```

- **Why an LLM makes this mistake:** Many middleware chains stop at the first refusal, and an early return looks like clean code. The return value is still correct, so the lost side effect is easy to miss.

**Bug 2:** `WordStore.append`, line 100. The loop visits every word of the message, including repeated words.

- **What is wrong:** A word that occurs twice in one message adds the same position twice to its list. `search` hides this because it skips equal neighbors. `search_with_repeats` does not, so it returns the message once per occurrence. The rule is once per distinct keyword. The index also stores more positions than it needs.
- **Minimal input:** Append `"a a"` to a `WordStore`, then call `list(store.search_with_repeats(["a"]))`.
- **Wrong output:** `["a a", "a a"]`.
- **Right output:** `["a a"]`.
- **Caught by:** `Randomized.test_word_search_against_brute_force`. The hand-written `test_with_repeats` misses it, because none of its messages repeats a word.
- **Fix:**

```diff
-        for word in self._normalize(message).split(" "):
+        for word in set(self._normalize(message).split(" ")):
```

- **Why an LLM makes this mistake:** It writes the index for the main `search` method, where the duplicate is harmless. It then adds the variant on top and does not check again what the index guarantees.

**Bug 3:** `SubstringStore.search`, line 138. The message is converted with `lower()`, but the keywords are converted with `casefold()`.

- **What is wrong:** Assumption 12 says that case-insensitive comparison uses `str.casefold`. The shared `_clean_keywords` helper follows this rule, and the scan does not. The two methods agree on ASCII text. They differ on letters such as the German "ß", which `casefold` turns into "ss" and `lower` leaves alone. A message can then fail to match its own text.
- **Minimal input:** Append `"Straße"` to `SubstringStore(case_sensitive=False)`, then call `search(["Straße"])`.
- **Wrong output:** `[]`.
- **Right output:** `["Straße"]`.
- **Caught by:** silent: no existing test catches it. The substring tests use only ASCII text, and the non-ASCII test covers only `WordStore`.
- **Fix:**

```diff
-            haystack = message if self._case_sensitive else message.lower()
+            haystack = self._normalize(message)
```

- **Missing test:** Add this method to the `SubstringSearch` class in `test_solution.py`.

```python
    def test_case_insensitive_substring_uses_casefold(self):
        store = fill(SubstringStore(case_sensitive=False),
                     ["Stra\u00dfe closed", "STRASSE open"])
        self.assertEqual(store.search(["stra\u00dfe"]),
                         ["Stra\u00dfe closed", "STRASSE open"])
```

- **Why an LLM makes this mistake:** `lower()` is the most common way to ignore case in example code. The model writes the line from habit and does not reuse the helper that is already in the base class.

**Scoring:** Give up to 3 points for each bug, for a total of 9. Give 1 point for naming the problem and its line, 1 point for a failing input with the wrong and the right output, and 1 point for a correct small fix.

- **8 or 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the assumptions.
- **5 to 7 points:** This is a passing result. The candidate proved and fixed the two bugs that the tests show, and may have noticed part of the third.
- **4 points or fewer:** This result needs more practice. Read the failing tests first, then check each assumption in `question.md` against the code.

Take away 1 point for each reported bug that is not real, unless the candidate withdraws it after testing. A strong candidate also names the two test gaps. The suite has no hand-written case for a repeated word in `search_with_repeats`, and it has no non-ASCII case for `SubstringStore`.
