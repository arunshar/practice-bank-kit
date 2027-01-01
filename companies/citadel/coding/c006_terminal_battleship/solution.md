# c006 solution: Two-player Battleship game that runs in a terminal

**Clarifying questions:**

- Should I write a program that runs, or should I present a design?
- What are the board size and the fleet, and should they be parameters?
- Does a hit give the same player another turn?
- May ships touch, and does a corner count as touching?
- Does the attacker learn which ship sank?
- How should a player type a cell, as `B7` or as `2 7`?
- Do both players share one screen, so that I must hide the boards between turns?

**Brute force:** Keep a list of ships, each with a list of cells, and a list of past attacks. An attack scans the past attacks to find a repeat, and it scans every ship cell to find a hit. It then checks each cell of the fleet against the past attacks to detect a sunk ship or a win. With $S$ ship cells and $A$ past attacks, the repeat and hit checks cost $O(S + A)$. The win check costs up to $O(S \cdot A)$. This is fast enough for a 10 by 10 board, and the test file uses it as the reference model.

**Optimal approach:** The key insight is that an attack asks two questions about one cell. The first is whether the cell was attacked before, and the second is which ship covers it. Each question needs one lookup when the board keeps a map from the cell to the answer.

The state lives in small classes with one job each:

| Class | State | Job |
|---|---|---|
| `Position` | row, column | It is an immutable value, so it can be a key in a map. |
| `_Ship` | cells, set of hit cells | It answers `is_sunk` by comparing two sizes. |
| `_Board` | ships by name, map from cell to ship, map from cell to attack outcome, number of ships afloat | It checks geometry and records attacks. It does not know about turns. |
| `Game` | two boards, fleet, ready players, phase, current player, winner | It enforces the phases and turns. |
| `AttackResult`, `PlayerView` | immutable copies of facts | They carry answers out without exposing a board. |
| `play` and the parsers | no game state | They turn text into calls and results into text. |

The source answer also lists a `Player` class that holds an id and a board. Here a map from the player name to the board does that job, because a player has no behavior of its own.

**Placement:** The game reads the length from its own fleet, so a player cannot choose it. The board checks the direction and the start first. It then builds the full list of cells, checks the last cell and the overlap, and only then writes the ship. A failed placement has therefore changed nothing.

**Attack:** The game checks the player, the phase and the turn. The board checks the bounds and the repeat. After the last check, the board looks up the cell and records a miss, or adds the cell to the hit set of the ship. A ship that has just sunk lowers the count of ships afloat by one. This happens once per ship, because a repeated attack was rejected earlier. When the count reaches 0, the game sets the winner and ends. Otherwise the turn changes.

**Views:** The attacker's history is read from the attacks that the opponent's board received. One copy of the truth means that two copies cannot disagree.

**Why it is optimal:**

- **Attack:** It takes a constant number of expected $O(1)$ lookups, and no method can take less than constant time.
- **Placement:** Suppose a checker accepts a ship of length $L$ without learning anything about one of its cells. Another ship of length 1 could sit in exactly that cell, and the checker would give the same wrong answer. If the board stores occupied cells one by one, the check needs $\Omega(L)$ lookups, and this code uses $O(L)$. A board that stores ships as segments could compare segments instead, so this argument covers only storage by cell.
- **View:** The two grids have $2RC$ marks, so writing them out takes $\Omega(RC)$ time.

**Complexity:**

| Operation | Time | Notes |
|---|---|---|
| `place_ship` | expected $O(L)$ | Variant 4 checks 9 cells per ship cell, so it is still $O(L)$. |
| `attack` | expected $O(1)$ | Sinking and winning use counts. |
| `get_view`, `render_view` | $O(RC)$ expected | There are $F$ ships in the fleet, and $F \le RC$. |
| Storage | $O(S + A)$ | $S$ is the number of ship cells and $A$ is the number of recorded attacks. |

A valid game ends after at most $2RC$ accepted attacks, because each accepted attack uses a new cell on one of two boards. In fact it ends sooner, since all ships of one side must be hit by then.

**Variants:**

1. **Design talk:** Draw the table of classes above, then walk through one placement and one attack. State which class owns each check.
2. **Runnable program:** `python3 solution.py` plays a full game. `play` receives its input and output functions as arguments, so a test can feed it a list of lines.
3. **Hit keeps the turn:** Only one condition changes. The turn passes when the outcome is a miss or the option is off.
4. **Ships may not touch:** Before placing, check the 3 by 3 block around every new cell in the occupied map. The block includes the diagonals. Neighbors outside the board are never in the map, so they need no special case.

**Follow-ups:**

1. **Several threads:** Put one lock on the whole game and hold it from the first check to the last write. Two attacks could otherwise both pass the turn check. `get_view` needs the same lock, so that it does not read a half-finished move. A lock per board is not enough, because the turn and the phase belong to the game.
2. **Computer player:** Define a player interface with one method that receives a `PlayerView` and returns a `Position`. The view already hides the ships, so the computer cannot cheat by accident. A simple strategy attacks random new cells until it hits, then tries the neighbors. A stronger strategy counts, for every cell, how many legal placements of the remaining ships cover it, and attacks the cell with the highest count.
3. **Different machines:** Keep `Game` on a server that both sides trust, and send commands to it. Take the player's identity from the login and never from the message. Give each command an identifier, so that a retry returns the old result and does not count as a repeated attack. Send only `PlayerView` data to the clients.
4. **Save and replay:** Store the configuration and the ordered list of accepted commands. The rules use no randomness, so running the list again gives the same state. For a long history, a snapshot can shorten the replay, although a board game rarely needs it.
5. **Other shapes:** Replace the length in the fleet with a list of cell offsets, and rotate the offsets for each orientation. The check must then test every cell against the bounds, because the last cell no longer decides the fit. Attacks, sinking and winning do not change.

**Pitfalls:**

- A negative index reads from the end of a Python list without an error. The code checks both bounds and keeps cells in maps.
- `str.isdigit` accepts digits from other scripts, and `int` accepts `+3` and `1_0`. The parser compares each character with the ten ASCII digits.
- Typed labels count from 1 and positions count from 0. Convert them in the parser only.
- Changing the board before the last check leaves half a ship behind after an overlap.
- An empty fleet would make an empty board count as ready. The constructor rejects it.
- The result of the last attack must still name the ship that sank.
- Two players share the screen, so the attacker's board must scroll away before the hand-over prompt.
- A player can block the last ship with the earlier ones. Without `reset`, the placement loop would never end.
- The end of the input raises `EOFError`, and a loop that catches every error would run forever.

**How to say it in the interview:**

1. "I will confirm the rules first: board size, fleet, whether a hit keeps the turn, and whether ships may touch."
2. "I split the program into a board that knows geometry, a game that knows turns and phases, and a thin terminal loop."
3. "Each cell maps to its ship, and each ship counts its hits, so an attack takes expected constant time."
4. "Every operation runs all of its checks before it changes anything, so a rejected move cannot damage the state or use a turn."
5. "I will get a tiny game running from start to end first, with one ship on a small board, and then add the error handling."
6. "Now I will run it with a scripted game, a repeated attack, a wrong turn and a ship that leaves the board."
