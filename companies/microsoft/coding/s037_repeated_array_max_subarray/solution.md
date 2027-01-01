# s037 solution: Maximum subarray sum, then over K concatenations

**Clarifying questions:**

- May the block be empty? This decides the answer for a list of negative numbers. I assume that it may not, and I offer the other rule as a flag.
- Does K count the total number of copies? I assume that it does, so K = 1 is the list itself.
- How large can K be? If K can be $10^9$, I cannot build the long list.
- Should the answer be reduced by a modulus? The common public version uses $10^9 + 7$. Otherwise I return the exact sum.
- Can the list be empty? I raise `ValueError` in that case.

**Brute force:** Build all $K$ copies, fix each start, and extend the end one entry at a time. The long list has $nK$ entries, so this takes $O(n^2K^2)$ time and $O(nK)$ space. Running the Part 1 scan on the long list improves this to $O(nK)$ time. That is still too slow when $K$ is large.

**Optimal approach:**

Part 1 is Kadane's algorithm. It groups the blocks by the position where they end.

1. Let `current` be the largest sum of a nonempty block that ends at the current entry $x$.
2. That block is either $x$ alone, or $x$ added to the best block that ended one step earlier. The update is `current = max(x, current + x)`.
3. Every block ends somewhere, so the answer is the largest value that `current` takes.

Part 2 needs one more idea. Let $S$ be the sum of one copy. A block that crosses several joins has three parts, which are a suffix of one copy, some full copies, and a prefix of a later copy. Each full copy in the middle adds exactly $S$. So the sign of $S$ decides everything about the middle.

1. If $K = 1$, return the Part 1 answer.
2. If $K \ge 2$, run the Part 1 scan over two copies. The index `i % n` reads the second copy without building it. Call the result $M_2$.
3. If $S > 0$, return $M_2 + (K-2)S$, because every extra copy helps.
4. If $S \le 0$, return $M_2$, because extra copies do not help.

Here is a dry run with `nums = [3, -4, 2]` and $K = 5$, where $S = 1$.

| x | 3 | -4 | 2 | 3 | -4 | 2 |
| --- | --- | --- | --- | --- | --- | --- |
| current | 3 | -1 | 2 | 5 | 1 | 3 |
| best | 3 | 3 | 3 | 5 | 5 | 5 |

The scan gives $M_2 = 5$, and the answer is $5 + 3 \times 1 = 8$.

**Why it is optimal:**

First, the formula is correct for $K \ge 2$.

- **Upper bound:** Take any block, and let $m$ be the number of full copies strictly between the copy where it starts and the copy where it ends. Then $0 \le m \le K-2$. Cut those $m$ copies out. The rest is a block inside two copies, so its sum is at most $M_2$. The original sum is therefore at most $M_2 + mS$. This is at most $M_2 + (K-2)S$ when $S > 0$, and at most $M_2$ when $S \le 0$. A block that stays inside one copy fits in two copies as well, so its sum is at most $M_2$.
- **The bound is reached when $S \le 0$:** The first two copies of the long list hold a block with sum $M_2$.
- **The bound is reached when $S > 0$:** The best block of two copies must cross the join. Suppose that it stayed inside one copy, from position $i$ to position $j$. The block from $i$ in the first copy to $j$ in the second copy has a sum that is larger by exactly $S$, which is a contradiction. So $K-2$ full copies can be inserted at the join.

Second, the running time cannot be improved beyond a constant factor. Suppose that a correct algorithm skips some entry on a list of zeros and returns 0. Changing that entry to 1 makes the right answer at least 1, but the algorithm sees the same data. Every entry must be read, so the time is $\Omega(n)$.

**Complexity:**

| Function | Time | Extra space |
| --- | --- | --- |
| `max_subarray_sum` | $O(n)$ | $O(1)$ |
| `max_repeated_subarray_sum` | $O(n)$ | $O(1)$ |
| `max_repeated_subarray_sum_mod` | $O(n)$ | $O(1)$ |
| `max_repeated_subarray_sum_stream` | $O(n)$ | $O(1)$ |

These costs treat one arithmetic operation as a constant step. None of them depends on $K$.

**Variants:**

1. **The empty block counts:** The answer is the larger of 0 and the nonempty answer. This is safe because the empty block is the only new choice.
2. **Large answers:** Find the true largest sum first, and reduce it at the end. A reduced value no longer tells which sum is larger, so no comparison may use one. The only comparisons are inside the two-copy scan and in the test $S > 0$, and both use small exact numbers. In Java or C++, when $K = 1$, I would return the larger of 0 and the Part 1 answer, modulo $p$. When $K \ge 2$, I would compute $M_2$ and $S$ in 64 bits. Then I would return $(M_2 \bmod p + ((K-2) \bmod p)(S \bmod p)) \bmod p$ when $S > 0$, and $\max(0, M_2) \bmod p$ otherwise.
3. **Input that can be read only once:** One pass collects four numbers, which are the best block inside one copy, the best prefix, the best suffix and the total $S$.
   - The best nonempty suffix equals $S$ minus the smallest sum of a proper prefix, where the empty prefix counts as proper. The pass can therefore track it without reading backward.
   - For $K \ge 2$, the answer is the larger of the best block inside one copy and `best_suffix + max(0, (K - 2) * S) + best_prefix`.
   - This is the same case split as before, written in closed form. The tests compare the two versions.

**Follow-ups:**

1. **Checking both rules:** I build the $K$ copies for small $n$ and $K$, try every block, and compare. For the empty rule I compare with the larger of 0 and the brute-force value. The test file does this on random lists and on every list of up to four entries from -2 to 2.
2. **Size of the answer:** The largest size is $n \cdot \max|x| \cdot K$. With $10^5$ entries of size $10^4$ and $K = 10^9$, this is $10^{18}$. A signed 64-bit integer holds about $9.2 \times 10^{18}$, so it fits. A 32-bit integer does not hold it. Python integers do not overflow.
3. **Circular list:** "A circular block may use each entry at most once, so its length is at most $n$. With two copies, a block may use an entry twice. For `[3, -1]` the circular answer is 3, and the two-copy answer is $3 - 1 + 3 = 5$." The circular version takes the larger of the best plain block and $S$ minus the smallest block, with a special case when every entry is negative.
4. **Returning the positions:** I store the start of the current block next to `current`, and I save both ends when the best improves. If $S > 0$ and $K > 2$, the block crosses the join, so I add $(K-2)n$ to the end index. I would ask which block to return on a tie.
5. **Different pieces:** I summarize each distinct list once with four numbers, which are the total, the best prefix, the best suffix and the best block. To join a left and a right summary, the new best is the largest of the left best, the right best, and the left suffix plus the right prefix. One pass over the sequence of pieces then costs $O(1)$ per piece. The join is associative, so repeated squaring also handles $K$ equal copies in $O(n + \log K)$.

**Pitfalls:**

- Multiplying the Part 1 answer by $K$ is wrong. For `[3, -4, 2]` and $K = 5$ that gives 15, and the answer is 8.
- Adding $(K-2)S$ without checking the sign of $S$ lowers the answer when $S < 0$.
- Adding $(K-1)S$ to the two-copy result counts one copy too many.
- With $K = 1$, scanning two copies returns a block that does not exist. For `[3, -4, 2]` it would give 5, and the answer is 3.
- Starting `best` at 0 silently allows the empty block, so a list of negative numbers returns 0.
- Taking the modulus inside the scan breaks the comparisons.
- Building `nums * k` uses $O(nK)$ memory.

**How to say it in the interview:**

1. "Before I code, may the block be empty, does K count all copies, and how large can K get?"
2. "Part 1 is one pass. The best block that ends here is this number alone, or this number added to the best block that ended one step earlier." I write it and trace `[-3, -1, -2]` to get -1.
3. "For Part 2, I never build the K copies. A block that crosses joins is a suffix, some full copies and a prefix. Each full copy adds the total S, so I want all of them when S is positive and none otherwise."
4. "So I scan two copies with an index modulo n, and I add (K - 2) times S when S is positive. K = 1 is just Part 1."
5. I trace `[3, -4, 2]` with K = 5 to get 8. Then I name the other tests, which are K = 1, K = 2, all negative numbers and a total of 0.
6. "This takes $O(n)$ time and $O(1)$ space for any K. If the answer can be huge, I use 64-bit integers and take the modulus only at the end."
