# a116 solution: All pairwise intersection points of line segments

**Clarifying questions:**

1. Do endpoints belong to the segment, so that a touch counts? I assume yes.
2. What should I return when two segments overlap along a stretch? I leave the pair out of the point list and report the stretch separately.
3. If three segments meet at one point, do you want the point once or once per pair? I return it once.
4. Can a segment be vertical or have zero length? I support both.
5. Are the coordinates integers or floats, and do you need exact answers?
6. How many segments are there, and how many intersections do you expect? The answer decides whether checking every pair is good enough.

**Brute force:** Check all $n(n-1)/2$ pairs, with constant work for each pair. This takes $O(n^2)$ time. It is also the answer I would code in a 30 minute round, because the pair test holds most of the difficulty.

**Optimal approach:** The work splits into one careful pair test and one loop.

Write the first segment as $p + t\,r$ and the second as $q + u\,s$, where $t$ and $u$ run from 0 to 1. Let $\times$ be the 2D cross product, $a \times b = a_x b_y - a_y b_x$. Setting the two forms equal and crossing both sides with $s$ or $r$ gives

$$t = \frac{(q-p) \times s}{r \times s}, \qquad u = \frac{(q-p) \times r}{r \times s}.$$

- **If $r \times s \ne 0$:** The two lines cross exactly once. The segments meet when both $t$ and $u$ lie in $[0, 1]$, and the point is $p + t\,r$.
- **If $r \times s = 0$:** The directions are parallel, or one segment has zero length. If $(q-p) \times r$ or $(q-p) \times s$ is nonzero, the segments do not meet.
- **Otherwise both lie on one line:** Sorting points by $(x, y)$ gives their order along the line. The answer is the overlap of two intervals. Its low end is the larger start, and its high end is the smaller end. The overlap can be empty, one point or a stretch.

The key insight is that this form needs no slope, so a vertical segment is not a special case. The last branch also covers zero-length segments, as long as it checks both cross products.

`intersection_points` runs this test on each pair, collects the points in a set and sorts them.

**Why it is optimal:** Take $n$ segments in which every pair crosses and no three share a point. Long pieces of $n$ lines in general position have this property. The answer then holds $n(n-1)/2$ points, so any algorithm needs $\Omega(n^2)$ time just to write it. The pair loop matches this up to the final sort, and a caller who does not need sorted output can skip that sort. The worst case hides an important case, though. When few segments meet, the first follow-up does far less work.

**Complexity:** Let $n$ be the number of segments and $K$ the number of pairs that meet. Arithmetic on one coordinate counts as one step.

| Function | Time | Space |
|---|---|---|
| `Segment.intersection` | $O(1)$ | $O(1)$ |
| `intersection_details` | $O(n^2)$ | $O(n + K)$ for the input copy and the output |
| `intersection_points` | $O(n^2 + K \log K)$ | $O(n + K)$ |
| `intersection_points_sparse` | $O((n + k) \log n)$ comparisons for $k$ distinct meeting points, plus list shifts | $O(n + k)$ |

The points go through a set, so the $O(n^2)$ entries assume normal hashing. The shifts in the last row come from the Python list that holds the active segments. One insertion can move $O(n)$ references. A balanced search tree removes that cost and gives $O((n + k) \log n)$ time in total.

**Variants:**

1. **Which pairs meet:** `intersection_details` keeps the positions $i < j$. It can return $n(n-1)/2$ rows even when there is only one distinct point, for example when all segments pass through the origin.
2. **Overlaps:** `Segment.intersection` returns a `Segment` with `start < end`. The caller can tell the three results apart by type.

**Follow-ups:**

1. **Many segments, few intersections:** I use the Bentley–Ottmann sweep, which is `intersection_points_sparse`. A vertical line moves from left to right and stops at events. An event is an endpoint or a crossing found so far.
   - **Key fact:** Just before two segments cross, they are next to each other in the bottom-to-top order. So it is enough to test pairs when they become neighbours.
   - **At each event:** I find the active segments that contain the point and add those that start there. If there are at least two, the point is an answer. I remove those that end there and put the rest back in order of slope. Then I test the two new outer neighbour pairs.
   - **Overlaps:** Collinear overlaps would break the ordering. I first join touching segments on each line and record the end-to-end touches that the join would hide. Joining does not lose a crossing, because a point lies in the joined piece exactly when it lies in one of the parts.
   - **Exactness:** The order of the active list must stay correct, so this method depends on exact comparisons much more than the pair loop does.
   - **Lower bound:** In the algebraic decision tree model, deciding whether $n$ numbers are distinct needs $\Omega(n \log n)$ steps. Turn each number $x_i$ into the zero-length segment at $(x_i, 0)$. Some point is reported exactly when two numbers are equal, so this problem needs $\Omega(n \log n)$ steps too. Writing the answer adds $\Omega(k)$. The sweep takes $O((n+k)\log n)$, so it does not meet this bound when $k$ is large. Chazelle and Edelsbrunner published an $O(n \log n + K)$ algorithm, which I would mention and not code.
   - **Simpler middle step:** Sort by smallest x and compare only pairs whose x ranges overlap. A uniform grid or an R-tree gives a similar filter. These are easier to write, but the worst case is still $O(n^2)$ even with no intersections.
   - **Measured here:** I ran both functions once on 2,000 random segments. Each start was in a square of side 100,000, and each end was at most 800 away in x and in y. There were 50 intersection points. The sweep took 0.15 seconds and the pair loop took 11.65 seconds on one laptop. The results were identical.
2. **Precision:** The input decides the method.
   - **Yes or no only:** With integer input, the signs of cross products answer whether two segments meet, plus a range check when points lie on one line. No division is needed. In a fixed-width language, a cross product of differences needs a little more than twice the bits of a coordinate, so 32-bit input can overflow 64-bit integers near the limits.
   - **Exact points:** The crossing of integer segments is a rational number, so `Fraction` stores it exactly. This also makes duplicate removal safe. The cost is speed, because each operation handles big integers and a gcd.
   - **Floats:** Floats are fine for drawing or for noisy measurements. Nearly parallel lines make $r \times s$ tiny, and the computed point can then be far off. The same crossing found from two pairs may also differ in the last bits, so a set would keep it twice.
   - **Tolerance:** A fixed tolerance such as $10^{-9}$ has no meaning without a scale. Compare $|r \times s|$ with $\varepsilon |r||s|$ instead. Closeness within a tolerance is also not transitive, so merging near points needs a stated rule, such as snapping to a grid.
   - **Production middle ground:** Compute the sign in floats with an error bound, and use exact arithmetic only when the result is inside the bound.
3. **Class design:** `Point` is an immutable value that can be hashed and sorted, so it works in sets and as a dictionary key. `Segment` owns the pair test because the test needs only its own endpoints. The pair loop is a plain function, because it belongs to the collection. For circles or rays I would add a `Shape` interface with a bounding box. A table keyed by the pair of types would choose the intersection function, so no class needs to know every other class.
4. **Segments that arrive one at a time:** Checking a new segment against all earlier ones costs $O(n)$ each time. I would keep the bounding boxes in an R-tree or a grid and run the exact test only on boxes that overlap. The sweep does not fit here, because it needs all endpoints in advance.
5. **Testing:** I list the touching cases by hand: a corner, a T shape, end to end, overlap, containment, identical and zero length. Then I run random segments on a tiny grid, which creates many ties, and compare with a separate method. The tests here solve the two line equations with Cramer's rule for that check. Swapping endpoints or reordering the list must not change the answer.

**Pitfalls:**

- Slopes divide by zero on vertical segments. Cross products avoid this.
- Checking only $t$ finds points that lie on the first segment and outside the second.
- A zero $r \times s$ does not prove that the lines are parallel, because a zero-length segment also gives zero.
- With a zero-length $r$, the test $(q-p) \times r = 0$ passes for every $q$. The test against $s$ is needed too.
- Collinear segments that touch at one end share exactly one point. Code that drops all parallel pairs misses it.
- Integer division in Python (`//`) rounds the crossing point. `Fraction` or true division is needed.
- In the sweep, a crossing can be found more than once, so the queue must hold each event point once.

**How to say it in the interview:**

1. "I will treat segments as closed, return each point once, and report overlaps separately. Is that what you want?"
2. "I will write an immutable `Point` and a `Segment` with an `intersection` method. The method returns nothing, a point or a segment."
3. "I write both segments with a parameter from 0 to 1 and solve with cross products. If the cross product of the directions is zero, I handle the collinear case as interval overlap."
4. "Then I check every pair. That is $O(n^2)$, and the output can be that large, so the worst case cannot be better."
5. "I use exact fractions, so equal points compare equal. With floats I would need a tolerance that scales with the lengths."
6. "I will dry-run an X, a T and an overlap. If the segments are many and rarely meet, I would move to a sweep line with $O((n + k) \log n)$ time."
