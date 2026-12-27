# o003 AI review answers

Open this file only after you finish the card. Line numbers refer to the original `ai_candidate.py`. Each wrong output below comes from running that file.

**Bug 1:** `_account_at`, line 135. The replay drops every grant that has already ended at the query time.

- **What is wrong:** A grant that is dead at the query time may have paid for earlier usage. Without it, a longer grant pays instead, or the usage turns into debt. Expiry must be checked at each event's own time, and `Account.apply` already does that. `GPUCredit`, `CallOrderGPUCredit` and `GrantLedger` share this function, so all three are wrong.
- **Minimal input:** `add_credit('a', 5, 0, 10)`, `add_credit('b', 5, 1, 100)`, `subtract(4, 5)`, then `get_balance(20)` on a `GPUCredit`.
- **Wrong output:** 1
- **Right output:** 5
- **Caught by:** `EdgeCases.test_grant_expired_by_the_query_still_paid` is the most direct test. Ten other tests also fail because of this bug, including `SourceExamples.test_soonest_expiry_pays_first`, `Variants.test_base_form` and `Randomized.test_small_histories_match_brute_force`.
- **Fix:**

```diff
-    relevant = [e for e in events if e.time <= now and (e.kind == USAGE or e.end >= now)]
+    relevant = [e for e in events if e.time <= now]
```

- **Why an LLM makes this mistake:** "Ignore expired grants" is true for the final sum, and it looks like a harmless filter that saves work. The model applies the rule before the replay, where it changes who pays.

**Bug 2:** `HistoryGPUCredit._invalidate`, line 281. A cached answer at the event's own time is kept.

- **What is wrong:** A query at time `t` includes the events at time `t`, so a new event at `t` makes the cached answer at `t` stale. `bisect_right` starts the deletion after `t`. The deletion must include `t`.
- **Minimal input:** `add_credit('a', 5, 0, 10)`, `get_balance(3)`, `subtract(2, 3)`, then `get_balance(3)` on a `HistoryGPUCredit`.
- **Wrong output:** 5
- **Right output:** 3
- **Caught by:** `EdgeCases.test_late_events_change_answers_already_given`, `EdgeCases.test_late_event_at_a_saved_state_boundary` and `Randomized.test_long_history_with_queries_between_late_events`.
- **Fix:**

```diff
-        first = bisect_right(self._cached_times, time)
+        first = bisect_left(self._cached_times, time)
```

- **Why an LLM makes this mistake:** The same class correctly uses `bisect_right` to insert an event in the log, so the model repeats it. The phrase "later answers" also suggests a strict comparison, but the closed end in the rules needs an inclusive one.

**Bug 3:** `GrantLedger.create_grant`, line 200. The grant gets a start time of 0, although the base form has no start time.

- **What is wrong:** A base-form grant is usable at every time up to `expire_at`, and assumption 8 in `question.md` allows negative times. With a start time of 0, the grant is missing from every query before 0. Usage before 0 also becomes debt until time 0.
- **Minimal input:** `create_grant(5, 10)`, then `get_balance(-1)` on a `GrantLedger`.
- **Wrong output:** 0
- **Right output:** 5
- **Caught by:** silent: no existing test catches it. The base-form tests use only times of 0 or more.
- **Fix:**

```diff
-        self._events.append(Event(0, GRANT, expire_at, amount))
+        self._events.append(Event(-math.inf, GRANT, expire_at, amount))
```

- **Why an LLM makes this mistake:** Zero is the usual "start of time" in example data, and all the examples in the prompt use positive times. The model does not check its placeholder value against the rule that times may be negative.
- **Missing test:** Add this method to the `Variants` class.

```python
def test_base_form_grant_has_no_start_time(self):
    ledger = GrantLedger()
    ledger.create_grant(5, 10)
    self.assertEqual(ledger.get_balance(-1), 5)
    ledger.subtract(2, -3)
    self.assertEqual(ledger.get_balance(-4), 5)
    self.assertEqual(ledger.get_balance(-3), 3)
    self.assertEqual(ledger.get_balance(10), 3)
    self.assertEqual(ledger.get_balance(11), 0)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | You found all three bugs, including the silent one. This is a strong result. |
| 5 to 7 | You fixed what the tests reported. Next time, check each assumption in the question against the code. |
| 0 to 4 | Repeat the card after you study `solution.md`, and start with the rule for expiry during a replay. |

Take off 1 point for each false alarm that you defended as a bug. All 27 existing tests pass after the fixes to bugs 1 and 2, so a green run does not prove that the review is complete.
