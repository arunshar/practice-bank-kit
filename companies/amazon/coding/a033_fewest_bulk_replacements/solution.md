# a033: solution

Here $n$ is the number of elements and $k$ is the number of distinct values. The span of a value runs from its first position to its last position.

The source gives only a short summary, so there was no source example to check. Every result here was checked against a brute force instead.

**Clarifying questions:**

- Does one operation change every element equal to `x`, wherever it sits in the array?
- Is the cost the number of operations, and not the number of changed elements?
- Must the final runs be sorted, or is any order fine?
- May `y` be a value that is not in the array? The answer turns out to be the same either way.
- Can values be negative or very large? I use a hash map, so both are fine.

**Brute force:** Run a breadth-first search over whole arrays, where each edge is one operation. Only the equality pattern of the array matters, so there are at most $B_k$ different patterns, where $B_k$ is the Bell number (the count of ways to partition $k$ values into sets). Each pattern has $O(k^2)$ operations and each one takes $O(n)$ to apply, so the time is $O(B_k \cdot k^2 \cdot n)$. The tests run a level-by-level search of this kind on small rows, without merging equal patterns.

**Optimal approach:** The key insight is that values with overlapping spans must end up equal. If a 1 sits on both sides of a 2, the 1s form one run only when the 2 matches them. This carries through chains. If A overlaps B and B overlaps C, all three must match, even when A and C never overlap.

The source tags the question as a graph problem, and this is the graph. Each distinct value is a node, and two nodes share an edge when their spans overlap. Each connected component must become one value. A component with $c$ values needs $c - 1$ operations, so the answer is $k$ minus the number of components.

No explicit graph is needed, because spans on a line can be merged in one walk.

1. Record the last position of each value in one pass.
2. Walk the array again and look only at first appearances. Keep `reach`, the furthest last position in the current group.
3. If a new value starts after `reach`, it opens a new group. Otherwise it joins the current group and may extend `reach`.
4. Add the number of values minus 1 for each group.

For `[4, 1, 4, 2, 2, 6, 2, 6]`, the spans are 4 at 0 to 2, 1 at 1, 2 at 3 to 6, and 6 at 5 to 7. The groups are {4, 1} and {2, 6}. The answer is $4 - 2 = 2$.

**Why it is optimal:** The argument has three parts, and $g$ is the number of groups.

- **A group must become one value:** Take two neighboring positions $p$ and $p + 1$ inside a group. The walk did not open a new group at $p + 1$, so some value $v$ occurs at or before $p$ and also at or after $p + 1$. All copies of $v$ change together, so they are equal at the end. That final value forms one run, and the run covers both $p$ and $p + 1$. Every neighboring pair in the group is therefore equal at the end.
- **Lower bound:** The finished array has at most $g$ distinct values. One operation removes at most one distinct value, because only `x` disappears. Going from $k$ values down to at most $g$ takes at least $k - g$ operations.
- **Upper bound:** In each group, turn every other value into one kept value. This uses $k - g$ operations. Each group then fills its own block of positions with a value that no other group holds, so the array is finished.

**Complexity:** The time is $O(n)$ on average with hash maps, and the extra space is $O(k)$.

**Variants:**

1. **Return the operations:** Keep the first value of each group and output `(x, kept)` for every other value in it. The list has $k - g$ entries, so it is as short as possible. The time is $O(n)$.
2. **Break ties by changed elements:** Keep the most frequent value in each group. A group with $s$ elements and largest count $m$ then has $s - m$ changes. No plan does better, because the group ends with one value, at most $m$ elements hold that value at the start, and every other element changes at least once. The kept value does not affect the number of operations, so both numbers are smallest together.
3. **Values on a ring:** Cut the ring open at each boundary, solve the plain problem and take the smallest answer. This is valid in both directions. A finished row is also a finished ring, so no cut gives an answer that is too small. In the other direction, take a best finished ring. If it has two or more runs, cut it where two runs meet, and the row is finished too. If it holds one value, any cut works. Cuts between equal neighbors can be skipped. Such a cut puts the same value at both ends of the row, so everything falls into one group. That gives $k - 1$, which is the largest answer any cut can give. The time is $O(n^2)$ on average and the space is $O(n)$, which suits the ring limit of 2000 elements.

The ring variant also has a faster randomized version, which I did not implement. Give the copies of each value random numbers that sum to 0, and take prefix sums. Two cuts can both be used when the stretch between them holds all copies or no copies of each value, and then their prefix sums match. The largest set of equal prefix sums gives the number of groups in $O(n)$ expected time. It has a small chance of a false match.

**Follow-ups:**

1. **Elements arrive one at a time:** Keep a stack with the start position of each group. A new value pushes its own group. A repeated value with first position $f$ now spans from $f$ to the current position, so pop every group that starts after $f$. The answer is the number of distinct values minus the stack size. Each group is pushed once and popped at most once, so the total time is $O(n)$. The answer never goes down as elements arrive.
2. **Values from outside the array:** They are allowed and they never help. An operation that writes a new value removes one distinct value and adds another, so the distinct count does not fall. The lower bound above already covers this case.
3. **A different price:** Yes, one plan is best under both prices. Keep the most frequent value in each group. It uses $k - g$ operations and also reaches the a018 minimum for changed elements. The reverse does not hold, because a plan with the fewest operations may keep a rare value and change more elements than needed.
4. **Data on many machines:** Each machine sends the first and last global position of each value that it holds. The combiner takes the smallest first and the largest last for each value. It then sorts the $k$ spans by first position and merges the overlapping ones. The network traffic depends on the distinct values per machine, not on $n$. After the summaries are combined, the merge takes $O(k \log k)$ time.

**Pitfalls:**

- Checking only pairs of overlapping values misses chains. In `[1, 2, 1, 3, 2, 3]`, the values 1 and 3 do not overlap, yet 2 joins them.
- Counting the values that are broken into several runs gives a wrong answer. In `[1, 2, 3, 1]` only one value is broken, but two operations are needed.
- Returning the number of changed elements solves a018 and not this question.
- Merging blocks that only touch gives an answer that is too large. `[1, 1, 2, 2]` needs 0 operations.
- Setting `reach` to the newest last position, without taking the maximum, breaks on nested spans such as `[1, 2, 3, 2, 4, 1]`.
- Using a list indexed by value fails on negative values, because Python reads from the end of the list.

**How to say it in the interview:**

1. "One operation counts as one, even if it changes many elements, and any order of runs is fine. Let me confirm both."
2. "If a value appears on both sides of another value, the two must end up equal. So overlapping spans must merge, and chains of overlaps merge too."
3. "I can see this as a graph on the distinct values. The answer is the number of distinct values minus the number of connected components."
4. "One operation removes at most one distinct value, so that count is a lower bound. Merging each component into one kept value reaches it."
5. "I do not need to build the graph. I record last positions, then walk once and keep the furthest reach. That is linear time."
6. "Let me trace `[1, 2, 1, 3, 2, 3]`. All three spans form one chain, so the answer is $3 - 1 = 2$. Then I check an empty array and touching runs."
