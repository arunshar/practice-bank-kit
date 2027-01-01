# g141 solution: Fewest brush strokes that paint a fence

The source tags this question with dynamic programming and recursion.

**Clarifying questions:**

- Can a horizontal stroke cross a plank that is shorter than its row? The rule says no.
- Can strokes overlap? I assume yes, and the count does not change.
- Can a plank have height 0? I assume yes, and it needs no paint.
- How large are $n$ and the heights? Heights up to $10^9$ rule out any loop over rows.

**Brute force:** Choose which planks get a vertical stroke. For each choice, every row needs one horizontal stroke for each unbroken run of planks that still has an unpainted spot in that row. There are $2^n$ choices, so this takes $O(2^n \cdot nH)$ time for a tallest plank $H$. It is a good test for small fences.

**Optimal approach:** Look at a run of neighboring planks that are all painted up to a height $b$, and let $m$ be the lowest plank height in the run. There are only two sensible choices.

- **All vertical:** Use one vertical stroke for each plank. This costs the number of planks $L$.
- **Full rows:** Paint the $m - b$ rows from $b + 1$ to $m$ across the whole run. The planks of height $m$ are then finished. They split the rest into shorter runs, and each of those is the same problem with base $m$.

The answer for a run is $\min(L,\ (m - b) + \text{sum over the shorter runs})$. The whole fence is a run with base 0. `min_paint_strokes_short` writes this recursion directly, and it is a good first version in an interview.

A stack removes the recursion and the repeated search for the minimum. Read the planks from left to right, and keep open runs with strictly increasing heights. When a shorter plank arrives, the taller runs on top of the stack are complete. Close each one with the formula above, where the base is the larger of the new plank's height and the next height on the stack. Then add its plank count and its cost to the run that contains it. A final plank of height 0 closes everything.

**Why it is correct:** Take a run with base $b$ and lowest height $m$, and consider any plan for the part above $b$.

1. If every plank gets a vertical stroke, the plan costs at least $L$.
2. Otherwise some plank $p$ has no vertical stroke. Each of the rows $b + 1$ to $m$ must then be painted at $p$ by a horizontal stroke, which makes at least $m - b$ strokes. Stretching them over the whole run is legal, because every plank in the run has height at least $m$.
3. No horizontal stroke above row $m$ can cross a plank of height $m$. Each such stroke, and each vertical stroke on a plank taller than $m$, therefore helps exactly one of the shorter runs. Those runs need at least the sum of their own best costs.

So no plan beats the smaller of the two choices, and both choices can be carried out.

**Why it is optimal:** The answer can depend on every plank. For example, in a fence of zeros, changing any single height to 1 changes the answer from 0 to 1. A correct method must read all $n$ heights, which takes $\Omega(n)$ time. The stack version matches that bound.

**Complexity:** Each plank adds at most one new run and one merged run to the stack, and each run is closed once. Time is $O(n)$ and does not depend on the heights. Let $D \le n$ be the number of distinct heights. Space is $O(D)$, because the heights on the stack strictly increase.

The source's note names two targets, which are $O(n \log n)$ with a minimum stack or a sparse table, and $O(n^2)$ for the plain recursion. The stack above reaches $O(n)$.

`min_paint_strokes_short` scans each run again at every level, so it takes $O(nD)$ time, which is $O(n^2)$ in the worst case. Its calls nest up to $D + 1$ deep, which breaks Python's default limit of 1,000 on a long staircase.

**Variants:**

1. **Horizontal strokes only:** Scan from left to right. When plank $i$ is taller than plank $i - 1$, the extra rows must start a new stroke at plank $i$. The answer is the sum of $\max(0, a_i - a_{i-1})$ with $a_0 = 0$. This takes $O(n)$ time and $O(1)$ extra space in principle. The code builds one shifted copy of the list for clarity, so it uses $O(n)$.

**Follow-ups:**

1. **Horizontal strokes cover at most $W$ planks:** The full-row argument fails, because one row may now need several strokes, and the gaps between them can be filled by vertical strokes.
   - *Approach:* Go through the planks from left to right. For each row, remember how many more planks its latest stroke still covers. At each plank, try a vertical stroke and no vertical stroke. Without one, each row of the plank that is not covered starts a new stroke there. A stroke that starts at the first unpainted spot is never worse than one that starts earlier.
   - *Grouping:* Rows between two neighboring distinct heights exist on the same planks, so they share one remembered number.
   - *Cost:* With $D$ distinct positive heights and $w = \min(W, n)$, there are at most $w^D$ states at each plank. Time is $O(D \log D + n \cdot D \cdot w^D)$, which is exact but exponential in $D$. I do not know a polynomial method for this reading.
   - *Checks:* When $W \ge n$, the answer equals the base answer. When $W = 1$, it is the number of planks with positive height. A flat fence of height $H$ gives $\min(n,\ \lfloor n / W \rfloor H + \min(n \bmod W, H))$.
   - *Second reading:* A wide brush could also paint $W$ neighboring planks with one vertical stroke, or $W$ neighboring rows with one horizontal stroke. I would ask about this. Vertical strokes could then cover planks from two different runs, so the runs would no longer be independent.
2. **Return the strokes:** Keep the closed runs as a tree. For each run, store its base, its lowest height, its planks and which choice was cheaper. Then walk from the top and emit either vertical strokes or full rows. The list has at most $n$ strokes, so this stays $O(n)$ in time and space.
3. **Different costs:** The choice becomes $\min(vL,\ c(m - b) + \text{sum over the shorter runs})$. The proof is the same, because it only counts strokes of each kind.
4. **A staircase:** The heights $1, 2, \dots, n$ put every plank in its own nested run. The plain recursion then takes $O(n^2)$ time and recurses $n + 1$ deep. The stack still takes $O(n)$ time.

**Pitfalls:**

- **Wrong band height:** The full rows cost $m - b$. Using $m$ counts the rows below the run again. The source warns about this mistake.
- **Comparing only once:** The choice between vertical strokes and full rows must be made for every run. In Example 1, the whole fence uses full rows, and plank 4 alone can use a vertical stroke.
- **Equal heights:** Two planks with the lowest height both split the run. Splitting at only one of them still works, but the other then forms a run with a band of 0 rows.
- **Runs left open at the end:** Without the final 0, a fence that ends on a tall plank returns too few strokes.
- **Looping over rows:** A plank of height $10^9$ must not cause $10^9$ steps.

**How to say it in the interview:**

1. "For a block of planks, either I paint each plank vertically, or at least one plank is not painted vertically."
2. "In the second case every row up to the shortest plank needs a horizontal stroke, and I can stretch each of them over the whole block."
3. "The shortest planks are then done, and they split the block into independent smaller blocks. I take the minimum of the two choices for every block."
4. "The direct recursion is quadratic in the worst case. This is the same block structure as the largest rectangle in a histogram, so a stack of increasing heights gives linear time."
5. "On the example, the bottom row costs 1, the first two planks cost 1, and plank 4 costs 1. The total is 3, which beats 5 vertical strokes."
6. "If a horizontal stroke can cover only $W$ planks, the blocks stop being that simple, and I would track how far the latest stroke in each row reaches."
