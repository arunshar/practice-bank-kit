# b082: Largest rectangle in a histogram, solution

**Clarifying questions:**

- Is every bar 1 unit wide, and do the bars touch? The source states the width, and I assume that the bars touch.
- Can a height be zero or negative? I accept zero and raise `ValueError` for a negative height.
- What should I return for an empty array? I return 0.
- Do you want only the area, or also the position of the rectangle? The source signature returns one integer, so I return the area. Variant 1 returns the position.
- How large can the input be? The answer decides whether a quadratic solution is acceptable. In C++ or Java it also decides whether the area needs 64 bits.

**Brute force:** Fix the first bar of the rectangle, extend the last bar to the right, and keep the minimum height seen so far. Each pair of ends gives one area, which is the minimum height times the number of bars. The time is $O(n^2)$ and the extra space is $O(1)$. For $n = 100000$ this is about $5 \times 10^9$ pairs, which is too slow. `largest_rectangle_area_brute` holds this version. The source says that interviewers reward this first step, so say it and write it in a minute or two before you improve it.

**Optimal approach:** Look at a best rectangle with positive height. It must reach the top of the shortest bar it covers, because otherwise it could grow taller. It must also stop on each side at a shorter bar or at the end of the histogram, because otherwise it could grow wider. This gives the key insight: for each bar, find the widest rectangle that has exactly that bar's height, and take the best of these $n$ areas.

For bar $i$, the widest rectangle lies strictly between two bars. They are the nearest shorter bar on the left and the nearest shorter bar on the right. A stack finds both in one pass.

The stack holds the indices of open bars, which are bars whose rectangle could still grow to the right. Heights strictly increase from the bottom of the stack to the top. For each index `right`:

1. While the bar on top is at least as tall as the current bar, pop it. Its rectangle ends just before `right`.
2. The bar that is now on top is the nearest shorter bar on the left. The rectangle starts one position after it, or at index 0 if the stack is empty.
3. Multiply the popped height by `right - left`, and update the best area.
4. Push `right`.

After the last bar, I process a virtual bar of height 0. It pops every bar that is still open, so no separate cleanup loop is needed.

This is a trace of Example 1, `[3, 1, 4, 5, 4, 2]`. The stack column shows indices.

| `right` | Height | Popped rectangles (height x width = area) | Stack after the step | Best |
|---|---|---|---|---|
| 0 | 3 | none | 0 | 0 |
| 1 | 1 | 3 x 1 = 3 | 1 | 3 |
| 2 | 4 | none | 1, 2 | 3 |
| 3 | 5 | none | 1, 2, 3 | 3 |
| 4 | 4 | 5 x 1 = 5, then 4 x 2 = 8 | 1, 4 | 8 |
| 5 | 2 | 4 x 3 = 12 | 1, 5 | 12 |
| 6 | 0 (virtual) | 2 x 4 = 8, then 1 x 6 = 6 | 6 | 12 |

The source gives two more inputs to check by hand. This is the trace of Example 8, `[2, 1, 5, 6, 2, 3]`:

| `right` | Height | Popped rectangles (height x width = area) | Stack after the step | Best |
|---|---|---|---|---|
| 0 | 2 | none | 0 | 0 |
| 1 | 1 | 2 x 1 = 2 | 1 | 2 |
| 2 | 5 | none | 1, 2 | 2 |
| 3 | 6 | none | 1, 2, 3 | 2 |
| 4 | 2 | 6 x 1 = 6, then 5 x 2 = 10 | 1, 4 | 10 |
| 5 | 3 | none | 1, 4, 5 | 10 |
| 6 | 0 (virtual) | 3 x 1 = 3, then 2 x 4 = 8, then 1 x 6 = 6 | 6 | 10 |

Example 7, `[2, 1, 2]`, checks the width after a pop. The bar of height 1 is popped last, when `right` is 3 and the stack is empty. Its rectangle starts at index 0, so the width is 3 and the area is 3. If you start the rectangle at the popped index 1, you get a width of 2 and the wrong answer 2.

**Why it is optimal:** Take the input in which all $n$ bars have height 1, so the answer is $n$. Suppose a deterministic algorithm answers $n$ without reading bar $i$. If bar $i$ had height 0, the algorithm would see the same values and answer $n$ again, but the correct answer would be at most $n-1$. A correct algorithm must therefore read all $n$ bars on this input, so the worst-case time is $\Omega(n)$. The stack solution matches this bound.

**Complexity:** The time is $O(n)$. Each index is pushed once and popped at most once, so all runs of the `while` loop together do at most $n$ pops. The extra space is $O(n)$, and a strictly increasing array reaches it, because no bar is popped before the virtual bar arrives.

**Variants:** The source tells you to prepare the binary matrix. The other two are practice additions.

- **Report the rectangle:** Every rectangle of maximum positive area is as wide as possible for its height, so the stack produces all of them. I compare `(start, end)` when areas are equal, which gives the smallest start and then the smallest end. The time stays $O(n)$. For `[2, 1]` two rectangles have area 2, and the rule picks `(2, 0, 1, 2)`.
- **Bars with different widths:** The nearest shorter bars do not depend on the widths. I build prefix sums of the widths, so the width of bars `start` to `end - 1` is `edges[end] - edges[start]`. The time and space are $O(n)$.
- **Binary matrix (named by the source):** For each row, let `heights[c]` be the number of consecutive ones in column `c` that end at this row. Any rectangle of ones has a bottom row, and it is a rectangle in the histogram of that row. I update the heights in place and run the base solution once per row. For $R$ rows and $C$ columns, the time is $O(RC)$ and the extra space is $O(C)$.

**Follow-ups:** The interviewer in the report expects the points in answers 1 and 6. The others are likely questions with prepared answers.

1. **Why is a loop inside a loop linear?** I count work per bar and not per outer step. A bar enters the stack once, and after it is popped it never returns. The `while` loop therefore pops at most $n$ real bars over the whole run, and each outer step adds at most one failed check. One outer step can still cost $O(n)$, so $O(1)$ is an amortized cost per bar.
2. **What about equal heights?** I pop when the top is greater than or equal to the current bar. The first of two equal bars then closes too early, and its measured width can be too small. The last equal bar in the run is still right, because the popped equal bars no longer block it on the left. In Example 1, the first 4 gives area 8 and the second 4 gives area 12. Popping only strictly taller bars also works. In that case the first equal bar is the one that gets the full width.
3. **What if bars arrive one at a time?** I keep the same stack and the best closed area. Adding a bar costs amortized $O(1)$. A query must also measure the open bars, whose rectangles currently end at the latest bar. I walk the stack without popping it, so a query costs $O(d)$, where $d$ is the stack size. This is good when queries are rare. With a query after every bar, an increasing input makes the total quadratic.
4. **How do you split a huge array?** Each worker solves its own chunk, and that covers every rectangle that fits inside one chunk. For rectangles that cross a boundary, the worker also returns two lists: the points where the running minimum drops when it scans from the left edge, and the same from the right edge. To merge two neighboring chunks, I start at the boundary and lower the height step by step. Two pointers extend the range over both lists, so the merge is linear in their lengths. The merged chunk gets new lists in the same way, so merges can form a tree. The lists are short for typical noisy data, but a strictly monotone chunk makes one of them as long as the chunk.
5. **What about the largest square?** I keep the algorithm and change only the measure. A bar of height $h$ whose widest rectangle has width $w$ holds a square of side $\min(h, w)$. This misses nothing. A best square of side $s$ covers $s$ bars, and the shortest of them has $h \ge s$ and $w \ge s$. The answer is the largest $\min(h, w)^2$, and the time is still $O(n)$.
6. **Why a stack?** Each bar needs the nearest shorter bar on both sides. Open bars close in the reverse order of their arrival, because a low bar closes the tall recent bars before it can touch an older and lower one. That is the last-in, first-out order of a stack. A queue would close the oldest bar first, and the oldest open bar is the lowest one, so it must close last. Other methods work but cost more effort.
   - Scanning left and right from every bar takes $O(n^2)$ time.
   - Two arrays with the nearest shorter bar on each side also take $O(n)$ time, but they need two passes and more memory.
   - Splitting at the minimum with a segment tree for the minimum takes $O(n \log n)$ time.

**Pitfalls:**

- The left edge is one past the new top of the stack. It is not the index of the popped bar. In Example 1, using the popped index gives the second bar of height 4 a width of 1, and the best area comes out as 8 in place of 12.
- If no virtual bar or cleanup loop runs at the end, open bars are never measured. An increasing array such as `[1, 2, 3]` would then return 0.
- When the stack is empty after a pop, the rectangle starts at index 0. In Python, reading `stack[-1]` there raises `IndexError`.
- Appending a 0 to the caller's list changes the input. The code uses a virtual bar instead.
- The answer does not have to include the tallest bar. In Example 2, height 2 over all five bars beats every bar of height 6.
- With heights up to $10^9$ and $10^5$ bars, the area can reach $10^{14}$. A 32-bit integer overflows in C++ or Java, so use a 64-bit type.
- A divide-and-conquer solution that splits at the minimum bar is correct. On sorted input, its recursion depth is $n$ and its time is quadratic if each step scans for the minimum. Python's default recursion limit is 1000, so this version fails on long sorted arrays. The stack solution uses no recursion.

**How to say it in the interview:** The report places this problem second in a new-grad phone screen, after a warmup, so plan for a short explanation and clean code. The interviewer wants to hear the running time and the reason for the data structure, so say both before you are asked.

1. "I will confirm the setup first: the bars have width 1, heights are not negative, and an empty array gives 0."
2. "I will start with the direct solution. It tries every pair of ends with a running minimum, and it takes $O(n^2)$ time."
3. "The best rectangle is as tall as the shortest bar it covers. So for each bar I need the nearest shorter bar on each side."
4. "The bar that opened last must close first, so a stack fits. I keep a stack of indices with increasing heights. When a bar that is not taller arrives, it closes the bar on top, and the new top gives the left limit." Write the code while saying this.
5. "A virtual bar of height 0 at the end closes everything that is left. Each bar is pushed once and popped at most once, so the time is $O(n)$ and the space is $O(n)$."
6. "I will trace `[2, 1, 2]`, which must give 3 and checks the width. Then I check equal heights, an increasing array, a decreasing array, zeros and the empty array."
7. "For a matrix of zeros and ones, I would keep the height of ones in each column and run this function once per row."
