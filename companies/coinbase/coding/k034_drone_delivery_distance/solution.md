# k034: Solution

**Clarifying questions:**

- Does "total distance" count only the carried part, or the carried part plus the flights?
- Does the drone always fly 10 units, or may I choose where it lands?
- What happens when no station lies ahead? I assume the person carries the package to `target`.
- May the drone fly past `target`, and does the extra part count?
- Are the stations sorted, and can they repeat?
- How large are `target` and the station list?

**Brute force:** Move the package one unit at a time. At each position, check whether it holds a station. If it does, jump forward by 10, and otherwise walk 1 unit. With a set of stations this costs $O(n + T)$ time and $O(n)$ space, where $n$ is the station count and $T$ is `target`. It is too slow when $T$ is about $10^{18}$. The test file uses it as the reference.

**Optimal approach:** Sort the stations and scan them once. The package only moves forward, so a station behind it never matters again. Skip each such station. For the next station $s$ that is at or ahead of the package and before $T$, add $s - \text{current}$ to the carried distance. Then set `current` to $s + 10$. When no usable station is left, add $\max(0, T - \text{current})$. The work depends on the number of stations and not on $T$.

**Why it is optimal:** The process is fixed, so the base problem has nothing to optimize. The only question is how fast we can simulate it. Unsorted input must be read in full, because one unread station at position 0 can change the answer. So $\Omega(n)$ time is needed. The scan reaches $O(n)$ on sorted input. On unsorted input, this solution pays $O(n \log n)$ for sorting. I have not proved that sorting is required.

**Complexity:**

- Time is $O(n \log n)$ with the sort, and the scan alone is $O(n)$.
- Space is $O(n)$ for the sorted copy, which keeps the caller's list unchanged.
- The number of flights is at most $\min(n, \lceil T/10 \rceil)$, because each flight uses a new station and advances 10 units.

**Variants:**

- **Carried plus flown:** Count the flights $f$ and return the carried distance plus $10f$. If the interviewer says that a flight stops at `target`, the sum is exactly $T$. Each unit from 0 to $T$ is then walked or flown exactly once. Say this aloud, because it suggests that the interviewer may mean something else.
- **Raw input:** Split the text into tokens, check for ASCII digits and check the station count.
- **Free landing point:** See follow-up 1.
- **Many targets:** See follow-up 2.

**Follow-ups:**

1. **Are full flights best for carrying the least?** No. Take $T = 19$ with stations 0 and 9. A full flight from 0 lands at 10, passes station 9 and leaves 9 units to carry. Landing at 9 and flying again carries nothing. A unit can be flown only if it lies in some $[s, s+10]$. So the flown distance is at most the length of the union of these intervals inside $[0, T]$. We can reach that bound. Walk to the first station. If another station is within reach ahead, land on it. Otherwise fly the full 10. So the answer is $T$ minus the union length, found in one pass over the sorted stations.
2. **Many targets with fixed stations:** Run the process once with no target. Record each takeoff, each landing and the carried distance so far. For a target $T$, binary search for the number $k$ of takeoffs before $T$. The answer is $W_k + \max(0, T - L_k)$. Here $W_k$ is the carried distance up to takeoff $k$, and $L_k$ is the landing after it. The cost is $O(n \log n)$ once, then $O(\log n)$ for each target.
3. **Huge target, few stations:** The number of loop steps does not depend on $T$. Python integers do not overflow. In Java or C++, use a 64-bit type.
4. **Sorted input and few flights:** Binary search for the first station at or after `current` on each round. This costs $O(f \log n)$ for $f$ flights. It beats the scan when $f$ is much smaller than $n / \log n$.
5. **Stations arriving in increasing order:** Keep `current` and the carried distance. Ignore a station behind `current` or at or beyond `target`. Otherwise apply the same update. Each arrival costs $O(1)$, and the reported answer adds $\max(0, T - \text{current})$.
6. **A range per station:** For the fixed process, sort pairs of position and range, and use that station's range for the landing. With duplicate positions, ask which range applies, or take the largest. For the free landing version, the intervals become $[s, s + r_s]$, and the same left-to-right merge works.

**Pitfalls:**

- Using $s > \text{current}$ instead of $s \ge \text{current}$ misses a station at the current position.
- Carrying the package all the way to a station beyond `target` overcounts.
- Forgetting the case with no station ahead crashes or loops forever.
- Forgetting to sort gives wrong answers on unsorted input.
- Returning the sum with flights gives 25 on the source example, and the source output is 5.
- Assuming that full flights minimize carrying is wrong, as follow-up 1 shows.

**How to say it in the interview:**

1. "The package only moves forward. Before I code, what does total distance include?"
2. "I will confirm that each flight covers the full 10 units, and that the person finishes on foot if no station is left."
3. "Stepping one unit at a time costs time proportional to `target`. I can jump from station to station."
4. "I sort the stations, scan once, skip the ones behind me and update the position after each flight."
5. "That is $O(n \log n)$ time. In the example I carry 0, fly to 10, carry 5 and fly to 25, so the answer is 5."
6. "If I may choose the landing point, full flights are not always best. I can show a two-station case and then merge intervals."

The source example agrees with these rules when only carrying counts. The source tags the task with simulation, binary search and greedy, and it notes that the greedy part depends on the landing choice.
