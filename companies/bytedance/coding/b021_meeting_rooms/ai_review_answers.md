# b021 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `busiest_room` | 96 and 98 | yes |
| 2 | `min_meeting_rooms_small_times` | 145 | yes |
| 3 | `assign_rooms` | 120 and 123 | no |

**Bug 1:** `busiest_room`, lines 96 and 98, gives a delayed meeting its original end time.

- **What is wrong:** When every room is busy, the code pops the room that becomes free first, but it throws the free time away. It then pushes the original `end`. Rule 3 of part three says that a delayed meeting keeps its length, so it must end at `free_at + (end - start)`. With the bug, the room looks free too early and takes meetings that belong to another room.
- **Minimal input:** `busiest_room(2, [[0, 4], [1, 3], [2, 3], [3, 4]])` returns `1`, and the right output is `0`. The third meeting waits and runs in room 1 from 3 to 4. Both rooms are therefore busy at 3, and both become free at 4, so the last meeting takes room 0. Each room holds two meetings, and the lower number wins.
- **Caught by:** `test_examples` in `BusiestRoomTests`, `test_delayed_meeting_blocks_a_later_one` and `test_random_against_clock_simulation`. The test `test_delays_pile_up_in_one_room` misses it, because room 1 wins there with either end time.
- **Fix:**

```diff
         if free:
             room = heapq.heappop(free)
+            finish = end
         else:
             # Every room is taken, so wait for the one that becomes free first.
-            _, room = heapq.heappop(busy)
+            free_at, room = heapq.heappop(busy)
+            finish = free_at + (end - start)

-        heapq.heappush(busy, (end, room))
+        heapq.heappush(busy, (finish, room))
```

- **Why an LLM makes this mistake:** In parts one and two, every meeting runs at its given time, so pushing `end` is always right there. The model repeats that line in part three, where a meeting can move. The two branches look complete because each one picks a room, and the ignored value hides behind the name `_`.

**Bug 2:** `min_meeting_rooms_small_times`, line 145, treats the end moment as part of the meeting.

- **What is wrong:** The code subtracts 1 at `end + 1`, which is the rule for closed intervals. The statement says that a meeting does not use its end moment, so the subtraction belongs at `end`. With the bug, two meetings that touch count as an overlap.
- **Minimal input:** `min_meeting_rooms_small_times([[0, 1], [1, 2]])` returns `2`, and the right output is `1`.
- **Caught by:** `test_examples_fewest_rooms`, `test_long_chain_of_touching_meetings` and `test_random_against_brute_force`. These tests run all three room counters, and only this one gives a wrong count. The first and the last test print its name when they fail.
- **Fix:** The array then needs only `latest + 1` places. The longer array is harmless, so the second change is the only one that matters for the result.

```diff
-    delta = [0] * (latest + 2)
+    delta = [0] * (latest + 1)
     for start, end in meetings:
         delta[start] += 1
-        delta[end + 1] -= 1
+        delta[end] -= 1
```

- **Why an LLM makes this mistake:** Many difference array problems use closed ranges, and `diff[right + 1] -= 1` is the usual line for them. The model copies the idiom and also makes the array one place longer, so nothing crashes. It does not check the idiom against the touching rule.

**Bug 3:** `assign_rooms`, lines 120 and 123, reuses the room that became free last.

- **What is wrong:** The free rooms are in a plain list, and `free.pop()` takes the last one added. Variant 1 asks for the lowest free number at the start of the meeting. The plan is still valid and still uses the fewest rooms, so only the room numbers are wrong.
- **Minimal input:** `assign_rooms([[0, 3], [1, 4], [5, 6]])` returns `[0, 1, 1]`, and the right output is `[0, 1, 0]`. Room 0 becomes free at 3 and room 1 becomes free at 4, so room 1 is on top of the list at 5.
- **Caught by:** silent: no existing test catches it. `test_assign_rooms_literals` has a case with two free rooms, `[[0, 4], [1, 3], [5, 6]]`. In that case room 1 becomes free first, so the last room added is also the lowest one. `test_assign_rooms_random` checks only that the plan is valid and uses the fewest rooms.
- **Fix:** `free` starts empty, so it is already a valid heap.

```diff
             _, room = heapq.heappop(busy)
-            free.append(room)
+            heapq.heappush(free, room)

         if free:
-            room = free.pop()
+            room = heapq.heappop(free)
```

- **Why an LLM makes this mistake:** A list with `append` and `pop` is the usual way to keep a pool of free items, and any free room is enough if the goal is only the fewest rooms. The model solves that main goal and drops the extra rule about the lowest number. Its docstring drops the rule too.
- **Missing test:** Add this method to `ExtensionTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_assign_rooms_takes_the_lowest_free_room(self):
        # The rooms become free in the order 0, 1, so the lowest is not the latest.
        self.assertEqual(assign_rooms([[0, 3], [1, 4], [5, 6]]), [0, 1, 0])
        # Three rooms are free at 6, and the next two meetings take rooms 0 and 1.
        self.assertEqual(
            assign_rooms([[0, 3], [1, 4], [2, 5], [6, 9], [7, 8]]), [0, 1, 2, 0, 1]
        )
```

**Correct code that can look wrong:** Do not count these as bugs.

- `min_meeting_rooms` removes every ended meeting and records the largest heap size. The reference keeps one entry per opened room. Both versions return the same number.
- In `min_meeting_rooms_two_lists`, the inner `while` loop has no index check. It cannot run past the list, because the largest end is after every start.
- In `busiest_room`, `min(room_count, len(meetings))` is safe. When a meeting needs a room, at most `n - 1` rooms can be busy, so a room numbered `n` or higher is never used.
- The `max` call at the end of `busiest_room` uses `-room` in its key, so the lowest number wins a tie.
- `can_attend_all` uses `<=`, and that is right. It tests that the meetings do not overlap, and touching is allowed.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the statement.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its rule before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
