# l053: Product of array except self, solution

The report gave only the number LeetCode 238. This solution answers the standard problem, and every variant is mine.

**Clarifying questions:**

- May I use division? The standard problem says no.
- Can the list hold zeros or negative numbers? I assume yes to both.
- What is the shortest list? I assume two elements, and I raise `ValueError` below that.
- Do the products fit in 32 or 64 bits? Python does not overflow, but C++ and Java do.
- Does the returned list count as extra space? The usual answer is no.

**Brute force:** For each position, multiply the other $n - 1$ elements. This takes $O(n^2)$ time and $O(1)$ extra space. For $n = 10^5$ that is about $10^{10}$ multiplications, which is too slow.

**Optimal approach:** The elements other than `nums[i]` form two groups, which are the elements to its left and the elements to its right. The answer at `i` is the product of the left group times the product of the right group.

Neighboring positions share almost all of this work. The left product at `i + 1` is the left product at `i` times `nums[i]`, so one forward pass gives every left product. One backward pass gives every right product in the same way.

1. Go left to right with a running product `left` that starts at 1. Store `left` in `result[i]` first, and then multiply `left` by `nums[i]`.
2. Go right to left with a running product `right` that starts at 1. Multiply `result[i]` by `right` first, and then multiply `right` by `nums[i]`.

The order inside each step matters. Each running product is used before `nums[i]` joins it, so `nums[i]` never enters its own answer.

This is the trace for `[2, 3, 5]`:

```text
after the forward pass:   [1, 2, 6]
right products used:      [15, 5, 1]
result:                   [15, 10, 6]
```

Zeros need no special case, because the code never divides.

**Why it is optimal:** A correct algorithm must read every element. Suppose it skips `nums[j]` on a list of ones. Changing `nums[j]` from 1 to 2 changes the answer at every other position, and there is at least one because $n \ge 2$. The algorithm sees the same data in both cases, so it gives a wrong answer in one of them. Reading $n$ elements takes $\Omega(n)$ time, and the two passes take $O(n)$ time.

**Complexity:** The time is $O(n)$, with about $3n$ multiplications. The extra space is $O(1)$ beyond the returned list. These counts treat one multiplication as a constant-time step, which holds when the products fit in a machine word. In Python, very large products make each multiplication slower.

**Variants:**

1. **Division is allowed:** Count the zeros and multiply the nonzero elements into a product $P$. With no zero, the answer at `i` is $P / \text{nums}[i]$. With one zero, the answer is $P$ at the zero and 0 elsewhere. With two or more zeros, every answer is 0. The division is exact, so `//` is also correct for negative numbers. This takes $O(n)$ time and $O(1)$ extra space.
2. **Leave out a window:** The window that starts at `s` leaves out `nums[s]` to `nums[s + width - 1]`. The answer is the product of the elements before `s` times the product of the elements from `s + width` on. The same two passes work, and the base problem is the case `width = 1`. This takes $O(n)$ time.
3. **Grid with a modulus:** Read the grid row by row as one long list, and run the same two passes. Reduce after each multiplication to keep the numbers small. Dividing by a cell would need its inverse modulo `modulus`, and that inverse does not exist when the two share a factor. An example is 10 modulo 6. The two passes need no inverse. This takes $O(rc)$ time for $r$ rows and $c$ columns.

**Follow-ups:**

1. **Constant extra space:** Yes. A first version may keep two helper lists, one for left products and one for right products. The left products can go directly into the returned list, and the right product needs only one variable. The code in `solution.py` does this.
2. **Problems with division:** Division by zero is the main problem, and one zero and several zeros need different answers. Floating-point division is the second problem, because it rounds large products. I count the zeros and use exact integer division, as in variant 1.
3. **Overflow in C++ or Java:** Yes, in two places.
   - The last step of each pass multiplies the running product by the final element. That gives the product of the whole list, which no answer uses. It can overflow even when every answer fits, so I skip that last multiplication.
   - With two or more zeros, every answer is 0, but a run of large values before the first zero or after the last zero can still overflow. For example, `[2^40, 2^40, 0, 0]` has a left product of $2^{80}$.
   - With at most one zero, the other steps are safe apart from one corner case. Each running product that is used is then either 0 or a divisor of some nonzero answer, so it is no larger than that answer in size.
   - The corner case is the sign. A running product of $+2^{63}$ overflows a signed 64-bit type, although an answer of $-2^{63}$ fits.
   - Unsigned arithmetic is a simple fix in C++. It wraps modulo $2^{64}$ by definition, and multiplication stays correct modulo $2^{64}$. The final value is therefore right whenever the true answer fits in the signed type. Java's `long` wraps in the same way.
4. **Updates between queries:** Keep a segment tree, which is a binary tree where each node stores the product of its range. An update recomputes $O(\log n)$ nodes. A query multiplies the product of the left range by the product of the right range, also in $O(\log n)$. If division is allowed, I keep the nonzero product and the zero count, and both operations use $O(1)$ arithmetic steps.
5. **Many machines or threads:** Split the list into $p$ blocks.
   - Each worker computes the product of its own block.
   - A coordinator runs the base algorithm on these $p$ block products. This gives each block the product of all blocks before it and the product of all blocks after it.
   - Each worker then runs the two passes on its block, and starts `left` and `right` from those two values.
   - The time is $O(n/p + p)$ plus communication. Each worker sends one number and receives two.
6. **Other operations:** The two passes need an associative operation with an identity element, which is a starting value that changes nothing. They do not need an inverse.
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

1. "I want to confirm that division is not allowed, that zeros can appear, and that the returned list does not count as extra space."
2. "The direct way multiplies all other elements for each position, and that takes quadratic time."
3. "Each answer is the product of everything on the left times the product of everything on the right. Both can be built with running products."
4. "I store the left products in the result on a forward pass. On a backward pass I multiply in the right products with one variable."
5. "I will trace `[4, 0, -2, 3]` by hand, in case I cannot run the code. The result is `[0, -24, 0, 0]`, and the zero needs no special case."
6. "This takes linear time and constant extra space. Every element must be read, so linear time is the best possible. In C++ I would also discuss overflow."
