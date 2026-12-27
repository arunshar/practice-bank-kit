# q026 solution: Seat with the largest distance to the closest person

The source tags this question with array and two-pointer. The two pointers here are the last person seen and the current seat.

**Clarifying questions:**

- Should I return the distance or the seat? If you want the seat, which one wins on a tie?
- Is there always at least one person and at least one empty seat?
- Does a wall count as a neighbor? I assume that only people count.
- Is this a straight row or a round table?
- How long is the row, and does it fit in memory?

**Brute force:** For each empty seat, compute the distance to every person and keep the smallest one. Then take the largest of these values. This costs $O(n^2)$ time in the worst case and $O(1)$ extra space. With $n = 100{,}000$ and half of the seats occupied, that is $2.5 \cdot 10^9$ checks, which is too slow.

**A linear middle step:** One pass from the left gives each seat its distance to the closest person on the left. One pass from the right does the same for the other side. The smaller of the two is the answer for that seat. This takes $O(n)$ time and $O(n)$ space, and it is a safe version to mention first.

**Optimal approach:** The key insight is that the people split the row into gaps, and the best seat of each gap has a simple formula. So I only need the index of the last person seen.

- **Gap between two people at $a < b$:** Let $w = b - a$. The best seat is the middle one, and its distance is $\lfloor w/2 \rfloor$.
- **Gap before the first person at $p$:** The best seat is seat 0, and its distance is $p$.
- **Gap after the last person at $q$:** The best seat is seat $n - 1$, and its distance is $n - 1 - q$.

Walk through the row once. At each person, score the gap that just closed and move `last` to this index. After the loop, score the end gap. Return the largest score.

**Trace of 0 0 1 0 0 0 0 1:**

| Step | Gap | Score | Best |
|---|---|---|---|
| person at seat 2 | seats 0 to 1, at the start | 2 | 2 |
| person at seat 7 | seats 3 to 6, with $w = 5$ | 2 | 2 |
| after the loop | no seat after seat 7 | 0 | 2 |

**Why it is correct:** Take a seat $s$ between neighbors $a$ and $b$. Everyone else is farther away than one of these two, so its distance is $\min(s - a, b - s)$. The two terms add up to $w$, so the smaller one is at most $\lfloor w/2 \rfloor$. The seat $a + \lfloor w/2 \rfloor$ reaches that value. In a gap at an end, only one person is a neighbor, so the seat at the wall is the farthest. Every empty seat lies in exactly one gap, so the best score over all gaps is the answer.

**Why it is optimal:** Any correct algorithm must read at least $n - 1$ seats on some input. Take $n \ge 3$ and the row with one person at seat 0 and no one else. The answer is $n - 1$. Suppose that the algorithm skips some seat $j \ge 1$. Put a person at seat $j$, and the row is still valid. The answer drops to $\max(\lfloor j/2 \rfloor, n - 1 - j)$, which is less than $n - 1$. The algorithm sees no change, so it gives a wrong answer on one of the two rows. The time is therefore $\Omega(n)$, and one pass matches it.

**Complexity:** Here $k$ is the number of people already seated, and $m$ is the number of people who arrive.

| Function | Time | Extra space |
|---|---|---|
| `max_distance_to_closest` | $O(n)$ | $O(1)$ |
| `best_seat` | $O(n)$ | $O(1)$ |
| `max_distance_circular` | $O(n)$ | $O(1)$ |
| `max_distance_sparse` | $O(k \log k)$ | $O(k)$ |
| `seat_people` | $O(n + m \log(k + m))$ | $O(k + m)$ |

The code checks the input in a separate pass. This keeps the main loop easy to read, and the time stays linear.

**Variants:**

1. **Return the seat:** Keep the best distance together with its seat. The seat is 0 for the start gap, `last + w // 2` for an inner gap and $n - 1$ for the end gap. The gaps are scored from left to right with a strict comparison, so the smallest index wins a tie. Inside an inner gap with an odd $w$, the formula picks the left one of the two middle seats.
2. **Round table:** There are no walls, so every gap is an inner gap. The gap that passes the end of the list goes from the last person to the first one, and its width is `first + n - last`. Take the widest gap and halve it. With one person the width is $n$, so the answer is $\lfloor n/2 \rfloor$.
3. **Huge row:** Sort the occupied seat numbers and score the same gaps from neighboring pairs. The cost depends on $k$ and not on the length of the row. If the list is already sorted, the sort is not needed.
4. **Several people:** A full scan for each arrival costs $O(nm)$. Only the chosen gap changes when a person sits down, and it splits into two gaps. So keep all gaps in a heap ordered by larger distance and then by smaller seat. Building the first heap with `heapify` takes linear time. Each arrival pops one gap and pushes at most two. No entry goes stale, because a gap changes only when it is popped.

**Follow-ups:**

1. **A stream:** Yes, the one-pass method works. It needs only the last person's index, the best score and a counter for the current index. The last gap can be scored only when the stream ends, because its best seat is the final one.
2. **People can leave:** This becomes LeetCode 855. For each person, store the previous and the next person. When someone leaves, join the two gaps beside that seat and push the joined gap. The heap can still hold the old gaps, so skip a popped gap when its two borders are no longer neighbors. The heap can then grow with the number of operations, so rebuild it from the live gaps when it gets much larger than the number of people. The interviewer must also say where a person sits when the row is empty.
3. **Placing a group:** Binary search on the smallest allowed distance $D$. An inner gap of width $w$ holds $\max(0, \lfloor w/D \rfloor - 1)$ new people. An end gap whose best score is $e$ holds $\lfloor e/D \rfloor$ new people. $D$ works when the total is at least `count`. A larger $D$ never fits more people, so binary search is valid. The time is $O(n + g \log n)$ for $g$ gaps. Seating people one by one can be worse. In the row 1 0 0 0 0 0 0, two arrivals take seats 6 and 3, which is fine. With three arrivals the third one sits at distance 1, while a group can use seats 2, 4 and 6 at distance 2.
4. **A grid:** Start a breadth-first search from all people at the same time. The first visit to a cell gives its distance to the closest person, and the last level reached holds the best seats. Each cell is visited once, so the time is $O(RC)$ for $R$ rows and $C$ columns. This assumes that a path may pass through any cell. If a wall blocks the way, the search gives the walking distance.

**Pitfalls:**

- Do not halve the gaps at the two ends. For 1 0 0 0 0 0 the answer is 5, and halving would give 2.
- Score the end gap after the loop. No person closes it, so the loop never sees it.
- Decide whether you measure a gap by its width $b - a$ or by its count of empty seats $z$. The scores are $\lfloor w/2 \rfloor$ and $\lfloor (z + 1)/2 \rfloor$. Mixing them gives an error of one.
- Mark "no person yet" with -1 or `None`. If you start `last` at 0, the row 0 0 1 looks as if someone sits in seat 0.
- In the variant that returns the seat, `>=` in the comparison would return a later seat on a tie.
- In the huge row, a negative seat number must be rejected, because it would quietly produce a wrong gap.

**How to say it in the interview:**

1. "I will confirm the output first. Do you want the distance or the seat, and which seat wins a tie?"
2. "The simple way compares each empty seat with every person, and that is quadratic. The people split the row into gaps, so I only need one score per gap."
3. "Between two people the best seat is the middle, at half of the width, rounded down. At either end of the row the best seat is by the wall, at the full distance."
4. "I walk through the row once and remember the last person's index. I score each gap when it closes, and I score the end gap after the loop."
5. "Let me run it on 0 0 1 0 0 0 0 1. The start gap gives 2, the inner gap has width 5 and gives 2, and the end gap gives 0, so the answer is 2. I would also test a row with one person at either end."
6. "This takes linear time and constant space. If more people arrive one by one, I would keep the gaps in a heap."
