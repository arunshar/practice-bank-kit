# h011: Terrain rendering and water drop simulation, solution

**Clarifying questions:**

- Does a unit try the left side first, or the right side? I assume left first.
- Are the two ends walls, or does water run off? I assume walls.
- May water cross a flat part to reach a lower place later? I assume yes.
- Which column wins in a flat valley? I assume the nearest one to the drop.
- Which characters do you want, and do you want trailing spaces? I assume `#`, `W` and full-width rows.
- How large are $W$ and the number of columns $n$? The answer decides whether a simulation is enough.

**Brute force:** Move each unit one column at a time. Before every move, scan ahead to check that a strictly lower place is reachable. One unit can make $n$ moves with a scan of up to $n$ columns each, so the cost is $O(W n^2)$ time and $O(n)$ space. The tests use this version as the reference.

**Optimal approach:** The base problem has the standard form of LeetCode 755 (Pour Water), plus the drawing. The source does not confirm that the rules match. I build it in three steps.

1. **Render:** Go through the levels from the top row down to level 1. In column $i$, print ground when `level <= heights[i]`. Print water when `level <= heights[i] + water[i]`. Print air in all other cases.
2. **Simulate with one walk per side:** Keep one array `levels`, which is ground plus water. From column $c$, step outward while the next level is not higher. Remember the first column with the lowest level so far. The key insight is that this walk never goes up, so its lowest level is the resting level, and no scan ahead is needed. If the best column is still $c$ after the left walk, do the right walk. Then add 1 to the chosen column. This costs $O(n)$ per unit, and it is the version to write in the interview.
3. **Pour whole layers when $W$ is large:** The reachable surface on each side only goes down as you move away from $c$. Store it as a stack of flat steps, where each step has a level and a width. Only the lowest step receives water, so many full layers can be added with one multiplication. A step rises until it meets the step before it, and then the two merge. It can also reach the wall behind it, and then the walk continues and may find a deeper valley. When both sides are level with column $c$, the whole pool rises together, again in full layers.

**Why it is optimal:**

- **Render:** The picture has $n \cdot H$ cells, where $H$ is the height of the top row. Every cell must be written, so $\Omega(nH)$ time is needed, and the code meets it.
- **Drop:** The output has $n$ entries. With end walls and enough water, the water on column $i$ depends on `heights[i]`, so every height must be read. This gives $\Omega(n)$, and `drop_water_bulk` runs in $O(n)$. Each column is scanned once, and each step is pushed once and merged at most once. Each pass of the main loop finishes the water, reaches a new wall, or comes just before a pass that does one of these.

The simple simulation does not meet this bound, because its cost grows with $W$. It is still the right first answer for 100 columns and 2,000 units, which is at most about 200,000 steps.

**Complexity:**

| Function | Time | Space |
|---|---|---|
| `render_terrain` | $O(nH)$ | $O(nH)$ for the text |
| `drop_water` | $O(Wn)$ | $O(n)$ |
| `drop_water_open_edges` | $O(Wn)$ | $O(n)$ |
| `drop_water_bulk` | $O(n)$ arithmetic operations | $O(n)$ |

**Variants:**

1. **No end walls:** The walk also reports whether it went past the end. If it did, the unit is lost. A lost unit does not change the surface, so every later unit takes the same path. The code can stop there and count all remaining units as lost.
2. **Very large drops:** This is step 3 above. One detail is easy to miss. When the whole pool rises toward a wall on the left, the last layer cannot be added in one go. Water crosses that wall as soon as the left side is full, and the right side has not had its share yet. For example, `[3, 0, 1, 0, 0]` with 2 units on column 3 gives `[0, 1, 0, 1, 0]`. The code therefore stops one layer below the wall and does that layer in order.

**Follow-ups:**

1. **Several drops:** The next drop depends only on the current surface. Pass the column sums `[h + w for h, w in zip(heights, water)]` as the ground of the next call, and add the two water lists column by column. The order of the drops can change the result, because the units settle one at a time. On `[0, 1, 1]`, one unit on column 1 and then one on column 0 gives `[2, 0, 0]`. The reverse order gives `[1, 1, 0]`.
2. **Even spreading:** The state is no longer a count per column. I would model pools with a level and a volume. A pool that overflows on both sides sends half of the flow each way, and pools merge when their levels meet. Amounts become fractions, so I would use exact fractions in the tests. I would first agree on this rule with the interviewer, because it changes the expected output.
3. **Very tall terrain:** Return the water list and skip the picture, or draw a scaled chart where one row stands for a range of levels. Rows can also be produced one at a time with a generator, so memory stays at $O(n)$.
4. **Two-dimensional map:** The left and right walks become a search over neighbor cells that are not higher than the current cell. One unit goes to the lowest cell it can reach. A fixed tie rule is needed, such as fewest steps and then row and column. This costs $O(RC)$ per unit on a map with $R$ rows and $C$ columns.
5. **Testing:** I check small cases by hand: flat ground, one column, a blocked path, a flat valley and an overflow. I check that the total water equals $W$. Then I compare random small terrains with the brute force.

**Pitfalls:**

- Stopping at the first flat step is wrong, because the ground may drop again after it.
- Moving onto a flat neighbor and staying there is wrong. The unit moves only if it ends strictly lower.
- Using `<=` when you update the best column picks the far end of a flat valley.
- Comparing ground heights and forgetting the settled water gives wrong paths after the first unit.
- A negative column silently reads from the end of a Python list, so the code rejects it.
- The top row must include water, because water can stand higher than all the ground.

**How to say it in the interview:**

1. "I will confirm the rules first: left before right, walls at both ends, and the nearest column on a tie."
2. "For part 1, I print from the top level down, and I compare the level with each height."
3. "For part 2, I keep ground plus water in one array. Each unit walks left while the surface does not rise, and it remembers the lowest column. If nothing is lower, it tries the right, and otherwise it stays."
4. "I reuse the same renderer with a water list, so both parts share one drawing function."
5. "The cost is $O(Wn)$ for the drop and $O(nH)$ for the picture. Now I will test flat ground, a blocked path and an overflow."
6. "If $W$ is huge, I pour whole layers into the lowest flat step, and that makes the drop $O(n)$."
