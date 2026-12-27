# v001: Solution

**Clarifying questions:**

- Is the matrix square? In place is much harder for a rectangle.
- Are the workers threads that share memory, or separate machines? The reports differ, so ask.
- If they are machines, which values does each one hold at the start, and where must they end up?
- Are worker indices numbered from 0?
- Is the goal only correctness, or also an even load?

**Brute force:** Build a new n by n matrix with `result[j][i] = matrix[i][j]`, then copy it back. This takes $O(n^2)$ time and $O(n^2)$ extra space, so it is not truly in place.

**Optimal approach:** Each off-diagonal position (i, j) trades its value with (j, i). The diagonal does not move. So you swap only the pairs with $i < j$. If you also visit $i > j$, you swap every pair a second time and get the original matrix back.

For workers, give the pairs of row i (all $j > i$) to worker `i mod num_workers`. A pair belongs to exactly one row, its smaller index. So each pair has exactly one owner, and no two workers touch the same cell. Shared memory therefore needs no lock. Extra workers beyond the row count do nothing.

**Why it is optimal:** When all values are distinct, all $n^2 - n$ off-diagonal cells must change. Any in-place algorithm must write each of them, so it needs $\Omega(n^2)$ time. The swap loop matches that and uses a constant amount of extra space per worker.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| One worker | $O(n^2)$ | $O(1)$ |
| Worker k of p (`transpose_share`) | $O(n^2/p + n)$ | $O(1)$ |
| Machines, per worker | $O(n \lceil n/p \rceil + p)$ | $O(n \lceil n/p \rceil)$ for the blocks in this model |
| `balanced_pairs` | $O(n + n^2/p)$ | the returned list |
| Rectangle with r rows and c columns | $O(rc)$ | $O(rc)$ one-byte flags |

The row for `transpose_share` includes the $O(n)$ shape check.

**Variants:**

- **Threads:** Start one thread per share and join them all. The standard CPython build has a global interpreter lock, so only one thread runs Python bytecode at a time. This code therefore shows correct partitioning and should not be sold as a speedup. In C++, Java or with native array code, threads can run in parallel.
- **Separate machines:** Worker k holds a band of rows. After the transpose, its new rows are its old columns. It already holds the small square where its rows meet its own columns, so it transposes that square locally. It sends every other block to the worker whose rows match those columns. The receiver flips the block while writing it. Each sender copies its blocks before it overwrites anything.
- **Even load:** Number the pairs row by row from 0 to $T - 1$, where $T = n(n-1)/2$. Worker k takes the numbers from $\lfloor kT/p \rfloor$ up to but not including $\lfloor (k+1)T/p \rfloor$. A walk over the rows finds the first pair in $O(n)$.
- **Rectangle:** In a flat row-major list, the value at (r, c) moves to index `c * rows + r`. These moves form cycles. Follow each cycle once and mark the visited slots. You can drop the marks by processing a cycle only from its smallest index, but that costs more time.

**Follow-ups:**

1. **Large matrix on one machine:** The inner swap reads one cell along a row and one down a column. The column side misses the cache often. Process square tiles (for example 64 by 64) and swap tile (a, b) with tile (b, a), so both fit in cache together. Tile pairs with $a \le b$ are also a natural unit of parallel work. Memory bandwidth can limit the speedup before the core count does, so measure it. The tile version is not coded here.
2. **Load balance:** Row i has $n - 1 - i$ pairs, so the row rule favors low indices. The gap between worker 0 and worker $p - 1$ is at most about n swaps, while each worker does about $n^2/(2p)$. That is fine when n is much larger than p. Otherwise, use `balanced_pairs`, or join row r with row $n - 2 - r$ so that each joined unit holds n pairs. A middle row has no partner and holds $n/2$ pairs.
3. **Data movement:** With equal bands, each worker sends about $(n^2/p)(1 - 1/p)$ values, so the total is about $n^2(1 - 1/p)$. With the same bands before and after, this is a minimum. A value at (i, j) must end in row j. If another worker holds row j, the value has to travel at least once. To move less data, you must change the layout or the goal. For example, you can keep the data in place and record a transposed flag, so that reads swap the indices.
4. **Failure and restart:** A swap is not safe to repeat, because doing it twice restores the old values. A restarted sender is also a problem if it already overwrote its rows, because it would resend new values. Keep the source rows unchanged, write into a staging copy, and switch over after all blocks arrive. Writing a received block is then safe to repeat. This costs extra space, so say that you are giving up the strict in-place rule.
5. **Larger than memory:** Keep the matrix on disk in tiles. Load tile (a, b) and tile (b, a), transpose both, exchange them and write them back. Record finished tile pairs in a log. A crash between the two writes can lose data, so write to new storage or journal the old tiles first.

**Practice suggestions from the source:**

- In 15 minutes, write the single-worker version. Check that two transposes restore the input, including a 1 by 1 matrix.
- In 20 minutes, try worker counts below and above n and assert that each pair has one owner. Then draw the data transfers between machines.

**Pitfalls:**

- A loop with j over all columns swaps each pair twice and leaves the matrix unchanged.
- Writing `matrix = [list(c) for c in zip(*matrix)]` inside a function only rebinds the local name.
- A negative worker index silently works with Python ranges, so check it.
- If each worker takes some rows and swaps every j in them, two workers can undo each other.
- On separate machines, a worker may not hold both values of a pair, so the thread solution does not carry over.
- Do not claim a thread speedup for pure Python code on the standard CPython build.

**How to say it in the interview:**

1. "I will confirm that the matrix is square and ask whether the workers share memory."
2. "Alone, I swap (i, j) with (j, i) for j greater than i. That is $O(n^2)$ time and $O(1)$ space."
3. "For p workers, row i of the upper triangle goes to worker i mod p. Each pair has one owner, so no lock is needed."
4. "Rows have different lengths. I can show the imbalance and split by pair number if it matters."
5. "On separate machines the main cost is communication. Each worker exchanges one block with every other worker."
6. "For very large data I would work in tiles, stage the output and make retries safe."
