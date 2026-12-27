# d003 AI review answers

Read this file after your own attempt. The line numbers refer to the committed `ai_candidate.py`. The original candidate passes 30 of 34 tests when the two HTTP tests skip and count as passed.

The inputs below use this helper, which runs one order with 2000 cents paid.

```python
def run(text, late, extra=None):
    api = MockRefundApi()
    result = WorkflowEngine(parse_workflow(text), api, MockNotifier(), extra).run(Order("o1", 2000, 100, 100 + late))
    return result, [r.amount_cents for r in api.refunds_for("o1")]
```

**Bug 1:** `percent_of`, line 268, rounds half a cent to the nearest even cent.

- **What is wrong:** Python's `round` sends a tie to the even neighbor. The statement says that half a cent rounds up. The code also moves money through a float, which the statement does not need. The error reaches both the engine and `resolve_claim`, because both call this function.
- **Minimal input:** `percent_of(1, 50)` returns 0, and the right answer is 1. `percent_of(333, 50)` returns 166, and the right answer is 167. The case `percent_of(3, 50)` returns the correct 2, so one lucky example can hide the bug.
- **Caught by:** `test_rounding_and_free_order` catches it. `test_random_dags_against_brute_force` also catches it, and that test keeps failing until bugs 1 and 2 are both fixed.
- **Why an LLM makes this mistake:** `round(x * p / 100)` is the common pattern in training data, and it reads like the phrase "nearest cent". The tie rule is one short clause in the assumptions.

```diff
-    return round(cents * percent / 100)
+    return (cents * percent + 50) // 100
```

**Bug 2:** `_idempotency_key`, line 273, gives every refund step of one order the same key.

- **What is wrong:** The key holds the order id and the kind of effect, but not the node. Two refund nodes on one path then look like one repeated request. When the amounts are equal, the service returns the first refund, and the engine still counts the money twice. When the amounts differ, the service rejects the second request. Two `notify` nodes on one path also lose the second message.
- **Minimal input:** Use the workflow below with an order that is 5 minutes late.

```
node s start -> next:x
node x issue_refund percent=30 -> done:y
node y issue_refund percent=30 -> done:z
node z end
```

- **Wrong output:** The run says `completed` with `refund_cents=1200`, but the ledger holds `[600]`. The result reports 600 cents that nobody sent.
- **Right output:** The run says `completed` with `refund_cents=1200`, and the ledger holds `[600, 600]`.
- **Second input:** Percents of 60 and 40 give `failed` with a ledger of `[1200]`. The right result is `completed` with `[1200, 800]`.
- **Caught by:** `test_lost_reply_on_one_of_two_refunds`, `test_refunds_on_one_path_stay_within_paid_amount` and `test_random_dags_against_brute_force` catch it.
- **Why an LLM makes this mistake:** The usual advice is "one refund per order, so key it by the order". Both examples in the statement refund at most once per path, so the short key passes every example.

```diff
-    return f"{ctx.order.order_id}:{effect}"
+    return f"{ctx.order.order_id}:{ctx.node_id}:{effect}"
```

**Bug 3:** `WorkflowEngine.__init__`, lines 316 to 318, changes the built-in action table for the whole process.

- **What is wrong:** `self._actions = _ACTIONS` does not copy the dictionary. The `update` call therefore writes the extra actions of one engine into the table that every engine shares, including engines that already exist.
- **Minimal input:** Build one engine with a dry-run refund handler, and then run a plain engine on the workflow below with an order that is 10 minutes late.

```python
text = "node a start -> next:r\nnode r issue_refund percent=100 -> done:z\nnode z end"
dry_run = Action(lambda ctx, params: "done", ("done",), {"percent": (1, 100)})
run(text, 10, extra={"issue_refund": dry_run})
run(text, 10)
```

- **Wrong output:** The second run says `completed` with `refund_cents=0`, and its ledger is `[]`. The customer gets nothing, and no error appears.
- **Right output:** The second run says `completed` with `refund_cents=2000`, and its ledger is `[2000]`.
- **Caught by:** silent: no existing test catches it. The only test that passes `extra_actions` uses the name `big_order`, and no other test looks at that name.
- **Why an LLM makes this mistake:** An assignment followed by `update` reads like a merge. The module-level table looks like a constant, and a single engine per process behaves correctly.

```diff
-        self._actions = _ACTIONS
-        if extra_actions:
-            self._actions.update(extra_actions)
+        self._actions = {**_ACTIONS, **(extra_actions or {})}
```

This test method belongs in `EngineTests`. It fails on the candidate and passes on the reference solution.

```python
    def test_extra_action_stays_in_its_own_engine(self):
        text = "node a start -> next:b\nnode b vip_check -> yes:z no:z\nnode z end"
        vip = Action(lambda ctx, params: "yes", ("yes", "no"))
        self.assertEqual(engine(text, extra={"vip_check": vip}).run(order(0)).status, "completed")
        with self.assertRaises(WorkflowError):  # this engine never registered vip_check
            engine(text)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- **Find:** Give 1 point for the right line and the rule that it breaks.
- **Prove:** Give 1 point for a small failing input with the wrong output and the right output.
- **Fix:** Give 1 point for a small fix that breaks no other test. For bug 3, this point also needs a new test that fails before the fix.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You looked past the failing tests and found the shared table. |
| 5 to 7 | This is a solid review. You probably fixed what the tests showed and stopped there. |
| 0 to 4 | Practice again. Read the assumptions first, and check each one against the code. |

Take away 1 point for each reported problem that is not real, because a false alarm costs the team time. The total does not go below 0.
