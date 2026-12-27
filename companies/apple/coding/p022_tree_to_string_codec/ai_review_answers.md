# p022 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `deserialize` accepts a string that was cut off, line 135.

- **What is wrong:** The loop is `while waiting and reader.has_next()`. When the tokens run out between two parents, the loop stops and leaves the remaining parents with no children. The call to `reader.finish()` only looks for extra tokens, so nothing reports the loss. The docstring promises `ValueError` for any string that `serialize` cannot return. A cut in the middle of a pair, such as `"1,#"`, still raises the error, and this hides the problem.
- **Minimal input:** `deserialize("1")`
- **Wrong output:** A tree with the single node 1. In the same way, `"1,2,3"` gives a root with two leaf children.
- **Right output:** `ValueError`
- **Caught by:** `BinaryCodecTest.test_every_proper_token_prefix_is_rejected` and `BinaryCodecTest.test_every_short_string_is_canonical_or_rejected` catch it. With only this bug present, these are the two tests that fail.
- **Fix:**

```diff
-    while waiting and reader.has_next():
+    while waiting:
         parent = waiting.popleft()
```

- **Why an LLM makes it:** Many published answers to this problem guard the loop with a check such as `i < len(tokens)`, because their input is always valid. The guard looks like careful code. Here it turns an error into a wrong tree.

**Bug 2:** `TreeStore.put` ignores an expected version of 0, line 246.

- **What is wrong:** The condition is `if expected_version and expected_version != current`. The number 0 counts as false in Python, so the check is skipped. The value 0 means that the key must not exist yet, so a client that wants to create a key can overwrite the tree of another client.
- **Minimal input:** On a new store, call `put("a", TreeNode(1))` and then `put("a", TreeNode(5), expected_version=0)`.
- **Wrong output:** The second call returns 2, and `get("a").root.val` is 5.
- **Right output:** The second call raises `VersionConflict`, and `get("a").root.val` stays 1.
- **Caught by:** `TreeStoreTest.test_expected_version` catches it. With only this bug present, it is the one test that fails.
- **Fix:**

```diff
-            if expected_version and expected_version != current:
+            if expected_version is not None and expected_version != current:
```

- **Why an LLM makes it:** The short form `if value and ...` is a common way to test an optional argument. It is correct for most objects and wrong for numbers where 0 has a meaning. The validation a few lines above uses `is not None`, so the function looks consistent at a quick glance.

**Bug 3:** `TreeStore.get` rebuilds the tree while it holds the lock, line 262.

- **What is wrong:** The `return` statement sits inside the `with self._lock` block, so the $O(n)$ call to `deserialize` runs under the only lock in the store. Every other `get` and `put` waits for it, even when the key is different. The class docstring promises that large trees do not hold up other calls, and the follow-up asks for good throughput. The returned values stay correct.
- **Minimal input:** Store a tree under `"big"`. Start `get("big")` in one thread, and pause it inside `deserialize`. Then call `put("small", TreeNode(1))` in a second thread.
- **Wrong output:** The `put` does not return until the `get` has finished.
- **Right output:** The `put` returns 1 at once, while the `get` is still paused.
- **Caught by:** silent: no existing test catches it. `test_a_slow_write_does_not_block_readers` slows down the writer only, so it never checks a slow reader.
- **Fix:**

```diff
         with self._lock:
             version, text = self._records[key]
-            return StoredTree(version, deserialize(text))
+        return StoredTree(version, deserialize(text))
```

- **Why an LLM makes it:** Putting the whole method body under the lock is the safest habit, and it never gives a wrong value. The model then describes the design it meant to write. The stored text is an immutable string, so it is safe to read after the lock is released.

This test method catches the silent bug. It replaces `deserialize` with a version that waits, so it does not depend on the speed of the machine. Add it to `TreeStoreTest`.

```python
    def test_decoding_one_tree_does_not_block_other_calls(self):
        import solution

        decoding, release = threading.Event(), threading.Event()
        real_deserialize = solution.deserialize

        def slow_deserialize(data):
            decoding.set()
            release.wait(5)
            return real_deserialize(data)

        store = TreeStore()
        store.put("big", sample_tree())
        versions = []
        solution.deserialize = slow_deserialize
        self.addCleanup(setattr, solution, "deserialize", real_deserialize)

        def write():
            self.assertTrue(decoding.wait(5))
            try:
                writer = threading.Thread(
                    target=lambda: versions.append(store.put("small", TreeNode(1))),
                    daemon=True,
                )
                writer.start()
                writer.join(2)
                self.assertEqual(versions, [1])
            finally:
                release.set()

        self.run_threads([lambda: store.get("big"), write])
```

**Scoring:** Give up to three points for each bug, for a total of nine. One point is for finding it, one is for a failing input with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found all three bugs, including the silent one, and proved them.
- **5 to 7 points:** This is a passing result. You fixed the two bugs that the tests show, and you may have suspected the third.
- **0 to 4 points:** Practice again. Cut a valid string at every comma, then try 0 for each optional number, and then ask what work runs while the lock is held.

Take away one point for each correct piece of code that you reported as a bug without a failing input. Naming the missing tests decides a close score.
