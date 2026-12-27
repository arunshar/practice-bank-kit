# b044: Multiply two sparse matrices, solution

**Clarifying questions:**

1. How are the matrices stored? The report does not say. I start with dense lists of rows, and I ask whether triplets or compressed rows are expected.
2. Should the output be dense or sparse? The practice format returns a dense matrix.
3. Are the values integers, and how large can a sum get? This decides the integer width in a language with fixed-size types.
4. Which matrix is sparse? The method gains when either one is sparse, and it gains most when both are.
5. Can a matrix be empty, or can the sizes disagree? I raise an error in both cases.

**Brute force:** Compute each cell from its definition with three nested loops. This takes $O(mkn)$ time and $O(1)$ extra space besides the output. At the practice limits, that is $200^3 = 8 \cdot 10^6$ multiplications, and most of them multiply by zero. The tests use this method as the reference answer.

**Optimal approach:** The key insight is to look at one entry of $A$ at a time and ask where it goes. The entry $A[i][t]$ is multiplied only by row $t$ of $B$, and the results land only in row $i$ of $C$. If $A[i][t]$ is zero, the whole step can be skipped. If it is nonzero, only the nonzero entries of row $t$ of $B$ matter.

1. Read $B$ once. For each row, keep a list of its nonzero `(column, value)` pairs.
2. Scan $A$ row by row, and skip each zero.
3. For each nonzero $A[i][t]$, go through the stored pairs `(j, value)` of row $t$, and add `A[i][t] * value` to `C[i][j]`.

This order is often called Gustavson's method, or row-by-row multiplication. Here is the full trace on the source example. The stored rows of $B$ are `[(0,7)]`, `[]` and `[(2,1)]`.

| Entry of A | Stored row of B | Update |
|---|---|---|
| `A[0][0] = 1` | row 0: `[(0,7)]` | `C[0][0] += 7` |
| `A[1][0] = -1` | row 0: `[(0,7)]` | `C[1][0] += -7` |
| `A[1][2] = 3` | row 2: `[(2,1)]` | `C[1][2] += 3` |

The method uses 3 multiplications here, and the brute force uses $2 \cdot 3 \cdot 3 = 18$.

**Why it is optimal:** Let $T$ be the number of pairs of nonzero entries $A[i][t]$ and $B[t][j]$ that share the index $t$. If column $t$ of $A$ has $a_t$ nonzero entries and row $t$ of $B$ has $b_t$, then $T = \sum_t a_t b_t$. The argument has two parts.

- **Reading and writing:** Dense input can force any correct algorithm to read every entry. Take $A$ and $B$ with all entries equal to 1. If the algorithm skips one entry, change that entry to 2. At least one cell of the product then changes, but the algorithm gives the same answer, so it is wrong on one of the two inputs. Writing the output takes $mn$ steps. This gives a worst-case bound of $\Omega(mk + kn + mn)$ for dense input and output.
- **Multiplying:** The method forms exactly the $T$ products whose two factors are both nonzero. Any method that forms each nonzero product separately needs the same $T$ multiplications.

The second part is not a lower bound for every algorithm. Strassen's method combines terms and multiplies two dense $n$ by $n$ matrices in about $O(n^{2.81})$ time. The row method is therefore the right choice for sparse input, and it is not the fastest known method for large dense input.

**Complexity:** Let $z_A$ and $z_B$ be the numbers of stored entries of $A$ and $B$. The hash map times are expected times.

| Function | Time | Extra space without the output |
|---|---|---|
| `multiply` | $O(mk + kn + mn + T)$ | $O(k + z_B)$ |
| `multiply_triplets` | $O(z_A + z_B + T + r \log r)$, where $r$ cells receive a product | $O(z_A + z_B + r)$ |
| `multiply_csr` | $O(m + k + z_A + z_B + T + \sum_i r_i \log r_i)$, where output row $i$ has $r_i$ touched cells | $O(\max_i r_i)$ |
| `sparse_dot` | $O(\lvert u \rvert + \lvert v \rvert)$ | $O(1)$ |
| `multiply_vector` | $O(m + k + z_A)$ | $O(1)$ |
| `count_multiplications` | $O(mk + kn)$ | $O(k)$ |

For fully dense matrices, $T = mkn$, so the worst case equals the brute force. If each entry is nonzero with probability $p$, independently, the expected value of $T$ is $p^2 mkn$. At $p = 0.01$, that is one product in ten thousand.

**Variants:**

1. **Triplet input:** Add up repeated cells first, and group the entries of $B$ by row in a hash map. For each entry `(i, t, value)` of $A$, look up row $t$ and add each product to a hash map with the key `(i, j)`. The cost does not depend on the matrix sizes, so sizes of $10^{12}$ are fine. Remove the cells that cancelled to zero, and sort the rest.
2. **Compressed rows:** The same loop works, because CSR already stores each row as a list of pairs. Row $t$ of $B$ occupies the positions `row_starts[t]` to `row_starts[t+1] - 1`. Build each output row in a small hash map, sort its columns, and append them to the output lists. A dense array of length $n$ with a list of touched columns is a common alternative to the hash map. It avoids hashing, and it needs $O(n)$ space per worker.
3. **One row times one column:** Use one pointer in each sorted list. Move the pointer with the smaller index, and multiply when the indices are equal. If one list is much shorter, look up each of its indices in the longer list with binary search. Using this method for every cell of a full product costs $O(n z_A + m z_B)$ time, because each of the $mn$ cells needs its own scan. The row method avoids the cells that receive nothing.

**Follow-ups:**

1. **Many vectors:** Store $A$ once in CSR form. Each product then reads each stored entry once, and it costs $O(m + z_A)$ after the input checks. Rows are independent, so the work splits easily across threads. If the vectors arrive together, stack them as the columns of a dense matrix and process several at once, because this reads $A$ from memory fewer times. If the vector is also very sparse, store $A$ by columns and visit only the columns where the vector is nonzero. The function `multiply_vector` shows the basic case.
2. **Predicting the work:** Count the nonzero entries in each column of $A$ and each row of $B$, and compute $T = \sum_t a_t b_t$. This costs one read of the input, and `count_multiplications` does it. Compare $T$ with $mkn$. A dense library multiplies faster per operation, because it uses vector instructions and reads memory in order. Sparse code follows index lists. The sparse method is therefore better only when $T$ is well below $mkn$, and I would measure the crossover point on the target machine. A sparse input can also give a dense output. One full column times one full row fills every cell.
3. **Matrices larger than memory:**
   - On one machine, read $A$ row by row from disk and keep $B$ in memory in CSR form. If $B$ does not fit, split it into blocks of rows that do. Multiply $A$ by each block and add the partial results.
   - On many machines, if $B$ is small, copy it to every machine and split $A$ by rows. No other exchange is needed.
   - If both are large, join them on $t$. Send each entry of $A$ to the machine that owns its column $t$, and each entry of $B$ to the machine that owns its row $t$. That machine emits `(i, j, product)`. A second exchange groups by `(i, j)` and adds.
   - Add products locally before the second exchange, because this cuts network traffic. Watch for a few values of $t$ with a very large $a_t b_t$. Split those across machines, because one machine would otherwise do most of the work.
4. **Many cores:** Each output row depends on one row of $A$ and on read-only data from $B$. Give each thread its own rows and its own accumulator, so that no locks are needed. Do not split by equal row counts, because a few rows can hold most of the work. The work of row $i$ is the sum of $b_t$ over the nonzero entries $A[i][t]$, so split by that number or let threads take small batches of rows. For CSR output, use two passes. The first pass counts the nonzero cells of each row, a running sum gives the row starts, and the second pass writes the values in parallel.

**Pitfalls:**

- `[[0] * n] * m` creates one row and repeats it `m` times, so an update to one row shows up in all of them. Build each row separately.
- Writing `C[i][j] = product` in place of `+=` passes the source example, because each cell there gets at most one product. It fails as soon as two products land in one cell.
- Skipping zeros only in $A$ still costs $n$ steps for each nonzero of $A$. Store the nonzero pairs of $B$ as well.
- Nonzero products can cancel, as in `[[1,1]]` times `[[5],[-5]]`. A sparse output has to drop those cells after the sums are complete.
- A cell can reach $200 \cdot 10^4 \cdot 10^4 = 2 \cdot 10^{10}$, which does not fit in a signed 32-bit integer. Use 64-bit sums in C++ or Java. Python integers do not overflow.
- A negative column index in a triplet or CSR input reads from the end of a Python list with no error. Check each index before using it.

**How to say it in the interview:**

1. "First I want to confirm the storage format. I will assume dense lists of rows, and I can switch to triplets or compressed rows."
2. "The direct method takes $O(mkn)$ time, and most of its multiplications have a zero factor."
3. "An entry $A[i][t]$ meets only row $t$ of $B$, and it adds only to row $i$ of $C$. So I store the nonzero pairs of each row of $B$, and I skip the zeros of $A$."
4. "The time is $O(mk + kn + mn + T)$, where $T$ counts the pairs of nonzero entries that meet. If the matrices are dense, $T$ is $mkn$, so the worst case is no better than the direct method."
5. "I will trace the example. The method does 3 multiplications, and the direct method does 18."
6. "I will test an all-zero matrix, products that cancel, a 1 by 1 case, and sizes that do not match. With compressed input the loop stays the same, and I would build the output row by row."
