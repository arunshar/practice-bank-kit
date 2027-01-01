# g135: Babylon tile game for two players

**Clarifying questions:**

- Does the order of the two stacks matter? It does, because the top color comes from the stack that is placed on top.
- Is one of the two conditions enough? The rules say so.
- Do you need the tiles below the top, for example to take a move back or to show the board?
- Should an illegal move raise an error or be ignored? I raise an error and change nothing.
- Do you want a playable game only, or also a program that plays well? I finish the game first.

Below, $s$ is the number of stacks and $T$ is the number of tiles.

**Brute force:** For the end-of-game check, build the full list of legal moves and see whether it is empty. This takes $O(s^2)$ time per turn. For best play, try every move on the real board, and call the same function on each new board without storing anything. Different move orders reach the same board, so this repeats a huge amount of work. The tests use this version on boards of at most 6 tiles.

**Optimal approach:** I keep four small pieces, and each one does a single job.

1. **Stack:** A string with one letter per tile, from bottom to top. The height is its length, and the top color is its last letter. Stacking is string addition, `target + source`.
2. **Rule:** `can_place` compares the two heights and the two top colors, joined by *or*. Every other part calls this function or uses the same two facts.
3. **Game:** The class holds the list of stacks and the history of moves. The current player is the number of past moves modulo 2, so there is no separate variable that could go wrong.
4. **Moves:** `legal_moves` checks every ordered pair of positions. `play` checks the move, records it, and then changes the board.

The end of the game has a shorter test. Some move is legal exactly when two stacks share a height or two stacks share a top color. So the game is over when all heights are different and all top colors are different. Two sets answer this in one pass.

With only four colors, five stacks must contain two equal top colors. A game therefore cannot end while five or more stacks are left.

The source suggests a tuple of height, top color and an optional full color sequence. The string holds all three. If the interviewer wants the smallest state, height and top color are enough to play, and the history must then store both old stacks for the undo.

**Why it is optimal:** A method that lists all moves must write all of them. At the start every ordered pair is legal, so the output has $s(s-1)$ pairs, and $O(s^2)$ time matches that. The end-of-game test must look at every stack in the worst case. When all heights and colors differ, one unread stack could still match another one. The pass over $s$ stacks matches this bound.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `can_place` | $O(1)$ | $O(1)$ |
| `legal_moves` | $O(s^2)$ | $O(s^2)$ for the list |
| `is_over`, `winner` | $O(s)$ expected | $O(s)$ |
| `play` | $O(s + T)$ | $O(T)$ for the joined stack |
| `undo` | $O(s)$ | $O(1)$ |
| `can_win` | $O(T + K s^3 \log s)$ for $K$ stored keys | $O(Ks)$ |

For one key, `can_win` tries up to $s(s-1)$ moves and sorts a new key of fewer than $s$ pairs for each. `best_move` adds one board copy and one sorted key per legal move, which costs $O(s^2(T + s \log s))$ on top of the search.

The constructor also reads every tile once, in $O(T)$ time. With 12 tiles, all of these are tiny. The reason to choose this design is that it is easy to read and hard to break.

**Variants:**

1. **Undo:** Store the two positions and the two old stacks for each move. To undo, insert the source stack at its old position, and then put the old target stack back. The order matters, because the insert restores the old numbering. Without the stored stacks, a merged string would not show where it was joined.
2. **Best play:** A position is winning when some move leads to a losing position for the opponent. A position without moves is losing. This is negamax with only two values. The search needs a small key, so that equal situations meet in the cache. Only heights and top colors affect the rules, and the order of stacks does not. The key is the sorted tuple of `(height, top color)` pairs.
3. **A computer player:** Try the legal moves in order and return the first one that leaves the opponent in a losing position. When no such move exists, return `None`. Any move loses against a perfect opponent in that case.
4. **Play-out:** Loop until the game is over, ask the current player for a move, and apply it. `play` checks the move, so a faulty player cannot break the board.
5. **A reusable solver:** `mover_wins` holds the same recursion and a cache. It knows nothing about tiles. The tests run it on a coin game and on the full tile sequences.

**Follow-ups:**

1. **Length of a game:** Every move lowers the number of stacks by 1. The game cannot end with five or more stacks, so it ends with one to four stacks. From 12 stacks, that means 8 to 11 moves, and my search over all reachable positions found endings of all four sizes. The first player wins exactly when the number of moves is odd, which means that one or three stacks are left.
2. **Who wins:** The second player wins from the standard start. My search found 12,095 different reachable keys, counting the start. `can_win(START)` stops early at each winning position. It stored between about 7,200 and 9,300 keys in my runs. The number changes from run to run, because Python hashes strings differently each time, and this changes the order of the moves. Each run took about half a second or less on a laptop. Renaming the colors gives equivalent positions, and grouping them would leave 688 keys. That extra step is not needed here.
3. **A game with 40 tiles:** The number of keys grows very fast, because it counts ways to split the tiles into stacks with colors. I would first add the color symmetry and try promising moves early. If that is still too slow, I would stop the search at a fixed depth and score the position with an estimate. Monte Carlo tree search is another option. The result is then a strong player without a proof of who wins.
4. **The other ending rule:** In the class, only `winner` changes, and it returns the current player. In the solver, a state without options becomes winning. The rest stays the same. The two rules give different strategies, so the cache must not be shared between them.
5. **Network play:** The server holds the game and checks every move. A client sends the game id, the move number, and the two positions. The move number lets the server ignore a repeated message. The server sends the move to both clients, and each client can rebuild the board from the list of moves.
6. **Testing:** I would check each condition alone, and a pair that fails both. I would test a source before the target and after the target, because the positions shift. In random games, the multiset of tiles must never change, and the end test must agree with an empty move list. Undoing a whole game must give back the start. I would compare the solver with the plain recursion on small boards.

**Pitfalls:**

- The rule needs *or*. Some answers write *and*, or they forget the color condition. The source names the forgotten condition as the usual mistake.
- The stack placed on top decides the new color. Some answers keep the color of the target.
- The list of moves must hold both directions of each pair, because the two directions give different top colors.
- The source position must not be deleted before the target is updated. When the target comes after the source, it has already moved by then.
- Python reads a negative position from the end of the list, so `play` has to reject it.
- An unsorted board is a poor cache key, because the same situation is then solved many times.
- Starting with the solver is risky. The source reports that time ran out, so finish a playable game first.

**How to say it in the interview:**

1. "I will build the playable game first: the rule, the list of moves, `play`, and the end test. If time is left, I will add undo and best play."
2. "A stack is a string from bottom to top. Its length is the height and its last letter is the top color."
3. "The order of the two stacks matters, because the one on top sets the color. So the first turn has 132 moves, two for each of the 66 pairs."
4. "The game is over when all heights differ and all top colors differ. With four colors, that needs at most four stacks."
5. "I will trace `Y Y W`. After one move, nothing matches, so the second player loses."
6. "For best play, a position is winning if one move leads to a losing position. I cache on the sorted heights and top colors."

**Time plan:** Spend about 5 minutes on the rules and the interface, 20 minutes on the class, and 5 minutes on a traced game. Use the rest for the solver or for undo, and ask the interviewer which one matters more. The page advises practicing with other small games, such as the list of legal moves for Connect 4 or Othello, with a limit of 30 minutes each.
