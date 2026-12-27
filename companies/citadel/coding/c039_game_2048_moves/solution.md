# c039: solution

Only a two-line summary of this question was available, so the source gives no example to check. The rules below are the ones stated in the Assumptions of question.md.

**Clarifying questions:**

- Can a merged tile merge again in the same move? I assume that it cannot.
- Which pair merges when three equal tiles stand in a line? I assume the pair closest to the wall.
- Do you want the random new tile and the score? I leave both out first, and I add the score as a small extension.
- What is the largest tile that the code must hold? I assume 32768, and I explain below why this limit matters.
- Must the integer be reversible, or is a hash enough? I make it reversible, which also makes it a hash key without collisions.

**Brute force:** Walk each tile one cell at a time. Start with the tiles nearest the wall, step while the next cell is empty, and merge when the next tile is equal and has not merged in this move. This needs a second board of merge flags. On an $n \times n$ board each of the $n^2$ tiles can walk $n - 1$ cells, so the time is $O(n^3)$. The test file uses this version as its reference.

**Optimal approach:** The key insight is that a move treats each line on its own, and all four directions are the same operation after the board is turned.

1. Write one function that shifts a line toward index 0. Read the line from the wall outward and skip the empty cells.
2. Remember the last placed tile while it may still merge. If the next tile is equal to it, double the placed tile and clear the memory. Otherwise place the tile and remember it.
3. Fill the rest of the line with zeros.
4. For `right`, mirror each row before and after the shift. For `up`, transpose before and after. For `down`, transpose and mirror, shift, then mirror and transpose back.

Clearing the memory after a merge enforces the rule that a tile merges once. Reading from the wall outward gives the correct pair in a run of three.

The code stores the exponent of each tile. A cell is empty or holds $2^1, 2^2, \ldots, 2^{15}$, which makes 16 cases. Sixteen cases need 4 bits, and 16 cells of 4 bits make exactly 64 bits. I put the top left cell in the highest 4 bits. The code printed in hexadecimal then reads like the board, row by row. The example board `2 0 2 4 / 2 4 0 4 / 0 0 8 2 / 8 0 0 0` becomes `0x1012120200313000`.

**Why it is optimal:** The shift must read every cell of the empty board. Suppose an algorithm skips one cell there. Compare the empty board with the board that has a single 2 in that cell. The algorithm sees the same values in both cases, so it returns the same answer. A move keeps the sum of the tiles, so the two correct results have sums 0 and 2 and must differ. So the time is $\Omega(n^2)$ on an $n \times n$ board in the worst case, and the line method reaches this bound.

The code has a counting argument. There are $16^{16} = 2^{64}$ boards with tiles up to 32768. A code of 63 bits has only $2^{63}$ values, so two boards would share one. This means that 64 bits is the smallest fixed length that covers all of these boards. It also means that every 64-bit integer is a valid board, and the code has no spare value.

**Complexity:**

| Function | Time for an $n \times n$ board | Extra space |
|---|---|---|
| `shift_line` | $O(n)$ for one line | $O(n)$ |
| `move`, `move_with_score`, `legal_moves` | $O(n^2)$ | $O(n^2)$ |
| `pack`, `unpack`, `canonical_code` | $O(n^2)$ | $O(n^2)$ |
| `move_code` (4 by 4 only) | 4 table reads and a fixed number of bit operations | two tables with 65536 entries each |

With $n = 4$ all of these are constant time.

**Variants:**

1. **Score:** The line function also returns the sum of the tiles that it makes. The move adds these sums over the four lines.
2. **Legal moves:** Run each direction and compare the result with the input. A direct check also works. A direction is legal when some tile has an empty cell next to it on the wall side, or when two equal tiles meet along that axis.
3. **Move on the code:** A row is 16 bits, so there are only 65536 different rows. Compute the shift of every row once and store it. A move left is then four table reads. A second table covers right. For up and down, transpose the 16 cells with masks and shifts, use the same tables, and transpose back. A row whose merge would make 65536 holds a marker, and `move_code` raises `ValueError` when it reads one. The marker in Python is `-1`. A 16-bit entry in C++ has no spare number, but it can hold a row that no shift returns. For the left table, `0x0001` works, because a shifted row never has a gap before a tile.
4. **Signed storage:** If the top bit is set, subtract $2^{64}$. To go back, keep the low 64 bits with a mask. The top bit is set whenever the top left tile is 256 or more, so negative values appear in normal games.
5. **One code for equal shapes:** Build all eight rotations and reflections, pack each one, and return the smallest integer. The eight boards of one family give the same set of integers, so they share the minimum. The minimum is a real code of a board in the family, so unrelated boards cannot share it.

**Follow-ups:**

1. **Bits and shorter codes:** Sixteen values per cell need 64 bits by the counting argument above. A shorter code must exploit boards that cannot occur, or it must use a variable length. For example, a 16-bit mask of the occupied cells plus 4 bits per tile is shorter when at most 11 cells are occupied.
2. **The tile 65536:** Its exponent is 16, which does not fit in 4 bits. Plain 4-bit writing would spill into the next cell and corrupt the board, so `pack` raises an error. The limit is a real gap in theory. To make $2^k$, the player needs two tiles of $2^{k-1}$ at once. The later one must be made while the other fills a cell, so it is made with one cell fewer. One free cell can only receive a new tile of at most $4 = 2^2$. Each further cell adds at most one to the exponent, so 16 cells give at most $2^{17} = 131072$. Covering 18 values per cell for every arrangement needs more than 64 bits, because $18^{16} > 2^{64}$. I would use 5 bits per cell in two words, or keep 64 bits and store rare large boards in a side table.
4. **Hash value:** The integer is a perfect key, because equal integers mean equal boards. It is a poor bucket index as it stands. A table with $2^{16}$ buckets that keeps the low 16 bits looks only at the bottom row, so many boards share a bucket. I would mix the bits first, for example with xor-shifts and multiplications by odd constants, and keep the full integer in the entry for the equality check.
5. **`long long` in C++:** I would compute in `std::uint64_t` and convert only at the storage boundary. A right shift of a negative signed value copies the sign bit, so `code >> 48` without a mask gives a negative table index. A shift of a 32-bit `int` by 32 or more is undefined behavior, so the exponent must be widened before the shift.
6. **The random new tile:** After a move that changes the board, collect the empty cells and pick one uniformly. The usual game places a 2 with probability 0.9 and a 4 with probability 0.1. I would pass the random generator in as an argument, so tests can fix the seed. No tile is added when the move changed nothing.
7. **An $n \times n$ board:** The shift code works for any line length, and only the size check changes. The code needs $4n^2$ bits with the same tile limit, so a 5 by 5 board needs 100 bits. Row tables grow as $16^n$, and $n = 5$ already means about one million entries.

**The core in C++:** The reported round names a C++ type, so this is the part to be able to write by hand. I compiled it with `c++ -std=c++17 -Wall -Wextra` and checked it on the example board, on a full board of 32768 and on four lines.

```cpp
#include <array>
#include <cstdint>

using Line = std::array<int, 4>;
using Board = std::array<Line, 4>;

Line shift_line(const Line& line) {
    Line out{};              // all zeros
    int next = 0;            // next free index in out
    bool can_merge = false;  // may out[next - 1] still merge?
    for (int value : line) {
        if (value == 0) continue;
        if (can_merge && out[next - 1] == value) {
            out[next - 1] *= 2;
            can_merge = false;
        } else {
            out[next++] = value;
            can_merge = true;
        }
    }
    return out;
}

std::uint64_t pack(const Board& board) {  // tiles must be at most 32768
    std::uint64_t code = 0;
    for (const Line& row : board)
        for (int value : row) {
            std::uint64_t exponent = 0;
            while (value > 1) { value >>= 1; ++exponent; }
            code = (code << 4) | exponent;
        }
    return code;
}

Board unpack(std::uint64_t code) {
    Board board{};
    for (int i = 15; i >= 0; --i, code >>= 4) {
        int exponent = static_cast<int>(code & 0xF);
        board[i / 4][i % 4] = exponent ? 1 << exponent : 0;
    }
    return board;
}
```

**Pitfalls:**

- Letting a merged tile merge again turns `[2, 2, 4, 0]` into `[8, 0, 0, 0]`. The correct result is `[4, 4, 0, 0]`.
- Shifting to the left and then sliding the result to the right is wrong for `right`. For `[2, 2, 2, 0]` it gives `[0, 0, 4, 2]`, and the correct result is `[0, 0, 2, 4]`.
- Comparing only neighboring cells misses pairs with a gap, such as `[2, 0, 0, 2]`.
- Undoing the turns in the wrong order breaks `down`. The last turn applied must be the first one undone.
- Storing the tile value in the code wastes bits, because 32768 alone needs 16 bits.
- Adding a random tile after a move that changed nothing breaks the rules of the game.

**How to say it in the interview:**

1. "I first want to fix the rules. A tile merges once per move, and pairs form from the wall outward. I leave out the random tile for now."
2. "All four directions reduce to one line shift. I mirror for right, and I transpose for up and down."
3. "The line shift is one pass. I keep the last tile while it can still merge, and I clear it after a merge." Then I write the function and test `[2, 2, 2, 2]`, `[2, 2, 4, 0]` and `[2, 0, 0, 2]`.
4. "For the code I store exponents. Empty plus the tiles 2 to 32768 make 16 cases, so 4 bits per cell and 64 bits in total. No fixed code can be shorter, because there are $2^{64}$ such boards."
5. "The limit is the tile 65536. I raise an error there, and I would move to 5 bits per cell if you need it."
6. "A row is only 16 bits, so I can compute all 65536 row shifts once. A move is then four table reads, which suits a search program."
