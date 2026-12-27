# w002 AI review answers

The candidate has 3 planted bugs. The existing tests catch 2 of them, and 1 is silent. As shipped, the candidate passes 60 of 66 tests.

**Bug 1:** `ObjectTracker.getHistory`, line 130, orders equal timestamps wrongly.

- **What is wrong:** The sort key is the timestamp alone. Python's sort is stable, so ties keep their order in the list. That order is no longer arrival order after `addLink` has appended the shorter list to the longer one. Each entry already holds an arrival number, but the sort ignores it.
- **Minimal input:** Add `(A, a, 5, first)`, `(B, b, 5, second)` and `(B, b, 5, third)`. Then call `addLink("a", "b")` and `getHistory("A", "a")`.
- **Wrong output:** `second, third, first`
- **Right output:** `first, second, third`
- **Caught by:** Five tests in `TestObjectTracker` fail because of this bug. The most direct one is `test_ties_keep_arrival_order_when_second_side_is_longer`. The others are `test_ties_keep_arrival_order_when_sides_alternate`, `test_int_and_float_times_that_are_equal_count_as_a_tie`, `test_side_with_more_ids_has_fewer_records` and `test_random_operations_match_brute_force`.
- **Why an LLM makes this mistake:** "The sort is stable, so ties keep arrival order" is true for a list that is only appended to. The model repeats that familiar fact and does not check that merging the lists breaks its condition.

```diff
-        return [obs for _, _, obs in sorted(entries, key=itemgetter(0))]
+        return [obs for _, _, obs in sorted(entries)]
```

The arrival numbers are unique, so the tuple comparison never reaches the record. The import of `itemgetter` can then be removed.

**Bug 2:** `OneToOneObjectTracker.addLink`, line 207, checks the one-to-one rule on the A side only.

- **What is wrong:** The code rejects a second partner for an A ID, but it accepts a second partner for a B ID. It then overwrites the partner of the B ID. The two dict directions disagree after that, so two IDs that were linked return different histories.
- **Minimal input:** Call `addLink("a1", "b1")` and then `addLink("a2", "b1")`.
- **Wrong output:** The second call returns without an error.
- **Right output:** The second call raises `ValueError` and changes nothing.
- **Visible damage:** Add `(A, a1, 1, x)` and `(B, b1, 2, y)` before the two links. After them, `getHistory("A", "a1")` returns `x, y`, but `getHistory("B", "b1")` returns only `y`. Both calls must return `x, y`.
- **Caught by:** `TestOneToOneObjectTracker.test_conflicting_links_raise_and_change_nothing`. The random one-to-one test does not catch it, because that test never sends a conflicting link.
- **Why an LLM makes this mistake:** The method reads naturally from the A side, because `a_id` is the first argument. The model writes one guard, sees that it covers "already linked", and does not repeat it for the other direction.

```diff
-        if self._partner.get(a_key, b_key) != b_key:
-            raise ValueError(f"{a_id!r} is already linked to {self._partner[a_key][1]!r}")
+        if self._partner.get(a_key, b_key) != b_key or self._partner.get(b_key, a_key) != a_key:
+            raise ValueError(f"link {a_id!r} to {b_id!r} conflicts with an earlier link")
```

The message must change too. The old message reads `self._partner[a_key]`, which does not exist when only the B side conflicts.

**Bug 3:** `build_histories`, line 188, converts each timestamp to `float` before it sorts.

- **What is wrong:** A `float` holds every integer exactly only up to $2^{53}$. Larger integers get rounded, so two different timestamps can become equal. The stable sort then leaves them in input order, which can be the wrong time order. Nanosecond timestamps since 1970 are about $1.7 \times 10^{18}$, so this can happen with real data.
- **Minimal input:** Use the link `("a", "b")` and two records in this order: `(A, a, 1700000000000000001, later)` and `(B, b, 1700000000000000000, earlier)`.
- **Wrong output:** `later, earlier`
- **Right output:** `earlier, later`
- **Second symptom:** A valid integer such as `10 ** 400` raises `OverflowError`.
- **Caught by:** silent: no existing test catches it. `test_very_large_integer_timestamp` covers the three tracker classes, but no test gives `build_histories` a large integer.
- **Why an LLM makes this mistake:** The type is `int | float`, so converting everything to one type looks like careful cleanup. Python already compares an `int` with a `float` exactly, so the conversion only loses information.

```diff
-    for obs in sorted(records, key=lambda o: float(o.timestamp)):
+    for obs in sorted(records, key=lambda o: o.timestamp):
```

This test method catches the bug. Add it to `TestBuildHistories` in your own copy of the tests:

```python
    def test_large_integer_timestamps_are_compared_exactly(self):
        base = 1_700_000_000_000_000_000  # nanoseconds
        records = [ob("A", "a", base + 1, "later"), ob("B", "b", base, "earlier")]
        got = build_histories([("a", "b")], records)
        self.assertEqual(tags(got[("A", "a")]), ["earlier", "later"])
        self.assertEqual(tags(got[("B", "b")]), ["earlier", "later"])
        far = build_histories([], [ob("A", "a", 10 ** 400, "far"), ob("A", "a", 1.5, "near")])
        self.assertEqual(tags(far[("A", "a")]), ["near", "far"])
```

**What is not a bug:** `FastQueryObjectTracker.addLink` reads the whole merged list on every link. The reference solution does the same and names it as the known weak case of that variant. Raising it as a trade-off is a good comment, but it does not count as a planted bug.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** You named the function and explained the fault.
- **1 point:** You gave a failing input with both the wrong output and the right output.
- **1 point:** You gave a correct fix that breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a solid result. You handled both bugs that the tests show, and you may have seen part of the third. |
| 3 to 5 | You relied on the failing tests. Practice reading each line against the assumptions in `question.md`. |
| 0 to 2 | Work through `solution.md` again and then retry this card. |

Take off 1 point for each reported bug that you could not back with a failing input. Note it as a good sign if you proposed the missing test for large timestamps without being asked.
