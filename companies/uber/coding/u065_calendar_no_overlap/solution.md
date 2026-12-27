# u065 solution: Booking calendar that rejects overlaps

**Clarifying questions:**

- Is the interval half-open, so that [10, 20) and [20, 30) can both be booked? The source says yes.
- Does a rejected request leave the calendar unchanged? The source says yes.
- Do you want a class with one method, or a full service with users, rooms and storage? The report says only "design a calendar", so this question decides the whole round.
- How many bookings can there be, and do I need to cancel them later?
- What should happen when start is not smaller than end? This entry raises ValueError.

**Brute force:** Keep the bookings in a plain list and compare each request with every stored booking. The test for one pair is $a < d$ and $c < b$. One request costs $O(n)$ for $n$ stored bookings, so $q$ requests cost $O(q^2)$ time and $O(q)$ space. With $q = 1000$ this is at most about 500,000 pair tests, which is fast enough. Say so before you improve it.

**Optimal approach:** Keep the stored bookings sorted by start. They never overlap each other, so their ends are in sorted order too.

Use binary search to find where the new start belongs. The booking just before that place is the left neighbor, and the booking just after it is the right neighbor. Only these two can cause a conflict:

- Every booking further left ends no later than the left neighbor starts. The left neighbor starts at or before the new start, so those bookings are already over.
- Every booking further right starts no earlier than the right neighbor. If the right neighbor starts at or after the new end, so do all the others.

Reject the request when the left neighbor ends after the new start, or when the right neighbor starts before the new end. Otherwise insert the request at that place, which keeps the list sorted and free of overlaps.

A booking with the same start as the request counts as the left neighbor. It ends after that start, so the request is rejected correctly.

**Why it is optimal:** Consider methods that learn about a request only by comparing its times with other values. Suppose the calendar holds $n$ bookings of length 1 with a free unit between each pair. Ask about a request of length 1 at some time $x$. Each path of comparisons ends with one unbroken range of values for $x$, and all of them get the same answer. Two booked units have a free unit between them, so they cannot share a path. The method therefore needs at least $n$ paths, and some path has at least $\log_2 n$ comparisons. The $O(\log n)$ check matches this bound.

The bound covers the check. The insertion into a Python list costs more, as the next part explains.

**Complexity:**

| Operation | Time | Note |
|---|---|---|
| `book`, rejected | $O(\log n)$ | Two neighbor checks follow the binary search. |
| `book`, accepted | $O(n)$ worst case | The list shifts its later elements in memory. |
| `cancel` | $O(n)$ worst case | The search is $O(\log n)$, and the deletion shifts elements. |
| `earliest_free` | $O(\log n + k)$ | Here $k$ is the number of bookings that the search passes. |
| `CapacityCalendar.book`, `PeakCalendar.book` | $O(n)$ worst case | The method touches every step inside the interval. |

Space is $O(n)$ in every class. A balanced search tree lowers an accepted `book` and a `cancel` to $O(\log n)$. The shift is one fast memory move, so it is not a problem at $q = 1000$.

**Variants:**

- **Cancel a booking:** Find the start with binary search, check that both endpoints match, and delete the entry. Starts are unique because stored bookings never overlap, so there is at most one candidate.
- **Earliest free slot:** Begin at `not_before`. If that time falls inside a booking, move to the end of that booking. Then look at the next booking. If the gap before it is too short, move to its end and repeat. The first gap that is long enough gives the smallest answer, because every earlier start was ruled out.
- **Limited double booking:** Checking two neighbors is no longer enough, because stored bookings may now overlap. Store the load as a step function: a sorted list of times, with the number of active bookings from each time to the next. A request is accepted when the highest load inside it is below the capacity. An accepted request adds a step at its start and at its end if they are missing, and raises the load between them by one.
- **Peak load:** Use the same step function and accept everything. Only moments inside the new booking gain load, so the new peak is the larger of the old peak and the highest load inside the new booking.

For capacity 2 there is a shorter classic answer. Keep one list of bookings and one list of double-booked pieces, and reject a request that overlaps a double-booked piece. The step function costs a little more code and works for any capacity.

**Follow-ups:**

1. **Is a simple method enough for q at most 1000?** Yes. The linear scan does at most about 500,000 pair tests in total. I would offer it first and then write the sorted version, because it is only a few lines longer and rejects in $O(\log n)$.
2. **What changes with millions of bookings?** The list insert becomes the slow part. On one laptop, 100,000 bookings in random order took 1.5 to 3 seconds with this code, and 400,000 took 24 to 61 seconds. The spread comes from other work on the machine. Four times the bookings cost about 16 to 20 times the time. I would move to a balanced search tree, such as `TreeMap` in Java, `std::map` in C++ or the third-party `SortedList` in Python. The two neighbor checks stay the same, with a floor lookup and a ceiling lookup.
3. **How do you support many rooms or people?** Keep one calendar per room in a dictionary from room id to calendar. Rooms are independent, so they can be split across machines by room id. A meeting with several people must check every calendar first and book only when all of them are free. That needs one transaction, or locks taken in a fixed order of ids to avoid deadlock.
4. **What about two requests at the same moment?** The check and the insert must act as one step. In one process, hold a lock per calendar around `book`. Across servers, send all requests for one calendar to one owner, or let the database enforce the rule. A client retry should carry a request id, so that a repeated request returns the first answer.
5. **How would you store it in a database?** In PostgreSQL I would use an exclusion constraint on the room id and a time range, for example `EXCLUDE USING gist (room_id WITH =, during WITH &&)`. It needs the `btree_gist` extension for the plain equality part. The range type `tstzrange` is half-open by default, so touching bookings are allowed. The database then rejects the second of two overlapping inserts, even when they run in parallel. I have not run this SQL here.
6. **What about time zones and repeating events?** Store one-time events as UTC instants and convert them only for display. Store a repeating event as a rule plus its local time zone, because its UTC time moves when daylight saving time changes. Expand the rule into real intervals for a limited window, such as the next year, and check each one. Decide with the interviewer whether one conflict rejects the whole series.

**Pitfalls:**

- Using $\le$ in place of $<$ in either neighbor check rejects touching bookings and breaks the source example.
- Checking only the left neighbor misses a request that runs into the next booking. Checking only the right neighbor misses the opposite case.
- Storing a rejected request makes later answers wrong. In the source example it would block [20, 30).
- Calling the whole method $O(\log n)$ is wrong for a Python list, because the insert is linear.
- Reading index $i - 1$ when $i = 0$ silently returns the last booking in Python. The code checks $i > 0$ first.
- The two-neighbor argument depends on stored bookings being disjoint. It fails for the capacity variant.

**How to say it in the interview:**

1. "Let me first check the scope. Do you want the booking class itself, or the design of a full calendar service?"
2. "Intervals are half-open, so touching is fine. Two intervals overlap when each one starts before the other one ends."
3. "The simple method compares a request with every booking. That is linear per request and already fits 1000 requests."
4. "Stored bookings never overlap, so if I keep them sorted by start, only the two neighbors of the new start can conflict. Binary search finds them."
5. Write `book`, then trace [10, 20), [15, 25), [20, 30) and test an exact gap fill and a covering request.
6. "The check is logarithmic, and the list insert is linear. A balanced tree fixes that for large data. Next I would add cancel, a capacity limit, or a lock for parallel callers."

**Source and reuse note:** The source example agrees with the stated rule, so the code needed no adjustment. The source page's own solution uses the same sorted list with two neighbor checks. The base class started from an earlier answer to an interval conflict question. The variants and follow-ups were written for this bank.
