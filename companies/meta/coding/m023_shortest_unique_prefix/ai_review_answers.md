# m023 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `shortest_unique_prefixes_or_none`, line 79, returns the whole word when no prefix identifies it.

- **What is wrong:** The answer is one letter longer than the longest shared prefix. When a word repeats or starts another word, the shared length equals the length of the word, so no such letter exists. A Python slice past the end does not fail. It returns the whole word. The `or None` part only helps the empty word. The base function trusts this result, so it also stops raising `ValueError` when the promise is broken.
- **Minimal input:** `shortest_unique_prefixes_or_none(["dog", "dogma"])`
- **Wrong output:** `["dog", "dogm"]`
- **Right output:** `[None, "dogm"]`
- **Second input:** `shortest_unique_prefixes(["dog", "dogma"])` returns `["dog", "dogm"]`, and it should raise `ValueError`.
- **Caught by:** `NoPromiseTests.test_contained_word`, `NoPromiseTests.test_duplicates_block_each_other` and `BaseProblemTests.test_broken_promise_raises`. Six more tests also fail because of this bug.
- **Fix:**

```diff
-    return [word[:length + 1] or None for word, length in zip(words, shared)]
+    return [
+        word[:length + 1] if length < len(word) else None
+        for word, length in zip(words, shared)
+    ]
```

- **Why an LLM makes this mistake:** The slice is the standard last step of the sorting method, and it is right while the promise holds. The model then adapts the base code to the variant. The `or None` part makes the line look as if the missing case is covered.

**Bug 2:** `WordRegistry.remove`, lines 114 to 121, changes counts before it knows that the word is registered.

- **What is wrong:** The loop lowers each count on the way down and raises only when a letter is missing. A failed removal therefore leaves the earlier counts too low. If a count reaches 0 first, the method deletes the branch and returns without any error. A different word then disappears.
- **Minimal input:** Add `"dogma"` to an empty registry, call `remove("dog")`, and then call `shortest_unique_prefix("dogma")`.
- **Wrong output:** `remove("dog")` returns with no error, and the query raises `ValueError` because `dogma` is gone.
- **Right output:** `remove("dog")` raises `ValueError`, and the query returns `"d"`.
- **Second input:** Add `"dogma"` and `"dogs"`, and call `remove("dog")`. The call raises `ValueError` as it should, but the query for `"dogma"` then returns `"d"`. The right answer is `"dogm"`.
- **Caught by:** `WordRegistryTests.test_removing_the_shorter_word_keeps_the_longer_one` and `WordRegistryTests.test_unregistered_words_raise_and_change_nothing`.
- **Fix:** Check the whole word first with the helper that the query already uses.

```diff
-        _check_word(word)
+        self._require(word)
         node = self._root
         for char in word + END:
-            child = node.children.get(char)
-            if child is None:
-                raise ValueError(f"{word!r} is not registered")
+            child = node.children[char]
             child.count -= 1
```

- **Why an LLM makes this mistake:** Joining the check and the update in one loop looks shorter and faster. The usual examples remove only words that are present, and the loop is right for them. The docstring repeats the rule "change nothing" from the statement, but the code does not follow it.

**Bug 3:** `END`, line 11, is an ordinary character that a word may contain. Lines 103, 114 and 142 use it to mark the end of a word.

- **What is wrong:** The statement assumes no alphabet, so `$` is a legal letter. The registry stores the word `a` as the path `a`, `$`. The word `a$` spells the same path before its own end marker. The registry then believes that `a` is registered. The end marker of one word can also raise the count of a real prefix of another word.
- **Minimal input:** Add `"a$"` to an empty registry, and call `shortest_unique_prefix("a")`.
- **Wrong output:** `"a"`
- **Right output:** The call raises `ValueError`, because `a` was never added.
- **Second input:** Add `"a"` and `"a$b"`, and query `"a$b"`. The code returns `"a$b"`, and the right answer is `"a$"`.
- **Caught by:** silent: no existing test catches it. The registry tests use only lowercase letters. The tests with other alphabets call only the list functions, which do not use the marker.
- **Fix:** Use a marker that no single character can equal, and walk the letters and the marker as separate keys. Every key from a word has exactly one character, so the key `"end"` cannot collide.

```diff
-END = "$"
+END = "end"
```

Make this change in `add`, `remove` and `_require`:

```diff
-        for char in word + END:
+        for char in (*word, END):
```

A separate counter on each node for the words that end there is an equally good fix. The reference solution does that.

- **Why an LLM makes this mistake:** An end marker such as `$` or `#` is common in textbook tries, where the words hold only lowercase letters. The model copies the idiom and does not check it against the rule about characters in this statement.
- **Missing test:** Add this method to `WordRegistryTests`.

```python
    def test_punctuation_is_an_ordinary_character(self):
        for mark in "$#*\0":
            with self.subTest(mark=mark):
                registry = WordRegistry()
                registry.add("a" + mark)
                with self.assertRaises(ValueError):
                    registry.shortest_unique_prefix("a")
                with self.assertRaises(ValueError):
                    registry.remove("a")
                registry.add("a")
                registry.add("a" + mark + "b")
                registry.remove("a" + mark)
                self.assertEqual(registry.shortest_unique_prefix("a" + mark + "b"), "a" + mark)
```

A stronger random test would draw registry words from an alphabet such as `"a$"` and compare with `brute_force`.

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- One point is for naming the wrong line and the rule that it breaks.
- One point is for a small failing input with the wrong and the right output.
- One point is for a correct fix that keeps the other tests green.

| Points | Reading |
| --- | --- |
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled both bugs that the tests catch, and you may have seen the third. |
| 3 to 5 | This is a borderline result. You relied on the failing tests or left a proof or a fix incomplete. |
| 0 to 2 | Repeat the card after you review `solution.md`. |

Take away one point for each reported bug that is not real, and for each fix that breaks a passing test. Add one point, up to the total of 9, if you wrote the missing test for the silent bug.
