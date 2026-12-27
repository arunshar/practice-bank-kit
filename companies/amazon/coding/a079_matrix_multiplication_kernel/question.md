# a079: Matrix multiplication with tiling and coalesced access

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** ML Kernel Engineer (Annapurna Labs), reported by a PhD candidate for a full-time role | **Level:** not stated | **Round:** phone screen | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). The candidate's own account is short. It confirms a basic matrix multiplication, then a discussion of tiling, coalesced memory access and coordinate handling. The input format, the limits and the example come from the practice version that the source built from that account. They are not confirmed interview requirements. The source's hints and tests were not available, so their content is missing here.

## Problem

You are given a matrix `A` with `M` rows and `K` columns, and a matrix `B` with `K` rows and `N` columns. Compute the product `C = A x B`, which has `M` rows and `N` columns. The entry in row `i` and column `j` is

$$C_{ij} = \sum_{k=0}^{K-1} A_{ik} B_{kj}.$$

You may not call a ready-made matrix multiplication function.

The interview has two parts.

1. **Code:** Write a correct basic version first. Then write a tiled version, which works through the matrices in small blocks and returns the same product.
2. **Discussion:** Explain how you would make a GPU kernel for this product faster with tiling and coalesced memory access. The Python code only checks correctness, and the source does not ask for a GPU kernel in Python.

Write these functions. The names and signatures are mine.

| Function | Returns |
|---|---|
| `multiply(a, b)` | the product as a list of rows |
| `tile_ranges(length, tile)` | the list of half-open `(start, end)` pairs that split `0 .. length` into pieces of size `tile`, in increasing order, where the last piece may be shorter |
| `multiply_tiled(a, b, tile=32)` | the same product as `multiply`, for any positive tile size |
| `solve_json(text)` | the product as JSON text, for input text that holds a JSON object with keys `A` and `B` |

## Examples

**Example 1 (from the source):**

- Input: `{"A": [[1, 2, 3], [4, 5, 6]], "B": [[7, 8], [9, 10], [11, 12]]}`
- Output: `[[58, 64], [139, 154]]`

**Example 2 (mine, a row times a column):**

- Input: `{"A": [[1, 2, 3]], "B": [[4], [5], [6]]}`
- Output: `[[32]]`

**Example 3 (mine, a column times a row):**

- Input: `{"A": [[2], [-1]], "B": [[3, 0.5]]}`
- Output: `[[6, 1.0], [-3, -0.5]]`

**Example 4 (mine, `tile_ranges`):**

- `tile_ranges(10, 4)` returns `[(0, 4), (4, 8), (8, 10)]`.
- `tile_ranges(3, 8)` returns `[(0, 3)]`.

## Constraints

These limits come from the source's practice version.

- The sizes satisfy `1 <= M, K, N <= 128`.
- Both matrices are nonempty and rectangular, and their shapes are compatible.
- Every value is a finite integer or float with absolute value at most 1000.
- An absolute or relative error of at most `1e-6` is accepted for floating-point results.

## Variants

The source shows no variants. I added the two models below, because they let you test the GPU discussion in plain Python.

**Variant 1 (mine), a thread-block model:** Write `run_block_kernel(a, b, tile)`. It models a GPU where each block has `tile x tile` threads and computes one `tile x tile` piece of `C`. All threads of a block share one small memory, and a block-wide barrier makes every thread wait for the others. Return a `KernelRun` with three fields.

- `product` is the matrix `C`.
- `global_loads` counts the elements of `A` and `B` that were read from global memory. A block reads each in-range element that it needs exactly once.
- `global_stores` counts the elements that were written to `C`. Each element is written exactly once.

For Example 1 with `tile=2`, the run has 12 global loads and 4 global stores.

**Variant 2 (mine), a coalescing model:** Write `coalesced_requests(addresses, access_bytes=4, segment_bytes=128)`. The list holds the byte address that each active lane of one warp reads. Memory is split into aligned segments of `segment_bytes`. Return the number of different segments that the accesses touch. For example, 32 lanes that read consecutive 4-byte values from address 0 need 1 request. The same lanes need 32 requests when their addresses are 512 bytes apart.

## Follow-ups

**From the source:**

1. How do you use tiling on a GPU, and how do you map threads to matrix elements?
2. Why does the result stay correct when the dimensions are not multiples of the tile size?
3. How do you arrange loads and stores so that they coalesce?

**Mine, as likely next questions:**

4. How do you choose the tile size?
5. Where do the barriers go, and what breaks when one is missing?
6. How would you prove that the kernel is both correct and faster?
7. What changes if the target is an accelerator that is not a SIMT GPU?

The same screen also asked about kernel optimization experience and ownership.

## Assumptions

- **Language and platform:** The report confirms neither. I use Python for the reference code and CUDA terms for the discussion.
- **Storage order:** Matrices are row-major, so `A[i][k]` and `A[i][k+1]` are neighbors in memory.
- **Number types:** Integer inputs give exact integer outputs. An entry becomes a float when any product in its sum is a float. Booleans are rejected.
- **Invalid input:** An empty matrix, an empty row, a ragged matrix, an incompatible pair, a non-number, a NaN and an infinity all raise `ValueError`.
- **Practice limits:** The code does not reject sizes above 128 or values above 1000. The error guarantee in solution.md holds only inside the limits. Far outside them, a float result can overflow to infinity, and mixing a float with a huge integer can raise `OverflowError`.
- **Tile size:** It must be a positive integer, and anything else raises `ValueError`. A tile larger than the matrix is allowed and gives one short piece.
- **Zero length:** `tile_ranges(0, tile)` returns an empty list, and a negative length raises `ValueError`.
- **Piece boundaries:** Ranges are half-open. Two neighboring pieces touch at one index, and that index belongs only to the later piece.
- **Same rounding:** All versions add the products of one entry in increasing order of `k`, starting from zero. Their float results are therefore equal bit for bit.
- **Straddling access:** An access that crosses a segment boundary touches both segments. Lanes that read the same segment share one request, and an empty list needs 0 requests.
- **Inputs stay unchanged:** No function modifies `A` or `B`.
- **JSON shape:** Input that is not valid JSON, is not an object, lacks `A` or `B`, or is nested too deeply to read raises `ValueError`. Extra keys are ignored.
