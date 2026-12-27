# o015: IPv4 and CIDR iterator in five parts, solution

I wrote this answer from scratch.

**Clarifying questions:**

1. Must I validate the input text, or can I trust it? I validate by default and raise `ValueError`.
2. In `a.b.c.d/prefix`, does the walk start at the given address or at the network address? The source starts at the given address.
3. Is the start address returned first, and are both ends of the block included? Both answers are yes.
4. May I use the `ipaddress` module? I plan for a no.
5. With a step that jumps over the last address, does the walk just end? I assume that it does.

**Brute force:** Keep the address as four numbers and add 1 to the last one. When it passes 255, set it to 0 and carry to the left. Reverse needs a separate borrow rule, and the block check needs a comparison of the first `prefix` bits at each move. One move costs $O(1)$ because an address has four parts. A step of $k$ costs $O(k)$ when it is done as $k$ single moves. The method works, and the tests use it as the reference. It has two carry rules to get wrong, and each new part adds more of them.

**Optimal approach:** An IPv4 address is a 32-bit integer that is written in base 256. The key insight is that every part becomes plain integer work after that conversion.

1. Convert the text to an integer once, in the constructor.
2. Compute the lowest and the highest allowed address. With $h = 32 - \text{prefix}$ host bits, the low end is `(seed >> h) << h`, and the high end is `low + 2**h - 1`.
3. Treat a bare address as prefix 0. Its block is the whole space from 0 to $2^{32} - 1$, so Parts 1 and 2 need no special code.
4. Store the signed move, which is `step` or `-step`.
5. In `__next__`, stop when the cursor is outside `[low, high]`. Otherwise save the cursor, add the move, and format the saved value.

The core fits in a few lines, and this is the version to type first:

```python
def __next__(self):
    if not self._low <= self._cursor <= self._high:
        raise StopIteration
    current = self._cursor
    self._cursor += self._move
    return self._format(current)
```

Worked example: `192.168.1.5/29` has $h = 3$, so a block has 8 addresses. The low end is `192.168.1.0` and the high end is `192.168.1.7`. A forward walk returns .5, .6 and .7. The cursor then holds .8, which is above the high end, so the walk ends.

**Why it is optimal:** Returning $N$ addresses takes at least $N$ units of work, because each address is a separate output string. The iterator does a constant amount of work per address, so $O(N)$ matches that bound. The state is a cursor, two bounds and one move, so memory is $O(1)$ for any block size.

**Complexity:** The constructor costs $O(1)$, because an address has a fixed maximum length. `__next__` costs $O(1)$ time. A batch of $k$ addresses costs $O(k)$ time and $O(k)$ memory for the output. `range_to_cidrs` returns at most 62 blocks and does at most 32 doublings for each. These bounds treat the address width as a constant.

**Variants:**

- **Part 4, step and batch:** The step changes only the stored move. `next_batch` calls `next(self)` up to `size` times and stops on `StopIteration`, so it has no boundary logic of its own. After a batch, `next` continues from the same position.
- **Containment and overlap:** A block is an interval of integers. An address is inside when `low <= ip <= high`. Two blocks overlap when each one starts no later than the other one ends. Both checks cost $O(1)$.
- **Range to CIDR blocks:** A valid block of size $2^k$ must start at a multiple of $2^k$. Begin at the first address, take the largest block that starts there and still fits, then move past it. The code doubles the size while the start stays aligned and the block fits.
  - **Bit form:** The same size is the smaller of `start & -start` and the largest power of two that is at most the number of remaining addresses. `start & -start` is 0 when the start is 0, so that case needs its own rule. The doubling loop avoids this problem.
  - **Why the list is shortest:** Two CIDR blocks are either nested or separate. Let $G$ be the block that the greedy rule takes. No block of another exact cover can be larger than $G$ and contain it, because it would start at the same address and still fit, and $G$ is the largest such block. So the other cover fills $G$ with one or more whole blocks. Replacing them with $G$ does not make that cover longer. The same argument then applies to the remaining range.
  - **Size of the list:** The list has at most 62 blocks. Think of all blocks as a binary tree. The parent of a chosen block pokes out of the range, so it lies on the path from the root to the first or the last address. Each parent gives at most one chosen block, because two chosen children would merge. The parents at depths 1 to 31 give at most $2 \times 31 = 62$ blocks. If the root gives a block, that block is half the space, only one path remains below it, and the total is at most 32. The range `0.0.0.1` to `255.255.255.254` reaches 62, and a test checks it.
- **IPv6:** The walk is the same class with a width of 128. Only parsing and formatting change. The source gives no IPv6 interface, so confirm the accepted text forms first.

**Follow-ups:**

1. **Faster or less memory:** Memory is already $O(1)$, and each call is $O(1)$. The slow part is text work, so I parse once and format only the addresses that I return. A step skips addresses without formatting them. A batch saves the caller some call overhead. If profiling shows that the batch matters, I would compute how many addresses remain and format a `range` in one comprehension.
2. **IPv6:** I treat the address as an unsigned 128-bit integer. Python integers handle this directly. Other languages may need a big integer type or two 64-bit halves with a carry. One reported candidate lost time looking up a big integer API, so I would check that API before the interview. I never build the list for a `/0` or a `/64`.
3. **Many iterators on one network:** I would compute the pair of bounds once per network and prefix, and share it. Each iterator then keeps only its cursor and its move. The bounds are a shift and an addition, so the gain is small until the number of iterators is very large.
4. **Millions of addresses at once:** I would create the integers with a vectorized range, such as NumPy `arange` with a 64-bit type, and process them in chunks. The 64-bit type matters because the exclusive end can be $2^{32}$, which does not fit in 32 unsigned bits. I would keep integers through the pipeline and format text only at the output.
5. **Validation and the start address:** I validate the four numbers and the prefix, because a silent error gives wrong addresses. The start is inside its own block by definition, since the block is computed from it. If the interviewer passes a network and a start separately, I add a `low <= start <= high` check.

**Pitfalls:**

- In `range_to_cidrs`, the start can be aligned to a larger block than the rest of the range can hold. The size must respect both limits.
- The end addresses are included. Using `low + 2**h` as the last address returns one address too many.
- The phrase "stops immediately" for `255.255.255.255` means after one address. Returning nothing also breaks the `/32` example.
- The source says that a `/31` yields exactly two addresses. This is true for a walk that starts at the near end. `10.0.0.1/31` in a forward walk returns one address, which follows from the rule about the start.
- The start of the walk is not the network address. Starting at the network address breaks the `/29` example.
- Python integers have no fixed width. A mask that is built with `~` or `<<` needs `& 0xFFFFFFFF`. The two shifts in this solution avoid the mask.
- `int(" 5")`, `int("+5")`, `int("1_0")` and `int` of non-ASCII digits all succeed in Python. Check the characters before you convert.
- `1::2:3:4:5:6:7:8` is not valid IPv6, because `::` must replace at least one group.

**How to say it in the interview:**

1. "I will ask two things first. Do I need to validate the text, and does a CIDR walk start at the given address?"
2. "I will store the address as a 32-bit integer, so carry and borrow become ordinary addition."
3. "I keep a low bound, a high bound and a signed move. A bare address is just the block with prefix 0."
4. Type the parser, the formatter, the constructor and `__next__`. Run the part's tests at once, because the next part stays closed until they pass and the time limit is strict.
5. "The step changes only the move, and the batch calls `next`, so the boundary rule stays in one place."
6. "Each call is constant time with constant memory. For IPv6 I change the width, the parser and the formatter."

Reports say that this round rewards working code and fast debugging. Keep comments short, and speak the edge cases while you type.
