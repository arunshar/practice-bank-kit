# e001 AI review card, answers

The candidate has three planted bugs. The existing tests catch two of them. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `InMemoryUnixFileSystem._make_directories`, lines 188 to 193. The recursive `mkdir` adds each missing directory while it is still walking the path. The code therefore never sees that `..` follows a missing directory, because that directory now exists. A call that fails later also leaves new directories behind, which breaks the rule that a failed call changes nothing.

**Input:** Each row uses a new file system. The second one first receives `touch("/f")`.

| Call | Wrong result | Right result |
|---|---|---|
| `mkdir("/new/../x")` | It returns `None`, and `ls("/")` is `["new", "x"]`. | It raises `FileNotFoundError`, and `ls("/")` is `[]`. |
| `mkdir("/new/../f/x")` | It raises `NotADirectoryError`, and `ls("/")` is `["f", "new"]`. | It raises `FileNotFoundError`, and `ls("/")` is `["f"]`. |

**Caught by:** `MkdirTests.test_recursive_errors_change_nothing`, `Part3Tests.test_failed_recursive_mkdir_from_a_nested_directory` and `RandomizedTests.test_against_flat_model`.

**Fix:** Walk the part that exists, check the rest, and only then change the tree.

```diff
-        for part in parts:
+        missing: list[str] = []
+        for index, part in enumerate(parts):
             child = self._child(node, part, path)
             if child is None:
-                child = _Directory(part, node)
-                node.children[part] = child
+                missing = parts[index:]
+                break
             node = child
         if isinstance(node, _File):
             raise FileExistsError(f"a file already exists: {path!r}")
+        if ".." in missing:
+            raise FileNotFoundError(f"'..' follows a missing directory: {path!r}")
+        for part in missing:
+            if part != ".":
+                child = _Directory(part, node)
+                node.children[part] = child
+                node = child
```

**Why an LLM makes it:** The loop that creates directories as it walks is the common way to write `mkdir -p`, and it is correct for paths without `..`. The rule about failed calls sits in a different part of the statement, so the model does not connect it to this loop.

**Bug 2:** `InMemoryUnixFileSystem.rmdir`, line 90. The guard for the current directory compares the text of the argument with `pwd()`. One directory has many spellings, such as `.`, `../a` and `/a/`. Only the exact absolute spelling is refused, so the current directory can be removed through any other one.

**Input:** A new file system receives `mkdir("/a")` and `cd("/a")`.

| Call | Wrong result | Right result |
|---|---|---|
| `rmdir(".")` | It returns `True`. Then `ls("/")` is `[]`, but `pwd()` is still `"/a"`. | It returns `False`, and `ls("/")` is `["a"]`. |

The call `rmdir("/a")` correctly returns `False` in the same state, so a quick manual check can miss the bug.

**Caught by:** `Part3Tests.test_current_directory_cannot_be_removed`, `Part3Tests.test_question_example_3` and `RandomizedTests.test_against_flat_model`.

**Fix:** Compare the nodes, because the path is already resolved at this point.

```diff
-        if node is self._root or path == self.pwd():
+        if node is self._root or node is self._cwd:
```

**Why an LLM makes it:** The rule says "the current directory", and `pwd()` is the public method that returns it. The comparison reads well and works for absolute paths, which are the only paths in Parts 1 and 2. The model adds the Part 3 rule without checking it against relative paths.

**Bug 3:** `InMemoryUnixFileSystem._put_file`, line 182. The helper uses `None` to mean that no text was given, but the check is `if content:`. An empty string is also false in Python. So `write_file` with an empty text leaves the old text of an existing file in place, and it reports no error.

**Input:** A new file system receives `write_file("/f", "one")` and then `write_file("/f", "")`.

| Call | Wrong result | Right result |
|---|---|---|
| `read_file("/f")` | `"one"` | `""` |

The shell shows the same problem with `write /f one`, `write /f ''` and `cat /f`.

**Caught by:** silent: no existing test catches it. The tests replace one nonempty text with another, and they read an empty file only when it is new.

**Fix:** Test for `None` directly.

```diff
-        if content:
+        if content is not None:
```

**Missing test:** Add this method to `ContentTests`.

```python
    def test_write_empty_text_clears_the_file(self):
        fs = InMemoryUnixFileSystem()
        fs.write_file("/f", "one")
        fs.write_file("/f", "")
        self.assertEqual(fs.read_file("/f"), "")
```

**Why an LLM makes it:** `if value:` is a very common short check for an optional argument. It is safe for optional objects, but it is wrong when an empty value has a meaning of its own. Sharing one helper between `touch` and `write_file` is a good idea, and that makes the mistake easy to overlook.

**Scoring:** Give one point for each bug that is found, proved with a failing input and fixed. The maximum is 3.

- **3 points:** This is a strong result. The candidate found the silent bug by reading, and wrote a test for it.
- **2 points:** This is a pass if both fixes are small and correct. Ask which rules the tests do not cover, and see whether the third bug comes out.
- **1 point:** This is below the bar. The candidate probably stopped at the first failing test.
- **0 points:** Read the error table and the assumptions in `question.md` again, and then repeat the card.

Take off half a point for a bug that is fixed without a failing input. Take off half a point for each reported problem that is not a real one. A rewrite of the whole class does not count as a fix, because the task is to review the code.
