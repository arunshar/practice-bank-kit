# Solution for l049: roller coaster boarding simulation

The source gives only a short summary with no examples. The group rule and all examples here are my own choices, and `question.md` lists them.

**Clarifying questions:**

- Must a group ride on one train, sit in one row, or only sit near each other? May two groups share a row?
- Is the line strict, or may a smaller group pass a group that does not fit?
- Is the turnaround charged between rides only, or also before the first ride and after the last one?
- What should happen to a group that is larger than the train?
- Does utilization count the seats that the rule leaves empty?
- Are all groups present at the start, or do they arrive over time?
- How much may I use the AI assistant, and must I choose the algorithm myself?

**Brute force:** Build a grid of seats for each ride and seat people one by one. Then remove the seated groups from a list and repeat. Rebuilding the line after each ride costs $O(n)$, and there can be $n$ rides, so the line work alone is $O(n^2)$. The seat grid adds $O(\text{rows})$ work or more for each group. The tests use this model as the reference.

**Optimal approach:** Turn each group into the number of rows it needs, which is $\lceil g / s \rceil$ for group size $g$ and $s$ seats per row. After that step, single seats no longer matter, because no other group can use the empty seats in those rows. Now walk the line once and keep one number, the free rows on the current train. If the next group fits, subtract its rows. If it does not fit, start a new ride with all rows free.

All other outputs follow from the list of rides. Ride $k$ (counting from 0) starts at $k \cdot (\text{ride} + \text{turnaround})$. The total time is the last start plus one ride time. The utilization is the sum of the group sizes divided by $\text{rides} \cdot \text{rows} \cdot \text{seats}$. This split into "plan the rides" and "compute the report" lets every rule reuse the same report code.

**Why it is optimal:** The boarding rule fixes the schedule, so correctness means following the rule. The schedule also has the fewest rides among all schedules that keep the line order. Compare it with any other ordered schedule. After the first ride, ours has carried at least as many groups, because it stopped only when the next group could not fit. Suppose ours is not behind after $k$ rides. In ride $k + 1$ the other schedule carries a run of groups that ends at some group $j$. If ours has not already passed $j$, then the groups from our front to $j$ are part of that run, so they fit on our train too. So ours is never behind, and it finishes no later. A test checks this claim against every way to cut a short line.

The running time cannot be better than linear in the worst case. Suppose an algorithm answers a valid input without reading some group size. That size could have been larger than the train, and then the right answer is `ValueError`. So every size must be read.

**Complexity:** The time is $O(n)$ for $n$ groups. The report uses $O(n)$ space because it lists every group. The ride count alone needs $O(1)$ extra space.

**Variants:**

- **`share_rows`:** The need of a group is its size, and the budget is the number of seats on the train. The same loop solves it in $O(n)$.
- **`same_row`:** Run the same loop with a row as the bin and the seats in a row as the budget. Then cut the list of filled rows into trains of `rows` rows. This costs $O(n)$. The rule that the loader never returns to an earlier row matters. With 4 seats and 2 rows, the line `[3, 2, 1, 2]` needs 2 rides under this rule. A loader that may go back could seat 3 and 1 in one row and 2 and 2 in the other, so 1 ride is enough.
- **`split`:** Every train except the last is full, so the count is $\lceil \text{people} / \text{capacity} \rceil$. Listing the rides costs $O(n + \text{rides})$. If only the count is needed for a very large group, use the formula.
- **Passing in line:** The direct method scans the line once per ride and costs $O(n \cdot \text{rides})$. The code uses a different view that gives the same rides. A group boards the first ride that has enough free rows when the scan reaches it, and only earlier groups in line can have taken rows before it. So each group, in line order, goes to the earliest ride with enough free rows. This is the first-fit rule from bin packing. A max tree over the rides finds that ride in $O(\log n)$, so the total is $O(n \log n)$.
- **Arrival times:** The next start is the later of two moments, which are when the train is ready and when the front group arrives. Then board groups in order while they have arrived and they fit. Each group is handled once, so the time is $O(n)$. The code jumps from ride to ride and never ticks through idle time.
- **Free order:** This is bin packing, which is NP-hard in general. For up to 16 groups, a table over subsets works. For each subset it stores the smallest pair (rides used, rows used on the last ride). Fewer rides is better, because one more ride can hold anything that a partly filled ride can hold. The cost is $O(2^n \cdot n)$ time and $O(2^n)$ space.
- **Rejoining the line:** The order around the circle of groups never changes, so the front group describes the whole state. Two pointers compute the next front and the rider count for every possible front in $O(n)$. There are only $n$ fronts, so some front repeats after at most $n$ rides. From then on the rides repeat in a cycle, and one division jumps over all full cycles. The cost is $O(n)$ for any ride limit.
- **Time accounting:** Charging every ride adds exactly one turnaround when there is at least one ride.

**Follow-ups:**

1. **Is passing ever worse?** It is not, when all groups wait at time 0 and use their own rows. Let the strict line produce rides $B_1, B_2, \dots$. The claim is that passing puts each group of $B_j$ on ride $j$ or earlier. Assume this holds for all earlier rides. Then ride $j$ is still empty when the first group of $B_j$ is placed. All groups of $B_j$ fit on one train together, so each of them finds room on ride $j$ if it found none earlier. So no group starts later, and the ride count does not grow. The tests check this on random lines. The argument does not cover arrival times, because then a ride can leave before a group is present.
2. **How can utilization rise fairly?** The first step is to measure where seats are lost. Seats lost inside a group's rows call for a rule that lets groups share rows or for a single-rider line. Rows lost at the end of a ride call for passing, which delays nobody in the model of follow-up 1. Free order can save more rides, but a large group could wait very long, so I would cap how many times a group may be passed.
3. **What changes with several trains?** Let $T$ be the ride time, $L$ the turnaround, and $k$ the number of trains with one shared platform. Ride $i$ can start when the platform has finished loading it, and when its own train is back. So $\text{start}_i = \max(\text{start}_{i-1} + L,\ \text{start}_{i-k} + T + L)$, where the second term applies only for $i \ge k$. The boarding plan does not change, only the clock does. More trains stop helping once $k \cdot L \ge T + L$, because the platform is then the limit. I have not coded this follow-up.
4. **What about an endless line?** Keep a queue and make the simulator a generator that yields one ride at a time. Store running sums for people, rides and waiting time, so the memory depends only on the current line. Report the figures per time window, because an average over all time hides a busy hour.
5. **How do I test code that an assistant wrote?** I write the examples by hand before I read the code. I add a slow model that seats people one by one and compare it with the fast code on random small inputs. I also check facts that must hold, such as every group riding once and utilization staying at or below 1. Then I read the boundary comparisons myself, because the exact fit is the easiest place for a mistake.

**Pitfalls:**

- Dividing the total number of people by the capacity gives the ride count only under the `split` rule.
- Rounding down when computing rows gives a group too few rows. Integer code such as `(size + seats - 1) // seats` avoids floats.
- The turnaround is charged one time fewer than the ride. With zero rides, the naive formula gives a negative time.
- A group that can never fit makes a naive loop run forever. Check the sizes before the simulation starts.
- Computing utilization with no rides divides by zero.
- In the arrival variant, a group that arrives exactly at the start must board. The comparison is `<=`.
- In the rejoin variant, a small line must not board twice on one ride. The window over the circle is limited to $n$ groups.
- `list.pop(0)` costs $O(n)$ in Python. Use an index or `collections.deque`.

**How to say it in the interview:**

1. "The text is long, so I will first restate the inputs, the outputs and the group rule. I will also ask how much I may use the assistant."
2. "I will settle three points now. They are the exact group rule, whether the line is strict, and where the turnaround is charged."
3. "Each group becomes a number of rows. One pass over the line with a counter of free rows gives the rides in linear time."
4. "I will keep the ride plan apart from the report. A new group rule then changes only the plan."
5. "I will ask the assistant for one part at a time and run my own small examples after each part. They cover an exact fit, an empty line and a group that is too large."
6. "Next I can add passing, arrival times or repeated rides. Passing never delays a group here when everyone waits at the start, and I can show why."
