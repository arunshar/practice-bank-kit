# u025 solution: Random 3x9 Bingo board generator

**Clarifying questions:**

- Can a number repeat on a board? I assume no.
- Must a column increase from top to bottom? I make it an option, which is off by default.
- Can a column be empty? The stated rules allow it, so I allow it and offer a minimum as an option.
- What does random mean here? It could mean that each placement of blanks is equally likely, or that each whole board is equally likely. These are different.
- Can I pass in the random source? I want this so that tests are repeatable.

Let the board have $R$ rows and $C$ columns, with $k$ numbers per row and $V$ values per column. The default is $R=3$, $C=9$, $k=5$, $V=10$.

**Brute force:** Toss a fair coin for each cell of a row, and throw the row away unless it has exactly 5 numbers. A row passes with probability $\binom{9}{5}/2^9 = 126/512 \approx 0.246$, so it takes about 4.06 tries on average. The expected time for the layout is $O(RC \cdot 2^C/\binom{C}{k})$. The result is correct, but the running time has no fixed limit. Restarting the whole board after any bad row is worse, because all three rows pass together with probability about 0.015.

**Optimal approach:** Split the work into two steps. First choose which cells hold numbers, and then choose the numbers.

1. For each row, keep `need`, the count of numbers still to place. It starts at 5.
2. At each cell, let `cells_left` be the count of cells from this one to the end of the row. Place a number with probability `need / cells_left`.
3. After the layout is done, count the numbers in each column. Draw that many different values from the range of the column and write them in.

The key insight is that the ratio in step 2 handles both limits without a special case. When `need` is 0, the probability is 0, so the rest of the row is blank. When `need` equals `cells_left`, the probability is 1, so every remaining cell gets a number. The row therefore keeps $0 \le$ `need` $\le$ `cells_left`, and it ends with exactly 5 numbers.

The ratio also makes the choice fair. Take any fixed layout of a row and multiply its nine probabilities. The denominators multiply to $9!$. The number cells contribute $5 \cdot 4 \cdot 3 \cdot 2 \cdot 1$ and the blank cells contribute $4 \cdot 3 \cdot 2 \cdot 1$. The product is $5!\,4!/9! = 1/126$ for every layout.

The columns add no conflict in the base problem. A column has at most 3 numbers and 10 values, so distinct values are available for any layout.

**Why it is optimal:** The output has $RC$ cells and each one must be written, so any generator takes $\Omega(RC)$ time. The layout step takes $O(RC)$ time and never goes back. The value step draws at most $RC$ values.

**Complexity:** The time is $O(RC)$ for the base problem, counting each random draw as constant time. The board takes $O(RC)$ space, and the other working storage has the same bound. For a 3 by 9 board, this is 27 cell decisions and 15 values.

**Design:** `BoardRules` is an immutable object that checks the rules once. `BingoBoardGenerator` owns the random source and makes boards. `is_valid_board` shares no code with the generator, so it can catch a generator bug.

**Variants:**

1. **Ordered columns:** Draw the values as before and sort them inside each column. Each set of values has one sorted order, so the sets stay equally likely. The extra time is $O(CR \log R)$.
2. **No empty column:** A row can no longer be filled without looking at the other rows. I count how many ways the rest of the board can be completed, and I use the counts as probabilities.
   - Let $W_c(n_1, \dots, n_R)$ be the number of ways to fill $c$ columns so that row $r$ gets exactly $n_r$ numbers. Then $W_0(0,\dots,0)=1$. For larger $c$, add up $W_{c-1}$ over all column patterns that meet the minimum.
   - To generate, go from left to right. Choose each pattern with probability proportional to the number of ways to finish after it. A pattern that leads to a dead end has count 0, so it is never chosen.
   - The table has at most $(C+1)(k+1)^R$ entries, and each takes $2^R$ steps of $O(R)$ work. This is small for 3 rows, but it grows exponentially with $R$.
   - Exactly 735210 of the 2000376 layouts have no empty column.
3. **Every board equally likely:** Use the same table, but multiply each pattern by the number of ways to write its values. A pattern with $m$ numbers has weight $10 \cdot 9 \cdots (10-m+1)$, or $\binom{10}{m}$ with ordered columns. Python integers are exact, so there is no rounding error.
4. **Count the boards:** The answer is the last entry of the weighted table, $W_9(5,5,5)$.
5. **A sheet of six:** Treat the six boards as 18 rows. Every column must give its 10 values to 10 different rows.
   - Go column by column. A row that needs as many numbers as there are columns left is forced to take one. Fill the other places at random from the rows that still need a number.
   - This never gets stuck. With $c$ columns left, the needs add up to $10c$ and each need is at most $c$. So at most 10 rows are forced, and at least 10 rows still need a number. After the step, every need is at most $c-1$ and the sum is $10(c-1)$, so the same statement holds again.
   - A single board of the sheet can have an empty column. The sheets are not all equally likely.

**Follow-ups:**

1. **Order in a column:** Ask first. If order is required, sort each column after drawing. The layout step does not change.
2. **Checking random output:** I use three kinds of test. The first checks the rules on thousands of boards with a separate validator. The second compares the exact count with a full listing on a tiny board, such as 2 by 3. The third uses a fixed seed and checks that frequencies are close to the expected values, with a wide margin.
3. **Equal probability:** `generate()` does not give this. Each layout has the same probability, but layouts allow different numbers of boards. Five full columns allow $720^5$ fillings. Six columns with two numbers and three columns with one allow $90^6 \cdot 10^3$, which is about 2.75 times more. So a board of the first kind is about 2.75 times more likely than one of the second kind. `generate_uniform()` corrects this. If repeats were allowed, every layout would have $10^{15}$ fillings and the simple method would already be uniform.
4. **A fair coin per cell:** The row usually ends with the wrong count. A forced fix at the end of the row avoids that, but it is biased. For example, the layout with numbers in the first five cells would have probability $1/32$, and the fair value is $1/126$.
5. **Reproducible games:** Store the seed, the code version and the rules with the game. Storing the final board is safer, because a later change to the code can change what a seed produces. If money is involved, use `random.SystemRandom` so that players cannot predict boards. It cannot be seeded, so the board itself must then be stored.
6. **One million different boards:** Generate boards and keep a set of those already given out. There are about $8.25 \times 10^{20}$ boards. With uniform boards, the chance of any repeat among one million is about $6 \times 10^{-10}$. The set still gives a guarantee, and a unique index in the database does the same across several servers.
7. **Minesweeper with exactly `k` mines:** The same rule works on the whole grid. Visit the cells in order and place a mine with probability `mines_left / cells_left`. Then compute the neighbor counts. For a safe first click, leave that cell and its neighbors out of the visit.
8. **Exact column counts:** First check that the column counts add up to 15. Then use the table from variant 2, with the needed count for each column in place of the minimum. A total of 0 ways means that the request cannot be met.

**Pitfalls:**

- A row that needs 3 numbers with 2 cells left has already failed. The probability must reach 1 before that point.
- `cells_left` includes the current cell. Leaving it out makes the count wrong by one.
- The ranges start at 1, so column $c$ covers $10c+1$ to $10c+10$. Using `value // 10` as the column puts 10 in the wrong place.
- `[[0] * 9] * 3` makes three references to the same row.
- Drawing each value on its own can repeat a number in a column. Draw them together without replacement.
- A test that compares one board with a stored board breaks after any harmless change in the order of random calls.

**How to say it in the interview:**

1. "I will confirm the open points first: repeats, order in a column, empty columns, and what random should mean."
2. "I separate the layout from the values. The row rule only concerns the layout, and the column rule only concerns the values."
3. "At each cell I place a number with probability need over cells left. It is 0 when the row is full and 1 when every cell is needed, so I never have to go back."
4. "This also gives every layout of a row the same probability, 1 in 126."
5. "I pass in the random source, and I write a separate validator. Then I test thousands of boards and check the frequencies."
6. "If you add rules across rows, such as no empty column, I count the possible completions and use those counts as the probabilities."
