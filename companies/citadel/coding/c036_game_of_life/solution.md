# c036 solution: Game of Life on fixed, sparse and infinite boards

The source is a one-sentence summary with no example, so nothing in it could be checked against the code.

**Clarifying questions:**

- Are the rules the standard ones, and do all cells change at the same moment?
- What lies outside the board: dead cells, or the opposite edge?
- Should I return a new board or change the given one?
- How large is the board, and what share of the cells is alive?
- How many generations do you need, one or many?

**Brute force:** The direct method visits each cell, counts its eight neighbours on the old board and writes the answer to a new board. It takes $O(mn)$ time and $O(mn)$ memory for the new board. On a fixed board this already has the best possible growth rate. The room for improvement is in the memory (follow-up 1) and in the work spent on dead areas (follow-ups 2 and 3).

**Optimal approach:**

- **Base problem:** Use the direct method. The two survival rules and the birth rule reduce to one line: the new cell is alive when the count is 3, or when the count is 2 and the cell is alive now.
- **In place, key insight:** A cell needs to hold two facts for a short time, its old state and its new state. An integer cell has spare bits. Keep the old state in bit 0 and write the new state into bit 1. Neighbour counts read only bit 0, so they still see the old board. A second pass shifts every cell right by one.
- **Sparse and infinite, key insight:** A cell can be alive in the next step only if at least one neighbour is alive now. So only the neighbours of live cells matter. Reverse the counting: each live cell adds 1 to each of its eight neighbours in a hash map. Then apply the rule to the map entries. A live cell with no live neighbours never enters the map, and that is correct because it dies.
- **Borders:** The infinite version needs no border test at all. The bounded version runs the same step and then drops the cells outside the board. Dropping them each time is required, because a cell kept outside would affect the next step.

**Trace of example 2 without borders:** The live cells are $(0,0), (0,1), (0,2)$. The cell $(-1,1)$ gets 1 from each of the three, so it is born. The same holds for $(1,1)$. The cell $(0,1)$ gets 2 and is alive, so it stays. The cell $(0,0)$ gets only 1 and dies, and so does $(0,2)$. On the 3 by 3 board, $(-1,1)$ is dropped.

**Why it is optimal:**

- **Fixed board:** `next_board` must write $mn$ output cells, so it needs at least $mn$ steps. The in-place version needs to read a constant share of the cells. To see this, cut the board into 3 by 3 tiles and put a horizontal line of three live cells in the middle row of each tile. The centre of a tile has all its neighbours inside the tile, and exactly two of them are alive. If an algorithm skips an end of a line, switching that cell off kills the centre, but the algorithm gives the same output. So it must read at least two cells in each of the $\lfloor m/3 \rfloor \lfloor n/3 \rfloor$ tiles, which is $\Omega(mn)$ when both sides are at least 3.
- **Live cells:** Let $L$ be the number of live cells. Take $L/3$ lines of three cells that are far apart. Replacing an unread end of a line by a far away single cell changes the answer. So any algorithm must read at least $2L/3$ input cells in this case, and $O(L)$ cannot be improved by more than a constant factor.

**Complexity:**

| Function | Time | Extra memory beyond the output |
|---|---|---|
| `next_board` | $O(mn)$ | $O(1)$ |
| `advance_in_place` | $O(mn)$ | $O(1)$ |
| `next_live_cells_bounded` | $O(L)$ expected | $O(L)$ |
| `next_live_cells` | $O(L)$ expected | $O(L)$ |
| `live_cells_after` | $O(\sum_t L_t)$ expected over the generations | $O(\max_t L_t)$ |
| `next_board_wrapped` | $O(mn)$ | $O(1)$ |
| `next_rows` | $O(mn)$ | $O(n)$ |
| `next_packed_rows` | $O(m \lceil n/w \rceil)$ word operations for word size $w$ | $O(\lceil n/w \rceil)$ |

The word "expected" covers hash map operations. The output of a sparse step also stays small. Each birth uses three live neighbours, and each live cell has eight neighbours, so there are at most $8L/3$ births and at most $11L/3$ live cells after one step.

**Variants:**

1. **Many generations:** Repeat the sparse step and stop early once no cell is alive. Live cells spread by at most one row and one column on each side per step. If the start fits in an $h$ by $w$ box, then $L_t \le (h + 2t)(w + 2t)$.
2. **Joined edges:** Take each neighbour index modulo the board size. In Python, `-1 % rows` gives `rows - 1`. In C++, `-1 % rows` is `-1` for a signed `rows` above 1, so write `(r + rows - 1) % rows`.
3. **Rows arrive one at a time:** A new row depends on three old rows. Keep the row above and the current row, and yield a result as soon as the row below arrives. The last row is computed when the input ends. The code copies each incoming row, because the caller may reuse its buffer.
4. **Packed rows:** Shifting a whole row by one bit lines up every cell with its left or right neighbour. This gives eight integers, one per neighbour direction. Add them with bitwise logic, so that bit $c$ of `ones` and `twos` holds the count of column $c$ modulo 4. A third integer remembers whether the count reached 4. A count of 3 has both bits set, and a count of 2 has only `twos` set. The whole rule is `twos & ~four_or_more & (ones | row)`. The final mask removes the bit that the left shift pushed past the width.

**Follow-ups:**

1. **In place:** I use the two-bit method above. It checks the board before the first write, so bad input leaves the board unchanged. If a cell can hold only one bit, I save the old values of the row above and of the current row before I overwrite them. The row below is still old. That takes $O(n)$ extra memory and no second pass.
2. **Sparse board:** I store only the live cells and count from them, so the cost depends on $L$ and not on $mn$. If the input arrives as a full grid, reading it once still costs $O(mn)$. The gain comes when the state stays sparse for many generations.
3. **Infinite board:** The same step works without a border test, because a hash map accepts any coordinates, including negative ones. A fixed array fails here, since a glider (a five-cell pattern that moves) leaves any fixed box in the end. A middle option stores fixed-size tiles, such as 64 by 64 cells, in a hash map. Each tile then gets the speed of packed rows.
4. **Grid or sparse:** The grid does about $8mn$ simple array reads in memory order. The sparse version does about $8L$ hash map updates, and one hash update costs much more than one array read. So the grid wins on a crowded board, and the sparse version wins when $L$ is a small share of $mn$. I would measure the crossover on the real machine before I pick a threshold.
5. **Repeats:** A fixed board has at most $2^{mn}$ states, and each state has one successor, so every pattern there repeats in the end. I would store a hash of each generation and compare the full states when two hashes match. Brent's cycle algorithm needs only a constant number of stored states. On an infinite board a pattern need not repeat, because a glider moves away forever. Subtracting the smallest row and column from every cell first detects a shape that repeats at a shifted place. Some patterns keep growing, such as a glider gun, so I would also set a limit on the number of steps.
6. **Threads:** With separate old and new boards, each thread takes a band of rows. It reads one extra row on each side and writes only its own band. The threads meet at a barrier before the boards are swapped. The two-bit method is riskier. One thread writes bit 1 of a border cell while its neighbour thread reads bit 0 of the same integer, and this is a data race in C++. For the sparse version, I would split space into tiles and combine the counts at the tile borders.
7. **C++ and very long runs:** Signed coordinates can overflow near the limits of the type, and that is undefined behaviour. I would use `int64_t` and state the allowed range. `std::pair` has no standard hash, so I need my own, and a weak one such as `row ^ col` puts many cells in the same bucket. An alternative is to emit all neighbour coordinates into a vector, sort it and count equal runs. That takes $O(L \log L)$ and uses contiguous memory. For a huge number of generations, the Hashlife algorithm stores the board as a quadtree, shares equal blocks and remembers their future. It is very fast on regular patterns and gives little help on random ones.

**Pitfalls:**

- Writing the new state straight into the board makes later cells read a mix of old and new values.
- In the in-place version, forgetting `& 1` counts a new state as part of the old one.
- Python accepts index `-1`, so a missing border test silently reads the opposite edge. That turns the fixed board into a partly joined one.
- A board built with `[[0] * n] * m` has one row object that appears $m$ times. An in-place update then gives wrong results.
- The sparse version must look at dead cells next to live ones. A loop over live cells alone never creates a birth.
- Counting a cell as its own neighbour shifts every count for live cells by one.
- Changing the set of live cells while looping over it raises an error in Python. Build a new set.

**How to say it in the interview:**

1. "I will confirm the rules first. All cells change at once, and I will treat everything outside the board as dead."
2. "The rules reduce to one line. A cell is alive next if its count is three, or if its count is two and it is alive now."
3. "I will write the simple version with a new board, then run a line of three cells and a single cell to check it."
4. "To work in place, I keep the old state in bit 0 and the new state in bit 1. A second pass shifts the new state down."
5. "For a sparse board, only neighbours of live cells can be alive next. So each live cell adds one to its eight neighbours in a hash map, and the cost follows the number of live cells."
6. "That version never uses the board size, so it already handles the infinite board. If the board is crowded, I would go back to the grid or pack the rows into bits."

**Time plan:** Four steps have to fit into one screen, and part of the hour may go to the resume. Aim to have the base version running in about ten minutes. Keep the rule and the neighbour offsets in small helpers, so that each later step reuses them.
