# w028 solution: debug a small matrix and tensor framework

The source names three kinds of planted bug: rows that share one list, a reduction with a missing or wrong axis, and a conversion that truncates values. Bugs 1, 3, 4 and 5 below follow those reports. Bugs 2, 6 and 7 were added for this bank. The source also names integer division as a form of the conversion bug, and variant 2 practices that form. The source says the reduction may sit in a helper named like a converter, so check every method that reduces. The fixed code is in `solution.py`.

**Clarifying questions:**

- May I run the code and add tests? I want a failing example before each edit.
- What does each function promise? I ask about "per row", because that phrase decides the axis.
- Should a matrix own its cells, or may it share memory with the caller?
- Must the conversion keep every value, or is a smaller type a deliberate choice to save memory?
- Can the number of rows be uneven across the workers?
- May I change public names? I assume that I may not.

**Brute force:** Read the file from top to bottom and edit whatever looks odd. This is a risky plan, because nothing shows that an edit fixed a real failure. A second simple approach is a full set of plain-loop versions of each operation, compared on random inputs. Each comparison costs $O(mn)$ for $m$ rows and $n$ columns. That check is useful, and the test file does it, but it only reports that a function is wrong. You still have to find the cause.

**Optimal approach:** Work in a loop of read, reproduce, fix and rerun. The key insight is that each kind of bug is invisible on a certain kind of input, so you choose inputs that expose it.

| Suspicion | Input that hides it | Input that shows it |
|---|---|---|
| Shared rows | a matrix that is only read | one write, then print every row |
| Wrong axis | a symmetric square matrix | 2 rows by 3 columns with different sums |
| Lost values | small whole numbers | 0.5 and 3000000000 |
| Uneven split | 4 rows for 2 workers | 5 rows for 2 workers |

The seven bugs are listed below. I ran the broken code to get each wrong result.

**Bug 1, `Matrix.zeros`:**

- **Failing example:** `m = Matrix.zeros(3, 2)` and `m[0, 1] = 5` give `[[0, 5], [0, 5], [0, 5]]`.
- **Root cause:** `[row] * height` repeats a reference to one list. Every row is the same object, so one write shows up in the whole column.
- **Patch:** `[[0.0] * width for _ in range(height)]`. The inner `[0.0] * width` is safe, because floats cannot be changed in place.
- **Test:** Write one cell and compare the whole matrix.

**Bug 2, `Matrix.__init__`:**

- **Failing example:** Build `m` from `rows`, then set `rows[0][0] = 9`. The matrix changes too.
- **Root cause:** The constructor stores the caller's list, so two owners share the cells.
- **Patch:** `self._rows = [list(row) for row in rows]`. This patch also repairs bug 1 by itself, because it copies the repeated row once per position. I still fix `zeros`, so that it does not depend on a detail of another method. `np.zeros((height, width)).tolist()` is another valid patch for positive sizes, because it builds a new list for each row.
- **Test:** Change the input after the call, and change the matrix after the call. Check that the other side stays the same.

**Bug 3, `from_ndarray`:**

- **Failing example:** `[[0.5, -1.75, 2.0]]` becomes `[[0, -1, 2]]`, and 3000000000 became -1294967296 on my machine.
- **Root cause:** `astype(np.int32)` drops the fraction, and it also wraps a whole number outside the 32-bit range. NumPy gives no error for the whole-number case.
- **Patch:** Call `array.tolist()` without the type change. It returns Python numbers with the same values.
- **Test:** Convert fractions, a value above $2^{31}$ and a value above $2^{53}$. The last one catches a "fix" that turns everything into float64.

**Bug 4, `row_sums`:**

- **Failing example:** `[[1, 2, 3], [4, 5, 6]]` gives `[5, 7, 9]`, which has three entries for two rows.
- **Root cause:** The `axis` argument names the axis that disappears. `axis=0` removes the rows and leaves one sum per column.
- **Patch:** `sum(axis=1)`.
- **Test:** Use an input that is not square and check both the shape and the values.

**Bug 5, `center_rows`:**

- **Failing example:** `[[1, 2, 3], [10, 20, 30]]` gives `[[-10, -9, -8], [-1, 9, 19]]`.
- **Root cause:** `mean()` without an axis returns one number for the whole block. Broadcasting then subtracts that number everywhere, so no error appears.
- **Patch:** `mean(axis=1, keepdims=True)`. The `keepdims` part matters. Without it, the means have shape (2,), and a (2, 3) block raises a shape error. A square block raises no error and subtracts each mean from the wrong axis. For example, `[[1, 3], [10, 20]]` becomes `[[-1, -12], [8, 5]]`, and the right answer is `[[-1, 1], [-5, 5]]`.
- **Test:** Use the 2 by 3 input and also a square input that is not symmetric.

**Bug 6, `split_rows`:**

- **Failing example:** Five rows for two workers give two blocks of two rows. The fifth row is lost.
- **Root cause:** `height // workers` drops the remainder.
- **Patch:** `size, extra = divmod(height, workers)`, and the first `extra` workers take one more row.
- **Test:** Join the blocks and compare them with the input, using a row count that does not divide evenly.

**Bug 7, `distributed_column_means`:**

- **Failing example:** The five rows of example 8 give `[2.5, 25]` at first, because of bug 6. After bug 6 is fixed, they give `[4.5, 45]`. The right answer is `[4, 40]`.
- **Root cause:** The function averages the block means with equal weight, although the blocks have different sizes.
- **Patch:** Each worker returns its sums. The final step adds them and divides once by the total row count.
- **Test:** Compare with the plain column mean on an uneven split.

Bug 6 hides bug 7, because the old split only made blocks of equal size. This is why I rerun every failing example after each patch.

**Why it is optimal:** The debugging method is a good practice, and I do not claim a proof that it is the fastest one. The cost of the fixed code can be argued. Take any function that must return all $mn$ values, row sums or column means. If it skipped one cell, a change in that cell would change the right answer, and the function could not notice. So $\Omega(mn)$ reads are needed in the worst case, and each fixed function uses $O(mn)$ steps.

**Complexity:** Let the matrix have $m$ rows and $n$ columns, and let there be $p$ workers with $p \le m$.

- `zeros`, both conversions, `row_sums`, `center_rows` and `split_rows` take $O(mn)$ time.
- `distributed_column_means` takes $O(mn)$ time for the block sums and $O(pn)$ for the final step. Since $p \le m$, the total is $O(mn)$.
- Extra memory is $O(mn)$ for functions that build a new grid. `row_sums` needs $O(m)$ for its result.
- One cell read or write takes $O(1)$ time.

**Variants:**

1. **Checked type change:** `exact_cast` converts first and then compares old and new values one by one. The comparison uses Python numbers, because Python compares an int with a float exactly. A NumPy comparison of int64 with float64 first converts both to float64, so it can call $2^{53} + 1$ and $2^{53}$ equal. The test for $2^{63} - 1$ covers this trap. The check takes $O(mn)$ time and runs in Python, so I would use it at a boundary and keep it out of an inner loop.
2. **Scaled conversion:** `array // divisor` rounds each quotient down, toward negative infinity. So 250 over 100 gives 2, and -7 over 100 gives -1. An input such as 4 and 6 over 2 hides the bug. The patch converts to float64 and uses true division. Changing the result type afterwards is too late, because the fraction is already gone. The function takes $O(mn)$ time and memory.

**Follow-ups:**

1. **Order of the search:** I spend about five minutes reading the public functions and writing down what each one promises. Then I run one small, uneven input through every function and compare with a hand result. I fix the storage and conversion bugs first, because every later result depends on them. Reductions come next, and the distributed path comes last. I keep the last few minutes for a full rerun and a summary.
2. **Tests that prevent a return:** I would add a rule that every shape test uses different row and column counts. I would add round-trip tests with fractions and large values, and a write-one-cell test for each constructor. A random comparison with plain loops covers the rest. In the distributed path, the result should agree for each worker count from 1 to $m$, up to float rounding.
3. **Real workers:** Each worker sends its column sums and its row count. Sums and counts can be added in any grouping, so a tree or an all-reduce step works. Means cannot be combined without their counts, and medians cannot be rebuilt from block medians. For a variance, I would send the count, the mean and the sum of squared differences. Floating-point addition depends on the grouping, so different worker counts can give slightly different last digits.
4. **More axes:** I would state which axis is reduced and use `axis=-1` with `keepdims=True`, so any leading batch axes stay in place. I would test with a shape such as (2, 3, 4), where every axis has its own length.
5. **Copy or share:** A copy costs $O(mn)$ time and memory, and it prevents surprise changes. Sharing suits large read-only data. If a class shares memory, its name or documentation should say so. NumPy makes this difference visible with `np.array`, which copies by default, and `np.asarray`, which copies only when it must.
6. **One sentence per fix:**
   - `zeros` repeated one row list, so I build one list per row and test one write.
   - The constructor kept the caller's lists, so I copy each row and test a change on each side.
   - `from_ndarray` narrowed the type, so I drop the cast and test a fraction and a large value.
   - `row_sums` reduced the wrong axis, so I use `axis=1` and test a 2 by 3 input.
   - `center_rows` took one mean for the whole block, so I use `axis=1` with `keepdims=True` and test uneven rows.
   - `split_rows` dropped the remainder, so I share out the extra rows and test 5 rows on 2 workers.
   - The distributed mean weighted unequal blocks equally, so I add sums and test against the plain mean.
7. **NumPy constructors:** `Matrix.zeros` could use one. `np.zeros((height, width)).tolist()` gives new row lists with 0.0 in each cell. I would check the empty shapes, because a height of 0 gives `[]` and a width of 0 gives empty rows. The constructor rejects both with `ValueError`. NumPy itself raises `ValueError` for a negative size.

**Pitfalls:**

- Editing before reproducing a failure is a known way to lose this round, according to the source.
- A square or symmetric test input can hide a wrong axis.
- `Matrix.zeros(2, 2)` prints correctly even with shared rows. You must write to it.
- Changing `np.int32` to `np.int64` in bug 3 repairs large values and still drops fractions.
- Changing it to `np.float64` repairs fractions and rounds whole numbers above $2^{53}$.
- `row_sums` with `axis=1` is right, but `center_rows` also needs `keepdims=True`.
- `list(rows)` copies only the outer list, so the inner rows stay shared.
- Stopping after bug 6 leaves the means wrong in a new way.
- `//` on two whole numbers rounds down, and `.astype(float)` afterwards cannot bring the fraction back.
- A negative index reads from the end of a list. The range check in `_check` prevents that.

**How to say it in the interview:**

1. "I will read the public functions first and say what each one should promise. Please correct me if I have a contract wrong."
2. "Before I edit, I will run one small example per suspicion. I use 2 by 3 data, a fraction, a large number and an uneven split, because square whole-number input can hide these bugs."
3. "Here is the first failure. One write changed three rows, so the rows are the same list object. The patch builds a new list for each row."
4. "This reduction returns three numbers for two rows, so the axis is wrong. I will fix it and check the shape as well as the values."
5. "The split now covers every row, but the mean is still wrong. The blocks have different sizes, so I will add sums and divide once."
6. "All the failing examples pass now. For each bug I can state the cause, the patch and the test I would keep. With more time, I would add a random comparison with plain loops."
