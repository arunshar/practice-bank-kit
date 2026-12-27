# k003 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

**Bug 1:** `BankingSystem.schedule_payment`, line 204. Payments with the same due time run in the wrong order once there are ten of them.

- **What is wrong:** The heap entry is `(execute_at, payment_id)`, so a tie on the time is broken by comparing two strings. The string `"payment10"` sorts before `"payment2"`. Assumption 8 says that equal times run in the order of creation. The order also decides which payment gets the money when the balance is short.
- **Minimal input:**

```python
bank = BankingSystem()
bank.add_user("A")
bank.add_user("B")
bank.deposit("A", 10)
for _ in range(10):
    bank.schedule_payment("A", "B", 1, 7)
[payment_id for payment_id, _ in bank.tick(7)]
```

- **Wrong output:** `["payment1", "payment10", "payment2", ..., "payment9"]`
- **Right output:** `["payment1", "payment2", ..., "payment9", "payment10"]`
- **Caught by:** `test_equal_times_run_in_creation_order_past_nine`. No other test fails because of this bug, and `test_random_streams` does not expose it.
- **Fix:** Put the creation number in the heap entry. The type hint on line 95 changes in the same way.

```diff
-            due, payment_id = heapq.heappop(self._due)
+            due, _, payment_id = heapq.heappop(self._due)
...
-        payment_id = f"payment{len(self._payments) + 1}"
+        number = len(self._payments) + 1
+        payment_id = f"payment{number}"
         self._payments[payment_id] = _Payment(payer, payee, amount)
-        heapq.heappush(self._due, (execute_at, payment_id))
+        heapq.heappush(self._due, (execute_at, number, payment_id))
```

- **Why an LLM makes this mistake:** The id contains the creation number, so it looks like a valid tie-break. Small examples have fewer than ten payments, and there the string order and the number order agree.

**Bug 2:** `BankingSystem.transfer`, line 163. A redirected user can transfer money to itself.

- **What is wrong:** The self-transfer check compares the two id strings. Under `old_ids="redirect"`, two different ids can stand for the same live user. Assumption 2 refuses a transfer from a user to the same user, and assumption 20 says that an old id stands for the merged user in every method. The balance stays the same, but the spending grows, so a user can climb the ranking for free. The history also shows the record twice. `schedule_payment` compares the live accounts and is correct.
- **Minimal input:**

```python
bank = BankingSystem("redirect")
bank.add_user("A")
bank.add_user("B")
bank.deposit("A", 5)
bank.merge_users("A", "B", "C")
bank.transfer("A", "B", 1)
bank.get_ranking()
```

- **Wrong output:** The transfer returns `"SUCCESS"`, and the ranking is `[("C", 1)]`.
- **Right output:** The transfer returns `"FAIL"`, and the ranking is `[("C", 0)]`.
- **Caught by:** `test_redirect` and `test_random_streams`.
- **Fix:**

```diff
-        if from_user == to_user:
-            return FAIL
         payer, payee = self._find(from_user), self._find(to_user)
-        if payer is None or payee is None:
+        if payer is None or payee is None or payer is payee:
             return FAIL
```

- **Why an LLM makes this mistake:** The string check is correct at Level 1, where one id means one user. The redirect rule arrives with the last variant, and the model does not go back to the guards that it wrote for the earlier levels.

**Bug 3:** `BankingSystem.merge_users`, line 250. Every merge copies and sorts the full history of both users.

- **What is wrong:** The results are correct, but the cost is not. One merge costs up to $O(h \log h)$ time, where $h$ is the number of records of both users. A user with a long history that is merged again and again pays this cost each time, so the total is quadratic. The constraints allow $10^5$ operations and a history of similar size, and a merge should only link the two accounts.
- **Minimal input:** This input has about $10^5$ operations.

```python
bank = BankingSystem()
bank.add_user("u0")
bank.add_user("shop")
bank.deposit("u0", 50_000)
for _ in range(50_000):
    bank.transfer("u0", "shop", 1)
for i in range(1, 25_001):
    bank.add_user(f"x{i}")
    bank.merge_users(f"u{i - 1}", f"x{i}", f"u{i}")
```

- **Wrong output:** The stream took about 15 seconds of processor time in one measured run.
- **Right output:** The final state is the same, and the reference solution took less than 0.1 seconds on the same machine.
- **Caught by:** silent: no existing test catches it. `test_long_chain_of_merges` makes 5,000 merges, but its history has only 6 records. `test_hundred_thousand_operations` never merges.
- **Fix:** Link the two parts, and collect the positions only when a history is read.

```diff
     merged_into: "_Account | None" = None
+    parts: tuple["_Account", ...] = ()
...
-            entries=sorted(set(first.entries) | set(second.entries)),
+            parts=(first, second),
...
-        return [self._log[position] for position in user.entries]
+        positions: set[int] = set()
+        stack = [user]
+        while stack:
+            part = stack.pop()
+            positions.update(part.entries)
+            stack.extend(part.parts)
+        return [self._log[position] for position in sorted(positions)]
```

- **Why an LLM makes this mistake:** The line is short, it removes the duplicate record of a shared transfer, and it gives the right answer on every small example. The model checks the result of one merge and does not add up the cost of a long chain of merges.
- **Missing test:** Add this method to `TestValidationAndScale`, and add `import time` at the top of the file. It compares the cost of the same merges with an empty and a long history, so it does not depend on the speed of the machine. It fails on the candidate and passes after the fix.

```python
def test_merge_cost_does_not_grow_with_the_history(self):
    def merge_seconds(records):
        bank = make_bank({"u0": records + 1, "shop": 0})
        for _ in range(records):
            bank.transfer("u0", "shop", 1)
        start = time.process_time()
        for i in range(1, 1_001):
            bank.add_user(f"x{i}")
            bank.merge_users(f"u{i - 1}", f"x{i}", f"u{i}")
        elapsed = time.process_time() - start
        self.assertEqual(len(bank.get_payment_history("u1000")), records)
        return elapsed

    empty = min(merge_seconds(0) for _ in range(3))
    self.assertLess(merge_seconds(50_000), 20 * empty)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output. For Bug 3, a slow input with a cost argument or a measurement counts.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions and the constraints first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
