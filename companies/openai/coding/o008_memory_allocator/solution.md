# o008: Memory allocator with malloc and free, solution

The source example is correct, and the tests run it step by step.

**Clarifying questions:**

1. Which free run should `malloc` use, the leftmost one that fits or the shortest one? I assume the leftmost one. This choice decides the data structure.
2. What does a failed `malloc` return? I assume `-1`.
3. Does `free` receive the size, or only the pointer? I assume only the pointer.
4. What should `free` do with an unknown pointer or a second release? I assume that it returns `False`.
5. May I use library structures such as a sorted map, or should I build the tree myself?
6. Do the tests exist already, or should I write them?

**Brute force:** Keep one cell per unit. `malloc` scans for enough free cells in a row, and `free` clears the cells of one block. Each call takes $O(n)$ time for $n$ units, and the array takes $O(n)$ space. The tests use this model as the reference.

**The first version to write:** `SimpleAllocator` stores only the free runs, which I call gaps. They sit in a doubly linked list that is sorted by address. A dictionary maps each live pointer to its size.

- `malloc` walks to the first gap that is long enough. An exact fit removes the gap, and a longer gap loses units from its front.
- `free` walks to the place where the block belongs and looks at the gaps on both sides. There are four cases.

| Left neighbor free | Right neighbor free | Action |
|---|---|---|
| no | no | Insert a new gap. |
| yes | no | Extend the left gap. |
| no | yes | Move the start of the right gap to the left. |
| yes | yes | Extend the left gap over both and remove the right gap. |

With $G$ gaps, both calls cost $O(G)$. The interviewer rejects this as a final answer, so present it as a step and move on.

**Optimal approach:** Two separate problems need a faster answer. One is the search for the first gap that is long enough, and the other is the search for the neighbors of a released block.

- **Neighbors:** Keep one dictionary from gap start to gap end, and a second one from gap end to gap start. A block $[s, e)$ has a free left neighbor when some gap ends at $s$. It has a free right neighbor when some gap starts at $e$. Both lookups take $O(1)$ expected time.
- **Leftmost fit:** Keep the gaps in a balanced search tree that is sorted by start address. Each node also stores `best`, the longest gap in its subtree.

The key insight is that `best` tells us which half of the tree to skip. If the left subtree has a gap that is long enough, the answer is there, because those gaps come first. If it has none, check the node itself. If the node is too short as well, go right. The walk follows one path from the root and never turns back.

The leftmost legal block starts at the start of a gap. If it started later in the gap, the unit before it would be free, and the block could move one step to the left.

My tree is a treap. Each node gets a random priority, and a parent has a higher priority than its children. The random priorities keep the expected depth logarithmic. The code needs only `_split`, `_merge` and `_without`, which is much less to write than the rotations of a red-black tree. Every function that changes a child calls `refresh()` to repair `best` on the way up.

This is the state before and after `free(20)` in the last step of the example:

| Step | Gaps, as half-open ranges |
|---|---|
| before the call | `[0,20)`, `[45,50)`, `[90,100)` |
| a gap ends at 20, so remove it and start at 0 | `[45,50)`, `[90,100)` |
| a gap starts at 45, so remove it and end at 50 | `[90,100)` |
| insert the joined gap | `[0,50)`, `[90,100)` |

**A warning about an index by size:** The source suggests a sorted list of free blocks keyed by size. That index answers "which is the shortest gap that fits", so it gives best fit. It does not give the leftmost gap. In example 4 it would return `4`, and the stated rule wants `0`. Say this aloud, and ask which rule the tests expect.

**Why it is optimal:** Consider programs that search by comparing sizes, two at a time. Create $k$ gaps whose lengths increase from left to right, with one used unit between neighbors. This takes at most $3k$ calls. A request can now have $k + 1$ different results, one for each gap and one for failure. A program that branches two ways on each comparison needs at least $\log_2(k + 1)$ comparisons for some request. Releasing the new block restores the same gaps, so the request can be repeated with the same bound. With $k$ proportional to $m$, a sequence of $m$ calls therefore needs $\Omega(m \log m)$ comparisons. The treap matches this in expectation. A program that uses sizes as table indices is outside this model, so the bound does not cover it.

**Complexity:** Let $G$ be the number of gaps and $B$ the number of live blocks. Two gaps always have a live block between them, so $G \le B + 1$, and $B$ is at most the number of calls $m$.

| Operation | Unit array | `SimpleAllocator` | `Allocator` |
|---|---|---|---|
| `malloc` | $O(n)$ | $O(G)$ | $O(\log G)$ expected |
| `free` | $O(n)$ | $O(G)$ | $O(\log G)$ expected |
| `get_largest_free_block` | $O(n)$ | not written | $O(1)$ |
| space | $O(n)$ | $O(G + B)$ | $O(G + B)$ |

The cost does not depend on $n$, so a memory of $10^{15}$ units is fine. The tree functions are recursive, and their depth is the height of the tree. The height is logarithmic with high probability, so Python's limit of 1000 is not a practical concern. The two search functions use loops.

I timed both versions once on my machine, with 10,000 gaps of length 1. A batch of 1000 failing requests took well under a millisecond with the tree and more than a tenth of a second with the list. Work at the far end of the memory was also many times faster with the tree. The list can be faster when the released blocks belong at its front.

**Variants:**

1. **The caller passes the size back:** `MemoryAllocator` uses the same gaps. The map from address to size exists for checking, because the caller already knows the size. All checks run before any change, so a bad call leaves the state as it was.
2. **Best fit:** `BestFitAllocator` sorts the same treap by `(length, start)` and takes the first key that is not below `(size, 0)`. Both calls stay $O(\log G)$ expected. The source describes this step with a heap keyed by size, and that needs care. A min-heap gives the shortest gap of all, which may be too short. You would have to pop every short gap and push it back, and this can touch all $G$ gaps. A sorted structure finds the shortest gap that fits directly. A max-heap does work for worst fit, which takes the longest gap.
3. **Aligned pointers:** See follow-up 1.
4. **Resize a block:** See follow-up 2.
5. **Many threads:** See follow-up 3.
6. **Test design:** First agree on the contract. Ask what failure returns, what a bad argument does, and which fit rule holds. Then name the groups of cases and give a reason for each one:
   - The fit cases are an exact fit, a request one unit too long, and a tight run to the right of a loose one.
   - The merge cases are all four rows of the table above, plus blocks at address 0 and at the end of memory.
   - The error cases are size 0, a negative size, an unknown pointer, a pointer inside a block, and a double free. After each one, check that the state did not change.
   - The full cases are a full memory and a memory with enough free units but no long run.
   - The random case runs the same calls against the unit array model with a fixed seed. It finds the mixes that nobody lists by hand.
   - If the environment cannot run code, trace one merge case on paper and state the expected gaps after each call.
7. **Merging as the stated goal:** Begin with `SimpleAllocator`. The source names two next steps. A doubly linked list of all blocks makes the merge $O(1)$, and an interval tree speeds up the best fit search. A tree that is sorted by address answers "what lies next to this range", while best fit needs the order by length, as in variant 2. My two dictionaries cover the merge.

The source also names other structures. A linked list of all blocks, free and used, finds both neighbors in $O(1)$ once you hold the block's node, and a map from pointer to node gives you that node. My two dictionaries do the same job with less code. In Python, `sortedcontainers.SortedDict` is a good choice for best fit when the interviewer allows it. It is a third-party package, and it cannot store the subtree maximum that leftmost fit needs. The source quotes $O(m \log m)$ for a treap, and I read this as the total for $m$ calls. One call costs $O(\log m)$ expected.

**Follow-ups:**

1. **Alignment:** Round the start $g$ of a gap up to the next multiple $p = \lceil g/a \rceil a$. The usable length of a gap that ends at $e$ is $\max(0, e - p)$. `AlignedAllocator` stores this value as the weight in the tree, and the search does not change. The skipped units from $g$ to $p$ go back as a small gap, so they can join a neighbor later. Rounding every size up to a multiple of $a$ is simpler, because all gaps then start aligned. That method wastes up to $a - 1$ units per block.
2. **Resize in place:** To shrink, release the tail and keep the pointer. To grow, check whether a gap starts exactly at the end of the block and is long enough. If it is, take units from its front, and the contents do not move. If it is not, allocate a new block, copy the old bytes and release the old block. The old block must stay live until the copy is done, and it must survive a failure. The cost is $O(\log G)$ expected in place, and a move adds the copy of the old bytes. `ResizableAllocator` also stores one byte per unit. Creating it therefore takes $O(n)$ time and space, and $10^{15}$ units do not fit on an ordinary machine. A caller that appends to a buffer should grow it by a constant factor, so that the total copying stays linear.
3. **Locking:** Start with one lock around `malloc` and `free`. Every call reads and changes the shared tree and maps, so a lock that covers only a part would let two callers take the same gap. The critical section is short. If threads still wait too often, split the memory into arenas with one lock each, or give each thread a small cache of blocks per size class. The caches need rules for a block that one thread allocates and another releases, and they give up the strict leftmost rule. A read-write lock does not help much, because both calls write.
4. **Bad frees:** The map of live pointers catches a free of unknown memory, a pointer inside a block, and a double free, as long as the address was not handed out again. When it was, the old pointer looks valid. A handle that holds the address and a generation number catches that case, because the number changes at each allocation. The allocator cannot see a use after free, because reads and writes do not pass through it. Debug tools fill released memory with a marker pattern, hold released blocks in quarantine for a while, or put guard pages around blocks. AddressSanitizer combines compiler checks on memory accesses with a quarantine.
5. **Operating system and MMU:** My allocator hands out ranges of any length inside one address range. The operating system works in fixed-size pages, often 4 KB. Page tables map virtual pages to physical frames, and the MMU translates each address in hardware with the help of the TLB. Because of the mapping, a continuous virtual range can use scattered physical frames. External fragmentation of physical memory therefore matters much less for ordinary requests. The MMU also enforces protection between processes, and my allocator offers none inside a process. The two layers work together. A user-space allocator gets large regions through calls such as `mmap`, and it cuts them into small blocks.
6. **Fragmentation:** This is external fragmentation. One measure is $1 - \text{longest gap} / \text{total free}$, and the two helper methods provide both numbers.
   - **Size classes:** Separate free lists for each class make holes easy to reuse. Rounding up to the class wastes some space inside blocks.
   - **Buddy system:** All blocks are powers of two. The partner of a block is one XOR away, so merging is simple. A block can waste almost half of its space.
   - **Best fit:** It keeps long gaps whole more often, but it does not win on every input. Take gaps of 5 and 4, in that order, and requests for 3, 2 and 4. Leftmost fit serves all three, and best fit fails on the last one. A test shows this case.
   - **Compaction:** Moving blocks together removes all holes, but every saved pointer changes. Callers must then hold handles.
   - **Fixed-size blocks:** One block size removes external fragmentation, because every free block fits every request. A free list gives $O(1)$ calls. A bitmap uses one bit per block, and it needs a hint or a second level to find a free bit without a long scan.
7. **Records inside the memory:** Put a header with the size and a used flag in front of each block. `free(pointer)` then reads the size from the header. Walking from header to header visits all blocks, which is called an implicit free list. A footer with the same data, called a boundary tag, lets a block find its left neighbor in $O(1)$. A free block has unused space, so it can also hold the links of the tree or list. The costs are extra bytes per block and the risk that a buffer overrun damages a header.

**Pitfalls:**

- Building an index by size when the rule is leftmost fit. The random tests catch this quickly.
- Joining with only one neighbor. Two gaps that touch then stay separate, and a later request fails.
- Keeping an empty gap after an exact fit. The bound $G \le B + 1$ no longer holds, and the space grows without need.
- Using `>` where `>=` belongs in the tree walk, which misses exact fits.
- Forgetting to update `best` after a child changes. The search then trusts an old value.
- Freeing the old block before the copy in `realloc`, or losing the old block when no room exists.
- Using the size that the caller passes to `free` without checking it. A wrong size releases part of another block.

**How to say it in the interview:**

1. "I will settle the rules first. The leftmost run wins, `free` gets only a pointer, a failed `malloc` returns `-1`, and a bad `free` returns `False`. Is that right?"
2. "My baseline is a linked list of free gaps in address order. Both calls walk the list, so they are linear in the number of gaps. I know that this is too slow, and I use it to fix the merge cases."
3. "`free` needs only two neighbors. One map by gap start and one by gap end find them in constant time, and that covers all four cases."
4. "`malloc` needs the first gap in address order that is long enough. I sort gaps by address in a balanced tree and store the longest gap of each subtree. The search goes left whenever the left side can serve the request."
5. "If you prefer best fit, I sort the same tree by length and take the first gap that is long enough. A plain min-heap does not support that search."
6. "Both calls are $O(\log m)$ expected. I will test an exact fit, a merge on both sides, a double free, and a full memory. Then I will compare random calls with a simple array model."
