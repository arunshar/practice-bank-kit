# u124: Finish time of round trips between two timetables

**Clarifying questions:**

- Does the clock start at 0? The source example suggests it.
- Can I use a departure at the exact moment when I arrive? Yes, the source asks for the next departure at or after the current time.
- What should I return when no departure is left? The source does not say. I return `None`.
- Are both lists sorted? The source says yes. May they contain equal times? I assume yes.
- How large can the mission count be compared with the lists?

**Brute force:** For every leg, scan the whole timetable and take the first time that is not earlier than the current time. With $m$ missions, $p$ departures from A and $q$ from B, this takes $O(m(p + q))$ time and $O(1)$ extra space.

**Optimal approach:** Simulate the trips, and remember where the last search stopped. The clock only moves forward, so a departure that is already in the past never becomes useful again. Keep one pointer in each list.

1. Move the pointer in `a_times` past every time that is smaller than the clock. If the list ends, return `None`.
2. Set the clock to that departure plus 100.
3. Do the same in `b_times`, and set the clock to that departure plus 100.
4. Repeat this for every mission, and return the clock.

On the source example the clock takes the values 0, 100, 201, 400 and 540.

**Why it is optimal:** The simulation follows the rules, which always take the next departure. This is also the earliest finish for a traveler who may skip departures. Leaving no later means arriving no later, and then the next departure is no later either. So by induction the earliest choice is at least as good on every leg. The pointers read each entry only once, but I do not claim a lower bound. The lists are sorted, so a binary search can read fewer entries when there are few missions.

**Complexity:** The pointers move at most $p + q$ steps in total. Every completed mission uses its own departure from A, so the loop runs at most $\min(m, p) + 1$ times. The time is therefore $O(p + q)$ for any mission count, and the source's bound $O(m + p + q)$ also holds. The extra space is $O(1)$. Checking that the lists are sorted takes $O(p + q)$ time as well.

**Binary search instead of pointers:** The source mentions this option. It calls it a little slower and easier to debug. Call a binary search on each list for every leg, which is `bisect_left(a_times, now)` in Python. With $k$ simulated missions it takes $O(k (\log p + \log q))$ time. That is better than the pointers when $k$ is small and the lists are long and already known to be sorted. It is worse when the trips use most of the departures.

**Variants:**

1. **Other leg times and another start:** Only the two added constants and the first value of the clock change, and the bounds stay the same. The legs must be at least 1. With two legs of length 0 the clock could stand still, and the same departure would serve many missions.

**Follow-ups:**

1. **Many questions about the same timetables:** The departure from A decides everything that happens next. So each departure $i$ has one arrival time back at A and one next departure. Two pointers fill both lists in $O(p + q)$ time. Then store where you are after 1, 2, 4, 8 and more missions. A question finds its first departure by binary search and combines the jumps for the binary digits of `missions - 1`. The setup takes $O(p \log p + q)$ time and $O(p \log p)$ space. Each question takes $O(\log p)$ time. A mission count above $p$ returns `None` at once.
2. **Skipping a departure:** It never helps. A later departure arrives later, and the set of departures that can still be caught only gets smaller. The tests compare the answer with a full search over all choices on small inputs.
3. **A timetable that repeats every day:** Treat the next-departure rule as a map on the $p$ daily departures from A, and store the days that pass with each step. Some departure must repeat within $p + 1$ missions, so the trips enter a cycle. Find the cycle, skip whole cycles by multiplication, and simulate the rest. This takes $O(p + q)$ time when neither leg lasts longer than a day. Longer legs add their whole days by division. The doubling table from follow-up 1 works too, with $O(p \log m)$ setup.
4. **The latest start for a deadline:** Run the same idea backward. Take the last departure from B that is at most the deadline minus 100. Then take the last departure from A that is at most that time minus 100. Use that time as the new deadline, and repeat this once for each mission. If a list has no such departure, the deadline cannot be met. The pointers now move from the right end to the left.

**Pitfalls:**

- Using a strict comparison misses a departure at the exact moment of arrival. The third example catches this.
- Starting each search again from index 0 gives the right answer, but it loses the linear bound.
- The pointer must stop at the end of the list. Reading `a_times[i]` without that check fails on the second example.
- The two lists need separate pointers. The index in one list says nothing about the index in the other.
- In Java or C++, add the leg time in 64 bits if the times can be close to the 32-bit limit.

**How to say it in the interview:**

1. "I simulate the trips. The state is the clock and my position in each timetable."
2. "I will confirm two rules. A departure at the arrival time is allowed, and I return `None` when no departure is left."
3. "The clock never goes back, so neither pointer does. Each list is read once, whatever the mission count is."
4. "I trace the example: 0, 100, 201, 400, 540."
5. "Then I test an exact touch, a departure missed by one unit, and a list that runs out."
6. "If you ask many questions about one timetable, I can store jumps of 1, 2, 4 and more missions and answer each in logarithmic time."
