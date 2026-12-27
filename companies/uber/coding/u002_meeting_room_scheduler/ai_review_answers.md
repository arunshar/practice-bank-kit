# u002 AI review answers

The candidate passes 28 of the 33 existing tests. It has 3 planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original ai_candidate.py.

**Bug 1:** `MeetingScheduler.cancel_meeting`, line 84 (it shows up in `last_n_scheduled`). The history keeps stale entries after a cancel.

- **What is wrong:** A cancel removes the key from `_active` and leaves it in `_history`. If the same room and start are booked again, line 65 writes to a key that already exists. A Python dict then changes the value and keeps the old position, so the newest booking appears as an old one. The history also grows with every cancelled booking, and `last_n_scheduled` must walk past the stale entries.
- **Minimal input:** Use one room, `["A"]`. Call `book_meeting(0, 1)`, `book_meeting(1, 2)`, `cancel_meeting("A", 0)`, `book_meeting(0, 1)`, and then `last_n_scheduled(1)`.
- **Wrong output:** `[("A", 1, 2)]`
- **Right output:** `[("A", 0, 1)]`
- **Caught by:** `Scheduler.test_example_from_the_question`, `Scheduler.test_last_n` and `Scheduler.test_random_against_plain_model`.
- **Fix:** Remove the history entry in the same locked step.

```diff
             self._active.remove((room_id, start))
+            del self._history[room_id, start]
             return True
```

After this fix, `_active` always holds the same keys as `_history`, so a second cleanup can delete `_active` and its filter.

- **Why an LLM makes this mistake:** "A dict keeps insertion order" is a well-known fact, and the model stops there. It misses that writing to an existing key does not move the key to the end. Filtering on read also looks like a complete way to hide cancelled bookings.

**Bug 2:** `assign_rooms`, lines 138 to 139. It picks the wrong free room when several are free.

- **What is wrong:** The code reuses the room at the top of the heap, which is the room whose meeting ended first. The contract in question.md asks for the lowest free room number. The count is still right, because the code opens a new room only when every room is busy.
- **Minimal input:** `assign_rooms([(0, 5), (1, 4), (6, 7)])`
- **Wrong output:** `(2, [0, 1, 1])`
- **Right output:** `(2, [0, 1, 0])`, because rooms 0 and 1 are both free at 6.
- **Caught by:** `AssignRooms.test_cases` and `AssignRooms.test_random_against_brute_force`.
- **Fix:** Move every finished room into a second heap that is ordered by room number.

```diff
     heap: list[tuple[int, int]] = []  # (end of the last meeting, room number)
+    free: list[int] = []
+    opened = 0
     for index in sorted(range(len(checked)), key=lambda i: checked[i][0]):
         start, end = checked[index]
-        if heap and heap[0][0] <= start:
-            room = heap[0][1]
-            heapq.heapreplace(heap, (end, room))
+        while heap and heap[0][0] <= start:
+            heapq.heappush(free, heapq.heappop(heap)[1])
+        if free:
+            room = heapq.heappop(free)
         else:
-            room = len(heap)
-            heapq.heappush(heap, (end, room))
+            room = opened
+            opened += 1
+        heapq.heappush(heap, (end, room))
         rooms[index] = room
-    return len(heap), rooms
+    return opened, rooms
```

- **Why an LLM makes this mistake:** The one-heap pattern is the standard answer for the room count, and adding a room number to each entry looks like a small extension. The source accepts any optimal assignment, so the result also looks valid. The stricter tie-break appears only in the Assumptions section. A candidate who says this aloud and asks which rule applies has reasoned well.

**Bug 3:** `can_attend_all`, line 105. The starting value 0 is wrong for negative times.

- **What is wrong:** `free_from = 0` acts as if an earlier meeting ended at time 0. Any first meeting that starts before 0 is then reported as a conflict. The contract says that the list functions accept any integers.
- **Minimal input:** `can_attend_all([(-1, 0)])`
- **Wrong output:** `False`
- **Right output:** `True`, because one meeting cannot conflict with itself.
- **Caught by:** silent: no existing test catches it. The fixed cases and the random test for this function use only times of 0 or more. The negative cases in the suite call `min_meeting_rooms` and the scheduler.
- **Fix:** Start with no earlier meeting.

```diff
-    free_from = 0
+    free_from = None
     for start, end in sorted(_checked_intervals(intervals)):
-        if start < free_from:
+        if free_from is not None and start < free_from:
             return False
```

- **Why an LLM makes this mistake:** Most versions of this problem limit times to 0 or more, and there 0 is a safe starting value. The model copies that habit and does not check it against the wider range in this contract.

Add this test to the `CanAttendAll` class:

```python
    def test_negative_times(self):
        self.assertIs(can_attend_all([(-1, 0)]), True)
        self.assertIs(can_attend_all([(-9, -4), (-4, 3)]), True)
        self.assertIs(can_attend_all([(-9, -4), (-5, 0)]), False)
```

A stronger choice is to let `random_intervals` produce negative starts too. The brute force for the profile must then also scan negative times, because it now covers only 0 to 29.

**Scoring:** Give up to 3 points for each bug, for 9 points in total.

- **Find (1 point):** The candidate names the function and explains the cause. A failing test name alone earns nothing here.
- **Prove (1 point):** The candidate gives a small input with both the wrong output and the right output.
- **Fix (1 point):** The fix is small and correct, and the existing tests for that function pass. For bug 3, the candidate must also write a test that fails before the fix.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug by checking the code against the contract. |
| 5 to 7 | This is a solid result. The candidate usually fixed both visible bugs and missed the silent one, or proved it only in part. |
| 0 to 4 | This needs more practice. Read the Assumptions section line by line against the code, and then try again. |

Take away 1 point for each false alarm that the candidate defends as a bug after a check with a real input. Rewriting the whole file also costs 1 point, because the round tests review skill.
