# u002 solution: Meeting room scheduler and minimum rooms

**Clarifying questions:**

- Can a meeting that starts at 8 use the room of a meeting that ends at 8?
- Which free room should I return? I will take the first one in the declared order unless you prefer another rule.
- When no room is free, should I return a string or raise an error?
- Do meetings arrive one at a time, or do I have the full list up front?
- Do you want only the count, or also a room for each meeting?
- Will several clients call the scheduler at the same time?

**Brute force:** Keep one flat list of bookings. For each request, try the rooms in order and compare the request with every booking. With $R$ rooms and $m$ bookings, one request takes $O(R \cdot m)$ time in this simple form. For the room count, test every start time against every meeting, which takes $O(n^2)$ time. With $n = 100{,}000$ that is $10^{10}$ checks.

**Optimal approach:** The key insight for the scheduler is that the bookings inside one room never overlap. When they are sorted by start, they are also sorted by end. So only two bookings can block a request (start, end):

- The next booking, which is the first one that starts at or after `start`. It blocks the request if it starts before `end`.
- The previous booking, which is the last one that starts before `start`. It blocks the request if it ends after `start`.

If the previous booking ends in time, every earlier one does too. If the next booking starts late enough, every later one does too.

1. For each room, keep a sorted list of the booked starts. A dictionary maps (room, start) to the end.
2. To book, walk through the rooms in declared order. In each room, find the two neighbors with binary search.
3. Insert the meeting in the first room that passes both checks, and return its id. If no room passes, return the string.
4. To cancel, remove (room, start) from the dictionary and from the sorted list. A start names at most one booking in a room, because two bookings with the same start would overlap.

In Java, the per-room structure is a `TreeMap` from start to end, and `floorEntry` and `ceilingEntry` give the two neighbors.

**Room count:** When all meetings are known up front, the answer is the largest number that run at one time. Sort the starts and the ends in two separate lists. Walk through the starts, and for each one pass every end that is at or before it. Starts seen minus ends passed is the number of running meetings. Return the largest value.

| Start | Ends passed | Starts seen | Total ends passed | Running | Best |
|---|---|---|---|---|---|
| 0 | none | 1 | 0 | 1 | 1 |
| 5 | none | 2 | 0 | 2 | 2 |
| 15 | 10 | 3 | 1 | 2 | 2 |

This trace uses (0, 30), (5, 10), (15, 20), so the answer is 2.

**Why it is optimal:** The first two points prove that the room count is correct. The third gives a lower bound for its running time.

- **At least $d$ rooms are needed:** Let $d$ be the largest number of meetings that run at one moment. Those $d$ meetings each need their own room.
- **$d$ rooms are enough:** Handle the meetings by start, and open a new room only when every open room is taken. When a room opens at time t, every room opened before holds a meeting that runs at t. The new meeting also runs at t. So the number of open rooms never goes above $d$.
- **Sorting is needed if times are only compared:** Take $n$ meetings with a gap between each one and the next, so the answer is 1. Suppose an algorithm never compares the end of one meeting with the start of the next. These two times are neighbors in the sorted order of all $2n$ times. Swap their values, and no other comparison changes, so the algorithm still answers 1. The two meetings now overlap, so the right answer is 2. A correct algorithm must therefore make all $n - 1$ of these comparisons, and their results fix the order of the meetings. The $n!$ orders need $n!$ different leaves in the decision tree, so its depth is at least $\log_2(n!)$, which is $\Omega(n \log n)$.

Integer times could be sorted with a radix sort, which does not have to obey this bound. I would mention it and still use the built-in sort. I do not claim a lower bound for the scheduler.

**Complexity:** Here $R$ is the number of rooms, $m_r$ is the number of bookings in room r, and $m$ is the total.

| Operation | Time | Note |
|---|---|---|
| `book_meeting` | $O(R \log m)$ to search, plus $O(m_r)$ to insert | The insert shifts a Python list, which is a fast memory move. A balanced tree makes it $O(\log m_r)$. |
| `cancel_meeting` | $O(\log m_r)$ to search, plus $O(m_r)$ to delete | The same tree removes the shift. |
| `last_n_scheduled(n)` | $O(\min(n, m))$ | It reads the newest bookings only. |
| `can_attend_all`, `min_meeting_rooms`, `assign_rooms` | $O(n \log n)$ | Each one uses $O(n)$ space. |

The scheduler uses $O(R + m)$ space.

**Variants:**

1. **One person:** Sort by start and check that each meeting ends at or before the next start. Checking neighbors is enough. If meetings i and j overlap and i comes first, the meeting right after i starts no later than j does, so it also starts before i ends. The answer is the same as asking whether the room count is at most 1.
2. **Fewest rooms:** The code uses the two sorted lists above. The common alternative sorts by start and keeps a min-heap of end times. It pops every end at or before the new start, pushes the new end, and records the largest heap size. Both take $O(n \log n)$ time and $O(n)$ space.
3. **Room for each meeting:** Use two heaps. One holds (end, room) for busy rooms, and the other holds the free room numbers. Before each meeting, move every room that ends at or before the start into the free heap. Take the lowest free number, or open a new room. The proof above shows that this opens exactly $d$ rooms. Write each answer at the original index, because the source wants input order.

**Follow-ups:**

1. **Last n scheduled:** I first ask whether "last" means the newest booking calls or the latest start times. For the newest calls, I keep the bookings in an ordered dictionary, which is a hash map joined to a linked list. A cancel removes an entry in $O(1)$ time, and the query walks back from the newest entry. A plain list would keep holes after cancels. For the latest start times, I would keep one sorted set of (start, room) over all rooms and read its last n items.
2. **Two clients at the same moment:** The danger is that both clients see the room as free before either one writes. The check and the write must be one atomic step.
   - **One process:** I hold one lock for the whole booking, as the code does. One client gets the room, and the other gets the next free room or the "No available room" answer. A lock per room allows more parallel work, and I would take only one room lock at a time so that no deadlock can form.
   - **Several servers:** An in-memory lock does not help, so the database must enforce the rule. In PostgreSQL, an exclusion constraint on the room id and the time range rejects an overlapping row. The server catches that error and tries the next room.
   - **Retries:** A client may send the same request twice after a timeout. An idempotency key (a unique id for each request) makes the second call return the first result.
   - **Testing limit:** The thread test checks that no room is booked twice. A passing thread test cannot prove that the lock is right, so I also explain the atomic step.
3. **A room for every meeting:** This is variant 3. I store the room number next to the end time in the heap.
4. **Meetings that can move:** The fewest rooms stay the same. The $d$ meetings that run together still need $d$ rooms, and the fixed assignment already reaches $d$. So moving does not help when the full list is known. A sweep with +1 at each start and -1 at each end gives the number of rooms in use over time, and `busy_profile` returns it. This count is not a schedule, so I ask which output the interviewer wants. Moving does help the live scheduler, because first-free choices can block a later request. With 2 rooms, book (0, 2), (1, 3), (4, 6), (5, 7). Room A then holds (0, 2) and (4, 6), and room B holds (1, 3) and (5, 7). The request (2, 5) fails, although two rooms are enough for all five meetings. If moves are allowed, I accept a request when the largest overlap stays at or below $R$, and then I rebuild the assignment.
5. **A stream in any order:** The heap method needs starts in order, so it does not work here. I keep a structure over time that supports "add 1 on a range" and "largest value". A segment tree does this. Each node stores two numbers. The first is the number of meetings that cover the node fully but do not cover its parent fully. The second is the first number plus the larger of the second numbers of its two children, and a leaf has no children to add. The second number at the root is the answer. The code creates only the nodes that it touches, so an insert takes $O(\log T)$ time for times up to $T = 10^9$, which is about 30 levels. The space is $O(n \log T)$. A simpler choice is a sorted map from time to change, with a full scan after each insert, which takes $O(n)$ time per insert. If the starts do arrive in order, the min-heap is enough.
6. **Merging meetings:** Sort by start. If the next meeting starts at or before the end of the current block, extend the block to the larger of the two ends. Otherwise start a new block. This takes $O(n \log n)$ time. I ask first whether touching meetings should merge.
7. **A new meeting that overlaps:** An overlap in one room is not a failure, so the scheduler tries the next room. Only when every room has an overlap does it refuse. Then the product has choices, such as an error, a waitlist, or the next free slot of the same length. To find that slot in one room, I walk through the gaps between its bookings from the requested start.

**More rooms or longer calendars:** The walk over rooms is linear in $R$. If all times fall on 15-minute slots, I can keep one bit mask of busy rooms for each slot. Combining the masks of the requested slots with OR shows the free rooms, and the lowest zero bit is the first free room.

**Pitfalls:**

- The comparison must follow the half-open rule. The previous booking blocks only if `end > start`, and the next one blocks only if its start is less than the new `end`.
- Checking only the previous booking misses a request that surrounds or runs into the next one.
- A failed booking must not leave a record behind, or `last_n_scheduled` will show it.
- After a sort, the assignment must go back to the input order.
- In the sweep with one event list, an end must come before a start at the same time. The code adds up all changes at one time first, so the order does not matter there.
- The room count can stay within $R$ while the live scheduler still refuses a request. Follow-up 4 shows the case.
- Do not add stretch features before the base works. One report says that the base should take about 15 minutes in a 45-minute round.

**How to say it in the interview:**

1. "I will confirm two rules first. Meetings are half-open, so one that ends at 8 and one that starts at 8 can share a room. I will return the first free room in the order you gave me."
2. "The simple version compares a request with every booking. Inside one room the bookings never overlap, so sorted order means that only the previous and the next booking can block a request."
3. "So each room keeps a sorted list of starts, and I use binary search to find the two neighbors. Cancel uses the room and the start as the key."
4. "Let me test it. I book (0, 8) and (8, 10) in room one, (7, 9) goes to room two, and (8, 9) is refused. After I cancel (8, 10), the same request succeeds."
5. "If you give me all meetings up front and ask for the fewest rooms, the answer is the largest number that run at once. I sort the starts and the ends, or I use a heap if you want room numbers."
6. "For two clients at once, the check and the write must be one atomic step. That is a lock in one process, and a database constraint across servers."

**Practice:** The source names LeetCode 252 and 253 (Meeting Rooms I and II) as the first two variants. It also lists 729, 731 and 732 (My Calendar I, II and III) and 1851 (Minimum Interval to Include Each Query) as related problems.
