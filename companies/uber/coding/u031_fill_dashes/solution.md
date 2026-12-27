# u031 solution: Fill dashes with an adjacent letter

The source page suggests a breadth-first search (BFS) that starts from all letters at once. That method solves the nearest-letter version. The task as stated asks only for a letter at distance 1, and a single scan solves that. The code covers both readings, so ask which one the interviewer means.

**Clarifying questions:**

1. Does every dash have a letter beside it? If not, should it stay a dash, or take the nearest letter from farther away?
2. Can a dash that I just filled supply a letter to the next dash?
3. Do corners count as neighbors?
4. Which letter should I use when there are several, and how do uppercase and lowercase compare?
5. Should I return a new grid or change this one?

**Brute force:** For every dash, look at every letter in the grid and keep one at distance 1, or at the smallest distance for the nearest version. With $m$ rows and $n$ columns this takes $O((mn)^2)$ time. The tests use this method as the reference.

**Optimal approach:** For the stated task, visit each cell once. If it is a dash, look at its four side neighbors in the original grid and write a letter into a separate result. The key insight is that a letter at distance 1 can only be in one of four cells, so no search is needed. Reading from the original matters. If the scan wrote into the grid that it reads, `a--` would become `aaa`, although the last dash does not touch a letter.

**Why it is optimal:** The function returns a new grid with $mn$ cells and must write each one, so any solution needs $\Omega(mn)$ time. The scan does at most four neighbor reads per cell, so it takes $O(mn)$.

**Complexity:** The scan takes $O(mn)$ time. The result takes $O(mn)$ space. The code also makes a checked copy of the input, which is $O(mn)$ more. Without that copy, the scan needs $O(1)$ space beyond the result.

**Variants:**

1. **Nearest letter at any distance:** Put all letter cells in one queue, and run BFS. The first letter to reach a dash fills it. The queue handles all cells at distance $d$ before any cell at distance $d+1$, so the first arrival has the smallest distance. The grid has no walls, so the number of steps equals the Manhattan distance. Each cell enters the queue at most once, so the time and space are $O(mn)$. A filled cell may pass its letter on here, because it carries the letter of an original source.
2. **Nearest letter with the tie rule:** Store the distance of each cell too. When a cell at distance $d$ sees a neighbor that already has distance $d+1$, keep the smaller of the two letters. Follow-up 3 explains why this is correct. The time and space are $O(mn)$.
3. **Rows arrive one at a time:** A row depends only on itself and the rows directly above and below. Keep three original rows, and yield row $i$ as soon as row $i+1$ arrives. The last row is yielded when the input ends. The time is $O(mn)$ and the memory is $O(n)$. Row $i$ cannot be yielded earlier in general, because a letter in row $i+1$ can change it.

**Follow-ups:**

1. **Alphabetically smallest adjacent letter:** Take the minimum over the adjacent letters and do not stop at the first one. There are at most four, so the bounds stay the same. `fill_adjacent_smallest` does this.
2. **In place:** Yes. Before changing a row, save its original values. Row $r$ then needs the saved original of row $r-1$, its own saved original, and row $r+1$, which is still untouched. This takes $O(n)$ extra memory. For a wide grid, scan by columns and use $O(m)$, so the cost is $O(\min(m,n))$.
3. **Is first arrival enough for the tie rule?** It is not enough when the letters start in grid order. In `b-a`, the `b` enters the queue first and would win. There are two fixes.
   - **Keep the minimum in the layer:** This is what the code does. Take a dash at distance $d+1$. Each of its nearest letters has a shortest path that enters the dash from a neighbor at distance $d$, and the same letter is one of the nearest for that neighbor. The converse also holds. So the right answer for the dash is the minimum of the answers of its neighbors at distance $d$. All those neighbors leave the queue before the dash does, so its letter is final when it is passed on.
   - **Start in alphabetical order:** Sort the letter cells before they enter the queue. Each layer then stays sorted by letter. This follows by induction, because cells join the next layer in the order in which the current layer leaves the queue. The first arrival is therefore the smallest letter. The sort costs $O(L \log L)$ for $L$ letters, and grouping by letter avoids most of that when the alphabet is small.
4. **Walls:** For the adjacent version nothing changes except that a wall is skipped. For the nearest version, BFS does not enter a wall. The distance is then the number of steps around the walls, which can be larger than the Manhattan distance. A dash that no letter can reach stays a dash.
5. **A grid that does not fit in memory:** The adjacent version uses the three-row window from variant 3. It also splits easily, because each machine needs only one extra border row from each neighbor. The nearest version can depend on letters that are far away. With no walls, two passes over the rows are enough. Keep a pair (distance, letter) for each cell and compare pairs by distance and then by letter.
   - The first pass goes from the top left and takes the best pair from the cell above and the cell to the left, with 1 added to the distance.
   - The second pass goes from the bottom right and does the same with the cell below and the cell to the right.
   - A letter up and to the right of a dash travels down its column in the first pass and left along the row in the second. A letter down and to the left travels right in the first pass and up in the second. The other two quadrants need one pass each.
   - Every pair describes a real path, so no pair is too good. Each pass holds two rows in memory, and the pairs go to disk between the passes.

**Pitfalls:**

- Writing into the grid that you read lets a filled dash act as a letter.
- An unchecked index of $-1$ reads the last row or column in Python, so the grid wraps around without an error.
- A single multi-source BFS without a depth limit fills far dashes too. That is wrong if the interviewer wants only distance 1.
- First arrival breaks ties by queue order and not by letter.
- Comparing letters before distance lets a far `a` beat a near `z`.
- A separate BFS from each dash can take $O((mn)^2)$ time when letters are rare.
- `min` of an empty group raises an error, so a dash with no adjacent letter needs a default.

**How to say it in the interview:**

1. "I will first ask whether every dash has a letter beside it, because that decides between a simple scan and a search."
2. "For distance 1, I check four neighbors per dash and write to a new grid, so filled cells never count as letters. That is $O(mn)$."
3. "For the tie rule, I take the smallest of the adjacent letters. There are at most four, so the cost does not change."
4. "If a dash may be far from every letter, I start one BFS from all letters together. The first arrival is a nearest letter."
5. "With the tie rule in that version, I also keep the smallest letter among arrivals in the same layer."
6. "I test `a--` for the filled-cell trap, `b-a` for the tie, a grid of only dashes, and a single cell."
