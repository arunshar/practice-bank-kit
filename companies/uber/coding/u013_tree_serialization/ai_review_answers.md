# u013 AI review answers

Line numbers refer to the original `ai_candidate.py`. The untouched candidate passes 28 of the 34 tests.

**Bug 1:** The N-ary reader removes only one finished parent before it places the next node. It is in `deserialize_nary`, line 144, and `handle_request` uses this function.

- **What is wrong:** Every node goes on the stack with the number of children it still needs. When a subtree ends, several entries on top can be at zero together. The code uses `if`, so it removes one of them and attaches the next node to a parent that is already full.
- **Minimal input:** `deserialize_nary("1:2 2:1 3:0 4:0")`
- **Wrong output:** `ValueError: the data is incomplete`, although the string is valid.
- **Right output:** `{"val": 1, "children": [{"val": 2, "children": [{"val": 3, "children": []}]}, {"val": 4, "children": []}]}`
- **A second input:** `deserialize_nary("1:1 2:0 3:0")` must raise `ValueError`, because node 1 has one child and the last record is extra. The code returns a tree in which node 1 has two children, 2 and 3.
- **Caught by:** `test_exact_strings`, `test_every_small_shape`, `test_random_against_brute_force`, `test_bad_text` and `test_stated_limits`. Example 1 of the statement still passes, and so does a long chain, because neither one needs two removals before a node.
- **Why an LLM makes this mistake:** The usual example has at most one finished parent at a time, so `if` looks right on it. The step "remove the full parent" also reads as a single action.

```diff
-        if stack and stack[-1][1] == 0:
+        while stack and stack[-1][1] == 0:
             stack.pop()
```

The loop still takes linear time in total, because each node is pushed once and removed at most once.

**Bug 2:** The bracket reader lets a closed node open a second bracket. It is in `deserialize_brackets`, line 208.

- **What is wrong:** `current` is the node that a following `[` belongs to. After `]` the code sets it to the node that was just closed, so another `[` reopens that node. The check `if current is None` can then never succeed. The statement says that the reader raises `ValueError` for any string that the serializer cannot produce.
- **Minimal input:** `deserialize_brackets("1[2][3]")`
- **Wrong output:** `{"val": 1, "children": [{"val": 2, "children": []}, {"val": 3, "children": []}]}`, which is the tree of `1[2,3]`.
- **Right output:** It raises `ValueError`.
- **Caught by:** `test_bad_text` and `test_every_short_text`. All the round-trip tests pass, because the serializer never writes such a string.
- **Why an LLM makes this mistake:** In many stack parsers, the value that `pop` returns becomes the current node again. The model copies that habit, and every valid string still parses correctly.

```diff
-            current = parents.pop()
+            parents.pop()
+            current = None
```

**Bug 3:** The row serializer accepts Boolean values. It is in `serialize_rows`, line 253.

- **What is wrong:** `bool` is a subclass of `int` in Python, so `isinstance(True, int)` is true. The statement says that integer trees accept only `int` and that a `bool` raises `ValueError`. The function writes `True` into the list, and `deserialize_rows` then refuses that text. The function `serialize` uses the strict check, so the two writers disagree about the same tree.
- **Minimal input:** `serialize_rows(TreeNode(True))`
- **Wrong output:** `"[True]"`
- **Right output:** It raises `ValueError`.
- **Caught by:** silent: no existing test catches it. `BaseTest.test_bad_input` tries `True` only with `serialize`, and `RowsTest.test_bad_input` tries only the string `"null"` as a bad value.
- **Why an LLM makes this mistake:** `isinstance` is the usual advice for type checks in Python, and it is correct for most types. The model often writes each variant separately, so a rule that it followed in the base version gets lost in a later one.

```diff
-        if not isinstance(node.value, int):
+        if type(node.value) is not int:
```

This test method catches the bug. Add it to `RowsTest`.

```python
    def test_bad_value_types_in_rows(self):
        for value in (True, False, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                serialize_rows(TreeNode(1, TreeNode(value)))
```

**What the tests show:** Six tests fail at the start. `test_bad_text` fails for both Bug 1 and Bug 2, so it stays red until you fix both. If you fix only Bugs 1 and 2, all 34 tests pass and Bug 3 is still there.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for a small failing input with the correct expected output.
- Give 1 point for a correct fix that breaks nothing else.

A score of 8 or 9 is strong, and it must include Bug 3. A score of 5 to 7 is a pass if the candidate also names the missing test for Boolean values in the row format. A score below 5 means that the candidate relied on the test run and should practice reading the code against the statement. Take off 1 point for each reported problem that is not a real bug, and do not go below zero.
