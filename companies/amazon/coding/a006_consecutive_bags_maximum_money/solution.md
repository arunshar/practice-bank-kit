# a006 solution: Maximum money from k consecutive bag positions

**Clarifying questions:**

- Can segments overlap, and do overlapping amounts add up? The reported contract says that they are disjoint.
- Are both ends of a segment included? They are.
- Can the window cover empty bags before the first segment or after the last one? It can, because the row has no end.
- Does the modulus apply to the largest true total? It does.
- Are the segments sorted, and can an amount be negative? The source states no order, and every amount is at least 1.

**Brute force:** Fill an array with every position and slide a window of `k` positions over it. This takes $O(C)$ time and memory, where $C$ is the largest coordinate. It is a good answer when coordinates are small. Here $C$ can be $10^9$, so the array does not fit in a normal memory limit.

**Optimal approach:** Only a few window positions matter. Some best window either begins at the start of a segment or finishes at the end of a segment. There are at most $2n$ such windows.

Each candidate needs a fast total. Let $F(x)$ be the money in all bags at or left of position $x$. The window $[l, l+k-1]$ then holds $F(l+k-1) - F(l-1)$. The code computes $F(x)$ in three steps:

1. Sort the segments, and store the total money before each one.
2. Use binary search to find the last segment that starts at or before $x$.
3. Add the stored total and the covered part, which is $(\min(x, end) - start + 1) \cdot money$.

The code uses the same function for both edges of the window. A partly covered segment therefore needs no special case.

On the source example, the window that finishes at position 7 is $[3, 7]$. Its total is $F(7) - F(2) = 20 - 4 = 16$, which is the answer.

**Why it is optimal:** Let $v(p)$ be the money at position $p$, and suppose that the best total is positive.

1. A window far to the left holds 0, so there is a leftmost best window. Call its first position $l$.
2. The window that starts at $l-1$ is strictly worse, so $v(l+k-1) > v(l-1)$.
3. The window that starts at $l+1$ is not better, so $v(l+k) \le v(l)$.
4. Suppose that $l$ is not a segment start. Then $v(l) \le v(l-1)$, because $l$ is either empty or inside the same segment as $l-1$.
5. Steps 2 to 4 give $v(l+k) \le v(l) \le v(l-1) < v(l+k-1)$. The money drops right after position $l+k-1$, so that position is a segment end.

The leftmost best window is therefore one of the candidates. If the best total is 0, the code returns its starting value of 0.

Any correct algorithm must also read all $n$ segments in the worst case, because an unread segment could hold the largest amount. This gives an $\Omega(n)$ lower bound. Sorting and searching add a factor of $\log n$ to that bound. This note does not claim that the extra factor is necessary.

**Complexity:** Sorting takes $O(n \log n)$ time. The $2n$ candidates need two binary searches each, which also takes $O(n \log n)$ time. Memory is $O(n)$, and neither cost depends on $k$ or on the size of the coordinates.

If the segments are already sorted, two pointers can replace the binary searches and the scan takes $O(n)$ time. The binary search version is easier to write correctly under time pressure.

**Variants:**

- **Compressed array:** The runs are the segments, so `max_window_total` solves it unchanged. It never expands the array, and it stores running sums per run. Memory therefore depends only on the number of runs. Prefix sums over every index would break the memory limit just as the full array does.
- **Overlapping segments:** Add `money` at `start` and subtract it at `end + 1`. Sweep the change points from left to right to get at most $2n - 1$ disjoint pieces, each with a constant amount. Then run the same routine on those pieces. The cost stays at $O(n \log n)$ time and $O(n)$ memory. In a fixed-width language, the total can reach $2 \cdot 10^5 \cdot 10^{15} = 2 \cdot 10^{20}$ under the stated limits. That does not fit in 64 bits, so ask for tighter limits or use a wider type.

**Follow-ups:**

1. **Very large, sparse coordinates:** The solution stores only segments and their running totals. A coordinate is used in arithmetic and comparisons, and it is never an array index. The full-size test has 200,000 segments with coordinates close to $10^9$.
2. **Return the leftmost best window:** Keep the first position of each candidate, and choose the largest total with the smallest first position. The proof above shows that the leftmost best window is itself a candidate, so this tie rule is exact when the best total is positive. If every bag is empty, every window ties and no leftmost one exists.
3. **Many values of `k`:** Sort once and build the running totals once, because neither depends on `k`. Each query then costs $O(n \log n)$ with binary search, or $O(n)$ with two pointers. If the same `k` repeats, cache its answer.
4. **Negative amounts:** The amount can now also rise right after a negative segment or drop right before one. Add the windows that begin at `end + 1` and the windows that finish at `start - 1`. In an endless row the answer is at least 0, because a window may cover only empty bags. In a bounded array, keep only the windows inside it and also check the first and last ones.

**Pitfalls:**

- Taking the remainder before comparing gives wrong answers, because remainders do not keep the order of the true totals. Example 3 fails with that bug.
- Checking only windows that begin at a segment start misses the source example. Those windows reach at most 14, and the answer is 16.
- Checking only windows that finish at a segment end fails example 2. Those windows reach at most 20, and the answer is 21.
- A partial segment needs `length * money`, and the whole product must be added or subtracted. Missing parentheses are the usual bug.
- Both ends are included, so a segment has `end - start + 1` bags.
- A window total can reach $10^{15}$, so Java or C++ code needs a 64-bit integer.

**How to say it in the interview:**

1. "I will first confirm that segments are disjoint, both ends count, and the modulus applies to the true maximum."
2. "With small coordinates I would fill an array and slide a window. Coordinates go up to a billion, so I will work with the segments directly."
3. "When I slide the window one step, the total changes by the bag that enters minus the bag that leaves. That difference changes only at segment edges, so I only check windows lined up with a segment start or a segment end."
4. "I sort the segments and store running totals. A function gives the money up to any position with one binary search, and a window is the difference of two calls."
5. "I will trace the sample. The window that finishes at 7 covers 3 to 7 and gives 16."
6. "The cost is $O(n \log n)$ time and $O(n)$ memory. I compare exact 64-bit totals and take the remainder once at the end."
