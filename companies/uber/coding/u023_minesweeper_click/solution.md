# u023 solution: Minesweeper click update

This solution covers the reported Minesweeper problem, LC 302 as the number that the report names, and the variants written for this bank. The source example is consistent with the rules, and the code reproduces it.

**Clarifying questions:**

- Do corners count as neighbors? I assume yes, so a cell has up to 8 neighbors.
- Should I change the board in place or return a new one? I return a new one and say how to switch.
- Can the click land on a revealed cell? The source says that the input holds only `M` and `E`, so no. I return an unchanged copy.
- Will the main task reuse the simple first step? I ask this before I write any code.
- How large can the board be? The source limit is 50 by 50, and this affects the choice between recursion and a stack.
- Does a mine that was already hit still count as a mine? I assume yes.

Let the board have $m$ rows and $n$ columns, and let $k$ be the number of cells that the click opens.

**Brute force:** Open the clicked cell. Then scan the whole board and open each hidden empty cell that touches a `B` opened by this click. Repeat the scan until a full pass opens nothing. Each pass except the last opens at least one cell, so there are at most $mn$ passes over $mn$ cells. The time is $O((mn)^2)$ when the membership check looks at 8 neighbors. The copied board and the record of new blanks take $O(mn)$ space.

**Optimal approach:** Treat the board as a graph in which each cell is linked to its neighbors, and search outward from the click.

1. If the cell is `M`, write `X` and stop.
2. Otherwise, write `B` in the cell and push it on a stack.
3. Pop a cell and count the mines around it. If the count is positive, overwrite the cell with the digit and do not go further from there.
4. If the count is zero, look at each neighbor that is still `E`. Write `B` in it at once and push it.

The key insight is that only a cell with count zero passes the spread on. Numbers form the border of the opened area. This also means that the spread never reaches a mine, because a cell next to a mine has a positive count and stops.

The second useful detail is the early write in step 4. A cell stops being `E` when it is pushed, so it cannot be pushed twice. The board does the work of a visited set. The temporary `B` does not disturb any count, because the count looks only at mines.

**Why it is optimal:** Consider boards with no mines. One click must turn all $mn$ cells into `B`, so any correct algorithm writes $mn$ cells on these boards. The worst case is therefore $\Omega(mn)$, and the search matches it. The same argument holds for the in-place version, where opening $k$ cells needs at least $k$ writes and the search does $O(k)$ work.

**Complexity:** Each opened cell is pushed once, and it costs at most 8 reads for the count and 8 for the neighbors. The search takes $O(k)$ time with $k \le mn$, and the stack holds at most $k$ cells. This code also checks and copies the board, so the total is $O(mn)$ time and $O(mn)$ space for every click. An in-place version without the check takes $O(k)$ time for an opening click and $O(1)$ time for a hit mine.

**Variants:**

1. **LC 302:** `min_area` uses the shape of the region. Call a column black if it holds a black cell. The region is connected and each step changes the column by at most one, so the black columns form one unbroken run. The known column lies inside this run. A binary search on each side finds the left and right edges, and the same method on rows finds the top and bottom.
   - **Cost:** A column test reads up to $m$ cells, and a row test reads up to $n$ cells. The time is $O(m \log n + n \log m)$ with $O(1)$ extra space. The code also checks the length of each row, which adds $O(m)$.
   - **Simple first answer:** A breadth-first search from the known cell can track the smallest and largest row and column. It takes $O(mn)$ time in the worst case. The reporter mentions a breadth-first search after a simpler step, so this version may be what the interviewer expected first.
2. **A possible warm-up:** `count_adjacent_mines` looks at no more than 8 neighbors, so the count takes $O(1)$ time. The public function also checks and copies the board, which costs $O(mn)$. The main task calls the private helper directly and does not pay this cost for each cell.
3. **Opening in steps:** `reveal_steps` is the breadth-first version. It handles all cells of one distance before the next distance, and it marks a cell when the cell joins the next step. The search takes $O(k)$ time. Sorting the steps adds at most $O(k \log k)$, and the board copy adds $O(mn)$.
4. **A whole game:** `play_clicks` copies the board once and applies each click in place. It keeps the number of hidden empty cells and subtracts what each click opens, so it does not rescan the board to detect a win. Each cell opens at most once in a game. For $q$ clicks, the total is $O(mn + q)$ time and $O(mn + q)$ space, because the code checks and stores the click list first.
5. **Flags:** `reveal_click_with_flags` adds one condition, which is that a flagged cell never joins the stack. The flags are kept in a set, and the mine count does not look at them. A blank cell can then have a flagged neighbor that stays hidden. If the player removes the flag later, a direct click opens that cell. For $f$ flags, the cost is $O(mn + f)$ time and space.
6. **Fewest clicks:** Call a hidden empty cell with count zero a zero cell. Group zero cells that touch each other into regions. The answer is the number of regions plus the number of number cells that touch no zero cell.
   - **Lower bound:** A zero cell opens only when the click is on a zero cell of its own region, because numbers do not pass the spread on. So each region needs its own click. A number cell with no zero neighbor opens only by a direct click. No click can serve two of these needs.
   - **It is enough:** One click in each region opens the region and all numbers around it. One click on each remaining number finishes the board.
   - **Cost:** `min_clicks_to_win` clicks the zero cells first and then every cell that is still hidden. Each cell opens once, so the time and space are $O(mn)$.

**Follow-ups:**

1. **The first step:** The source does not describe it. Counting the mines around one cell is a natural first step, and the reveal needs that count for each cell it opens. I would write it as a small helper, test it, and then reuse it.
2. **Search order:** `reveal_click` uses a stack and `reveal_steps` goes breadth first. Both orders give the same board. The set of opened cells is fixed by which cells can be reached through zero cells, and each digit depends only on the mines. I use a stack because a Python list is enough. Breadth-first order is a good choice if the interface shows the opening as a wave, because it visits cells by distance from the click. The random tests check that both functions open the same cells.
3. **Recursion:** A depth-first recursion can go as deep as the number of opened cells. A 50 by 50 board has 2500 cells, and Python's default recursion limit is 1000. I ran a simple recursive version on an empty 50 by 50 board, and it raised `RecursionError`. The explicit stack avoids this problem.
4. **Many clicks on one board:** I keep the board in memory and change it in place, so a click costs only the cells that it opens. The mines do not move, so I can also compute all counts once in $O(mn)$ time. The function should then return the list of changed cells, because sending the full board again would cost more than the click.
5. **Large board with few mines:** I store the mine positions in a set and the revealed cells in another structure. A count is 8 set lookups. The difficulty is the opened area, which can cover almost the whole board. I can divide the board into tiles and store a fully blank tile as one flag. For an unbounded board, the spread may never end, so I would open only the visible window and continue when the player scrolls.
6. **Safe first click:** I place the mines after the first click. I choose the mine cells at random from all cells except the clicked one. To start with a blank area, I also exclude its neighbors, if enough other cells remain for the mines. This keeps every allowed layout equally likely.
7. **Online game:** The server keeps the real board and sends only the cells that changed. This problem uses different symbols for `M` and `E`, so sending the raw board would show the player where the mines are. The view for the player must map both to one hidden symbol. The server also handles the clicks of one game one at a time, so that two clicks do not update the board at once.
8. **Testing:** I test each rule alone, all counts from 1 to 8, corners and edges, one-cell boards and boards with one row or one column. I test a click on a revealed cell and invalid indices. Then I compare random boards with the repeated scan from the brute force. For the fewest clicks, I compare with a search over all board states on small boards.

**Pitfalls:**

- A spread that goes on from a number cell opens too much of the board.
- A spread in only 4 directions misses cells that touch by a corner.
- Marking a cell when it is popped lets the same cell enter the stack several times. The result can still be right, but the work and the memory grow.
- A count that looks only at `M` is wrong next to a mine that was already hit.
- A negative index reads from the other end of a Python list without an error, so the bounds check needs both sides.
- The click is `(row, column)`. Swapping the two values goes unnoticed on a square board with a symmetric layout.
- In LC 302, a flood fill of the whole region gives the right area but misses the faster method, which reads far fewer cells on a large square image.
- The digit must be stored as a string, such as `"1"`. The number `1` does not match the board format.

**How to say it in the interview:** The reporter was told to improve the discussion of algorithms, although the code was finished. Say the reasoning and the cost aloud before you write code.

1. "I will first confirm that corners count as neighbors and that the click is on a hidden cell."
2. "A click has three cases, which are a mine, a cell with mines around it, and a cell with none. Only the third case spreads."
3. "So this is a graph search from the click, and it stops at every cell that shows a number."
4. "I mark a cell when I push it, so each cell enters the stack once. I use an explicit stack because recursion could be 2500 levels deep on a 50 by 50 board."
5. "Each opened cell does a constant amount of work, so the time and space are $O(mn)$. A board with no mines forces that many writes, so no method has a better worst case."
6. "I will trace the row `EEM` with a click on the first cell. It becomes `B`, its neighbor becomes `1`, and the mine stays hidden. Then I will test a click on a mine, a mine that touches only by a corner, and a blank opening at an edge."
