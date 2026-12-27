# a008 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. The unfixed candidate passes 37 of 43 tests.

The small inputs below use this filter, which accepts every file:

```python
class Everything(FileFilter):
    def matches(self, file):
        return True
```

**Bug 1:** A folder is marked as seen when it is pushed, in `_walk`, lines 177 and 189 to 193.

The rule in `question.md` says that a folder reached several ways is searched once, under the first path in visit order. The code marks every subfolder as soon as its parent is listed. A later sibling then claims a shared folder before the search goes down into the earlier sibling. Each folder is still searched once, but its files get the wrong path and can appear in the wrong place. When one parent lists the same folder twice, the reversed loop also keeps the last link and drops the first.

- **Input:**

  ```python
  z = Folder("z", [Document("f", 1)])
  root = Folder("r", [], [Folder("a", [], [z]), z])
  [file.path for file in search_library(root, Everything())]
  ```

- **Wrong output:** `['z/f']`
- **Right output:** `['a/z/f']`
- **Caught by:** `LibraryTests.test_folder_cycle_and_shared_folder`, `LibraryTests.test_random_graphs_against_brute_force`, `LinkTests.test_first_path_in_visit_order_wins`, `LinkTests.test_two_links_to_one_folder_outside` and `LinkTests.test_random_trees_against_brute_force`.
- **Fix:** Keep the key on the stack, and mark the folder when it is popped.

  ```diff
  -    seen_folders: set[Hashable] = {root_key}
  +    seen_folders: set[Hashable] = set()
       seen_files: set[Hashable] = set()
  -    stack: list[Any] = [root]
  +    stack: list[tuple[Hashable, Any]] = [(root_key, root)]
       while stack:
  -        listing = list_folder(stack.pop())
  +        folder_key, folder = stack.pop()
  +        if folder_key in seen_folders:
  +            continue
  +        seen_folders.add(folder_key)
  +        listing = list_folder(folder)
  ...
  -        for key, folder in reversed(listing.folders):
  -            if key not in seen_folders:
  -                seen_folders.add(key)
  -                stack.append(folder)
  +        stack.extend(reversed(listing.folders))
  ```

- **Why an LLM makes this mistake:** Marking on push is the standard pattern for breadth-first search, and it is correct there. It also keeps the stack smaller. A model copies the pattern to a depth-first stack, where it changes the visit order.

**Bug 2:** Repeated files are removed before the filter runs, in `_walk`, lines 183 to 188.

With `unique_files=True`, the rule is to report the first matching path of each physical file. The code records the identity of a file before it asks the filter. An alias that the filter rejects then hides a later alias that the filter would accept.

- **Input:** A directory holds `real.txt` and a symbolic link `alias.log` that points to `real.txt`. The call is `search_files(root, HasSuffix(".txt"), follow_links=True, unique_files=True)`.
- **Wrong output:** `[]`
- **Right output:** one result, whose name is `real.txt`
- **Caught by:** `LinkTests.test_rejected_alias_does_not_hide_a_match`.
- **Fix:** Apply the filter first, and remove aliases only among the matches.

  ```diff
           for key, file in listing.files:
  +            if not file_filter.matches(file):
  +                continue
               if unique_files:
                   if key in seen_files:
                       continue
                   seen_files.add(key)
  -            if file_filter.matches(file):
  -                results.append(file)
  +            results.append(file)
  ```

- **Why an LLM makes this mistake:** Skipping duplicates first looks like a harmless saving, because it avoids some filter calls. The model treats two paths to one file as equal, but name filters can give them different answers.

**Bug 3:** Special files are returned as if they were ordinary files, in `list_folder` inside `search_files`, line 251.

The rule says that pipes, sockets and devices are not files for this search. The code only excludes directories and unfollowed links, so everything else is reported. A caller that opens each result can then block forever on a named pipe.

- **Input:** A directory holds one ordinary file `a.txt` and one named pipe `pipe`, made with `os.mkfifo`. The call is `search_files(root, Everything())`.
- **Wrong output:** two results, whose names are `a.txt` and `pipe`
- **Right output:** one result, whose name is `a.txt`
- **Caught by:** silent: no existing test catches it.
- **Fix:** Accept only regular files.

  ```diff
  -            elif not stat.S_ISLNK(info.st_mode):
  +            elif stat.S_ISREG(info.st_mode):
  ```

- **Why an LLM makes this mistake:** The prompt talks mostly about files, folders and links, so the model writes a rule for those three and lets the last branch take the rest. The special-file rule is one line near the end of the assumptions, and ordinary test directories never contain a pipe.

Add this test method to `DiskTests` to catch it:

```python
    def test_special_files_are_skipped(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("no named pipes here")
        self.write("a.txt")
        os.mkfifo(self.root / "pipe")
        for follow in (False, True):
            with self.subTest(follow=follow):
                found = search_files(self.root, Everything(), follow_links=follow)
                self.assertEqual(self.relative(found), ["a.txt"])
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the wrong and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice checking each written rule against the code. |
| 0 to 4 | Repeat the card in a few days. Start by listing the rules in `question.md`, and tick each one off against the code. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. For example, `AllOf()` accepting every file and `search_files` raising an error for an unreadable start directory both follow `question.md`.
