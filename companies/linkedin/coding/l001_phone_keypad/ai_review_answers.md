# l001 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 56 of the 59 tests. The three failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `KeypadDirectory.lookup`, line 132, returns the list that is stored inside the index.

- **What is wrong:** The caller receives the index's own list. If the caller appends to it, sorts it or clears it, every later lookup of that number changes. `SharedKeypadDirectory` uses the same method, so one thread can damage a snapshot that other threads are reading.
- **Minimal input:** Build `d = KeypadDirectory(["cat"])`, run `d.lookup("228").append("junk")`, then call `d.lookup("228")`.
- **Wrong output:** `["cat", "junk"]`
- **Right output:** `["cat"]`
- **Caught by:** `DirectoryLookup.test_many_queries_and_no_shared_result`
- **Fix:**

```diff
-        return self._index.get(_validate_number(phone_number), [])
+        return list(self._index.get(_validate_number(phone_number), ()))
```

- **Why an LLM makes this mistake:** `dict.get(key, [])` is a very common one-line lookup, and its return value is correct on the first call. The damage needs a second call after a change by the caller, and nothing in the method itself shows that.

**Bug 2:** `TypeaheadDirectory.suggest`, line 173, treats a limit of 0 as no limit.

- **What is wrong:** The test `if limit` is false for both `None` and `0`. The validation above it correctly accepts 0, but the last line then returns every match.
- **Minimal input:** `TypeaheadDirectory(["cat"]).suggest("2", 0)`
- **Wrong output:** `["cat"]`
- **Right output:** `[]`
- **Caught by:** `Typeahead.test_limit` and `Typeahead.test_against_brute_force`
- **Fix:** A slice with `None` as its end already returns a full copy, so the condition is not needed.

```diff
-        return node.words[:limit] if limit else list(node.words)
+        return node.words[:limit]
```

- **Why an LLM makes this mistake:** `if limit` is a common short form for "a limit was given". It works for every positive limit, so the usual examples do not show the problem.

**Bug 3:** `_unique_words`, lines 61 to 63, reads its input twice.

- **What is wrong:** The parameter is typed `Iterable[str]`, so a generator or an open iterator is a legal argument. The validation loop uses up such an input, and `dict.fromkeys(words)` then sees nothing. The word list becomes empty and no error is raised. This affects `KeypadDirectory`, `TypeaheadDirectory` and `SharedKeypadDirectory`, including `add_words` and `replace_words`. A call to `replace_words` with a generator deletes every word and still reports a new version.
- **Minimal input:** `KeypadDirectory(iter(["cat"])).lookup("228")`
- **Wrong output:** `[]`
- **Right output:** `["cat"]`. The function `words_for_number("228", iter(["cat"]))` reads its input once and already returns this, so comparing the two forms exposes the bug.
- **Caught by:** silent: no existing test catches it. Every test passes a list or a tuple.
- **Fix:** Validate and collect in one pass.

```diff
-    for word in words:
-        _validate_word(word)
-    return list(dict.fromkeys(words))
+    return list(dict.fromkeys(_validate_word(word) for word in words))
```

- **Why an LLM makes this mistake:** "Validate first, then process" is a clean pattern, and it is correct for lists. The type hint promises more than the body supports, and examples almost always use lists.

This test catches Bug 3. Add it to a `unittest.TestCase` class in `test_solution.py`.

```python
def test_one_shot_iterables(self):
    words = ["cat", "bat", "cat", "act"]
    expected = ["cat", "bat", "act"]
    self.assertEqual(KeypadDirectory(iter(words)).lookup("228"), expected)
    self.assertEqual(TypeaheadDirectory(iter(words)).suggest("228"), expected)
    shared = SharedKeypadDirectory(iter(words))
    self.assertEqual(shared.lookup("228"), expected)
    shared.replace_words(iter(["bat"]))
    shared.add_words(iter(["cat"]))
    self.assertEqual(shared.lookup("228"), ["bat", "cat"])
```

## Code that looks suspicious but is correct

- `letter_combinations` uses `itertools.product`. The last letter changes fastest, which is the required order, and there is no recursion limit to hit.
- The early return for an empty number is needed, because `itertools.product()` with no groups yields one empty tuple.
- `SharedKeypadDirectory.lookup_many` reads the snapshot once, so all of its answers come from one version.
- `add_words` validates its input before it takes the lock, but it reads the old words inside the lock. No update is lost.

**Scoring:**

Give up to 3 points for each bug, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You probably fixed what the tests showed and missed part of Bug 3. |
| 3 to 5 | You need more practice. Check each parameter's type hint and edge values against the body. |
| 0 to 2 | Read `question.md` again, then repeat the card on another day. |

Take away 1 point for each correct piece of code that you reported as a bug. Stopping when the test suite turns green is the main trap here, because Bug 3 remains after that.
