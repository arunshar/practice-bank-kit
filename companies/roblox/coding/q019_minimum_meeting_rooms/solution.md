# q019 solution: Fewest meeting rooms

**Clarifying questions:**

- Can a meeting that starts at t use the room of a meeting that ends at t?
- Can the list be empty, and should the answer then be 0?
- Can a meeting have zero length, or is start always before end?
- Is the input sorted, and may I sort a copy?
- Do you want only the count, or also a room for each meeting?

**Brute force:** The number of running meetings goes up only at a start, so the largest count is reached at some start time. For each of the $n$ starts, count the meetings with `s <= t < e`. This takes $O(n^2)$ time and $O(1)$ extra space. With $n = 100{,}000$ that is $10^{10}$ checks, which is too slow.

**Optimal approach:** The key insight is that the answer is the largest number of meetings that run at one time. To count them, I do not need to know which end belongs to which start. At time t, the count is the number of starts at or before t minus the number of ends at or before t.

1. Sort all starts in one list and all ends in another list.
2. Walk through the starts in order. The variable `opened` counts the starts seen so far.
3. For each start, move the end pointer forward past every end that is at or before this start. The variable `finished` counts those ends.
4. The number of running meetings is `opened - finished`. Keep the largest value seen, and return it.

**Trace of the main example:** The starts are 0, 5, 15 and the ends are 10, 20, 30.

| Start | Ends passed | Opened | Finished | Running | Best |
|---|---|---|---|---|---|
| 0 | none | 1 | 0 | 1 | 1 |
| 5 | none | 2 | 0 | 2 | 2 |
| 15 | 10 | 3 | 1 | 2 | 2 |

**Why it is correct:** Let $d$ be the largest number of meetings that run at one time.

- **At least $d$ rooms are needed:** Those $d$ meetings overlap at one moment, so each one needs its own room.
- **$d$ rooms are enough:** Handle the meetings by start time, and open a new room only when every open room is taken. When a room is opened at time t, every room opened before is holding a meeting that runs at t. The new meeting also runs at t. So the number of open rooms never goes above $d$.
- **The index is safe:** The meeting that owns the current start ends later than that start. So the end pointer stops before it leaves the list.

**Why it is optimal:** The bound below holds for algorithms that learn about the times only by comparing them. Take $n$ meetings with a gap between each one and the next, so the answer is 1.

- Suppose that the algorithm never compares the end of one meeting with the start of the next one. These two times are neighbors in the sorted order of all $2n$ times. Swap their values. No other comparison changes, so the algorithm still answers 1. The two meetings now overlap, so the right answer is 2.
- So a correct algorithm must make all $n - 1$ of these comparisons, and their results fix the order of the meetings. The $n!$ possible orders must therefore reach $n!$ different leaves of the decision tree.
- A binary tree with $n!$ leaves has depth at least $\log_2(n!)$, which is $\Omega(n \log n)$. The method above matches this bound.

The times here are integers, so a radix sort does not have to obey this bound. It would sort in $O(n)$ time if the times had a fixed number of digits. I would mention it and still use the built-in sort.

**Complexity:** Sorting takes $O(n \log n)$ time. The walk takes $O(n)$ time, because each pointer only moves forward. The two lists take $O(n)$ space.

**Alternative with a heap:** Sort the meetings by start and keep a min-heap of the end times of rooms in use. Pop every end at or before the new start, push the new end, and record the largest heap size. The bounds are the same. The listing tags this problem with both heap and sorting, so be ready to explain either form. The heap form is the better base when the interviewer wants room numbers, and `assign_rooms` is built on it.

**Variants:**

1. **Concurrent processes:** The sweep is the same, and only the tie rule changes. With closed intervals, an end equal to the current start is not passed, because that process still runs. The intervals [1,3], [2,5] and [3,6] give 3 with closed ends and 2 with half-open ends. I would ask for the rule before I write the comparison. With events in one list, closed ends mean that starts sort before ends at the same time. Half-open ends mean the opposite.
2. **One person:** Sort by start and check that each meeting ends at or before the next start. If two meetings overlap, some neighboring pair overlaps too. To see this, take overlapping meetings i and j with i first in the sorted order. The meeting right after i starts no later than j does, so it also starts before i ends. The time is $O(n \log n)$ and the space is $O(n)$. This is the same as asking whether the room count is at most 1.
3. **Numbered rooms:** Sort the meetings by start. Keep one heap of free room numbers and one heap of pairs (free time, room).
   - Before each meeting, move every room that is free by its start into the free heap. Then take the lowest number.
   - If no room is free, pop the room that frees up first. The meeting ends at that free time plus its own length. A tie on the free time picks the lower room number, because the pair compares the room second.
   - With $k$ rooms, only the first $\min(n, k)$ can be used, so the code never builds a list for the others. The time is $O(n \log n)$ and the space is $O(n)$.
   - For 2 rooms and (0, 10), (1, 5), (2, 7), (3, 4), the third meeting runs in room 1 from 5 to 10. Both rooms then free up at 10, so the fourth takes room 0. Each room holds 2 meetings, and the tie gives room 0.

**Follow-ups:**

1. **Could the method return zero:** It returns zero only when there are no meetings. The first start always gives `opened = 1` and `finished = 0`, so the best value becomes 1. The risk is in returning the running count at the end of a sweep over all events. Every meeting has ended by then, so that count is 0. I return the largest count seen, and I would show it with the main example.
2. **A room for each meeting:** Use the two heaps from the numbered-room version, and open a new room when no room is free. The correctness argument above shows that this uses exactly $d$ rooms. The time is $O(n \log n)$.
3. **The earliest busiest time:** Save the current start each time the best count strictly increases. The count goes up only at starts, so the earliest busiest time is a start. The strict comparison keeps the first one.
4. **Meetings that arrive one at a time:** If they arrive in order of start, keep the min-heap of ends, and each arrival costs $O(\log n)$ amortized. If they arrive in any order, keep a map from time to change in count: add 1 at the start and subtract 1 at the end. A balanced tree over these times can store the sum and the largest prefix sum of each subtree. Each insertion then takes $O(\log n)$, and the root holds the answer.
5. **A list that does not fit in memory:** Sort the starts and the ends as two external sorts on disk, and then read both files as streams. The sweep needs only one value from each file and three counters. Another option is to split the time line into ranges, and to copy each meeting to every range that it touches. The answer is then the largest result over the ranges.

**Pitfalls:**

- Return the largest count, because the running count falls again after the peak. The meetings (0, 3), (1, 3), (2, 3), (8, 9) show this.
- Choose the comparison from the tie rule. Using `<` where `<=` is needed gives two rooms for (1, 5) and (5, 9).
- Both pointers only move forward. The number of running meetings can go down, but the end pointer does not.
- Another common form uses one `if` in place of the `while` and counts the rooms opened, and that counter never goes down. It is also correct. Do not mix the two forms.
- Sort the ends on their own. Sorting pairs by start does not put the ends in order.

**How to say it in the interview:**

1. "I will confirm the tie rule first. A meeting that ends at 5 frees the room for one that starts at 5."
2. "The answer is the largest number of meetings that run at once. We need that many rooms, and opening a room only when all are taken never uses more."
3. "Checking every start against every meeting is quadratic. I can sort the starts and the ends separately and walk through both once."
4. "At each start I pass the ends that are at or before it. Starts seen minus ends passed is the number running, and I return the largest value."
5. "Let me run it on (0, 30), (5, 10), (15, 20). The counts are 1, 2, 2, so the answer is 2. For touching meetings I get 1, and for an empty list I get 0."
6. "The time is n log n for the sort, and the space is linear. If you want room numbers, I would switch to a heap."
