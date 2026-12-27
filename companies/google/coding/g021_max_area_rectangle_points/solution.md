# g021 solution: Maximum-area rectangle from planar points

**Clarifying questions:**

- Are coordinates integers or floating point? Integers allow exact arithmetic, and floats need a tolerance.
- Can points repeat? I plan to remove duplicates.
- What should I return when no rectangle exists? I will return 0.
- Do rotated rectangles count, or only axis-aligned ones?
- How large is N? This decides whether O(N^2) memory for all pairs is acceptable.
- Do you want only the area, or also the four corners?

**Brute force:**

Try every set of four points and check whether some ordering forms a rectangle. This costs $O(N^4)$ time. A better warm-up fixes a corner $p$ and two other points $q$ and $r$. When $(q-p)\cdot(r-p)=0$, the angle at $p$ is a right angle, and the fourth corner must be $q+r-p$. A hash set checks that point in $O(1)$, so this version runs in $O(N^3)$ time and $O(N)$ space. The area is $|(q-p)\times(r-p)|$.

**Optimal approach:**

A quadrilateral is a rectangle exactly when its two diagonals have the same midpoint and the same length. The same midpoint makes it a parallelogram, and equal diagonals make that parallelogram a rectangle.

1. Remove duplicate points.
2. For every pair of points, compute the key $(x_1+x_2,\ y_1+y_2,\ dx^2+dy^2)$. Using the sum of coordinates avoids dividing by 2, so the key stays an integer.
3. Put each pair in a hash map bucket under its key. Any two pairs in one bucket are the two diagonals of one rectangle.
4. For two diagonal vectors $d_1$ and $d_2$, the rectangle area is $|d_1 \times d_2| / 2$. This is exact in integers.
5. Inside one bucket every diagonal has the same length $L$, so the area equals $\frac{L^2}{2}|\sin\theta|$. Here $\theta$ is the angle between the diagonals. The best partner for a diagonal is the one closest to perpendicular to it.
6. Fold every diagonal direction into the angle range $[0,\pi)$ and sort the bucket by angle with cross-product comparisons. For each diagonal, binary search for its perpendicular direction. Only the two neighbours of that search position can be the best partner, because $|\sin|$ shrinks as the angle moves away from 90 degrees. Check both neighbours and keep the largest cross product.

A bucket of size $k$ costs $O(k \log k)$ in place of $O(k^2)$.

**Why it is optimal:**

There are $\binom{N}{2}$ pairs, and any pair can be a diagonal of the answer, so a method built on diagonals must look at every pair. That gives an $\Omega(N^2)$ cost for this family of methods. I do not know a proven lower bound for the problem itself. The number of rectangles can also be at least on the order of $N^2$, for example on a $\sqrt N \times \sqrt N$ grid, where the axis-aligned rectangles alone number $\binom{\sqrt N}{2}^2$. The sort-and-search step keeps the total at $O(N^2 \log N)$ even when one bucket holds very many diagonals. The plain pairwise scan inside buckets can be slower when buckets get large, such as many points on one circle.

**Complexity:**

Time is $O(N^2 \log N)$. Building the buckets is $O(N^2)$, and sorting plus binary search inside buckets adds the log factor. Space is $O(N^2)$ for the buckets.

**Variants:**

- **Minimum area:** Use the same buckets. The smallest $|\sin\theta|$ comes from directions that are next to each other in sorted angle order, including the wrap from the last direction to the first. A linear pass over the sorted bucket finds it, so the cost stays $O(N^2 \log N)$. The function is `min_area_rectangle`.
- **Axis-aligned only:** Group points by x. For each column, look at every pair $(y_{low}, y_{high})$ and store the first x where that pair appeared. When the pair shows up again at a later column, the width is the current x minus the first x, and that is the widest choice for that pair. This runs in $O(N^2)$ time. The function is `max_area_axis_aligned`.
- **Count:** A bucket with $k$ diagonals holds $\binom{k}{2}$ rectangles. Sum over buckets in $O(N^2)$ time. The function is `count_rectangles`.
- **Return corners:** Keep the two diagonals $(a,b)$ and $(p,q)$ that produced the best area. The corners in cyclic order are $a, p, b, q$. The function is `max_area_rectangle_corners`.
- **Floating-point input:** Hashing on exact floats fails. Round the midpoint and length to a fixed grid of size $\varepsilon$ and also check the neighbouring grid cells, or scale the input to integers when it has a fixed number of decimals. The perpendicular test becomes $|u\cdot v| < \varepsilon$.

**Follow-ups:**

- **From cubic to better than cubic:** Start with the right-angle corner idea in $O(N^3)$. Then say that it enumerates each rectangle many times through corner choices. Switching from corners to diagonals means each rectangle comes from one pair of pairs. Bucketing by midpoint and length finds those pairs of pairs with a hash map. A plain double loop inside buckets is the usual answer and runs fast in practice. If the interviewer asks about the worst case, add the angle sort and binary search, which guarantees $O(N^2 \log N)$.

**Pitfalls:**

- Using the midpoint $(x_1+x_2)/2$ as a float key causes rounding errors. Use the coordinate sums.
- Bucketing by midpoint alone is wrong. Two pairs with the same midpoint but different lengths form a parallelogram that is not a rectangle.
- Computing side lengths with `sqrt` and then multiplying adds float error. The cross product of the diagonals divided by 2 is exact.
- Forgetting to remove duplicate points can create zero-length sides.
- Diagonals have no direction, so fold $v$ and $-v$ to the same direction before sorting.
- The binary search for the perpendicular direction must wrap around the circular order.
- Four collinear points never form a valid bucket match, because two distinct pairs with the same midpoint and length on one line cannot exist. The code still needs to return 0 when nothing matches.
- Very large coordinates are safe in Python. In a fixed-width language the cross product needs 64-bit or wider integers.

**How to say it in the interview:**

1. Confirm integer coordinates, duplicates, the empty answer, and whether rotation is allowed.
2. Give the $O(N^3)$ idea: fix a right-angle corner, then look up the fourth corner $q+r-p$ in a hash set.
3. State the key fact: a quadrilateral is a rectangle when its diagonals share a midpoint and a length. Bucket all pairs by $(x_1+x_2, y_1+y_2, \text{length}^2)$.
4. Explain that any two pairs in one bucket form a rectangle with area $|d_1 \times d_2|/2$, which is exact in integers.
5. Give the complexity as $O(N^2)$ pairs, and note that large buckets can hurt the plain double loop. Then offer the angle sort with a perpendicular binary search to guarantee $O(N^2 \log N)$.
6. Walk through the 45-degree square and an axis-aligned square to check the area formula, and mention the edge cases.
