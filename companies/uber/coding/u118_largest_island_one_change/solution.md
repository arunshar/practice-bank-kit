# u118 solution: Largest island after one change

**Clarifying questions:**

- Do corners join two cells, or only sides? The source says only sides.
- Is the change optional? The source says at most one, so an all-land grid keeps its full size.
- May I change the grid that I receive? I assume no, so I keep a separate table of labels.
- How large is the grid? With $n = 500$ there are 250,000 cells, so a quadratic method in the number of cells is too slow.

**Brute force:** For every 0, set it to 1, measure the largest island with a new search, and set it back. A grid has up to $n^2$ zeros and each search visits up to $n^2$ cells, so the time is $O(n^4)$. For $n = 500$ that is about $6 \cdot 10^{10}$ cell visits.

**Optimal approach:** The islands do not change between two trials, so measure each one only once.

1. Scan the grid. When you meet a land cell without a label, search outward from it and give every cell of its island the same new label. Store the number of cells for that label.
2. For every 0, look at its four neighbors and collect the different labels in a set. Changing this cell gives an island of 1 plus the sizes of those labels.
3. Return the largest of these values and the largest island that already exists.

The set is the key detail. A single 0 can border one and the same island on up to four of its sides, and the size of that island must count once.

**Why it is optimal:** Take an all-water grid with $n \ge 2$, whose answer is 1. Suppose a correct algorithm skips one cell on that input. If that cell were land, changing a neighbor of it would give an island of 2, but the algorithm would still return 1. So it must read all $n^2$ cells of that grid, and $O(n^2)$ time matches this bound.

**Complexity:** Each land cell enters the work list once and checks four neighbors. Each 0 checks four neighbors. The time is $O(n^2)$, and validation takes the same time. The label table, the sizes and the work list take $O(n^2)$ space in the worst case. The two variants have the same bounds, with eight neighbors for the second one.

**Variants:**

1. **Which cell:** Remember the position when a 0 beats the best size so far. Use a strict comparison and scan in reading order, so the smallest pair keeps a tie. The start value is the largest existing island, and the position is `None`. If the grid has a 0, some 0 beats that start value. Without land, any new cell gives 1, which beats 0. With land, the largest island does not fill the grid, so at least one 0 touches it, and changing that 0 makes the island larger.
2. **Corners also join cells:** Use eight steps in both phases. Using them in only one phase gives wrong answers.

**Follow-ups:**

1. **Measuring again for every 0:** This is the brute force, and it costs $O(n^4)$. The label table replaces each new search with at most four lookups.
2. **The other way to group cells:** The code uses a breadth-first search, and depth-first search gives the same labels. The other tag is union-find. Join each land cell with its right neighbor and its lower neighbor when they are land, and keep the size at each root. For every 0, collect the different roots of its neighbors. The time is $O(n^2 \alpha(n^2))$, where $\alpha$ is the very slowly growing inverse Ackermann function. Search is simpler here. Union-find is better when land cells arrive one at a time, as in entry u004 of this bank.
3. **Writing into the grid:** With permission, store the labels in the grid itself. Number them from 2 upward, because 0 and 1 already have a meaning there. This saves the label table. The work list can still hold many cells, so the worst-case space stays $O(n^2)$. The change also destroys the caller's data unless you restore it.
4. **Recursion on a large island:** The depth can reach the number of cells in the island. Python stops at a depth of about 1000 by default, so a recursive search fails on 250,000 land cells. I use a list as an explicit queue.
5. **Two changes:** Keep the label table. Two changed cells form one island only when they share a side or touch a common island. For such a pair, the size is 2 plus the sizes of the different labels around both cells. Each pair then costs $O(1)$, but there can be $O(n^4)$ pairs. Limit the pairs to cells that are next to each other or that touch a common island, and also keep the best single change. I do not have a method for two changes that is close to linear.
6. **A grid that is too large for one machine:** Split it into tiles and label each tile on its own. Each tile sends the labels along its border with their sizes, and a merge step joins labels that meet across a border. Send each tile the final label and size for its own border labels, and the same for the cells just across its border. Each tile can then check its own zeros, because a 0 needs only its four neighbors. The answer is the largest value over all tiles.

**Pitfalls:**

- Without the set, example 5 gives $1 + 3 \cdot 5 = 16$, because the same island is added once per side. The right answer is 6.
- An all-land grid has no 0 to try, so the result must start from the largest existing island.
- An all-water grid has no labels, so `max` needs a default of 0.
- A row index of -1 reads the last row in Python, so check the lower bound too.
- Giving a cell its label only when it leaves the work list can add it twice.

**How to say it in the interview:**

1. "Only shared sides join cells, and I may also change nothing. Is that right?"
2. "Trying each 0 with a new search costs $O(n^4)$. The islands stay the same between trials, so I measure them once."
3. "First pass: I label every island and store its size. Second pass: for each 0, I add 1 to the sizes of the different islands around it."
4. "I collect labels in a set, because two or more sides of a 0 can belong to one island."
5. "I start the answer at the largest existing island, which covers a grid without any 0."
6. "Both passes touch each cell a constant number of times, so time and space are $O(n^2)$. I will test all land, all water, and a 0 that touches one island on two sides."
