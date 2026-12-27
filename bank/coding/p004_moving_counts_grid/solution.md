# Solution: live scooter counts on a map

## Clarifying questions

- Do the edges of the rectangle count? All four do.
- What happens when two reports of one scooter have the same time? The first one wins.
- Does `remove` remember the last report time? It does not, so a late report can bring the scooter back. A real system may want to remember the removal for a while.
- Are there more reports or more queries? This decides the cell size, so it is a good question to ask first.

## Brute force

Keep a dictionary from scooter to position. A report takes O(1) time, and a query scans all `n` scooters. With 10^5 scooters, one query reads 10^5 positions. An operator who drags a rectangle can send many queries each second, so this becomes slow. The tests use this version as the oracle.

A 2D prefix sum gives fast queries, but one move changes a large part of the table.

## Key idea

Use two dictionaries:

- `where` maps a scooter to its last time and position.
- `cells` maps a cell index to the set of scooters in that cell.

A move changes at most two cells. A query sorts the cells that meet the rectangle into two groups. A cell that is fully inside the rectangle adds the size of its set, and no scooter is read. A cell that the edge of the rectangle cuts is checked scooter by scooter.

A very large rectangle can cover more cells than the index holds. The code compares the two numbers and loops over the smaller group, so a query never visits more than `len(cells)` cells.

## Correctness argument

The code keeps this invariant: a scooter is in `where` exactly when it is in one cell set, that cell matches its stored position, and no stored set is empty. `report` moves the scooter from the old cell to the new one, `remove` deletes both entries, and `_leave` deletes a set when it becomes empty. The invariant therefore holds after every call.

Take a scooter inside the rectangle. Floor division never reverses the order of two numbers, so the scooter's cell index lies between the cell indexes of the two corners. The cell is visited by either loop. If the cell is fully inside, all its scooters count. If it is not, each scooter is tested directly. A scooter outside the rectangle is never counted, because its cell cannot be fully inside. Each scooter is in one set only, so nothing is counted twice.

## Complexity

- `report` and `remove` take O(1) expected time.
- `count` takes O(min(C, K) + B) time. `C` is the number of cells that the rectangle meets, `K` is the number of occupied cells, and `B` is the number of scooters in the cells that its edge cuts.
- The memory is O(n) for `n` scooters now in the index.

## Follow-up answers

1. **Cell size:** Small cells mean many cells for each query, and large cells mean many scooters to check along the edge. Assume a square query with side `W`, an even density of `p` scooters per square meter and a cell side `s`. The query meets about `(W / s)^2` cells and checks about `4 * W * s * p` scooters. If both steps cost the same, the sum is smallest at `s = (W / (2 * p))^(1/3)`. For `W = 1000` meters and `p = 0.01`, this gives `s = 50000^(1/3)`, which is about 37 meters. The query then meets about 737 cells and checks about 1474 scooters, while the square holds 10,000 scooters. Measure with real traffic before you fix the value.
2. **Uneven density:** Downtown cells become very full, and suburb cells hold few scooters. The answers stay correct, but a query whose edge crosses downtown gets slow. Two grids with different cell sizes help, and so does a quadtree that splits full cells. A quadtree adapts to the density, but its updates cost more and its code is longer.
3. **Pinned rectangles:** Turn the problem around and index the rectangles by cell. When a scooter moves, look up the rectangles that meet the old cell and the new cell, and change a counter when the scooter enters or leaves one of them. The work for a move depends on the number of rectangles near the scooter, and reading a count takes O(1) time.
4. **Threads and machines:** One lock is simple and may be enough. With one lock per block of cells, a move between blocks must take both locks in a fixed order to avoid a deadlock. Across machines, split the city by blocks and send each query to the blocks that it meets. A scooter that crosses a border can be missing or counted twice for a moment, so agree on whether the operator can accept that.
5. **Silent scooters:** Keep an ordered dictionary of scooters by the time when the server received the last accepted report, and move a scooter to the end on every accepted report. A cleanup step removes scooters from the front while they are too old. Each report adds at most one removal, so the cost stays O(1) on average. Use the server time here, because the clocks of the scooters can be wrong.

## Pitfalls

- `int(x / size)` rounds toward zero and puts `-1` and `1` in the same cell. Floor division is correct for negative numbers.
- An empty set that stays in `cells` is a memory leak, because a moving fleet touches new cells all day.
- A move inside one cell must still update the stored position.
- The last integer point of a cell is `left + size - 1`. An error of one here breaks the shortcut for full cells.
- A loop over every cell of a very large rectangle never finishes in practice.
