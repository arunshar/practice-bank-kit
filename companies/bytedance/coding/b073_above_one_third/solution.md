# b073 solution: Values above one third in a sorted array

**Clarifying questions:**

1. Is the comparison strict? I assume yes, so a count of exactly $n/3$ does not qualify.
2. Is $n/3$ the exact fraction or a rounded one? I assume the exact fraction, so the count must be at least $\lfloor n/3 \rfloor + 1$.
3. Which output order do you want? I assume ascending order, as in the examples.
4. May I trust that the list is sorted? A check needs $O(n)$ reads, so it would remove the benefit of a faster method.
5. What should happen below 3 elements? I apply the same definition, so an empty list gives an empty result.

**Brute force:** Counting each value with its own full scan takes $O(n^2)$ time. A better first answer uses the order. Equal values are neighbours, so one pass can measure each block of equal values and keep the blocks with $3 \cdot \text{count} > n$. This takes $O(n)$ time and $O(1)$ extra space. The function `above_one_third_baseline` does this. The source names the same baseline.

**Optimal approach:** Let $m = \lfloor n/3 \rfloor + 1$ be the smallest count that qualifies. A frequent value fills at least $m$ neighbouring cells.

The key insight is that a block of $m$ neighbouring cells must cover one of the indices $m-1$, $2m-1$, $3m-1$ and so on. The gap between two of these probe indices has only $m-1$ cells, and so does the gap before the first one. The cells after the last probe also number at most $m-1$. A long block therefore cannot avoid every probe.

Since $m > n/3$, we have $n/m < 3$, so at most two probe indices fit in the list. Only the values at these two places can be answers. Each candidate is checked in three steps:

1. Read the value $v$ at the probe index $p$.
2. Binary search the window from $p-m+1$ to $p$ for the first cell that holds $v$. Call it `start`.
3. Accept $v$ when the cell `start + m - 1` exists and also holds $v$. The order of the list then forces every cell between them to hold $v$.

The window is wide enough. If the block starts before the window, then `start` is $p-m+1$ and the last cell to check is $p$ itself, which holds $v$. The answer is yes, and it is correct.

Here is the dry run for the source example `[1,1,2,4,4]`, where $n = 5$, $m = 2$ and the probes are 1 and 3:

| probe | value | window | start | cell to check | decision |
|---|---|---|---|---|---|
| 1 | 1 | 0 to 1 | 0 | index 1 holds 1 | keep 1 |
| 3 | 4 | 2 to 3 | 3 | index 4 holds 4 | keep 4 |

The result is `[1,4]`, which matches the source. The other three source examples follow the same steps and give `[]`, `[1]` and `[]`.

Both probes can hit the same value when its block is very long. The code compares the new value with the last reported one and skips the repeat. If two neighbouring probes hold the same value, its block has at least $m+1$ cells, so the first probe has already reported it.

**The method the source sketches:** It is shorter to say and has the same time bound. Read the values at indices $\lfloor n/3 \rfloor$ and $\lfloor 2n/3 \rfloor$. For each one, find the first index that is not smaller than the value, and the first index that is larger. Their difference is the count. Keep the value when $3 \cdot \text{count} > n$. Write both searches by hand, because the source's preparation notes ask for that. The function `above_one_third_with_counts` does this.

These two probes are enough. Write $n = 3q + r$ with $r$ in $\{0,1,2\}$, so a frequent block has at least $q+1$ cells. The probes are $q$ and $2q + \lfloor 2r/3 \rfloor$. There are $q$ cells before the first probe. There are at most $q$ cells between the probes and at most $q$ cells after the second one. So a block of $q+1$ cells cannot fit into any of these gaps, and it must cover a probe.

**Why it is optimal:** Any deterministic algorithm that reads cells one at a time needs $\Omega(\log n)$ reads in the worst case for $n \ge 3$. The proof uses a family of inputs.

1. For each start $s$ from $0$ to $n-m$, build a list $A_s$. Cells $s$ to $s+m-1$ hold $0$. A cell $i$ before the block holds $i-n$, and a cell $i$ after the block holds $i$. Each list is sorted, and its correct answer is `[0]`.
2. On $A_s$, a correct algorithm must read cell $s$. If it did not, we could change that cell to $s-n$. The list would stay sorted and the count of $0$ would fall to $m-1$. The correct answer would become `[]`, but the algorithm would still say `[0]`.
3. Two different lists $A_s$ and $A_t$ with $s < t$ cannot produce the same sequence of reads and results. The run on $A_s$ reads cell $s$ and sees $0$, while $A_t$ holds $s-n$ there.
4. Within this family, a read of cell $i$ has at most three results, which are $i-n$, $0$ and $i$. So $d$ reads separate at most $3^d$ lists.
5. There are $n-m+1 = n - \lfloor n/3 \rfloor \ge 2n/3$ lists. Hence $3^d \ge 2n/3$, which gives $d \ge \log_3(2n/3)$.

The method above uses $O(\log n)$ reads, so it matches this bound up to a constant factor.

**Complexity:** The time is $O(\log n)$. There are at most two probes, and each one costs one binary search over at most $m$ cells plus two more reads. The extra space is $O(1)$, and the output holds at most two values. The search is a loop, so there is no recursion depth to worry about.

**Variants:** All five are my additions, because the source shows none. Variant 4 builds on a preparation note in the source.

1. **General fraction:** Use $m = \lfloor n/k \rfloor + 1$ in the same code. Since $m > n/k$, at most $k-1$ probes fit. For $k \le n$ the time is $O(k(1 + \log(n/k)))$. When $k > n$, every value qualifies, $m$ is 1, and the code reads the whole list in $O(n)$ time.
2. **Ties count:** Use $m = \lceil n/k \rceil$, which is `(n + k - 1) // k` in whole numbers. At most $k$ probes fit now, so for $k = 3$ the answer can hold three values. The empty list needs its own check, because the rounded value is 0.
3. **Unsorted input:** Keep at most two values with counters. A value that has a counter adds one to it. A new value takes a free counter. When no counter is free, lower both counters by one and drop the new value. Each such step cancels three different values, so it happens at most $n/3$ times. A value with a count above $n/3$ loses at most one copy per step, so it still has a counter at the end. A second pass counts the survivors exactly, because a survivor can still be infrequent. This takes $O(n)$ time and $O(1)$ extra space.
4. **Count one value:** `occurrences` finds the first index with an element of at least `value`, and the first index with a larger element. The difference is the count. It is 0 when the value is missing. The time is $O(\log n)$.
5. **Answers with counts:** Use the two probes of the source's method and call `occurrences` on each distinct candidate. The time is $O(\log n)$, and the extra space is $O(1)$.

**Follow-ups:**

1. **Can you beat $O(n)$ by using the order (from the source)?** Yes. A frequent value fills more than a third of the list, so it must cover one of two fixed positions. I read those two positions and confirm each candidate with a binary search. The total is $O(\log n)$.
2. **Why are there at most two answers (from the source)?** Suppose three different values were frequent. Each would have more than $n/3$ copies. Their copies would add up to more than $n$ cells, and the list has only $n$ cells.
3. **Which inputs would you test (from the source)?** I test two answers with `[1,1,2,4,4]` and no answer with `[1,2,3]`. I also test one value that both probes hit, as in `[7,7,7,7]`. I add a count of exactly $n/3$ and a block at the right end.
4. **Is this time bound the best possible? Can any algorithm beat $O(\log n)$?** No deterministic algorithm that reads cells can do so in the worst case. An algorithm must find the exact edge of the block, and that edge can be in about $2n/3$ places. Each read has only three useful results, so $d$ reads separate at most $3^d$ places.
5. **How would you return the counts too?** For each candidate I search the whole list for both ends of its block and subtract. The search must cover the full list, because the window in `above_one_third` can cut off a longer block. The time stays $O(\log n)$.

**What the report says about the round:** The interviewer gave hints when the candidate was stuck. The source says that the expected insight is the reduction to a few candidates. State that idea early, before you write any search.

**Pitfalls:**

- A test with `count >= n // 3` accepts too much. In `[1,2,3]` it would accept all three values. The safe forms are `3 * count > n` and `count >= n // 3 + 1`.
- The probes `n // 3` and `2 * (n // 3)` are wrong. For `[1,2,3,4,4]` they are indices 1 and 2, and both miss the value 4. The probes `n // 3` and `2 * n // 3` do work.
- Reading `nums[start + m - 1]` without a bounds check fails when the candidate sits near the right end. In `[1,2,3,4]` the second probe is index 3, and the cell to check would be index 4.
- Reporting a value twice is easy when one block covers both probes, as in `[7,7,7,7]`.
- Walking left and right from a probe to measure the block costs $O(n)$ when the block is long. The binary search is needed for the sublinear bound.

**How to say it in the interview:**

1. "I will confirm that the comparison is strict and that I return each value once, in ascending order."
2. "The simple answer is one pass that measures each block of equal values. It takes linear time and constant space."
3. "The list is sorted, so a frequent value is one block of at least $m = \lfloor n/3 \rfloor + 1$ cells. Such a block must cover index $m-1$ or index $2m-1$."
4. "That leaves two candidates. For each one I binary search its first position, then I check whether the cell $m-1$ steps later holds the same value."
5. "On the example, $m$ is 2 and the probes are 1 and 3. They hold 1 and 4, and both pass the check."
6. "The time is $O(\log n)$ and the extra space is $O(1)$. I would test an exact tie, one value that fills the list, and a block at the right end."
