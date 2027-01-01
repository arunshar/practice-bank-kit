# o008: Memory allocator with malloc and free

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** SWE, MLE, RE. **Level:** untagged. **Round:** phone screen, 75 minutes. **Reported month:** Oct 2026. **Mentions:** 12 (the trend report counts 2 for Aug to Oct 2026). **Difficulty:** hard. **Frequency label:** high.

**Source:** a reported OpenAI interview (Oct 2026). A full question page was available. It gives one worked example, and that example uses the form in variant 1.

## Problem

Memory is a row of `size` units, numbered from `0` to `size - 1`. Every unit is free at the start.

Write a class `Allocator(size=1000)` with two operations:

- `malloc(size) -> int` finds the leftmost run of free units that is at least `size` long. It reserves the first `size` units of that run and returns the address of the first one. The rest of the run stays free. It returns `-1` and changes nothing when no run is long enough.
- `free(pointer) -> bool` releases the block that starts at `pointer` and returns `True`. The released units join any free units next to them, so a later `malloc` can use them as one run. It returns `False` and changes nothing when no live block starts at `pointer`.

`free` receives only the pointer. The allocator must know the size of the block itself.

## Examples

**Example 1 (from the source, in the form of variant 1):** This run uses `MemoryAllocator(100)`. All ranges include both ends.

| Call | Result | Used | Free |
|---|---|---|---|
| `allocate(20)` | `0` | 0-19 | 20-99 |
| `allocate(30)` | `20` | 0-49 | 50-99 |
| `allocate(40)` | `50` | 0-89 | 90-99 |
| `free(20, 30)` | none | 0-19, 50-89 | 20-49, 90-99 |
| `allocate(25)` | `20` | 0-44, 50-89 | 45-49, 90-99 |
| `free(0, 20)` | none | 20-44, 50-89 | 0-19, 45-49, 90-99 |
| `free(20, 25)` | none | 50-89 | 0-49, 90-99 |

**Example 2 (mine):** These are the same steps in the base form, with `Allocator(100)`. I added the last two calls.

| Call | Result |
|---|---|
| `malloc(20)`, `malloc(30)`, `malloc(40)` | `0`, `20`, `50` |
| `free(20)` | `True` |
| `malloc(25)` | `20` |
| `free(0)`, `free(20)` | `True`, `True` |
| `malloc(51)` | `-1` |
| `malloc(50)` | `0` |

**Example 3 (mine):** This run uses `Allocator()`, which has 1000 units.

| Call | Result | Reason |
|---|---|---|
| `malloc(1001)` | `-1` | The request is larger than the memory. |
| `malloc(400)` | `0` | |
| `malloc(600)` | `400` | The block fills the free run exactly. |
| `malloc(1)` | `-1` | No unit is free. |
| `free(400)` | `True` | |
| `free(400)` | `False` | The block was already released. |
| `free(1)` | `False` | Address 1 lies inside a block and does not start one. |
| `malloc(600)` | `400` | |

**Example 4 (mine):** Use `Allocator(7)` and call `malloc` with 3, 1, 2 and 1. The results are `0, 3, 4, 6`. After `free(0)` and `free(4)`, the free runs are 0-2 and 4-5. `malloc(2)` returns `0`, because the leftmost run wins although the second run fits exactly.

## Constraints

- The source sets a target of $O(\log m)$ per call, where $m$ is the number of operations or blocks. The interviewer turns down a solution that takes linear time per call.
- The source uses `size = 1000` as the default and gives no other limits.
- I chose these practice limits: `1 <= size <= 10^15` and at most `10^5` calls. `ResizableAllocator` in variant 4 stores one real byte per unit, so its size must also fit in the memory of your machine.

## Variants

The source reports variants 1, 2, 6 and 7. Variants 3 to 5 turn its follow-ups into code, and the interfaces of variants 2 to 5 are mine.

1. **The caller passes the size back:** `MemoryAllocator(total_capacity)` raises an error when the capacity is 0 or less.
   - `allocate(size) -> int` uses the same leftmost rule. It raises an error when `size` is 0 or less, and when no free run is long enough.
   - `free(address, size) -> None` releases `[address, address + size)` and joins it with its free neighbors. It raises an error when the address is outside the memory, when the range passes the end, when the size differs from the size that was handed out, and when no live block starts there. The last case includes a second release of the same block.
   - The source also suggests two helpers. `get_free_memory()` returns the number of free units, and `get_largest_free_block()` returns the length of the longest free run.
2. **Best fit:** First write leftmost fit in about 25 minutes. Then change the rule, so that `malloc` takes the shortest free run that is long enough. My example is `BestFitAllocator(11)` with `malloc` of 4, 1, 2, 1, 2 and 1, and then `free(0)`, `free(8)` and `free(5)`. The free runs are now 0-3, 5-6 and 8-9. The calls `malloc(2)`, `malloc(2)` and `malloc(4)` return `5`, `8` and `0`.
3. **Aligned pointers:** `AlignedAllocator(size=1000, alignment=8)` returns only addresses that are multiples of `alignment`. For `AlignedAllocator(24, 8)`, the calls `malloc(3)`, `malloc(9)` and `malloc(1)` return `0`, `8` and `-1`.
4. **Resize a block:** `ResizableAllocator(size)` stores one byte per unit, with `write(pointer, data)` and `read(pointer, count)`. Add `realloc(pointer, new_size) -> int`. It keeps the contents, stays in place when it can, and returns the address of the block.
5. **Many threads:** `ThreadSafeAllocator(size)` offers the base calls to many threads at once.
6. **Test design:** In a less common 75-minute form, the interviewer asks you to write the tests and then questions your choice of cases. The coding environment may not be able to run them.
7. **Merging as the stated goal:** The prompt says directly that joining free blocks should reduce fragmentation. A first version in linear time passes all the tests. The follow-up then asks for a faster merge, or for a faster search under the best fit rule.

## Follow-ups

The first five are from the source. The sixth turns a weakness that the source names into a question:

1. How do you return only addresses that are multiples of 8, or of another alignment?
2. How do you resize a block in place and keep its contents?
3. What locking makes the allocator safe for many threads?
4. How do you detect a double free, a use after free, or a free of memory that was never handed out?
5. The operating system and the MMU also manage memory, both physical and virtual. What do they do that your allocator does not?
6. Free memory can be plentiful and a request can still fail. For example, 100 free bytes in pieces of 10 cannot serve a request for 50. What can you do about it?

I added this one:

7. Your allocator keeps its records outside the memory that it manages. How would you keep them inside that memory?

## Assumptions

- **Fit rule:** The base problem uses the leftmost run that is long enough, as the source states. Some reported versions use best fit. Ask which rule the interviewer wants.
- **Failed malloc:** The source does not state the result in the base form, so `malloc` returns `-1`. In variant 1, `allocate` raises `MemoryError`.
- **Bad sizes:** A size or capacity of 0 or less raises `ValueError`. So does a value that is not an integer, and `True` does not count as an integer. A request larger than the memory is legal and simply fails.
- **Bad pointers:** In the base form, `free` returns `False` for every integer that is not the start of a live block. This includes negative integers and addresses past the end. A pointer that is not an integer raises `ValueError`.
- **Variant 1 errors:** Every bad argument to `free` raises `ValueError`.
- **Tie rule:** Best fit takes the leftmost run among runs of equal length.
- **Touching rule:** Free runs that touch are one run, whichever order they were released in. Live blocks that touch stay separate.
- **Reused address:** A pointer that was released is live again when `malloc` returns the same address later. A late second `free` then releases the new block, and the allocator cannot notice this.
- **Alignment:** It can be any integer of at least 1, and it does not have to be a power of two. Units that alignment skips stay free and belong to no block.
- **Resize:**
  - `realloc` first tries to stay at the same address, and it uses the free run on the right when it needs more units.
  - If that fails, it takes a new block by the leftmost rule while the old block is still live. It then copies the bytes and releases the old block.
  - If both ways fail, it returns `-1` and the old block does not change. It does not try to slide the block to the left.
  - A pointer that is not live raises `ValueError`, and so do a new size of 0 or less, a negative `count` in `read` and an access past the end of the block. On a live block, a `count` of 0 returns no bytes.
- **Contents:** The bytes of a new block, and the new bytes after growth, have no promised value until they are written.
- **Failed calls:** A call that fails or raises an error changes nothing.
- **Threads:** Only variant 5 has to be safe for many threads.
