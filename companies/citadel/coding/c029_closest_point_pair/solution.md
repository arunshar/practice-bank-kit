# Solution for c029: Closest two points in a plane

The candidate used divide and conquer, and so does the solution on the source page. The code here follows that method. The variants, the C++ version and all follow-ups are mine. Both source examples are correct. The report also cites the number of a practice problem, but that number belongs to a different problem, so ignore it.

**Clarifying questions:**

- Does "different points" mean different positions in the list, so that equal coordinates give 0? The source says yes.
- Do you want the squared distance as an exact integer? The source says yes.
- How large can `n` and the coordinates be? The limits are 200,000 points and $10^9$ in absolute value.
- Do you also need the pair itself, and is any tied pair fine? I return only the value unless asked.
- Can I assume at least two points? I raise an error for fewer.

**Brute force:** Compare every pair and keep the smallest squared distance. This takes $O(n^2)$ time and $O(1)$ extra memory. For 200,000 points it means about $2 \times 10^{10}$ pairs, which is too slow.

**Optimal approach:** The key insight is that the two halves of the problem limit the work between them. Suppose you know the best distance inside the left half and inside the right half. Call the smaller one $\delta$. A better pair must cross the split line, so both of its points lie closer than $\delta$ to that line. The points on each side are already at least $\delta$ apart, so they cannot crowd together near the line. Each point therefore has only a few partners to check.

1. Sort the points by `x`.
2. Split the sorted list at its middle position and solve each half. Solve ranges of two or three points directly.
3. Let each call also return its points sorted by `y`. Merge the two sorted halves as in merge sort.
4. Walk through the merged list and keep the points whose squared `x` offset from the split line is below the best squared distance. This list is called the strip, and it is already in `y` order.
5. Compare each strip point with the points after it. Stop as soon as the squared `y` gap reaches the best squared distance.

**Trace of the first example:** The sorted points are (0, 0), (1, 1), (3, 4), (10, 10). The left half gives 2 and the right half gives 85, so the best value is 2. The split line is at $x = 3$. Only (3, 4) has a squared offset below 2, so the strip has one point and the answer stays 2.

**Why it is optimal:**

- **Correctness:** Every pair lies in the left half, lies in the right half, or crosses the split. The two calls cover the first two cases. A crossing pair that beats $\delta$ has both offsets from the line below $\delta$ and a `y` gap below $\delta$, so the scan compares it. The best value only shrinks during the scan, and the same argument holds for each smaller value.
- **Few partners per point:** Take a strip point at height $y$ and assume $\delta > 0$. Its possible partners lie in a box of width $2\delta$ and height $\delta$ above it. Cut the box into eight squares of side $\delta/2$, with four on each side of the line. Two points in one square are at most $\delta/\sqrt{2}$ apart, which is less than $\delta$. Two points of the same half cannot be that close, so each square holds at most one point of its half. The box holds at most eight points, so each point has at most seven partners after it.
- **Zero distance:** When $\delta = 0$, no squared offset is below 0, so the strip is empty.
- **Lower bound:** Finding whether a list of numbers has a repeat is called element distinctness. Place each number $a$ at the point $(a, 0)$, and the answer is 0 exactly when a repeat exists. Element distinctness needs $\Omega(n \log n)$ steps in the algebraic decision tree model, which is a known theorem that I use without proof. That model allows arithmetic and comparisons, but it does not allow rounding or hashing. Follow-up 4 shows what those operations change.

**Complexity:** The sort takes $O(n \log n)$. The recursion satisfies $T(n) = 2T(n/2) + O(n)$, so it also takes $O(n \log n)$. The extra memory is $O(n)$, because the merged lists that exist at one time have sizes that shrink geometrically. The recursion nests fewer than 20 calls for 200,000 points. On my machine the Python code took between 1 and 2 seconds for 200,000 random points.

**Variants:**

- **Full program:** `answer_from_text` reads all tokens, checks the count and calls the same function. Running `solution.py` as a script reads standard input.
- **Report the pair:** Attach the original position to each point before sorting. Carry the triple (squared distance, one position, the other position) as the best value. The cost does not change.
- **C++ version:** I compiled this function with `c++ -std=c++17 -Wall -Wextra`. It matched a brute force on 20,000 small random inputs and gave $8 \times 10^{18}$ for the two extreme corners.

```cpp
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <vector>

struct Point { std::int64_t x, y; };

static bool byY(const Point& a, const Point& b) { return a.y < b.y; }

// Returns the best squared distance in p[lo, hi) and leaves that range sorted by y.
static std::int64_t solve(std::vector<Point>& p, std::vector<Point>& buf,
                          std::size_t lo, std::size_t hi) {
    if (hi - lo < 2) return std::numeric_limits<std::int64_t>::max();
    const std::size_t mid = lo + (hi - lo) / 2;
    const std::int64_t splitX = p[mid].x;  // Read this before the range is reordered.
    std::int64_t best = std::min(solve(p, buf, lo, mid), solve(p, buf, mid, hi));

    std::merge(p.begin() + lo, p.begin() + mid, p.begin() + mid, p.begin() + hi,
               buf.begin() + lo, byY);
    std::copy(buf.begin() + lo, buf.begin() + hi, p.begin() + lo);

    std::size_t stripEnd = lo;  // buf[lo, stripEnd) now holds the strip.
    for (std::size_t i = lo; i < hi; ++i) {
        const std::int64_t offset = p[i].x - splitX;
        if (offset * offset >= best) continue;
        for (std::size_t j = stripEnd; j > lo; --j) {
            const std::int64_t dy = p[i].y - buf[j - 1].y;
            if (dy * dy >= best) break;
            const std::int64_t dx = p[i].x - buf[j - 1].x;
            best = std::min(best, dx * dx + dy * dy);
        }
        buf[stripEnd++] = p[i];
    }
    return best;
}

// The input needs at least two points.
std::int64_t smallestSquaredDistance(std::vector<Point> p) {
    std::sort(p.begin(), p.end(),
              [](const Point& a, const Point& b) { return a.x < b.x; });
    std::vector<Point> buf(p.size());
    return solve(p, buf, 0, p.size());
}
```

**Follow-ups:**

1. **All points share one `x`:** The strip then holds every point, and this is the worst case for its size. The box argument limits the partners of each strip point to seven, whatever the strip size is. The scan is therefore $O(n)$ per level, and the total stays $O(n \log n)$. The split uses the middle position in the sorted list, so both halves keep equal sizes even when every `x` is equal.
2. **Many equal points:** If one half holds two equal points, its best value is 0 and the strip is empty. If neither half does, a location can appear at most twice in the strip, once from each half. The eight-square bound already covers that case. Equal points never cost extra time.
3. **C++ integer type:** Use a signed 64-bit integer for the coordinates and the products. The largest coordinate gap is $2 \times 10^9$, which already exceeds a signed 32-bit integer. The largest squared distance is $2 \times (2 \times 10^9)^2 = 8 \times 10^{18}$. The 64-bit limit is about $9.22 \times 10^{18}$, so the value fits with little room left. Convert before you subtract if the input arrives in 32-bit integers.
4. **Faster than $O(n \log n)$:** It is possible in expected time if rounding and hashing are allowed. Shuffle the points and add them one at a time to a hash grid whose cell side equals the current best distance. A closer earlier point must lie in the 3 by 3 block of cells around the new point, and each cell holds at most four points. When the best distance shrinks, rebuild the grid. The point at step $i$ lowers the minimum with probability at most $2/i$, and a rebuild costs $O(i)$. Each step therefore costs $O(1)$ in expectation, and the total is $O(n)$ expected. Stop when the best distance reaches 0. With integers, round the cell side up to a whole number, which keeps a constant bound per cell.
5. **Points arrive one at a time:** Use the same grid without the shuffle. An arrival costs expected $O(1)$ until the best distance shrinks, and then a rebuild costs $O(i)$. An unlucky order can shrink it at every step and cost $O(n^2)$ in total. To avoid most rebuilds, use a cell side that is a power of two and rebuild only when the best distance falls below half of it. With coordinates up to $10^9$ that allows about 32 rebuilds, because the distance ranges from about $2.8 \times 10^9$ down to 1. The number of points per cell stays bounded by a constant. Deletions are harder, because the removed point may belong to the best pair.
6. **Three coordinates:** The split and the merge still work, but the strip becomes a slab. Sorting the slab by one coordinate no longer limits the partners to a constant, because many points can share that coordinate. The simple fix is the hash grid of follow-up 4 with 27 neighbor cells, which stays $O(n)$ expected. A deterministic $O(n \log n)$ method also exists. It solves the slab recursively in one dimension less and uses the fact that its points are sparse.
7. **Floating-point coordinates:** The algorithm is the same, and comparing squared distances still avoids the square root. The subtraction and the squares now round, so two nearly tied pairs may be ordered wrongly. The squares can also overflow or underflow for extreme values. Reject NaN first, because it breaks the sort. If prices or ticks sit behind the numbers, scale them to integers and keep exact arithmetic.

**Pitfalls:**

- Sorting the strip by `y` again at every level costs $O(n \log^2 n)$ in total. Merge the sorted halves to meet the required bound.
- Comparing an unsquared offset with a squared best value mixes units. Square both the `x` offset and the `y` gap.
- In C++, reading the split `x` after the recursive calls gives a wrong line when the calls reorder the array by `y`.
- A base case of one point needs an infinity value. Ranges of two or three points avoid it, because a range of four or more splits into halves of at least two.
- Removing duplicates before the search loses the answer 0.
- Sorting by `x` and stopping only on the `x` gap is not enough. It becomes quadratic when all points share one `x`.
- Python's `int()` accepts `1_0`, `+1` and non-ASCII digits, so the text reader checks each token first.

**How to say it in the interview:**

1. "I will treat points as different by position, so equal coordinates give 0. I will return the squared distance as an exact integer."
2. "Checking all pairs is quadratic, which is about 20 billion pairs at the limit. I need something close to a sort."
3. "I sort by x, split in the middle, and solve each half. Only a pair that crosses the line can still win, and both of its points are within delta of the line."
4. "Points in one half are at least delta apart. A box of two delta by delta holds at most eight points, so each point has at most seven partners to check."
5. "Each call returns its points sorted by y, so I merge in linear time. That gives n log n time and linear memory."
6. "I will test equal points, a vertical line, a crossing pair and the extreme corners. In C++ I would use 64-bit integers, because the largest value is 8 times 10 to the 18."
