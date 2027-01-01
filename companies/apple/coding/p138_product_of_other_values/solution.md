# p138: Solution

The task, the first follow-up, the first two examples and the limits come from the source. The variants and the other follow-ups are mine. The answer is reused from the linkedin bank (l053).

**Clarifying questions:**

- May I use division? The source asks for a solution without it as a follow-up.
- Can the list hold zeros or negative numbers? The second example has both.
- What is the shortest list? The source says two elements, and I raise `ValueError` below that.
- Does the returned list count as extra space? The usual answer is no.
- The answers fit in 32 bits. May I use a wider type for intermediate values?

**Brute force:** For each position, multiply the other $n - 1$ elements. This takes $O(n^2)$ time and $O(1)$ extra space. For $n = 1000$ that is about $10^6$ multiplications. This is fast enough in practice, but it repeats almost the same product for each position.

**Optimal approach:** The elements other than `nums[i]` form two groups, which are the elements to its left and the elements to its right. The answer at `i` is the product of the left group times the product of the right group.

Neighboring positions share almost all of this work. The left product at `i + 1` is the left product at `i` times `nums[i]`, so one forward pass gives every left product. One backward pass gives every right product in the same way.

1. Go left to right with a running product `left` that starts at 1. Store `left` in `result[i]` first, and then multiply `left` by `nums[i]`.
2. Go right to left with a running product `right` that starts at 1. Multiply `result[i]` by `right` first, and then multiply `right` by `nums[i]`.

The order inside each step matters. Each running product is used before `nums[i]` joins it, so `nums[i]` never enters its own answer.

This is the trace for `[1, 2, 4, 6]`:

```text
after the forward pass:   [1, 1, 2, 8]
right products used:      [48, 24, 6, 1]
result:                   [48, 24, 12, 8]
```

Zeros need no special case, because the code never divides.

**Why it is optimal:** A correct algorithm must read every element. Suppose it skips `nums[j]` on a list of ones. Changing `nums[j]` from 1 to 2 changes the answer at every other position, and there is at least one because $n \ge 2$. The algorithm sees the same data in both cases, so it gives a wrong answer in one of them. Reading $n$ elements takes $\Omega(n)$ time, and the two passes take $O(n)$ time.

**Complexity:** The time is $O(n)$, with about $3n$ multiplications. The extra space is $O(1)$ beyond the returned list. These counts treat one multiplication as a constant-time step, which holds when the products fit in a machine word. In Python, very large products make each multiplication slower.

**Variants:**

| Function | Time | Extra memory without the output |
|---|---|---|
| `product_except_self` | $O(n)$ | $O(1)$ |
| `product_except_self_with_division` | $O(n)$ | $O(1)$ |
| `product_outside_windows` | $O(n)$ | $O(1)$ |
| `grid_product_except_self`, $r$ rows and $c$ columns | $O(rc)$ | $O(1)$ |

1. **Division is allowed:** Count the zeros and multiply the nonzero elements into a product $P$. With no zero, the answer at `i` is $P / \text{nums}[i]$. With one zero, the answer is $P$ at the zero and 0 elsewhere. With two or more zeros, every answer is 0. The division is exact, so `//` is also correct for negative numbers.
2. **Leave out a window:** The window that starts at `s` leaves out `nums[s]` to `nums[s + width - 1]`. The answer is the product of the elements before `s` times the product of the elements from `s + width` on. The same two passes work, and the base problem is the case `width = 1`.
3. **Grid with a modulus:** Read the grid row by row as one long list, and run the same two passes. Reduce after each multiplication to keep the numbers small. Dividing by a cell would need its inverse modulo `modulus`, and that inverse does not exist when the two share a factor. An example is 10 modulo 6. The two passes need no inverse.

**Follow-ups:**

1. **Linear time without division:** Yes. This is the two-pass method above, and it is the one to write first.
2. **Constant extra space:** Yes. A first version may keep two helper lists, one for left products and one for right products. The left products can go directly into the returned list, and the right product needs only one variable. The code in `solution.py` does this.
3. **Problems with division:** Division by zero is the main problem, and one zero and several zeros need different answers. Floating-point division is the second problem, because it rounds large products. I count the zeros and use exact integer division, as in variant 1.
4. **Overflow in C++ or Java:** Yes, in three cases.
   - The last step of each pass multiplies the running product by the final element. That gives the product of the whole list, which no answer uses. For seven values of 20 and one value of 2, every answer fits, and the largest is $20^7 = 1.28 \cdot 10^9$. The whole product is $2.56 \cdot 10^9$, and it is above $2^{31} - 1$. A C++ or Java version can skip that last multiplication.
   - With two or more zeros, every answer is 0, but a run of large values beside them can still overflow. For eight values of 20 followed by two zeros, the left product reaches $20^8 = 2.56 \cdot 10^{10}$.
   - The sign gives one rare case. The limits of a signed type are $-2^{31}$ and $2^{31} - 1$. Take seven values of 16, then 8, then two values of -1. Every answer fits, but the left product reaches $+2^{31}$ and does not fit.
   - A 64-bit running product fixes the first and the third case, because it is then at most 20 times larger than an answer. It does not fix the second case, because a run of 15 values of 20 already passes $2^{63}$.
   - Unsigned 32-bit arithmetic covers all three cases in C++. It wraps modulo $2^{32}$ by definition, and multiplication stays correct modulo $2^{32}$. The final value is therefore right whenever the true answer fits in 32 bits. Java's `int` wraps in the same way.
5. **Updates between queries:** Keep a segment tree, which is a binary tree where each node stores the product of its range. An update recomputes $O(\log n)$ nodes. A query multiplies the product of the left range by the product of the right range, also in $O(\log n)$. If division is allowed, I keep the nonzero product and the zero count, and both operations use $O(1)$ arithmetic steps.
6. **Many machines or threads:** Split the list into $p$ blocks.
   - Each worker computes the product of its own block.
   - A coordinator runs the base algorithm on these $p$ block products. This gives each block the product of all blocks before it and the product of all blocks after it.
   - Each worker then runs the two passes on its block, and starts `left` and `right` from those two values.
   - The time is $O(n/p + p)$ plus communication. Each worker sends one number and receives two.
7. **Other operations:** The two passes need an associative operation with an identity element, which is a starting value that changes nothing. They do not need an inverse.
   - Maximum works with $-\infty$ as the start, and greatest common divisor works with 0. Neither operation has an inverse, so the division idea fails for them.
   - Matrix multiplication also works for square matrices of one size, but the order matters. The forward pass must compute `left * nums[i]`, the backward pass must compute `nums[i] * right`, and the answer is `left * right`.

**Pitfalls:**

- Updating the running product before using it puts `nums[i]` into its own answer.
- The division version fails on zeros when it checks only for "some zero" and does not count them.
- Using `/` in Python gives a float, which loses exact digits above $2^{53}$.
- Skipping positions by value, as in `if x != nums[i]`, drops duplicates. Positions must be compared.
- In C++ and Java, `%` can return a negative number for a negative product. The grid variant must then add the modulus. Python's `%` does not have this problem with a positive modulus.
- In the window variant, the backward pass multiplies by `nums[start + width - 1]`, which is the last element of the current window. Using `nums[start]` is right only when `width` is 1.

**How to say it in the interview:**

1. "I will assume that division is not allowed, that zeros can appear, and that the returned list does not count as extra space."
2. "The direct way multiplies all other elements for each position, and that takes quadratic time."
3. "Each answer is the product of everything on the left times the product of everything on the right. Both can be built with running products."
4. "I store the left products in the result on a forward pass. On a backward pass I multiply in the right products with one variable."
5. "I will trace `[-1, 0, 1, 2, 3]` by hand. The result is `[0, -6, 0, 0, 0]`, and the zero needs no special case."
6. "This takes linear time and constant extra space. Every element must be read, so linear time is the best possible. In C++ I would also discuss overflow."
