# c039: Moves of the game 2048 and a 64-bit board code

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE intern
- **Level:** intern
- **Round:** US onsite round 1, 60 minutes
- **Reported month:** not stated
- **Mentions:** 1
- **Source:** a reported Citadel interview (month not stated)

Only a two-line summary of this question was available. It gives the two tasks and says that the code is for compact storage and hashing. The function names, the exact rules, all the examples and all the variants below were written for this bank.

## Problem

The game 2048 is played on a 4 by 4 board. A cell is empty or holds a tile, and every tile is a power of two that is at least 2. An empty cell is written as 0.

**Part 1, the shift:** The player picks a direction: `left`, `right`, `up` or `down`. Every tile slides as far as it can toward that wall. When two tiles with the same value meet, they become one tile with twice the value. A tile that was made by a merge in this move cannot merge again in the same move. When three equal tiles stand in a line, the two that are closest to the wall merge.

Write these two functions:

- `shift_line(line)` takes the cells of one line, with the wall next to index 0. It returns the line after the shift, with the same length.
- `move(board, direction)` returns the new 4 by 4 board. It leaves the input unchanged.

**Part 2, the code:** Design a way to store the whole board in one 64-bit integer. Two different boards must get different integers, and the board must be recoverable from its integer. Write these two functions:

- `pack(board)` returns an integer from 0 to $2^{64} - 1$.
- `unpack(code)` returns the board that belongs to that integer.

You choose the layout of the code. The tests never check a specific integer for a specific board.

## Examples

The source shows no examples. All of these are ours.

Lines, with the wall on the left:

| Line | After the shift |
|---|---|
| `[2, 0, 2, 4]` | `[4, 4, 0, 0]` |
| `[2, 2, 2, 2]` | `[4, 4, 0, 0]` |
| `[2, 2, 2, 0]` | `[4, 2, 0, 0]` |
| `[4, 2, 2, 0]` | `[4, 4, 0, 0]` |
| `[2, 4, 2, 4]` | `[2, 4, 2, 4]` |

One board and its four moves:

```text
start          left           right          up             down
2 0 2 4        4 4 0 0        0 0 4 4        4 4 2 8        0 0 0 0
2 4 0 4        2 8 0 0        0 0 2 8        8 0 8 2        0 0 0 0
0 0 8 2        8 2 0 0        0 0 8 2        0 0 0 0        4 0 2 8
8 0 0 0        8 0 0 0        0 0 0 8        0 0 0 0        8 4 8 2
```

For the code, `unpack(pack(start))` gives `start` back.

## Constraints

- The board has exactly 4 rows and 4 columns. The source states this size.
- `shift_line` accepts a line of any length, and an empty line gives an empty line.
- A cell is 0 or a power of two that is at least 2.
- `pack` accepts tiles up to 32768. `shift_line` and `move` have no upper limit on a tile.
- Bad input raises `ValueError`. The Assumptions section lists the cases.

## Variants

The source shows no variants. These are ours.

1. **Score:** `move_with_score(board, direction)` returns the new board and the points of the move. Each merge scores the value of the tile that it makes.
2. **Legal moves:** `legal_moves(board)` returns the directions that change the board, in the order left, right, up, down. The game is over when this list is empty.
3. **Move on the code:** `move_code(code, direction)` takes an integer from `pack` and returns the integer of the board after the move. A search program would call it millions of times, so aim for speed.
4. **Signed storage:** The source names the C++ type `long long`, which is signed. `to_signed64(code)` returns the signed 64-bit value with the same bits, and `from_signed64(value)` reverses it.
5. **One code for equal shapes:** `canonical_code(board)` returns one integer that is the same for all eight rotations and reflections of a board. Boards that are not related in this way get different integers.

## Follow-ups

The source shows no follow-ups. These are ours.

1. How many bits does a board need, and can your code be shorter?
2. What happens when a player makes the tile 65536?
3. How would you make a move fast enough for a search program?
4. Is the integer a good hash value as it stands?
5. What goes wrong in C++ when the type is `long long`?
6. How would you add the random new tile that appears after each move?
7. What changes for a board with $n$ rows and $n$ columns?

## Assumptions

1. **New tiles and scores:** The source does not say whether they are part of the task. The base problem leaves both out. Variant 1 adds the score.
2. **Merge once:** A merged tile does not merge again in the same move. So `[2, 2, 4, 0]` becomes `[4, 4, 0, 0]`, and the two 4s stay apart.
3. **Ties:** In a run of equal tiles, pairs form from the wall outward. So `[2, 2, 2, 0]` becomes `[4, 2, 0, 0]`, and moving it to the right gives `[0, 0, 2, 4]`.
4. **Touching:** Two equal tiles merge across empty cells. They do not merge across a different tile.
5. **Zero length:** An empty line is valid and stays empty. An empty board is not valid, because a board must be 4 by 4.
6. **A move that changes nothing:** `move` returns an equal board and raises no error. `legal_moves` leaves that direction out.
7. **Bad cells:** The value 1, a negative number, a number that is not a power of two, a boolean and a float each raise `ValueError`.
8. **Bad directions:** Any value other than the four lowercase words raises `ValueError`.
9. **Largest tile in the code:** The source does not state a limit. We choose 32768. `pack` raises `ValueError` for a larger tile, and `move_code` does the same when a merge makes 65536.
10. **Bad codes:** A code below 0 or above $2^{64} - 1$ raises `ValueError`, and so does a value that is not an integer. `from_signed64` accepts $-2^{63}$ to $2^{63} - 1$.
