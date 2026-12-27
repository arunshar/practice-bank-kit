# t005 AI review card, answer key

The candidate has 3 planted bugs. Existing tests catch bugs 1 and 2, and bug 3 is silent. The inputs below use the `make_rules` helper from `test_solution.py`.

Six tests fail at the start. Five of them need the fixes for both bug 1 and bug 2, because they check `check_firewall_cidr` and `PreparedFirewall` together. A fix for one bug can therefore leave a test red while its failing line moves.

| Fixed | Tests that still fail |
|---|---|
| nothing | `test_touching_blocks_cover_together`, `test_hidden_deny_has_no_effect`, `test_nested_rules_with_expired_ones_inside`, `test_whole_address_space`, `test_against_brute_force`, `test_many_rules` |
| bug 1 only | the same list without `test_touching_blocks_cover_together` |
| bug 2 only | the same six tests, and every failure now comes from `PreparedFirewall` |
| bug 3 only | the same six tests, with no change |
| bugs 1 and 2 | none, although bug 3 is still there |

**Bug 1:** `_merge_allowed`, line 107, joins touching ranges with the wrong boundary test.

- **What is wrong:** Both ends of a segment are included, so the next touching segment starts at the previous end plus one. The code compares the previous end with the next start directly. That is the rule for half-open ranges, and it is never true here. No ranges are joined, but `_covers` needs one range to hold the whole query. `PreparedFirewall.check_cidr` then denies allowed blocks. Queries for one address are still right.
- **Minimal input:** `PreparedFirewall(make_rules(("ALLOW", "10.0.0.0/32"), ("ALLOW", "10.0.0.1/32"))).check_cidr("10.0.0.0/31")`
- **Wrong output:** `"DENY"`
- **Right output:** `"ALLOW"`
- **Caught by:** `test_touching_blocks_cover_together` fails because of this bug alone. The other five failing tests also reach it.
- **Fix:**

```diff
-        if merged and merged[-1][1] == low:
+        if merged and merged[-1][1] + 1 == low:
```

- **Why an LLM makes this mistake:** Most interval-merging code in its training data uses ranges that share an endpoint. The model repeats that familiar comparison and does not adapt it to integer ranges with both ends included.

**Bug 2:** `check_firewall_cidr`, line 122, returns DENY as soon as any DENY rule overlaps the query.

- **What is wrong:** The early exit ignores the rule order. A DENY rule has no effect on addresses that earlier ALLOW rules already decide. This is assumption 6 in `question.md`. The loop below the early exit already handles DENY segments correctly, so the early exit is not needed.
- **Minimal input:** `check_firewall_cidr(make_rules(("ALLOW", "10.0.0.0/24"), ("DENY", "10.0.0.0/25")), "10.0.0.0/24")`
- **Wrong output:** `"DENY"`
- **Right output:** `"ALLOW"`
- **Caught by:** `test_hidden_deny_has_no_effect`, `test_nested_rules_with_expired_ones_inside`, `test_whole_address_space`, `test_against_brute_force` and `test_many_rules`. All five still fail when this is the only correctness bug left.
- **Fix:**

```diff
-    if any(not is_allow for is_allow, _, _ in clipped):
-        return DENY
     expected = query_start
```

- **Why an LLM makes this mistake:** The sentence "one denied address makes the answer DENY" is in the prompt. The model turns it into "one overlapping DENY rule makes the answer DENY", which sounds the same and looks like a useful shortcut. The base function follows the first-match rule, so the slip in the follow-up is easy to miss.

**Bug 3:** `_decided_segments`, lines 92 and 97, takes quadratic time when many rules overlap.

- **What is wrong:** The sweep rebuilds the whole `active` list for every segment, and then `min(active)` scans it again. With $n$ rules there can be about $2n$ segments and $n$ active rules, so the sweep takes $O(n^2)$ time. The module docstring promises $O(n \log n)$. The answers are correct, and only the time is wrong.
- **Minimal input:** Use 4000 copies of ALLOW `10.0.0.0/8`, followed by 4000 DENY rules for the single addresses `10.0.0.0` to `10.0.15.159`. Build `PreparedFirewall` from them. A small input cannot show this bug, because the result is right for every input.
- **Wrong output:** The build took about 0.33 seconds in one local run. That was about 39 times as long as the same build with the wide rules moved to `11.0.0.0/8`, where they do not overlap the single addresses.
- **Right output:** With the heap, the overlapping build took about 0.008 seconds, and the ratio was about 1.
- **Caught by:** silent: no existing test catches it. `test_many_rules` has more than 16,000 rules, but at most two of them are active at the same time.
- **Fix:** Keep the active positions in a min-heap and remove an expired rule only when it reaches the top. Each rule then enters and leaves the heap at most once.

```diff
+from heapq import heappop, heappush
```

```diff
-        active = [position for position in active if parsed[position][2] >= low]
         while next_rule < len(by_start) and parsed[by_start[next_rule]][1] == low:
-            active.append(by_start[next_rule])
+            heappush(active, by_start[next_rule])
             next_rule += 1
+        while active and parsed[active[0]][2] < low:
+            heappop(active)
         if active:
-            segments.append((low, following - 1, parsed[min(active)][0]))
+            segments.append((low, following - 1, parsed[active[0]][0]))
```

- **Why an LLM makes this mistake:** A list comprehension and `min` are short and clearly correct. The model writes the complexity of the well-known sweep in the docstring, but it does not count the cost of the lines that it wrote inside the loop.
- **Missing test:** Add `import time` at the top of `test_solution.py` and this method to `BlockTests`. It compares two builds with the same number of rules, so it does not depend on the speed of the machine.

```python
def test_build_stays_fast_with_many_overlapping_rules(self):
    def build_seconds(wide):
        rules = make_rules(*[("ALLOW", wide)] * 4000)
        for number in range(4000):
            rules.append({"action": "DENY",
                          "cidr": f"10.0.{number // 256}.{number % 256}"})
        started = time.perf_counter()
        PreparedFirewall(rules)
        return time.perf_counter() - started

    apart = min(build_seconds("11.0.0.0/8") for _ in range(3))
    overlapping = min(build_seconds("10.0.0.0/8") for _ in range(3))
    self.assertLess(overlapping, 8 * apart)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find (1 point):** The candidate names the line and says which rule or promise it breaks.
- **Prove (1 point):** The candidate gives an input with the wrong result and the expected result. For bug 3, a timing comparison or a clear count of the steps is enough.
- **Fix (1 point):** The change is small, the existing tests pass, and nothing else breaks.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate checked the complexity claim and did not stop when the tests passed. |
| 5 to 7 | This is a good review. It usually has both correctness bugs and misses bug 3. |
| 3 to 4 | The candidate found one bug fully, or found two without proof. |
| 0 to 2 | The candidate should practice the boundary cases and the first-match rule again. |

Take away 1 point for each correct line that the candidate reports as a bug and does not withdraw after testing it. Rewriting the whole file earns no Find points unless the candidate also names the bugs.
