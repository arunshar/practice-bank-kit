# h021: Board score from connected areas and crowns (solution)

The source card tags this question with breadth-first search, depth-first search and union-find. It shows no code and no full board, so the rest of this page is my own work.

**Clarifying questions:**

- Do cells connect only through shared sides, or also through corners? I assume only sides.
- Is a tile always exactly two characters? The card says yes, so a crown count is one digit.
- Which area types exist? I accept any character, so I need no fixed list.
- Can one region fill the board, and how large is the board? This decides whether recursion is safe.
- What should I return for an empty board, and what should I do with a bad tile? I assume 0 and an error.

**Brute force:** A region with $n$ cells and $k$ crowns scores $n \cdot k$. That equals adding $k$ once for each of its $n$ cells. So for every cell, run a fresh search, find the crowns in its region, and add that number to the answer. This is correct, but each search can visit the whole board. The time is $O((RC)^2)$ for $R$ rows and $C$ columns.

**Optimal approach:** All cells of a region lead to the same region, so one search per region is enough. Scan the board row by row. When the scan meets a cell that is not yet visited, search outward from it through neighbors of the same type. Mark each cell when you add it to the work list, and keep two running values, which are the number of cells and the number of crowns. When the work list is used up, add cells times crowns to the total.

The multiplication must wait until the region is complete, because both factors belong to the whole region. The marks stop the search from walking in circles, and they stop the scan from starting the same region again. A cell is compared by its type only. Its crown count does not affect the connection.

The code loops over a list while the list grows, so the list works as a queue. A stack gives the same score, because only the set of reached cells matters.

**Why it is optimal:** Take a board of $m = RC$ tiles that are all `G1`, with score $m \cdot m$. Suppose a correct algorithm does not read one of the cells. If that tile were `G2`, the algorithm would see the same values and return the same answer, but the right score would be $m(m+1)$. So a correct algorithm must read all $RC$ cells of that board, and $O(RC)$ time matches this bound.

**Complexity:** Each cell enters the work list once and checks four neighbors, so the time is $O(RC)$. The parsed board, the marks and the work list take $O(RC)$ extra space.

**Variants:**

1. **Report every region:** `region_report` keeps the type, the cells and the crowns of each region. The scan meets regions in the order of their first cell, so no sorting is needed.
2. **Corners also connect:** `board_score_eight_way` uses eight steps where the base uses four. The time and space stay $O(RC)$.
3. **Rows arrive one at a time:** `board_score_from_rows` uses union-find, which is a structure that joins groups and finds the group of an item. Each root stores the cells and crowns of its group. A new tile starts as a region that scores its own crowns. When two regions with $(n_1, k_1)$ and $(n_2, k_2)$ join, the total grows by the cross terms:

   $$(n_1 + n_2)(k_1 + k_2) - n_1 k_1 - n_2 k_2 = n_1 k_2 + n_2 k_1$$

   The running total is therefore correct after every tile. A new tile can touch only the tile above and the tile to its left. After each row, the code keeps the groups that reach that row and drops the rest. The space is $O(C)$, and the time is $O(RC\,\alpha(C))$, where $\alpha$ is the very slowly growing inverse Ackermann function.
4. **Tiles are placed one at a time:** `scores_after_placements` uses the same join rule with up to four neighbors. After $p$ placements the cost is $O(\alpha(p))$ amortized per placement. Scoring the board again after each placement would cost $O(p)$ each time.

**Follow-ups:**

1. **What happens to a recursive version on a large region?** Its depth can reach the number of cells in the region. Python stops at a depth of about 1000 by default, so a region that fills a 32 by 32 board can already fail if the search follows one long path. Raising the limit can crash the process on some builds, because the native stack may run out. I use an explicit work list, which lives on the heap.
2. **How large can the score get?** The largest score for $m$ cells is $9m^2$. It happens when one region covers the board and every tile has 9 crowns. Splitting the cells into more regions cannot raise it, because the sum of $9 n_i^2$ is at most $9 (\sum n_i)^2$. A signed 32-bit integer overflows from $m = 15{,}447$ cells, so a 125 by 125 board can already overflow. In Java or C++ I would use a 64-bit integer. Python integers grow as needed.
3. **How do you update the score when a tile changes?** If only the crowns change by $d$, the score changes by $d$ times the number of cells in the region. With union-find that costs one lookup and one update at the root. If the type changes, the old region may split, and union-find cannot split a group. I subtract the scores of the old region and of the neighbor regions of the new type. Then I search again from the changed cell and from each neighbor of the old type. I count each region that I find once and add its score. Neighbors of any other type keep their scores, so I do not touch them. The cost follows the size of the regions involved and not the size of the board. If all changes are known in advance, offline methods for dynamic connectivity can do better in the worst case.
4. **How do you split a board that is too large for one machine?** I cut the board into blocks and label each block on its own. A region that does not touch the block border is finished, so the block adds its score to a local total. For every other region, the block sends the type, the cells, the crowns and the labels along the border. A merge step joins labels of the same type that meet across a border, adds their cells and crowns, and multiplies at the end. Sending partial scores for these regions would be wrong unless the merge also adds the cross terms.
5. **What changes with 10 or more crowns?** Only the parser changes. A tile such as `G12` can mean one type character followed by a number. I would check that at least one character follows the type and that every one is an ASCII digit. A cleaner input is a pair of type and count, because types could then have longer names too.
6. **How would you test it?** I test an empty board, one tile, one region that fills the board, a corner touch, equal types on opposite edges, a region without crowns and a bad tile. I add a long winding region to catch recursion problems. Then I compare with a slow method on small random boards. Transposing a board must not change its score, which gives one more check.

**Pitfalls:**

- Adding cells times crowns for each partial region, and forgetting the cross terms, gives a score that is too low.
- Grouping by type over the whole board joins regions that do not touch. Each region must be scored on its own.
- Comparing whole tiles such as `G2` and `G1` splits a region, because only the first character decides the connection.
- Skipping tiles with 0 crowns is wrong, because they add to the cell count and can link two parts of a region.
- A row index of -1 does not fail in Python. It reads the last row, so a missing lower-bound check joins opposite edges.
- `str.isdigit` accepts characters such as a superscript two, and `int` then fails on that character. The code compares with the ten ASCII digits.
- Marking a cell when it leaves the work list can count it twice.

**How to say it in the interview:**

1. "I will confirm that only shared sides connect cells, that a tile is one type and one digit, and that an empty board scores 0."
2. "The simple method searches from every cell and adds the crowns of its region. That repeats the same work for each cell and is quadratic in the number of cells."
3. "One search per region is enough. I mark cells as I add them, count cells and crowns, and multiply once when the region is complete."
4. "I use an explicit list and not recursion, because one region can fill the board and Python limits the depth."
5. "Each cell is added once and checks four neighbors, so time and space are $O(RC)$. A board of equal tiles shows that every cell must be read."
6. "I will trace a 3 by 3 board with a corner touch, and then write tests for the empty board and a region without crowns." If time is left, offer the version for tiles that arrive one at a time, and derive the cross terms $n_1 k_2 + n_2 k_1$.
