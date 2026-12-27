# d001 AI review answers

The line numbers refer to the original `ai_candidate.py`. The candidate passes 61 of the 66 existing tests. In the inputs below, every time is on 2026-11-04 and the rate is 30 cents per minute.

## Bug 1

**Bug 1:** `_weighted_time`, line 188. The index `w` moves past every window that the current gap touches, even when the window is still running at the end of the gap. The next gap then never sees that window, so its peak time is paid at the normal rate.

**Input:** The peak window is 17:00 to 19:00, and the call is `dasher_pay(events, peak_windows=windows)`.

| Time | Order | Status |
|---|---|---|
| 17:00 | A | `ACCEPTED` |
| 17:10 | B | `ACCEPTED` |
| 17:20 | A | `FULFILLED` |
| 17:20 | B | `FULFILLED` |

**Wrong output:** 900. The first ten minutes earn 600, and the next ten earn only 300.

**Right output:** 1200. All 20 minutes are inside the window, so each one earns 60 cents.

**Caught by:** `PeakPay.test_three_overlapping_orders_across_an_edge`, `PeakPay.test_one_window_spans_gaps_and_the_next_starts_inside_a_gap`, `StoreWaits.test_wait_at_peak` and `RandomAgainstMinuteLoop.test_random_days`.

**Fix:** Move the index only when the window ends inside the gap.

```diff
             peak += max(overlap, _ZERO)
+            if window_end > gap.stop:
+                break
             w += 1
```

The loop stays linear, because each gap reads at most one window that it does not pass.

**Why an LLM makes this mistake:** The usual two-pointer merge moves an index after each match, and that pattern is very common in training code. It is correct only when one item cannot match twice. Tests with a single order also pass, because one order makes one gap.

## Bug 2

**Bug 2:** `_gaps`, line 158. The last branch closes an order, but it removes the order only from `open_orders`. An order that is canceled during a store wait stays in `waiting_orders` for the rest of the day. `dasher_pay_with_waits` then pays for a wait that is over. It pays for idle time, and it also hides the other open orders.

**Input:** The call is `dasher_pay_with_waits(events)`.

| Time | Order | Status |
|---|---|---|
| 09:00 | A | `ACCEPTED` |
| 09:05 | A | `ARRIVED` |
| 09:10 | A | `CANCELED` |
| 09:20 | B | `ACCEPTED` |
| 09:30 | B | `FULFILLED` |

**Wrong output:** 900. The idle time from 09:10 to 09:20 is paid.

**Right output:** 600. Order A earns 10 minutes and order B earns 10 minutes.

The error can also pay too little. Let A, B and C open at 09:00 while A waits in the store. Then A is canceled at 09:10, and B and C close at 09:20. The candidate returns 600, but the right answer is 900.

**Caught by:** silent: no existing test catches it. `StoreWaits.test_cancel_ends_a_wait` looks close, but it leaves exactly one open order after the cancellation. One stale waiting order and one open order pay the same amount. The random test always picks an order up before it closes, so it never cancels during a wait.

**Fix:** Clear the wait whenever an order closes.

```diff
         else:
             open_orders.discard(event.order_id)
+            waiting_orders.discard(event.order_id)
```

**Missing test:** Add this method to the `StoreWaits` class in `test_solution.py`.

```python
    def test_cancel_during_a_wait_clears_the_wait(self):
        idle = [ev("A", "09:00", OPEN), ev("A", "09:05", "ARRIVED"), ev("A", "09:10", GONE),
                ev("B", "09:20", OPEN), ev("B", "09:30", DONE)]
        self.assertEqual(dasher_pay_with_waits(idle), 20 * 30)
        busy = [ev(o, "09:00", OPEN) for o in "ABC"]
        busy += [ev("A", "09:00", "ARRIVED"), ev("A", "09:10", GONE)]
        busy += [ev(o, "09:20", DONE) for o in "BC"]
        self.assertEqual(dasher_pay_with_waits(busy), (10 + 20) * 30)
```

**Why an LLM makes this mistake:** It writes the normal path first, where `PICKED_UP` always ends a wait. The rule that a waiting order may be canceled sits in a separate transition table. The table allows the step, but the code that updates the sets does not handle its effect.

## Bug 3

**Bug 3:** `pay_all_dashers`, line 329. The same `options` go to every call of `dasher_pay`. If `peak_windows` is an iterator, the first dasher uses it up. Every later dasher sees no windows and gets no peak pay.

**Input:** Order A of dasher `d1` and order B of dasher `d2` are both open from 17:00 to 17:10. The call is `pay_all_dashers(events, peak_windows=iter(windows))`, and the window is 17:00 to 19:00.

**Wrong output:** `{"d1": 600, "d2": 300}`

**Right output:** `{"d1": 600, "d2": 600}`

**Caught by:** `AllDashers.test_every_dasher_gets_peak_pay_from_an_iterator`.

**Fix:** Store the windows in a list once, before the loop over dashers.

```diff
+    options["peak_windows"] = list(options.get("peak_windows", ()))
     return {dasher_id: dasher_pay(events, **options) for dasher_id, events in by_dasher.items()}
```

**Why an LLM makes this mistake:** Passing `**options` through looks complete and short. The type hint says `Iterable`, but the examples use lists, and a list can be read many times. The shared state is therefore easy to miss.

**Scoring:** There are 3 bugs. Give each bug up to 3 points: one for finding it, one for a failing input with the correct expected output, and one for a correct fix. Add 1 point for a test that catches the silent bug, so the maximum is 10.

| Points | Reading |
|---|---|
| 9 to 10 | This is a strong review. The candidate found the silent bug by reading the rules and did not rely on the test run. |
| 6 to 8 | This is a passing review. Both bugs that the tests catch are proved and fixed. |
| 3 to 5 | This is a weak review. The candidate mostly followed the failing tests and explained little. |
| 0 to 2 | Practice the sweep again before you repeat the card. |

Take away 1 point for each correct piece of code that the candidate reports as a bug without a failing input. Restarting with a full rewrite also misses the goal of the round, because the job is to review the code that exists.
