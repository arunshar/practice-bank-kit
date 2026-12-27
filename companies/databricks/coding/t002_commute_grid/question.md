# t002: Fastest single-mode commute on a grid

- **Kind:** coding
- **Topic:** shortest paths and grid search
- **Roles:** SWE
- **Level:** not tagged in the source
- **Round:** phone screen and onsite coding, 55 minutes, medium difficulty
- **Reported month:** Oct 2026 (last reported 29 Oct 2026)
- **Mentions:** 15 (frequency label High)
- **Source:** a reported Databricks interview (Oct 2026)

**What the source shows:** The source gives the full base problem, one example, the limits, two written follow-ups about mode switching, and a list of special cases. Its header also names a follow-up about turns, but it gives no rules for that one. The rules for turns below are mine.

## Problem

A city map is a 2D grid of single characters.

- `S` is your home, and `D` is your office.
- `X` is a blocked cell that you cannot enter.
- A digit from `1` to `k` is a street that only one travel mode may use.

Three lists of length `k` describe the modes. Digit `i` refers to entry `i - 1` of each list.

- `modes` holds the names.
- `times` holds the minutes needed for one block.
- `costs` holds the dollars needed for one block.

You move up, down, left or right. You pick one mode for the whole trip, so every street cell on your route must carry that mode's digit. Your total time and total cost add up over the numbered cells you step on. The cells `S` and `D` add nothing.

Write `find_optimal_commute(grid, modes, times, costs)`. It returns the name of the mode that reaches `D` in the least total time. When two modes need the same time, the one with the lower total cost wins. When no mode reaches `D`, it returns `""`.

The source spells the function `findOptimalCommute`. This bank uses Python naming.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

Example 1:

```text
grid = [["S","1","1","1","D"],
        ["2","2","2","2","X"]]
modes = ["bike", "bus"], times = [5, 3], costs = [2, 1]
output = "bike"
```

The bike crosses 3 blocks, so it needs 15 minutes and 6 dollars. The bus follows the second row and then meets the blocked cell, so it never reaches `D`.

Example 2 (a time tie):

```text
grid = [["S","1","D"],
        ["2","2","2"]]
modes = ["taxi", "bus"], times = [6, 2], costs = [9, 1]
output = "bus"
```

The taxi crosses 1 block for 6 minutes and 9 dollars. The bus crosses 3 blocks for 6 minutes and 3 dollars. The times are equal, so the lower cost wins.

Example 3 (no single mode is enough):

```text
grid = [["S","1","2","D"]]
modes = ["bike", "bus"], times = [5, 3], costs = [2, 1]
output = ""
```

Example 4 (home next to the office):

```text
grid = [["S","D"]]
modes = ["bike"], times = [5], costs = [2]
output = ""
```

No numbered cell lies between `S` and `D`, so no mode is used. The source lists this result as a special case.

## Constraints

- The source allows grids from 1x1 to 100x100. A valid grid needs at least 2 cells, because `S` and `D` are separate cells.
- `k` is between 1 and 4.
- Every time and cost value is an integer between 1 and 100.
- The grid holds exactly one `S` and exactly one `D`.

## Variants

1. **Mode switching (from the source):** You may now change modes during the trip. Every change adds `switch_time` minutes and `switch_cost` dollars. Write `find_optimal_commute_with_switching(grid, modes, times, costs, switch_time, switch_cost, max_switches=None)`, which returns the name of the last mode used on the best trip, or `""`.
2. **A cap on switches (from the source):** You may change modes at most `max_switches` times, for example 2. The same function takes the cap, and `None` means that there is no cap.
3. **Return the whole trip (mine):** Write `best_switching_trip(...)` with the same arguments. It returns a `Trip(time, cost, switches, mode, path)`, or `None` when `D` is out of reach. The field `path` lists the `(row, column)` cells from `S` to `D`, and any best path is accepted.
4. **Turn penalty (named in the source, rules are mine):** The trip uses a single mode again. Every change of direction between two moves in a row adds `turn_time` minutes and `turn_cost` dollars. Write `find_optimal_commute_with_turns(grid, modes, times, costs, turn_time, turn_cost)`, which returns the name of the best mode, or `""`.

The source also lists this problem under the names "Optimal Commute Grid", "Optimal Commute Route" and "Fastest Transport Mode on a Grid". It gives no separate rules for those names.

Two small examples for the variants, both mine:

```text
grid = [["S","1","2","D"]], times = [5, 3], costs = [2, 1]
switch_time = 4, switch_cost = 1
trip: 5 + 4 + 3 = 12 minutes, 2 + 1 + 1 = 4 dollars, 1 switch, last mode "bus"
with max_switches = 0 the answer is ""
```

```text
grid = [["S","2","2","2","D"],
        ["1","1","1","1","1"]]
modes = ["bike", "bus"], times = [1, 2], costs = [1, 1]
no turn penalty: bike needs 5 minutes and bus needs 6, so the answer is "bike"
turn_time = 1: bike makes 2 turns and needs 7 minutes, so the answer is "bus"
```

## Follow-ups

The first six come from the source, and the last two are mine.

1. How does your solution change when each mode switch costs extra time and money?
2. How does it change when at most 2 switches are allowed?
3. What should the function return once a trip can use several modes?
4. What are the time and space complexity at each stage, and which small tests would you write?
5. Could you keep the first solution's search and change only a few lines for the switching version? What would you lose?
6. If you code in Java and the interviewer mostly knows Python, can you explain the collection operations you use?
7. How would you return the route itself?
8. How would you handle a much larger map with many queries?

## Assumptions

- **Home next to the office:** A direct step from `S` to `D` is not a trip, because it uses no mode. The source's written rule says this, although its first code sample would return a mode with zero time. A longer route through numbered cells still counts when `S` and `D` touch.
- **Full tie:** When time and cost are both equal, the mode with the smaller digit wins. The source does not define this case.
- **Trip shape:** A trip leaves `S` once and ends the first time it enters `D`. Nobody passes through `S` or `D` in the middle.
- **Switching return value:** The function returns the last mode used, which matches the source's sample code. The written question does not define it, so ask.
- **Switching ties:** Time comes first, then cost, then fewer switches, then the smaller digit of the last mode.
- **What a switch is:** Stepping between two numbered cells with different digits is one switch. Leaving `S` and entering `D` are free.
- **What a turn is:** The first move from `S` sets the direction for free. Every later move in another direction is one turn, and that includes the move into `D`. A reversal also counts as one turn.
- **Penalties:** Switch and turn penalties are integers of 0 or more. `max_switches` is `None` or an integer of 0 or more.
- **Bad input:** The functions raise `ValueError` for an empty or uneven grid, for a wrong number of `S` or `D` cells, for any other character, and for a digit outside `1` to `k`. They also raise it for lists of different lengths, for times or costs below 1, and for bad penalties. Only the ten ASCII digits count as digits.
- **Range of k:** A cell holds one character, so the code accepts `k` from 1 to 9. The stated limit is 4.
- **Repeated names:** Two modes may share a name. They stay separate modes with separate digits.
- **Grid type:** A row may be a list of characters or a string. The input is never changed.
