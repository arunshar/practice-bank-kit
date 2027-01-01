# w003 solution: random board with four connected token regions

**Clarifying questions:**

1. Must the four regions have equal sizes, and may I assume that $mn$ is divisible by 4? One reported version leaves the sizes free, and that version is much easier.
2. Does "random" mean that every valid board is possible, or that all valid boards are equally likely? I assume the first meaning.
3. Do only side neighbors connect? I assume that corners do not count.
4. How large and how narrow can the board be? A $1 \times 400$ board breaks a plain retry loop.

**Brute force:** Shuffle a list with $mn/4$ copies of each token, place it on the board, and accept it when all four regions are connected. One try costs $O(mn)$. This method is exactly uniform, because every arrangement is equally likely before the check. It is also very slow. A $4 \times 4$ board has $16!/(4!)^4 = 63{,}063{,}000$ arrangements, and I counted 2,808 valid ones by enumeration. The expected number of shuffles is about 22,458.

**Optimal approach:** The method has two stages.

*Stage 1 grows all four regions together.*

1. Pick four different random seed cells, one per token.
2. Keep a list of open cells for each token. An open cell may still have a free neighbor.
3. Pick a random token that is below its quota, and then pick a random open cell of that token.
4. If the cell has free neighbors, claim a random one and add it to the list. The old cell stays in the list, because it may have more free neighbors.
5. If the cell has no free neighbor, remove it from the list. A claimed cell never becomes free, so this removal is safe.
6. If a token is below its quota and its list is empty, it is walled off. Return `None` and start again with new seeds.

The key insight is that growth keeps every region connected at every step, so connectivity never needs a check. The only possible failure is a walled-off token, and an empty list detects it.

*Stage 2 runs when the attempts are used up, and it cannot fail.*

1. Walk the board as a snake: the first row left to right, the second row right to left, and so on. Consecutive cells touch, so any run of the walk is connected.
2. Cut the walk into runs with the required sizes, in a random token order. This is a valid board for every legal size.
3. Remix it. Pick two touching regions, merge them, and build a random spanning tree of the merged cells. Look for a tree edge whose removal leaves two parts with the two required sizes. If one exists, cut there. If none exists, keep the old regions.
4. Repeat step 3 a fixed number of times. The code uses $10k$ rounds for $k$ tokens.

Both parts of a cut tree are connected, so the board stays valid after every round. Recent redistricting samplers use the same idea of merging two districts and cutting a spanning tree.

**Why the second stage matters:** The source says that a plain retry loop needs only a few attempts on practical boards. My measurements do not support that for this growth rule. The share of single attempts that finish was:

| Board | Attempts | Share that finish |
|---|---|---|
| $2 \times 2$ | 1,000 | 1.000 |
| $4 \times 4$ | 20,000 | 0.185 |
| $6 \times 6$ | 20,000 | 0.050 |
| $8 \times 8$ | 20,000 | 0.025 |
| $10 \times 10$ | 10,000 | 0.017 |
| $20 \times 20$ | 4,000 | 0.005 |
| $40 \times 40$ | 1,500 | 0.007 |

The last two rows rest on few successes, so treat them as "below about 1 percent". A second run with another seed gave similar shares. Growth often leaves a small free pocket next to a token that is already full. I also tried round-robin growth that takes the oldest open cell first and keeps it while it has free neighbors. It finished 0.264 of the time on $4 \times 4$ and 0.027 on $10 \times 10$, over 6,000 attempts each.

**Why it is optimal:** Any method must write $mn$ cells, so $\Omega(mn)$ time is a lower bound. For four tokens, one growth attempt and the whole second stage each take $O(mn)$ time. The attempt limit is a constant, so the total is $O(mn)$ in the worst case.

**Complexity:**

- One growth attempt takes $O(mn + k)$ steps. Every step claims a cell, removes a cell from a list or retires a token, and each of these happens at most once per cell or token.
- One remix round takes time linear in the two merged regions, plus a sort of the distinct neighbor labels, which is constant work for four tokens. With $10k$ rounds the bound is $O(k \cdot (mn + k \log k))$, which is $O(mn)$ for $k = 4$.
- Space is $O(mn)$.
- In my runs, a $1 \times 400$ board took 0.02 to 0.03 seconds and a $100 \times 100$ board took 0.2 to 0.3 seconds. Times vary with machine load.

**Variants:**

- **Sizes are not fixed:** `random_board_free_sizes` uses the same growth with no quota. A token retires when it has no free neighbor. The grid is connected, so while a free cell exists, some free cell touches a claimed one. Growth can therefore continue until the board is full, and no retry is needed. The time is $O(mn + k)$.
- **Rare shapes:** Every valid board, including one with snake-shaped regions, has a positive chance in one growth attempt. The first follow-up gives the argument. Winding regions are still uncommon, because a random open cell gives compact shapes. To make them common, pick the newest open cell with some probability $p$. The regions get longer as $p$ grows, and more attempts may fail.

**Follow-ups:**

1. **Finishing with probability one:** Take any valid board $B$. The four seeds land in the four different regions of $B$, with the right labels, with positive probability. From then on, a token below its quota has a free cell of its own region in $B$ next to its current cells, because that region is connected. The algorithm picks such a cell with positive probability at each step. There are finitely many steps, so one attempt produces $B$ with some probability $p_B > 0$. A valid board exists for every legal size, because the snake cut builds one. The success chance $p$ of one attempt is therefore positive. Attempts are independent, so the chance that $t$ attempts all fail is $(1-p)^t$, which goes to 0. The expected number of attempts is $1/p$. My code is stronger than this, because the second stage ends after a fixed number of rounds.
2. **Retries on a narrow board:** Consider a $1 \times 4q$ board. The regions must be the four blocks of length $q$, so each block must receive exactly one seed. That happens with probability $24q^4 / \big(4q(4q-1)(4q-2)(4q-3)\big)$, which falls to $24/256 \approx 0.094$ as $q$ grows. This is only an upper bound on success, because growth must also stop at the block borders. I measured 0.151 for 8 cells, 0.022 for 20 cells, 0.006 for 40 cells and 0.003 for 60 cells, with 20,000 attempts each. That is about 165 expected attempts at 40 cells. Other narrow boards are similar: two runs gave 0.002 and 0.003 on $2 \times 40$, and 0.001 and 0.002 on $4 \times 40$. I would tell the interviewer that retries alone are a poor plan here, and then present the snake cut.
3. **General $k$ and unequal sizes:** `random_board_with_quotas` takes a list of quotas that sum to $mn$. Growth only compares each size with its own quota. The snake cut uses runs of different lengths. The remix looks for a subtree with either of the two required sizes.
4. **Uniform sampling (my addition):** Neither stage is uniform. On $3 \times 4$, 20,000 growth attempts reached all 552 valid boards, but some appeared 2 times and others 18 times. Uniform output is possible with the brute force on tiny boards, or by listing all valid boards and picking one. For larger boards I would run a Markov chain with an acceptance step that targets the uniform distribution. I would have to prove that its moves connect all boards.

**Pitfalls:**

- Filling one token completely before starting the next does not remove the need for retries, because a finished token can cut the free cells into pieces that are too small for the later tokens. The success rate depends on the growth rule. On $10 \times 10$, I gave each token a random free seed and grew it from random open cells. That finished 0.071 and 0.077 of the time in two runs of 20,000 attempts. Growing all four together finished about 0.015 in the same runs, so this order is better, but more than nine attempts in ten still fail. Always growing from the newest open cell finished only about 0.01.
- Removing a cell from the list after one claim loses its other free neighbors. On $8 \times 8$ and $10 \times 10$, that version did not finish once in 6,000 attempts. The source describes popping a cell and pushing only the neighbor, so say aloud that the popped cell must go back.
- The free neighbors must be computed again after each claim, because other tokens also claim cells.
- A plain row-by-row cut is wrong. The end of one row does not touch the start of the next row, so the walk must reverse direction on every second row.
- `[[0] * cols] * rows` makes every row the same list object.
- A snake cut without the remix is valid but barely random. It can give at most 48 different $4 \times 4$ boards, which are two walks times 24 token orders.
- A fixed seed inside the function makes every call return the same board.

**How to say it in the interview:**

1. "I will confirm three rules first: equal sizes, side neighbors only, and an area divisible by 4. I will take random to mean that every valid board is possible."
2. "Shuffling tokens and checking is uniform but very slow, so I will build regions that are connected from the start."
3. "I grow four regions together from random seeds. Each token keeps a list of cells that may still have a free neighbor. If a token below its quota runs out, I restart."
4. "One attempt is linear in the number of cells. Every valid board has a positive chance, so retries finish with probability one."
5. "Success is rare on narrow or large boards, so I cap the retries. Then I cut a snake path into four runs, which works for every size, and I remix pairs of regions to add randomness."
6. "I will test with a separate checker for counts and connectivity on $4 \times 4$, $1 \times 8$ and $1 \times 400$, and I will confirm that repeated runs differ."
