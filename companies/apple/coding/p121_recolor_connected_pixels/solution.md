# p121: Recolor the connected area around one pixel

**Clarifying questions:**

- Do corner touches connect two pixels, or only shared sides? Only shared sides.
- Should I change the image in place or return a copy? The source does not say. I change it in place and return it.
- What happens when the new color equals the start color? Nothing changes, as example 2 shows.
- Can the start be outside the image? The limits rule it out, and the code raises `ValueError`.
- How large can the image get? The answer decides whether recursion is safe.

**Brute force:** Keep a table of pixels that belong to the area, and begin with the start pixel. Sweep the whole image again and again. In each sweep, add every pixel that has the original color and a neighbor in the table. Stop when a sweep adds nothing. Every sweep except the last adds at least one pixel, so an area of $k$ pixels needs at most $k$ sweeps. The time is $O(k \cdot m \cdot n)$, and the table takes $O(m \cdot n)$ memory.

**Optimal approach:** Treat each pixel as a graph node with an edge to each side neighbor of the same color. The task is to visit one connected component. This well-known task is called flood fill, and a depth-first search with an explicit stack solves it.

1. Save the original color of the start pixel. Return at once when it equals the new color.
2. Recolor the start pixel and push it on the stack.
3. Pop a pixel and look at its four neighbors. Recolor and push each neighbor that is inside the image and still has the original color.
4. Stop when the stack is empty.

The key insight is that recoloring a pixel also marks it as visited. A recolored pixel no longer has the original color, so the search cannot take it again and needs no separate visited table. This works only when the two colors differ, and step 1 guarantees that.

**Why it is correct:** The search recolors only pixels that it reached through steps over pixels of the original color, so every recolored pixel belongs to the area. Now take any pixel of the area and a valid path to it from the start. The first pixel of that path is pushed. When a path pixel is popped, the next path pixel is either recolored already or gets recolored and pushed then. By induction the whole path is recolored.

**Why it is optimal:** Let the area have $k$ pixels, and let the new color differ from the original one. Then $k$ pixels change, so any in-place method must write at least $k$ values. The search takes $O(k)$ steps, so no in-place method beats it by more than a constant factor. The check that all rows have equal length adds $O(m)$ time. It can go when the caller guarantees a rectangle.

**Complexity:** Each area pixel is pushed and popped once, and each pop looks at four neighbors. The search takes $O(k)$ time and the row check takes $O(m)$, so the total is at most $O(m \cdot n)$. The stack holds at most $k$ pixels, so the extra memory is $O(k)$ in the worst case.

**Variants:**

1. **Corner steps:** Use eight neighbor steps in place of four. My version shares a helper with the other variants. That helper keeps a set of visited pixels, so the bounds $O(k)$ for time and memory are expected bounds, plus the $O(m)$ row check.
2. **Tolerance:** Compare each pixel with the saved color of the start pixel. The new color can fall inside the tolerance, so a recolored pixel could still look unvisited. The code therefore collects the area in a visited set first and recolors afterwards. The expected time is $O(m + k)$ and the memory is $O(k)$.
3. **Preview:** Run the search with a visited set and leave the image alone. Sorting the result adds $O(k \log k)$ time.

**Follow-ups:**

1. **Recursion:** The recursive version can go one level deeper for each pixel on its current path. I ran a simple recursive version on a 50 by 50 image of one color, and it reached a depth of 2500. Python's default limit is 1000, so it fails even inside the source's limits. The explicit stack avoids this.
2. **Visiting order:** Depth-first and breadth-first search visit the same pixels, and both take $O(k)$ time. A queue visits them in order of distance from the start, which matters only if the caller wants an animation or distances. I use a list as a stack, because `pop()` from the end takes constant time.
3. **Less working memory:** I use a scanline fill. It pops one pixel, recolors the full horizontal run around it, and pushes one pixel for each matching run that touches it in the rows above and below. A wide open area then needs about one entry per run in place of one per pixel. The worst case is still $O(k)$, for example when the row below a full row alternates between two colors.
4. **Undo:** I store the original color and the list of changed pixels for each call, and I write the color back on undo. A list of horizontal runs is shorter than a list of pixels. With a tolerance, the pixels can have different original colors, so I store one color per run of equal values.
5. **Larger than memory:** I split the image into tiles on disk. I fill inside one loaded tile and keep a list of border pixels to continue from for each neighbor tile. A tile may be loaded more than once, because the area can enter it from several sides. Handling all waiting border pixels of a tile together cuts the number of loads.
6. **Many large areas:** I label the connected areas once and store one color per area in a disjoint-set structure. A call then changes one color value and merges neighbor areas that now have the same color. The cost depends on the number of neighbor areas and no longer on the number of pixels. This works while only this operation changes the image. A brush can split an area, and then the labels need repair.
7. **Testing:** I start with one pixel, one row, one column, a corner touch, the same color, and a start on each edge. Then I compare random small images with the sweep method. An image of one color at the largest size exposes recursion problems.

**Pitfalls:**

- Without the early return for equal colors, this search never ends once the area has two or more pixels.
- Marking a pixel at the pop, and not at the push, lets the same pixel enter the stack several times.
- Reading the original color after recoloring the start pixel compares against the wrong color.
- A negative index does not fail in Python. It reads from the other end, so the fill would wrap around the image.
- Building a test image with `[[1] * n] * m` makes all rows the same list, and one write then changes every row.

**How to say it in the interview:**

1. "I will confirm the rules. Only shared sides connect, I change the grid in place, and the same color means no change."
2. "This is a search over one connected component."
3. "I use a stack. Recoloring a pixel also marks it as visited, so I need no extra table. That is why I return early when the colors match."
4. "I choose an explicit stack, because a 50 by 50 area has 2500 pixels and Python stops at about 1000 nested calls."
5. "I trace the three by three example by hand and check that the corner pixel keeps its color."
6. "Time and extra memory are linear in the recolored area, plus the row check."

Entry p003 in this bank uses the same search to count all connected areas of a grid.
