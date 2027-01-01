# l015: Earliest free slot for a new meeting, solution

The source gives a `Scheduler` with `add_booking` and `find_earliest_slot`. `solution.py` offers it three ways: `Scheduler`, `ThreadSafeScheduler` and `LargeScheduler`. The function `earliest_start` is the one-off form of the same question, and most of the explanation below starts there.

**A bug in the approach the source describes:** It keeps bookings sorted by start and searches for the first start that is at or after `after`. It then walks forward from that booking. This skips a booking that starts before `after` and is still running. With bookings `(10, 20)` and `(30, 40)`, the call `(15, 5)` then returns 15, but the source's own example says 20. If stored bookings never overlap, the fix is to look at the booking just before that position too. That is not enough here, because `add_booking` accepts overlaps and a longer booking further back can still be running. With bookings `(0, 100)` and `(10, 20)`, the call `(30, 5)` must return 100, but the booking just before that position ended at 20. This code keeps disjoint blocks and searches their ends, which handles the case directly.

**Clarifying questions:**

- May the start equal `after`, or must it be later? I assume it may equal it.
- Is the list sorted, and can existing meetings overlap? I assume it is unsorted and may overlap.
- May the new meeting touch another one? I assume yes, because intervals are half-open.
- Is there a latest end time? I assume no for the base problem.
- Is this one question, or are there many questions on the same calendar? The answer decides whether preprocessing pays off.
- Does the function also book the slot? I assume it only reports the time.

**Brute force:** The answer is either `not_before` or the end of some existing meeting. If a valid start is neither of these, it can move one minute earlier and stay valid, so it was not the earliest. This leaves at most $n + 1$ candidates. Checking each one against all $n$ meetings costs $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Sort the meetings by start time and keep one variable, `candidate`, which begins at `not_before`. Visit the meetings in order.

1. If `start - candidate >= duration`, the new meeting fits before this meeting. Every later meeting starts at the same time or later, so the search is over.
2. Otherwise this meeting rules out every start before its end. Set `candidate = max(candidate, end)`.

The key insight is that one number describes everything seen so far. No start before `candidate` works, and no meeting seen so far reaches past `candidate`. The `max` handles past meetings and nested meetings without special cases.

**Trace of example 4:** The sorted list is `[(0, 100), (10, 20), (150, 180)]`, with `not_before = 15` and `duration = 40`.

| Meeting | Room before it | Action | `candidate` |
|---|---|---|---|
| start | | | 15 |
| (0, 100) | -15 | move | 100 |
| (10, 20) | -90 | `max` keeps 100 | 100 |
| (150, 180) | 50 | 50 is at least 40, so stop | 100 |

**Why it is correct:** Before each step, no start in `[not_before, candidate)` works. In step 2, take any start $t$ with `candidate <= t < end`. The room before the meeting is too small, so $t$ plus the duration goes past the meeting's start. The new meeting therefore overlaps it, and moving `candidate` to `end` skips no valid answer. When the loop stops, the earlier meetings end by `candidate` and the later ones start late enough, so `candidate` itself works.

**Why it is optimal:** This argument is for the one-off function `earliest_start`. Any algorithm must read all $n$ meetings in the worst case, because one unread meeting could cover its answer. The sort is also necessary in the algebraic decision tree model, where a program may only do arithmetic and comparisons on real numbers. Here is the argument.

- Take $n$ meetings $[x_i, x_i + 1)$ with real $x_i$, `not_before = 0` and `duration = 1`. Ask whether the answer is greater than $2n - 1$.
- The answer is yes only if every gap before the last meeting is shorter than 1 and the last start is greater than $2n - 2$. The $k$-th smallest start must then lie strictly between $2k - 2$ and $2k - 1$.
- These ranges do not touch, so each of the $n!$ orders of the inputs forms its own separate region of yes inputs.
- Ben-Or's theorem says that such a problem needs $\Omega(\log n!) - O(n) = \Omega(n \log n)$ steps.

This bound does not cover integer tricks. When times are minutes in a bounded range of size $U$, a counting sort gives $O(n + U)$.

**Complexity:** The time is $O(n \log n)$ for the sort and $O(n)$ for the scan. If the list is already sorted, the scan alone is enough. The extra space is $O(n)$, because the code copies the list and leaves the input unchanged.

**The `Scheduler` interface:** `Scheduler` keeps merged blocks in two sorted lists, as `MeetingCalendar` does. A question binary searches the block ends for the first block that ends after `after`, then walks forward. It costs $O(\log n + w)$ for $w$ blocks walked. Adding a booking finds its neighbors in $O(\log n)$, but shifting the Python list costs $O(n)$.

**Variants:**

The numbers below follow `question.md`.

1. **Thread safety:** `ThreadSafeScheduler` holds one lock around each call. `book_earliest_slot` holds it once over both the question and the write.
2. **AI-assisted version:** Decide the data layout yourself first. Then give the assistant the signatures and state the rules: intervals are half-open, `after` is inclusive, and touching is allowed. Run the three source examples by hand, because the third one catches the running-booking bug.
3. **Latest end:** Find the earliest start and return it only if `start + duration <= latest_end`. The earliest start also has the earliest end, so no other start can succeed when this one fails. The cost does not change.
4. **Many questions on one calendar (`SlotFinder`):** Merge the meetings into disjoint blocks once, in $O(n \log n)$.
   - A binary search on the block ends finds the first block that is still ahead of `not_before`. If the new meeting fits before that block, return `not_before`.
   - Otherwise the answer is the end of the first block, from there on, whose following gap is long enough.
   - A segment tree that stores the maximum gap of each range finds that block in $O(\log n)$. The gap after the last block is infinite, so the search ends.
   - A plain walk from the binary search position costs $O(n)$ per question in the worst case, for example when every gap is too short.
5. **A calendar with more operations (`MeetingCalendar`):** Keep the merged blocks in two sorted lists.
   - A question costs $O(\log n + w)$, where $w$ is the number of blocks it walks past.
   - `add` finds the blocks that overlap or touch the new meeting with two binary searches and replaces them with one block. The list shift costs $O(n)$ in the worst case. It is a fast memory move in practice.
   - `reserve(start, duration)` succeeds exactly when `earliest_start(start, duration) == start`. The code tests only the first block that ends after `start`, so a refusal costs $O(\log n)$ and does not walk to the next free slot.
   - Follow-up 2 removes these two linear costs.

**Follow-ups:**

1. **Faster answers:** Keep the busy blocks disjoint and in time order. The question is then: which is the first block, from the current position on, with a following gap of at least `duration`? A tree that stores the largest gap of each range answers it in $O(\log n)$. For fixed meetings an array segment tree is enough, and `SlotFinder` does that. An array tree does not take inserts in the middle, so a changing calendar needs the balanced tree of follow-up 2.
2. **Both operations fast (`LargeScheduler`):** Store the blocks in a treap, which is a binary search tree kept balanced by random priorities. Each node also stores three facts about its subtree: the first start, the last end and the largest gap between neighboring blocks.
   - A node's largest gap is the largest of five values: both children's gaps, the gap between the left subtree and the node, the gap between the node and the right subtree, and zero.
   - `add_booking` cuts the tree into blocks before the new booking, blocks that overlap or touch it, and blocks after it. It replaces the middle part with one block. Each cut and join takes expected $O(\log n)$. A block is dropped at most once.
   - A question walks the tree in time order. It skips a subtree that is already over, stops at a subtree whose first block leaves room, and jumps over a subtree with no gap that is long enough. It enters a subtree only along the boundary of `after` or on the way to the answer, so the expected time is $O(\log n)$. The question does not change the tree.
   - The cost is more code, slower constant factors in Python and an expected bound in place of a worst-case one. A red-black or AVL tree gives a worst-case bound.
   - Another choice is a segment tree over the time line that creates nodes only when needed. It costs $O(\log U)$ per call for a time range of size $U$, and it needs a bounded range.
   - In the round, I would write `Scheduler` and sketch this tree. The source says a sketch with the recurrence is enough.
3. **Concurrency:** The danger is a question followed by a separate write. Two threads can both see the same free slot, and both can then book it. `book_earliest_slot` holds one lock over both steps, so it is atomic. Locking the two steps separately does not fix the race.
   - I would ask for the read and write mix first. The source suggests treating the scheduler as write-heavy, and one `Lock` is then enough.
   - If questions dominate, a read-write lock lets them run together. A lock that always admits new readers can starve writers, so it should hold back new readers while a writer waits. Python's standard library has no read-write lock. CPython with the global interpreter lock would also gain little here, because the work is pure Python.
   - I would use one lock per calendar, so bookings on different calendars do not wait for each other. A booking that needs several calendars takes their locks in a fixed order, such as by calendar id, to prevent deadlock.
   - A lock-free structure is more than this round needs.
   - `ThreadSafeCalendar.reserve` covers the case where a user looks at a slot and confirms it later. It checks again under the lock and returns `False` if the slot is gone.
4. **Several servers:** An in-process lock protects one process only, so the shared database must enforce the rule. In PostgreSQL, an exclusion constraint on the room id and a half-open time range rejects any overlapping row. The server searches, tries to insert, and searches again if the insert is rejected. Another choice is to lock the calendar's row inside the transaction. Each request also carries an idempotency key, so a retry after a timeout does not book twice.
5. **Several people or rooms:** For several attendees, join all their meetings into one list and run the same function, because the new meeting must avoid every one of them. For any one of $k$ rooms, run the function per room and take the smallest answer. Both cost $O(N \log N)$ in total for $N$ meetings. If the $k$ rooms are interchangeable and meetings have no fixed room, sweep over the start and end events instead. A time is blocked when $k$ meetings are running, so the blocked stretches become the busy list. If existing meetings may not move between rooms once they are assigned, use the per-room method.
6. **Cancellation:** Merged blocks forget which meetings formed them, so they cannot undo an overlap. Keep the original meetings in a table by id. On a cancel, rebuild only the affected block from its remaining meetings. If the calendar never accepts overlaps, store the meetings unmerged and delete one entry.
7. **Working hours:** Treat the closed hours as busy time. Generate them one day at a time while scanning, because the calendar has no last day. Reject a duration longer than the working day first, or the scan never ends. Convert local working hours to UTC for each date, because daylight saving time changes the offset.
8. **Assistant use:** I would give the assistant the class skeleton, the type hints, the input checks and the random test harness. I would state the interval rule, the invariant and the lock boundary myself, and I would write the core loop or check it line by line. I would run the touching and nested cases before I accept any generated code, and I would say aloud why I accept or reject each piece.

**Pitfalls:**

- Looking only at bookings that start at or after `after` misses a booking that is still running.
- Writing `candidate = end` moves backward on nested or past meetings. Use `max`.
- Writing `>` in place of `>=` rejects an exact fit.
- Sorting by end time breaks the early stop, because a later item may start earlier.
- Comparing only neighboring meetings in the sorted list misses a long meeting that covers several later ones.
- Testing `if start:` treats the valid answer 0 as missing. Compare with `None` in the latest end variant.
- A zero-length meeting must be dropped first. If it is kept, the scan treats it as a wall in the middle of free time.
- Stopping early can hide a bad meeting later in the list. The code checks all meetings first.

**How to say it in the interview:**

1. "I will treat meetings as half-open, so touching is fine. The list may be unsorted and may overlap. Is there a latest end?"
2. "The answer is either the lower bound or the end of some meeting. Checking each candidate against every meeting takes $O(n^2)$."
3. "If I sort by start, I need only one variable, the earliest start that is still possible. I stop when the room before the next meeting is long enough, and otherwise I jump to that meeting's end if it is later."
4. "The sort makes it $O(n \log n)$. I will write it now and trace a nested meeting and an exact fit."
5. "For many questions or a large calendar, I would keep merged blocks in a tree that stores the maximum gap of each range. A question then takes $O(\log n)$."
6. "For concurrent bookings, the search and the write must be one atomic step. That means a lock per calendar in one process, and a database constraint across servers."

**Test note:** In `SlotFinder`, `bisect_left` gives the same answers as `bisect_right`. A block that ends exactly at `not_before` leads to the same start either way.
