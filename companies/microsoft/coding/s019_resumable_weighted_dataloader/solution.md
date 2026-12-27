# s019: Solution

**Clarifying questions:**

1. Must each batch match the weights as closely as possible, or is a random draw with the right average enough?
2. What happens when one source runs out: drop it, stop, or start it again?
3. Must a resumed run give exactly the same batches, or only avoid repeated items?
4. Can I index into a source, or is it a stream that I can only read forward?
5. Does the weight count items or tokens?
6. Can the batch size or the number of ranks change between runs?

**Brute force:** Save only the number of batches $t$. To resume, build a new loader and throw away its first $t$ batches. This is correct when the loader is repeatable, and I use it as the oracle in the tests. The restart costs $O(tBn)$ time for batch size $B$ and $n$ sources, so it gets slower as training goes on. It may also read every old item again.

For the mix, the simple idea is to round $B w_i / W$ in every batch on its own. With weights 9 and 1 and a batch of 4, the small source is owed 0.4 items each time. It is rounded to 0 every time, so it never appears.

**Optimal approach:** Treat the output as one long sequence of items, and let the batch size only cut it into pieces. Two decisions then solve the problem.

*Decision 1, which source comes next.* Keep `counts[i]`, the number of items that source $i$ has given. For slot $k$ (counting from 1):

- Source $i$ is allowed only when `counts[i]` $< k w_i / W$. This stops it from running ahead of its share.
- The next item of source $i$ is due at slot $\lceil (counts_i + 1) W / w_i \rceil$. A later slot would leave it below its rounded-down share.
- Among the allowed sources, take the one that is due first. The lower index wins a tie.

This is scheduling by earliest deadline. The counts carry over from batch to batch, so nothing is lost to rounding. All the arithmetic uses integers, because the weights are first scaled to whole numbers.

*Decision 2, what to save.* The next item depends only on three numbers per source: the passes completed, the position in the current pass, and the count since the mix last changed. Those numbers are the whole state. The state also holds the setup, so that a state from another job is refused.

`__next__` works on a copy of these numbers and stores the copy only after every item has been read. A failed read therefore changes nothing.

*Why not the simpler rule?* Many people pick the source with the largest debt, $k w_i / W - counts_i$. It is short and it works well in practice. But it does not keep the strict rule. With weights 1, 1, 1, 6, 6 it gives source 4 only 3 items out of the first 10, and the share is exactly 4. I ran the simpler rule on this case, and the tests check my rule on the same weights. If the interviewer accepts a looser balance, I would offer the simpler rule and name this limit.

**Why it is optimal:**

- **No tighter balance exists:** A count is a whole number. When the share is not whole, the nearest possible counts are the share rounded down and rounded up. The rule allows only those.
- **Some source is always allowed:** Before slot $k$, the counts sum to $k - 1$, and the shares $k w_i / W$ sum to $k$. So at least one count is below its share.
- **No source runs ahead:** An allowed source has a count below $k w_i / W$. After it gives one item, its count is at most that share rounded up.
- **No source falls behind:** Suppose that an item due at slot $d$ is the first one to be late. Let $t$ be the last slot up to $d$ that went to an item due after $d$, or 0 if there is none. At slot $t$, no allowed item was due by $d$, or it would have gone first. So the items in slots $t+1$ to $d$, and the late item, all became allowed after slot $t$ and were due by $d$. Source $i$ has at most $(d - t) w_i / W$ such items, because item $j$ needs $j - 1 \ge t w_i / W$ and $j \le d w_i / W$. Together that is at most $d - t$ items. But the $d - t$ slots and the late item make $d - t + 1$ items. This is a contradiction, so no item is late.
- **Exact resume:** The next item is a function of the setup and the saved numbers. Equal numbers give equal futures.

**Complexity:** There are $n$ sources, the batch size is $B$, and integer steps count as $O(1)$.

| Part | Time | Extra memory |
| --- | --- | --- |
| One batch | $O(Bn)$ plus $B$ reads | $O(B + n)$ |
| Save or load a state | $O(n)$ | $O(n)$ |
| New shuffled order for a source of length $L$ | $O(L \log L)$ | $O(L)$, not saved |

Every batch must hold $B$ items, so $\Omega(B)$ time is needed. Follow-up 5 removes most of the factor $n$. The state does not grow with the items read, apart from the digits of the numbers.

**Variants:**

1. **Stop early:** All sources stay in the mix. When the chosen source has no items left, the stream ends. No flag is saved, because a resumed loader makes the same choice and ends again.
2. **Repeat:** At the end of a source, add 1 to its pass number and set its position to 0. The counts continue, so the balance never restarts.
3. **Shuffle:** Sort the indices of a source by a hash of the seed, the source, the pass number and the index. The order can be rebuilt from the seed, so it never enters the state. I use SHA-256 because its output does not change with the Python version. The documentation of `random` does not give that promise for `shuffle`.
4. **Random mix:** Hash the seed and the slot number, take the result modulo the total weight, and find the source that owns that ticket. The slot number follows from the passes and positions, so there is no generator state to save. The modulo adds a bias, but it is negligible for a 256-bit hash. The count of a source now drifts from its share by an amount on the order of $\sqrt{k}$.

**Follow-ups:**

1. **State with prefetching:** Save the state of the last batch that the training step used. The loader itself is already further ahead, and its state would skip the batches that wait in the queue. I would put `(batch, state_after_batch)` in the queue and keep the state of the last batch taken out. The checkpoint must store it together with the model and optimizer of the same step.
2. **Many ranks:** Every rank runs the same small scheduler, and rank $r$ of $R$ reads only the slots with $slot \bmod R = r$. The choice of sources needs no data, so this costs little. The saved state describes the global sequence at a step boundary, so another number of ranks can load it. If the global batch stays the same, the training sees the same global batches.
3. **Streams without indexing:** Ask each source for its own `state_dict`, such as a shard number and an offset in the file, and nest these in the loader state. If a source offers nothing, the loader must skip the items already used, which takes time in proportion to them. An unknown length also means that I learn of the end only by a failed read. A look-ahead of one item per source keeps rule 3 exact.
4. **New batch size or weights:** The batch size can change, because it only cuts the sequence. New weights define a new mix. I would keep the passes and positions, set the counts to zero, and make this an explicit call, so that nobody does it by accident.
5. **Thousands of sources:** Use two heaps. One holds the sources that are not yet allowed, ordered by the slot where they become allowed. The other holds the allowed ones, ordered by due slot. Each item then costs $O(\log n)$ amortized. The state stays the same, because the heaps can be rebuilt from the counts.
6. **Random or balanced mix:** A balanced mix gives each batch a stable content, and small sources appear at regular distances. A random mix avoids a fixed pattern that could line up with something else in training, and it needs no counts. I would start with the balanced mix, because it is easier to check.
7. **Weights in tokens:** Then charge each source by the tokens of the item it just gave, and pick the source with the largest token debt. Items cannot be cut, so the error depends on the longest item, and the rule of rounding down or up no longer applies.
8. **Test of a resume:** Run once without a break. For every cut point, save, pass the state through JSON, load it in a new loader, and compare the rest. Repeat this for every option. Check the balance at every prefix with exact fractions.

**Pitfalls:**

- Rounding every batch on its own can starve a small source.
- Giving leftover places to the largest remainders with carried debt can produce a negative number of items. Weights 1, 3, 3 with a batch size of 1 reach -1 in the fourth batch, when all credit is rounded down first.
- Adding float weights many times brings rounding errors, and two machines may then disagree at a tie. Integers avoid this.
- Saving the position but not the counts gives the right items with the wrong mix after a resume.
- Returning the inner lists from `state_dict` lets the saved state change as the loader moves on.
- Loading a state before checking all of it can leave the loader half changed.
- A negative position would silently read from the end of a Python list, so the loader refuses it.

**How to say it in the interview:**

1. "First I will fix the rules: how close the mix must be, what happens when a source ends, and whether the resume must be exact."
2. "I see the output as one item sequence. The batch size only cuts it, so uneven weights carry over from batch to batch."
3. "For each slot, a source may not run ahead of its share. Among the allowed ones I take the one whose next item is due first. That keeps every count at its share, rounded down or up."
4. "The state is three integers per source plus the setup. Shuffling and random draws come from hashes of the seed, so there is nothing else to save."
5. "I build a batch on a copy of the state and commit it at the end, so a failed read is safe to retry."
6. "I would test every cut point against an unbroken run. In production I would save the state of the last batch used, not the last batch fetched."
