# m069: Multiply two sparse matrices (solution)

The report gives only a title and keywords, so this answer covers the standard matrix problem and the vector form that the title also names. There is no source example to check.

**Clarifying questions:**

- Do the matrices arrive as full lists of rows, or already in a sparse format?
- Should the output be a full matrix or a list of nonzero entries?
- How large are the dimensions, and about what share of the entries is nonzero?
- Are the values integers or floating-point numbers? Can NaN or infinity appear?
- Is one matrix reused for many products? If so, preprocessing it once pays off.
- May I use NumPy or SciPy, or should I write the loops myself?

**Brute force:** Compute each output cell as a dot product of a row of `a` and a column of `b`. The three nested loops cost $O(mkn)$ time and $O(mn)$ output space. They do the same work when nearly every product is 0.

**Optimal approach:** The key insight is to change what the inner loop walks over. Each nonzero `a[i][t]` touches exactly one row of `b`, which is row `t`. It scales that row and adds it into output row `i`. So output row `i` is a weighted sum of rows of `b`, and the weights are the entries of row `i` of `a`. This is called Gustavson's algorithm.

1. Scan `b` once. For each row, keep the list of its nonzero `(column, value)` pairs.
2. For each row of `a`, start an output row of zeros.
3. For each nonzero `x = a[i][t]`, go through the kept pairs of row `t` and add `x * y` to `out[j]`.

A zero in `a` skips a whole row of `b`. A zero in `b` never enters the inner loop.

**Why it is optimal:** Let $P = \sum_t c_t r_t$, where $c_t$ counts the nonzeros in column $t$ of `a` and $r_t$ counts the nonzeros in row $t$ of `b`. $P$ is the number of products with two nonzero factors.

- For full-list input, the worst case needs $\Omega(mk + kn + mn)$ time. Take two matrices of all ones. If the code skips any one input cell, changing that cell changes the output, so the code would be wrong on one of the two inputs. The output itself has $mn$ cells to write.
- A method that forms every nonzero product separately needs $P$ multiplications, and this method does exactly $P$.
- This is not a lower bound for every algorithm. Strassen's method beats $n^3$ multiplications on dense square matrices because it combines entries before it multiplies. Methods of that kind are rarely worth it for very sparse input, and an interviewer does not expect one here.

**Complexity:** Let $z_b$ be the number of nonzeros in `b`.

| Function | Time | Extra space beyond the output |
|---|---|---|
| `multiply` | $O(mk + kn + mn + P)$ | $O(k + z_b)$ |
| `SparseVector.dot` | $O(1 + \min(p + q,\ p \log (q + 1)))$ for $p \le q$ nonzeros | $O(1)$ |
| `multiply_entries` | $O(e_a + e_b + P)$ expected, plus sorting the used rows and the columns in each output row | $O(e_a + e_b)$ plus one output row |
| `compressed_rows_times_vector` | $O(m + s)$ for $s$ stored values | $O(1)$ |

In the table, $e_a$ and $e_b$ are the numbers of input entries. The last row does not depend on $k$, because the code reads only the vector entries that a stored value needs. With no zeros at all, $P = mkn$, so `multiply` then does as much arithmetic as the brute force.

**Variants:**

1. **Sparse vector dot product:** Store the nonzero indices in rising order next to their values. Walk both lists with two pointers, and multiply when the indices match. This costs $O(p + q)$. When one vector has far fewer nonzeros, binary search each of its indices in the longer list for $O(p \log q)$. The class compares the two estimates and picks the cheaper one. A hash map from index to value also works, and it gives $O(p)$ expected time by looping over the shorter vector. Sorted arrays use less memory and read memory in order.
2. **Entry lists in and out:** Group both inputs by row in dictionaries, and use one dictionary as the accumulator for each output row. No step allocates anything of size $m$, $k$ or $n$, so dimensions of $10^9$ are fine. The code drops zeros twice. It drops them after grouping, because repeated input positions can cancel, and again after each output row is summed, because products can cancel.
3. **Compressed rows times a vector:** Each output value sums only the stored values of its row. This format is compressed sparse row (CSR). It is the usual kernel behind iterative solvers and graph propagation.

**Follow-ups:**

1. **Storage format:** Use CSR for both matrices, because the algorithm reads `a` by row and needs fast access to whole rows of `b`. A coordinate list is easy to build and to append to, so I would load data in that form and convert once. Compressed sparse column (CSC) fits when the work goes by column, for example selecting features. If `a` is in CSR and `b` is in CSC, each output cell is a two-pointer dot product. That tests all $mn$ pairs, even the ones with no overlap.
2. **Only one matrix is sparse:** Keep the sparse side in CSR and leave the dense side as an array. Each nonzero `a[i][t]` adds a scaled dense row, so the cost is $O(m + z_a n)$ after conversion, plus $O(mn)$ to write the output. An embedding lookup is the case where each row of `a` has a single 1, and it becomes a plain row copy. A graph layer has the same form, with the adjacency matrix as `a` and node features as `b`.
3. **When dense wins:** A dense kernel reads memory in order, uses vector instructions and works in cache-sized blocks. A sparse kernel loads an index for each value and jumps around in memory. The dense method can therefore win well before the matrix is full. The crossover depends on the hardware and the pattern of nonzeros, so I would measure it on real data.
4. **Many cores:** Output rows are independent, so give each thread its own rows and its own accumulator. Rows can differ greatly in cost, so balance by the number of products per row, which one cheap pass over the row lengths gives. The output sizes are unknown at first. The common fix is two passes, where the first counts nonzeros per output row and the second fills the values. Memory bandwidth often limits the speedup. In pure Python the global interpreter lock also blocks thread speedups in standard builds, so real code would call a compiled library.
5. **Too large for one machine:** Join the two entry lists on the shared index `t`, emit `((i, j), x * y)` for each match, and then sum by `(i, j)`. The first shuffle moves the input and the second moves up to $P$ partial products, so sum locally before the second one. A very common value of `t` creates one overloaded worker. Split that key across several workers and copy the matching row of `b` to each. If `b` fits in memory, send it to every worker and skip the join shuffle.
6. **Floating-point values:** Skipping zeros assumes that `0 * y` is 0. This fails when `y` is NaN or infinity, because the true product is NaN. Addition order also changes the last digits, so compare results with a tolerance. Do not drop tiny values unless the caller asks for a threshold.

**Pitfalls:**

- `[[0] * n] * m` makes `m` references to one row, so a write to one row shows up in all of them.
- The order of loops matters. Checking `if a[i][t] and b[t][j]` inside the brute force saves multiplications, but it still makes $mkn$ checks.
- A negative index in entry data reads from the end of a Python list without an error, so check indices first.
- Swapped dimensions pass unnoticed when every test uses square matrices. Test with 1 by `n` and `m` by 1 shapes.
- A cell can be 0 even though it received nonzero products, so filter after summing.
- For fixed-width integers, a cell can reach $k \cdot \max|a| \cdot \max|b|$. The limits here give $300 \cdot 10^8 = 3 \cdot 10^{10}$, which overflows 32 bits.

**How to say it in the interview:**

1. "I will confirm the input and output formats, the sizes and the share of nonzeros."
2. "The direct method takes a row-by-column dot product for each cell and costs m times k times n, even when almost everything is 0."
3. "Each nonzero in `a` at row i and column t only scales row t of `b` and adds it into output row i. So I will loop in that order."
4. "I first compress each row of `b` to its nonzero pairs. Then the inner loop does one step per nonzero product."
5. Write the code, then trace the 2 by 3 example by hand. Add a cancellation case and a non-square case.
6. "The cost is reading the input, writing the output, and one step per nonzero product. If the data arrives sparse, I would use CSR and a dictionary per output row."
