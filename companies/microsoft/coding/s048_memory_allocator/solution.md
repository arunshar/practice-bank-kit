# s048: Contiguous memory allocator with allocate and free, solution

The source gives no examples, so there is nothing to correct. It says that the grading looks at three things: a correct split, a correct join on release, and a clean out-of-memory path. The choice of data structure matters less. Some parts of this answer are adapted from the ByteDance bank entry b024.

**Clarifying questions:**

1. Does `free` get the offset only, or the offset and the size? I assume the offset only, so the pool must remember sizes.
2. How should a failed request look? I return `None`, because offset 0 is valid and `-1` is a legal Python index.
3. What happens on a double free or on an unknown offset? I raise `ValueError` and leave the pool unchanged.
4. Which run should win when several fit? I start with the lowest offset, which is called first fit.
5. Can live regions move? I assume that they cannot, because callers hold raw offsets.
6. How large is `n` compared with the number of calls? This decides whether one cell per unit is acceptable.

**Brute force:** Keep one flag per unit, plus a dictionary from offset to size. `allocate` scans for `size` free flags in a row, and `free` clears the flags of one region. An allocation costs $O(n)$ time, a release costs $O(\text{size})$, and the space is $O(n)$. Free neighbors join by themselves in this model, so the tests use it as the reference.

**Optimal approach:** Keep a doubly linked list of blocks in address order. Each block has an offset, a size and a free flag, and the list covers the whole pool without holes.

The key insight is one invariant: two free blocks are never neighbors. Each free block is then a complete free run. A request fits somewhere exactly when some single free block is large enough, so `allocate` can look at one block at a time.

- **Allocate:** Walk the list and stop at the first free block with enough units. If it is larger than the request, split it. The left part becomes the region, and the right part stays free. If the sizes are equal, do not create an empty block. If the walk ends, return `None`.
- **Free:** A dictionary maps the offset of each live region to its block. Mark the block free, and then check both neighbors. The list gives them in $O(1)$. Absorb the right neighbor if it is free, and let a free left neighbor absorb the result.
- **Sentinel:** One extra block, marked as used, sits before the first block and after the last one. It stops the joins at both ends of the pool, so the code needs no edge checks.

This table shows example 1 at the call `free(4)`:

| Step | Blocks |
|---|---|
| before | free `(0, 4)`, used `(4, 3)`, free `(7, 3)` |
| join with the right neighbor | free `(0, 4)`, free `(4, 6)` |
| join with the left neighbor | free `(0, 10)` |

The two steps restore the invariant because only the released block changed its state. No other pair of neighbors can have become free together.

**Why it is optimal:** `MemoryPool` is correct because of the invariant. It returns the lowest legal offset: a region that started inside a free block could move left to the start of that block. The release costs $O(1)$ expected time, and no method can beat a constant by more than a constant factor. The first-fit walk is not the fastest search. `FastPool` in the variants removes the walk in most calls. I would still write the list first, because the graded parts are the split, the join and the failure path.

**Complexity:** Let $B$ be the number of blocks in the list. With $L$ live regions there are at most $L + 1$ free blocks, so $B \le 2L + 1$. Let $c$ be the number of free blocks in one size class. Dictionary costs are expected costs.

| Class | `allocate` | `free` | Space |
|---|---|---|---|
| Unit flags (brute force) | $O(n)$ | $O(\text{size})$ | $O(n)$ |
| `MemoryPool` | $O(B)$ | $O(1)$ | $O(B)$ |
| `SmallestFitPool` | $O(\log B)$ search, $O(B)$ list shift | $O(B)$ list shift | $O(B)$ |
| `FastPool` | $O(1)$ in most calls, $O(c)$ at worst | $O(1)$ | $O(B)$ |
| `PowerOfTwoPool` | $O(\log n)$ splits | $O(\log n)$ joins | $O(L + F + \log n)$ |

Here $F$ is the number of free pieces in `PowerOfTwoPool`. Each split or join there also pays for heap work, which is logarithmic in the heap size. A joined piece leaves a stale entry in its heap. Without a cleanup, a long run of `allocate(1)` and `free` calls would grow the heaps without limit. The code therefore rebuilds a heap when its length passes twice the number of free pieces plus 8. Each rebuild removes more stale entries than it keeps live ones, so it adds only constant amortized work to each split or join.

I timed one case on my machine. The pool had 5000 free holes of one unit in front of the only useful run. After setup, 2000 pairs of `allocate(2)` and `free` took about 0.3 to 0.5 s with `MemoryPool` and about 0.003 to 0.005 s with `FastPool`. The times will differ on other machines.

**Variants:**

- **Shortest run:** `SmallestFitPool` keeps the free blocks sorted by `(size, offset)`. A binary search finds the first one that is large enough. Python shifts list entries on each insert, and a balanced tree would make every step $O(\log B)$.
- **Any run, but faster:** `FastPool` groups free blocks by size. Class $k$ holds the sizes from $2^k$ to $2^{k+1} - 1$, and a bitmap marks the classes that are not empty. First, try up to eight blocks of the request's own class, because they waste little. Next, take any block of a higher class, because all of them fit. The bitmap finds that class with one bit operation. Last, check the rest of the own class, so that a request never fails while a run fits.
- **Power-of-two regions:** `PowerOfTwoPool` is a buddy allocator. A piece of size $2^k$ at offset $x$ has one partner, at offset $x \oplus 2^k$. An allocation cuts a larger piece in half until the size is right. A release joins with the partner while the partner is free, and then repeats one level up. A pool whose size is not a power of two starts as one piece per 1 bit of `n`.

All three run-based classes share the split and the join. Only the search and its index change, which makes the strategy easy to replace.

**Follow-ups:**

1. **Faster allocation:** Group the free blocks by size, as `FastPool` does. This attacks the slow part, which is the walk over used blocks and small holes. Boundary tags solve a different problem: they find the neighbors on release in constant time when there is no separate list. A buddy scheme bounds both operations by the number of levels, about $\log_2 n$, and it pays with rounded sizes.
2. **First fit, best fit or buddy:** First fit is simple, but small leftovers collect at the low end and slow the walk. Best fit saves large runs, but it can leave holes that are too small to use. Neither one wins on every input, and the tests hold a case for each side. With free runs of 4 and 2, the requests 2 and 4 both succeed only under best fit. With free runs of 5 and 4, the requests 3, 2 and 4 all succeed only under first fit. Buddy joins are quick, but rounding wastes units inside regions, and two free neighbors that are not partners cannot join. For a heavily fragmented pool with mixed sizes, I would pick size classes with immediate joining. The search stays short, and the choice stays close to best fit. I would replay a real request trace before I commit to it.
3. **External fragmentation:** The free units exist, but they are split into runs that are too short. In example 1, seven units are free and a request for 5 fails. Joining restores the longest run that the live regions allow. It cannot remove a gap that a live region causes. One measure is $1 - \text{longest run} / \text{total free}$. The stronger fix is compaction, which needs handles that the pool can redirect. Another fix is paging, which maps scattered pages to one continuous range.
4. **First test cases:** I would write an exact fill, then a request that must fail on a full pool. Next comes a request that fits only after a join, with the middle region released last. Then I add a double free, an offset inside a region, `size = 0`, a size above `n`, and a random comparison with the unit flags.
5. **Stale offsets:** The pool detects a double free while the offset is not live. It cannot detect one after the offset was given to a new owner, because both handles are the same integer. A handle with the offset and a serial number fixes this. The pool compares the serial number on release and rejects an old one.
6. **Bookkeeping inside the pool:** Store a header before each region with its size and a used bit. The next block starts at the current address plus the size. A copy of the size at the end of each block, called a boundary tag, lets a release find its left neighbor. A free block can hold the list pointers in its own unused space. Sizes are rounded for alignment, so the low bit of the size is free to hold the used bit. The risk is that a buffer overrun can corrupt the headers.
7. **Many threads:** One lock around each call is correct, and I would start there. If threads wait too long, split the pool into several arenas with one lock each. Small sizes can also use a cache per thread that refills in batches. The cost is memory that sits idle in one thread's cache while another thread fails.

**Pitfalls:**

- `if not offset` treats offset 0 as a failure. Test `offset is None`.
- An exact fit must not leave a free block of size 0.
- A release that joins only one side leaves two free neighbors, and a later request fails for no good reason.
- After a left join, the released block object is gone. The index must refer to the block that survived.
- A size index must drop a block before its size changes. Otherwise the block stays in the wrong class.
- A plain Python `dict` is a poor queue. After many deletions at the front, `next(iter(d))` must skip every deleted slot again. An earlier version of `FastPool` had this bug, and a run of allocations that emptied one class took quadratic time. An `OrderedDict` finds its first entry in $O(1)$.
- `FastPool` without its last step would fail a request although a run fits. One test covers exactly that case.
- In a buddy scheme, a partner that is only partly free must not join. Checking the set of the same level handles this.

**How to say it in the interview:**

1. "The handle is the start offset, a failed request returns `None`, and a bad free raises an error. Does that match what you want?"
2. "I keep every block, free or used, in a doubly linked list in address order. My invariant is that two free blocks never touch."
3. "Allocate takes the first free block that fits and splits off the rest. An exact fit leaves no empty block."
4. "Free finds its block through a dictionary and joins with the right and the left neighbor in constant time. A sentinel removes the edge cases."
5. "I test an exact fill, a request that fits only after a join, a request that must fail, and a double free."
6. "First fit is simple, and the walk is its weak point. My next step is free lists grouped by size, and I can compare that with best fit and buddy."
