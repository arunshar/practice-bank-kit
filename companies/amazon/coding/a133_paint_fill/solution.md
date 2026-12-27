# a133: Paint fill in a drawing program (solution)

The source gave only the title, so this page solves the standard form of the problem. The variants and follow-ups are my own practice additions.

**Clarifying questions:**

- Do corner touches connect two cells, or only shared sides? I assume shared sides.
- Should I change the picture in place or return a copy? I assume in place, and I return the same grid.
- What should happen when the new color equals the clicked color? I assume that nothing changes.
- Can the click be outside the picture, and can the picture be empty or ragged? I raise `ValueError` in each case.
- How large is the picture? The answer decides whether recursion is safe.

**Brute force:** Keep a table of cells that belong to the area, and start it with the clicked cell. Sweep the whole picture again and again. In each sweep, add every cell that has the old color and a neighbor in the table. Stop when a sweep adds nothing. The table starts with one cell, and every sweep except the last adds at least one more. So there are at most $k$ sweeps for an area of $k$ cells. The time is $O(k \cdot m \cdot n)$, and the table takes $O(m \cdot n)$ memory.

**Optimal approach:** Treat each cell as a graph node with an edge to each side neighbor of the same color. The task is then to visit one connected component, which a depth-first search with an explicit stack does.

1. Save the old color of the clicked cell. Return at once when it equals the new color.
2. Paint the clicked cell and push it on the stack.
3. Pop a cell and look at its four neighbors. Paint and push each neighbor that is inside the picture and still has the old color.
4. Stop when the stack is empty.

The key insight is that painting a cell also marks it as visited. A painted cell no longer has the old color, so the search cannot take it again and needs no separate visited table. This works only when the two colors differ, and step 1 guarantees that.

**Why it is correct:** The search paints only cells that it reached through steps over cells of the old color, so every painted cell belongs to the area. Now take any cell of the area and a valid path to it from the click. The first cell of that path is pushed. When a path cell is popped, the next path cell is either painted already or gets painted and pushed then. By induction the whole path is painted.

**Why it is optimal:** Let the area have $k$ cells, and let the new color differ from the old one. The output has $k$ changed cells, so any in-place algorithm must write at least $k$ cells. The search takes $O(k)$ steps, so no algorithm can beat it by more than a constant factor. The check that all rows have equal length adds $O(m)$ time. You can drop that check when the caller guarantees a rectangle.

**Complexity:** Each area cell is pushed and popped once, and each pop looks at four neighbors. The search takes $O(k)$ time and the row check takes $O(m)$. The total is at most $O(m \cdot n)$. The stack holds at most $k$ cells, so the extra memory is $O(k)$ in the worst case.

**Variants:**

- **Corner steps:** Use eight neighbor steps in place of four. The time is still $O(k)$ after the row check, with a larger constant.
- **Tolerance:** Compare each cell with the saved color of the clicked cell. The new color can fall inside the tolerance, so a painted cell could still look unvisited. The code therefore keeps a separate set of visited cells and paints after the search. The time and the extra memory are $O(k)$ in expectation, because the set uses hashing.
- **Preview:** Run the search with a visited set and leave the picture alone. Sorting the result adds $O(k \log k)$ time.

**Follow-ups:**

1. **Recursion on a large picture:** The recursive version can go one level deeper for each cell on its current path, so the depth can reach $k$. Python's default limit is 1000. A 32 by 32 picture of one color can pass it, because the path can wind through all 1024 cells. The explicit stack moves that state to the heap and avoids the limit.
2. **Less working memory:** Use a scanline fill. It pops one cell, paints the full horizontal run around it, and pushes one cell for each matching run that touches it in the rows above and below. A run can be pushed from two sides, so a popped cell that is already painted is skipped. A wide open area then needs about one entry per run in place of one per cell. The worst case is still $O(k)$. A full row above a row of alternating colors is an example, because about half of the cells below are separate runs.
3. **Undo:** Store the old color and the list of changed cells for each click, and write the old color back on undo. A list of runs is shorter than a list of cells. With tolerance, the cells can have different old colors, so store one old color per run of equal values. A redo stack holds the undone actions, and a new click clears it.
4. **A picture larger than memory:** Split the picture into tiles on disk. Fill inside one loaded tile, and keep a queue of border cells to continue from for each neighbor tile. A tile may be loaded more than once, because the area can enter it from several sides. Process all waiting border cells of a tile together to cut the number of loads.
5. **Many clicks on large areas:** Label the connected areas once, and store one color per area in a disjoint-set structure. A click finds the area and changes one color value. Then it checks the neighbor list of that area. Every neighbor area that already has the new color is merged into it, and the neighbor lists are combined. A click therefore costs time in the number of neighbor areas and no longer in the number of cells. Areas never split under paint fill alone, because all cells of an area change together. A brush or an eraser can split an area, and then the labels need repair. Showing the picture still costs time for each pixel drawn.
6. **Testing:** Start with one cell, one row, one column, a corner touch, the same color and a click outside the grid. Then compare random small pictures with the sweep method. Finish with a large picture of one color, which exposes recursion problems.

**Pitfalls:**

- With equal colors, no early return and no visited set, the search never ends once the area has two or more cells.
- Marking a cell at the pop instead of at the push lets the same cell enter the stack several times.
- Reading `image[row][col]` for the old color after painting the clicked cell compares against the wrong color.
- A negative index does not fail in Python. It reads from the other end, so the fill would wrap around the picture.
- Building a test picture with `[[1] * n] * m` makes all rows the same list, and one write then changes every row.

**How to say it in the interview:**

1. "I will confirm the rules first. Only shared sides connect, I change the grid in place, and the same color means no change."
2. "This is a search over one connected component. A simple version sweeps the grid until nothing changes, but it repeats a lot of work."
3. "I will use a stack. Painting a cell also marks it as visited, so I need no extra table. That is why I return early when the colors match."
4. "I choose an explicit stack because a large area of one color could pass the recursion limit."
5. "I will trace the three by three example by hand and check that the corner cell stays unpainted."
6. "Time and extra memory are linear in the painted area, plus the row check. For wide areas I could store runs of cells to shrink the stack."
