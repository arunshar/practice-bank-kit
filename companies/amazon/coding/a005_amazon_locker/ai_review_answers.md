# a005 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

The snippets use this setup:

```python
S, L = Size.SMALL, Size.LARGE

def pkg(name, size=S, recipient="ann"):
    return Package(name, size, recipient)
```

**Bug 1:** `_FreePool.release`, line 159, puts a freed compartment at the back of the queue.

**What is wrong:** The rule says that the earliest compartment in the constructor list wins a tie. The pool keeps a `deque` for each size. The first claims are in list order, but `release` appends to the end, so later claims follow the order of release. All the systems use this pool, so all of them can break the rule.

**Minimal input:**

```python
site = LockerSystem([("z", S), ("b", S)], 100)
code = site.deposit(pkg("A"), 0).code      # A goes to z
site.pick_up(code, 1)                      # z is free again
site.deposit(pkg("B"), 2).compartment_id
```

- **Wrong output:** `"b"`
- **Right output:** `"z"`

**Caught by:** `test_tie_goes_to_earliest_listed`, `test_workflow_invariants`, and all four kinds in `test_all_variants`.

**Fix:** Keep a min-heap of list positions for each size. Claim and release then cost O(log C).

```diff
+import heapq
...
-        self._free: Dict[Size, Deque[str]] = {size: deque() for size in Size}
+        self._free: Dict[Size, List[Tuple[int, str]]] = {size: [] for size in Size}
...
-            self._free[size].append(compartment_id)
+            self._free[size].append((rank, compartment_id))
...
-                return available.popleft()
+                return heapq.heappop(available)[1]
...
-        self._free[self.size_of[compartment_id]].append(compartment_id)
+        heapq.heappush(
+            self._free[self.size_of[compartment_id]], (self.rank[compartment_id], compartment_id)
+        )
```

The appends in the constructor are safe, because the positions only grow and a sorted list is a valid heap. Update the class docstring too, because it still promises O(1) claim and release.

**Why an LLM makes this mistake:** A queue for each size is the common textbook answer for a locker, and its O(1) cost looks like an improvement. The order is correct until the first compartment comes back, so a short trace of deposits does not show the bug.

**Bug 2:** `SharedLockerSystem._can_join`, line 405, tests for a reported package when the rule is about an expired one.

**What is wrong:** Nothing may join a compartment that holds an expired package. The code checks `self._overdue`, and only `mark_overdue` fills that set. A package that has expired but was not reported yet does not block the join. The new code then opens a door that should wait for staff.

**Minimal input:**

```python
site = SharedLockerSystem([("L1", L), ("L2", L)], 10, 3)
site.deposit(pkg("A"), 0)                  # A is in L1 and expires at 10
site.deposit(pkg("B"), 10).compartment_id  # mark_overdue has not run
```

- **Wrong output:** `"L1"`
- **Right output:** `"L2"`

**Caught by:** `test_nothing_joins_an_expired_package`, in the pass where `report_first` is false, and the `shared` kind in `test_all_variants`. The `shared` kind also fails because of Bug 1, so it becomes green only after both fixes.

**Fix:** Compare the expiry times with the site clock.

```diff
-        return len(codes) < self._limit and codes.isdisjoint(self._overdue)
+        return len(codes) < self._limit and all(
+            self._site.last_now < self._by_code[code].expires_at for code in codes
+        )
```

**Why an LLM makes this mistake:** The class already has a set named `_overdue`, and the one-line set test reads well. The words "overdue" and "expired" sound the same, but here one is a report and the other is a fact about time. The code is correct only if `mark_overdue` runs just before every deposit.

**Bug 3:** `LockerWorkflow.reserve`, lines 658 and 677, compares only the package id when a request is repeated.

**What is wrong:** The same request id with different arguments must raise `ValueError`. The candidate stores and compares `package.package_id`, so it ignores a changed size, recipient or VIP flag. The caller gets the old reservation back and believes that the new request was accepted.

**Minimal input:**

```python
flow = LockerWorkflow([("S1", S), ("L1", L)], 10, 100, lambda c, o: DoorResult.OPENED)
flow.reserve(pkg("A"), "r", 0)
flow.reserve(pkg("A", L), "r", 1)
```

- **Wrong output:** The second call returns the reservation for `S1`, which is a Small compartment for a Large package.
- **Right output:** The second call raises `ValueError`.

**Caught by:** silent: no existing test catches it. `test_reserve_retry_and_conflict` repeats the request id with a different package id only.

**Fix:** Store and compare the whole package. `Package` is a frozen dataclass, so `!=` compares every field.

```diff
-            known = self._replay("reserve", request_id, package.package_id)
+            known = self._replay("reserve", request_id, package)
...
-            self._requests[("reserve", request_id)] = (
-                package.package_id,
-                reservation.reservation_id,
-            )
+            self._requests[("reserve", request_id)] = (package, reservation.reservation_id)
```

**Why an LLM makes this mistake:** An id looks like a complete name for an object, so it seems to be a natural key. The usual retry test sends either the same request or a different package, and both of those cases work.

**Missing test:** Add this method to `WorkflowTests`. It passes on the reference solution and fails on the candidate.

```python
def test_reserve_retry_must_match_the_whole_package(self):
    flow = self.make([("S1", S), ("L1", L)])
    first = flow.reserve(pkg("A"), "r", 0)
    for changed in (pkg("A", L), pkg("A", S, "bob"), pkg("A", S, "ann", True)):
        with self.subTest(p=changed), self.assertRaises(ValueError):
            flow.reserve(changed, "r", 1)
    self.assertEqual(flow.reserve(pkg("A"), "r", 1), first)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find (1 point):** You name the function and the rule that it breaks.
- **Prove (1 point):** You give a failing input with the wrong output and the right output.
- **Fix (1 point):** Your change is correct and does not break another test.

| Total | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled the two bugs that the tests show. |
| 0 to 4 | Practice again. Read each rule in question.md and find the line that enforces it. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. A green test run is not enough for a full score, because Bug 3 stays after the tests pass.
