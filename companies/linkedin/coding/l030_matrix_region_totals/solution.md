# l030: Solution

The source page gives one console example. This page solves the form in which `set` replaces one cell, which the source states (LeetCode 308 is the closest public problem).

**The source example:** The page shows 14, 24 and 7. It reads `get 0 2 1 3` as rows $[0, 2)$ and columns $[1, 3)$. Those cells are 2, 3, 5 and 6, so the sum is 16 and not 14. After `set 0 1 10` the same cells sum to 24. After `set 0 0 -3`, `get 0 1 0 2` gives $-3 + 10 = 7$. The last two values match, so I treat 14 as an error in the source and the code prints 16.

**Two conventions:** The page names the arguments `r1 c1 r2 c2`, but its example only fits the order `r1 r2 c1 c2` with half-open ranges. `run_text` follows the example. The classes take `r1 c1 r2 c2` with inclusive corners, which is the usual interview form. The console call is `get(a, c, b - 1, d - 1)`, and an empty range prints 0 without a call.

**Clarifying questions:**

- Does `set` replace one cell, add to it, or cover a whole rectangle?
- Are the upper bounds inclusive, do the two row bounds come first, and does numbering start at 0 or 1?
- Can the corners arrive in reversed order?
- How large are the matrix and the query list, and how are `get` and `set` mixed?
- What is the exact input and output format?

**Brute force:** Keep the matrix as it is. A `set` costs $O(1)$, and a `get` visits up to $RC$ cells. The total is $O(QRC)$ time. With $R = C = 500$ and $Q = 20000$ this can reach $5 \times 10^9$ cell visits.

There is a useful middle step. Keep a running sum along each row. A `get` subtracts two numbers per row and costs $O(R)$. A `set` repairs one row and costs $O(C)$. This version takes a few minutes to write. With the practice limits it does at most $20000 \times 500 = 10^7$ basic steps, so it is a sound first submission.

**Optimal approach:** Use a Fenwick tree (also called a binary indexed tree) in both directions.

Start with one row. A full prefix sum table answers a range in $O(1)$, but one change can touch every later entry. A Fenwick tree stores sums of blocks whose lengths are powers of two. Position $i$, counted from 1, stores the block of length `i & -i` that ends at $i$. This number is the lowest set bit of $i$.

- To read the first $i$ values, add the block at $i$, subtract the lowest set bit from $i$, and repeat until $i$ is 0.
- To change position $i$, add the change to the block at $i$, add the lowest set bit to $i$, and repeat until $i$ passes the end.

Each loop takes at most about $\log_2$ of the length, because every step clears a bit or moves to a larger block.

The key insight is that the same idea works for rows and columns at once. Node $(i, j)$ stores the sum over a block of rows and a block of columns. The code nests the column loop inside the row loop.

Let $P(r, c)$ be the sum of the first $r$ rows and $c$ columns. A rectangle needs four of these corner sums:

$$P(r_2+1, c_2+1) - P(r_1, c_2+1) - P(r_2+1, c_1) + P(r_1, c_1)$$

The last term is added back because the two middle terms both remove that corner.

The source suggests the same tree, with an `update(r, c, delta)` and a `query(r1, c1, r2, c2)` method. A `set` gives a new value, but the tree needs a change. The class therefore keeps a copy of the cells and adds `value - old`.

**Why it is optimal:** The code must read all $RC$ values, because changing an unread cell would change the sum of the full matrix. The $O(RC)$ build matches this bound. For the queries, a matrix with one row is the dynamic partial sums problem. A published result by Pătraşcu and Demaine shows that some operation there needs $\Omega(\log n)$ time in the cell-probe model, when the words and the stored changes both have about $\log n$ bits. I cite that result and do not prove it here. So this tree has the best order for a one-row matrix in that model. I do not claim that $\log R \log C$ is the smallest possible cost for a general matrix.

**Complexity:**

- The build costs $O(RC)$ time, because each node passes its total to one parent per direction.
- Each `get` and each `set` costs $O(\log R \log C)$ time.
- The memory is $O(RC)$.
- For $R = C = 500$ a corner sum visits at most $8 \times 8 = 64$ nodes, so a `get` visits at most 256.

**Variants:**

1. **Add to a rectangle:** Store the additions as a difference array $D$, where one rectangle changes four entries. The entry $D_{ij}$ reaches $(r+1-i)(c+1-j)$ cells of the corner with $r$ rows and $c$ columns. Expanding this product gives four sums:

   $$(r+1)(c+1)\sum D_{ij} - (c+1)\sum iD_{ij} - (r+1)\sum jD_{ij} + \sum ijD_{ij}$$

   One Fenwick tree with four totals per node holds them all. A fixed prefix table holds the starting values. Both operations cost $O(\log R \log C)$.
2. **Set a whole rectangle:** The change now differs from cell to cell, so the difference array does not fit. The code keeps one segment tree per row with lazy assignment. Lazy means that a fully covered node stores the new value and passes it to its children only when a later call needs them. A rectangle of height $h$ costs $O(h \log C)$ for `set` and for `get`. The waiting marker is `None`, because 0 is a legal value.
3. **Compact input layout:** `run_header_text` reads one query per line after a first line `R C Q`. It checks the line count and each row length, and it passes the inclusive corners straight to the class.

**Follow-ups:**

1. **Many gets and few sets:** I would keep a full prefix table, so a `get` costs $O(1)$. New changes go into a short buffer, and each `get` also checks the buffer. The table is rebuilt in $O(RC)$ when the buffer holds $B$ changes. The cost is $O(B)$ per `get` and $O(RC/B)$ amortized per `set`. If sets are very rare, I would rebuild after each one.
2. **Huge and sparse matrix:** I would store the Fenwick nodes in a dictionary and create a node only when a change touches it. With coordinates below $10^9$, each change touches at most about $30 \times 30 = 900$ nodes. If all queries are known in advance, I would first compress the coordinates to those of the nonzero cells and of the cells that `set` changes. Another choice is to answer the queries offline by divide and conquer over time.
3. **Several threads:** A `set` updates many nodes, so a `get` in the middle could return a sum that was never true. The simplest fix is one lock around each operation. A read-write lock helps when gets dominate. The step that reads the old cell and writes the new one must sit inside the same lock.
4. **Fixed-size integers:** With 500 by 500 cells of size $10^9$, a sum reaches $2.5 \times 10^{14}$, so 32 bits are too few and 64 bits are enough for the base problem. The variant with four totals multiplies by $i \cdot j$ and by the number of additions, so I would bound those terms too. JavaScript numbers are exact only up to $2^{53} - 1$, which is about $9 \times 10^{15}$.
5. **Code quality questions in TypeScript:** I would check correctness on edge cases first. Then I would look for `any` where a real type fits, unchecked `null` or `undefined`, and `==` in place of `===`. I would also look for a missing `await`, swallowed errors, changes to arguments, unclear names and repeated logic. For each option I would name one concrete input that breaks it, because a rater must defend the ranking.
6. **Names and examples disagree:** I would trust the example output, because the grader compares output. I would compute the first example by hand under each reading and keep the reading that reproduces the most values. Here 24 and 7 pick rows first with half-open ranges. I would write the choice in a comment, run the sample, and then submit.
7. **Commas in the statement, spaces in the input:** I would read the real input with `sys.stdin.read().split()` and run the given sample first. My parser rejects `1,2` with an error, so a wrong guess shows up at once. If the graded input did use commas, I would replace them with spaces before the split.
8. **Rebuilding a table after every set:** One rebuild costs $O(RC)$. With $R = C = 500$ and $20000$ sets that is $5 \times 10^9$ cell updates, which is too slow in Python. It is a good choice only when sets are rare.

**Pitfalls:**

- Fenwick positions start at 1. Position 0 has no lowest set bit, so an update that starts there would never end.
- Adding the new value in `set` is wrong. The tree needs the difference from the old value.
- The stored cell must also be updated, or the second `set` on the same cell gives a wrong difference.
- The console `get` lists both row bounds first and excludes the upper bounds. Passing its numbers straight to the class gives wrong answers.
- A negative index does not fail in a Python list. It reads from the end, so the code checks the range first.
- Four corner sums mix `r1` with `r2 + 1`. A one-cell rectangle is a quick test for an off-by-one error.
- `int()` accepts `1_0` and digits from other scripts, so the parser uses a strict pattern.
- In an online assessment, read the input with one call and print once. Printing per query can be slow.

**How to say it in the interview:**

1. "I will first confirm that `set` replaces one cell, and I will check the argument order of `get` against the sample output."
2. "The direct way makes `set` cheap and `get` slow. A full prefix table does the opposite. Mixed queries need a balance."
3. "A Fenwick tree stores sums of blocks with power-of-two sizes, so reading a prefix and changing a value both take a logarithmic number of steps."
4. "I nest one such loop for columns inside one for rows, and I combine four corner sums for a rectangle."
5. "The build is linear in the number of cells, and each query costs $\log R$ times $\log C$."
6. "I will test one cell, one row, the full matrix, and two sets on the same cell. If time is short, I will submit running sums per row first."
