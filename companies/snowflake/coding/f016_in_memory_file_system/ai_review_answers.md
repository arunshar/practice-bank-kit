# f016 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 20 of the 24 tests. The four failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `ExtendedFileSystem.mv`, line 148, compares paths as text when it looks for a destination below the source.

- **What is wrong:** `destination.startswith(source)` is true for `/ab` and `/a`, although `/ab` is a sibling of `/a`. The method then refuses a legal move. It can also report the wrong error, because this check runs before the checks on the destination.
- **Minimal input:** `fs.mkdir("/a")`, then `fs.mv("/a", "/ab")`
- **Wrong output:** `ValueError`, and `ls("/")` stays `["a"]`.
- **Right output:** `None`, and `ls("/")` becomes `["ab"]`.
- **Caught by:** `ExtendedTests.test_move_to_a_name_that_shares_a_text_prefix`, `ExtendedTests.test_move_errors_change_nothing` and `RandomizedTests.test_against_flat_model`. In the second test, the failing case moves `/a` to `/ab/x` while `/ab` is a file. The right error there is `NotADirectoryError`.
- **Fix:**

```diff
-        if destination != source and destination.startswith(source):
+        depth = len(source_names)
+        if len(target_names) > depth and target_names[:depth] == source_names:
```

- **Why an LLM makes this mistake:** `startswith` reads like the sentence "the destination starts with the source", and it works on the usual examples such as `/a` and `/a/b`. The model does not think about two names where one is the beginning of the other.

**Bug 2:** `FileSystem.addContentToFile`, lines 78 to 80, checks the type of the content after it has created the parent directories.

- **What is wrong:** `_make_dirs` changes the tree, and the `TypeError` comes after it. The failed call leaves new directories behind, but a failed call must change nothing. The late check also gives the wrong error when a path goes through a file and the content is not a string.
- **Minimal input:** `fs.addContentToFile("/a/f", None)` on a new object, then `fs.ls("/")`
- **Wrong output:** `TypeError`, and then `["a"]`.
- **Right output:** `TypeError`, and then `[]`.
- **Second input:** After `fs.addContentToFile("/f", "x")`, the call `fs.addContentToFile("/f/g", None)` raises `NotADirectoryError`. The right error is `TypeError`, because the type of the content is checked before the walk.
- **Caught by:** `BaseEdgeTests.test_content_must_be_text_and_failure_changes_nothing`. No other test catches it.
- **Fix:**

```diff
         names = _parse(filePath)
-        parent = self._make_dirs(names[:-1], filePath)
         if not isinstance(content, str):
             raise TypeError(f"content must be a string, not {type(content).__name__}")
+        parent = self._make_dirs(names[:-1], filePath)
```

- **Why an LLM makes this mistake:** The model writes the steps in the order of the story, so it finds the parent first and looks at the content when it needs it. The right exception is raised, so the code looks complete. The change that was left behind is visible only in a later call.

**Bug 3:** `FileSystem.addContentToFile`, line 88, copies the whole file on every append.

- **What is wrong:** Python strings cannot change, so `node.text += content` builds a new string from the old text and the new piece. One append to a file of $C$ characters costs $O(C)$, and $m$ small appends of equal size cost $O(m^2)$ in total. `question.md` says that one file may receive many small appends. The returned text is always right, so only the cost is wrong.
- **Minimal input:** Append `"x"` and then `"y"` to one file. The second append copies the `"x"` again. The cost is easy to see when 100 characters are appended to one file many times.
- **Wrong output:** The time grows about four times when the number of appends doubles. One run with Python 3.14 took 0.07 s for 10,000 appends, 0.28 s for 20,000 and 1.15 s for 40,000.
- **Right output:** The time grows about two times when the number of appends doubles. The fixed code took 0.003 s, 0.006 s and 0.012 s in the same run.
- **Caught by:** silent: no existing test catches it. `BaseEdgeTests.test_deep_path_and_many_appends` makes 20,000 appends, but the file ends with only 40,000 characters, so the copies are fast.
- **Fix:** Keep the pieces in a list, and join them on a read.

```diff
-    __slots__ = ("text",)
+    __slots__ = ("pieces",)

     def __init__(self) -> None:
-        self.text: str = ""
+        self.pieces: list[str] = []
```

```diff
-        node.text += content
+        if content:
+            node.pieces.append(content)
```

```diff
-        return node.text
+        return "".join(node.pieces)
```

- **Why an LLM makes this mistake:** `+=` is the shortest way to say "append", and it hides the copy. Many people also remember that CPython can grow a string in place. That shortcut works for a local variable, and it does not apply to an attribute such as `node.text`.
- **Missing test:** Add this method to `BaseEdgeTests`, and add `import tracemalloc` at the top of the file. It measures memory, so it does not depend on the speed of the machine. An append of one character must not allocate a second copy of a large file.

```python
def test_append_does_not_copy_the_old_text(self):
    fs = FileSystem()
    fs.addContentToFile("/log", "x" * 5_000_000)
    tracemalloc.start()
    try:
        fs.addContentToFile("/log", "y")
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    self.assertLess(peak, 1_000_000)
    self.assertEqual(len(fs.readContentFromFile("/log")), 5_000_001)
```

## Code that looks suspicious but is correct

- `mkdir` and `addContentToFile` can raise an error after `_make_dirs` has run, because the last name may belong to the wrong kind of entry. This is safe. If the last name exists, then all its parents existed too, and `_make_dirs` added nothing.
- `mv` adds the new entry before it removes the old one. All checks have passed by then, and the two paths differ, so the entry is never lost.
- `ls` sorts on every call. This is a fair choice when creation is common, and follow-up 3 discusses the other choices.
- `_parse` accepts `.` and `..` as ordinary names. The assumptions in `question.md` ask for this.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 3, a measurement or a clear cost argument with an input counts.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
