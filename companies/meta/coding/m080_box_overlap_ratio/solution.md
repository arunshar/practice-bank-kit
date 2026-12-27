# m080 solution: Intersection over union of two boxes

Only the title was available, so this solution answers the standard form of the problem. The variants and follow-ups are ours.

**Clarifying questions:**

- Are the boxes given as two corners, or as a center with a width and a height?
- Are the far edges continuous coordinates, or are they pixel indices that belong to the box?
- Can I assume that $x_1 \le x_2$ and $y_1 \le y_2$, or should I raise an error?
- What should I return when both boxes have zero area? I would return 0.
- Do boxes that only touch count as overlapping? With continuous coordinates the shared area is 0, so the IoU is 0.

**Brute force:** With integer coordinates, list the unit cells of each box and compare the two sets. The time and the memory are $O(A_1 + A_2)$, where $A_1$ and $A_2$ are the two areas. This works only on a grid, and it is slow for large boxes. The tests use it as an independent check.

**Optimal approach:** The key insight is that the two axes are independent. A point lies in both boxes exactly when its x value lies in both x ranges and its y value lies in both y ranges. The shared region is therefore a rectangle, and each of its sides is the overlap of two intervals.

1. The shared range starts at the larger of the two starts and ends at the smaller of the two ends.
2. The shared width is $w = \max(0, \min(x_2, x_2') - \max(x_1, x_1'))$. The height $h$ has the same form.
3. The intersection is $I = w h$.
4. The union is $U = A_1 + A_2 - I$, because the sum of the areas counts the shared part twice.
5. The answer is $I / U$, or 0 when $U = 0$.

**Why it is optimal:** The method uses a fixed number of operations, so it runs in constant time, and no method can improve on that order of growth. It also cannot skip an input. For boxes `(0, 0, 2, 2)` and `(1, 1, 3, 3)`, moving any one of the eight coordinates outward by 1 changes the IoU from 1/7, so all eight must be read.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `box_iou`, `box_iou_center`, `box_iou_pixels`, `generalized_iou` | $O(1)$ | $O(1)$ |
| `iou_matrix` with $m$ rows and $n$ columns | $O(mn)$ | $O(mn)$ for the output |
| `filter_detections` with $n$ boxes and $k$ kept | $O(n \log n + nk)$ | $O(n)$ |

These counts treat each arithmetic operation as constant time.

**Variants:**

- **Center format:** Convert to corners with $x_1 = c_x - w/2$ and $x_2 = c_x + w/2$, then apply the base formula. Subtracting the full width without doubling the center is a common mistake. The code scales both boxes by 2 and uses $2c_x - w$ and $2c_x + w$. The IoU does not change, and integer boxes stay exact.
- **Inclusive pixels:** Every side length gains 1, so a box from 3 to 3 is one pixel wide. The gain applies to both areas and to the shared sides, and it goes inside the clamp at 0.
- **All pairs:** Apply the formula to each pair. The output has $mn$ entries, so $\Omega(mn)$ time is needed to write it.
- **Score for separated boxes:** This is generalized IoU (GIoU). It subtracts the empty fraction of the enclosing box. The score is 1 for identical boxes with positive area, and it moves toward $-1$ as the boxes move far apart.

**Follow-ups:**

1. **Filtering detections:** This is greedy non-maximum suppression. Sort by score, then compare each box with the kept boxes only. A dropped box must not drop another box. The worst case is $O(n^2)$ when most boxes are kept. In practice, run it separately for each class, and first discard boxes with low scores.
2. **Speed for many boxes:** Use array broadcasting. Reshape the rows to $(m, 1, 4)$ and the columns to $(1, n, 4)$, so one expression computes all pairs. The work is still $O(mn)$, but it runs in compiled code. If memory is tight, process the rows in chunks. If few pairs overlap, a grid or an R-tree finds candidate pairs and skips most of the others.
3. **Three dimensions:** Add a depth overlap with the same clamp, and use volumes in place of areas. The formula for the union does not change. In $d$ dimensions the cost is $O(d)$ per pair.
4. **Rotated boxes:** The axes are no longer independent, so the interval formula fails. The intersection of two convex shapes is convex. Clip one rectangle by the four edges of the other with the Sutherland-Hodgman method, then compute the area with the shoelace formula. The union formula stays the same.
5. **Training loss:** The IoU is 0 for every pair of separated boxes, so the loss $1 - \text{IoU}$ is flat there and its gradient is 0. GIoU still changes with the gap. Distance IoU adds a penalty on the distance between centers. A smooth L1 loss on the coordinates is another common choice.
6. **Numeric problems:** Areas of 32-bit coordinates can overflow 32 bits, so use 64-bit integers or floats for the products. In low-precision floats, tiny boxes can round to area 0, so guard the division. Many libraries add a small epsilon to the union, which slightly changes the result. Coordinates that are large compared with the box size lose precision when they are subtracted.

**Pitfalls:**

- Clamping only the product is wrong. Boxes `(0, 0, 1, 1)` and `(2, 2, 3, 3)` have side overlaps of $-1$ and $-1$, and their product is $+1$.
- Forgetting to subtract the intersection from the sum of the areas gives 1/2 for identical boxes.
- Two zero-area boxes cause a division by zero without a guard.
- Mixing the inclusive and continuous conventions gives small errors that are hard to notice.
- Exact equality tests on floats are fragile, so compare with a tolerance.
- The code limits every input number to $10^{150}$ in absolute value, so products and sums of areas stay finite in a 64-bit float.

**How to say it in the interview:**

1. "I will confirm the format first. I assume two corners, continuous coordinates and ordered corners."
2. "The shared region is a rectangle, because the x and y ranges overlap independently."
3. "Each side is the smaller end minus the larger start, clamped at zero. I clamp each side before I multiply."
4. "The union is the sum of the areas minus the intersection. I return 0 if the union is 0."
5. "I will test partial overlap, identical boxes, a diagonal gap, a shared edge, containment and a point."
6. "This is constant time. For many boxes I would use broadcasting, and the next step is usually non-maximum suppression."
