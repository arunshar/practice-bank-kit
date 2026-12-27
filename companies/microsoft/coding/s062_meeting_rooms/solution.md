# s062 solution: Fewest meeting rooms (Meeting Rooms II variant)

The report gives only the title, so the first job in the room is to find out what the variant changes. The trend guide tags the question with intervals and a heap, so the heap form comes first here.

**Clarifying questions:**

- Can a meeting that starts at t use the room of a meeting that ends at t, or does the room need a break?
- Do you want only the count, or also a room for each meeting?
- Is the number of rooms free to grow, or is it fixed so that meetings may have to wait?
- Can the list be empty, and can a meeting have zero length?
- Is the input sorted, and may I sort a copy?

**Brute force:** The number of running meetings goes up only at a start, so the largest count is reached at some start time. For each of the $n$ starts, count the meetings with `s <= t < e`. This takes $O(n^2)$ time and $O(1)$ extra space. With $n = 100{,}000$ that is $10^{10}$ checks, which is too slow.

**Optimal approach:** Handle the meetings in order of start time. The key insight is that only one room matters for each new meeting, and it is the room that frees up first. If that room is still taken, then every room is taken.

1. Sort the meetings by start.
2. Keep a min-heap with one entry for each opened room. The entry is the end time of the latest meeting in that room.
3. For each meeting, look at the smallest end. If it is at or before the new start, replace it with the new end, because the meeting reuses that room.
4. If not, push the new end, because the meeting needs a new room.
5. Return the size of the heap, which is the number of rooms opened.

**Trace of the first example:**

| Meeting | Smallest end before | Action | Heap after |
|---|---|---|---|
| (0, 30) | none | open a room | 30 |
| (5, 10) | 30 | open a room | 10, 30 |
| (15, 20) | 10 | reuse the room | 20, 30 |

The heap holds 2 entries, so the answer is 2.

**Why it is correct:** Let $d$ be the largest number of meetings that run at one time.

- **At least $d$ rooms are needed:** Those $d$ meetings overlap at one moment, so each one needs its own room.
- **$d$ rooms are enough:** The method opens a room at time t only when every opened room holds a meeting that ends after t. Those meetings started at or before t, so they all run at t, and so does the new one. The number of rooms after this step is therefore at most $d$.

**Why it is optimal:** The room count is the smallest possible by the argument above. The time bound below holds for algorithms that learn about the times only by comparing them. Take $n$ meetings with a gap between each one and the next, so the answer is 1.

- Suppose that the algorithm never compares the end of one meeting with the start of the next one. These two times are neighbors in the sorted order of all $2n$ times. Swap their values. No other comparison changes, so the algorithm still answers 1. The two meetings now overlap, so the right answer is 2.
- So a correct algorithm must make all $n - 1$ of these comparisons, and their results fix the order of the meetings. The $n!$ possible orders must therefore reach $n!$ different leaves of the decision tree.
- A binary tree with $n!$ leaves has depth at least $\log_2(n!)$, which is $\Omega(n \log n)$. The method above matches this bound.

The times here are integers up to $10^9$, so a radix sort does not have to obey this bound. I would mention it and still use the built-in sort.

**Complexity:** The sort takes $O(n \log n)$ time. Each meeting does one heap operation, which costs $O(\log n)$. The total is $O(n \log n)$ time and $O(n)$ space.

**Alternative with two sorted lists:** The count needs only the number of running meetings, so it does not matter which end belongs to which start. Sort the starts and the ends separately. For each start, move a pointer past every end at or before it. Starts seen minus ends passed is the number of meetings running, and the answer is the largest value. The bounds are the same. The helper `_peak` uses this form, because the tie rule sits in one comparison and it also gives the time of the peak.

**Variants:**

1. **Inclusive ends:** Only the tie rule changes. An end equal to the current start is not passed, because that meeting still uses its room. The meetings (1, 3), (2, 5), (3, 6) then need 3 rooms, because all of them use time 3.
2. **A break between meetings:** Treat the break as part of the meeting, so each end becomes `end + gap`. The base method then works without any other change. With a gap of 5, the meeting (5, 10) frees its room at 15, which is just in time for (15, 20). With a gap of 6 it does not, so the answer becomes 3.
3. **A room for each meeting:** Keep one heap of free room numbers and one heap of pairs (end, room). Before each meeting, move every room that is free by its start into the free heap. Take the lowest free number, or open a new room when none is free. The correctness argument still applies, so this uses exactly $d$ rooms. The time is $O(n \log n)$.
4. **One person:** Sort by start and check that each meeting ends at or before the next start. If two meetings overlap, some neighboring pair overlaps too. To see this, take overlapping meetings i and j with i first in the sorted order. The meeting right after i starts no later than j does, so it also starts before i ends. The time is $O(n \log n)$.
5. **A fixed number of rooms:** Use the two heaps from variant 3, and start with every room number in the free heap.
   - If no room is free, pop the room that frees up first. The meeting ends at that free time plus its own length. A tie on the free time picks the lower room number, because the pair compares the room second.
   - With $k$ rooms, only the first $\min(n, k)$ can be used, so the code never builds a list for the others. The time is $O(n \log n)$ and the space is $O(n)$.
   - For 2 rooms and (0, 10), (1, 5), (2, 7), (3, 4), the third meeting runs in room 1 from 5 to 10. Both rooms then free up at 10, so the fourth takes room 0. Each room holds 2 meetings, and the tie gives room 0.

**Follow-ups:**

1. **The earliest busiest time:** Use the two sorted lists, and save the current start each time the best count strictly increases. The count goes up only at starts, so the earliest busiest time is a start. The strict comparison keeps the first one.
2. **Meetings that are booked one by one:** If they arrive in order of start, keep the heap, and each booking costs $O(\log n)$. If they arrive in any order, keep a map from time to change in count, with 1 added at the start and 1 subtracted at the end. A balanced tree over these times can store the sum and the largest prefix sum of each subtree. Each booking then takes $O(\log n)$, and the root holds the answer.
3. **A list that does not fit in memory:** Sort the starts and the ends as two external sorts on disk, and then read both files as streams. The sweep needs only one value from each file and a few counters. Another option is to split the time line into ranges, and to copy each meeting to every range that it touches. The answer is then the largest result over the ranges.
4. **Cores for virtual machines:** Add the core count at each start and subtract it at each end, and take the largest running sum. Ends go before starts at the same time. This gives the total cores needed if one pool serves everything. With separate hosts of fixed size, a machine must fit on one host, so the total is only a lower bound. Packing machines onto hosts contains bin packing, which is NP-hard, so I would use a heuristic such as first fit.

**Pitfalls:**

- Do not start coding the standard form before you ask what differs. The report says that a variant was asked.
- Choose the comparison from the tie rule. Using `<` where `<=` is needed gives two rooms for (1, 5) and (5, 9).
- Do not mix the two heap styles. This code replaces at most one entry per meeting, so the final size is the answer. If you pop every finished meeting, the size can fall, and you must return the largest size seen.
- Sort by start. Sorting by end suits a different question, which asks for the most meetings that one person can attend.
- In the version with a fixed number of rooms, a delayed meeting keeps its length. Its new end is the free time plus that length.

**How to say it in the interview:**

1. "I will confirm the rules first. Does a meeting that ends at 5 free the room for one that starts at 5, and do you want the count or the room for each meeting?"
2. "Checking every start against every meeting is quadratic. I can do better if I handle the meetings in order of start."
3. "For each meeting, I only need the room that frees up first, so I keep the end times in a min-heap. If the smallest end is at or before my start, I reuse that room. If not, I open a new one."
4. "I open a room only when all the others are busy at that moment. Those meetings all overlap, so no schedule can use fewer rooms."
5. "Let me run it on (0, 30), (5, 10), (15, 20). I open two rooms, the third meeting reuses the second room, and the answer is 2."
6. "The time is n log n and the space is linear. A cleaning break only shifts each end, and room numbers need a second heap of free rooms."
