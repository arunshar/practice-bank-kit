# u040 solution: Sort a numbered grid into snake order with adjacent swaps

**Clarifying questions:**

- Must the list be the shortest one? The source says no, and this decides the whole approach.
- Is a move a pair of values or a pair of cells? It is a pair of values, and they must be adjacent at that moment.
- Does every number from 1 to $n^2$ appear exactly once? Yes.
- How large is $n$? It goes up to 200, so there are up to 40,000 cells, and the number of swaps matters.
- May I change the input? I copy it here.

**Brute force:** Read the grid along the snake as one list and sort that list with swaps of neighbors. Consecutive cells on the snake share an edge, so every swap is legal. This is the method that the candidate reported, and it is correct. The number of swaps equals the number of pairs that are out of order, which can reach $n^2(n^2-1)/2$. The time is therefore $O(n^4)$. On one random grid with $n = 200$, I counted 400,419,837 such pairs. That is too many swaps to list in Python, so name this method first and then improve it.

**Optimal approach:** Use the vertical edges as shortcuts, and place one value at a time.

1. Build the target layout, and keep a table with the current cell of each value.
2. Visit the target cells row by row, from left to right. Every cell before the current cell $(r, c)$ is finished.
3. Find the value that belongs in $(r, c)$. Slide it sideways in its current row until it reaches column $c$.
4. Slide it up column $c$ until it reaches row $r$.
5. Record each swap, and update the table for both values.

The key insight is the order of the two slides. If the value is in a lower row, that whole row is unfinished, so a sideways slide is safe. Column $c$ is also unfinished from row $r$ down, so the upward slide is safe. If the value is already in row $r$, it can only be to the right of $c$, so it crosses unfinished cells only.

**Why it is optimal:** The time is optimal up to a constant factor in the worst case.

- **Upper bound:** The value for $(r, c)$ makes at most $n-1$ sideways steps and $n-1-r$ upward steps. The sum over all cells is at most $\frac{3}{2}n^2(n-1)$ swaps.
- **Lower bound:** Let $D$ be the sum of the grid distances between each value and its final cell. One swap moves two values by one step each, so it lowers $D$ by at most 2. Every valid list therefore has at least $D/2$ swaps. Take the target layout and reverse the order of its rows. Then $D = n\lfloor n^2/2 \rfloor$, so any method must output about $n^3/4$ swaps.

Both bounds grow as $n^3$. This does not say that the list is the shortest one for a given grid. On Example 1 the base method gives 8 swaps, and the minimum is 6.

**Errors in the source:**

- **The printed answer:** The 4-swap sample is illegal, because 4 and 5 are two cells apart when it swaps them. `test_page_sample_is_illegal` shows this.
- **The printed method:** The solution page moves the value up first and then sideways. When the value starts to the left of column $c$, the last upward swap lands on a finished cell and pushes its value out. Take the grid `1 4 / 2 3`. The value 2 moves up and pushes 1 down, and then it moves right. The top row becomes `4 2`, and 1 is never repaired. I rebuilt this method and ran it. It fails on the source's own Example 1, and it failed on 863 of 1,000 random 3 by 3 grids.

**Variants:**

1. **Swaps along the snake only:** Insertion sort on the snake list gives the shortest list. A swap of two neighbors changes the order of only that one pair, so it removes at most one out-of-order pair. Insertion sort removes exactly one with each swap. The count is therefore the number of out-of-order pairs, which is 12 for Example 1.
2. **Any target layout:** The base argument never uses the snake shape. It uses only the order in which cells are finished. `swaps_to_target` holds the real code, and the base function calls it with the snake layout. For $m$ rows and $k$ columns, the time is $O(mk(m+k))$.
3. **A length guarantee:** This is the known 4-approximation for the token swapping problem.
   - **Walk:** Start at a cell with a wrong value. Step to a neighbor that is closer to the home of that value. Then do the same for the value in the new cell, and keep going.
   - **Loop:** If the walk returns to a cell on the path, it closes a loop of $k$ cells. Then $k-1$ swaps move all $k$ values one step closer to home.
   - **Dead end:** If the walk reaches a value that is already home, swap it with the value before it. One value moves closer, and the home value moves one step away.
   - **Proof of the bound:** A dead-end swap leaves $D$ unchanged, and a loop lowers $D$ by $k$ with $k-1$ swaps. The loop swaps therefore number at most $D$. A value that was pushed out of its home $h$ sits next to $h$, and its next step leads back to $h$. The value now in $h$ is not at home, because only one value belongs there. So the pushed value can return only inside a loop. Each dead-end swap thus matches its own forward step inside a loop, and there are exactly $D$ such steps. The total is at most $2D$, and the minimum is at least $D/2$, which gives the factor 4.
   - **Cost:** The path is kept after each swap, so the time is $O(n^2)$ plus the number of swaps, which is $O(n^3)$.
4. **The exact minimum on a tiny grid:** Search over whole grids from both the start and the target, and always grow the smaller side. A 3 by 3 grid has $9! = 362{,}880$ layouts. A 4 by 4 grid has about $2 \times 10^{13}$, so the code stops at 3.
5. **A checker:** Keep a table from value to cell, and check the distance before each swap. Each swap takes $O(1)$ time.

**Follow-ups:**

1. **Reducing the total number of swaps:** I would first give the lower bound $D/2$, so that we can judge any list. A good swap helps both values, and the base method looks at only one of them. The loop method in variant 3 looks for steps that help every value on a loop. When two neighbors are both closer, I pick the one whose own value gains more from the move. The bound holds for either choice. These are my measurements:

   | Grids | $D/2$ | Base method | Loop method | Minimum |
   |---|---|---|---|---|
   | 100 random, $n = 3$ (average) | 7.93 | 11.67 | 9.73 | 8.91 |
   | 1 random, $n = 50$ | 41,961 | 73,164 | 66,308 | not computed |
   | 1 random, $n = 200$ | 2,670,887 | 4,674,099 | 4,179,949 | not computed |

   The loop method gave about 9% to 17% fewer swaps than the base method in these runs. Without the choice rule, it gave about 3% to 10% more swaps than the base method on grids of the same three sizes. Only the factor of 4 is proven.
2. **Never undoing progress:** After each placement, the unfinished cells are the rest of row $r$ and all lower rows. Every value that is still missing sits in one of those cells. The sideways-then-up route stays inside them, so a finished cell is never touched.
3. **Number of swaps and memory:** The bound $\frac{3}{2}n^2(n-1)$ gives 11,940,000 swaps for $n = 200$. I would turn the function into a generator that yields each swap. The working memory then stays at $O(n^2)$. The text format needs the count first, so I would run the method twice, once to count and once to print.
4. **A heap ordered by distance:** A heap is not needed when any list is accepted. Distances change after each swap, so the heap needs constant updates. A value that is placed early can also block the way for others, so the simple safety argument is lost.
5. **The true minimum:** A search over layouts works for $n \le 3$. A* with the lower bound $\lceil D/2 \rceil$ can go somewhat further, because that bound never overestimates. Token swapping is NP-hard on general graphs. I do not know a polynomial exact method for grids, so I would offer the bounded method for large inputs.
6. **Separate swaps at the same time:** The goal becomes the number of rounds. A known result routes any rearrangement in three phases: inside columns, then inside rows, then inside columns again. The first phase moves values within columns until the $n$ values in each row all have different target columns. Such an arrangement exists by a matching argument (Hall's theorem). Odd-even transposition sort finishes a line of $n$ cells in $n$ rounds, so $3n$ rounds are enough. I have not coded this version.
7. **Testing it:** I never compare against one fixed list. I replay the swaps with a separate checker that requires adjacency, and I compare the final grid with the target. I test every 2 by 2 grid, random larger grids, a finished grid and $n = 1$. I compare the exact search with a brute force that starts at the target.

**Pitfalls:**

- Moving up before moving sideways breaks finished cells. A grid such as `1 4 / 2 3` exposes this bug.
- A flattened list in normal row order hides a trap, because the end of one row and the start of the next row are not adjacent.
- Both values need a new entry in the position table after each swap.
- Odd rows run from right to left, so the target in row $r$ and column $c$ is $rn + n - c$ for odd $r$ and $rn + c + 1$ for even $r$.
- Searching the grid for each value costs $O(n^4)$ in total. The position table removes that cost.

**How to say it in the interview:**

1. "I will confirm that any legal list is fine, that moves are pairs of values, and that $n$ can reach 200."
2. "A simple method reads the grid along the snake and sorts it with neighbor swaps. It is correct, but it can need about $n^4/2$ swaps."
3. "I can use vertical moves too. I fill the target row by row, and I slide each value sideways and then up."
4. "Sideways comes first because the lower rows are unfinished. Moving up first could push out a finished value."
5. "Each value travels at most about $2n$ steps, so the total is $O(n^3)$. Some grids need about $n^3/4$ swaps, so the growth rate cannot improve."
6. "I will test by replaying the swaps. To shorten the list, I would look for loops of values that all move closer together."
