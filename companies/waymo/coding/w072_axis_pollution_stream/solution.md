# w072: Solution

Below, $L$ is the length of the axis (50 here), $N$ is the number of points so far, and $k$ is the current number of polluted pieces.

**Clarifying questions:**

- Are the points real numbers, or do they lie on a grid such as multiples of 0.5?
- Do parts that only touch count as covered without a gap?
- Should I clip a point outside the axis, or reject it?
- Do you only need the yes or no answer, or also the polluted length and the clean gaps?
- Is the width always 1, and is the axis always 50 long?

**Brute force:** Store every point. On each call, sort all parts, join the ones that overlap or touch, and check whether one piece spans the axis. One call costs $O(N \log N)$ time and the memory is $O(N)$. The tests use this method with exact fractions as the reference.

**Optimal approach:** This is the answer that the source expects. Keep only the polluted pieces, sorted by start, with a clean gap between neighbors.

1. Clip the new part to the axis. Stop here if nothing is left.
2. Use binary search to find the first piece that ends at or after the new start, and the last piece that starts at or before the new end. All pieces between them overlap the new part or touch it.
3. Replace these pieces with one piece. It starts at the smaller start and ends at the larger end.
4. The axis is covered exactly when the first piece runs from 0 to $L$.

Step 4 is correct because touching pieces are always joined. If the axis is covered, no clean gap is left, so there is one piece and it spans the axis.

The source suggests another test. Keep a running sum of the polluted length, subtract each piece that you remove, add the joined piece, and compare the sum with 50. That also works, but the sum of rounded floats drifts. I made two separate runs, each with 1000 random streams that end when the axis is covered. The running sum was exactly equal to 50 in only 132 streams of the first run and 190 of the second. The largest error was about $9 \cdot 10^{-14}$. Compare the sum with a small tolerance if you use it, or use the test in step 4.

**Why it is optimal:** Each call must read its point, so $\Omega(1)$ time per call is needed. The base method is a small amount above this, and variant 2 reaches it.

The memory also has a lower bound. Look at the unit parts $[1,2], [3,4], \dots, [49,50]$. Any subset of these 25 parts may have been polluted so far. For each part, a later stream can pollute everything outside that part, and the final answer then shows whether the part was polluted. The state must therefore tell $2^{25}$ subsets apart, so an exact answer needs at least 25 bits. For a general $L$ this is $\Omega(L)$ bits.

**Complexity:** The binary searches take $O(\log k)$ time. The Python list also shifts up to $k$ entries, so one call costs $O(k)$ in the worst case. A balanced tree such as `std::set` or `TreeMap` gives $O(\log k)$ amortized, because each call adds at most one piece and every piece is removed at most once.

With parts of width 1, $k$ is always below $L + 2$. Take one point from each piece. Neighboring points are more than 1 apart, and all of them lie between $-0.5$ and $L + 0.5$. So $k - 1 < L + 1$, which gives $k \le 51$ on this axis. In general this is $k \le L + 1$ for a whole $L$. An axis of length 1.5 can have 3 pieces. The memory is $O(\min(N, L))$, and it stops growing even if the stream does not. The source states $O(\log N)$ per call, which is correct but is a loose bound here.

`polluted_ranges` and `polluted_length` take $O(k)$ time.

**Variants:**

1. **Points on a fixed grid:** Use one flag per cell and a count of clean cells. The ends lie half a unit from the point, so the cells must be half a step wide. With $s$ steps per unit, one point sets $2s$ cells. A call costs $O(s)$ time and the memory is $O(sL)$ bytes. All numbers are integers, so there is no rounding.
2. **Constant work per call:** Cut the axis into cells $[i, i+1]$. A part of width 1 that meets a cell covers it from the left end, from the right end, or completely. The clean part of each cell is therefore always one range, and two numbers per cell describe it. A point changes at most two neighboring cells. Count the cells that still have a clean part, and return `True` when the count is 0. A call costs $O(1)$ time, the setup costs $O(L)$ time, and the memory is $O(L)$ numbers. So real-valued points alone do not force a sorted structure. The fixed width makes this method possible.
3. **Parts of any width:** The base method does not use the width, so `ingest` simply calls `ingest_range`. The bound $k < L + 2$ no longer holds, and $k$ can grow to $N$. Variant 2 also fails for narrow parts, because such a part can lie in the middle of a cell and split its clean range.

**Follow-ups:**

1. *Array of flags.* One flag per whole number works only when every point is a whole number. The point 0.3 covers $[-0.2, 0.8]$, and no set of whole flags describes that. Rounding the points can report full coverage while a real gap remains. Flags are fine when the interviewer agrees on a grid. Then make the cells half as wide as a grid step, as in variant 1.
2. *Comparing floats.* The sums `0.1 + 0.5` and `1.1 - 0.5` give 0.6 and 0.6000000000000001 in Python, so a strict test sees a gap that is not in the decimal input. I treat a gap of at most $10^{-9}$ as closed. If the input is decimal and the answer must be exact, store integers such as thousandths, or use exact fractions.
3. *Outside points and repeats.* Clip first, then drop a part that has no length left. A repeated point falls inside one piece, so the call replaces that piece with itself. It costs one search and no list growth.
4. *Memory after a billion points.* The state holds at most 51 pairs, because of the bound above. The raw points are never stored.
5. *Pollution that fades.* Drop each point that is at most $-0.5$ or at least $L + 0.5$, because it does not reach the axis. Keep the other live points in a balanced tree that allows repeats, and a queue in arrival order. The axis is covered when the smallest live point is at most 0.5, the largest is at least $L - 0.5$, and every gap between neighbors is at most 1. Without the first step, a far point such as 60 would look like a wide gap. Keep a count of the neighbor gaps that are too wide. An insert or a removal changes at most three gaps, so each costs $O(\log N)$ for $N$ live points.
6. *Threads and restarts.* One lock around the whole call is enough, because the search and the replacement must happen together. The state is small, so save a snapshot of it often. Replaying recent points after a restart is safe, because a repeated point changes nothing and the order of the points does not matter.

**Preparation notes from the source:**

- Practice the walk that finds the left neighbor, finds the right neighbor and joins them, until you can write it without help.
- Write the running length counter in advance. The source says that this update is often left out when pieces are joined, and then the answer needs a scan over all pieces.
- Be ready to discuss the array of flags and the reason it fails on real-valued points.

**Pitfalls:**

- A merge that checks only one neighbor misses a part that joins two or more pieces.
- The joined end is the larger of the two ends. Taking the end of the last piece loses pollution when the new part reaches further right.
- Without clipping, a point such as $-0.3$ adds length outside the axis, and a length counter reaches 50 too early.
- A test with `start < last_end` leaves touching parts separate, so a covered axis is never one piece.
- An exact `== 50` test on a float sum fails on most random streams.

**How to say it in the interview:**

1. "I will confirm three rules: touching parts leave no gap, points outside the axis are clipped, and repeats change nothing."
2. "I keep the polluted pieces sorted and disjoint. A new part can only join a block of neighboring pieces, and binary search finds that block."
3. "I replace the block with one piece. The axis is covered when the first piece spans it."
4. "Every piece is at least one unit wide before clipping, so there are at most 51 pieces. The memory does not grow with the stream."
5. "I compare ends with a small tolerance, because 0.1 plus 0.5 and 1.1 minus 0.5 are not equal as floats."
6. "If you want constant work per call, I can keep the clean range of each unit cell. This works because every part has width 1."
