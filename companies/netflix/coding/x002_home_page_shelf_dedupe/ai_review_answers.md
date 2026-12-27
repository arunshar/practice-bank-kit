# x002 AI review answers

Open this file only after you finish the review. All line numbers refer to the original `ai_candidate.py`. The existing tests catch bugs 1 and 2, and they miss bug 3.

**Bug 1:** `_build_shelf`, lines 71 to 81. The hidden part of a shelf forgets the titles in the visible part of the same shelf.

- **What is wrong:** `off_screen` holds only the titles that were kept after the shelf was full. The rule says that a hidden title is skipped when the same output shelf already holds it, and this includes the visible titles. The bug reaches `dedupe`, `dedupe_by_shelf_width`, `dedupe_by_device` and `ViewportPage`.
- **Input:** `dedupe([[1, 2, 1]], 2)`
- **Wrong output:** `[[1, 2, 1]]`
- **Right output:** `[[1, 2]]`
- **Caught by:** `ViewportTest.test_hidden_part_does_not_repeat_the_visible_part` is the most direct test. These tests also fail: `ViewportTest.test_source_example_under_the_stated_rules`, `ViewportTest.test_random_against_slow`, `WidthTest.test_random_shelf_widths`, `AdversarialTest.test_zero_and_negative_titles` and `InsertTest.test_random_against_full_rebuild`.
- **Fix:** Keep one set for the whole output shelf, and add every kept title to it.

```diff
-    off_screen: set[T] = set()
+    on_shelf: set[T] = set()
     for title in shelf:
         if len(kept) < width:
             if title in on_screen:
                 continue
             on_screen.add(title)
-        else:
-            if title in off_screen:
-                continue
-            off_screen.add(title)
+        elif title in on_shelf:
+            continue
+        on_shelf.add(title)
         kept.append(title)
```

- **Why an LLM makes this mistake:** The prompt describes two phases, so the model writes two symmetric branches with one set each. The symmetry looks tidy, but the second rule covers the whole shelf.

**Bug 2:** `UniquePage.insert`, line 136. The shelf that is pushed down first keeps its old index.

- **What is wrong:** The loop runs before the new shelf enters the list, so the first shelf that moves is at `position`. The slice starts at `position + 1` and misses it. The current answer can still be right, but a later insertion compares against the stale index and may treat a lower shelf as an upper one.
- **Input:** `page = UniquePage([["A"]])`, then `page.insert(0, [])`, then `page.insert(1, ["A"])`, then `page.shelves()`
- **Wrong output:** `[[], [], ["A"]]`
- **Right output:** `[[], ["A"], []]`
- **Caught by:** `InsertTest.test_random_against_full_rebuild`. No other test catches it. Bug 1 makes the same test fail through `ViewportPage`, so this test stays red after you fix only one of the two bugs. Read the failure message again after the first fix.
- **Fix:** Start the slice at `position`.

```diff
-        for moved in self._shelves[position + 1 :]:
+        for moved in self._shelves[position:]:
             moved.index += 1
```

- **Why an LLM makes this mistake:** The slice `position + 1` is correct when the loop runs after the insertion. The model mixes the two orders of the steps. A single insertion often gives the right answer, so a quick example does not show the error.

**Bug 3:** `ScrollSession.load`, lines 190 to 192. The check for a stored answer runs outside the lock.

- **What is wrong:** Two calls with the same `page_key` can both find no stored answer. The second call then waits for the lock and does not check again. It chooses new titles and replaces the first answer. The class says that it is safe to call from threads, and a repeated key must return its first answer.
- **Input:** Thread 1 calls `load("p1", slow_source, 2)`, where the source yields 1 and 2 slowly. A retry calls `load("p1", [1, 2], 2)` before thread 1 finishes.
- **Wrong output:** Thread 1 gets `[1, 2]`, and the retry gets `[]`. Every later call for `"p1"` also gets `[]`.
- **Right output:** Both calls and every later call get `[1, 2]`.
- **Caught by:** silent: no existing test catches it. `ScrollTest.test_threads_never_share_a_title` uses a different key in each thread, and `ScrollTest.test_retry_returns_the_same_answer` runs in one thread.
- **Fix:** Move the check inside the lock, so that the check and the claim are one step.

```diff
-        if page_key in self._answers:
-            return list(self._answers[page_key])
         with self._lock:
+            if page_key in self._answers:
+                return list(self._answers[page_key])
             chosen: dict[Hashable, T] = {}
```

- **Why an LLM makes this mistake:** An early return for a cached answer is a common pattern, and it looks like a cheap way to avoid the lock. The pattern is safe only when the code checks again after it takes the lock.

This method catches bug 3. Add it to `ScrollTest`, because `test_solution.py` already imports `threading` and `time`.

```python
    def test_retry_during_the_first_load_returns_the_same_answer(self):
        started = threading.Event()

        def slow_source():
            started.set()
            time.sleep(0.2)
            yield from [1, 2]

        session = ScrollSession()
        first = []
        worker = threading.Thread(
            target=lambda: first.extend(session.load("p1", slow_source(), 2))
        )
        worker.start()
        started.wait()
        retry = session.load("p1", [1, 2], 2)
        worker.join()
        self.assertEqual(first, [1, 2])
        self.assertEqual(retry, [1, 2])
        self.assertEqual(session.load("p1", [], 2), [1, 2])
```

**Missing tests:** The suite needs the method above. A small fixed test for two insertions in a row would also help, because only a random test catches bug 2 now.

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the broken rule.
- Give 1 point for a failing input with the correct expected output. For bug 3, a clear order of events between two threads is enough.
- Give 1 point for a correct and small fix.

| Points | Reading |
|---|---|
| 8 to 9 | You found all 3 bugs, including the silent one. This is a strong result. |
| 5 to 7 | You found at least 2 bugs, but you missed one or left out some proofs or fixes. If you missed bug 3, practice reading for rules that no test covers. |
| 0 to 4 | Review the two-set argument in `solution.md`, and trace two insertions by hand before you try again. |

Take away 1 point for each correct line that you report as a bug without a failing input.
