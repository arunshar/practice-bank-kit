# p145: solution

The statement, Examples 1 and 2 and the limits come from the source. The source also tags the question with two pointers and with a monotonic stack. The variants and follow-ups are practice additions. Nothing was reused from another bank.

**Clarifying questions:**

- Is every bar 1 wide, and are all heights non-negative integers?
- Does water run off at both ends of the row?
- Can the row be empty or have one bar?
- Do you want the total only, or the water above each bar?
- Is the whole row in memory, or does it arrive as a stream?

**Brute force:** Water above bar $i$ rises to the lower of two walls: the highest bar from the left end up to $i$, and the highest bar from $i$ to the right end. The bar itself counts in both. So the water above it is $\min(L_i, R_i) - h_i$. Scanning both sides for every bar takes $O(n^2)$ time and $O(1)$ extra memory. Storing all $L_i$ and $R_i$ first cuts the time to $O(n)$ and uses $O(n)$ memory.

**Optimal approach:** Walk inward from both ends and keep only two running maxima.

1. Put `left` on the first bar and `right` on the last bar.
2. Compare the two bars. Work on the lower one, and on the left one when they are equal.
3. Update the maximum of that side with the bar. Add that maximum minus the height of the bar to the total.
4. Move that side one step inward. Stop when the two positions meet.

This trace shows `[3,0,2]`.

| Step | left, right | Lower side | Maximum of that side | Water added |
|---|---|---|---|---|
| 1 | 3, 2 | right | 2 | 0 |
| 2 | 3, 0 | right | 2 | 2 |
| 3 | both on bar 0 | stop | | |

**Correctness:** The higher of the two current bars is at least as high as every bar already passed. This is true at the start, because nothing is passed. A step passes the lower bar and keeps the higher one in place, so it stays true. Now take a step on the left. The right bar is at least as high as the current bar and as every passed bar. So the wall on the right is at least as high as `left_max`, and the water level is exactly `left_max`. The step on the right is the mirror image. The last bar is at least as high as all the others, so it holds no water.

**Why it is optimal:** Take a row in which every bar has height 1 and $n \ge 3$. The answer is 0. If an algorithm never reads some inner bar, change that bar to 0. The answer becomes 1, but the algorithm sees the same data. So it must read at least $n-2$ bars, and $O(n)$ time matches that bound. The extra memory is constant.

**Complexity:** The base function takes $O(n)$ time, and this includes the check for negative heights. It uses $O(1)$ extra memory.

**Variants:**

1. **Water above each bar:** `water_by_column` stores the left maxima in one pass. A second pass from the right combines them with the right maximum. It takes $O(n)$ time, and the output list is its only large memory.
2. **Totals while the row grows:** `totals_after_each_bar` keeps a stack of bars whose heights strictly decrease. A new bar pops every bar that is not higher than it. Each popped bar is the floor of one horizontal layer of water. The layer lies between the next bar on the stack and the new bar, and its top is the lower of those two walls. Each bar is pushed once and popped at most once, so the whole run takes $O(n)$ time and $O(n)$ memory. One single bar can still cost $O(n)$.
3. **Bars of different widths:** The water level does not depend on the widths. Multiply the water above each bar by its width. This takes $O(n)$ time and $O(n)$ memory. The two-position walk also works and needs only $O(1)$ memory.
4. **Rain on a grid:** In two dimensions, water can leave along any path to the edge. The level of a cell is the lowest possible value of the highest cell on such a path. `trapped_water_grid` puts all edge cells in a min-heap and removes the lowest level again and again. Each new neighbor gets the larger of that level and its own height. Every cell enters the heap once, so $R$ rows and $C$ columns take $O(RC \log(RC))$ time and $O(RC)$ memory.

**Follow-ups:**

1. **Constant memory:** The base function already does this. The argument is in the correctness paragraph above. I would say the key sentence aloud: the lower end knows its water level, because a bar at least as high as its own side's maximum still stands at the other end.
2. **A stream read once:** The two-position walk needs both ends, so it does not work here. The stack does, with $O(n)$ memory in the worst case. I can also show that this is needed. Send a wall of height $M+1$, and then any set $S$ of heights from 1 to $M$ in decreasing order. If one more bar of height $H \le M+1$ follows, the total is $f(H)$, the sum of $H - h$ over all $h$ in $S$ below $H$. The difference $f(H+1) - f(H)$ counts the members of $S$ up to $H$, so the values of $f$ reveal $S$. The memory must therefore differ for all $2^M$ sets, which takes at least $M$ bits. Such a row has at most $M+2$ bars, so the memory must grow with the length of the row.
3. **Overflow:** With the source's limits, the largest total has two end bars of 100,000 and 19,998 empty places. That is 19,998 x 100,000 = 1,999,800,000, which is below 2,147,483,647. A signed 32-bit integer is enough. It fails for larger limits, so a 64-bit total is the safer habit. Python integers do not overflow.
4. **Many machines:** Give each machine one block of neighboring bars. Each one sends back the maximum of its block. A coordinator then tells every machine the highest bar to its left and to its right. Each machine finishes its own block with the two-maxima formula and returns a partial total. This needs two rounds and only a few numbers per machine.
5. **Negative heights:** I would first ask what lies outside the row. The statement says that water runs off at both ends. Then only differences matter, so I subtract the lowest height from every bar and run the same code. The code must not take negative heights as they are. Its maxima start at 0, so for `[-1,-1]` it would report water that in fact runs off. That is why it raises `ValueError`. If the ground outside is at height 0, a hole at the end holds water too. In that case I add a bar of height 0 at each end before I subtract.

**Pitfalls:**

- Adding water for a bar before updating the maximum with that bar can give a negative amount.
- Moving the higher side breaks the proof, because nothing is known about the wall on the other side.
- In the stack version, a popped bar with nothing left below it holds no water. The loop must stop there.
- This question is not p114. That one picks two bars and ignores the bars between them.
- In the grid, taking the minimum of the four directional maxima is wrong, because water can turn corners. In `[[9,9,9,9],[9,0,9,9],[9,0,0,1],[9,9,9,9]]` the cell in row 1 sees a 9 in all four directions. Its water still drains down and then right to the edge cell of height 1, so the true total is 3.

**How to say it in the interview:**

1. "The water above a bar is the lower of its two highest walls, minus its own height."
2. "Prefix and suffix maxima give $O(n)$ time and $O(n)$ memory."
3. "I can drop both arrays. I walk in from the two ends and always handle the lower one."
4. "The other end is at least as high as anything I have passed, so the lower side's maximum is the water level."
5. "Each step moves one end, so the time is $O(n)$ and the extra memory is $O(1)$."
6. "I will test an empty row, a rising row, equal bars and a row where the right end is lower."
