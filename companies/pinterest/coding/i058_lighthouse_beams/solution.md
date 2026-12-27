# i058: Solution

**Clarifying questions:**

- How are directions given, and are diagonals allowed?
- Is the lighthouse's own cell lit?
- Is a wall cell lit, or does the beam stop just before it?
- Does a beam pass through another lighthouse?
- Can a diagonal beam pass between two walls that touch at a corner?
- Are there mirrors, or do the lighthouses rotate?
- What should the output look like, and how large are the grid and the lighthouse list?

**Brute force:** Walk every beam of every lighthouse one cell at a time, and add each cell to a set. Let $K$ be the total number of (lighthouse, direction) pairs and $R \times C$ the grid size. The walking time is $O(K \cdot \max(R, C))$, after reading the grid. This is fine for a few lighthouses. It repeats work when many beams share a path.

**Optimal approach:** Remember each (row, column, direction) state that a beam has passed. The future of a beam depends only on that state, because the walls do not change. So when a beam reaches a state that is already stored, every cell after it is already marked, and the walk can stop. There are at most $8RC$ states.

**Why it is optimal:** Each state is expanded once, so the walking costs $O(K + RC)$ in total. Reading and checking the input also costs $O(K + RC)$. In the worst case the input holds $K$ entries and the output holds $RC$ cells. Every entry may light a new cell, so a correct program must read it, and it must write every lit cell. It therefore needs $\Omega(K + RC)$ time there. The output must be sorted. The code keeps one flag per cell and reads the flags in row order, so it needs no comparison sort.

**Complexity:** The time is $O(RC + K)$, including the sorted output. The space is $O(RC + K)$, with at most eight states per cell.

**Variants:**

- **Reflection:** The state stays the same. After entering a mirror cell, replace the direction. With row step $dr$ and column step $dc$, `/` gives $(-dc, -dr)$ and `\` gives $(dc, dr)$. The stored states now also stop loops.
- **Cycles:** A square of four mirrors can send a beam back into its own path. Storing cells alone is wrong, because two beams may cross one cell in different directions. Storing (cell, direction) is correct.
- **Merging:** Two lighthouses can put beams on the same path. The second beam stops at the first shared state.
- **Rotation:** A quarter turn moves two places clockwise in the list of eight directions. The pattern repeats every four steps, so `first_time_lit` tries times 0 to 3 only.

**Follow-ups:**

1. **Direction encoding:** "I will use eight names that map to row and column steps. A different encoding only changes that table."
2. **Own cell:** "I light it. If you want it dark unless another beam reaches it, I remove the line that adds the source and mark only cells that a beam enters."
3. **Walls:** "The wall is not lit. If lit walls are wanted, I add the wall cell before I stop."
4. **Reflection:** "I change the direction at a mirror and keep the stored states, so loops end."
5. **Rotation:** "The time phase is the time modulo four. Each phase is one static problem. If a path search moved through the grid while beams turned, its state would be (row, column, time mod 4)."
6. **Very many lighthouses:** "The stored states already cap the walking at $8RC$. Another option is one sweep per direction. The sweep carries a lit flag forward, sets it at a source and clears it at a wall. Lines are independent, so they can run in parallel."
7. **Changing walls:** "A wall change affects only the row, the column and the two diagonals through that cell. I would recompute those lines in both senses. A cell can be lit along several lines, so I would store a count per cell."
8. **Huge sparse grid:** "I would return segments. For each row, column and diagonal I keep a sorted list of wall positions. A binary search finds the end of each beam. I then merge overlapping segments on each line. Counting cells that lie on several lines needs extra care at the crossings."

**Pitfalls:**

- A negative row or column silently reads from the end of a Python list. Check the bounds before you index.
- A visited set of cells only will cut off a beam that crosses another beam.
- Passing the string `"SE"` as a list of directions would read as `S` and `E`. The code rejects a plain string.
- With mirrors, a walk with no stored states and no step limit can loop forever.
- A mirror cell is lit before the direction changes.
- Rotation must turn every beam from its original direction. Do not overwrite the input.

**How to say it in the interview:**

1. "Let me fix the rules first: directions, own cell, walls, corners, and whether beams reflect or rotate."
2. "The simple method walks each beam cell by cell. It costs the number of beams times the grid's longer side."
3. "Beams can share paths. I will store (cell, direction) and stop when I meet a stored one."
4. "That gives linear time in the grid size plus the number of lighthouse entries."
5. "I will code it with a table of direction steps, then test walls, edges and crossing beams."
6. "If you add mirrors, only the direction update changes, and the same stored states stop loops."
