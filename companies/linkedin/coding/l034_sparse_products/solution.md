# l034 solution: Sparse vector and sparse matrix products

**Clarifying questions:**

- When a cell is set twice, does the new value replace the old one? I assume yes. Some libraries add repeated coordinates.
- Does setting a cell to zero clear it? I assume yes, because the memory must follow the nonzero cells.
- Is the workload mostly building, mostly reading single cells, or mostly products? This decides the layout.
- Which matrix does $M \times N$ refer to? I read the bar as "the work depends on the nonzero cells".
- Should the result be sparse too? The signature returns a `SparseMatrix`, so yes.

**Notation:** Let $A$ be $M \times K$ and $B$ be $K \times N$. Let $\mathrm{nnz}(X)$ be the number of nonzero cells of $X$. For a vector pair, $k_1$ and $k_2$ are the two counts of nonzero cells. Let $F$ be the number of pairs $(A_{ik}, B_{kj})$ in which both cells are nonzero.

**Brute force:** The dense dot product reads all $n$ positions, so it takes $O(n)$ time. The dense matrix product uses three nested loops and takes $O(MKN)$ time and $O(MN)$ memory for the result. Almost all of these steps multiply by zero. The source says that this version fails the round even when the answer is right.

**Optimal approach:** Store only nonzero cells, and only touch pairs of cells that can meet.

*Vector:* The cells change one by one, so I keep a dictionary from index to value. `set` and `get` take $O(1)$ expected time, and setting a zero deletes the entry. `dot` loops over the vector with fewer entries and looks up each index in the other one.

*Matrix:* I keep a dictionary of rows, and each row is a dictionary from column to value. A row that loses its last cell is deleted, so no part of the layout grows with $M$ or $N$.

*Product:* The key insight is to build the result one row at a time. The usual formula takes a row of $A$ and a column of $B$, but $B$ is stored by rows. The same sum can be grouped in another way:

$$(AB)_{i,*} = \sum_{k :\, A_{ik} \neq 0} A_{ik} \, B_{k,*}$$

Row $i$ of the result is a weighted sum of a few rows of $B$. For each nonzero $A_{ik}$, the code finds row $k$ of $B$ with one dictionary lookup. It then adds $A_{ik} B_{kj}$ into a dictionary keyed by column $j$. When row $i$ of $A$ is finished, the code drops the sums that are zero and stores the rest. This method is known as Gustavson's algorithm. Every inner step multiplies two nonzero numbers.

*Less memory:* The dictionaries are the quick version, and they cost much more memory per cell than arrays. When the interviewer keeps pushing on memory, I move to compressed sparse rows, usually called CSR. It has three arrays: `data` for the values, `indices` for the columns, and `indptr` for the place where each row starts. `to_csr` builds them. The product method stays the same, because it only needs "give me row $k$ of $B$".

**Why it is optimal:**

- *Dot product on sorted lists:* Suppose that the first index list is $a_i = 2i$ and the second is $b_i = 2i + 1$, for $i = 0, \dots, k-1$. The answer is 0. Changing any single $a_i$ to $2i + 1$ keeps the list sorted and creates a match with $b_i$. Changing any single $b_i$ to $2i$ does the same with $a_i$. An algorithm that skips one stored index can therefore be wrong, so this layout needs $\Omega(k_1 + k_2)$ reads when the counts are equal.
- *Dot product with dictionaries:* A correct algorithm must look at every cell of the smaller vector when all of its indices also appear in the larger one, because each of those values changes the answer. That gives $\Omega(\min(k_1, k_2))$, and the code matches it in expected time.
- *Matrix product:* Any algorithm must write each of the $\mathrm{nnz}(AB)$ result cells. It must also read every nonzero $A_{ik}$ whose row $k$ in $B$ is not empty, because changing that value changes the result. A method that forms each elementary product separately also needs $F$ multiplications, and this code does exactly $F$. $F$ is not a lower bound for all algorithms, because methods such as Strassen's combine products. I would not call the matrix method optimal without that condition.
- *The bar of $M \times N$:* A result with $MN$ nonzero cells takes $\Omega(MN)$ time to write. The bar can therefore hold only when the data is sparse enough. The honest claim is that the cost follows $F$ and the nonzero counts.

**Complexity:** These are expected times, because the code uses dictionaries.

| Operation | Time | Extra memory |
| --- | --- | --- |
| `set`, `get` | $O(1)$ | $O(1)$ |
| `SparseVector.dot` | $O(\min(k_1, k_2))$ | $O(1)$ |
| `SparseMatrix.matmul` | $O(\mathrm{nnz}(A) + F)$ | the result, plus one dictionary for a result row |
| `entries` with $z$ cells | $O(z \log z)$ | $O(z)$ |
| `to_csr` with $z$ cells | $O(M + z \log z)$ | $O(M + z)$ |
| `CompressedVector` or `CompressedMatrix` from a dense list | one step per cell | the nonzero cells |
| `from_entries` with $z$ entries | $O(z \log z)$ | $O(z)$ |
| `CompressedVector.dot` | $O(k_1 + k_2)$ | $O(1)$ |
| `CompressedMatrix.multiply` | $O(\mathrm{nnz}(A) + \mathrm{nnz}(B) + F \log N)$ | the result, plus one dictionary for a result row, plus one entry per nonempty row of $B$ |
| `multiply_vector` | $O(\mathrm{nnz}(A) + k)$ for $k$ nonzero cells in the vector | $O(k)$ plus the result |

The source states the cost of `matmul` as $\mathrm{nnz}(A)$ times the average number of nonzero cells per column of $B$. The method that it describes walks rows of $B$, so the right factor is the number of cells per row of $B$. The exact count is $F = \sum_{A_{ik} \neq 0} \mathrm{nnz}(B_{k,*})$. It equals $\mathrm{nnz}(A)$ times the average row only when the cells of $A$ do not favor the heavy rows of $B$.

The $\log N$ factor in `multiply` comes only from sorting the columns of each result row. A row has at most $N$ distinct columns, and all rows together have at most $F$ of them.

**Variants:**

1. **Three arrays:** `to_csr` walks the rows in order, sorts the columns of each row and records where each row ends. `indptr` has $M + 1$ items, so an empty row shows up as two equal neighbors. For $10^9$ rows this array alone is too large, and variant 2 removes it.
2. **Read-only classes:** `CompressedVector` stores two parallel lists, the indices in increasing order and the values. Its `dot` walks through both index lists with one pointer each. When the two indices differ, the smaller one has no partner left in the other list, so its pointer moves. The source recommends this two-pointer merge when time is short, because it is easy to write without errors. `CompressedMatrix` is CSR without the empty rows. It keeps a short list of the row numbers that have cells, so its memory does not depend on $M$. It stores $2\,\mathrm{nnz} + 2R + 1$ numbers, where $R$ is the number of nonempty rows. A list of triples stores $3\,\mathrm{nnz}$ numbers, so the compressed form is smaller when $\mathrm{nnz} > 2R + 1$.
3. **Uneven sizes:** `dot_uneven` takes each index of the small vector and runs a binary search in the large one. The search starts where the last one ended, because both lists are sorted. This takes $O(k_{\min} \log k_{\max})$ time. The code first compares that estimate with $k_1 + k_2$ and uses the two-pointer walk when the walk is cheaper.
4. **Matrix times vector:** `multiply_vector` puts the vector into a dictionary and takes the dot product of each stored row with it. A separate two-pointer walk for each row would read the vector again and again, which could cost $O(Rk)$ on top of the cells of the matrix.
5. **Result too large for memory:** `product_rows` is a generator that gives one finished row at a time. `multiply` uses the same generator, so the compressed classes have only one implementation of the arithmetic. The shape check sits in a plain function outside the generator. A check inside the generator would run only at the first `next()`.

**Follow-ups:**

1. **Layouts:** No layout is best at everything, so I match it to the workload.

   | Layout | Set one cell | Read one cell | `dot` | `matmul` | Memory |
   | --- | --- | --- | --- | --- | --- |
   | Sorted `(index, value)` pairs | $O(k)$, because later pairs shift | $O(\log k)$ with binary search | $O(k_1 + k_2)$ | needs a search for each row | low |
   | Map from index to value | $O(1)$ expected | $O(1)$ expected | $O(\min(k_1, k_2))$ expected | good with one map per row | high |
   | CSR or CSC | $O(\mathrm{nnz} + M)$, because cells and row starts shift | $O(\log k)$ inside one row or column | $O(k_1 + k_2)$ for two rows | good, rows are found in $O(1)$ | lowest when rows hold several cells |

   A map gives its entries in no useful order, so output in index order needs a sort. CSR gives fast access to rows, and CSC gives fast access to columns. The source expects a list of coordinates as the baseline and CSR or CSC as the end state. I measured one random 10,000 by 10,000 matrix with 100,000 cells in Python. The dictionary of dictionaries took 4.9 MB without counting the value objects. Three typed arrays from the `array` module took 1.2 MB with the values, and three coordinate arrays took 1.6 MB.
2. **Fill-in:** Take two independent random matrices with inner size $K$ and a fraction $p$ of nonzero cells. A result cell stays empty only when all $K$ pairs miss, so its chance of being nonzero is about $1 - (1 - p^2)^K$, if exact cancellation is ignored. For $K = 10{,}000$ and $p = 0.01$ this is 63 percent, although each input is only 1 percent full. For $p = 0.001$ the first product is 1 percent full, which is ten times denser than the inputs. Multiplying again by independent matrices of the same kind gives about 9 percent and then 61 percent. Structure can change this a lot. One full column in $A$ and the matching full row in $B$ give a completely full result unless sums cancel, while two diagonal matrices never fill in.
3. **Libraries:** This answer is from memory, and I did not run SciPy for it. `coo_matrix` holds three parallel arrays of rows, columns and values. It is good for building, and it allows repeated coordinates, which are added together when it is converted. `csr_matrix` is good for row slices, for a matrix times a vector and for products, but inserting a cell is expensive. `csc_matrix` is the same for columns. `lil_matrix` and `dok_matrix` are meant for setting cells one by one. Converting between COO and CSR, or between CSR and CSC, takes about $O(\mathrm{nnz} + M)$ or $O(\mathrm{nnz} + \max(M, N))$ time, because it is a counting sort by row or column. The common pattern is to build in COO, convert once and then multiply in CSR.
4. **Recommender training:** An embedding lookup is a product of a sparse matrix and a dense one. Let $S$ be a batch of $b$ examples over $V$ ids, with a 1 where an example contains an id, and let $E$ be the $V \times d$ table. Then $SE$ sums the rows of $E$ for each example, and it costs $O(\mathrm{nnz}(S) \cdot d)$ instead of $O(bVd)$. The gradient with respect to $E$ is $S^\top G$, where $G$ is the gradient with respect to the output. Only the rows of ids that appear in the batch are nonzero. So I store the gradient as a list of ids with one dense row per id, and I add the rows of repeated ids. The optimizer then updates only those rows. Momentum and weight decay would normally touch every row, so sparse versions apply them only to the rows in the batch, which changes the result slightly. Across machines, workers exchange ids and rows, because summing full dense gradients would move the whole table.
5. **Dense product:** The sparse product loses when the matrices are not very sparse. A dense kernel reads memory in order and uses vector instructions, while the sparse one follows indices to scattered places. I would compute $F$ first, which takes one pass over the cells of $A$ and the row lengths of $B$. I would then compare $F$ with $MKN$ and measure the crossover on the target machine.
6. **Scale:** Rows of the result are independent, so workers can take different rows of $A$ and share $B$ as read-only data. The split should balance $F$ per worker, because equal row counts can hide one very heavy row. In CPython I would use processes or a native library, since threads do not speed up this pure Python loop under the standard global lock. On a cluster, I would join $A$ by column with $B$ by row on the key $k$, and then add the partial products by $(i, j)$. If $B$ fits in the memory of each worker, sending a copy of $B$ to every worker avoids the shuffle. A very frequent $k$ makes one reducer slow, so I would split that key into parts.
7. **Updates:** Inserting a cell into the three arrays shifts the later cells, which costs $O(\mathrm{nnz} + M)$. I would keep the dictionary layout as a small buffer of new values in front of the arrays. Before the next product, I would merge the buffer into the arrays. If updates and products alternate one by one, the dictionary of rows from the base problem is simpler, and it uses more memory.
8. **Rounding:** The code drops a cell only when its sum is exactly 0. With floats, a sum such as `0.1 + 0.2 - 0.3` gives about $5.6 \times 10^{-17}$, so a cell that is zero on paper can stay. The result is still correct to rounding, but it holds extra cells. A tolerance is a decision for the caller, because a small value may be meaningful. I would offer a separate pruning step with an explicit threshold.

**Pitfalls:**

- Building a dense matrix anywhere fails the round, even as a temporary step.
- `set` with a zero must delete the cell. Otherwise a long run of updates leaves stored zeros, and the memory no longer follows the nonzero cells.
- Deleting the last cell of a row should also delete the row, or empty dictionaries pile up.
- A Python dictionary does not give memory back when entries are deleted. I set 200,000 cells of a vector and cleared them all, and the table stayed at 10.5 MB. If many cells are cleared at once, copy the remaining entries into a new dictionary.
- Sums can cancel to zero. The filter has to run after the whole row is added.
- A dictionary accepts any key, so an index outside the shape would be stored without an error. The code checks every index.
- An array of $M + 1$ row starts breaks the $10^9 \times 10^9$ example. Keeping only the nonempty rows avoids that.
- Adding into `sums` and into the stored rows of $B$ by mistake would change an operand. The product must write only to new dictionaries.
- Taking the dot product of every row of $A$ with every column of $B$ still costs one step per result cell, even when both are stored sparsely.
- An infinity or a NaN times a skipped zero should be NaN under the float rules. Sparse code would lose that, so I reject such values at the start.
- The result must have the outer shape $M \times N$, even when it has no cells.

**How to say it in the interview:**

1. "I will confirm two rules first. Setting a cell twice replaces the value, and setting a zero clears the cell."
2. "Cells change one by one, so I start with a dictionary from index to value. The dot product loops over the smaller vector and looks up the other one."
3. "For a matrix I keep one dictionary per nonempty row, so memory follows the nonzero cells and does not depend on the dimensions."
4. "For the product I avoid row times column. Each result row is a weighted sum of rows of B, so I add those rows into a dictionary and every multiplication uses two nonzero numbers."
5. "The cost is the nonzero cells of A plus the number of matching pairs. If the result itself is full, no method can beat M times N."
6. "If you want less memory, I convert to CSR, which has three arrays: values, columns and row starts. I can sketch it on a small matrix."
7. "I will dry run a case where two terms cancel, and then an overwrite, a cleared cell and a shape mismatch. After that I can discuss fill-in, library formats, or embedding tables."
