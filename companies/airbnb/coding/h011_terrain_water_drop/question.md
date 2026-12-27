# h011: Terrain rendering and water drop simulation

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE. **Level:** untagged. **Round:** 45 minutes, and the stage is not shown. **Reported month:** not shown. The reports are from before 8 May 2026. **Mentions:** 3, and the count fell to 0 for the window from 8 May to 4 November 2026. **Difficulty:** medium, which is an estimate.

**Source:** a reported Airbnb interview (month not shown). Only a short summary of two parts was available. The summary gives the two tasks and says that water runs downhill and collects in valleys. The source lists this among the core questions of the company's small coding pool. The function names, the exact flow rule and all examples below are mine.

## Problem

You get a list `heights`. Entry `i` is the height of the ground in column `i`.

**Part 1:** Draw the terrain as a text column chart. Each column is a stack of ground characters that stands on the bottom row.

**Part 2:** Drop `W` units of water on column `c`. Water runs downhill and collects in valleys. Draw the terrain again after all the water has settled.

One unit of water fills one cell, which is one column wide and one level high. The units fall one at a time. Each unit settles before the next one falls, and settled water then acts like ground. A unit follows this rule:

1. It moves left if it can reach a strictly lower place that way without ever going up. It may cross flat parts. It stops at the lowest place that it can reach, and at the nearest such column when several tie.
2. Otherwise it does the same on the right.
3. Otherwise it stays on column `c`.

Both ends of the terrain are walls, so no water is lost.

Write these functions:

- `render_terrain(heights, water=None)` returns the picture as one string, with the top row first.
- `drop_water(heights, units, column)` returns a list with the water on each column.
- `terrain_after_drop(heights, units, column)` returns the picture after the drop.

The constants `GROUND = "#"`, `WATER = "W"` and `AIR = " "` hold the characters.

## Examples

I wrote all of these examples. The source shows none. The pictures use `.` for air so that you can see it, but the functions return spaces.

`heights = [4, 2, 1, 3, 2, 0, 2, 5]` gives this dry picture:

```text
.......#
#......#
#..#...#
##.##.##
#####.##
```

Six units on column 3 give the water list `[0, 1, 2, 0, 1, 2, 0, 0]` and this picture:

```text
.......#
#......#
#WW#W..#
##W##W##
#####W##
```

| heights | units | column | water | Reason |
|---|---|---|---|---|
| `[1, 1, 1]` | 1 | 1 | `[0, 1, 0]` | The ground is flat, so the unit stays. |
| `[1, 1, 1]` | 2 | 1 | `[1, 1, 0]` | The second unit can go down on both sides, and left comes first. |
| `[0, 0, 1, 0, 0]` | 3 | 2 | `[1, 1, 0, 1, 0]` | Each unit takes the nearest column of a flat valley. |
| `[2, 2, 0]` | 1 | 0 | `[0, 0, 1]` | The unit crosses a flat part and then goes down. |
| `[0, 2, 2, 1]` | 2 | 3 | `[1, 0, 0, 1]` | The first unit is blocked by a rise. The second one starts higher and gets across. |
| `[3, 1, 3]` | 5 | 1 | `[1, 3, 1]` | The valley overflows, and the end walls hold the water. |

## Constraints

The source states no limits. I chose these:

- Heights, `units` and `column` are whole numbers of at least 0, and `column` is a valid index.
- For the base problem, plan for about 100 columns and 2,000 units.
- Bad input raises `ValueError`.

## Variants

The source shows no variants. I added these two for practice.

1. **No end walls:** The ground outside the terrain is lower than everything, so a unit that can reach an end without going up is lost. `drop_water_open_edges(heights, units, column)` returns the water list and the number of lost units.
2. **Very large drops:** `drop_water_bulk(heights, units, column)` returns the same list as `drop_water`, with up to $10^{18}$ units and $10^5$ columns.

## Follow-ups

The source shows no follow-ups. These are the ones I would expect.

1. How do you handle several drops, one after another, on different columns?
2. What changes if water spreads evenly to both sides, as real water does?
3. What do you do when the heights are in the millions and the picture cannot be printed?
4. How would you extend the drop to a two-dimensional map of heights?
5. How would you test this without a judge?

## Assumptions

- **Direction:** Left comes before right. The source does not state an order.
- **Ties:** A flat move alone is not a reason to leave column `c`. The unit leaves only for a strictly lower place. Among equally low places it takes the nearest one to `c`.
- **Touching:** Neighboring columns with equal levels connect, so water crosses them. A neighbor that is one level higher blocks the unit.
- **Edges:** The base problem has a wall at both ends that is higher than any water.
- **Open edges:** In variant 1, a flat path to the end counts as a way out. Left still comes first, so a way out on the left wins over a valley on the right.
- **Zero sizes:** `units = 0` returns all zeros. An empty terrain has the picture `""`, and dropping water on it raises `ValueError`, because no column exists.
- **Picture:** The top row is the highest ground or water. Every row is padded to the full width with spaces. The picture has no axis line and no newline at the end. A terrain with only zeros and no water gives `""`.
- **Types:** `True`, `1.0` and negative numbers are rejected.
- **Input list:** The functions do not change `heights`.
