# i002 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

In the examples below, `bill(payer, amount, *payees)` is the helper from `test_solution.py`.

## Bug 1

**Bug 1:** `_split`, line 118, gives the whole remainder to the first payee.

**What is wrong:** The rule says that the first `amount % len(payees)` people each pay one unit more. The code adds all the spare units to one person. The shares still add up to the amount, so the balances still sum to zero and the error is easy to miss. The result is right whenever the remainder is 0 or 1, so every bill with one or two payees is correct.

**Minimal input:** `net_balances([bill("Ann", 2, "Ben", "Cal", "Dee")])`

- The wrong output is `{"Ann": 2, "Ben": -2, "Cal": 0, "Dee": 0}`.
- The right output is `{"Ann": 2, "Ben": -1, "Cal": -1, "Dee": 0}`.

**Caught by:** `BalanceTest.test_uneven_split_charges_the_first_payees` catches it on the bill of 101, and the bill of 100 passes. The random tests that compare with `slow_balances` also fail. They are `test_random_against_unit_by_unit`, `test_random_length_bounds`, `test_random_against_payback_search`, `test_random_against_group_search` and `test_random_matches_the_functions`.

**Fix:**

```diff
-    shares = [share] * count
-    shares[0] += remainder
-    return shares
+    return [share + 1] * remainder + [share] * (count - remainder)
```

**Why an LLM makes this mistake:** "Give the remainder to the first person" is a very common pattern in bill-splitting code. It keeps the total correct, so it looks finished, and the usual example of 100 split three ways cannot tell the two rules apart.

## Bug 2

**Bug 2:** `_apply`, line 98, changes the balances before it has checked every payee.

**What is wrong:** The payer is credited first, and the payee names are checked inside the loop that charges them. A repeated or invalid payee raises `ValueError` after part of the bill was applied. `net_balances` hides this because it throws its dictionary away on an error. `ExpenseGroup.record` works on the live dictionary, so a failed call leaves the group corrupted. Its balances no longer sum to zero, and a later `settle()` returns wrong paybacks.

**Minimal input:**

```python
group = ExpenseGroup()
group.record("Ann", 5, ["Ben"])
try:
    group.record("Ann", 6, ["Ben", "Ben"])
except ValueError:
    pass
group.balances()
```

- The wrong output is `{"Ann": 11, "Ben": -8}`.
- The right output is `{"Ann": 5, "Ben": -5}`.

**Caught by:** `BadInputTest.test_failed_record_changes_nothing` catches it.

**Fix:** Check everything first, and change the balances only after the last check.

```diff
-    balances[payer] = balances.get(payer, 0) + amount
     seen: Set[str] = set()
-    for payee, share in zip(payees, _split(amount, len(payees))):
+    for payee in payees:
         _check_name(payee)
         if payee in seen:
             raise ValueError(f"payees must not repeat: {payees!r}")
         seen.add(payee)
+
+    balances[payer] = balances.get(payer, 0) + amount
+    for payee, share in zip(payees, _split(amount, len(payees))):
         balances[payee] = balances.get(payee, 0) - share
```

**Why an LLM makes this mistake:** One loop that checks and applies looks shorter and cleaner. The helper is safe for the stateless function, which the model writes first. The class then reuses the helper, and nobody asks again what happens when the call fails halfway.

## Bug 3

**Bug 3:** `settle_minimum`, line 54, takes the smallest zero-sum group each time, and this greedy choice does not always give the shortest list.

**What is wrong:** The shortest list needs the largest possible number of zero-sum groups. A small group can use up people from several other groups and leave a remainder that no longer splits. The returned paybacks still settle everyone, so only their count is wrong.

**Minimal input:** `settle_minimum(bills_for([1, 2, -3, 10, -11, 20, -22, 100, -97]))`, where `bills_for` is the helper from `test_solution.py`.

- The wrong output has 7 paybacks. The code takes {1, 2, -3} first, and the other six people form only one group.
- The right output has 6 paybacks. The best split is {1, 10, -11}, {2, 20, -22} and {-3, 100, -97}.

**Caught by:** silent: no existing test catches it. The tests that check the exact minimum on random groups use at most 8 people, and the greedy choice is always right there. Taking a pair that cancels is always safe. Without such a pair, every group has at least 3 people, so 8 people form at most 2 groups, and the greedy choice also finds 2. Nine people is therefore the smallest size that can fail. `test_random_length_bounds` reaches 9 people, but it checks only loose bounds.

**A test that catches it:** Add this method to `MinimumTest`.

```python
def test_small_group_that_blocks_a_better_split(self):
    # {1, 2, -3} sums to zero, but using it leaves only one more group.
    self.check(bills_for([1, 2, -3, 10, -11, 20, -22, 100, -97]), 6)
```

**Fix:** Replace the greedy loop with the subset table. `best[mask]` holds the largest number of zero-sum groups for each subset, and a walk back through the table recovers them. Copy `_group_table` from `solution.py`, import `Tuple`, and delete `_smallest_zero_sum_group` with its import. The table takes $O(n 2^n)$ time for $n$ unsettled people, which is small for 16 people.

```diff
+    people = list(remaining)
+    values = [remaining[person] for person in people]
+    sums, best = _group_table(values)
     paybacks: List[Transaction] = []
-    while remaining:
-        group = _smallest_zero_sum_group(remaining)
-        paybacks.extend(_pair_off(group))
-        for person in group:
-            del remaining[person]
+    group: Dict[str, int] = {}
+    mask = len(best) - 1
+    while mask:
+        closes_group = 1 if sums[mask] == 0 else 0
+        for i, person in enumerate(people):
+            bit = 1 << i
+            if mask & bit and best[mask ^ bit] + closes_group == best[mask]:
+                group[person] = values[i]
+                mask ^= bit
+                break
+        if sums[mask] == 0:
+            paybacks.extend(_pair_off(group))
+            group = {}
     return paybacks
```

**Why an LLM makes this mistake:** The docstring states a true fact, which is that more groups mean fewer paybacks. Taking the smallest group first then sounds like it must follow. The code already searches all combinations, so it looks exhaustive, but it is exhaustive only within one step.

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the bug and the line.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate found the silent bug and proved it. |
| 6 to 7 | This is a solid review. The candidate handled both tested bugs, or found all three with one weak proof or fix. |
| 3 to 5 | This is a partial review. The candidate followed the failing tests but did not question the rest. |
| 0 to 2 | Repeat the card after you review the Assumptions section of `question.md`. |

Take off 1 point for each reported bug that is not real and that the candidate still defends after testing it. For Bug 3, a clear counterexample and a correct description of the subset table earn the fix point even if the code is unfinished at 30 minutes.
