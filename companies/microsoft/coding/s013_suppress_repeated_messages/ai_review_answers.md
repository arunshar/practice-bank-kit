# s013 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `accept_messages` | 47 | yes |
| 2 | `accept_messages_with_refresh` | 72 | yes |
| 3 | `MessageGate.allow` | 101 to 104 | no |

**Bug 1:** `accept_messages`, line 47, treats a stored time of 0 as if the text had never been accepted.

- **What is wrong:** The test `if last and ...` is false when `last` is `None`, and it is also false when `last` is 0. A timestamp of 0 is legal, so an acceptance at time 0 is a real one. The code forgets it and accepts the next copy of the text.
- **Minimal input:** `accept_messages([0, 9], ["a", "a"], 10)` returns `[True, True]`, and the right output is `[True, False]`. The source example starts at time 1, so it hides the bug.
- **Caught by:** `test_repeat_every_k_minus_one`, `test_boundary_on_each_side`, `test_largest_values`, `test_non_ascii_texts_are_not_normalized`, `test_interleaved_texts_expire_on_their_own`, `test_full_size_input`, `test_blocked_boundary` and `test_against_brute_force`. The last two also fail because of Bug 2, so they stay red until both are fixed.
- **Fix:**

```diff
-        if last and t - last < min_gap:
+        if last is not None and t - last < min_gap:
```

- **Why an LLM makes this mistake:** `value = d.get(key)` followed by `if value` is a very common Python pattern, and it is safe when the stored values are never falsy. The model copies the pattern and does not check whether 0 is a legal value.

**Bug 2:** `accept_messages_with_refresh`, line 72, ignores the option `block_at_k`.

- **What is wrong:** The function accepts the argument, and its docstring says that the option matches `accept_messages`. The body always compares the gap with `k`, so a gap of exactly `k` seconds is accepted even with `block_at_k=True`. Variant 2 in `question.md` says that the option works with either function.
- **Minimal input:** `accept_messages_with_refresh([0, 10], ["a", "a"], 10, block_at_k=True)` returns `[True, True]`, and the right output is `[True, False]`.
- **Caught by:** `test_blocked_boundary` and `test_against_brute_force`. Both tests also fail because of Bug 1. After Bug 1 is fixed, they are the only two that still fail.
- **Fix:**

```diff
     _validate(timestamps, messages, k)
+    min_gap = k + 1 if block_at_k else k
     last_seen: Dict[str, int] = {}
     decisions: List[bool] = []
     for t, text in zip(timestamps, messages):
-        in_window = text in last_seen and t - last_seen[text] < k
+        in_window = text in last_seen and t - last_seen[text] < min_gap
```

- **Why an LLM makes this mistake:** The model writes the second function by copying the signature of the first, and then it concentrates on the refresh rule. Python gives no warning about an unused argument, and the docstring makes the option look finished.

**Bug 3:** `MessageGate.allow`, lines 101 to 104, moves the clock forward only when a message is accepted.

- **What is wrong:** A suppressed message returns on line 102, before line 104 stores its timestamp in `_latest`. The gate then compares later timestamps with the last accepted time. The docstring and the assumptions in `question.md` say that a timestamp lower than that of any earlier call raises `ValueError`, and a suppressed call is still a call.
- **Minimal input:** Take `gate = MessageGate(10)`, and call `gate.allow(0, "a")`, `gate.allow(5, "a")` and `gate.allow(3, "b")`. The third call returns `True`. The right result is a `ValueError`, because time went back from 5 to 3.
- **Caught by:** silent: no existing test catches it. `test_error_changes_nothing` goes back in time only after an accepted call. Every other stream in the tests that has a suppressed message is already in time order.
- **Fix:** Store the time as soon as the check passes.

```diff
         if timestamp < self._latest:
             raise ValueError("timestamps must be non-negative and never decrease")
+        self._latest = timestamp
         self._evict_expired(timestamp)
         if text in self._active:
             return False
         self._active[text] = timestamp
-        self._latest = timestamp
         return True
```

- **Why an LLM makes this mistake:** The base rule says that a suppressed message changes nothing, and the model applies that rule to all of the state. The rule covers only the window of a text, and the clock is separate. Grouping both writes at the end of the method also looks tidy.
- **Missing test:** Add this method to `TestGate` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_suppressed_call_still_moves_the_clock(self):
        gate = MessageGate(10)
        self.assertTrue(gate.allow(0, "a"))
        self.assertFalse(gate.allow(5, "a"))
        with self.assertRaises(ValueError):
            gate.allow(3, "b")
        self.assertEqual(gate.remembered_texts(), 1)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `min_gap = k + 1` looks like an off-by-one error. It is right, because the times are integers, so a gap of at most `k` is the same as a gap below `k + 1`.
- `accept_messages_with_refresh` writes `last_seen[text]` for suppressed messages too. That is right, because every arrival restarts the window in this variant.
- `_evict_expired` contains a loop inside each call. That is right, because each entry is added once and removed once, so the cost is $O(1)$ amortized.
- `_evict_expired` stops at the first live entry. That is right, because entries are added in time order and a text that is present is never added again.
- `allow` does not compare the gap for `text`. That is right, because eviction has already removed every text whose window has ended.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. For Bug 3, the proof is a sequence of calls. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate checked the state of the gate as well as the returned values.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice checking each function against the assumptions before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
