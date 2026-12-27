# l015 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 29 of the 33 tests. The four failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `MeetingCalendar.add`, line 160, does not join a block that starts exactly when the new meeting ends.

- **What is wrong:** `bisect_left(self._starts, end)` stops before a block whose start equals `end`. The rule for `busy_blocks()` says that touching meetings are joined. The line above handles a touch on the left side correctly, so only the right side fails. The methods `book` and `reserve` call `add`, and `ThreadSafeCalendar` uses it too, so all of them leave split blocks behind.
- **Minimal input:** Build `c = MeetingCalendar([(5, 10)])`, run `c.add(0, 5)`, then call `c.busy_blocks()`.
- **Wrong output:** `[(0, 5), (5, 10)]`
- **Right output:** `[(0, 10)]`
- **Caught by:** `TestMeetingCalendar.test_book_in_turn`, `TestMeetingCalendar.test_reserve` and `TestMeetingCalendar.test_random_calls_against_brute`
- **Fix:**

```diff
-        hi = bisect_left(self._starts, end)
+        hi = bisect_right(self._starts, end)
```

- **Why an LLM makes this mistake:** Meetings are half-open, so touching meetings do not overlap, and `bisect_left` is the right call for finding overlaps. Joining blocks needs the other rule, which includes a touch. Two matching `bisect_left` calls also look tidy, so the difference is easy to miss.

**Bug 2:** `ThreadSafeCalendar.book`, lines 207 to 209, searches and writes under two separate lock holds.

- **What is wrong:** `self.earliest_start` takes the lock and releases it, and then `self.add` takes it again. Another thread can take the slot in between. Each call on `ThreadSafeCalendar` must be atomic, and this one is not. The method `add` accepts overlaps, so the double booking raises no error.
- **Minimal input:** Start with an empty `ThreadSafeCalendar`. Threads A and B both call `book(0, 30)`, in this order: A searches, B searches, A adds, B adds.
- **Wrong output:** Both calls return `0`.
- **Right output:** One call returns `0` and the other returns `30`.
- **Caught by:** `TestThreads.test_no_double_booking`. This test depends on thread timing, so a pass on one run does not prove that the code is safe.
- **Fix:** Change `ThreadSafeCalendar.book` only. `MeetingCalendar.book` has the same three lines, and they are correct there.

```diff
-        start = self.earliest_start(not_before, duration)
-        self.add(start, start + duration)
-        return start
+        with self._lock:
+            return self._calendar.book(not_before, duration)
```

- **Why an LLM makes this mistake:** Every other method takes the lock, so building `book` from two safe methods looks safe as well. The code also copies the shape of `MeetingCalendar.book`, which is correct for one thread. Adding `with self._lock:` around these three lines is not a fix, because `Lock` is not reentrant and the inner call would wait forever.

This optional test forces the bad order, so it does not depend on luck. It needs `import threading`, which the test file already has.

```python
def test_two_bookings_with_a_forced_overlap(self):
    calendar = ThreadSafeCalendar()
    search = calendar.earliest_start
    both_searched = threading.Barrier(2)

    def slow_search(not_before, duration):
        start = search(not_before, duration)
        try:
            both_searched.wait(timeout=1)
        except threading.BrokenBarrierError:
            pass
        return start

    calendar.earliest_start = slow_search
    starts = []
    threads = [
        threading.Thread(target=lambda: starts.append(calendar.book(0, 30)))
        for _ in range(2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    self.assertEqual(sorted(starts), [0, 30])
```

**Bug 3:** `earliest_start_by`, lines 88 and 89, returns `None` before the input is checked.

- **What is wrong:** The early return is correct for valid input, because no meeting can end before `not_before + duration`. However, the checks on the meetings and on `duration` run inside `earliest_start`, which is then never called. The assumptions in `question.md` say that a meeting with `start > end` raises `ValueError` even when the answer does not depend on that meeting. They also say that a duration below 1 raises `ValueError`.
- **Minimal input:** `earliest_start_by([(9, 8)], 0, 5, 4)`
- **Wrong output:** `None`
- **Right output:** `ValueError`. The call `earliest_start_by([(9, 8)], 0, 5, 5)` already raises it, so comparing the two calls exposes the bug. The call `earliest_start_by([], 10, 0, 5)` has the same problem with a bad duration.
- **Caught by:** silent: no existing test catches it. `TestLatestEnd.test_bad_input` uses a bad duration only with a limit that leaves enough room.
- **Fix:** Delete the early return. The last line of the function already gives `None` in this case.

```diff
-    if not_before + duration > latest_end:
-        return None  # Even an empty calendar has no room before the limit.
     start = earliest_start(meetings, not_before, duration)
```

- **Why an LLM makes this mistake:** An early exit that skips a sort looks like a free improvement, and its reasoning about time is right. The checks are hidden inside another function, so nothing near the new lines shows that they are skipped.

This test catches Bug 3. Add it to the `TestLatestEnd` class in `test_solution.py`.

```python
def test_bad_input_when_the_limit_is_too_early(self):
    with self.assertRaises(ValueError):
        earliest_start_by([(9, 8)], 0, 5, 4)
    with self.assertRaises(ValueError):
        earliest_start_by([], 10, 0, 5)
    with self.assertRaises(TypeError):
        earliest_start_by([(0, 1.5)], 0, 5, 4)
```

## Code that looks suspicious but is correct

- `MeetingCalendar.reserve` looks at one block only. The blocks are sorted and do not overlap, so if the first block that ends after `start` leaves enough room, every later block does too.
- `earliest_start` stops at the first gap that is long enough. The meetings are sorted by start, so every later meeting starts at the same time or later. All meetings were already checked before the loop.
- `SlotFinder` stores an infinite gap after the last block, so `_first_gap` always finds an answer.
- The default argument `meetings=()` is a tuple, which cannot change, so calendars do not share state through it.

**Scoring:**

Give up to 3 points for each bug, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 2, a clear order of the thread steps counts.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You probably fixed what the tests showed and missed part of Bug 3. |
| 3 to 5 | You need more practice. Check each boundary, each lock and each early return against the rules. |
| 0 to 2 | Read `question.md` again, then repeat the card on another day. |

Take away 1 point for each correct piece of code that you reported as a bug. Stopping when the test suite turns green is the main trap here, because Bug 3 remains after that.
