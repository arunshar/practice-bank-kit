# l043: Solution

The source gave only a short summary and one keyword, "sliding window". It does not state the constraint. I chose the rule with at most $k$ changes because it fits that keyword, and because "1s (or 3s)" may be a loose memory of the title Max Consecutive Ones III. That second point is a guess. From general knowledge, Part 1 matches LeetCode 485, Part 2 matches 1004, the deletion variant matches 1493, and the free-value variant matches 424. Everything below is mine. I write $n$ for the length of the list and $k$ for `max_changes`.

**Clarifying questions:**

- What exactly is the constraint? It could be a number of changes, a required deletion, or a limit on the block. This question matters most, because each rule needs a different condition.
- Does "1s or 3s" mean that the value is a parameter, that either value may win, or that a block may mix both? I assume a parameter.
- Is the array binary, or can it hold other integers? I assume any integers.
- Do I return the length or the block, and which block wins a tie? I return the length, and the variant returns the block with the smallest start.
- Can the list be empty, and can $k$ be larger than the list? I assume yes to both.

**Brute force:** Fix a start and move the end to the right while counting the entries that are not the target. Stop when the count passes $k$, and keep the greatest length. This takes $O(n^2)$ time in the worst case, such as a list of all targets, and $O(1)$ extra space.

**Optimal approach:** For Part 1, keep the length of the current run. Add 1 when the entry equals the target, and reset to 0 otherwise. The answer is the largest value that the counter reaches.

For Part 2, the first step is to restate the task. A block can be made all target with at most $k$ changes exactly when it holds at most $k$ entries that differ from the target. So we want the longest block with at most $k$ other entries, and no entry needs to be changed at all.

The key insight is that the best start never moves back. Let $s(r)$ be the smallest valid start for a block that ends at $r$. Every part of a valid block is valid too. The block from $s(r+1)$ to $r$ is part of a valid block, so $s(r) \le s(r+1)$. Two pointers can therefore move through the list in one direction only.

For each right end the steps are:

1. Add the new entry, and raise the count of others when it is not the target.
2. While the count is above $k$, drop the entry at the left end and move the left end by one.
3. Compare the window length with the best length so far.

Here is a dry run on `[3, 3, 1, 3, 0, 3, 3]` with target 3 and $k = 1$:

| Right | Entry | Others after adding | Left after shrinking | Length | Best |
|---|---|---|---|---|---|
| 0 | 3 | 0 | 0 | 1 | 1 |
| 1 | 3 | 0 | 0 | 2 | 2 |
| 2 | 1 | 1 | 0 | 3 | 3 |
| 3 | 3 | 1 | 0 | 4 | 4 |
| 4 | 0 | 2, then 1 | 3 | 2 | 4 |
| 5 | 3 | 1 | 3 | 3 | 4 |
| 6 | 3 | 1 | 3 | 4 | 4 |

**Why it is optimal:** The method is correct because it checks the longest valid block for every right end, and the best block has some right end.

For the running time, suppose $k < n$ and take a list with no targets, whose answer is $k$. If a method skips one entry, we can change that entry to the target. A block of $k + 1$ entries that contains it now needs only $k$ changes, so the answer becomes $k + 1$. The method saw the same data in both cases, so it is wrong in one of them. This gives a lower bound of $\Omega(n)$ time when $k < n$, and the window matches it. When $k \ge n$, the answer is $n$ and no entry has to be read.

**Complexity:** Each entry enters the window once and leaves it at most once, so the time is $O(n)$ even though there is a loop inside a loop. The method itself needs $O(1)$ extra space. My code first copies the input into a list so that it can accept any iterable, and that copy takes $O(n)$ space.

**Variants:**

1. **Report the block:** Store the two ends whenever the length strictly improves. Right ends are visited in order, and among blocks of equal length an earlier end means an earlier start. The strict comparison therefore gives the smallest start. The cost does not change.
2. **One deletion:** Find the longest window with at most one other entry, and subtract 1. If the window holds one other entry, we delete that entry. If it holds none, the window must be the whole list, because otherwise it could grow by one entry. We then have to delete a target. An empty list needs a floor at 0. The time is $O(n)$.
3. **Free choice of value:** A block is valid when its length minus the count of its most common value is at most $k$. Keep a count for each value and the largest count `most_common` that any window has reached. When a new entry makes the window invalid, move the left end by one step, so the window never gets shorter. The stored `most_common` may be too large for the current window, and this is safe. The window grows only while its length is at most `most_common + k`. Some block really held that many equal entries, and it can be extended to that length inside the list, so the window is never longer than the answer. It is also never too short. The left end moves only from an invalid window, so it cannot pass the start of a best block before the right end reaches that block's end. The final window length is therefore the answer. The time is $O(n)$ on average with a hash map, and the space is $O(d)$ for $d$ distinct values.
4. **Live feed:** The tracker cannot reread old numbers, so it stores the positions of the other entries inside the current window. When there are more than $k$, it removes the oldest position $p$, and the window then starts at $p + 1$. Each `add` costs $O(1)$, and the memory is $O(k)$.

**Follow-ups:**

1. **Costs and a budget:** Replace the count of others with the sum of their costs, and shrink while the sum is above the budget. This works when no cost is negative, because removing an entry then never raises the sum. With negative costs the rule breaks, and prefix sums with an ordered structure are needed.
2. **Many queries:** Store the positions of the $z$ other entries once, with $-1$ in front and $n$ at the end. Call this list $p$. For a query with $k < z$, the best block lies strictly between two positions that are $k + 1$ places apart, so the answer is the maximum of $p_{i+k+1} - p_i - 1$. A query costs $O(z - k + 1)$. When $k \ge z$, the answer is $n$. If queries repeat, cache the answer for each $k$.
3. **Circular list:** Run the window over the list written twice, with index $i \bmod n$, and cap the length at $n$. The time is still $O(n)$. Without the cap, a list of all targets would report $2n$.
4. **Many machines:** Each machine returns its length, its best answer, and the positions of its first $k + 1$ and last $k + 1$ other entries. A block that crosses a border holds at most $k$ others, so these positions are enough to find the best crossing block. A window over the left piece's last positions and the right piece's first positions does this in $O(k)$ time. The joined piece gets its own first and last lists from the two pieces, after the right positions are shifted by the left length. The join is associative, so pieces can be combined in a tree as long as their order is kept.
5. **Endless feed:** The tracker holds at most $k$ positions between calls, plus a few counters. For a huge $k$, runs of neighboring other entries can be stored as one interval each, which helps when they come in long groups. The position counter keeps growing, so a language with fixed-width integers needs a 64-bit counter.
6. **Testing by hand:** I would trace one list where the window must shrink by several steps, such as the dry run above. Then I would check an empty list, a list with no target, a list of all targets, $k = 0$, and $k \ge n$. With execution available, I would compare the code with the brute force on short random lists.

**Pitfalls:**

- Coding before asking for the constraint can solve the wrong problem, because the plain run, the changes and the deletion all sound alike.
- Shrinking while the count is at least $k$, in place of above $k$, wastes one change. With $k = 0$ it also runs the left end past the right end.
- Lowering the count for every entry that leaves is wrong. Only an entry that differs from the target should lower it.
- Updating the best only when a run ends misses a run that reaches the end of the list. `[0, 1, 1]` then returns 0.
- Testing for `value == 0` in place of `value != target` fails as soon as the list holds other integers.
- The deletion variant must return $n - 1$ for a list of all targets.

**How to say it in the interview:**

1. "Let me confirm the constraint first. I understand that I may change up to $k$ entries to the target, and I return the length of the longest run."
2. "With no changes allowed, one counter that resets on any other value is enough."
3. "With changes, a block works exactly when it holds at most $k$ entries that are not the target. So I need the longest block with at most $k$ others, and I do not have to change anything."
4. "Checking every start takes quadratic time. When the right end moves forward, the best left end never moves back, so I can use a sliding window."
5. "I add the right entry, shrink from the left while there are more than $k$ others, and update the best. Each entry enters and leaves at most once, so the time is linear and the extra space is constant."
6. "I will dry run `[3, 3, 1, 3, 0, 3, 3]` with target 3 and one change, and I expect 4. Then I will check an empty list, $k = 0$, and a $k$ larger than the list."
