# a017 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 33 of the 39 existing tests. The six failures come from Bug 1 and Bug 2.

**Bug 1:** `_depth_first`, line 70. The reported cycle includes the path that leads into the cycle.

- **What is wrong:** The contract says that `cycle` lists the names around the cycle, with the first name repeated at the end. The stack holds the whole active path from the root. The code reports all of it, even when the cycle starts further down. The result is correct only when the root is itself on the cycle.
- **Minimal input:** Call `build_order({"app": ["lib"], "lib": ["core"], "core": ["lib"]}, "app")`.
- **Wrong output:** It raises `CycleError` with `cycle` equal to `["app", "lib", "core", "lib"]`.
- **Right output:** It raises `CycleError` with `cycle` equal to `["lib", "core", "lib"]`.
- **Caught by:** `BuildOrderTests.test_dependency_that_points_back`, `BuildOrderTests.test_random_against_brute_force`, `TaskOrderTests.test_random_against_brute_force` and `AdversarialTests.test_cycle_report_leaves_out_the_path_into_it`.
- **Fix:** Start the report at the first place where the repeated name appears on the path.

```diff
             if need in active:
-                raise CycleError([entry[0] for entry in stack] + [need])
+                path = [entry[0] for entry in stack]
+                raise CycleError(path[path.index(need):] + [need])
```

- **Why an LLM makes this mistake:** The stack looks like the cycle, and the two are equal in the usual small examples, such as a package that needs itself or two packages that need each other. The error is also raised at the right time, so a check that looks only at the error type passes.

**Bug 2:** `PackageInstaller.install_with_dependencies`, line 107. The search writes planned packages directly into the installer's memory of installed packages.

- **What is wrong:** `_depth_first` adds every finished node to the set that it receives. The code passes `self._installed` itself, so a package counts as installed as soon as it is planned. The contract says that a package counts only after its `install()` returns. If an `install()` call raises, the failed package and the rest of the plan are never installed later. If the search finds a cycle or an unknown package, the packages that it finished before the error are lost in the same way.
- **Minimal input:** Package `a` needs `b`, and `b` needs nothing. The first call of `b.install()` raises `RuntimeError`, and later calls work. Call `install_with_dependencies(a)`, catch the error, and call it again.
- **Wrong output:** The second call returns normally and installs nothing, so the install log is `[]`.
- **Right output:** The second call installs both packages, so the install log is `["b", "a"]`.
- **Caught by:** `InstallerTests.test_failed_install_can_be_continued` and `InstallerTests.test_cycle_installs_nothing`.
- **Fix:** Give the search a copy, and record each package after its own install returns. Both changes are needed, because the copy alone would make the installer forget everything.

```diff
         plan = _depth_first(
-            self._dependencies, package, self._installed, check_names=False
+            self._dependencies, package, set(self._installed), check_names=False
         )
         for item in plan:
             item.install()
+            self._installed.add(item)
```

- **Why an LLM makes this mistake:** Reusing the set looks tidy, because the search already skips and records finished nodes. All calls that succeed give the right result. The problem appears only when a call fails and the same installer is used again.

**Bug 3:** `tasks_to_rerun`, line 146. A bare string of needs is split into letters before the validator sees it.

- **What is wrong:** The contract says that a bare string raises `ValueError` where a collection of names is expected. The code copies the needs with `list(needs)` whenever they are iterable, and a string is iterable. `task_order` then receives a normal list of one-letter names, so the check in `_iter_needs` never sees the string. If each letter is also a task name, the function returns a wrong answer without an error. The other functions still reject the same map.
- **Minimal input:** Call `tasks_to_rerun({"a": "bc", "b": [], "c": []}, ["b"])`.
- **Wrong output:** It returns `["b", "a"]`.
- **Right output:** It raises a plain `ValueError`.
- **Caught by:** silent: no existing test catches it. The existing test for a bare string of needs calls only `build_order`. The rerun tests pass a bare string only as `changed`.
- **Fix:** Validate the original needs while copying them.

```diff
     graph = {
-        task: list(needs) if isinstance(needs, Iterable) else needs
-        for task, needs in prerequisites.items()
+        task: list(_iter_needs(prerequisites, task))
+        for task in prerequisites
     }
```

- **Why an LLM makes this mistake:** The copy is there for a good reason, because one-time iterators must be read twice. The model assumes that `task_order` will reject bad input later, and that is true for `None` and for numbers. It overlooks that the copy turns a bad string into a valid list.

**Missing test:** This method goes in `RerunTests`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate.

```python
    def test_bare_string_needs(self):
        graph = {"a": "bc", "b": [], "c": []}
        self.assert_plain_value_error(lambda: tasks_to_rerun(graph, ["b"]))
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
