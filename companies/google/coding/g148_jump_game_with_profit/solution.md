# g148: solution

Let $n$ be the number of entries. The source calls this question a mix of LC 55 and LC 322, and it names LC 2140 as the closest public version.

**Clarifying questions:**

- Is the jump length exact, or is it the largest allowed jump? Here it is exact.
- Does a skip move me forward by one, and is it free? Here the answer to both is yes.
- Can I end anywhere past the last index? Yes.
- Can a profit or a jump length be negative? I allow negative profits and reject negative jumps.
- Is the pair in the order `(jump_length, profit)`? Check this, because LC 2140 is the same problem with the two values in the other order.

**Brute force:** From each index, try both choices with recursion. This can take $O(2^n)$ time, for example when every jump length is 0. The recursion is up to $n$ calls deep.

**Optimal approach:** The best result from index $i$ on does not depend on how you got to $i$. Let $best[i]$ be that result, and let $best[j] = 0$ for every $j \ge n$. The two choices give

$$best[i] = \max(best[i+1],\ profit_i + best[i + 1 + jump_i]).$$

Every move goes to a larger index. So fill the table from right to left, and each value you need is already there. The answer is $best[0]$.

Here is the table for example 2, with $n = 4$:

| $i$ | jump, profit | skip gives $best[i+1]$ | take gives | $best[i]$ |
|---|---|---|---|---|
| 3 | 0, 5 | 0 | $5 + best[4] = 5$ | 5 |
| 2 | 0, 4 | 5 | $4 + best[3] = 9$ | 9 |
| 1 | 0, 3 | 9 | $3 + best[2] = 12$ | 12 |
| 0 | 2, 10 | 12 | $10 + best[3] = 15$ | 15 |

**Why it is optimal:** Consider an input where every entry is $(0, 0)$, so the answer is 0. If a method never reads the profit at some index, that profit could be 1, and then the answer would be 1. The method cannot tell the two inputs apart, so it must read all $n$ profits. That takes $\Omega(n)$ time, and the table takes $O(n)$.

**Complexity:** The time is $O(n)$ and the space is $O(n)$ for the table.

**Another way to see it:** Taking index $i$ blocks the indexes from $i$ to $i + jump_i$. So each entry is an interval with a weight, and you choose intervals that do not overlap. The general interval problem needs sorting, but here the intervals are already ordered by their start.

**Variants:**

1. **Skips are limited:** Add the number of skips left to the state. Let $best_s[i]$ be the best total from $i$ with at most $s$ skips. Taking gives $profit_i + best_s[i + 1 + jump_i]$. Skipping gives $best_{s-1}[i+1]$, and it is allowed only for $s > 0$. Two rows are enough, so the space is $O(n)$. The time is $O(n \cdot (\min(s, n) + 1))$ for a limit of $s$. With a limit of 0 there is only one path, so you could also just follow it.
2. **The jump is a maximum, and there are no skips:** Now $best[i] = profit_i + \max(best[i+1], \ldots, best[i + 1 + jump_i])$. The window starts next to $i$, and its length differs for each index. Keep a stack of candidate stops. A far stop stays only while its value is larger than the values of all nearer stops. The best stop inside the window is then the farthest candidate that the jump can reach, and a binary search finds it. Each index enters and leaves the stack at most once, so the time is $O(n \log n)$ and the space is $O(n)$.

**Follow-ups:**

1. **The jump is a maximum but skipping is free:** The problem becomes trivial. After you take an index you can move to the next one, so a jump never costs anything. The answer is the sum of all positive profits. Say this aloud, because it shows that the interviewer must mean an exact jump or a rule against free skips.
2. **Visiting twice:** With jump lengths of at least 0, every move goes forward, so no index can repeat. With backward jumps the right-to-left order breaks.
   - If a profit can be collected on every visit, a loop with a positive total has no largest answer.
   - If each profit counts once, the state also needs the set of indexes already taken. I would then ask for a small limit on $n$.
3. **Return the indexes:** Walk from index 0 with the finished table. If $best[i] = best[i+1]$, skip. Otherwise take $i$ and jump. This adds $O(n)$ time.
4. **Less memory:** If every jump length is at most $J$, the recurrence reads only the next $J + 1$ values. A circular buffer of that size gives $O(J)$ space. Without such a limit, the method reads values that can be anywhere to the right, so I keep the full table.
5. **Entries arrive from the left:** Turn the table around. Let $here$ be the best total of any path that stands on the current index. When an entry arrives, record $here + profit$ for its landing position in a hash map. To move to the next index, set $here$ to the larger of $here$ and the recorded value for that index. At the end, the answer is the largest of $here$ and all records past the end. Each entry costs $O(1)$ expected time. The map can still hold $O(n)$ records. I have not coded this version.

**Pitfalls:**

- **Reading the jump as a range:** The jump is exact. Example 2 gives 22 under the range reading, because every index can then be taken.
- **Landing one index too early:** The landing position is $i + 1 + jump_i$. With $i + jump_i$, a jump length of 0 would never leave the index.
- **Running past the table:** A jump can land far past the end. Cap the landing position at $n$.
- **Taking greedily:** Example 1 shows that taking the first positive profit can lose.
- **Assuming that all profits are positive:** The skip branch must stay, even for the last index.
- **Recursion:** A recursive version with a cache reaches depth $n$, which is above Python's default limit of 1000 for long inputs.

**How to say it in the interview:**

1. "Let me confirm the rules. The jump is exact, a skip moves me by one for free, and I can finish anywhere past the end."
2. "At each index I have two choices, and the future depends only on the index. So this is a one-dimensional dynamic program."
3. "Best of `i` is the larger of skipping, which is best of `i + 1`, and taking, which is the profit plus best of the landing position."
4. "All moves go right, so I fill the table from the right. Anything past the end is 0."
5. "I will trace a small case where taking the first index is wrong."
6. "This is linear time and linear space. If skips were limited, I would add the number of skips left to the state."
