# w053 solution: Drone stay or drop assignment

The page's hint and solution panels were collapsed. The method below is my own, and the source did not confirm it.

**Clarifying questions:**

- Does the drop rule look at start cells or final cells? The statement says start cells.
- Does "adjacent" include diagonals? It does not. Only the same row with columns 1 apart counts.
- Do the drones need an order of movement? Only the final layout is checked.
- Can a start cell repeat? It cannot.
- Do you need only yes or no, or the commands too?

**Brute force:** Try all $2^n$ command lists and check both rules for each one. With hash sets, one check is expected $O(n)$, so the total is $O(2^n \cdot n)$. It is useful only as a test oracle.

**Optimal approach:** First ask which pairs of drones can conflict at all.

- Two droppers from different rows end in different rows, so they cannot conflict.
- A dropper from row $r$ ends in row $r+1$. A stayer in row $r+1$ within one column would have blocked the drop. So a legal dropper never conflicts with a stayer from the row below.
- Two stayers in one row conflict exactly when their columns are 1 apart.
- Two droppers from one row conflict under the same condition.

So the only constraints are between drones that start side by side. Such a pair cannot both stay and cannot both drop, so their commands differ.

Group each row into **runs**, which are maximal blocks of consecutive columns. Commands must alternate along a run. A run of length 2 or more has only two patterns: drop the 1st, 3rd, 5th drones, or drop the 2nd, 4th, 6th. A pattern works when every drone that it drops has three empty cells below. A run of length 1 can always stay.

The answer is `True` when every run has at least one working pattern. To find runs, put the cells in a hash set. Start a run at each cell whose left neighbor is absent, and walk right.

**Why it is optimal:** The method takes expected $O(n)$ time. No correct method can skip input in the worst case. Take the pair $(0,0), (0,1)$ and $n-2$ drones far away. The answer is `True`. If a method never reads one far drone, move that drone to $(1,0)$. The answer becomes `False`, but the method sees the same data. So $\Omega(n)$ reads are needed.

**Complexity:** Time is expected $O(n)$ and space is $O(n)$. Each drone is walked once and makes three lookups below. Sorting by (row, col) also works. It costs $O(n \log n)$ and does not rely on hashing.

**Variants:** All three reuse the list of working patterns for each run.

- **Return the commands:** Pick any working pattern in each run and mark its drones `drop`.
- **Fewest drops:** Pick the smaller working pattern in each run. A single drone stays.
- **Count the choices:** The runs are independent, so multiply the numbers of working patterns. A single drone has 2 patterns when it may drop and 1 otherwise. Reduce modulo $10^9+7$.

**Follow-ups:**

1. **Is a general solver needed?** No. The source page is tagged 2-SAT, which suggests one. The problem can be written as 2-SAT, with one boolean $x_i$ for "drone $i$ drops". A blocked drone gives $\neg x_i$, and a touching pair gives $x_i \oplus x_j$. The pair constraints form disjoint paths, so checking the two patterns of each path is enough.
2. **No drop rule:** Now a dropper can hit a stayer from the row below. If drone $a$ drops and drone $b$ starts in the next row within one column, then $b$ must drop too. That is the clause $x_a \Rightarrow x_b$. Touching pairs still give $x_a \oplus x_b$. Constraints now cross rows, so a 2-SAT solver is a natural tool. Build the implication graph and find its strongly connected components. The answer is `False` exactly when some $x_i$ and $\neg x_i$ share a component. Each drone has a constant number of clauses, so the time is expected $O(n)$. The search must be iterative, because a column of $10^5$ drones gives a very deep path. In example 2, one top drone must drop, so both bottom drones must drop. The bottom drones touch, so that is a contradiction.
3. **Can it be faster?** Not asymptotically, by the argument under "Why it is optimal".
4. **Drones arrive one at a time:** A new drone can merge the run on its left with the run on its right. Its own drop may be blocked by a drone that is already below it. It can also block the drones at $(r-1, c-1)$, $(r-1, c)$ and $(r-1, c+1)$. Keep runs in a disjoint-set structure. For each run, keep one "pattern still works" flag for each column parity. A merge combines the flags by parity, and a new block clears one flag. Count the runs of length 2 or more with both flags cleared. Blocks never go away and runs only grow, so a `False` answer stays `False`.

**Pitfalls:**

- Checking only the cell straight below. The two diagonal cells below also block.
- Checking the drop rule against final cells.
- Checking each touching pair on its own. In example 7 every pair has a working choice, but the run of four does not.
- Treating a run of length 1 as a problem. It can always stay.
- Building a general 2-SAT solver for the base problem, which spends interview time on code that you do not need.
- Using recursion for a graph search on $10^5$ drones in Python.

**How to say it in the interview:**

1. "Let me restate the two rules. The drop rule reads start cells, so whether a drone may drop is fixed before I choose anything."
2. "Brute force is $2^n$ command lists. I want to find which pairs can really conflict."
3. "The drop rule removes every conflict across rows. Only side-by-side drones in one row interact, and they need different commands."
4. "So each block of consecutive columns alternates. There are two patterns, and I test whether each one drops only free drones."
5. "A hash set finds the blocks in expected linear time. Sorting is the alternative."
6. "I will test a lone drone, a pair, the 2 by 2 square, a gap of one column, and a run of four with both ends blocked."
