# v001: In-place matrix transpose split across workers

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Difficulty:** untagged | **Reported:** Aug 2026 (last asked 31 Aug 2026) | **Mentions:** 1

**Source:** a reported Verkada interview (Aug 2026). Only a short summary with a few requirements and notes was available. It gives no signature, no examples and no size limits.

## Problem

You have a square matrix stored as a list of rows. You must transpose it in place, so the value at row i and column j ends up at row j and column i.

The work is then split among several workers. You are told how many workers there are and the index of one worker. You decide which part of the job that worker does. After every worker has done its part, the whole matrix must be transposed.

Write these functions.

- `transpose_in_place(matrix)` transposes the matrix by itself and returns nothing.
- `assigned_pairs(n, num_workers, worker_index)` returns the list of position pairs that one worker handles in an n by n matrix. A pair `(i, j)` with `i < j` stands for the two positions (i, j) and (j, i).
- `transpose_share(matrix, num_workers, worker_index)` changes the matrix in place for exactly the pairs of that worker, and returns nothing.

Be ready to discuss how your solution behaves when the matrix is very large. Ask which execution model applies (threads or separate machines) before you write code.

## Examples

The source gives no examples. All of these are mine.

**Example 1:**

```text
input:  [[1, 2, 3],
         [4, 5, 6],
         [7, 8, 9]]
output: [[1, 4, 7],
         [2, 5, 8],
         [3, 6, 9]]
```

**Example 2:** `[[5]]` stays `[[5]]`.

**Example 3:** `[]` stays `[]`.

**Example 4:** With `[[1, 2], [3, 4]]` and 5 workers, calling `transpose_share` once for each index from 0 to 4 gives `[[1, 3], [2, 4]]`.

**Example 5:** `[[1, 2, 3], [4, 5, 6]]` is not square, so `transpose_in_place` raises `ValueError`.

## Constraints

The source gives no limits. These are my choices.

- The matrix has n rows of n values each, with n >= 0. Values can be any Python objects.
- `num_workers` is a whole number of at least 1, and it can exceed n.
- Worker indices run from 0 to `num_workers - 1`.
- A bad shape, worker count or index raises `ValueError`, and the matrix is left unchanged.
- The matrix is changed in place. The outer list and each row list stay the same objects.

## Variants

1. **Threads with shared memory (reported as an earlier follow-up):** `transpose_threaded(matrix, num_workers)` starts the threads, waits for them and returns nothing.
2. **Separate machines (reported for Aug 2026, the layout and signatures are mine):** Each worker holds only a band of consecutive rows, and each row has all n values. `row_range(n, num_workers, worker_index)` returns the half-open range `(start, stop)` with `start = worker_index * n // num_workers` and `stop = (worker_index + 1) * n // num_workers`.
   - `blocks_to_send(local_rows, n, num_workers, worker_index)` returns a dictionary from another worker's index to a list of lists of values copied for that worker. A worker that has nothing to receive has no entry.
   - `finish_transpose(local_rows, inbox, n, num_workers, worker_index)` takes a dictionary from sender index to the block that sender built for this worker. It changes `local_rows` so they hold this worker's rows of the transposed matrix. It raises `ValueError` if a sender is missing or unexpected.
3. **Even load (mine):** `balanced_pairs(n, num_workers, worker_index)` returns pairs like `assigned_pairs`, and any two workers differ by at most one pair.
4. **Rectangular matrix in a flat list (mine):** `transpose_rectangular(values, rows, cols)` rearranges a row-major list of length `rows * cols` in place, so it becomes the row-major list of the cols by rows transpose.

## Follow-ups

1. How does the operation scale when the matrix is large? (reported)
2. How evenly is the work spread across your workers? (mine, prompted by the source notes)
3. On separate machines, how much data moves, and can it be less? (mine)
4. What happens if a worker fails halfway and is restarted? (mine)
5. What changes if the matrix does not fit in memory? (mine)

## Assumptions

- **Shape:** The base problem takes only square matrices. The source states this for the worker version and leaves the plain version open. The rectangular case is Variant 4.
- **Indices:** Workers are numbered from 0. The source summary treats this as a practice choice.
- **Split:** Any split is accepted for `assigned_pairs` if each pair goes to exactly one worker. A worker may receive no pairs.
- **Diagonal:** A diagonal position never appears in a pair.
- **Pair order:** The order of pairs inside the returned list is free.
- **Execution model:** The base functions assume shared memory. Separate machines are Variant 2.
- **Layout across machines:** The source gives none. I assume bands of rows, and the output uses the same bands. When `num_workers` exceeds n, some bands are empty.
- **Tie rule for bands:** The formula in Variant 2 decides which worker gets the extra rows.
- **Balance:** When the pair count does not divide evenly in Variant 3, any workers may take the one extra pair.
