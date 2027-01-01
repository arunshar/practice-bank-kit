# a156: Design a game you enjoy (Minesweeper)

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** system design, 60 minutes | **Reported month:** not stated | **Mentions:** 1

**Source:** a reported Amazon interview (month not stated). The question has medium difficulty and a single report. Only a short summary was available, so the source gives no detailed requirements.

## Problem

The interviewer asks you to pick a game that you like and to design it. One candidate picked Minesweeper, and this entry prepares that choice.

The round has two parts.

1. **Object-oriented design:** Model the game itself with classes, state and rules.
2. **Light system design:** Extend the game so that it serves many users and keeps its data after a restart.

These are the standard Minesweeper rules. The source does not list them, so confirm them in the round.

- The board is a grid of covered cells, and some cells hide mines.
- A player reveals a cell. A mine ends the game with a loss.
- A safe cell shows how many of its eight neighbors hold mines.
- A cell with a count of zero also opens its neighbors, and the opening spreads through connected zero cells.
- A player can put a flag on a covered cell to mark a suspected mine.
- The player wins when every safe cell is open.

## Examples

The source shows no examples. The example below is for private practice and is not from the source.

The board has 4 rows and 5 columns, with mines at (0,4), (2,4) and (3,1). Coordinates are (row, column) and start at 0. `#` is a covered cell and `F` is a flag.

```text
reveal(0,0) opens 12 cells:

0 0 0 1 #
0 0 0 2 #
1 1 1 1 #
# # # # #      status = ACTIVE

reveal(3,1) next  ->  the cell is a mine, status = LOST

Now go back to the board after reveal(0,0).
flag(3,1) and then chord(2,1)  ->  the chord opens (3,0)=1 and (3,2)=1, and the status is ACTIVE.
```

A chord is a click on an open number whose flag count matches the number. It opens the remaining covered neighbors.

## Constraints

- The time box is 60 minutes. Other Amazon rounds often give 20 to 30 minutes to Leadership Principles, so the design may get only half of the hour.
- The design must cover multiple users and persistence.
- The source gives no board sizes, traffic numbers or latency targets. The candidate must ask for them or state them.

## Variants

The source lists no variants. The prompt itself is open, because the candidate chooses the game.

## Follow-ups

The source lists no follow-ups. It says only that the round touches multi-user support and persistence. The questions below are likely extensions for practice, and they were not reported.

1. How do two or more players share one board?
2. How does a player resume a game on another device?
3. How do you stop a player from reading the mine positions?
4. How do you build a leaderboard that people can trust?
5. How do you give every player the same daily board?
6. How do you add a new difficulty, a hexagonal board or a new cell type?
7. How do you add undo or replay?
8. How would the design change for a board with millions of cells?

## Assumptions

Each item settles a point that the source leaves open. State these choices aloud and let the interviewer change them.

1. **Game:** I choose Minesweeper, because its rules are short and leave time for the system part.
2. **"Multi-user" meaning:** Many people play separate solo games. A shared board for up to 4 cooperating players is a second step.
3. **Board sizes:** Beginner is 9 by 9 with 10 mines. Intermediate is 16 by 16 with 40 mines. Expert is 16 rows by 30 columns with 99 mines. A custom board has at most 50 by 50 cells.
4. **First click:** The first revealed cell and its neighbors never hold a mine, so the first click always opens a zero cell.
5. **Mine limit:** The mine count is at least 1 and at most `rows * cols - 9`, so the safe opening always fits.
6. **Flags:** A flagged cell cannot be revealed until the flag is removed. Flags do not affect the win.
7. **Flood opening:** The spread skips flagged cells.
8. **Clock:** The server starts the clock at the first accepted reveal and stops it at the final one. A ranked clock never pauses.
9. **Persistence:** An unfinished game can be resumed for 7 days. Results are kept, and replays are kept for 30 days.
10. **Trust:** The server decides every ranked move. An offline practice mode can run on the device, and its results are never ranked.
11. **Scale:** I assume 1 million daily players with 5 games each and 60 commands per game.
12. **Latency:** A reveal should return within 100 ms at p99 inside the server region.
