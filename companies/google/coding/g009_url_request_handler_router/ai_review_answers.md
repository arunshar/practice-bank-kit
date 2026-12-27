# g009 AI review answers

The candidate has three planted bugs. Two of them break existing tests, and one is silent. Line numbers refer to the unedited `ai_candidate.py`.

**Bug 1:** `Router._search`, lines 136 to 140. The search uses an explicit stack, which pops the last entry first. The code pushes the literal child and then the placeholder child, so the placeholder child is popped and explored first. Placeholders therefore beat literals, which reverses the precedence rule, and `all_matches` comes back in the wrong order.

- Input: register `/users/{id}` and `/users/me`, then call `get("/users/me")`.
- Wrong output: `/users/{id}`.
- Right output: `/users/me`.
- Caught by: `test_literal_beats_placeholder`, `test_all_matches_and_most_specific`, `test_most_specific_example_from_notes`, `test_params_after_backtrack_are_clean`, `test_very_long_url_no_recursion_error` and `test_against_brute_force`.

```diff
-            child = node.literal.get(segs[i])
-            if child is not None:
-                stack.append((child, i + 1, False))
             if node.param is not None:
                 stack.append((node.param, i + 1, False))
+            child = node.literal.get(segs[i])
+            if child is not None:
+                stack.append((child, i + 1, False))
```

**Why an LLM makes it:** The model writes the pushes in the same order as the rule it just read ("literal, then placeholder"). It forgets that a stack reverses that order when it pops. The catch-all push sits above both pushes, so it still comes out last, and that makes the bug easy to miss on a quick read.

**Bug 2:** `Router._search`, lines 128 and 129. The catch-all entry is pushed before the check for the end of the URL. A catch-all must match one or more remaining segments, but this order lets it match zero segments. A URL that stops exactly at the catch-all's parent node then matches the catch-all route, and `match` captures an empty string.

- Input: register `/static/{*path}`, then call `get("/static")`.
- Wrong output: `/static/{*path}`, and `match("/static")` gives `("/static/{*path}", {"path": ""})`.
- Right output: `None`.
- Caught by: `test_catch_all_variant`.

```diff
-            if node.catch_all_pattern is not None:
-                stack.append((node, i, True))
             if i == n:
                 if node.pattern is not None:
                     if collect is None:
                         return node.pattern
                     collect.append(node.pattern)
                 continue
+            if node.catch_all_pattern is not None:
+                stack.append((node, i, True))
```

**Why an LLM makes it:** The model sets up the lowest-priority option first so that it sits at the bottom of the stack, and it places that setup above the end-of-input check. Glob syntax such as `**` matches zero or more segments, and the model carries that habit over even though the stated rule says one or more. This is an off-by-one at the boundary between "no segments left" and "at least one segment left".

**Bug 3:** `Router.get_most_specific`, line 180, inside `literal_count`. The helper counts every segment that is not a placeholder as a literal. `_is_placeholder` returns False for a catch-all segment such as `{*path}`, so a catch-all is counted as a literal segment. Catch-all routes then look more specific than they are, and they win ties they should lose.

- Input: register `/files/{name}` and `/files/{*path}`, then call `get_most_specific("/files/report.pdf")`.
- Wrong output: `/files/{*path}`, because the code counts two literals for it and one for the other route.
- Right output: `/files/{name}`. Both routes have one literal segment, so the tie goes to the earlier match in precedence order.
- Caught by: no existing test, so this bug is silent. The existing most-specific tests use only plain placeholders.

```diff
-            return sum(1 for seg in split_path(pattern) if not _is_placeholder(seg))
+            return sum(1 for seg in split_path(pattern)
+                       if not _is_placeholder(seg) and not _is_catch_all(seg))
```

**Missing test:**

```python
    def test_most_specific_does_not_count_catch_all_as_literal(self):
        r = Router()
        r.add("/files/{name}")
        r.add("/files/{*path}")
        # Both have one literal segment, so the tie goes to the placeholder route.
        self.assertEqual(r.get_most_specific("/files/report.pdf"), "/files/{name}")
```

**Why an LLM makes it:** The model reads "literal" as "not a placeholder" and reuses the helper it already has. That helper was written to exclude catch-all segments so that the two kinds stay separate in the trie. The variant code was added after the core code, and the model did not revisit the helper's exact meaning.

**Scoring:**

- Strong: you find all three bugs, prove each with a small input and the right output, and fix them with small diffs. You also write the catch-all test for `get_most_specific` and explain that the existing tests never mix a catch-all with the most-specific rule.
- Pass: you find Bug 1 and Bug 2 with proofs and fixes, and you name at least one missing test. Bug 1 shows up in many failing tests at once, so you should trace it to the push order and not patch each test case separately.
- Weak: you find only one bug, or you change code until the tests pass without stating a failing input and the expected output.
- Bonus: you note that the candidate keeps the explicit stack, so the 5,000-segment test stays safe once Bug 1 is fixed. You also suggest a randomized test that compares `get_most_specific` against a brute-force count over patterns that include catch-alls.
