# i005 AI review answers

Do not read this file before you finish the card. The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the committed `ai_candidate.py`.

**Bug 1:** `ElevatorDispatcher._idle_candidates`, line 310, breaks a tie the wrong way.

- **What is wrong:** The idle list is sorted by `(floor, car)`. The entry just before `split` is on the closest floor below the passenger. When several idle cars share that floor, this entry is the one with the highest index. The tie rule asks for the lowest index. The side above the passenger is correct, because `bisect_left` already lands on the first car of its floor.
- **Minimal input:** `ElevatorDispatcher([3, 3]).request(5, "up", 0)`
- **Wrong output:** `1`
- **Right output:** `0`
- **Caught by:** `TimedTest.test_ties` catches it. `TimedTest.test_random`, `TimedTest.test_dispatcher_with_negative_floors_and_shared_floors` and `TimedTest.test_dispatcher_agrees_on_a_larger_fleet` catch it too.
- **Fix:**

```diff
-            level, car = self._idle[split - 1]
+            level = self._idle[split - 1][0]
+            car = self._idle[bisect_left(self._idle, (level, -1))][1]
```

- **Why an LLM makes this mistake:** "Check the two neighbors of the insertion point" is a very common pattern, and it is right when all keys differ. The code looks symmetric, so the duplicate floors on one side are easy to miss.

**Bug 2:** `_Elevator.assign`, line 117, ignores the destination when a moving car takes a call.

- **What is wrong:** A moving car extends its run only to the pickup. It must run to the destination of the new rider. The car stops too early, becomes idle too early and then takes calls that it may not take. Variant 1 hides the bug, because there the pickup is also the destination.
- **Minimal input:** `last_server_overlapping([(1, 3)], [(2, 6, 0), (2, 1, 3)])`
- **Wrong output:** `0`, because the car stopped on floor 3 at time 2 and counts as idle.
- **Right output:** `-1`, because the car is on floor 4 at time 3 and still goes up to floor 6.
- **Caught by:** Only `OverlappingTest.test_random` catches it. The hand-written examples in that class all pass, so a small direct test like the input above is worth adding.
- **Fix:**

```diff
-            self.route[0] = extend(self.route[0], pickup)
+            self.route[0] = extend(self.route[0], destination)
```

- **Why an LLM makes this mistake:** The line is correct for the first timed variant, where a request holds only a pickup. An LLM often reuses such a line for the follow-up and adds the new field only to the branch that it rewrites, which is the idle branch here.

**Bug 3:** `ElevatorDispatcher._arrivals`, line 256, is one list that all dispatchers share.

- **What is wrong:** The heap is a class attribute with a mutable value, and `__init__` never makes a new one. Every dispatcher pushes to the same heap and pops from it. A dispatcher with a later clock can pop and drop an arrival that belongs to another dispatcher. The other car then never becomes idle. The neighbor `_now` is safe, because `self._now = time` creates an instance attribute, but `heappush` changes the shared list in place. The heap also keeps old entries after a dispatcher is gone, so memory grows.
- **Minimal input:** Two dispatchers are in use at the same time.

```python
a = ElevatorDispatcher([1])
b = ElevatorDispatcher([1])
a.request(5, "up", 0)      # 0 in both versions
b.request(1, "up", 100)    # 0 in both versions, but it drops the arrival of a
a.request(3, "down", 10)
```

- **Wrong output:** The last call returns `-1`, because car 0 of `a` still counts as rising.
- **Right output:** The last call returns `0`, because car 0 of `a` has been idle on floor 5 since time 4.
- **Caught by:** silent: no existing test catches it. The tests finish with one dispatcher before they use the next one. Leftover entries do no harm then, because the check for outdated entries skips them.
- **Fix:**

```diff
     _now: int = 0
-    _arrivals: list[tuple[int, int]] = []

     def __init__(self, start_floors: Sequence[int]) -> None:
         """Place idle cars on start_floors at time 0."""
+        self._arrivals: list[tuple[int, int]] = []
```

- **Missing test:** Add this method to `TimedTest`.

```python
    def test_two_dispatchers_do_not_share_state(self):
        first = ElevatorDispatcher([1])
        second = ElevatorDispatcher([1])
        self.assertEqual(first.request(5, "up", 0), 0)
        self.assertEqual(second.request(1, "up", 100), 0)
        # Car 0 of the first dispatcher has been idle on floor 5 since time 4.
        self.assertEqual(first.request(3, "down", 10), 0)
```

- **Why an LLM makes this mistake:** Typed class-level defaults are normal in a dataclass, and this file uses dataclasses elsewhere. A dataclass rejects a plain list default with an error. A normal class accepts it without a warning.

**Scoring:** Give up to three points for each of the 3 bugs, so the total is 9. One point is for the right line and the broken rule. One point is for a failing input with the wrong and the right output. One point is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found the silent bug and proved it with two live dispatchers.
- **5 to 7 points:** This is a solid result. You probably fixed the two bugs that the tests show, and you stopped when the run was green.
- **0 to 4 points:** Practice this card again. Start from the rules in `question.md`, and check each one against the code by hand.

Take one point off for each false alarm that you defend without a failing input. Also take one point off if a fix rewrites a part that was correct.
