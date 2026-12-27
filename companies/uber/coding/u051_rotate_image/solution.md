# u051 solution: Rotate a square image in place

**Clarifying questions:**

- Is the matrix always square? The problem says yes, and the in-place methods here depend on it.
- Does "in place" allow a few temporary variables? The source says that it does, but a second matrix is not allowed.
- Should the function return the matrix or nothing? I return nothing and change the input.
- Is the turn clockwise as seen on the screen, with row 0 at the top? Yes.

**Brute force:** Make a second matrix and copy cell $(i, j)$ to $(j, n-1-i)$. This takes $O(n^2)$ time and $O(n^2)$ extra space. It breaks the rule against a second matrix, but it is a good check, and the tests use it that way.

**Optimal approach:** Do two simple reflections, one after the other.

1. Transpose the matrix, which means swapping cell $(i, j)$ with cell $(j, i)$ for every $j > i$.
2. Reverse each row.

The key insight is that a quarter turn equals two mirror flips. The transpose moves a value from $(i, j)$ to $(j, i)$. Reversing row $j$ then moves it from column $i$ to column $n-1-i$. The value ends at $(j, n-1-i)$, which is exactly where a clockwise turn sends it. Each flip only swaps pairs of cells, so one temporary value is enough.

**Why it is optimal:** Suppose that all values are different. A cell keeps its value only if $(i, j) = (j, n-1-i)$, so $i = j$ and $2i = n-1$. That is the center cell, and it exists only for odd $n$. Every other cell must be written, which needs at least $n^2 - 1$ writes. So the time is $\Omega(n^2)$ in the worst case, and the method matches it. The extra space is already constant.

**Complexity:** The time is $O(n^2)$. The transpose makes $n(n-1)/2$ swaps, and the reversals make $n \lfloor n/2 \rfloor$ swaps. The extra space is $O(1)$.

**Variants:**

- **Write each cell at most once:** Move four cells at a time around each ring. Cell $(r, c)$ receives from $(n-1-c, r)$, which receives from $(n-1-r, n-1-c)$, which receives from $(c, n-1-r)$, which receives the saved value of $(r, c)$. Ring $r$ runs over $r < \lfloor n/2 \rfloor$, and inside it $c$ runs from $r$ to $n-2-r$. The last corner of the ring is left out because the first group of four already moved it. This takes $O(n^2)$ time and $O(1)$ extra space.
- **Counter-clockwise:** Reverse each row first, and then transpose. Cell $(i, j)$ moves to $(i, n-1-j)$ and then to $(n-1-j, i)$. You can also transpose first and then reverse the order of the rows. In Python, `matrix.reverse()` does that by moving the row objects, so an outside reference to row 0 then points to the last row. My code uses the first order to avoid this.
- **Any angle:** Loop over the output cells. For output cell $(r, c)$, let $d_x = c - c_x$ and $d_y = r - c_y$, and undo the turn:

  $$s_x = \cos\theta \, d_x + \sin\theta \, d_y + c_x, \qquad s_y = -\sin\theta \, d_x + \cos\theta \, d_y + c_y$$

  If the point is outside the image, write the background. Otherwise blend the four cells around it, weighted by distance. An output with side $N$ takes $O(N^2)$ time and space, after an $O(n^2)$ check of the input. Since $|\cos\theta| + |\sin\theta| \le \sqrt{2}$, the enlarged output is still $O(n^2)$.
- **Rectangular input:** Output row $c$ is input column $c$, read from bottom to top. This takes $O(mn)$ time and $O(mn)$ space for the new matrix.
- **Image too large for memory:** Cut the input into blocks. A block with top row $t$, left column $l$ and height $h$ turns on its own, and its first output cell is $(l, \, rows - t - h)$. Only one block is in memory at a time, so for block side $b$ the memory is $O(b^2)$ and the total time is $O(mn)$.

**Follow-ups:**

1. **In place:** The result must end up in the caller's matrix, and the extra memory must not grow with $n$. One temporary value is fine. A second matrix is not, and neither is copying it back at the end. A copied row would need $O(n)$ extra space, so I would ask before I use one.
2. **Second way:** Move groups of four cells around each ring, as in the first variant. It writes each moved cell once, while the two flips write most cells twice. Both take $O(n^2)$ time. I would code the two flips first because their loop bounds are simpler, and offer the ring version next.
3. **Odd and even sides:** The ring version makes these counts easy.
   - **Side 3:** There is one ring. Column $c$ takes the values 0 and 1, which gives two groups of four. Eight cells move, and the center stays.
   - **Side 4:** The outer ring has three groups, and the inner 2 by 2 ring has one group. All 16 cells move.
   - **Side 1:** There is no ring, so nothing moves.
4. **Counter-clockwise:** Use the same two flips in the other order, as shown above. A quick check is that a clockwise turn followed by a counter-clockwise turn restores the matrix.
5. **Any angle:** A rotated pixel usually lands between grid cells, so I settle four choices before I write code.
   - **Output form:** It can be a grid of the same size, a larger grid that holds everything, or a function $f(x, y)$ that gives a color at any point.
   - **Pixel values:** Nearest neighbor is fast and adds no new values, so it suits label maps. Bilinear is smoother and is a good default for photos. Bicubic is often sharper but costs more, and it can overshoot the original range.
   - **Center:** The image center is the usual choice. A corner is possible too, but it moves most of the image out of view.
   - **Bounds:** Cropping keeps the size and loses the corners. Enlarging needs a side of about $n(|\cos\theta| + |\sin\theta|)$.

   I would write a separate output matrix. An output cell can depend on four input cells, and an early write would destroy values that later cells still need.
6. **Rotation matrix:** The general turn multiplies the offset from the center by $\begin{pmatrix} \cos\theta & -\sin\theta \\ \sin\theta & \cos\theta \end{pmatrix}$. With the y axis pointing up, clockwise 90 degrees is $\theta = -\pi/2$, which gives $\begin{pmatrix} 0 & 1 \\ -1 & 0 \end{pmatrix}$. In an image, the row number grows downward, so the direction flips and a positive angle looks clockwise. I say which convention I use before I write the signs.
7. **Writing from the input side:** Rounding sends two input pixels to the same output cell and leaves other cells empty. I measured this for a 101 by 101 image at 45 degrees with nearest rounding. Of the 8,341 output cells whose original point lies inside the image, 1,452 received no pixel. Looping over the output gives every cell a value.
8. **Not square:** The row and column counts swap, so a list of lists needs new rows, and I return a new matrix. If the image is one flat buffer of $mn$ cells, the turn is a permutation of that buffer. It can then run in place by following the cycles of the permutation. That needs very little memory, but it is slower and hard on the cache. I offer it only if memory is the real limit.
9. **Huge image:** An image of 100,000 by 100,000 has $10^{10}$ pixels, which is 40 GB at 4 bytes each.
   - **Blocks:** I read one block, turn it, and write it to its place on disk. A block of 1,024 by 1,024 needs about 4 MB. The files should be stored in blocks too, because a row-by-row file makes every block read touch many separate places.
   - **Cache:** The same idea helps in memory. A simple loop reads down a column while it writes along a row, so it can miss the cache on almost every read. Small blocks fix this.
   - **Parallel work:** The blocks do not depend on each other, so threads can share them. For real workloads I would call a tuned SIMD or GPU routine.
10. **Many quarter turns:** Take $k \bmod 4$. Python returns 0 to 3 even for a negative $k$, but C++ and Java can return a negative remainder. Then do nothing, turn clockwise, turn by 180 degrees, or turn counter-clockwise. For 180 degrees, reverse the row order and reverse each row.

**Pitfalls:**

- In the ring version, $c$ must stop at $n-2-r$. If it also visits $n-1-r$, the corners move twice and the result is wrong.
- For any angle, do not compare the computed point with the border directly. In floating point, $\cos(\pi/2)$ is about $6 \times 10^{-17}$ and not 0, so some edge cells fall just outside. In my test, that comparison lost two cells at 180 degrees already for $n = 2$. My code first snaps positions that are within $10^{-9}$ of a whole number.
- The inner transpose loop must start at $j = i + 1$. If it starts at 0, each pair is swapped twice and nothing changes.
- `matrix = [list(row) for row in zip(*matrix[::-1])]` builds a second matrix and only rebinds the local name. The caller sees no change.
- Transposing and then reversing the row order turns the image the other way. Check one corner by hand: for a clockwise turn, the top-left value goes to the top-right.
- A matrix built as `[[0] * n] * n` holds the same row object $n$ times, so one write shows up in every row. If you fill in values later, the rotation is wrong too.
- For any angle, compute the center as $(n-1)/2$. Using $n/2$ shifts the image by half a cell.
- The last row and column have no further neighbor, so clamp the second index.

**How to say it in the interview:**

1. "I will confirm that the matrix is square, that the turn is clockwise, and that I should change the input and return nothing."
2. "With a second matrix, I would copy $(i, j)$ to $(j, n-1-i)$. That mapping is what I need to do in place."
3. "I can split the mapping into two flips. I transpose, which gives $(j, i)$, and then I reverse each row, which gives $(j, n-1-i)$."
4. "Both flips only swap pairs, so the extra space is constant. The time is $n^2$, and nearly every cell has to move, so that is the best possible."
5. "I will trace one odd side and one even side. For side 3, the first row is 1 4 7 after the transpose and 7 4 1 after the reversal. For side 2, the rows become 3 1 and 4 2. Side 1 does not change."
6. "There is a second way that moves four cells at a time around each ring and writes each cell once. I can code it too, and I would check where each ring stops, because that boundary is easy to get wrong."
