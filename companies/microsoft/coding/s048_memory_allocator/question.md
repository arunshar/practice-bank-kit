# s048: Contiguous memory allocator with allocate and free

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** MLE, SWE | **Level:** untagged | **Round:** phone screen (MAI / Copilot) | **Reported month:** May 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (May 2026). The source gives the two operations, some notes and preparation advice. It gives no examples, no limits and no code signature. The answer adapts parts of the ByteDance bank entry b024, whose `free` takes an owner id.

## Problem

You manage one pool of `n` memory units, numbered from `0` to `n - 1`. The pool never grows, and every unit is free at the start.

Write a class `MemoryPool(n)` with these operations:

- `allocate(size)` reserves `size` free units that sit next to each other. It returns the offset of the first reserved unit. When no free run is long enough, it returns `None` and changes nothing.
- `free(offset)` gives a region back to the pool. The argument is the offset that `allocate` returned. It returns the number of units released.
- `free_runs()` returns the free runs as `(offset, length)` pairs from left to right. I added this call so that tests can look at the state.

When several runs are long enough, `MemoryPool` uses the one with the lowest offset.

The interviewer supplies no test cases. You write your own, and then you defend the way you choose a run.

## Examples

The source shows no example. I wrote all of the examples in this file.

**Example 1:** This run uses `n = 10`.

| Call | Result | Reason |
|---|---|---|
| `allocate(4)` | `0` | Units 0 to 3 are reserved. |
| `allocate(3)` | `4` | Units 4 to 6 are reserved. |
| `allocate(3)` | `7` | The pool is now exactly full. |
| `allocate(1)` | `None` | No unit is free. |
| `free(0)` | `4` | The free runs are `[(0, 4)]`. |
| `free(7)` | `3` | The free runs are `[(0, 4), (7, 3)]`. |
| `allocate(5)` | `None` | Seven units are free, but the longest run has 4. |
| `free(4)` | `3` | The free runs are `[(0, 10)]`. |
| `allocate(10)` | `0` | The request fits now. |

**Example 2:** This run uses `n = 6`. A part of a free run stays free.

| Call | Result | `free_runs()` after the call |
|---|---|---|
| `allocate(2)` | `0` | `[(2, 4)]` |
| `allocate(1)` | `2` | `[(3, 3)]` |
| `free(0)` | `2` | `[(0, 2), (3, 3)]` |
| `allocate(1)` | `0` | `[(1, 1), (3, 3)]` |
| `free(1)` | `ValueError` | `[(1, 1), (3, 3)]` |

## Constraints

The source states no limits. I chose these for practice:

- `0 <= n <= 10^15`, so the pool can be far larger than the number of calls.
- There are at most `10^4` calls.
- `size >= 1`, and `size` may be larger than `n`.

## Variants

The source shows no separate variants. It asks you to compare strategies, so I turned each strategy into a class with an exact rule. All three have the same `allocate` and `free`.

1. **Shortest run:** `SmallestFitPool(n)` uses the shortest free run that is long enough. The lowest offset wins a tie. Take `n = 10` and call `allocate` with 4, 1, 2, 1 and 2, then `free(0)`, `free(5)` and `free(8)`. The free runs are `[(0, 4), (5, 2), (8, 2)]`. Now `allocate(2)` returns `5`, and `allocate(4)` returns `0`.
2. **Any run, but faster:** `FastPool(n)` may return any legal offset. It must still succeed whenever some free run is long enough, and most calls should not look at every block.
3. **Power-of-two regions:** `PowerOfTwoPool(n)` rounds each request up to a power of two. A region of size $2^k$ must start at a multiple of $2^k$. The rules are below.

Rules for variant 3:

- At any time, cut the free units into the largest possible pieces. A piece has $2^k$ units and starts at a multiple of $2^k$, and it cannot be part of a larger free piece of this kind inside the pool.
- `allocate` uses the smallest piece that is large enough, and the lowest offset wins a tie. The region is the left end of that piece.
- `free` returns the rounded size.
- For `n = 8`, the calls `allocate(3)`, `allocate(1)`, `allocate(2)`, `allocate(2)`, `free(0)`, `free(4)`, `free(6)`, `allocate(8)` return `0, 4, 6, None, 4, 1, 2, 0`.
- For `n = 6`, `allocate(5)` returns `None`, because the pieces are `(0, 4)` and `(4, 2)`.

## Follow-ups

The first three come from the source. I added the others for practice.

1. How can you make `allocate` faster? The source names free lists grouped by size, boundary tags and a buddy scheme.
2. Compare first fit, best fit and buddy allocation. Which one would you pick when the pool is heavily fragmented?
3. What is external fragmentation, and how does joining free neighbors reduce it?
4. Which test cases would you write first?
5. A caller keeps an old offset, and the pool has already given that offset to somebody else. Can you detect a second `free`?
6. How would you store the bookkeeping inside the pool itself, as a C allocator does?
7. How would you make the pool safe for many threads?

## Assumptions

- **Handle:** The handle is the integer offset of the first unit.
- **Failure signal:** A request that does not fit returns `None`. Offset `0` is a valid result, so callers must test `is None`. I avoid `-1` because Python would accept it as a list index.
- **Tie rule:** `MemoryPool` uses the lowest offset, whatever the length of the run. `SmallestFitPool` uses the lowest offset only among runs of equal length.
- **Touching rule:** Free units that touch form one run, in whatever order they were released. Two reserved regions that touch stay separate, and each needs its own `free`.
- **Zero length:** A `size` below 1 raises `ValueError`. A run of length 0 never appears in `free_runs()`. A pool with `n = 0` is legal, and every request in it returns `None`.
- **Bad release:** `free` raises `ValueError` for an offset that is not the start of a live region. This covers a double free, an offset inside a region, a negative offset, an offset past the end, and `None`. The pool does not change.
- **Whole regions only:** A caller cannot release a part of a region.
- **Types:** `True`, `False` and floats raise `ValueError`.
- **Contents:** The pool tracks which units are reserved. It does not store or clear data.
- **Threads:** All calls come from one thread.
