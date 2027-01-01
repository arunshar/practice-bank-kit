# w076: Solution

Below, the matrix has $R$ rows, $C$ columns and $z$ nonzero cells.

**Clarifying questions:**

- Is the vector a column on the right and a row on the left? Confirm which dimension each vector must match.
- How does the matrix arrive: as triples, as dense rows, or from a file?
- Does the matrix change between products, or is it built once and used many times?
- Which product is called more often?
- Can the same cell appear twice, and do repeats add up or count as an error?

**Brute force:** Store all cells and use two nested loops. Each product costs $O(RC)$ time, and the memory is $O(RC)$. Almost every step multiplies by zero. The tests use this as the reference.

**Optimal approach:** Store the nonzero cells row by row in three lists. This layout is called compressed sparse row, or CSR.

- `values` holds the nonzero values, row after row.
- `columns` holds the column of each value.
- `row_start`, which is often called `row_ptr`, has $R + 1$ numbers. Row $r$ owns the positions from `row_start[r]` up to, but not including, `row_start[r + 1]`.

The constructor counts the cells of each row and turns the counts into running totals. That gives `row_start`.

*Right product:* For each row, add `values[p] * v[columns[p]]` over the positions of the row. Each output number is one finished sum.

*Left product:* Do not look for the cells of a column, because this layout has no quick way to find them. Go row by row instead. Row $r$ adds $v_r$ times its cells to the output, so each cell adds `v[r] * values[p]` to `result[columns[p]]`. A row with $v_r = 0$ can be skipped.

Both products visit each stored cell at most once. So one CSR copy already gives the required time in both directions. The difference between the directions is in the memory access, which follow-up 2 explains.

**Why it is optimal:** Consider the right product when every $v_c$ is nonzero. Changing one stored value changes the result, so a correct method must read all $z$ values. It must also write $R$ numbers, and it must read each $v_c$ whose column has a stored cell. The same argument holds for the left product with rows and columns exchanged. The methods use $O(z + R + C)$ time. That matches this bound when every row and every column has a stored cell. Otherwise the code still reads the whole vector once to check it.

**Complexity:**

| Operation | Time | Memory |
|---|---|---|
| Build from $t$ triples | $O(t \log t + R)$ | $2z + R + 1$ numbers kept |
| Build from dense rows | $O(RC)$ | $O(RC)$ while building, $2z + R + 1$ kept |
| `right_multiply`, `left_multiply` | $O(z + R + C)$ | the output |
| `transpose` | $O(z + R + C)$ | the new matrix |
| `TwoWaySparseMatrix` | $O(z + R + C)$ per product, also on the first left product | $4z + R + C + 2$ numbers after the first left product |
| `EditableSparseMatrix.set` | $O(1)$ expected | $O(z)$ dictionary entries |
| `EditableSparseMatrix` products | $O(z + R + C)$ expected | the output |

Building from dense rows passes every cell as a triple, zeros included. These triples are already in order, and Python's sort needs only linear time for a sorted list. For large dense input, drop the zeros before the list is built, so that the extra memory is $O(z)$.

**Variants:**

1. **Separate output numbers:** Keep a second copy that is stored column by column. This layout is called compressed sparse column, or CSC. It equals the CSR layout of the transposed matrix, so the left product becomes a right product on that copy. The source expects this answer when both products must be fast. The code builds the copy on the first left product, so a caller who never needs it does not pay. The price is about twice the memory. If several threads may make the first call, build the copy in the constructor or use a lock.
2. **Transpose:** Count the cells of each column and turn the counts into running totals. They tell where each new row starts. Then walk over the old rows in order and put each cell into the next free place of its new row. Because the old rows come in increasing order, each new row is sorted without a sort step.
3. **Changing cells:** Use a dictionary that maps a row to a dictionary from column to value. A write costs $O(1)$ expected time. In CSR, a new cell would shift all later cells, which costs $O(z)$. The products keep the same cost formula, but the cells are spread over memory. Remove a cell when its value becomes 0, or the store fills with zeros.
4. **Sparse times sparse:** Row $r$ of the product is a weighted sum of rows of the second matrix. For each stored cell $(r, k)$ of the first matrix, add its value times row $k$ of the second one into a dictionary. The work is $O(z_1 + R_1 + F)$ expected time plus the sort of the result cells. Here $F$ is the number of pairs of stored cells that meet. Sums can cancel to zero, and the constructor drops those cells.

**Follow-ups:**

1. *Ways to store the cells.*

   | Layout | Memory | Right product | Left product | Best use |
   |---|---|---|---|---|
   | List of triples (COO) | $3z$ | $O(z + R)$, scattered writes if unsorted | $O(z + C)$, scattered writes | Building a matrix |
   | Compressed rows (CSR) | $2z + R + 1$ | each output is one sum | scattered writes | Many right products |
   | Compressed columns (CSC) | $2z + C + 1$ | scattered writes | each output is one sum | Many left products |
   | Both CSR and CSC | $4z + R + C + 2$ | each output is one sum | each output is one sum | Many products in both directions |
   | Dictionary of dictionaries | several times more per cell | $O(z + R)$ expected | $O(z + C)$ expected | Cells that change |

   I choose CSR for a matrix that is built once. I add the column copy when left products are frequent or must run on many threads.
2. *Cache behavior.* In both products, CSR reads `values` and `columns` from start to end, which is good for the cache and for prefetching. In the right product, the output is written in order, and only the reads of $v$ jump around. In the left product, the reads of $v$ are in order, but the output is updated at scattered places. Each update is a read, an add and a write. When the output is larger than the cache, many updates miss the cache. The CPU must also write the changed cache lines back. The columns inside one row are all different, but a compiler cannot know that. So it seldom uses vector instructions for these updates. The CSC copy turns these scattered updates into scattered reads. A much slower mistake is to search every row for the cells of one column. That repeats the search work for each of the $C$ outputs.
3. *Integer overflow.* One product of two 32-bit integers needs up to 64 bits, and a long sum needs more. Use a 64-bit sum for 32-bit inputs, check the range of the data, and use a 128-bit sum or floats when 64 bits are not enough. Python integers do not overflow.
4. *Many threads.* The right product on CSR splits by rows, because no two threads write the same output number. Give each thread about the same number of stored cells. An equal number of rows can be unfair when a few rows are very full. The left product on CSR has write conflicts. Either give each thread its own output list and add the lists at the end, or use the CSC copy and split by columns.
5. *When dense is better.* CSR stores an index with every value, and it follows indexes instead of reading memory in a straight line. A dense loop uses vector instructions well. If a large part of the cells is nonzero, the dense form can be smaller and faster. I would measure the crossover on the target machine and not quote a fixed percentage.

**Preparation notes from the source:**

- Write both the row and the column version by hand, and practice the walk over `row_start`.
- Prepare the conversion between the two layouts in advance, because it is a likely follow-up.
- Be ready to explain the access pattern in cache terms. The source says that interviewers in this round ask about it in depth.

**Pitfalls:**

- Mixing up the two vector lengths is easy. The right product needs $C$ numbers and the left product needs $R$ numbers.
- `row_start` has $R + 1$ entries. An empty row has two equal neighbors in it, and it must still give a 0 in the output.
- The running totals must be built from counts that are stored one place later. Otherwise every row starts at the wrong position.
- The left product must add into the output and not overwrite it, because several rows can touch one column.
- "Time proportional to the nonzero cells" cannot include the output. A matrix with no stored cells still has $R$ output numbers.
- Saying that CSR cannot do the left product in $O(z)$ steps is wrong. It can, and the cost is in the scattered writes.

**How to say it in the interview:**

1. "The right vector has one number per column and the left vector has one per row. Is the matrix fixed after it is built?"
2. "I accept triples, because that is the easiest input. Then I sort them once and store compressed rows."
3. "For the right product, each row gives one sum. For the left product, I walk the same rows and spread each row over the output."
4. "Both directions visit every stored cell once. The right product writes the output in order, and the left product updates it at scattered places."
5. "If left products are frequent, I also keep the compressed columns. That doubles the memory and removes the scattered writes."
6. "I will test an empty row, a vector with zeros, a wrong vector length and a matrix with zero rows."
