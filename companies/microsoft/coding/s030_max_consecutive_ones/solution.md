# s030: Solution

The problem matches LeetCode 1004, and the deletion variant matches LeetCode 1493. I write $n$ for the length of the list and $z$ for the number of zeros. The source describes the same sliding window method for the base problem. The variants, the follow-ups and the brute force are mine.

**Clarifying questions:**

- Do I return the length or the block itself? The source asks for the length.
- May I use fewer than $k$ flips? Yes, because the rule says "at most".
- Can $k$ be larger than the number of zeros? Yes, and then the answer is $n$.
- Can the list be empty? The source says no, and my code returns 0 to be safe.

**Brute force:** Fix a start and move the end to the right while counting zeros. Stop when the count passes $k$, and keep the greatest length. This takes $O(n^2)$ time in the worst case, such as a list of all ones, and $O(1)$ extra space. For $n = 100{,}000$ that is about 5 billion steps, which is too slow.

**Optimal approach:** The first step is to restate the task. At most $k$ flips can turn a block into all ones exactly when the block holds at most $k$ zeros. So we want the longest block with at most $k$ zeros, and we never need to change the list.

The key insight is that the best start never moves back. Let $s(r)$ be the smallest valid start for a block that ends at $r$. If the block from $s(r+1)$ to $r+1$ holds at most $k$ zeros, then the same block without its last entry does too. This gives $s(r) \le s(r+1)$, so both ends of a window only move to the right.

For each right end the steps are:

1. Add the new entry, and raise the zero count when it is 0.
2. While the zero count is above $k$, drop the entry at the left end. Lower the count only when that entry is 0.
3. Compare the window length with the best length so far.

Here is a dry run on the source example `[1,1,1,0,0,0,1,1,1,1,0]` with $k = 2$:

| Right | Entry | Zeros after adding | Left after shrinking | Length | Best |
|---|---|---|---|---|---|
| 0 to 2 | 1, 1, 1 | 0 | 0 | 1, 2, 3 | 3 |
| 3 | 0 | 1 | 0 | 4 | 4 |
| 4 | 0 | 2 | 0 | 5 | 5 |
| 5 | 0 | 3, then 2 | 4 | 2 | 5 |
| 6 to 9 | 1, 1, 1, 1 | 2 | 4 | 3, 4, 5, 6 | 6 |
| 10 | 0 | 3, then 2 | 5 | 6 | 6 |

**Why it is optimal:** The method is correct because it measures the longest valid block for every right end, and the best block has some right end.

For the running time, suppose $k < n$ and take a list of all zeros, whose answer is $k$. If a method skips one entry, we can change that entry to 1. A block of $k + 1$ entries that contains it now needs only $k$ flips, so the answer becomes $k + 1$. The method saw the same data in both cases, so it is wrong in one of them. A correct method must therefore read all $n$ entries of that list, and the window matches this $\Omega(n)$ bound. When $k = n$, the answer is $n$ without reading any entry.

**Complexity:** Each entry enters the window once and leaves it at most once. The time is $O(n)$ even though one loop sits inside another. The extra space is $O(1)$.

**Variants:**

1. **Report the block:** Store both ends whenever the length strictly improves. Right ends are visited in order, and among blocks of equal length an earlier end means an earlier start. The strict comparison therefore gives the smallest start. The cost does not change.
2. **One forced deletion:** Find the longest window with at most one zero, and subtract 1. If the window holds a zero, we delete that zero. If it holds none, the window is the whole list, because otherwise it could grow by one entry. We then have to delete a 1. An empty list needs a floor at 0. The time is $O(n)$.
3. **Many limits:** Store the positions of the zeros once, with $-1$ in front and $n$ at the end. Call this list $p$. When $k \ge z$, the answer is $n$. Otherwise a best block lies strictly between two positions that are $k + 1$ places apart, so the answer is the maximum of $p_{i+k+1} - p_i - 1$. The setup costs $O(n)$, and each query costs $O(z - k + 1)$ when $k < z$. If limits repeat often, cache the answer for each $k$.
4. **Live feed:** The tracker cannot reread old entries, so it stores the positions of the zeros in the current window. When there are more than $k$, it removes the oldest position $q$, and the window then starts at $q + 1$. Each `add` costs $O(1)$, and the memory is $O(k)$.

**Follow-ups:**

1. **Edge cases:** I check $k = 0$, a list of all zeros, a list of all ones, and a $k$ above the zero count. The source names these four. I add a run that touches the end of the list, because a late update of the best length would miss it.
2. **One step for each entry:** Yes, an `if` can replace the `while`. The window then keeps its size or grows by one, and it never gets shorter. It grows only when it holds at most $k$ zeros, so its length is never more than the answer. The left end moves only when the window holds too many zeros, so it cannot pass the start of a best block before the right end reaches that block's end. The final window length $n - \text{left}$ is therefore the answer. This version is shorter, but the window may be invalid in the middle of the run. I would write the `while` version because it is easier to explain.
3. **Costs and a budget:** Replace the zero count with the sum of the costs of the zeros in the window, and shrink while the sum is above the budget. This works when no cost is negative, because dropping an entry then never raises the sum.
4. **Circular list:** Run the window over the list written twice, with index $i \bmod n$, and cap the length at $n$. The time is still $O(n)$. Without the cap, a list of all ones would report $2n$.
5. **Many machines:** Each machine returns its length, its best answer, and the positions of its first $k + 1$ and last $k + 1$ zeros. A block that crosses a border holds at most $k$ zeros, so these positions are enough to find the best crossing block in $O(k)$ time. The joined piece builds its own two lists from the lists of its parts. The pieces can be joined in a tree as long as their order is kept.
6. **Endless feed:** The tracker holds at most $k$ positions between calls, plus a few counters. In a language with fixed-width integers, the position counter should have 64 bits.

**Pitfalls:**

- Shrinking while the count is at least $k$, in place of above $k$, wastes one flip. With $k = 0$ it also pushes the left end past the right end.
- Lowering the zero count for every entry that leaves is wrong. Only a 0 that leaves should lower it.
- Updating the best length before shrinking counts a window with too many zeros.
- Updating the best length only when a run breaks misses a run that reaches the end of the list.
- Spending too long here costs the round, because two more problems follow.

**How to say it in the interview:**

1. "I return the length of the longest block of ones after at most $k$ flips, and I may use fewer than $k$."
2. "A block works exactly when it holds at most $k$ zeros. So I need the longest block with at most $k$ zeros, and I do not have to flip anything."
3. "Checking every start takes quadratic time. When the right end moves forward, the best left end never moves back, so I can use a sliding window."
4. "I add the right entry, shrink from the left while there are more than $k$ zeros, and then update the best length."
5. "Each entry enters and leaves at most once, so the time is $O(n)$ and the extra space is $O(1)$."
6. "On the example with $k = 2$ I expect 6. Then I check $k = 0$, all zeros, all ones, and a $k$ above the zero count, and I am ready for the next problem."
