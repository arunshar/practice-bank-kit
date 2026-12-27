# o006 AI review answers

This file is the answer key for `ai_candidate.py`. The line numbers refer to the original file.

**Bug 1:** The map lists children in arrival order. The error is in `_merge`, line 52.

- **What is wrong:** `parts = list(replies.items())` follows the order in which the replies were stored. The statement asks for the order of the machine's own child list, whatever the arrival order was. Both classes call `_merge`, so both are affected, in the string form and in the JSON form. The count is safe because addition does not depend on order.
- **Minimal input:** The root `r` has children `a` and `b`. It receives `"topology"` from outside, then the reply `topologyResponse|b|[]` from `b`, then `topologyResponse|a|[]` from `a`.
- **Wrong output:** `r(b[],a[])`
- **Right output:** `r(a[],b[])`
- **Caught by:** `test_children_keep_listed_order_when_replies_arrive_backwards` catches it directly. These tests also catch it: `test_count_and_topology_can_overlap`, `test_string_and_json_maps_can_overlap`, `test_random_trees_against_brute_force` and `test_random_faults_against_brute_force`. The source examples pass, because their network delivers messages in the order in which they were sent.
- **Fix:** Pass the child list to `_merge` and read the replies in that order. Both callers must pass `self.children`.

```diff
-def _merge(kind: str, node_id: str, replies: dict[str, str]) -> str:
+def _merge(kind: str, node_id: str, children: tuple[str, ...], replies: dict[str, str]) -> str:
...
-    parts = list(replies.items())
+    parts = [(child, replies[child]) for child in children]
...
-        answer = _merge(kind, self.node_id, replies)
+        answer = _merge(kind, self.node_id, self.children, replies)
...
-        request.answer = _merge(kind, self.node_id, request.replies)
+        request.answer = _merge(kind, self.node_id, self.children, request.replies)
```

- **Why an LLM makes this mistake:** A Python dictionary keeps insertion order, so the loop looks stable. Every example in the statement gives the right answer when messages arrive in order, and a model often checks its code only against those examples.

**Bug 2:** A finished machine ignores a repeated request, so a lost reply is never repaired. The error is in `ReliableMachine._handle_request`, lines 195 and 196.

- **What is wrong:** The code returns whenever it knows the key. A parent asks again when it has no answer, and the first reply may be the message that was lost. The child has saved its answer but never sends it again. The parent then retries forever, and the root never prints.
- **Minimal input:** The leaf `a` has parent `r`. It receives `request|count|q1` from `r` twice, because its first reply was lost and `on_timer` on `r` asked again.
- **Wrong output:** The leaf sends `reply|count|q1|1` once. In the full cluster the root prints nothing.
- **Right output:** The leaf sends `reply|count|q1|1` twice, once for each request. In the full cluster the root prints the count once.
- **Caught by:** `test_each_single_loss_is_repaired`, `test_inner_machine_restarts_with_empty_memory` and `test_random_faults_against_brute_force`. The failure message is "the cluster never finished".
- **Fix:** Send the saved answer again. The root must not do this, because it has no parent and must print once per request.

```diff
-        if key in self._requests:
-            return
+        known = self._requests.get(key)
+        if known is not None:
+            if known.answer is not None and self.parent is not None:
+                self.sendAsyncMessage(self.parent, f"reply|{key[0]}|{key[1]}|{known.answer}")
+            return
```

- **Why an LLM makes this mistake:** "Drop a message whose id was already handled" is the common recipe for removing duplicates. It protects the count, but it treats a retry as noise. The recipe is safe only when the saved result is returned for each repeat.

**Bug 3:** `ReliableMachine` accepts a reply from a machine that is not its child. The missing check belongs at the start of `ReliableMachine._handle_reply`, line 203.

- **What is wrong:** The statement says that a reply must come from a child and that any other sender raises `ValueError`. `Machine._handle_reply` makes this check, but the reliable version does not. A stray reply fills a slot, so the length test passes too early and the stray number enters the sum.
- **Minimal input:** The root `r` has children `a` and `b`. Call `start("count", "q1")`. Then deliver `reply|count|q1|5` from `x`, and `reply|count|q1|1` from `a`.
- **Wrong output:** The code raises no error, and the root prints `7` before `b` has answered.
- **Right output:** The message from `x` raises `ValueError` and changes no state. The root prints nothing until `b` answers. If `b` replies with `1`, the root prints `3`.
- **Caught by:** silent: no existing test catches it. `test_wrong_sender` builds only a `Machine`, and the bad messages in `test_reliable_machine_rejects_bad_messages` do not include a well-formed reply from a stranger.
- **Fix:** Check the sender before anything else.

```diff
     def _handle_reply(self, sender: Optional[str], key: tuple[str, str], body: str) -> None:
+        if sender not in self.children:
+            raise ValueError(f"{self.node_id!r} cannot take a reply from {sender!r}")
         if key[0] == COUNT:
             _to_count(body)
```

- **Why an LLM makes this mistake:** The model writes the second class as a variant of the first and puts its attention on the new rules for loss and repeats. An old rule that the variant still needs is then easy to leave out, and no failing test points to it.

This test method catches the silent bug. Add it to the `BadInput` class in `test_solution.py`.

```python
    def test_reliable_reply_from_a_non_child_is_rejected(self):
        printed = []
        root = ReliableMachine("r", ["a", "b"], None, ignore, printed.append)
        root.start("count", "q1")
        with self.assertRaises(ValueError):
            root.receiveMessage("x", "reply|count|q1|5")
        root.receiveMessage("a", "reply|count|q1|1")
        self.assertEqual(printed, [])
        root.receiveMessage("b", "reply|count|q1|1")
        self.assertEqual(printed, ["3"])
```

**Order of the fixes:** If you fix Bug 1 but not Bug 3, a stray reply during a map round makes `_merge` raise `KeyError`, because the round ends before every child has answered. The sender check removes this effect as well.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You fixed the failing tests, but you missed the silent bug or left a proof out. |
| 0 to 4 | Practice again. Compare the code with each line of the assumptions before you run the tests. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
