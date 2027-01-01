# g135: Babylon tile game for two players

**Metadata:** kind coding, topic backtracking and recursion, roles SWE, level new grad, round onsite coding round 1 (45 minutes), last asked December 2025 (29 Dec 2025), mentions 1, difficulty hard, frequency single report.

**Source:** a reported Google interview (Dec 2025). The page gives the rules, the starting board and one opening move. It calls the round an implementation task, in which the interviewer looks for a clean game class. It also says that 45 minutes was not enough time to finish the code, and that the interviewer gave hints during the whole round.

## Problem

Two players play a game with 12 colored tiles. There are four colors, `Y`, `W`, `G` and `B`, and three tiles of each color. At the start, every tile is a stack of its own, so there are 12 stacks of height 1.

The players take turns. In one move, a player picks two stacks and puts the whole of one stack on top of the other. The move is legal when at least one of these conditions holds:

- Both stacks are equally high.
- Both stacks show the same color on top.

After the move, the new stack is as high as both old stacks together. Its top color is the top color of the stack that was placed on top.

The game ends when the player whose turn it is has no legal move. That player loses.

Write the game so that it can be played from start to end. The program must list the legal moves, apply a move, and detect the end of the game.

The source names only a method `play(move)`. The rest of this interface is mine. Write the class `BabylonGame(stacks=START)`, where a stack is a string of colors from the bottom tile to the top tile.

- `stacks` is the tuple of stacks on the board, and `player` is 0 or 1. Player 0 moves first.
- `legal_moves()` returns all legal pairs `(source, target)` of positions, in sorted order.
- `play(source, target)` puts the source stack on the target stack.
- `is_over()` returns whether the current player has no legal move. `winner()` returns the winner, or `None` during the game.

Also write `can_place(source, target)`, which checks the rule for two stacks.

## Examples

Example 1 comes from the source. The others are mine.

1. The board starts as `Y Y Y W W W G G G B B B`. Player 0 may put one `Y` on another `Y`, because the top colors match. This leaves one stack of height 2 with a `Y` on top, and 10 single tiles.
2. `YW` may go on `GB`, because both have height 2. The result is `GBYW`, and its top color is `W`.
3. `YW` and `W` have different heights, but both show a `W`. They can be stacked in either order.
4. `YW` and `Y` cannot be stacked. The heights differ, and the top colors are `W` and `Y`.
5. On the board `Y Y W`, player 0 puts one `Y` on the other. The stacks `YY` and `W` then share nothing, so player 1 loses.

## Constraints

- The standard game has 12 tiles. The starting board has 66 pairs of stacks. Each pair can be stacked in two ways, so there are 132 moves in terms of positions.
- The class accepts any other starting board of valid stacks. The best-play functions are meant for at most 12 tiles in total.

## Variants

1. **Undo (named by the source):** Add `undo()`, which takes back the last move. The source says that the need for undo decides how much of each stack you store. It also mentions changing the color of a stack from the top, but it does not say what that operation does.
2. **Best play (named by the source):** Decide who wins when both players play perfectly. Write `can_win(stacks) -> bool` for the player who moves next.
3. **A computer player (mine):** Write `best_move(stacks)`, which returns the first legal move in sorted order that forces a win, or `None` when there is none.
4. **Play-out (mine):** Write `play_out(first, second, stacks=START)`. Each player is a function that gets the stacks and the legal moves, and returns one move. The function returns the finished game.
5. **A reusable solver (suggested by the source):** Write `mover_wins(state, options)`, which works for any game where a player without a move loses. `options(state)` gives the states that one move can reach.

## Follow-ups

These are mine, for practice.

1. How long can a game last, and how short can it be?
2. Who wins from the standard start with perfect play, and how large is the search?
3. What changes for a much larger game, such as 40 tiles?
4. The rule changes, and the player who cannot move now wins. What do you edit?
5. Two people play over a network. Who checks the moves, and what goes over the wire?
6. How would you test the game?

## Assumptions

- **Positions after a move:** The new stack stays at the place of the target. The source position disappears, so later stacks move one position to the left. The source does not fix this.
- **Illegal moves:** `play` raises `ValueError` for an illegal pair, a wrong position, a negative position or a position that is not an integer. The board and the turn then stay the same. Every move after the end of the game is illegal too.
- **Valid boards:** A board has at least one stack, and each stack is a non-empty string of the letters `Y`, `W`, `G` and `B`. Anything else raises `ValueError`. The number of tiles per color is not checked.
- **No first move:** On a board such as `YY W`, player 0 cannot move, so player 1 wins at once.
- **Undo without a move:** It raises `ValueError`.
- **Reusable solver:** Every game must end, and no game may last more than 500 moves. States must be hashable.
