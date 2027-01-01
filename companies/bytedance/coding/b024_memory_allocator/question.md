# b024: Simulate a memory allocator

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** intern. **Round:** online assessment, problem 1 of 4 (70 min). **Reported month:** Mar 2026. **Mentions:** 2 (the count covers two related discussions of the whole assessment). **Difficulty:** hard (a tag on the whole assessment).

**Source:** a reported ByteDance interview (Mar 2026). It describes a CodeSignal assessment with four problems, and this one is the first. It gives the two operations, the meaning of the cells, the alignment of 8 and the failure value of an allocation. It gives no example and no size limits. The other three problems are a count of zigzags with alternating parity, a relay toward a target position, and text justification with constraints (see b025). The same source lists a different set of four problems for December 2025, and that set names no memory allocator.

## Problem

Memory is a list of cells, numbered from `0`. A cell that holds `0` is free, and a cell that holds `1` is occupied.

Write a class `AlignedAllocator(memory, alignment=8)` with two operations:

- `alloc(x)` finds the smallest index that is a multiple of `alignment` and starts at least `x` free cells in a row. It marks `x` cells from there with a new block id and returns that index. The ids are 1, 2, 3 and so on. It returns `-1` when no index fits.
- `erase(block_id)` frees every cell that carries `block_id` and returns how many cells it freed.

## Examples

The source shows no example. I wrote all of the examples in this file.

**Example 1:** Memory has 24 cells, and only cell 2 is occupied. The alignment is 8.

| Call | Result | Reason |
|---|---|---|
| `alloc(3)` | `8` | Cells 0 to 2 include the occupied cell. This block gets id 1. |
| `alloc(2)` | `0` | Cells 0 and 1 are free. This block gets id 2. |
| `alloc(9)` | `-1` | No multiple of 8 starts 9 free cells. |
| `alloc(8)` | `16` | This block gets id 3. |
| `erase(1)` | `3` | Cells 8 to 10 are free again. |
| `erase(1)` | `0` | No cell carries id 1 any more. |
| `alloc(6)` | `8` | This block gets id 4. |

**Example 2:** Memory has 17 free cells.

| Call | Result |
|---|---|
| `alloc(1)` | `0` |
| `alloc(1)` | `8` |
| `alloc(1)` | `16` |
| `alloc(1)` | `-1` |
| `erase(2)` | `1` |
| `alloc(8)` | `8` |
| `erase(2)` | `0` |
| `erase(4)` | `8` |

**Example 3:** Memory has 32 free cells.

| Call | Result | Reason |
|---|---|---|
| `alloc(10)` | `0` | Cells 0 to 9 get id 1. |
| `alloc(10)` | `16` | Index 8 is taken, so the block starts at 16. |
| `alloc(6)` | `-1` | Cells 10 to 15 are free, but 10 is not a multiple of 8. |
| `erase(1)` | `10` | Cells 0 to 15 are free. |
| `alloc(16)` | `0` | The block fills them. |

## Constraints

The source shows no size limits. Use these limits for practice, which I chose:

- Warm-up: at most 1000 cells and 1000 calls.
- Full version: at most `10^6` cells and `10^5` calls.
- `x >= 1`, and `x` may be larger than the memory. `alignment >= 1`.

## Variants

The source shows none of these variants. I added them because candidates meet other forms of this problem.

1. **Caller ids and no alignment:** Write `MemoryAllocator(n)` for `n` cells that are all free at the start. `allocate(size, id)` returns the first index of the leftmost free run of `size` cells and gives that block to `id`, or returns `-1`. `free(id)` releases every block of the id and returns the number of cells, which is `0` when the id holds nothing. One id can hold several blocks that do not touch. Write `BasicMemoryAllocator(n)` with the same two calls as a short first version. Use `0 <= n <= 1000` as a warm-up and `0 <= n <= 10^15` with at most `10^5` calls as the full version.

   **Example A:** This run uses `n = 8`.

   | Call | Result | State or reason |
   |---|---|---|
   | `allocate(3, 5)` | `0` | Cells 0 to 2 belong to id 5. |
   | `allocate(2, 7)` | `3` | Cells 3 and 4 belong to id 7. |
   | `allocate(2, 5)` | `5` | Cells 5 and 6 are a second block of id 5. |
   | `allocate(2, 9)` | `-1` | Only cell 7 is free. |
   | `free(5)` | `5` | Both blocks of id 5 are released. |
   | `allocate(4, 9)` | `-1` | Six cells are free, but they form two runs of 3. |
   | `allocate(3, 9)` | `0` | The leftmost run of 3 starts at 0. |
   | `free(7)` | `2` | Cells 3 to 7 are now one free run. |
   | `allocate(5, 1)` | `3` | The block fills that run exactly. |
   | `free(42)` | `0` | Id 42 holds nothing. |

   **Example B:** This run uses `n = 4` and shows that free runs that touch are joined.

   | Call | Result |
   |---|---|
   | `allocate(2, 1)` | `0` |
   | `allocate(2, 2)` | `2` |
   | `free(1)` | `2` |
   | `free(2)` | `2` |
   | `allocate(4, 3)` | `0` |

   **Example C:** This run uses `n = 7`. Two runs are free before the last call, at 0 to 2 and at 4 to 5. The leftmost run wins, although the second one fits exactly.

   | Call | Result |
   |---|---|
   | `allocate(3, 1)` | `0` |
   | `allocate(1, 2)` | `3` |
   | `allocate(2, 3)` | `4` |
   | `allocate(1, 4)` | `6` |
   | `free(1)` | `3` |
   | `free(3)` | `2` |
   | `allocate(2, 5)` | `0` |

2. **Release one block:** Add `free_block(start)` to variant 1. It releases only the block whose first cell is `start` and returns its size. It returns `0` when no live block begins there. For `n = 6`, call `allocate(2, 1)` and `allocate(3, 1)`. Then `free_block(3)` returns `0`, `free_block(2)` returns `3`, and `free(1)` returns `2`.
3. **Best fit:** `BestFitAllocator(n)` has the calls of variant 1, but `allocate` takes the shortest free run that is long enough, and the leftmost one on a tie. Take `n = 10` and call `allocate(4, 1)`, `allocate(1, 2)`, `allocate(2, 3)`, `allocate(1, 4)`, `free(1)`, `free(3)`. The free runs now have lengths 4, 2 and 2. Then `allocate(2, 9)` returns `5`, and `allocate(4, 8)` returns `0`.
4. **Batch input for variant 1:** The function `run_operations(n, operations)` gets a list of `("allocate", size, id)` and `("free", id)` entries. It returns the list of results.
5. **Query list for the main problem:** The function `run_queries(memory, queries, alignment=8)` gets a list of `("alloc", x)` and `("erase", block_id)` entries. It returns the list of results. For example 1 it returns `[8, 0, -1, 16, 3, 0, 8]`.

## Follow-ups

The source shows no follow-up. I wrote all of these for practice.

1. In variant 1, how does your design change when `n` is $10^{15}$ and there are only $10^5$ calls?
2. An allocation can fail although enough units are free in total. What is this called, and what can you do about it?
3. Compare first fit, best fit and a buddy allocator. Is best fit better than first fit on every input?
4. How would you add `reallocate(start, new_size)`?
5. A real `free(pointer)` gets neither an id nor a size. How does it know what to release?
6. How would you make the allocator safe and fast for many threads?
7. In the main problem, how would you support a different alignment on each call?

## Assumptions

- **First id:** Ids start at 1. The source says only that each id is new and that ids increase.
- **Unknown id:** `erase` returns `0` for an id that no cell carries, including an id that was erased before or not yet handed out. The source does not state this case. It does say that `erase` returns the number of cells freed. An earlier version of this entry returned `-1` here.
- **Cells that start occupied:** A `1` in the input belongs to no block, so `erase` never frees it. This holds for `erase(1)` too, although the first id is also 1.
- **Block length:** A block takes exactly `x` cells. The size is not rounded up to a multiple of the alignment, so the cells after a block stay free.
- **Ids after a failure:** An `alloc` that returns `-1` does not use up an id.
- **Alignment:** The source uses 8. The class accepts any alignment of 1 or more, with 8 as the default.
- **Bad arguments in the main problem:** `x <= 0`, `block_id <= 0`, a cell other than `0` or `1`, and an alignment below 1 raise `ValueError`. An unknown query or a wrong number of fields raises `ValueError`.
- **Several blocks per id (variant 1):** `free(id)` releases all blocks of the id.
- **Tie rule:** The leftmost run wins in the main problem and in variant 1, whatever its length. Best fit uses the leftmost run only among runs of equal length.
- **Touching rule:** Two free runs with no occupied cell between them are one run, whichever order they were released in. Two blocks that touch stay separate blocks, even when they have the same id.
- **Zero length and ids in variant 1:** A `size` of 0 or less raises `ValueError`. A `size` above `n` is legal and returns `-1`. Every allocation returns `-1` when `n = 0`. An id is an integer or a string. Zero and negative integers are ordinary ids, and `1` and `"1"` are different ids. Any other type raises `ValueError`, and so does a boolean. An `n` below 0 raises `ValueError`, and so does an `n` or a `size` that is a boolean or not an integer. In `run_operations`, an unknown operation or a wrong number of fields raises `ValueError`.
- **Indices:** `free_block` raises `ValueError` for a start below 0 or at least `n`. A start in range that is not the first cell of a live block returns `0`.
- **Failed calls:** A call that returns `-1` or raises an error changes nothing.
- **Threads:** All calls come from one thread.
