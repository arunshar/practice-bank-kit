# x021 solution: Longest run of the same show

**Clarifying questions:**

- Does the block have to be contiguous? I would confirm it with `[7, 7, 1, 7, 7, 7]`, where I expect 3 and not 5.
- Do you want the length only, or also the show and its position? The code in the report returns the length.
- What should an empty list return? I return 0.
- Is the list already in viewing order? I assume that it is.

**Brute force:** Start at every position and extend to the right while the show stays the same. Keep the greatest length. A list of $n$ equal shows costs $n + (n-1) + \dots + 1 = n(n+1)/2$ steps, so the worst case is $O(n^2)$ time with $O(1)$ extra space.

**Optimal approach:** Scan the list once and keep one number, the length of the run that ends at the current entry. The key insight is that this number depends only on the previous entry. When the current show equals the previous one, the run grows by one. Otherwise a new run of length 1 starts. The answer is the largest value that the number ever takes.

```python
best = run = 0
previous = None
for show in shows:
    run = run + 1 if show == previous else 1
    best = max(best, run)
    previous = show
return best
```

This is the trace for `[5, 5, 2, 2, 2, 5]`:

| show | 5 | 5 | 2 | 2 | 2 | 5 |
|---|---|---|---|---|---|---|
| `run` | 1 | 2 | 1 | 2 | 3 | 1 |
| `best` | 1 | 2 | 2 | 2 | 3 | 3 |

**The candidate's version:** The report solves this with two pointers. The right pointer visits each entry, and the left pointer moves forward until both entries are equal. That code is correct. Before each step the window holds only one show, so a new show pushes the left pointer all the way to the right pointer. The left pointer moves at most $n$ times in total, so the time is still $O(n)$. The counter gives the same result with one loop, and the feedback in that round asked for concise code.

**Why it is optimal:**

- **The answer is correct:** Let $r_i$ be the length of the longest legal block that ends at entry $i$. If entries $i-1$ and $i$ differ, no legal block holds both, so $r_i = 1$. If they are equal, every legal block that ends at $i-1$ can be extended by entry $i$, so $r_i = r_{i-1} + 1$. The best block ends somewhere, so the answer is the largest $r_i$.
- **Linear time is needed in the worst case:** Take $n \ge 2$ equal shows, so the answer is $n$. Suppose that a correct deterministic algorithm stops without reading one position. Change the show there. The algorithm sees the same data and still returns $n$, but the correct answer is now smaller. It must therefore read all $n$ entries of this input.

**Complexity:** The time is $O(n)$, and the extra space is $O(1)$. This counts one comparison of two ids as one step.

**Variants:**

1. **Consecutive ids (the guide's words, my reading):** Only the test changes. The run grows when `show == previous + 1`. The word "consecutive" is ambiguous, so ask first. A third reading ignores the order of the list and asks for the longest chain of consecutive values, such as 1, 2, 3 in `[3, 1, 2]`. That is a different problem, and it needs a set of all values. The code here does not solve that reading.
2. **Which show and where (mine):** Store the start index of the current run. Replace the best block only when the new length is strictly larger, so the first block wins a tie. The cost stays the same.
3. **One answer per show (mine):** Keep the same counter and a dictionary with the best length for each show. The time is $O(n)$ expected, and the space is $O(u)$ for $u$ different shows.
4. **Expensive reads (mine):** Suppose that the best length so far is $L$ and that a new block starts at index $s$. A block that starts at $s$ or later and is longer than $L$ either covers index $s + L$ or starts after it. So read index $s + L$ first. Walk left from there to find where its block starts, and walk right to find where it ends. The next block starts at that end. A left walk stops at the first different show, and everything between $s$ and that point stays unread.
   - **Example:** With 1,000 equal shows and then 99,000 different ones, the code reads fewer than 5,000 entries. A test checks this.
   - **Worst case:** One step reads each entry of the probed block once and at most two other entries. The probed blocks do not overlap and each holds at least one entry, so there are at most $3n$ reads in total. The time is therefore $O(n)$. When all shows are equal, it still reads every entry, as the lower bound demands.

**Follow-ups:**

1. **Problem 2 of the round, no show repeats (source):** Both problems scan once and keep the longest legal block that ends at the current entry. The state differs. Here the previous entry decides everything, so one counter is enough. In x007 an earlier copy anywhere in the block matters, so the code needs a set or a dictionary of latest positions. On a violation, this problem restarts at the current entry. In x007 the block restarts just after the earlier copy.
2. **"Can you do better?" (asked about problem 2):** I would ask whether the interviewer means speed, memory or clarity. Linear time cannot be beaten in the worst case, and the extra space is already constant. For clarity, `itertools.groupby` gives a one-line version: `max((sum(1 for _ in group) for _, group in groupby(shows)), default=0)`. For fewer reads on friendly inputs, I would describe variant 4. A small step in that direction is to stop when the current run plus the entries that remain cannot beat the best length.
3. **Endless batches (mine):** The scan needs three values, which are the previous show, the current run and the best length. `SameRunStream` keeps them between batches, so the memory is constant for each member. With many members, I would keep one such state per member id. Late or reordered events break the counter, so I would sort by event time inside a bounded delay before the update.
4. **Many machines (mine):** Each machine summarizes its part with six values. They are the size, the first show, the length of the front block, the last show, the length of the back block and the best length. To join two neighbors, compare the last show on the left with the first show on the right.
   - **When they are equal:** The left back block and the right front block join, and their sum is a new candidate for the best length.
   - **When one part is a single block:** The front block of the result grows past the left part only if the whole left part is one block. The back block follows the mirrored rule.
   - **Combining order:** The operation is associative, because each result is the exact summary of the joined parts. The summaries can be combined in a tree as long as the order of the parts is kept.
5. **At most `k` entries of other shows (mine):** A counter is no longer enough, because the block may continue after another show. Fix one show and list its positions $p_0 < p_1 < \dots$. A block from $p_a$ to $p_b$ holds $(p_b - p_a + 1) - (b - a + 1)$ other entries. Slide a window over that list and keep this number at most $k$. The window over all shows costs $O(n)$ in total. If the block may also start or end with other shows, use up the remaining allowance at the ends and cap the length at $n$. The code here does not include this version.

**Pitfalls:**

- Updating the best length only when the show changes. This misses a run that reaches the end of the list, as in `[1, 2, 3, 3]`.
- Starting `best` at 1. An empty list then gives 1.
- Resetting the run to 0 on a change. The current entry already forms a run of length 1.
- Using 0 or -1 as the "no previous show" value. A real id may equal it. With `run` starting at 0 the length happens to stay right, but a run that starts at 1 would be counted twice. `None` avoids the question.
- Counting all copies of a show with a dictionary. That gives 5 for `[7, 7, 1, 7, 7, 7]`.
- Forgetting a block that covers a whole middle part when the history is split, as in `[2, 1], [1, 1], [1, 2]`.

**How to say it in the interview:**

1. "I will confirm the task with an example. For `[7, 7, 1, 7, 7, 7]` I expect 3, because the 1 splits show 7. I return 0 for an empty list."
2. "The brute force extends every start, which is quadratic when all shows are equal."
3. "The run that ends at an entry depends only on the entry before it. It grows by one or restarts at one, so one counter is enough."
4. Write the short loop and say the invariant aloud: "After each step, `run` is the length of the block that ends here, and `best` is the largest one so far."
5. "I will test an empty list, one entry, all equal, no equal neighbors, and a best run at the very end." Trace the last case by hand or run it.
6. "This takes linear time and constant space. If the next question asks for a block without repeats, the counter is not enough and I will need a set." The candidate finished this problem in about 15 minutes and then ran short of time on problem 2, so finish this one quickly.
