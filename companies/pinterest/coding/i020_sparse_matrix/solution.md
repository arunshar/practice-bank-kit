# i020: Sparse matrix class, solution

**Clarifying questions:**

- How large are the dimensions, and about how many cells are non-zero?
- Does the input arrive as a full grid or as triples? If it is triples, do I also receive the shape?
- Can one cell appear twice in the triples, and can a triple hold a zero?
- Does `A * B` mean the matrix product or the cell-by-cell product?
- What should happen when the shapes do not fit?
- Are the values integers or floats?
- Does the matrix change after it is built, or do we only read it?

**Brute force:** Write $A$ as $m \times k$ and $B$ as $k \times n$. Store full grids, add cell by cell in $O(mk)$, and multiply with three nested loops in $O(mkn)$. The storage is $O(mk + kn + mn)$ with the result. This breaks the rule in the question, because nearly all of that work and memory goes to zeros. A second slow method keeps the triples but compares every triple of $A$ with every triple of $B$. It takes $O(\mathrm{nnz}(A) \cdot \mathrm{nnz}(B))$, where $\mathrm{nnz}$ counts the non-zero cells.

**Optimal approach:** Keep the shape and a dictionary from `(row, col)` to the non-zero value. A missing key means zero.

1. **Print:** Start from a grid of zeros and write the stored cells into it. This step has to touch every cell, because the output itself has every cell. Adding and multiplying do not.
2. **Add:** Copy the cells of $A$, then add each cell of $B$ to the copy. Delete a cell when its sum becomes zero.
3. **Multiply:** The product is $C_{ij} = \sum_k A_{ik} B_{kj}$. A term counts only when both factors are non-zero, and both factors share the index $k$. So the cell $(i, k)$ of $A$ needs exactly the stored cells in row $k$ of $B$.
   - Group the cells of $B$ by row once.
   - For each cell $(i, k)$ of $A$, walk over the group of row $k$ and add $A_{ik} B_{kj}$ to the total of $(i, j)$.
   - Remove the totals that ended at zero.

In Example 3, the cell $(1, 0) = 4$ of $A$ meets only the cell $(0, 1) = -3$ of $B$ and gives $-12$. The cell $(1, 1) = 7$ meets only $(1, 1) = 1$ and gives $7$. Their total at $(1, 1)$ is $-5$. The dense loops would do 27 multiplications on this input, and this method does 3.

**Why it is optimal:** Let $F$ be the number of pairs that meet, $F = \sum_{(i,k)} \mathrm{nnz}(B_{k})$, where the sum runs over the stored cells of $A$ and $B_k$ is row $k$ of $B$.

- Addition must read every stored cell of both inputs, because changing one unread value changes the answer. This gives $\Omega(\mathrm{nnz}(A) + \mathrm{nnz}(B))$, and the method matches it in expected time.
- Multiplication forms exactly the $F$ products with two non-zero factors. Any method that adds up the defining sum term by term needs each of them.
- $F$ is not a lower bound for every algorithm. Strassen's method combines cells before it multiplies, and it uses fewer multiplications on large dense inputs.

**Complexity:** The times are expected times, because they rely on hashing. $R$ is the number of cells in the result.

| Operation | Time | Extra space |
|---|---|---|
| Build from triples | $O(\mathrm{nnz})$, zeros in the input included | $O(\mathrm{nnz})$ |
| Build from a grid | $O(mk)$, since every cell is read | $O(\mathrm{nnz})$ |
| `get` | $O(1)$ | $O(1)$ |
| `triples` | $O(\mathrm{nnz} \log \mathrm{nnz})$ for the sorting | $O(\mathrm{nnz})$ |
| `to_dense` and `print` | $O(mk)$ | $O(mk)$ |
| `add` | $O(\mathrm{nnz}(A) + \mathrm{nnz}(B))$ | the same bound |
| `multiply` | $O(\mathrm{nnz}(A) + \mathrm{nnz}(B) + F)$ | $O(\mathrm{nnz}(B) + T)$ |

$T$ is the number of result cells that receive at least one term, before zero totals are removed, so $R \le T \le F$. With no zeros at all, $F = mkn$ and the method does the same number of multiplications as the dense loops.

**Variants:**

1. **Triple lists in and out:** Turn each list into the same dictionary, run the same two steps, and sort the result into triples. The class and the two functions share their arithmetic, so the logic exists once. Sorting adds $O(R \log R)$. Without shapes, a mismatch cannot be detected. For example, a cell in column 9 of $A$ may meet nothing because $B$ is all zero in row 9, or because $B$ has no row 9. Say this aloud and ask for the shapes. The shape is also needed to print, because the triples of Example 1 do not reveal its empty last row and column.

**Follow-ups:**

1. **Which other layouts exist?** The choice depends on how the matrix is used.
   - A dictionary of cells gives fast reads and writes of single cells. It has a high memory cost per cell, and it cannot list one row without a scan.
   - A list of triples, called coordinate format or COO, is simple to build and to send. Finding one row needs a scan or a sort.
   - Compressed sparse row, or CSR, keeps the values in row order, their columns, and $m + 1$ positions that say where each row starts. It is compact and gives each row as one slice, which is what multiplication wants from $B$. Inserting a cell is slow, because later cells must shift. The $m + 1$ positions are a waste when almost all rows are empty.
   - A dictionary from row to a small dictionary of columns skips the grouping step and still handles huge dimensions. I would pick it if multiplication were the main use.
   - A common plan is to build in COO or a dictionary and convert to CSR before heavy arithmetic.
2. **When is dense better?** Dense code reads memory in order and can use vector instructions. A triple needs three numbers per cell, so at one third non-zero cells even the plain triples save nothing, if all numbers have the same size. A Python dictionary loses earlier. The speed crossover depends on the machine, so I would measure it.
3. **How do you support updates?** Add `set(row, col, value)`. It checks the index, stores a non-zero value and deletes the key when the value is zero. With the cell dictionary this is $O(1)$ expected. If I had cached the row groups of $B$ for repeated products, a write would also have to update or drop that cache.
4. **What changes with floats?** Terms that cancel on paper may leave a tiny remainder, so an exact zero test can keep cells that should be gone. I would keep the exact test by default and offer a tolerance as a separate cleanup step, because dropping small values changes the result. The order of additions can also change the last digits. I would reject or define NaN and infinity, because $0 \times \infty$ is not zero and the method skips that product.
5. **What if the matrices do not fit on one machine?** Treat the product as a join and a sum. Send the cells of $A$ by column $k$ and the cells of $B$ by row $k$ to the same worker, form the products, then group by $(i, j)$ and add. Add partial totals on each worker first, to send less data. An index $k$ that is heavy on both sides overloads one worker, so split its cells over several workers. For addition, partition both matrices by `(row, col)` and add each part on its own.

**Pitfalls:**

- Three loops over `rows`, `cols` and the inner index give the right answer and defeat the purpose of the class. The source names this as the place where candidates stumble under time pressure.
- Terms of a product can cancel, so remove zero totals at the end. A total can reach zero halfway and then change again, so a zero in the middle proves nothing.
- A cell can cancel in addition too. The compressed form lists non-zero cells only.
- `[[0] * cols] * rows` repeats one row object, so one write shows up in every row of the printed grid.
- `add` must copy the cells first. Otherwise `A.add(B)` changes `A`.
- A negative index reads from the end of a Python list without an error, so check indices when the matrix is built.
- Keep the shape. Triples alone lose empty rows and columns at the edges.
- The resume part takes about 15 of the 60 minutes. Prepare a short project summary so that it does not use coding time.

**How to say it in the interview:**

1. "I will confirm the inputs first. Do I get the shape, can a cell repeat, and is this the matrix product?"
2. "I will store the shape and a dictionary from row and column to value. A missing key means zero, so memory follows the non-zero cells."
3. "Print fills a zero grid. Add copies one side and merges the other, and it drops a cell that sums to zero." Write these parts quickly, because they are short.
4. "For multiply, a term needs both factors, and they share the index k. So I group B by row, and each cell of A in column k visits only row k of B."
5. "I will trace the 3 by 3 example, then test a cancelling cell, a non-square product and a shape mismatch."
6. "Add costs the two cell counts. Multiply costs those plus the number of pairs that meet. For many products on fixed matrices I would convert to CSR."
