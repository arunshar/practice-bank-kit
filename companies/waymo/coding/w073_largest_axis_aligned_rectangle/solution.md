# w073: Solution

Below, $N$ is the number of distinct points, and $C$ is the number of distinct x values. A column is the set of points with one x value, and $H = N / C$ is the average column size.

**Clarifying questions:**

- Must the sides be parallel to the axes?
- Does a rectangle with zero width or height count?
- Can points repeat, and can coordinates be negative?
- How many points are there, and do they share few x values or many?
- Do you want only the area, or also the corners?

**Brute force:** Two opposite corners fix a rectangle. For each pair of points with different x and different y, look up the other two corners in a hash set. This costs $O(N^2)$ expected time and $O(N)$ space. It is short, and it is a good first answer. The tests use it as the reference.

**Optimal approach:** This is the answer that the source expects. Group the points by x and sort each column. Two columns $x_1$ and $x_2$ form a rectangle for every two y values that both columns contain. The width is fixed for the pair, so only the lowest shared y and the highest shared y matter.

1. Walk both sorted columns from the bottom with two pointers, and stop at the first shared value.
2. Walk both from the top in the same way, and stop at the first shared value.
3. The best area for this pair is $|x_2 - x_1|$ times the difference of the two values.

The code also skips work. It handles the columns in order of their height, which is the top y minus the bottom y, from tall to short. A rectangle on a column cannot be taller than that column. So the bound for a pair is the width times the height of the shorter column. The loop skips a pair when the bound is below the best area. It stops completely when the full width of the point set times the current height is below the best area.

**Why it is optimal:** I do not claim that it is. Every method must read all $N$ points, and I know no matching lower bound above $\Omega(N)$. Variant 3 has a smaller worst case than the column-pair method. In an interview, the column-pair method is the better first choice, because it is short and easy to explain.

**Complexity:** Sorting costs $O(N \log N)$. Each of the two walks over a pair of columns takes at most as many steps as the two columns have points. Each column takes part in $C - 1$ pairs, so all walks together take at most $2 (C - 1) N$ steps. The time is $O(N \log N + C N)$ and the space is $O(N)$. The source writes the same bound as $O(C^2 \cdot H)$, because $C \cdot H = N$. With $C \le N$, the worst case is $O(N^2)$.

**Variants:**

1. **Smallest area:** For two columns, the smallest height is between two neighboring shared values. Walk both columns once and compare each shared value with the one before it. The cost is again $O(N \log N + CN)$. The walk cannot stop early here, because the best gap may be anywhere.
2. **Return the rectangle:** Keep the corners with the best area. One pair of columns has only one largest rectangle, so a tie can only come from two different pairs. The skip test must be strict (`<`), or a tie with a smaller tuple is lost.
3. **Smaller worst case:** Call a column long when it has more than $\lfloor\sqrt N\rfloor$ points.
   - There are $O(\sqrt N)$ long columns. Put a long column in a hash set and scan every other column for its lowest and highest shared value. This costs $O(N)$ expected time per long column.
   - A rectangle without a long column has two short ones. A short column with $h$ points has $h(h-1)/2$ pairs of points, and $h \le \sqrt N$. All short columns together have at most $N\sqrt N / 2$ pairs. For each pair of y values, remember the first x that has both. A later x with the same pair gives the widest rectangle so far for that pair. Handling the pairs by their upper y keeps the memory at $O(N)$.
   - The total is $O(N \sqrt N)$ expected time. On 8000 points in 4000 columns of two points, my runs took 3.1 to 4.0 seconds with column pairs and less than 0.06 seconds with this method.
4. **Tilted rectangles count too:** Two segments are the diagonals of a rectangle exactly when they have the same midpoint and the same length. Group all point pairs by the coordinate sums and the squared length. Any two pairs in one group give a rectangle with area $|d_1 \times d_2| / 2$, where $d_1$ and $d_2$ are the diagonals. This costs $O(N^2 + R)$ expected time and $O(N^2)$ space, where $R$ is the number of rectangles.

**Follow-ups:**

1. *Cost on practical inputs.* The bound is $C \cdot N$, so it depends on how many points share an x value. For 10000 points in 100 columns it is about one million steps. If there are fewer distinct y values than x values, swap the axes first, so that $C$ is the smaller number. My code does not do this swap. The bad case has many short columns. For 10000 points in 5000 columns the bound is about 50 million steps, and then I would use variant 3.
2. *Zero area.* For the largest area the choice does not matter. A rectangle with zero area cannot beat a positive one, and its value 0 equals the answer for no rectangle. The choice matters for the smallest area, and also if the caller must tell "none" from "zero".
3. *Skipping work.* Use the height order and the two bounds from the optimal approach. They never change the answer, because each bound is at least the true area. They help when one wide and tall rectangle is found early. They do not improve the worst case.
4. *Points arrive one at a time.* For each pair of y values that share a column, store the smallest and the largest x that has both. A new point $(x, y)$ forms a pair with each other point of column $x$. Each such pair updates its two stored x values and may give a new best area. The cost is the size of the column. The memory grows to the sum of the squared column sizes.
5. *Floating-point coordinates.* Two sensor values are almost never equal, so exact grouping finds nothing. First snap each coordinate to a grid that fits the sensor error, and then run the same code on integers. Values close to a grid border can still be split, so agree on a tolerance with the interviewer.

**Preparation notes from the source:**

- Practice the smallest-area problem (LeetCode 939) until grouping the points by x comes without thinking. The version here changes the minimum to a maximum and uses only the lowest and highest shared value.
- Practice the two-pointer walk over two sorted lists.
- Prepare the cost argument. The source says that interviewers stopped to check whether the candidate could explain it.

**Pitfalls:**

- Trying all pairs of shared y values for each column pair adds work that the lowest and highest values make unnecessary.
- The tallest column pair does not need to win, because a low rectangle can be very wide.
- Repeated points must be removed first. In the smallest-area walk, a repeated value would give a height of 0.
- A skip test that compares heights only, without the width, drops correct answers.
- In a language with 32-bit integers, the product of width and height can overflow. Use a wider type.

**How to say it in the interview:**

1. "Sides are parallel to the axes, zero-area rectangles do not count, and I return 0 for none. Is that right?"
2. "The simple way takes each pair of points as opposite corners and looks up the other two in a hash set. That is quadratic."
3. "I group points by x. For two columns the width is fixed, so I need only the lowest and the highest y that they share."
4. "Two pointers on the sorted columns find both values. The total cost is the number of columns times the number of points."
5. "I handle tall columns first and stop when even the full width cannot beat the best area."
6. "If there are many short columns, I would switch to pairs of points per column. Splitting columns at the square root of N gives N times the square root of N."
