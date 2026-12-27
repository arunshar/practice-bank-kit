# f094: Game board with drops, group removal and falling pieces

**Clarifying questions:**

- Are columns 0-based, and is row 0 the top? (We assume yes to both.)
- What happens on a full column or a bad column number? (Raise `ValueError` and change nothing.)
- Do only up, down, left and right neighbors connect? Is a group of two enough? (Yes to both.)
- Does `remove_duplicate` also let pieces fall, and does removal repeat after a fall? (No. Each is a separate step.)
- After a removal without a fall, may a new piece slide under a floating piece? (We follow "lowest empty row".)
- May I return a copy of the grid, or do you want the live grid?

**Brute force:** Keep only the grid. `drop` scans the column from the bottom, which is $O(m)$. For removal, give every cell its own label and copy the smallest label between equal neighbors until nothing changes. Each sweep is $O(mn)$ and there are at most $mn$ sweeps that change something, so the bound is $O((mn)^2)$.

**Optimal approach:** Keep the grid and, for each column, the lowest empty row.

- **Drop:** Write the piece at the stored row. Then move the stored row upward past any occupied cells.
- **Removal:** Visit every cell once. From each unvisited piece, collect its whole group with an explicit stack. Empty the group when it has 2 or more cells. Then recompute the stored rows.
- **Falling:** Treat each column alone. Walk from the bottom up and move each piece to a write position that only moves upward. The final write position is the new lowest empty row.

The key insight is that the three operations share one piece of state besides the grid. Every operation that empties or moves cells must repair it. The source page's `remove_duplicate` does not repair it. A later `drop` there can then break the "lowest empty row" rule.

**Why it is optimal:** This claim covers `drop`, removal, falling and the combined step. I do not claim that `remove_until_stable` is optimal. Every operation here returns a copy of $mn$ cells, so it needs $\Omega(mn)$ time just to write its result. Removal and falling run in $O(mn)$, which matches. Placing the piece in `drop` costs amortized constant time, as shown below.

**Complexity:**

- `drop`: the board update is amortized $O(1)$. The copy that it returns costs $O(mn)$. If the interviewer accepts the live grid, the whole call is amortized $O(1)$.
- The amortized bound holds because a stored row only moves upward between two recomputations. It moves at most $mn$ steps in total over all columns, and building or recomputing the stored rows happens in an operation that already costs $O(mn)$.
- `remove_duplicate`: $O(mn)$ time and $O(mn)$ extra space for the visited set and the stack.
- `apply_gravity`: $O(mn)$ time and $O(1)$ extra space, not counting the returned copy.
- `remove_until_stable`: every round leaves the pieces fallen. After the first round, a round that changes the board must therefore remove at least 2 pieces. There are at most $mn/2 + 2$ rounds, so the bound is $O((mn)^2)$.
- The stored rows take $O(n)$ space.

**Notes on the source:** The page tags are grid, simulation, deduplication and medium.

**Variants:**

- **Combined step:** `remove_duplicate_and_fall` calls removal and then the fall. It takes $O(mn)$ time and $O(mn)$ extra space.

**Follow-ups:**

1. **Repeat until no group is left:** Remove, let the pieces fall, and repeat. Stop when a round leaves the board unchanged. Do not let pieces fall before the first removal, because that changes which pieces touch. A round that removes nothing can still move floating pieces, and the next round must check them. `remove_until_stable` does this.
2. **Fast drop:** Store the lowest empty row of each column. The invariant is that this row is empty and every row below it is occupied. Removal and falling must restore the invariant before they return.
3. **Groups of size `k`:** Keep the same search and compare the group size with `k`. The search must still finish the whole group, even after it has seen `k` cells, so that all of it is removed.
4. **Very large board:** Suppose the board had no group before the last change. Then a new group must contain a changed cell, so start the searches only from changed cells. For falling, process only the columns that lost a piece. This needs a list of changed cells and a way to return changes in place of a full copy. A search can still visit a large group, so the worst case stays $O(mn)$.
5. **Live grid or copy:** A copy is safe, because a caller cannot break the stored rows by editing it. The live grid is faster, and the source page returns it. With the live grid, say clearly that the caller must treat it as read only.

**Pitfalls:**

- Forgetting to update the stored rows after removal or falling.
- Decrementing the stored row by one after a drop. On a board with a floating piece, the next row up may be occupied.
- Accepting `col = -1`, which silently selects the last column in Python.
- Recursive flood fill on a large board, which can pass Python's recursion limit of 1000.
- Treating `"0"` cells as a color, so that empty regions count as groups.
- Creating the board with `[["0"] * n] * m`, which repeats one row object $m$ times.

**How to say it in the interview:**

1. "I will restate the board: row 0 on top, `"0"` empty, and columns from 0. Errors raise and change nothing."
2. "For `drop`, I can scan the column, or I can store the lowest empty row per column. I will store it."
3. "For removal, I visit each piece once, collect its group with a stack, and clear groups of two or more."
4. "Removal leaves gaps, so I recompute the stored rows before I return. Then `drop` stays correct."
5. "For falling, I compact each column with a write position, and that position is the new stored row."
6. "I will test a full column, a drop after removal, a diagonal pair, and a fall that creates a new group."

**Note on the source:** The source examples are consistent with the rules. The removal example has a piece above an empty cell, so the tests load that board with `from_rows`.
