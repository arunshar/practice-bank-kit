# c006: Two-player Battleship game that runs in a terminal

**Metadata:** Kind: coding. Topic: arrays, hashing and prefix sums. Roles: software engineer, and quantitative finance on EQR. Level: experienced hire with a Master's degree. Round: EQR phone screen. Reported: Oct 2026, and one of the interviews took place in Nov 2025. Mentions: 2. Difficulty: not stated.

**Source:** This is a reported Citadel interview (Oct 2026). Only a short summary was available for the version that must run. The longer report describes a design talk, and it confirms four topics: classes and interfaces, game operations, board state, and hit detection. Its detailed rules were added later by the source page, so they are not confirmed interview requirements. The exact signatures and the terminal format below are choices made for this bank.

## Problem

Build Battleship for two players who share one terminal. The program must read typed input, run its own loop and play a whole game from the first ship to the winner. Code that was never run is scored as incomplete, so leave time to run it.

**Game rules:**

1. Each player owns a board with R rows and C columns. Both players place the same fleet, which is a list of ship names and lengths.
2. A ship fills consecutive cells in one row or one column. It must stay on the board, and it must not share a cell with another ship. Ships may touch.
3. The game moves through three phases: setup, active and finished. Attacks start only after both players have placed the whole fleet and are ready. A ready player cannot change the placement.
4. Players take turns. Each turn attacks one cell of the opponent's board, and every accepted attack ends the turn, even a hit.
5. An attack is a miss, a hit, a sunk ship, or a win when it sinks the last ship. The result of a winning attack also names the ship that sank.
6. The game rejects an attack outside the board, a repeated attack, an action by the wrong player and an action in the wrong phase. A rejected action changes nothing and does not use up the turn.
7. A player may see their own board and their own past attacks. The player must never see opponent ships that have not been hit.

**Game object:** Write a class `Game(rows, cols, fleet, players, extra_turn_on_hit, allow_touching)`. The last two arguments switch on the variants, and their defaults give the rules above.

| Member | Behavior |
|---|---|
| `place_ship(player, ship_id, start, orientation)` | It places one ship. `start` is the top or left cell. |
| `clear_ships(player)` | It removes all ships of a player who is not ready. |
| `mark_ready(player)` | It freezes a full fleet. |
| `start(first_player)` | It starts the active phase when both players are ready. |
| `attack(player, position)` | It returns an `AttackResult`. |
| `get_view(player)` | It returns a `PlayerView`, which later moves do not change. |
| `players`, `fleet`, `phase`, `current_player`, `winner` | These are read-only properties. `players` and `fleet` are tuples in their original order. |

A `Position` counts rows and columns from 0. Every rejected action raises `GameError`, which is a kind of `ValueError`. A bad configuration raises `ValueError`.

**Player view:** Each grid is a tuple with one string per row. The marks are `S` for an own ship cell that is not hit, `X` for a hit, `o` for a miss and `.` for everything else. An unhit ship cell in the target grid therefore shows as `.`. The names of sunk opponent ships come in fleet order.

**Terminal program:** Write `play(game, read_line, write)`, which returns the winner's name. `read_line(prompt)` returns one typed line and raises `EOFError` when the input ends. `write(text)` prints one piece of text.

1. The first player in `players` places the fleet, one ship per accepted line, in fleet order. A line has the form `ROW COLUMN H` or `ROW COLUMN V`, in upper or lower case. Rows and columns that people type count from 1.
2. The program marks the player ready and hands the screen over. The second player then does the same. After another hand-over, the first player attacks first.
3. An attack line has the form `ROW COLUMN`. The attacker sees the output of `render_view` before typing. The program writes the outcome word in capitals: `MISS`, `HIT`, `SUNK` or `WIN`.
4. A hand-over happens only when the other player must act next. It writes at least 40 blank lines, then a message of at most two lines including the prompt. It then reads one line, which is normally just Enter.
5. A bad line gets an error message, and the same question is asked again.
6. The word `reset` during placement removes that player's ships and starts again with the first ship. The word `quit` ends the session at any prompt, and so does the end of the input. In both cases `play` returns `None`. Case and outer spaces do not matter for these words.
7. At the end the program writes the winner's name followed by `wins`, for example `Player 1 wins.`

`render_view(view)` returns text with both grids. Each grid has a header line of column numbers, and each row line has the row number and then the marks. Spaces separate all of them. `parse_position` and `parse_placement` turn a typed line into 0-based values, or raise `ValueError`.

`main()` plays on a board of 10 by 10 with players `Player 1` and `Player 2`. The fleet in order is Carrier 5, Battleship 4, Cruiser 3, Submarine 3 and Destroyer 2. It reads with the built-in `input` and writes with `print`.

**Points to discuss:** Explain the classes and how they relate. Explain how you store occupied cells, past attacks, ship damage and the phase. Explain how each operation keeps the state consistent, how you detect a sunk ship and a win, and which edge cases you test.

## Examples

The source gives no examples. All examples below were written for this bank.

**Example 1, a short match:** The board has 3 rows and 4 columns. The fleet is Cutter with length 2 and Buoy with length 1. Both players place Cutter at (0, 0) horizontally and Buoy at (2, 3). Ann starts.

| Player | Target | Result | Sunk ship |
|---|---|---|---|
| Ann | (0, 0) | HIT | none |
| Bob | (1, 1) | MISS | none |
| Ann | (0, 1) | SUNK | Cutter |
| Bob | (2, 3) | SUNK | Buoy |
| Ann | (2, 3) | WIN | Buoy |

After the match, Ann's own grid and target grid look like this:

```text
own     target
SS..    XX..
.o..    ....
...X    ...X
```

**Example 2, rejected actions:** On the same board, Cutter at (0, 3) horizontally is rejected because it leaves the board. Cutter at (0, 2) horizontally is accepted. In the match above, an attack by Bob before Ann's first move is rejected, and it is still Ann's turn.

**Example 3, typed input:** `3 5` means `Position(2, 4)`. The line `1 2 h` means `Position(0, 1)` and horizontal. The lines `0 1`, `+1 2`, `3,5` and `3` are all rejected.

**Example 4, a terminal session:** These typed lines play a full game that Ann wins on the board of Example 1. `<Enter>` is an empty line at a hand-over.

```text
1 1 H, 3 4 V, <Enter>, 1 1 H, 3 4 V, <Enter>,
1 1, <Enter>, 2 2, <Enter>, 1 2, <Enter>, 3 4, <Enter>, 3 4
```

## Constraints

- The board has at least one row and one column. The source gives no upper limit.
- The fleet has at least one ship. Names are not blank and are all different.
- Each length is a whole number from 1 to the longer side of the board. The fleet cannot have more cells than the board.
- There are exactly two players with different names that are not blank.
- Numbers in typed lines use only the ten ASCII digits.
- The game runs in one process with one caller at a time. Networking and distributed deployment are out of scope.
- Use only the Python standard library.

## Variants

The source shows two forms of the question. The last two variants were added for this bank.

1. **Design talk:** The longer report covers the same game as a discussion, and the source page says that a full program is not required. Present the classes, the interfaces, the state and the checks.
2. **Runnable program:** The trend guide asks for the console program that this entry specifies.
3. **Hit keeps the turn (bank addition):** With `extra_turn_on_hit=True`, a hit or a sunk ship lets the same player attack again. A miss ends the turn. The terminal then skips the hand-over after a hit.
4. **Ships may not touch (bank addition):** With `allow_touching=False`, two ships may not be next to each other, and diagonal contact also counts as touching.

## Follow-ups

The source shows no follow-ups from the interviewer. These were written for this bank, and the first one comes from a remark in the source's own answer.

1. Several threads may call the same game. What must change?
2. How would you add a computer player?
3. How would you let two people play on different machines?
4. How would you save a game and replay it?
5. How would you support ships that are not straight lines?

## Assumptions

- **Board and fleet size:** Neither is reported. Both are parameters, and `main` uses the common 10 by 10 board with five ships.
- **First player:** `Game.start` takes the first player as an argument. The terminal program always starts with the first name.
- **Turn after a hit:** The turn ends after every accepted attack, unless variant 3 is on.
- **Touching:** Ships may touch along sides and at corners, unless variant 4 is on. Sharing even one cell is an overlap and is rejected.
- **Ship lengths:** Length 0 is rejected. A ship of length 1 is legal, and its direction has no effect. The first hit on it is SUNK or WIN, never HIT.
- **Fleet that cannot fit:** The constructor checks each length and the total number of cells. It does not prove that the fleet can be placed. For example, three ships of length 3 have 9 cells but do not fit on a board of 2 by 5.
- **Stuck placement:** Early ships can block later ones, so a player who is not ready may clear the board and start again.
- **Sunk ships in the view:** The view lists the names of sunk ships. It does not mark which hits belong to which ship.
- **Error order:** Every broken rule raises the same error type, so the order of the checks shows only in the message.
- **Malformed arguments:** `GameError` is also raised for a cell that is not a `Position` with two `int` fields, for a direction that is not an `Orientation`, and for an unknown player or ship name. Booleans and floats do not count as whole numbers, so the constructor raises `ValueError` when a board size or a ship length is one of them.
- **Repeated setup calls:** The game rejects a ship that the player has already placed, and it rejects a second `mark_ready` by the same player.
- **After the game:** `current_player` is `None` before the start and after the win. Views still work in every phase.
- **Typed numbers:** Leading zeros are allowed, so `03` means 3. A number with more than 18 digits after its leading zeros is rejected. Signs, commas, underscores and decimal points are rejected.
- **Coordinates:** Two numbers are used for a cell, because a letter for the row runs out on a large board. Confirm this with the interviewer, since many people expect `B7`.
- **New game only:** `play` raises `ValueError` before it reads any line when a ship is already placed or the game has started.
- **Shared screen:** Blank lines only push the old board up. A player can still scroll back, and a window much taller than 40 rows may still show part of the board, so the program trusts both people.
- **Code or talk:** A reader of the longer report asked whether code was needed, and no answer was shown. This bank prepares for both.
