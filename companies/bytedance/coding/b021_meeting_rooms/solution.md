# b021: Meeting rooms family, solution

**Clarifying questions:**

1. Can a meeting start at the exact moment another one ends? The source says yes, because the end moment is not part of the meeting.
2. Is the input sorted, and can it be empty? The meetings can come in any order, and the practice limits allow zero meetings.
3. Can a meeting have zero length? The practice limits say no, so I raise `ValueError` for `start >= end`.
4. Do you want only the number of rooms, or also a room for each meeting? Part two asks for the number.
5. In part three, how are ties broken, and can two meetings start together? I use the standard rules that `question.md` lists.

**Brute force:**

- **Part one:** Compare every pair of meetings. Two meetings overlap when `max(starts) < min(ends)`. This takes $O(n^2)$ time and $O(1)$ extra space.
- **Part two:** The number of running meetings can rise only at a start. For each start, count the meetings that contain it, and keep the largest count. This takes $O(n^2)$ time. The tests use an even simpler reference, which tries every assignment of meetings to rooms.
- **Part three:** Scan all $r$ rooms for each meeting in start order. This takes $O(n \log n + n r)$ time. The tests use a clock that moves one unit at a time.

**Optimal approach:** All three parts first sort the meetings by start time.

**Part one, attend all:** Compare each meeting with the one just before it. There is a conflict if `current.start < previous.end`. The key insight is that neighbors are enough. Suppose meetings $i < j$ overlap in sorted order, so $s_j < e_i$. The next meeting after $i$ satisfies $s_{i+1} \le s_j < e_i$, so it overlaps meeting $i$ too.

**Part two, fewest rooms:** Keep a min-heap with one entry for each opened room. The entry is the end time of the latest meeting in that room. For each meeting, look at the smallest end time.

- If it is at or before the new start, that room is free, so replace its end time with the new one.
- Otherwise every opened room is still busy, so open a new room and push the new end time.

The answer is the final heap size. The key insight is that only the earliest end matters, because no other room can be free if that room is still busy.

Here is a trace on the source example `[[0,30],[5,10],[15,20]]`:

| Meeting | Smallest end before | Action | Heap after |
|---|---|---|---|
| `[0,30]` | none | open a room | `[30]` |
| `[5,10]` | 30 | 30 > 5, so open a room | `[10, 30]` |
| `[15,20]` | 10 | 10 <= 15, so reuse the room | `[20, 30]` |

The heap has two entries, so the answer is 2.

The source describes a close relative. It removes every end time that has passed and records the largest heap size. Both versions return the same number.

A version without a heap sorts the starts and the ends separately. It walks through the starts and compares each one with the earliest unused end. If that end is at or before the start, use it up. Otherwise add a room. This is `min_meeting_rooms_two_lists`.

**Part three, busiest room:** Use two heaps. One heap holds the free room numbers. The other holds pairs `(time the room frees, room number)`. For each meeting in start order:

1. Move every room with a free time at or before the start into the free heap.
2. If a room is free, take the lowest number and keep the original end time.
3. If no room is free, pop the smallest pair. The new end time is the popped free time plus the meeting's length.
4. Push the new pair and add one to that room's count.

The pair order gives the earliest free time first and the lowest number on a tie, which is exactly the stated rule.

It is safe to place meetings in start order even when some of them wait. A waiting meeting takes the earliest free time among all rooms. If that time is later than the next meeting's start, the next meeting finds no free room before it and also has to wait. The waiting line therefore keeps its start order.

**Why it is optimal:**

- **Part two uses the fewest rooms:** Let $k$ be the largest number of meetings that run at one moment. Those $k$ meetings need $k$ different rooms, so no plan uses fewer than $k$. The algorithm opens a room only when every opened room is busy at the new start $s$. All of those meetings started at or before $s$ and end after $s$, so together with the new meeting they all run at $s$. The algorithm therefore never opens more than $k$ rooms.
- **Time for parts one and two:** Consider the inputs $[x_i, x_i + 1)$ with real numbers $x_i$. One person can attend all of them exactly when every two $x_i$ differ by at least 1. Two inputs that put the $x_i$ in different orders cannot be connected through "true" inputs, because some two values would have to become equal on the way. The set of "true" inputs therefore has at least $n!$ separate pieces. Ben-Or's theorem then gives an $\Omega(n \log n)$ lower bound in the algebraic decision tree model. Part two also answers part one, because the answer is `true` exactly when at most one room is needed. The same bound holds for it.
- **Limit of this argument:** The bound is for that model. Integers from a small range can be handled faster, as variant 2 shows.
- **Part three:** The rules fix every step, so there is nothing to optimize except the running time. I do not claim a lower bound for it.

**Complexity:** Let $n$ be the number of meetings, and let $T$ be the largest end time.

| Function | Time | Extra space |
|---|---|---|
| `can_attend_all` | $O(n \log n)$ | $O(n)$ for the sorted copy |
| `min_meeting_rooms` | $O(n \log n)$ | $O(n)$ |
| `min_meeting_rooms_two_lists` | $O(n \log n)$ | $O(n)$ |
| `busiest_room` | $O(n \log n)$ | $O(n)$ |
| `assign_rooms` | $O(n \log n)$ | $O(n)$ |
| `min_meeting_rooms_small_times` | $O(n + T)$ | $O(T)$ |
| `max_meetings_for_one_person` | $O(n \log n)$ | $O(n)$ |

In `busiest_room`, each meeting pushes one busy pair, and each busy pair is popped at most once. The number of heap operations is therefore $O(n)$, even though there is a loop inside the loop.

**Variants:**

1. **Room plan:** `assign_rooms` uses the two heaps from part three, but it opens a new room when none is free. No meeting waits. It opens a room only when all opened rooms are busy, so the proof for part two applies and the plan uses the fewest rooms. It sorts the indices, so the result keeps the input order.
2. **Small time range:** `min_meeting_rooms_small_times` adds 1 at each start and subtracts 1 at each end in an array. The running sum is the number of meetings at each time, and its maximum is the answer. With $T$ at most 1,000,000 this is practical. For sparse times such as timestamps, the array is mostly empty, so the heap is a better choice.

**Follow-ups:**

1. **Most meetings for one person:** Sort by end time. Take each meeting that starts at or after the end of the last one taken. An exchange argument shows that this is best. Take any best plan and replace its first meeting with the one that ends first. The rest still fits, because the new first meeting ends no later. Repeat the argument on the meetings that start after it. The code is `max_meetings_for_one_person`, and it takes $O(n \log n)$ time.
2. **Closed ends:** Touching meetings now conflict. Part one tests `current.start <= previous.end`, and a room can be reused only if its end is strictly before the new start. With integer times, I can also replace each end by `end + 1` and keep the code unchanged. Zero-length meetings then become valid, because they use one moment.
3. **Meetings that arrive one at a time:**
   - **Part one:** Keep the accepted meetings in a balanced search tree ordered by start. A new meeting only needs a check against the neighbor on each side, so each booking takes $O(\log n)$ time. A sorted Python list with `bisect` finds the place in $O(\log n)$ time, but the insertion shifts up to $n$ items.
   - **Part two, the count:** Keep an ordered map from time to change, with +1 at each start and -1 at each end. A full scan after each booking takes $O(n)$ time. A segment tree over the times, with range add and a global maximum, takes $O(\log T)$ time per booking.
   - **Part two, fixed rooms:** The peak is not enough if each booking must get a final room at once. Suppose the bookings `[0,2]`, `[5,7]`, `[1,4]`, `[3,6]` arrive in this order, and each one takes the lowest room that fits. The rooms are 0, 0, 1 and 2, so the plan uses three rooms. At most two meetings run at any moment, so two rooms are enough when all bookings are known first.
4. **Less memory:** If I may change the input, a heap sort in place gives part one $O(1)$ extra space. Part two can put the starts and the ends in two arrays, sort both in place, and use two indices. That removes the heap, but the two arrays still take $O(n)$ space unless the input already comes in that form. Python's built-in sort can itself use $O(n)$ extra memory.
5. **Many rooms:** When a meeting needs a room, at most $n - 1$ rooms can be busy. The lowest free number is therefore at most $n - 1$, and higher rooms are never used. The code keeps only $\min(r, n)$ rooms, so a huge `room_count` costs nothing.

**Pitfalls:**

- Do not use `<=` in the overlap test of part one. It reports a conflict for `[1,4]` and `[4,6]`.
- Do not use `<` when you free a room. It opens an extra room for touching meetings.
- In part three, a delayed meeting ends at `free_at + (end - start)`. The original `end` is wrong for it.
- In part three, move all the free rooms before you choose one. The room that became free first may not have the lowest number.
- A single heap ordered by free time is not enough for part three, for the same reason.
- In the difference array, put the -1 at `end`, and give the array a place for the largest end.
- An empty list must return `true`, `0` and room `0`.

**How to say it in the interview:**

1. "I want to confirm that a meeting can start exactly when another one ends, that the list may be unsorted, and that it may be empty."
2. "For part one, I sort by start and compare neighbors. If any two meetings overlap, then some two neighbors overlap too, so one pass is enough."
3. "For part two, I need the largest number of meetings that run at the same moment. I sort by start and keep a min-heap of room end times. If the earliest end is at or before the new start, I reuse that room. Otherwise I open a new one."
4. "This is the minimum, because I open a room only when all the others are busy at that moment. Those meetings all overlap, so any plan needs that many rooms."
5. "I will trace the example with 0 to 30, 5 to 10 and 15 to 20. Then I will test an empty list, two touching meetings and two equal meetings."
6. "The cost is $O(n \log n)$ time and $O(n)$ space. For part three, I add a second heap for free room numbers, and a delayed meeting keeps its length."

**Source check:** Both source examples for part one and both for part two agree with the code. The source has no example for part three.
