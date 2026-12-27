# l034 solution: Sparse vector and sparse matrix products

**Clarifying questions:**

- Does the input arrive dense or as coordinates? A dense input costs one step per cell to read. I support both forms.
- Which matrix does $M \times N$ refer to? I read the bar as "the work depends on the nonzero cells". I would confirm this first, because the summary does not say it.
- Can the same coordinate appear twice? Some libraries add the values. I raise `ValueError`, because a silent sum can hide a bug in the caller.
- Do objects change after they are built? I assume that they do not, which allows a compact layout. Follow-up 4 covers updates.
- Should the result be sparse too? The problem says not to build a dense form, so yes.

**Notation:** Let $A$ be $M \times K$ and $B$ be $K \times N$. Let $\mathrm{nnz}(X)$ be the number of nonzero cells of $X$. For a vector pair, $k_1$ and $k_2$ are the two counts of nonzero cells. Let $F$ be the number of pairs $(A_{ik}, B_{kj})$ in which both cells are nonzero.

**Brute force:** The dense dot product reads all $n$ positions, so it takes $O(n)$ time. The dense matrix product uses three nested loops and takes $O(MKN)$ time and $O(MN)$ memory for the result. Almost all of these steps multiply by zero.

**Optimal approach:** Keep the nonzero cells in sorted order, and only touch pairs of cells that can meet.

*Vector:* Store two parallel lists, the indices in increasing order and the values. The dot product walks through both index lists with one pointer each. When the two indices differ, the smaller one has no partner left in the other list, so its pointer moves. When they are equal, the product is added and both pointers move.

*Matrix:* Store the cells row by row in two lists, one for columns and one for values. A third list says where each row starts. This is the compressed sparse row layout, usually called CSR. I also skip empty rows and keep a short list of the row numbers that have cells. The layout then has no part that grows with $M$ or $N$.

*Product:* The key insight is to build the result one row at a time. The usual formula takes a row of $A$ and a column of $B$, but $B$ is stored by rows. The same sum can be grouped in another way:

$$(AB)_{i,*} = \sum_{k :\, A_{ik} \neq 0} A_{ik} \, B_{k,*}$$

Row $i$ of the result is a weighted sum of a few rows of $B$. For each nonzero $A_{ik}$, the code finds row $k$ of $B$ with one dictionary lookup. It then adds $A_{ik} B_{kj}$ into a dictionary keyed by column $j$. When row $i$ of $A$ is finished, the code drops sums that are zero, sorts the columns and appends the row. This method is known as Gustavson's algorithm. Every inner step multiplies two nonzero numbers.

**Why it is optimal:**

- *Dot product:* Suppose that the first index list is $a_i = 2i$ and the second is $b_i = 2i + 1$, for $i = 0, \dots, k-1$. The answer is 0. Changing any single $a_i$ to $2i + 1$ keeps the list sorted and creates a match with $b_i$. Changing any single $b_i$ to $2i$ does the same with $a_i$. An algorithm that skips one stored index can therefore be wrong, so this layout needs $\Omega(k_1 + k_2)$ reads when the counts are equal. The argument does not cover very uneven counts, and variant 1 uses that opening.
- *Matrix product:* Any algorithm must write each of the $\mathrm{nnz}(AB)$ result cells. It must also read every nonzero $A_{ik}$ whose row $k$ in $B$ is not empty, because changing that value changes the result. A method that forms each elementary product separately also needs $F$ multiplications, and this code does exactly $F$. $F$ is not a lower bound for all algorithms, because methods such as Strassen's combine products. I would not call the matrix method optimal without that condition.
- *The bar of $M \times N$:* A result with $MN$ nonzero cells takes $\Omega(MN)$ time to write. The bar can therefore hold only when the data is sparse enough. The honest claim is that the cost follows $F$ and the nonzero counts.

**Complexity:** These are expected times, because the code uses dictionaries.

| Operation | Time | Extra memory |
| --- | --- | --- |
| Constructor from a dense list | one step per cell | the nonzero cells |
| `from_entries` with $z$ entries | $O(z \log z)$ | $O(z)$ |
| `dot` | $O(k_1 + k_2)$ | $O(1)$ |
| `multiply` | $O(\mathrm{nnz}(A) + \mathrm{nnz}(B) + F \log N)$ | the result, plus one dictionary for a result row, plus one entry per nonempty row of $B$ |
| `multiply_vector` | $O(\mathrm{nnz}(A) + k)$ for $k$ nonzero cells in the vector | $O(k)$ plus the result |

The $\log N$ factor comes only from sorting the columns of each result row. A row has at most $N$ distinct columns, and all rows together have at most $F$ of them. If the caller accepts unsorted columns, the factor disappears.

The matrix stores $2\,\mathrm{nnz} + 2R + 1$ numbers, where $R$ is the number of nonempty rows. A list of triples stores $3\,\mathrm{nnz}$ numbers. The compressed form is therefore smaller when $\mathrm{nnz} > 2R + 1$, which means slightly more than two cells per nonempty row on average. In real Python, each list slot is a pointer. I would mention the `array` module or NumPy arrays if the bytes matter.

**Variants:**

1. **Uneven sizes:** `dot_uneven` takes each index of the small vector and runs a binary search in the large one. The search starts where the last one ended, because both lists are sorted. This takes $O(k_{\min} \log k_{\max})$ time. The code first compares that estimate with $k_1 + k_2$ and uses the two-pointer walk when the walk is cheaper. A dictionary for the large vector would give $O(k_{\min})$ expected time per query, but it needs more memory.
2. **Matrix times vector:** `multiply_vector` puts the vector into a dictionary and takes the dot product of each stored row with it. A separate two-pointer walk for each row would read the vector again and again, which could cost $O(Rk)$.
3. **Result too large for memory:** `product_rows` is a generator that gives one finished row at a time. `multiply` uses the same generator, so there is only one implementation of the arithmetic. The shape check sits in a plain function outside the generator. A check inside the generator would run only at the first `next()`.

**Follow-ups:**

1. **Is a list of coordinates enough?** It is the best format for building a matrix, because a new cell is a simple append. It is a poor format for the product. The product keeps asking for row $k$ of $B$. An unsorted list answers that with a full scan, and a sorted list needs a binary search for each question. The list also repeats the row number in every cell. My answer is to accept coordinates as input, sort them once and compress the rows. For one vector, a sorted coordinate list is already the right layout.
2. **When does it lose to a dense product?** It loses when the matrices are not very sparse. A dense kernel reads memory in order and uses vector instructions, while the sparse one follows indices to scattered places. The result can also fill in. One full column in $A$ and a matching full row in $B$ produce a completely full result, unless sums cancel. I would compute $F$ first, which takes one pass over the cells of $A$ and the row lengths of $B$. I would then compare $F$ with $MKN$ and measure the crossover on the target machine.
3. **Many cores or machines?** Rows of the result are independent, so workers can take different rows of $A$ and share $B$ as read-only data. The split should balance $F$ per worker, because equal row counts can hide one very heavy row. In CPython I would use processes or a native library, since threads do not speed up this pure Python loop under the standard global lock. On a cluster, I would join $A$ by column with $B$ by row on the key $k$, and then add the partial products by $(i, j)$. If $B$ fits in the memory of each worker, sending a copy of $B$ to every worker avoids the shuffle. A very frequent $k$ makes one reducer slow, so I would split that key into parts.
4. **Updates between products?** Inserting a cell into the compressed form shifts the later cells, which costs $O(\mathrm{nnz})$. I would keep a dictionary from $(i, j)$ to the new value as a small buffer. Before the next product, I would merge the buffer into the compressed form. If updates and products alternate one by one, a dictionary of row dictionaries is simpler, and it uses more memory.
5. **Rounding errors?** The code drops a cell only when its sum is exactly 0. With floats, a sum such as `0.1 + 0.2 - 0.3` gives about $5.6 \times 10^{-17}$, so a cell that is zero on paper can stay. The result is still correct to rounding, but it holds extra cells. A tolerance is a decision for the caller, because a small value may be meaningful. I would offer a separate pruning step with an explicit threshold.

**Pitfalls:**

- Sums can cancel to zero. The filter has to run after the whole row is added.
- A negative index would silently read from the end of a Python list, so the constructors reject it.
- An array of $M + 1$ row starts breaks the $10^9 \times 10^9$ example. Keeping only the nonempty rows avoids that.
- Taking the dot product of every row of $A$ with every column of $B$ still costs one step per result cell, even when both are stored sparsely.
- An infinity or a NaN times a skipped zero should be NaN under the float rules. Sparse code would lose that, so I reject such values at the start.
- The result must have the outer shape $M \times N$, even when it has no cells.

**How to say it in the interview:**

1. "I will confirm three things first. I want to know how the input arrives, whether coordinates can repeat, and whether the result should stay sparse."
2. "For a vector I keep sorted indices and values. The dot product walks through both lists with two pointers, so it costs the sum of the two nonzero counts."
3. "For a matrix I accept coordinates, and then I sort them and compress the rows. I skip empty rows, so memory does not depend on the dimensions."
4. "For the product I avoid row times column. Each result row is a weighted sum of rows of B, so I add those rows into a dictionary and every multiplication uses two nonzero numbers."
5. "The cost is the two nonzero counts plus the number of matching pairs, with a log factor for sorting columns. If the result itself is full, no method can beat M times N."
6. "I will dry run a case where two terms cancel, and then an empty matrix and a shape mismatch. After that I can discuss uneven vectors, streaming the rows, or splitting the work across machines."
