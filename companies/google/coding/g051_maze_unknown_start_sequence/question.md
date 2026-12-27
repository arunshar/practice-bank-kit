# g051: Maze navigation from an unknown start cell (synchronizing command sequence)

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE, level full-time (level not stated), round onsite coding, reported Apr to Jun 2026 (the trends report dates the report Sep 2026, which is probably the month it was written), mentions 1. Source: a reported Google interview (Apr to Jun 2026).

## Problem

You get a small rectangular maze. Each cell is a wall `#`, a floor cell `.`, or the single exit `E`.

You are standing on some floor cell, but you do not know which one. Any `.` cell could be your start.

You cannot see where you are while you move, and nothing tells you whether a move succeeded. Your only way out is to step onto `E`.

You must write down one fixed string of commands before you start. Each command is `U`, `D`, `L` or `R`, and it moves you one cell in that direction.

A move into a wall or past the edge of the maze does nothing, so you stay where you were.

As soon as a possible position lands on `E`, that start counts as escaped. Later commands no longer matter for it.

Find a shortest command string that is guaranteed to bring every possible `.` start onto `E` at least once. Print that string, or print `-1` when no such string exists.

## Input and output

**Input:** The first line holds `H W`. Then `H` rows follow, each of length `W`, using only `#`, `.` and `E`.

**Output:** One shortest valid command string, or `-1`. Any shortest string is accepted.

## Constraints

1 <= H, W <= 10. The maze has exactly one `E`. The maze has at most 20 non-wall cells, counting both `.` and `E`.

The reported version guarantees that at least one exit path exists.

## Examples

**Example 1:** H = 6, W = 10, with these rows.

```
##########
#..#..E..#
#..#.....#
#..##..#.#
#......#.#
##########
```

Any shortest string that rescues every start is accepted. The shortest length is 13, and one such answer is `DDDRRRRUUURLL`.

**Example 2:** The maze `....E` (1 by 5) has answer `RRRR`.

**Example 3:** The maze `.#E` (1 by 3) has answer `-1`, because the left cell is walled off from the exit.

**Example 4:** The maze `E` (1 by 1) has the empty string as its answer, because there are no `.` starts.

## Variants

**Variant A (known subset of starts):** You know your start is one of a given list of cells. Find a shortest string that rescues every cell in that list.

**Variant B (several exits):** The maze has more than one `E`, and reaching any of them counts as escaping.

**Variant C (synchronize without an exit):** Ignore the exit. Find a shortest string after which every start ends on the same cell, so you then know your exact position.

**Variant D (decision only):** Report only whether a valid string exists, without producing it.

## Follow-ups

1. Why can the state not be a single cell? What is the right state?

2. Why does running into a wall help you?

3. How large can the search space get, and how do you keep the search fast enough in Python?

4. The maze grows to 200 non-wall cells, so $2^{200}$ belief states is far too many. What do you do?

5. Can you decide whether an answer exists without the exponential search?

6. How would you test that your string is really valid and really shortest?

## Assumptions

**Exit cell as start:** The exit is not a start, because a walker who starts on `E` has already escaped.

**No floor cells:** When the maze has no `.` cell, the answer is the empty string, which the program prints as an empty line.

**Passing through the exit:** A walker who reaches `E` stops there, so it never matters what the later commands would do from `E`.

**Several shortest answers:** Any one of them is correct. The reference code returns the first one BFS finds, trying moves in the order U, D, L, R.

**The `-1` case:** The constraints say a path exists, but the code still returns `-1` when some `.` cell is cut off from `E`, because that is the only way the answer can fail to exist.

**Example size:** Example 1 has 26 non-wall cells, which is above the stated limit of 20. The code handles it in milliseconds, so the record keeps it as a valid example.

**Cut-off report:** The report text ends after the idea of shrinking the belief set until it is empty. The rest of this entry fills in the standard belief-state BFS, which matches that idea.
