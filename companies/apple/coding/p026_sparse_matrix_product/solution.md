# p026: Sparse matrix multiplication, solution

**Clarifying questions:**

- What form do the inputs take: full lists of rows, coordinate entries or a sparse type? Should the output use the same form?
- How large are `m`, `k` and `n`, and what share of the cells is nonzero? Are both matrices sparse, or only one?
- Are the values integers or floats? With floats, does a tiny result count as zero?
- Can entry lists repeat a cell or hold explicit zeros?
- Should a shape mismatch raise an error?

**Brute force:** Visit every triple $(i, t, j)$ and add $A_{it} B_{tj}$ to $C_{ij}$. This takes $O(mkn)$ time and $O(mn)$ space for the output. It is correct, but on sparse input almost every multiplication has a zero factor.

**Optimal approach:** A term matters only when both $A_{it}$ and $B_{tj}$ are nonzero. The two factors share the index $t$, which is a column of $A$ and a row of $B$. So a nonzero $A_{it}$ needs exactly the nonzero cells in row $t$ of $B$.

1. For each row $t$ of $B$, save a list of its nonzero `(column, value)` pairs.
2. Walk over the cells of $A$ and skip the zeros.
3. For each nonzero $A_{it}$, go through the saved list of row $t$ and add $A_{it} B_{tj}$ to $C_{ij}$.

In other words, row $i$ of the product is a weighted sum of rows of $B$, and row $i$ of $A$ holds the weights. This row-by-row method is known as Gustavson's algorithm.

In Example 1, the brute force does $3 \cdot 4 \cdot 2 = 24$ multiplications. This method does 3. Row 2 of `b` is never read in step 3, because column 2 of `a` is all zeros.

**Why it is optimal:** Let $F$ be the number of pairs that meet, $F = \sum_{(i,t):A_{it} \ne 0} \mathrm{nnz}(B_t)$, where $\mathrm{nnz}(B_t)$ counts the nonzero cells in row $t$ of $B$.

- With list-of-rows input, a correct method must read all of $A$ in the worst case. If $B$ has no zeros, then changing any unread cell of $A$ changes the answer. The same argument with $A$ and $B$ swapped covers $B$. This gives $\Omega(mk + kn)$.
- Writing a full output costs $\Omega(mn)$.
- The method forms exactly the $F$ products with two nonzero factors. Any method that adds up the defining sum term by term needs each of them.

The third point covers only term-by-term methods. Strassen's algorithm combines cells before it multiplies, and it uses fewer multiplications on large dense matrices. So $F$ is not a lower bound for every possible algorithm.

**Complexity:** `multiply` takes $O(mk + kn + mn + F)$ time. It uses $O(k + \mathrm{nnz}(B))$ extra space besides the $O(mn)$ output. In the worst case, with no zeros, $F = mkn$, so it matches the brute force.

The source quotes $O(\mathrm{nnz}(A) + \mathrm{nnz}(B) + F)$ plus $O(mn)$ for a dense output. That bound assumes the inputs already arrive in sparse form. Finding the nonzero cells of a list of rows costs $O(mk + kn)$, so say which one you mean.

**Variants:**

1. **Entry lists:** `multiply_entries` groups the entries of both matrices by row in dictionaries. Only rows that hold something get a key, so dimensions of $10^{12}$ cost nothing. Each output row collects its totals in a small dictionary from column to value. Expected time is $O(\mathrm{nnz}(A) + \mathrm{nnz}(B) + F)$ plus sorting. Sorting the row numbers of $A$ costs at most $O(\mathrm{nnz}(A) \log \mathrm{nnz}(A))$. Sorting the output costs at most $O(F \log F)$, because no more than $F$ cells get a total.
2. **A matrix type:** `SparseMatrix` uses compressed sparse row storage, or CSR. One list holds the nonzero values in row order. A second list holds their columns. A third list of $m + 1$ positions says where each row starts. Reading row $t$ is a slice, and `get` is a binary search inside one row. Building it from entries takes $O(m + \mathrm{nnz} \log \mathrm{nnz})$ expected time. The product costs $O(m + \mathrm{nnz}(A) + F)$ expected time plus the sorting of each output row. The row positions take $O(m)$ memory, so this type does not suit $10^{12}$ rows. Use variant 1 there.

**Follow-ups:**

1. **How do you optimize for two sparse inputs?** Keep only the nonzero cells of each row of $B$, and loop over the nonzero cells of $A$. The work then follows $F$, the number of pairs that meet. Skipping zeros in $A$ alone still costs $n$ steps per nonzero cell of $A$. When the output is sparse too, use a dictionary per output row in place of a full row, and drop totals that cancel to zero.
2. **How should the matrices be stored?** Choose by access pattern.
   - Coordinate entries (COO) hold a row, a column and a value for each nonzero cell, so they take $3\,\mathrm{nnz}$ numbers. They are easy to build and to append to, but reading one row needs a scan or a sort.
   - CSR takes $2\,\mathrm{nnz} + m + 1$ numbers and gives each row as one slice. It fits this algorithm for both inputs. Inserting a cell is slow because later cells must shift.
   - Compressed sparse column (CSC) is the same idea by column. It helps when you need columns of a matrix.
   - A dictionary of rows suits a matrix that is still changing, or one where most rows are empty. The $m + 1$ row positions of CSR would be waste there.
   - A common plan is to build in COO and convert to CSR once before the arithmetic.
3. **What if only one matrix is sparse?** If $A$ is sparse and $B$ is dense, skip the zeros of $A$ and add whole rows of $B$, for $O(\mathrm{nnz}(A) \cdot n)$ products. If only $B$ is sparse, keep the row lists of $B$, for $O(m \cdot \mathrm{nnz}(B))$ products. The same code handles both cases.
4. **When is the dense method better?** Dense code reads memory in order and uses vector instructions, while sparse code follows stored indices. CSR also needs less memory only when $2\,\mathrm{nnz} + m + 1 < mn$, which means a little under half the cells are nonzero, if all numbers have the same size. The speed crossover is usually at a much lower density and depends on the machine. I would measure it on real data before choosing.
5. **How do you use many cores or data larger than memory?** Output rows do not depend on each other, so split the rows of $A$ into blocks and share $B$ for reading. Balance the blocks by their share of $F$, because equal row counts can hide a few heavy rows. If $B$ does not fit in memory, split it into row blocks as well. Then multiply each block of $A$'s columns by the matching rows of $B$, and add the partial results by cell. On a cluster this is a join on $t$ followed by a sum grouped by $(i, j)$. A row $t$ that is heavy on both sides creates skew, so spread its pairs over several workers.

**Pitfalls:**

- `[[0] * n] * m` creates `m` references to one row, so one write changes every row. Build each row separately.
- Indexing $B$ by column is the wrong direction for this loop. The shared index is a row of $B$.
- Terms can cancel. Test the finished total for zero, and do not assume that every touched cell is nonzero.
- A negative index in an entry list would silently read from the end of a Python list. Check the range first.
- Taking a dot product for every pair $(i, j)$ over sorted sparse rows and columns is correct. It still visits all $mn$ pairs, including those that share no index.
- Float totals may miss zero by a rounding error. Agree on a tolerance before you drop small values.

**How to say it in the interview:**

1. "I will confirm the shapes first. `a` is m by k, `b` is k by n, and the result is m by n. May I assume lists of rows in and out?"
2. "The baseline is three loops and costs m times k times n. Most of those products are zero on this input."
3. "A term counts only if both factors are nonzero, and they share the index t. So for each nonzero cell of `a` in column t, I only need the nonzero cells of row t of `b`."
4. "I will index the rows of `b` once, then add scaled rows into the output." Write the code and trace Example 1 by hand.
5. "The time is the input scan, the output size and the number of nonzero pairs that meet. I will test an all-zero row, a cancelling pair and a shape mismatch."
6. "For real sparse storage I would build from coordinate entries and convert to CSR, because this method reads both matrices by row."
