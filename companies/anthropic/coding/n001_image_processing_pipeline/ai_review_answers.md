# n001 AI review answers

This card has three planted bugs. Two of them make an existing test fail, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_process`, lines 340 to 342, loses every error that happens in a worker.

- **What is wrong:** The code calls `pool.submit` and drops the returned future. An exception in a worker is stored in its future, and it is raised only when someone calls `result()`. Leaving the `with` block waits for the tasks, but it does not raise their errors. Both `process_images` and `process_images_threaded` use this function.
- **Minimal input:** Use the images `x.pgm` (valid) and `y.pgm` (the bytes `P5\n3 3\n255\nab`, which are cut short), one pipeline `a.json` with no steps, and `workers=2`.
- **Wrong output:** The call returns `None` as if all went well, and the output for `y.pgm` is missing.
- **Right output:** The call raises `ValueError`, because the statement says that a damaged image raises `ValueError` in the caller.
- **Caught by:** `FolderTests.test_errors_reach_the_caller`, in the bad image case of the runners that use a pool. The sequential runner and the runner with one worker pass, because they do not use a pool.
- **Why an LLM makes this mistake:** The `with` block looks like it handles everything, and many short examples submit work without reading the futures. The code also gives correct files for every clean folder.

```diff
     with make_pool(min(workers, len(tasks))) as pool:
-        for task in tasks:
-            pool.submit(_run_task, task)
+        futures = [pool.submit(_run_task, task) for task in tasks]
+        for future in futures:
+            future.result()
```

The reference solution also cancels the waiting tasks after the first error. That is a good extra, and the tests do not need it.

**Bug 2:** `run_pipelines`, line 456, visits the groups in the wrong order and keeps too many images in memory.

- **What is wrong:** The groups go onto a stack, so the last one pushed runs first. This sort pushes the largest group last, so the largest group runs first. Every smaller group then waits on the stack and holds its input image. With $m$ pipelines, about $m$ images can be alive at once. The right order lets at most $\lfloor \log_2 m \rfloor$ images wait.
- **Minimal input:** Use 64 pipelines, where pipeline `k` (from 0 to 63) has `k` vertical flips and then one rotation by `k + 1` degrees. Count the live results of `run_step`.
- **Wrong output:** The peak is 64 live images. The saved images and the returned count are still correct, so only a memory check shows the bug.
- **Right output:** The peak is at most 3 live images.
- **Caught by:** `SharedStepTests.test_images_are_released`.
- **Why an LLM makes this mistake:** "Handle the largest group first" sounds like the efficient choice, and it is easy to forget that a stack reverses the order. The results are the same in both orders, so a check of the outputs does not help.

```diff
-        for step, group in sorted(groups.items(), key=lambda item: len(item[1])):
+        for step, group in sorted(groups.items(), key=lambda item: -len(item[1])):
```

**Bug 3:** `_list_pipelines`, line 267, skips pipeline files whose suffix is in upper case.

- **What is wrong:** `name.endswith(".json")` is case-sensitive. The statement says that upper and lower case both match, for images and for pipelines. `_list_images` applies the rule correctly, which makes the gap easy to miss. All four folder functions use this helper.
- **Minimal input:** Use one image `x.pgm` and one pipeline file `A.JSON` with an empty list of steps.
- **Wrong output:** No file is written and no error is raised. `process_dirty_images` also returns an empty dictionary, so it does not report the missing pair.
- **Right output:** One file is written for the pair `("x.pgm", "A.JSON")`, and it is an unchanged copy of the image.
- **Caught by:** This bug is silent: no existing test catches it. `test_other_files_are_ignored` uses an upper-case image suffix (`x.PGM`), but its pipeline is the lower-case `a.json`.
- **Why an LLM makes this mistake:** It writes two similar helpers and carries a rule into only one of them. Lower-case `.json` is also the form in almost all examples.

```diff
-    return [name for name in _visible_files(folder) if name.endswith(".json")]
+    return [name for name in _visible_files(folder) if name.lower().endswith(".json")]
```

This test method catches the bug. Add it to `FolderTests` in `test_solution.py`.

```python
    def test_upper_case_json_suffix_counts(self):
        for label, run in {**RUNNERS, "dirty": process_dirty_images}.items():
            with self.subTest(runner=label):
                folders = Folders(self, {"x.pgm": GRID}, {"A.JSON": []})
                run(*folders.args())
                self.assertEqual(folders.results(), {("x.pgm", "A.JSON"): GRID})
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the bug and its place in the code.
- Give 1 point for a failing input with the expected output and the actual output.
- Give 1 point for a small and correct fix.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a test for it. |
| 5 to 7 | This is a fair review. It usually covers the two bugs that the tests show. |
| 0 to 4 | Practice more. Read the statement line by line against the code before you run the tests. |

Take away 1 point for each reported bug that is not real, and for each fix that breaks a passing test. A strong candidate also says which rules in the statement have no test.
