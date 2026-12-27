# u024 solution: Generate a random Minesweeper board

The source page draws $k$ cell numbers with `random.sample` and adds one to the neighbors of each mine. The code here uses the same counting idea. The sampler, the proofs, the variants and the tests were written for this bank.

**Clarifying questions:**

1. Must every set of $k$ cells be equally likely, or is any random placement fine?
2. Do corner neighbors count?
3. What should happen when $k$ is larger than $mn$?
4. Do you want a 2D array, printed rows or both?
5. May I take a seed, so that a test can repeat a board?
6. May I use the library sampler, or should I write my own?

**Brute force:** Draw random cells and throw away repeats until there are $k$ mines. Then, for every cell, look at all $k$ mines and count those that touch it. The counting takes $O(mnk)$ time, which is $O(m^2n^2)$ when half of the cells are mines. The drawing step also has no fixed limit on the number of draws.

**Optimal approach:** Split the work into a random part and an exact part.

1. Number the cells from 0 to $mn-1$, row by row. Choose $k$ different numbers. Cell number $i$ is at row $\lfloor i/n \rfloor$ and column $i \bmod n$.
2. Start with a table of zeros. For each mine, add one to each of its neighbors that is on the board.
3. Turn the counts into strings, and then write `*` on the mine cells.

The key insight is that the counting can start from the mines. Each mine changes at most eight cells, so the counting costs $O(k)$ after the table exists. Writing the mines last also removes a special case, because any count that a mine cell collected is replaced.

The split also helps with tests. `board_from_mines` has one right answer for each input, so only the sampler needs a statistical test.

In the code, `generate_board` calls the safe-cell variant with no safe cells. That function lists the allowed cells and samples positions in the list, which does the same job as the numbering in step 1. In an interview, `random.sample(range(m * n), k)` with `divmod(i, n)` is shorter and equally fair.

**The source example:** The source prints the middle row of its example as `2 2 1 0`. The two mines are in column 0. The cell at row 1 column 2 touches only columns 1, 2 and 3, so its count is 0. The right row is `2 2 0 0`. The code follows the stated rule, and a test shows that the printed board fails `is_valid_board`.

**Why it is optimal:** The output has $mn$ cells, and the function must write each one. That gives a lower bound of $\Omega(mn)$ time, and the method takes $O(mn)$.

**Complexity:** The time is $O(mn + k) = O(mn)$ because $k \le mn$, taking one random draw and one set operation as $O(1)$ expected time. The space is $O(mn)$, which is also the size of the output.

**Variants:**

1. **Your own sampler:** `sample_distinct` uses Floyd's method. For each value `top` from `total - count` to `total - 1`, it draws a number from 0 to `top`. If the number is new, it goes into the set. Otherwise `top` goes in, and `top` is free because all earlier values are smaller. It makes exactly `count` draws and uses $O(\text{count})$ memory. Follow-up 1 proves that it is fair. A partial Fisher-Yates shuffle is also fair, but the plain version stores all `total` numbers.
2. **Safe cells:** List the cells that are not safe, and sample $k$ positions from that list. Each allowed placement matches one set of positions, so the placement stays fair. The time and space are $O(mn)$.
3. **Check a board:** Read the mine positions, build the board again with `board_from_mines`, and compare. This takes $O(mn)$ time. An odd character or a non-ASCII digit fails the comparison, so it needs no extra rule.
4. **Huge board, few mines:** Keep a dictionary, and add one for each neighbor of each mine that is on the board and is not a mine. The time and space are $O(k)$ expected, and the size of the board does not matter. `sample_distinct(m * n, k, rng)` with `divmod` can choose the mines within the same bound.

**Follow-ups:**

1. **Every set is equally likely:** I prove by induction that after the step for `top`, the chosen set is a fair random subset of the numbers 0 to `top`. Let $t$ be `top` and let $s$ be the size of the set after this step. Before the step, each set of $s-1$ numbers below $t$ has probability $1/\binom{t}{s-1}$. For the first step this set is empty, so the claim holds. Take any target set $S$ of size $s$.
   - If $S$ does not contain $t$, the last draw was one of its $s$ members, and the set before was the other $s-1$. The probability is $s \cdot \frac{1}{t+1} \cdot \frac{1}{\binom{t}{s-1}}$.
   - If $S$ contains $t$, the set before was $S$ without $t$. The draw was $t$ itself or one of the $s-1$ earlier members, which is $s$ outcomes out of $t+1$. The probability is the same.
   - Both equal $1/\binom{t+1}{s}$, because $\binom{t+1}{s} = \frac{t+1}{s}\binom{t}{s-1}$.
2. **Draw and retry:** The result is fair, but it slows down on a dense board. When $i$ mines are placed, a new draw is free with probability $(mn-i)/(mn)$. For $k=mn$, the expected number of draws is $mn(1 + 1/2 + \dots + 1/(mn))$, which is about $mn \ln(mn)$. One fix is to sample the empty cells when $k > mn/2$. A worse shortcut is to move to the next free cell after a repeat. That version is not fair, because it favors neighboring cells.
3. **Testing random output:** I use three kinds of tests. First, `board_from_mines` gets exact tests and a comparison with a brute force. Second, each random board must have exactly $k$ mines and the right counts, for every small size and every $k$. Third, I draw a 2 by 3 board with 2 mines 6,000 times with fixed seeds. Each of the 15 sets should appear about 400 times, and the test allows a gap of six standard deviations. Fixed seeds keep the test from failing by chance on some days.
4. **A coin flip per cell:** This is not the same. With probability $p = k/(mn)$ for each cell, the number of mines is random with mean $k$ and variance $mnp(1-p)$. The task asks for exactly $k$. If you keep only the boards that have exactly $k$ mines, the result is fair, but you may throw many boards away.
5. **Safe first click:** Generate the board after the first click, and pass the clicked cell as a safe cell. To make that click open an area, also pass its neighbors, because then its count is 0. If $k$ is too large for that, protect only the clicked cell. Another method is to generate early and move a mine that was hit to a free cell. If that free cell is chosen at random, the placement is also fair, but the counts around both cells must be updated.
6. **Online game:** A player who learns or guesses the seed can build the whole board. Python's `random` is also not made for security. I would use `random.SystemRandom` or the `secrets` module on the server, and I would log the mine positions for later checks. The server should keep the full board and send only the cells that the player has opened. A full board in the browser can be read with the developer tools.

**Pitfalls:**

- `[[0] * n] * m` makes $m$ links to one row, so a change in one row appears in all of them.
- A missing check for negative indices adds counts on the opposite edge, because Python reads index $-1$ as the last item.
- Dividing the cell number by $m$ gives wrong positions on a board that is not square. The divisor is the number of columns.
- `random.seed(seed)` changes the shared generator for the whole program. A private `random.Random(seed)` does not.
- `if seed:` ignores the seed 0. Compare with `None`.
- The choice between an error and a smaller $k$ needs a decision. Say it aloud, because silent clamping hides a caller's mistake.

**How to say it in the interview:**

1. "I will confirm three rules first: every set of $k$ cells is equally likely, corners count, and $k$ above $mn$ is an error."
2. "I split this into a random step that picks the mines and an exact step that fills in the numbers. I can then test the second step without any randomness."
3. "I number the cells and sample $k$ of them without repeats. I can use the library sampler or write one with $k$ draws."
4. "I go through the mines and add one to each neighbor on the board. That is at most eight updates per mine, so the total is $O(mn)$, the size of the output."
5. "I check a corner mine, a single row, $k=0$ and $k=mn$. I also check a board that is not square, because it catches a wrong divisor."
6. "If you want more, I can protect the first click, handle a huge board with few mines, or show why the sampler is fair."
