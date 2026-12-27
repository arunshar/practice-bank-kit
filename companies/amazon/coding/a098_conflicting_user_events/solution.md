# a098 solution: Find conflicting events per user

The source page suggests grouping by user, sorting by time and comparing events within a window of width K. It also asks the candidate to settle the output form, the boundary at K and equal timestamps. The code, the region map and the explanations below are original.

**Clarifying questions:**

- Is the difference strictly less than K, or at most K?
- Should I return every pair, the events involved, or only a yes or no? A count or the users to flag are also possible.
- How should I name an event in the output, given that events have no ID? I would offer input positions.
- Is the input sorted by time, and can two events share a timestamp?
- Can one user have a very large share of the events?
- Are the timestamps integers, and are they in the same unit as K?

**Brute force:** Check the three rules on every pair of events. This takes $O(n^2)$ time and $O(1)$ extra space beyond the output. It is a good first statement and a good test oracle.

**Optimal approach:** Conflicts never cross users, so I group the events by user and sort each group by time. For the current event, the only earlier events that matter are less than K behind it. As time moves forward, that set gains events on the right and loses events on the left. This is a sliding window.

The key insight concerns the events in the same region. A plain window scan looks at every event in the window and skips those that share the region. If one user has $n$ events in one region within K, the scan does about $n^2/2$ checks and may report nothing. I avoid this by storing the window as a map from region to a queue of positions. The current event skips its own region in one step. Every other region in the map holds at least one event, so every other step produces a pair.

1. Group the events by user, keeping each input position.
2. Sort each group by timestamp.
3. For each event, remove events from the left while the difference is at least K. Delete a region when its queue becomes empty.
4. Pair the event with every position stored under a different region.
5. Add the event to the queue of its own region.

**Trace of example 1:** This is the timeline of ana with K = 10.

| Event | Time | Region | Removed | Window before pairing | Pairs |
|---|---|---|---|---|---|
| 0 | 100 | us | none | empty | none |
| 1 | 105 | eu | none | us: [0] | (0, 1) |
| 2 | 110 | eu | 0 | eu: [1] | none |
| 4 | 112 | ap | none | eu: [1, 2] | (1, 4), (2, 4) |

**Why it is correct:** Take a conflicting pair and look at the later event in sorted order. The earlier event has already been added. It has not been removed, because the time difference only grows from left to right and it is still below K. It sits under a different region, so the pair is reported. Each pair is reported only when its later event is processed, so it appears once. A reported pair satisfies all three rules by construction.

**Why it is optimal:** Let $P$ be the number of conflicting pairs. Writing the answer takes $\Omega(P)$ time. Reading the input takes $\Omega(n)$ time in the worst case. To see this, take $n \ge 2$ events of one user in one region at one time, with $K \ge 1$. The answer is empty. If an algorithm skips one event, changing that event's region creates a conflict that it misses. So the bound is $\Omega(n + P)$, and the scan after sorting matches it.

The remaining gap is the $O(n \log n)$ sort. With $K = 1$ and two regions, the problem asks whether two sets of numbers share a value. That problem is known to need $\Omega(n \log n)$ steps in the algebraic decision tree model, which covers comparison-based methods. Integer sorting or hashing falls outside that model, so I would not claim that the sort is needed in every model.

**Complexity:** The time is $O(n \log n + P)$ in expectation, because the code uses hash maps. Names count as constant-size. Each event enters and leaves the window at most once. The extra space is $O(n)$ apart from the $P$ output pairs. In the worst case $P$ is about $n^2/2$, and no method that lists every pair can avoid that cost. If the input is already in time order, the sort can be dropped and the time is $O(n + P)$.

**Variants:**

1. **Count only (`count_conflicts`):** Keep the window size and a counter per region. The current event conflicts with everything in the window except its own region, so add `window size - count[region]`. The time is $O(n \log n)$ and does not depend on $P$.
2. **Flag users (`users_with_conflicts`):** After sorting, comparing neighbors in time is enough. Suppose that two events conflict. The region changes somewhere between them, so some two neighbors have different regions. Those neighbors lie inside the same time span, so they are also less than K apart. The time is $O(n \log n)$.
3. **Flag events (`events_in_conflict`):** An event has a conflict exactly when the closest event with a different region, before or after it, is less than K away. A forward walk tracks the closest one before each event. If the previous event has a different region, it is the closest one. Otherwise the answer is the same as for the previous event. A backward walk handles the other side. The time is $O(n \log n)$, again without the factor $P$.
4. **Live stream (`ConflictMonitor`):** Events already arrive in time order, so no sort is needed. The monitor stores the same region map for each user. One queue over all users drops old events, so a user who goes quiet does not stay in memory. Each call costs amortized $O(1)$ plus the number of conflicts returned. Memory is proportional to the events from the last K time units.
5. **Yes or no (`has_conflict`):** The answer is yes exactly when some user is flagged, so the code reuses the neighbor check of variant 2. It takes $O(n \log n)$ time. The code validates and sorts all input before it answers, so a bad event raises even when an earlier pair already conflicts.

**Follow-ups:**

1. **One user with 100,000 events in one region within K:** The plain window scan would do about $5 \cdot 10^9$ checks and report nothing. The region map skips the whole region in one step, so the scan stays linear. A test in this folder covers this shape with 30,000 events.
2. **The rule becomes "at most K":** The removal test changes from `>= K` to `> K`, and the neighbor tests change from `< K` to `<= K`. With integer timestamps, calling the same code with K + 1 does the same thing. K = 0 would then report equal timestamps in different regions.
3. **The events do not fit on one machine:** Partition by a hash of the user, because conflicts never cross users. Each worker sorts its part, on disk if needed, and scans it. One very active user can overload a worker. I would split that user's timeline into time ranges and give each range a copy of the events from the K units before it. A worker reports a pair only when the later event is in its own range, so no pair appears twice.
4. **Late events:** Decide on a maximum lateness L with the interviewer. Keep each user's recent events sorted by time. A late event must look both ways, from less than K before it to less than K after it. An event can be deleted once no accepted arrival can be within K of it, which means it is at least K + L older than the newest timestamp. Events later than L go to a separate path for a batch job to repair.
5. **Account-security alert:** Two regions within a short time suggest a shared or stolen account. A VPN, a phone on a mobile network and a laptop at work can all cause false alarms. One fixed K is also crude, because nearby regions need less travel time than distant ones. I would make K depend on the pair of regions and use known devices as another signal. For alerts, flagged users or events are more useful than every pair, because the pairs can grow with the square of the events.
6. **Against checking every pair:** The all-pairs check does about $n^2/2$ comparisons for every input. My method sorts and then does work in proportion to the pairs it reports. It is no better in the worst case when about half of a user's events are in each of two regions, all within K. Then about $n^2/4$ pairs conflict, and listing them is quadratic for any method. A count or a set of flagged events avoids that cost.
7. **First test:** I would use one user with two close events in one region, and a second user with two close events in different regions. Only the second pair may appear. Then I would move the second pair to a gap of exactly K and expect an empty result. Example 4 is the first half of this test.

**Pitfalls:**

- Comparing only neighbors in time misses pairs. With regions eu, eu, us at times 1, 2, 3, the pair (first, third) is lost. Neighbors are enough only for the yes or no answer per user.
- Using `>` in the removal test keeps events that are exactly K apart.
- Leaving empty regions in the map brings back quadratic work when a user visits many regions.
- Sorting loses the input positions unless each event carries its own.
- After sorting, the earlier event may have the larger input position, so the pair needs its two positions put in order.
- With K = 0, the removal loop can run past the end of the window unless it stops when the window is empty.

**How to say it in the interview:**

1. "A conflict needs the same user, different regions and a gap below K. I will treat a gap of exactly K as no conflict and return pairs of input positions. Is that right?"
2. "Checking every pair is quadratic. Conflicts never cross users, so I will group by user and sort each group by time."
3. "Then I slide a window that holds the events less than K behind the current one."
4. "If I scan the whole window, many events in one region cost quadratic time for no output. So I store the window by region and skip the current region in one step."
5. "The total is n log n for the sort plus the number of pairs, and I need at least the number of pairs to print them."
6. "I will trace the boundary case, equal timestamps and a pair with another event between them. If you only need a count or flagged users, I can drop the cost of listing pairs."
