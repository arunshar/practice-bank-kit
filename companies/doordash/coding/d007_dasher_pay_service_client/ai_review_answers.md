# d007 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `elapsed_minutes`, line 131. The sweep sets `covered_until = end` for every order. When a short order sits inside a longer one, this moves the covered point backwards. A later order then counts minutes that were already paid.

- **Input:** `elapsed_minutes([(0, 10), (1, 2), (3, 4)])`
- **Wrong output:** `11`
- **Right output:** `10`
- **Caught by:** `test_shapes` (the case "nested, then past the inner end") and `test_random_against_brute_force`.
- **Why an LLM makes this mistake:** Most overlapping intervals in examples end in the same order in which they start, and the short update works for all of them. One nested order also gives the right total. The error needs a third order that starts before the outer order ends.

```diff
-        covered_until = end
+        covered_until = max(covered_until, end)
```

**Bug 2:** `per_order_pay`, line 148. The sort key uses the text of the kind to break ties. The word "ended" sorts before "started", so ends come before starts in the same minute. The question says that a start counts as happening first. A valid order of zero length is therefore rejected, and the endpoint answers 502 for good data.

- **Input:** `per_order_pay([(5, "A", "started"), (5, "A", "ended")], 1)`
- **Wrong output:** `ValueError: order 'A' ended but was not open`
- **Right output:** `Decimal("0")`
- **Caught by:** `test_examples` (the mixed example has a zero-length order), `test_any_input_order_gives_the_same_pay` and `test_random_against_brute_force`.
- **Why an LLM makes this mistake:** Sorting by `(time, kind)` is a common sweep-line pattern, and many problems do want ends first. The model reuses the pattern and does not check which order the strings give.

```diff
-    events = sorted(_validate_activities(activities), key=lambda a: (a[0], a[2]))
+    events = sorted(_validate_activities(activities), key=lambda a: (a[0], a[2] == ORDER_ENDED))
```

**Bug 3:** `PayoutEndpoint.handle`, lines 227 to 239, with the state created in `__init__` on line 211. The endpoint keeps the first amount for each dasher in `self._amounts` and never drops it. The key holds no day and no version of the data. New orders never change the pay, and the next day returns the old amount. The endpoint also answers 200 with an old amount when the upstream is down.

- **Input:** Use one endpoint with a rate of 1. The upstream first returns activity for `[(0, 10)]`. Post for `d1`. The upstream then returns activity for `[(0, 10), (20, 30)]`. Post for `d1` again.
- **Wrong output:** The second response has the amount `"10.00"`.
- **Right output:** The second response has the amount `"20.00"`.
- **Caught by:** silent: no existing test catches it. Every endpoint test that gets a 200 response sends only one request to that endpoint object. The test `test_one_fetch_per_call_and_fresh_data` checks this behavior for `DasherPayClient` only.
- **Why an LLM makes this mistake:** Models often add a cache that nobody asked for, because it looks like a cheap speed gain. They treat the dasher ID as the whole input and forget that the upstream data changes.

Remove the `self._amounts` line from `__init__`, and compute the amount on every request:

```diff
-        self._amounts: Dict[str, str] = {}
...
-        if dasher_id not in self._amounts:
-            try:
-                activities = self._upstream.fetchActivities(dasher_id)
-            except UnknownDasherError:
-                return 404, {"error": "unknown dasher"}
-            except UpstreamError:
-                return 502, {"error": "upstream request failed"}
-            try:
-                amount = round_to_cents(per_order_pay(activities, self._rate))
-            except ValueError:
-                return 502, {"error": "upstream returned invalid data"}
-            self._amounts[dasher_id] = str(amount)
-        return 200, {"dasherId": dasher_id, "amount": self._amounts[dasher_id]}
+        try:
+            activities = self._upstream.fetchActivities(dasher_id)
+        except UnknownDasherError:
+            return 404, {"error": "unknown dasher"}
+        except UpstreamError:
+            return 502, {"error": "upstream request failed"}
+        try:
+            amount = round_to_cents(per_order_pay(activities, self._rate))
+        except ValueError:
+            return 502, {"error": "upstream returned invalid data"}
+        return 200, {"dasherId": dasher_id, "amount": str(amount)}
```

This test method catches the bug. Add it to `EndpointTests`, which already has the names it uses:

```python
def test_endpoint_reads_fresh_activity_on_every_request(self):
    upstream = FakeOrders(to_activities([(0, 10)]))
    endpoint = PayoutEndpoint(upstream, 1)
    first = endpoint.handle("POST", "/payout", self.BODY)
    self.assertEqual(first[1]["amount"], "10.00")
    upstream.result = to_activities([(0, 10), (20, 30)])
    second = endpoint.handle("POST", "/payout", self.BODY)
    self.assertEqual(second[1]["amount"], "20.00")
    upstream.result = UpstreamError("down")
    self.assert_error(endpoint.handle("POST", "/payout", self.BODY), 502)
    self.assertEqual(upstream.calls, ["d1", "d1", "d1"])
```

If the interviewer wants a cache, the key needs the dasher, the day and the version of the pay rule. The current day also needs a short lifetime. Follow-up 5 in `solution.md` covers this.

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a small failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.

A score of 8 or 9 is strong. A score of 6 or 7 passes, and it usually means that the silent bug was missed or not proved. A score of 5 or less means that you should repeat the card. Take away 1 point for each reported bug that is not real, because a false report costs a teammate time. The missing test for Bug 3 is the main sign of a strong review, because the test run alone never shows that bug.
