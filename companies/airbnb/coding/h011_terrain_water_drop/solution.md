# h011: Terrain rendering and water drop simulation, solution

**Clarifying questions:**

- When a unit can go lower on both sides, does it always go left, or does it take the lower side? The source allows both readings, and its example does not decide between them. I ask, and I start with left first.
- Are the two ends walls, or does water run off? I assume walls.
- May water cross a flat part to reach a lower place later? I assume yes.
- Which column wins in a flat valley? I assume the nearest one to the drop.
- The ground is `+`, water is `W`, and a full base row sits under all columns. Do you want trailing spaces? I assume full-width rows.
- How large are $W$ and the number of columns $n$? The answer decides whether a simulation is enough.

**Brute force:** Move each unit one column at a time. Before every move, scan ahead to check that a strictly lower place is reachable. One unit can make $n$ moves with a scan of up to $n$ columns each, so the cost is $O(W n^2)$ time and $O(n)$ space. The tests use this version as the reference.

**Optimal approach:** The base problem is a known exercise called Pour Water, plus the drawing. The source calls it a relative of the trapping rain water problem with one pouring point. I build it in three steps.

1. **Render:** Go through the levels from the top row down to level 1. In column $i$, print ground when `level <= heights[i]`. Print water when `level <= heights[i] + water[i]`. Print air in all other cases. Add the base row at the end.
2. **Simulate with one walk per side:** Keep one array `levels`, which is ground plus water. From column $c$, step outward while the next level is not higher. Remember the first column with the lowest level so far. The key insight is that this walk never goes up, so its lowest level is the resting level, and no scan ahead is needed. If the best column is still $c$ after the left walk, do the right walk. Then add 1 to the chosen column, and keep the array for the next unit. This costs $O(n)$ per unit, and it is the version to write in the interview.
3. **Pour whole layers when $W$ is large:** The reachable surface on each side only goes down as you move away from $c$. Store it as a stack of flat steps, where each step has a level and a width. Only the lowest step receives water, so many full layers can be added with one multiplication. A step rises until it meets the step before it, and then the two merge. It can also reach the wall behind it, and then the walk continues and may find a deeper valley. When both sides are level with column $c$, the whole pool rises together, again in full layers.

Here is the source's practice trace, with 4 units on column 2 of `[3, 1, 2, 1, 3]`.

| Unit | Levels before it | Left walk | Right walk | It rests on |
|---|---|---|---|---|
| 1 | 3, 1, 2, 1, 3 | column 1 is lower | not needed | column 1 |
| 2 | 3, 2, 2, 1, 3 | nothing is lower | column 3 is lower | column 3 |
| 3 | 3, 2, 2, 2, 3 | nothing is lower | nothing is lower | column 2 |
| 4 | 3, 2, 3, 2, 3 | column 1 is lower | not needed | column 1 |

The water list is `[0, 2, 1, 1, 0]`.

**Why it is optimal:**

- **Render:** The picture has $n \cdot (H + 1)$ cells, where $H$ is the level of the top row and the base row adds one more. Every cell must be written, so $\Omega(n(H + 1))$ time is needed, and the code meets it.
- **Drop:** The output has $n$ entries. With end walls and enough water, the water on column $i$ depends on `heights[i]`, so every height must be read. This gives $\Omega(n)$, and `drop_water_bulk` runs in $O(n)$. Each column is scanned once, and each step is pushed once and merged at most once. Each pass of the main loop finishes the water, reaches a new wall, or comes just before a pass that does one of these.

The simple simulation does not meet this bound, because its cost grows with $W$. It is still the right first answer for 100 columns and 2,000 units, which is at most about 200,000 steps.

**Complexity:**

| Function | Time | Space |
|---|---|---|
| `render_terrain` | $O(n(H + 1))$ | $O(n(H + 1))$ for the text |
| `drop_water` and `drop_water_lower_side` | $O(n + Wn)$ | $O(n)$ |
| `dump_water` | the sum of both | $O(n(H + 1))$ for the text |
| `drop_water_open_edges` | $O(n + Wn)$ | $O(n)$ |
| `drop_water_bulk` | $O(n)$ arithmetic operations | $O(n)$ |

**Variants:**

1. **The lower side wins:** Do both walks for every unit, and compare the levels of the two places. Go right only when the right place is strictly lower. When a side has nothing lower, its walk returns the drop column, so the same comparison also covers the units that stay. The cost per unit is still $O(n)$. On `[1, 2, 0]` with one unit on column 1, this rule goes right and the base rule goes left.
2. **No end walls:** The walk also reports whether it went past the end. If it did, the unit is lost. A lost unit does not change the surface, so every later unit takes the same path. The code can stop there and count all remaining units as lost.
3. **Very large drops (the reported follow-up):** This is step 3 above, and the next answer compares it with the method that the source names. One detail is easy to miss. When the whole pool rises toward a wall on the left, the last layer cannot be added in one go. Water crosses that wall as soon as the left side is full, and the right side has not had its share yet. For example, `[3, 0, 1, 0, 0]` with 2 units on column 3 gives `[0, 1, 0, 1, 0]`. The code therefore stops one layer below the wall and does that layer in order.

**Follow-ups:**

1. **$W$ is $10^9$ (reported):** The simulation would need $10^9$ walks, so I stop counting units and count layers. The source suggests an $O(n \log n)$ method that finds the valleys first with a monotonic stack, as in the trapping rain water problem. My version keeps the falling steps on each side in a stack and fills the lowest step in whole layers. It uses the same idea, and it takes $O(n)$ time because each step is pushed once and merged at most once. The number of units only appears in divisions. I would say the idea first, and I would write this code only if the interviewer asks for it. This version follows the left-first rule. The lower-side rule would need its own version.
2. **Several drops:** The next drop depends only on the current surface. Pass the column sums `[h + w for h, w in zip(heights, water)]` as the ground of the next call, and add the two water lists column by column. The order of the drops can change the result, because the units settle one at a time. On `[0, 1, 1]`, one unit on column 1 and then one on column 0 gives `[2, 0, 0]`. The reverse order gives `[1, 1, 0]`.
3. **Even spreading:** The state is no longer a count per column. I would model pools with a level and a volume. A pool that overflows on both sides sends half of the flow each way, and pools merge when their levels meet. Amounts become fractions, so I would use exact fractions in the tests. I would first agree on this rule with the interviewer, because it changes the expected output.
4. **Very tall terrain:** Return the water list and skip the picture, or draw a scaled chart where one row stands for a range of levels. Rows can also be produced one at a time with a generator, so memory stays at $O(n)$.
5. **Two-dimensional map:** The left and right walks become a search over neighbor cells that are not higher than the current cell. One unit goes to the lowest cell it can reach. A fixed tie rule is needed, such as fewest steps and then row and column. This costs $O(RC)$ per unit on a map with $R$ rows and $C$ columns.
6. **Testing:** I check the reported pictures first. Then I check small cases by hand: flat ground, one column, a drop on each end, a blocked path, a flat valley and an overflow. I check that the total water equals $W$. Then I compare random small terrains with the brute force.

**Pitfalls:**

- Stopping at the first flat step is wrong, because the ground may drop again after it.
- Moving onto a flat neighbor and staying there is wrong. The unit moves only if it ends strictly lower.
- Using `<=` when you update the best column picks the far end of a flat valley.
- Comparing ground heights and forgetting the settled water gives wrong paths after the first unit.
- A negative column silently reads from the end of a Python list, so the code rejects it.
- The top row must include water, because water can stand higher than all the ground.
- Forgetting the base row makes a column of height 0 disappear, and every row of the picture is then off by one from the expected output.
- A search over the cells of the drawn grid works, but it is longer and slower. One array of levels is enough.

**How to say it in the interview:**

1. "I will confirm the rules first: left before right even when the right side is lower, walls at both ends, and the nearest column on a tie."
2. "For part 1, I print from the top level down, and I compare the level with each height. Then I add the base row."
3. "For part 2, I keep ground plus water in one array. Each unit walks left while the surface does not rise, and it remembers the lowest column. If nothing is lower, it tries the right, and otherwise it stays."
4. "I reuse the same renderer with a water list, so both parts share one drawing function."
5. "The cost is $O(Wn)$ for the drop and $O(nH)$ for the picture with $H$ rows. Now I will test flat ground, a blocked path and an overflow."
6. "If $W$ is huge, I pour whole layers into the lowest flat step, and that makes the drop $O(n)$."
