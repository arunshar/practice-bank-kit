# h011: Terrain rendering and water drop simulation

**Kind:** coding. **Topic:** two pointers and sliding window. **Roles:** SWE. **Level:** untagged. **Round:** onsite coding and tech screen, 45 minutes. **Reported month:** Feb 2026 (last asked) and Dec 2025. **Mentions:** 3, and the count fell to 0 for the window from 8 May to 4 November 2026. **Frequency:** low. **Difficulty:** medium.

**Source:** a reported Airbnb interview (Feb 2026). The source gives the characters, the base row, the call, one worked input with both pictures, the flow steps, a second reading of the rule for choosing a side, and a follow-up. The error rules, the limits and the parts marked as mine come from this bank. The source lists this among the core questions of the company's small coding pool. It suggests a target of under 8 minutes for Part 1.

## Problem

You get a list `heights`. Entry `i` is the height of the ground in column `i`.

**Part 1:** Draw the terrain as a text column chart. Column `i` is a stack of `heights[i]` plus signs. All columns stand on one shared base row, which is a full row of plus signs. A column of height 0 therefore still shows one character.

**Part 2:** Now `W` units of water fall on column `c`. The water runs down the slopes and fills the valleys. Draw the picture again when nothing moves any more. Water is shown as `W`, and it sits on top of the ground.

One unit of water fills one cell, which is one column wide and one level high. The units fall one at a time. Each unit settles before the next one falls, and settled water then acts like ground. A unit follows this rule:

1. It moves left if it can reach a strictly lower place that way without ever going up. It may cross flat parts. It stops at the lowest place that it can reach, and at the nearest such column when several tie.
2. Otherwise it does the same on the right.
3. Otherwise it stays on column `c`.

The source also gives a second sentence about the two sides. It says that the side with the strictly lower place wins and that ties go left. The two readings differ only when a unit can go lower on both sides, and the source tells you to ask which one is meant. The base problem here follows the numbered steps, and Variant 1 covers the other reading.

Both ends of the terrain are walls, so no water is lost.

Write these functions:

- `render_terrain(heights, water=None)` returns the picture as one string, with the top row first.
- `dump_water(terrain, water_amount, column)` returns the picture after the drop. The source writes this call as `dumpWater(terrain, waterAmount=8, column=1)`.
- `drop_water(heights, units, column)` returns a list with the water on each column. This helper is mine, and it makes the tests easier to read.

The constants `GROUND = "+"`, `WATER = "W"` and `AIR = " "` hold the characters.

## Examples

The pictures use `.` for air so that you can see it, but the functions return spaces.

**Example 1 (source):** `heights = [5, 4, 3, 2, 1, 3, 4, 0, 3, 4]` gives this dry picture, with the base row at the bottom:

```text
+.........
++....+..+
+++..++.++
++++.++.++
+++++++.++
++++++++++
```

Eight units on column 1 give this picture, and the water list is `[0, 0, 1, 2, 3, 1, 0, 1, 0, 0]`:

```text
+.........
++WWWW+..+
+++WW++.++
++++W++.++
+++++++W++
++++++++++
```

**Example 2 (source input):** The source asks you to trace 4 units on column 2 of `[3, 1, 2, 1, 3]` by hand. It gives no answer. With the rule above, the water list is `[0, 2, 1, 1, 0]`.

**Example 3 (mine):** `heights = [4, 2, 1, 3, 2, 0, 2, 5]` with six units on column 3 gives the water list `[0, 1, 2, 0, 1, 2, 0, 0]` and this picture:

```text
.......+
+......+
+WW+W..+
++W++W++
+++++W++
++++++++
```

These small cases are mine too.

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

The first and the third are reported. I added the second one for practice.

1. **The lower side wins (source):** A unit looks at both sides before it moves. It takes the side whose lowest reachable place is strictly lower, and it goes left when both are equally low. Write `drop_water_lower_side(heights, units, column)`, which returns the water list. On `[1, 2, 0]` with one unit on column 1, the base rule gives `[1, 0, 0]` and this rule gives `[0, 0, 1]`. Examples 1 and 2 have the same answer under both rules.
2. **No end walls (mine):** The ground outside the terrain is lower than everything, so a unit that can reach an end without going up is lost. `drop_water_open_edges(heights, units, column)` returns the water list and the number of lost units.
3. **Very large drops (source):** The interviewer asks what you do when $W$ is $10^9$. Write `drop_water_bulk(heights, units, column)`, which returns the same list as `drop_water`. My version allows up to $10^{18}$ units and $10^5$ columns.

## Follow-ups

The source reports the first one, and Variant 3 holds its code. The others are the ones I would expect.

1. What if $W$ is $10^9$?
2. How do you handle several drops, one after another, on different columns?
3. What changes if water spreads evenly to both sides, as real water does?
4. What do you do when the heights are in the millions and the picture cannot be printed?
5. How would you extend the drop to a two-dimensional map of heights?
6. How would you test this without a judge?

The source also lists edge cases to cover: a drop on the first or the last column, columns of equal height, a unit that can go neither way, and several units on one column. The state must carry over from one unit to the next.

## Assumptions

- **Direction:** Left comes before right, which follows the numbered steps of the source. Variant 1 is the other reading.
- **Ties:** A flat move alone is not a reason to leave column `c`. The unit leaves only for a strictly lower place. Among equally low places it takes the nearest one to `c`.
- **Touching:** Neighboring columns with equal levels connect, so water crosses them. A neighbor that is one level higher blocks the unit.
- **Edges:** The base problem has a wall at both ends that is higher than any water.
- **Open edges:** In variant 2, a flat path to the end counts as a way out. Left still comes first, so a way out on the left wins over a valley on the right.
- **Zero sizes:** `units = 0` returns all zeros. An empty terrain has no base row, so its picture is `""`. Dropping water on it raises `ValueError`, because no column exists.
- **Picture:** The top row is the highest ground or water, so there is no empty row at the top. Every row is padded to the full width with spaces. The base row comes last, and the picture has no newline at the end. A terrain with only zeros and no water gives only the base row.
- **Types:** `True`, `1.0` and negative numbers are rejected.
- **Input list:** The functions do not change `heights`.
