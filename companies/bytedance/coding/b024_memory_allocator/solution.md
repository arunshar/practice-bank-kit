# b024: Simulate a memory allocator, solution

The source states the two operations but shows no example, so there is no source example to check. The main problem is the aligned allocator in `question.md`. The version with caller ids is variant 1.

**Clarifying questions:**

1. Which id does the first block get, and does a failed `alloc` use one up? I assume ids from 1, and a failure uses none.
2. What does `erase` return for an id that no cell carries? I assume `0`, because it freed no cells.
3. Can `erase` free a cell that was occupied at the start? I assume that it cannot.
4. Is the size rounded up to the alignment? I assume that only the start is aligned.
5. How large are the memory and the number of calls? A small limit allows a plain array, and a large one calls for a structure that stores only the free runs.

**Brute force:** Keep one entry per cell that holds 0 for free, $-1$ for occupied at the start, or the block id. `alloc(x)` tries the starts 0, 8, 16 and so on. `erase` scans the whole array. With $n$ cells and alignment $a$, checking every start from scratch costs up to $O(nx/a)$ per call. One small change brings `alloc` down to $O(n)$. When cell $i$ blocks a window, the next start to try is the first multiple of $a$ after $i$, so no cell is read twice.

This is the version that I would write in a 70 minute assessment with four problems, when the limits are small:

```python
class SimpleAllocator:
    def __init__(self, memory):
        self.cells = [-1 if unit else 0 for unit in memory]  # 0 means free
        self.last_id = 0

    def alloc(self, x):
        start = 0
        while start + x <= len(self.cells):
            for i in range(start, start + x):
                if self.cells[i] != 0:
                    start = (i // 8 + 1) * 8  # first aligned start after i
                    break
            else:
                self.last_id += 1
                self.cells[start:start + x] = [self.last_id] * x
                return start
        return -1

    def erase(self, block_id):  # block_id >= 1
        count = 0
        for i, owner in enumerate(self.cells):
            if owner == block_id:
                self.cells[i] = 0
                count += 1
        return count
```

**Optimal approach:** Store the free runs, which I call gaps. A gap is maximal, so it has an occupied cell or the edge of memory on each side.

The key insight has two parts:

- **One number per gap decides the fit:** A block lies inside one gap. Its earliest legal start in a gap $[g, e)$ is $s = \lceil g/a \rceil a$. The gap can serve the request exactly when its usable length $\max(0, e - s)$ is at least $x$. Gaps are disjoint and sorted by position, so the first gap that passes this test holds the answer.
- **Only two neighbors matter on release:** A released block can join at most the gap that ends where it starts and the gap that starts where it ends. Joining both at once keeps every gap maximal.

`AlignedAllocator` uses two structures:

1. One dictionary maps each gap start to its end, and a second one maps each gap end to its start. They find both neighbors of a released block in $O(1)$ expected time.
2. A max segment tree is indexed by position. The leaf at position $g$ holds the usable length of the gap that starts at $g$, or 0 when none does. Each inner node holds the larger of its two children.

To allocate, compare $x$ with the root. If the root is smaller, return `-1`. Otherwise walk down. Take the left child when its value is at least $x$, and take the right child when it is not. The walk ends at the leftmost gap that fits. The cells before the aligned start go back as a small gap, and so do the cells after the block.

The tree lives in a dictionary that holds only nonzero nodes, so long occupied or free stretches add no entries.

Here is the end of example 3, where `erase(1)` releases cells 0 to 9:

| Step | Gaps, as half-open ranges | Usable lengths |
|---|---|---|
| before the call | `[10,16)`, `[26,32)` | 0, 0 |
| no gap ends at 0 | unchanged | |
| a gap starts at 10, so remove it and extend | `[26,32)` | 0 |
| insert the joined gap | `[0,16)`, `[26,32)` | 16, 0 |

`BasicMemoryAllocator` and `MemoryAllocator` solve variant 1 with the same idea and no alignment. There the leftmost fit is always the start of a gap, because a block that started later in a gap could move one cell left.

**Why it is optimal:** Each call is correct by the two points above. Any solution must read the $n$ input cells and the $m$ calls, so it needs $\Omega(n + m)$ time. This design takes $O(n + (R + m)\log n)$, where $R$ is the number of gaps at the start. It is within a factor of $\log n$ of that bound. I do not claim that the factor $\log n$ is necessary. The plain array takes $O(nm)$ in the worst case.

**Complexity:** Let $n$ be the number of cells, $m$ the number of calls, $G$ the current number of gaps, $B$ the number of live blocks, and $k$ the number of blocks that one `free` releases. Dictionary costs are expected costs. A block or a cell that was occupied at the start lies between any two gaps, so $G \le B + R + 1$.

| Main problem | Plain array | `AlignedAllocator` |
|---|---|---|
| setup | $O(n)$ | $O(n + R \log n)$ |
| `alloc` | $O(n)$ with the skip | $O(\log n)$ |
| `erase` | $O(n)$ | $O(\log n)$ |
| space | $O(n)$ | $O(G \log n + B)$ |

| Variant 1 | Array per cell | `BasicMemoryAllocator` | `MemoryAllocator` |
|---|---|---|---|
| `allocate` | $O(n)$ | $O(G)$ | $O(\log n)$ |
| `free` | $O(n)$ | $O((G + k) \log (G + k))$ | $O(k \log n)$ |
| `free_block` | $O(n)$ | not written | $O(\log n)$ |
| space | $O(n)$ | $O(G + B)$ | $O(G \log n + B)$ |

In variant 1 each block is released at most once, so all `free` calls together release at most $m$ blocks. The total for $m$ calls is therefore $O(m \log n)$, even though a single `free` can be slow. No function uses recursion, so Python's recursion limit does not matter.

With many tiny gaps the list in `BasicMemoryAllocator` scans all of them, so $m$ calls can cost $\Theta(m^2)$. I timed both classes once on my own test with 20,000 gaps of length 1. After setup, 2000 failing requests took about 0.0004 s with the tree and about 1.0 s with the list. The setup itself took about 0.24 s with the tree and 0.02 s with the list, so the list is the faster choice when there are few gaps. The numbers will change from machine to machine.

**Variants:**

- **Caller ids and no alignment (variant 1):** `MemoryAllocator` keeps the blocks of each id in a dictionary. `free` releases them one at a time. The leaf of a gap holds its full length.
- **Release one block:** `free_block` looks up the owner by block start, removes that one block, and gives its range back. The extra dictionary from start to id makes the lookup $O(1)$.
- **Best fit:** Keep the gaps sorted by `(length, start)` and take the first one that is long enough. A binary search finds it in $O(\log G)$. The Python list still moves up to $G$ entries on each insert, so one change costs $O(G)$. A balanced search tree would make it $O(\log G)$.
- **Batch input and query list:** `run_operations` and `run_queries` send each entry to the class and collect the results.

**Follow-ups:**

1. **A huge memory with few calls:** The gap list and the dictionary tree already store nothing per unit. After $m$ calls there are at most $m + 1$ gaps, so the tree holds $O(m \log n)$ nodes. For $n = 10^{15}$ the tree has about 50 levels. A balanced search tree keyed by gap start, where each node also stores the longest gap below it, lowers the space to $O(m)$ and the time to $O(\log m)$.
2. **Fragmentation:** This is external fragmentation. The free units exist, but they are split into runs that are too short. One measure is $1 - \text{longest gap} / \text{total free}$. Compaction moves the blocks together, but then every saved address changes, so callers must hold handles that the allocator can update. Other options are size classes, which make freed holes easy to reuse, and paging, where a table maps scattered physical pages to one continuous virtual range.
3. **First fit, best fit and buddy:** Best fit is not better on every input. In variant 3 best fit serves a request that first fit cannot. Now take two gaps of lengths 5 and 4, in that order, and requests for 3, 2 and 4. First fit serves all three. Best fit puts 3 into the gap of 4 and 2 into the gap of 5, and then no gap holds 4. The tests check both cases. A buddy allocator rounds each size up to a power of two and splits blocks in half. It finds the partner of a block with one XOR on the address, so it joins blocks quickly. The rounding wastes up to almost half of a block, which is internal fragmentation.
4. **Reallocate:** To shrink, cut the tail and release it. To grow, look at the gap that starts at the end of the block. If it is long enough, take the extra units in place, and the address stays the same. Otherwise allocate a new block, copy the data, and release the old one. If that allocation fails, the old block must stay valid. A caller that grows a buffer step by step should double its size, so that the total copying stays linear in the final size.
5. **Free with only a pointer:** Many allocators store a small header just before the returned address, with the size and a used flag. A copy of the size at the end of the block, called a boundary tag, lets the left neighbor be found in constant time. My two dictionaries play the role of these tags. Other allocators group blocks of one size in a page, and they find the size from the page that holds the address.
6. **Many threads:** One lock around both calls is correct, and I would start with it. When threads wait on it too often, give each thread a small cache of free blocks per size class, and refill the cache from a shared pool in batches. Most calls then take no shared lock. A block that one thread allocates and another releases needs care, because it must find its way back to a pool. The cost is extra memory in the caches, and the strict leftmost rule no longer holds.

7. **A different alignment on each call:** One stored usable length no longer works, because it depends on the alignment. If the alignments come from a small known set, such as 1, 2, 4, 8 and 16, keep one tree per alignment and update all of them when a gap changes. For any alignment, store full gap lengths. A gap of length at least $x + a - 1$ fits for sure. A gap of length from $x$ to $x + a - 2$ may or may not fit, so test such gaps one by one from the left. That search is linear in the worst case, and I would say so.

**Pitfalls:**

- Marking cells with the block id in the input array makes the first id equal to the occupied marker 1. Then `erase(1)` also frees cells that were occupied at the start. Store those cells as a different value.
- Checking only the first free run that is long enough is wrong under alignment. A run of 10 cells that starts at 1 has only 3 usable cells.
- Dropping the cells before the aligned start loses them for good. They must return as a gap.
- Joining a released block with only one neighbor leaves two gaps that touch, and a later request fails for no good reason. Test the case where both neighbors are free.
- An exact fit must not leave a stored gap of length 0. Such a gap serves no request, and later scans still have to pass over it.
- Walking down the tree with `>` in place of `>=` misses exact fits.
- The loop condition must allow a block that ends at the last cell, so it is `start + x <= n`.
- A failed allocation must not use up a block id.
- Python accepts negative list indices, so an unchecked start of `-1` in `free_block` reads the last cell. The code raises `ValueError` for it.

**How to say it in the interview:**

1. "I will first settle the rules. Ids start at 1, a failed call uses no id, erase returns the number of cells freed, and cells that start occupied stay occupied. Is that right?"
2. "The direct solution is one entry per cell. I try the aligned starts from the left, and after a blocked cell I jump to the next aligned start. That is $O(n)$ per call."
3. "I will write that first if the limits are small. I test a block at the end of memory, a skipped run, and `erase(1)` next to an occupied cell."
4. "For larger limits I store only the gaps. Each gap has one usable length, which counts from its first multiple of 8."
5. "A max segment tree over gap starts finds the leftmost gap that fits in $O(\log n)$. On release, two dictionaries find the neighbors to join."
