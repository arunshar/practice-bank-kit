# s085 solution: Fewest moves in a grid when one move covers up to k cells

**Clarifying questions:**

- Is a move one straight segment, or may it turn on the way? I assume that it is straight.
- May I stop early, at any length from 1 to $k$? I assume yes.
- Can a move jump over an obstacle? The statement says no.
- Are the coordinates 1-indexed, with the row first? I assume yes.
- What do I return when the start is the target, or when the target is cut off? I return 0 and $-1$.
- Do you want the count or the route? I return the count first and add the route if asked.

**Brute force:** Treat each cell as a graph node and add an edge to every cell that one move can reach. Each cell has at most $4k$ edges, so a plain breadth-first search (BFS) that scans all of them takes $O(nmk)$ time. With $n = m = k = 1000$ the grid edge stops each scan, but an open grid still needs about $2 \times 10^9$ cell checks. That is too slow in Python.

**Optimal approach:**

Every move costs 1, so BFS from the start gives the fewest moves. The remaining problem is the repeated scanning along rows and columns.

Suppose the search takes cell $x$ from the queue, and $x$ has $d$ moves. It walks in one direction and looks at the label of each cell $z$:

1. **Obstacle or edge:** Stop, because the move cannot continue.
2. **Label at most $d$:** Stop. Every cell past $z$ that $x$ can reach is closer to $z$, so $z$ can reach it too, and $z$ has no more moves than $x$.
3. **Label equal to $d + 1$:** Continue, but do not add $z$ to the queue again.
4. **No label yet:** Set the label to $d + 1$, add $z$ to the queue, and continue.

The key insight is the difference between rules 2 and 3. A cell with label $d + 1$ does not cover the cells past it, because going through it costs one more move. Example 5 shows this. From (1,1) the walk meets (1,2), which already has label 2, and it must continue to give (1,3) its label of 2.

The code stores the grid in one flat list with a border around it. Obstacles and border cells hold negative labels, so a single comparison handles rules 1 and 2.

**Why it is optimal:**

- **BFS is correct:** All moves cost 1, so BFS on the full move graph labels cells in order of their fewest moves.
- **Stopping early loses nothing:** Take a cell $y$ past $z$ in the same direction, within $k$ cells of $x$ and with no obstacle between. Then $z$ reaches $y$ in one move, so $y$ needs at most $d + 1$ moves. The walk from $z$ may itself stop on the way to $y$, at a cell $w$ that has no more moves than $z$. Then $w$ also reaches $y$ in one move, so the same argument applies to $w$. Each such cell is nearer to $y$, so the chain ends at a cell with at most $d$ moves whose walk reaches $y$. That cell is processed before any cell with label $d + 1$, so $y$ has its label in time.
- **The total work is linear:** Fix a direction and a cell $z$, and count the walks that pass $z$ under rule 3 or 4. All of them start from cells with label exactly $d(z) - 1$. If two such cells $x_1$ and $x_2$ lie in order before $z$, the walk from $x_1$ meets $x_2$ first and stops there by rule 2. So at most one walk passes $z$ in each direction. Each walk also makes at most one check that stops it. With $N = nm$ cells there are at most $4N$ passes and $4N$ stops, so the code makes at most $8N$ checks.
- **Lower bound:** Take a grid whose free cells form one winding corridor of $\Theta(nm)$ cells between the start and the target. Blocking any cell strictly between the two ends changes the answer to $-1$. A correct algorithm must read all of those cells on this input, so the worst case needs $\Omega(nm)$ time.

**Complexity:** The time is $O(nm)$ and the space is $O(nm)$. The time does not depend on $k$. The written solution in the source uses the same stopping rules and states $O(nmk)$. That bound is true, but it is not tight. I counted checks on about 6,000 random grids with sides up to 25, and the largest count was 5.92 per cell. An open 1000 by 1000 grid took about one second in Python for $k = 1$, $k = 30$ and $k = 1000$. No function is recursive.

**Variants:**

1. **Return the route:** Store the cell that gave each label, and walk back from the target. The time and space bounds stay the same.
2. **Turns inside a move:** Let $D$ be the ordinary shortest distance in single steps. One move covers at most $k$ steps, so at least $\lceil D / k \rceil$ moves are needed. Cutting a shortest path into pieces of $k$ steps reaches that number. One BFS with $k = 1$ gives $D$, so the time is $O(nm)$.
3. **Jumping allowed:** The walk skips an obstacle and continues, and it still stops at the edge or at a label of at most $d$. Rule 2 stays valid, because $z$ can jump over the same obstacles. Free cells are passed at most once per direction, as before. An obstacle can be passed by more than one walk. Any two starting cells of such walks lie within $k$ of each other, so their labels differ by at most 1. Two cells with the same label block each other as before. So an obstacle is passed at most twice per direction, and the time is still $O(nm)$.

**Follow-ups:**

1. **A tighter bound:** I give the counting argument above. In each direction, the nearest cell of the previous level blocks all the others, so each cell is passed at most four times in total.
2. **Extreme values of k:** With $k = 1$ this is ordinary BFS on a grid. With $k \ge \max(n, m) - 1$ the limit has no effect, and a piece moves like a rook in chess. The edge stops each walk, so a huge $k$ costs nothing extra.
3. **Many targets, one start:** Run the search once without the early exit and keep the labels. Each query is then one lookup. If there is one target and many starts, search from the target, because every move can be reversed.
4. **Cost $a + bL$ per move:** Moves no longer cost the same, so I use Dijkstra. There are up to $4k$ edges per cell, so a direct version takes $O(nmk \log(nm))$ time. The stopping rule changes too. A walk from $x$ may stop at $z$ only if starting again from $z$ costs no more than continuing, which means $\text{cost}(z) \le \text{cost}(x) + b \cdot |xz|$.
5. **Sliding until stopped:** The nodes are now only the cells where a slide ends. Two sweeps per row and two per column compute the stop for each cell and direction in $O(nm)$ time. BFS then has at most four edges per cell, so the total is $O(nm)$. The early stop rule is not used, because the piece cannot stop at the cells it passes.
6. **Diagonal moves:** Add four more directions. The proof looks at one direction at a time, so the bound becomes at most $16N$ checks. I would ask whether a diagonal move may pass between two obstacles that touch at a corner.

**Pitfalls:**

- Stopping at a cell with label $d + 1$ gives wrong answers. Example 5 returns 3 with that bug.
- Continuing past cells with a label of at most $d$ gives right answers, but it brings back the $O(nmk)$ cost.
- Using `continue` at an obstacle lets the piece jump over it.
- Looping over `range(k)` from length 0 loses the longest move. The lengths are 1 to $k$, including $k$.
- Forgetting the shift from 1-indexed cells is easy to miss in Python, because index $-1$ reads the last row and raises no error.
- Marking a cell when it leaves the queue puts the same cell in the queue many times.
- Greedy long moves toward the target fail, because an obstacle can require a short move first.

**How to say it in the interview:**

1. "I want to confirm the move. It is one straight segment of 1 to $k$ cells, it cannot jump over an obstacle, and it may stop early."
2. "Every move costs the same, so BFS over cells gives the fewest moves. The direct version is $O(nmk)$."
3. "I can stop a walk when I meet a cell that has no more moves than my current cell, because that cell covers everything past it."
4. "I must not stop at a cell of the next level, because going through it would cost one more move."
5. "With this rule each cell is passed at most once per direction, so the total time is $O(nm)$, whatever $k$ is."
6. "I will trace the 3 by 3 example, and then test a blocked target, a start that equals the target, and a distance of exactly $k$ and $k + 1$."

**Notes on the source:** The source example gives 2, and the code agrees. The hints and test cases were not available, so nothing from them is used here. The tests compare every function with a separate brute force on random small grids.
