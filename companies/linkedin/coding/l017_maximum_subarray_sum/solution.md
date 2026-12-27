# l017 solution: Maximum subarray sum

**Clarifying questions:**

- May the block be empty? The source says that it may not, so a list of negative numbers returns its largest entry.
- Do you want only the sum, or the positions too? The source asks only for the sum.
- Can the list be empty? The limits say that it cannot. I raise `ValueError` in that case.
- How large are the numbers? With $10^5$ entries of size at most $10^4$, the sum stays within $\pm 10^9$.

**Brute force:** Fix each start, extend the end one entry at a time, and keep a running sum. This tries all $n(n+1)/2$ blocks in $O(n^2)$ time and $O(1)$ extra space. For $n = 10^5$ that is about $5 \times 10^9$ blocks, which is too slow. Adding up each block from scratch would cost $O(n^3)$.

**Optimal approach:** Group the blocks by the position where they end. This is Kadane's algorithm.

1. Let `current` be the largest sum of a nonempty block that ends at the current entry $x$.
2. Such a block is either $x$ alone, or $x$ added to a block that ends at the previous entry. The best choice for the second case is the previous `current`.
3. The update is therefore `current = max(x, current + x)`.
4. The answer is the largest value that `current` takes, because every block ends somewhere.

The key insight is that a negative running sum can only hurt. When the best block ending just before $x$ has a negative sum, starting again at $x$ is better. When that sum is positive, extending is better. A sum of zero makes no difference to the total.

Here is a dry run on the source example. The answer 6 appears at the entry 1 in position 6.

| x | -2 | 1 | -3 | 4 | -1 | 2 | 1 | -5 | 4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| current | -2 | 1 | -2 | 4 | 3 | 5 | 6 | 1 | 5 |
| best | -2 | 1 | 1 | 4 | 4 | 5 | 6 | 6 | 6 |

**Why it is optimal:** Any correct algorithm must read every entry. Suppose that it skips entry $i$ on a list of zeros and returns 0. Changing entry $i$ to 1 makes the right answer 1, but the algorithm sees the same data and still returns 0. The time is therefore $\Omega(n)$, and one pass matches this bound. The two running values take $O(1)$ extra space.

**Complexity:**

| Function | Time | Extra space |
| --- | --- | --- |
| `max_subarray_sum` | $O(n)$ | $O(1)$ |
| `max_subarray_range` | $O(n)$ | $O(1)$ |
| `max_circular_subarray_sum` | $O(n)$ | $O(1)$ |
| `RangeBestSum(nums)` | $O(n)$ | $O(n)$ |
| `RangeBestSum.set` and `RangeBestSum.best` | $O(\log n)$ | $O(1)$ |

These costs treat one addition as a constant step.

**Variants:**

1. **Return the block too:** `max_subarray_range` also stores where the current block started, and it saves both ends when it finds a better sum. Two comparisons set the tie rule.
   - The code extends when the running sum is at least 0, so it keeps the smallest start for each end.
   - The code replaces the best only when the new sum is strictly larger, so it keeps the smallest end $e$ among all best blocks.
   - The result also has the smallest start overall. Suppose that a best block starts earlier, at $s'$, and ends at $e' > e$. Our block then lies inside it. The part before our block cannot have a positive sum, because extending our block to the left would beat the best. The same holds for the part after our block. The two parts add up to 0, so each one is 0. The block from $s'$ to $e$ is then a best block too, and the first rule would have chosen it.
2. **Circular list:** A block either stays inside the list or wraps around.
   - A wrapping block is the whole circle without one middle block. Its sum is the total minus the sum of the middle block, so the best one removes the block with the smallest sum.
   - The code finds the largest sum, the smallest sum and the total in one pass, and it returns `max(best_high, total - best_low)`.
   - One case is special. When every entry is negative, the smallest block is the whole list, and removing it leaves the empty block with sum 0. The code returns `best_high` when it is negative. If `best_high` is 0 or more, an empty remainder adds only 0 to the comparison, so it cannot cause an error.
3. **Updates and range questions:** `RangeBestSum` is a segment tree, which is a binary tree where each node summarizes one stretch of the list.
   - Each node stores four numbers: the total, the best sum that starts at the left edge, the best sum that ends at the right edge, and the best sum anywhere inside.
   - To join a left part and a right part, the new best is the largest of three values. They are the left best, the right best, and the left suffix plus the right prefix. The third value covers the blocks that cross the border.
   - An update recomputes the nodes above one leaf. A range question joins $O(\log n)$ nodes. The order matters in a join, so the code collects the left pieces and the right pieces separately and joins them at the end.

**Follow-ups:**

1. **Largest product:** "I keep two values for the blocks that end at the current entry: the largest product and the smallest product. For each $x$, the new pair is the maximum and the minimum of $x$, $x$ times the old maximum, and $x$ times the old minimum. A zero makes both values 0, and the next entry can start again. It is still one pass with $O(1)$ stored values." On `[2, 3, -2, 4]` this gives 6, on `[-2, 0, -1]` it gives 0, and on `[-2, 3, -4]` it gives 24. The bank entry l018 holds the full code and tests.
2. **Why the sum solution does not carry over:** "Adding $x$ keeps the order of two sums, so the best previous sum is the only one that matters. Multiplying by a negative $x$ reverses the order, so the smallest previous product can become the largest, and I must keep it too."
3. **Empty block allowed:** The answer is `max(0, max_subarray_sum(nums))`, and an empty list gives 0. Both values can then start at 0, and the update becomes `current = max(0, current + x)`.
4. **Endless stream:** The base function reads each entry once and stores two numbers, so it already fits. A streaming version would report `best` after each entry. If only the last $w$ entries count, old entries must also leave. `RangeBestSum` over a circular buffer of $w$ slots handles this in $O(\log w)$ per entry. After the buffer wraps, the window is two ranges, and joining their two summaries in time order gives the answer. The class would need a method that returns the whole summary for this.
5. **List split across machines:** Each machine scans its part once and sends the four numbers from variant 3. A coordinator joins them in list order. The join is associative, so the machines can also join in a tree. The order of the parts must be kept, so each summary carries its part number. Sending only the best sum of each part is wrong, because the best block may cross a border.
6. **Overflow:** Python integers do not overflow. At the given limits the largest size is $10^5 \times 10^4 = 10^9$, which fits in a signed 32-bit integer, whose maximum is 2,147,483,647. With larger limits I would use a 64-bit type in Java or C++.

**Pitfalls:**

- Starting `best` at 0 returns 0 for a list of negative numbers, but the right answer is the largest entry.
- Resetting `current` to 0 before the comparison with `best` causes the same error.
- Returning `current` at the end is wrong. In the source example the last `current` is 5, and the answer is 6.
- `nums[1:]` copies the list, so a loop over that slice uses $O(n)$ extra space. A loop over an iterator avoids the copy.
- In the circular variant, forgetting the case of all negative entries returns 0.
- In `RangeBestSum`, a negative index would silently read a wrong tree node in Python. The code checks each index first.

**How to say it in the interview:**

1. "The block must hold at least one number, so for all negative numbers I return the largest one. Is that right?"
2. "Trying every start and end takes $O(n^2)$ time. I can do better if I group the blocks by where they end."
3. "The best block that ends here is either this number alone or this number added to the best block that ended one step earlier. I keep that value and the best value so far."
4. I write the loop, and I start both values from the first number.
5. I dry run `[-2, 1, -3, 4, -1, 2, 1, -5, 4]` aloud to get 6, and then I check `[-3, -1, -2]` to get -1. Code execution is usually off in these screens, so I trace the values by hand.
6. "This takes $O(n)$ time and $O(1)$ space, and every entry must be read, so the time cannot be improved." I aim to finish in about five minutes, because the product problem shares the same screen.
