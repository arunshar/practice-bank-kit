# w016: Count squares formed by line segments, solution

**Clarifying questions:**

- Must the squares be axis-aligned? They must be, because every side lies on a vertical or horizontal segment.
- Can lines run past the corners, and can other lines cross the inside? Both are allowed here.
- Can two pieces that touch or overlap form one side together? This bank says yes, and variant 3 says no.
- Do repeated segments add to the count? They do not, because each geometric square counts once.
- Do endpoints count as part of a segment? They do.
- How large are `n` and `m`, and is the picture dense or sparse?

**Brute force:** Choose two vertical segments and two horizontal segments, test the side lengths and the cover, and put each square in a set. This examines $O(n^2 m^2)$ groups. At 500 segments of each kind it is about $1.6 \cdot 10^{10}$ groups. It also misses sides that are built from several pieces unless you merge the pieces first.

A much better first version uses the intersection points. For each pair of points on one vertical line at distance $d$, look for the other side at $x + d$ and check the cover of all four sides. It tries $\sum_x k_x^2 / 2$ pairs, where $k_x$ is the number of points on line $x$. The source solution also tries $x - d$, so it needs a set to remove repeats. Looking only to the right finds each square once from its left side.

**Optimal approach:** This is the best approach I know for this bank, and it has three steps.

1. **Merge:** Group the segments by line and merge the intervals on each line. After this, a side is covered exactly when one merged piece contains it.
2. **Intersect:** Find the points where a vertical piece meets a horizontal piece. A sweep over x does this, as follow-up 1 explains.
3. **Pair along diagonals:** The bottom-left corner $(x, y)$ and the top-right corner $(x+d, y+d)$ have the same value of $x - y$. Group the points by that value.

The key insight is that each corner can check its own two sides without knowing the other corner. For each point, compute two numbers:

- $f$ is the largest x that a top-right corner may have. It is $x + \min(\text{reach up}, \text{reach right})$.
- $b$ is the smallest x that a bottom-left corner may have. It is $x - \min(\text{reach down}, \text{reach left})$.

Points $i$ and $j$ on one diagonal with $x_i < x_j$ form a square exactly when $x_j \le f_i$ and $x_i \ge b_j$. The first test covers the left and bottom sides. The second test covers the right and top sides. The other two corners need no lookup, because the covered sides pass through them.

It remains to count these pairs quickly. Walk along the diagonal in increasing x and keep a Fenwick tree (a structure for prefix sums with updates) over the indices of usable bottom-left corners. Before point $j$ is handled, remove each $i$ with $f_i < x_j$. Then count the usable indices whose x is at least $b_j$, and insert $j$.

Here is Example 3 on the diagonal $x - y = 0$.

| Point | $f$ | $b$ | Usable corners before it | Those with $x_i \ge b$ | Running total |
|---|---|---|---|---|---|
| (0, 0) | 2 | 0 | none | 0 | 0 |
| (1, 1) | 2 | 0 | x = 0 | 1 | 1 |
| (2, 2) | 2 | 0 | x = 0, 1 | 2 | 3 |

The diagonals $x - y = 1$ and $x - y = -1$ each add 1, so the answer is 5.

**Why it is optimal:** Any correct method must read all the segments in the worst case. If the four segments of Example 1 are the whole input, then changing any one of them can change the answer, and the same idea extends to an input with many separate squares. This gives a lower bound of $\Omega(n + m)$. The method here does not meet that bound, and I do not have a proof that its cost is the best possible.

It does beat every method that visits squares one at a time. A full grid of $N$ by $N$ lines holds $\sum_{s=1}^{N-1}(N-s)^2 = (N-1)N(2N-1)/6$ squares, which grows like $N^3/3$. The diagonal count takes $O(N^2 \log N)$ on that input.

**Complexity:** Let $P$ be the number of intersection points, with $P \le nm$.

- Merging and sorting take $O((n+m)\log(n+m))$.
- The sweep reports the points with $O((n+m)\log(n+m) + P)$ comparisons and copies. The code keeps the active rows in a sorted Python list, so each insert or delete also shifts up to $m$ entries. A balanced tree removes that $O(m^2)$ worst case, which is small for $m \le 500$.
- The reach values and the pair counting take $O(P \log(n+m))$ and $O(P \log P)$.
- The space is $O(n + m + P)$.

**Variants:**

1. **Detect squares:** Store the points as a count per y inside each column. For a query $(x, y)$, each stored point $(x, y')$ in the same column fixes the side length $|y' - y|$. The other side is at $x \pm |y' - y|$, and you multiply the three stored counts. An add takes $O(1)$ expected time, and a query takes time proportional to the number of distinct points in the column. This problem has no cover test, because points have no sides.
2. **Minimum area rectangle:** Visit the columns from left to right. For each pair of y values in a column, remember the last column that held the same pair. The nearest earlier column gives the smallest width for that pair. The time is $\sum_x c_x^2$ for columns with $c_x$ points, plus sorting, which is $O(p^2)$ for $p$ points in the worst case.
3. **One segment per side:** Use the raw intervals when you compute the reach. The reach up from $y$ is the largest top end among the segments on that line that contain $y$. A side fits in one segment exactly when this reach passes its far end. Sort by low end and keep a prefix maximum of the high ends, so one binary search answers the question. The reach down uses the mirror image. The pair counting does not change.
4. **List the squares:** For each bottom-left corner, walk forward on its diagonal until $x_j > f_i$, and keep each $j$ with $b_j \le x_i$. The cost is the number of pairs visited plus sorting the output. This short loop is also a good first version of the count.

**Follow-ups:**

1. **Faster matching:** The simple method tests every distinct x against every distinct y. That takes $O(nm)$ tests even when almost nothing crosses. A sweep line fixes this. Sort three kinds of events by x: a horizontal piece starts, a vertical piece asks, and a horizontal piece ends. At equal x, process them in that order so that touching ends still count. Keep the y values of the active horizontal pieces in sorted order. A vertical piece from `low` to `high` then reads one contiguous range of that order. The time becomes $O((n+m)\log(n+m) + P)$ with a balanced tree. An interval tree is the other option that the source names. It stores the x ranges of the horizontal pieces and finds the ones that contain a given x. It suits the case where the horizontal segments stay fixed and vertical queries arrive one by one. A plain interval tree checks only x, so the y range must still be filtered, and a query can visit many pieces that do not cross. The sweep does not have this problem.
2. **Dense input:** The number of squares is $499 \cdot 500 \cdot 999 / 6 = 41{,}541{,}750$. The diagonal count finds it without visiting each square, because one tree query counts many bottom-left corners at once. The loop from variant 4 does visit each one, which is slow in pure Python and fine in C++.
3. **Measured data:** Exact equality of floats fails here. I would first agree on a tolerance with the interviewer. Then I would cluster nearly equal x values and nearly equal y values, snap each cluster to one value, and close gaps smaller than the tolerance when merging. After snapping, I would store integer grid steps so that the hash lookups are exact again. Chains of close values are a risk, because simple clustering can join values that are far apart. Side lengths also need a tolerance, so an exact diagonal key can miss squares, and nearby diagonal keys must be checked too. Segments that are tilted by more than the tolerance need a general segment intersection method.
4. **Short on time:** I would write the merge step, the point set from the double loop, and the pair loop that looks only to the right. That is about 40 lines, and it is correct under the same rules. I would test the source example, a `#` with lines past the corners, a 3 by 3 grid with answer 5, a side with a gap, and a side made of two touching pieces. I would then describe the sweep and the diagonal count aloud.

**Pitfalls:**

- Four corner points are not enough. The sides between them can have gaps, as in Example 5.
- Endpoints can come in either order, so sort them before you merge.
- The merge test must be `low <= last_high`. The strict form `<` splits touching pieces, and `low <= last_high + 1` wrongly closes a gap between neighboring integers.
- The new end of a merged piece is the larger of the two ends, because a segment can be nested inside an earlier one.
- Looking both left and right finds each square twice. Look in one direction or remove repeats.
- A segment that ends at $x$ must still be active when a vertical line at $x$ asks.
- The cover test shown in the source rebuilds the list of interval starts on each call. Build it once per line, or the binary search saves nothing.
- Side lengths reach $2 \cdot 10^9$, which overflows a signed 32-bit integer in C++. Use 64-bit integers there.

**How to say it in the interview:**

1. "I will confirm the rules first. Touching pieces can form a side, each square counts once, and squares need a positive side." Draw a `#` and a side with a gap. Limit this step to about five minutes.
2. "I will merge the intervals on each line, so a side is covered when one merged piece contains it."
3. "Next I find the intersection points. For each pair on a vertical line, the side length is known, so the other side can only be at $x + d$. I check the cover of the four sides." State the cost and ask whether to code this version now.
4. Write the code in small functions: merge, covers, points and count. Run the source example and the gap example.
5. "To find intersections faster, I sweep over x and keep the active horizontal lines sorted by y. The cost then follows the number of real intersections."
6. "To avoid visiting each square, I pair bottom-left and top-right corners on the same diagonal. Each corner knows how far its own two sides reach, so the count becomes a range count with a Fenwick tree."
