# b130: Solution

**Clarifying questions:**

- Does a single element count? The source says that it does.
- What should an empty array return? I use 0.
- Can values be negative or zero? This matters for the parity test in some languages.
- What are the limits on $n$? They decide whether $O(n^2)$ passes and whether the answer overflows 32 bits.
- Are subarrays counted by position or by distinct content? I count by position.

**Brute force:** Take each of the $O(n^2)$ subarrays and check all of its neighbor pairs. This costs $O(n^3)$ time. A better version fixes the left end, extends to the right and stops at the first equal parity. That costs $O(n^2)$ time and $O(1)$ space.

**Optimal approach:** Count the subarrays by their right end. Let $c_i$ be the length of the longest alternating subarray that ends at index $i$.

- If `nums[i]` and `nums[i-1]` differ in parity, then $c_i = c_{i-1} + 1$.
- Otherwise $c_i = 1$.

Every suffix of that longest block is alternating. No longer subarray that ends at $i$ is alternating, because it holds the bad pair. So exactly $c_i$ valid subarrays end at $i$, and the answer is $\sum_i c_i$.

For `[1, 2, 2, 3, 4]` the values of $c_i$ are 1, 2, 1, 2, 3. Their sum is 9.

**Why it is optimal:** Any correct algorithm must read every element when $n \ge 2$. Take a fully alternating array, and suppose the algorithm never reads index $i$. Flipping the parity of that element breaks at least one neighbor pair, so the true count drops. The algorithm sees the same reads and gives the same answer, which is then wrong for one of the two arrays. So $\Omega(n)$ time is needed.

**Complexity:** The base solution takes $O(n)$ time and $O(1)$ extra space.

**Variants:**

- **Longest:** The answer is $\max_i c_i$. The code builds the list of $c_i$ for clarity. A single running maximum needs only $O(1)$ space.
- **Minimum length:** Index $i$ contributes $\max(0, c_i - k + 1)$ subarrays of length $k$ or more.
- **Online input:** The state is the last parity, the current length and the total. Each `add` costs $O(1)$.
- **Many ranges:** Precompute $c_i$, their prefix sums and the last index of each maximal block. A query cuts only the block that holds `left`. If $m$ elements of that block lie in the range, they give $m(m+1)/2$. All later values of $c_i$ are unchanged, so the prefix sums give their total. The cost is $O(n)$ to prepare and $O(1)$ for each query.

**Follow-ups:**

1. **Size of the answer:** The maximum is $n(n+1)/2$. At $n = 10^5$ this is 5,000,050,000, which does not fit in 32 bits. It first overflows at $n = 65536$. Use `long long` in C++ and `long` in Java. Python integers do not overflow.
2. **Negative values:** In C++ and Java, `-3 % 2` is `-1`. A test such as `x % 2 == 1` then treats a negative odd value as even. Use `x % 2 != 0` or `x & 1` on two's complement integers.
3. **Stream:** The exact count and the longest length need only a constant number of variables. The total grows like $n^2$, so its bit length still grows slowly.
4. **Range queries:** Use the method under Many ranges. It costs $O(n + q)$ in total.
5. **Chunks:** For each chunk keep its length, total, first and last parity, the length of its alternating prefix and of its alternating suffix. When the boundary parities differ, the merged total is the two totals plus `left.suffix * right.prefix`. The merged prefix grows into the right chunk only if the whole left chunk alternates, and the suffix is symmetric. The merge is associative, so chunks can be combined in any grouping that keeps their order.
6. **Updates:** Put the same summary in a segment tree. An update costs $O(\log n)$, and the root holds the total. A range query costs $O(\log n)$.

The code does not implement follow-ups 5 and 6.

**Pitfalls:**

- Adding 1 for each element and also adding $c_i$ counts the single elements twice.
- Resetting the length to 0 at a bad pair is wrong. The current element alone is valid, so the reset value is 1.
- Summing $L(L+1)/2$ for each block is correct, but it is easy to forget the last block.
- The word "zigzag" often means rising and falling values. This problem compares parity only.
- A 32-bit counter overflows on long alternating arrays.

**How to say it in the interview:**

1. "I will confirm that single elements count and that an empty array gives 0."
2. "Checking every subarray is $O(n^2)$ or worse, so I will count by right end."
3. "I keep the length of the alternating block that ends at the current element. That length is also the number of valid subarrays ending here."
4. "When the parity matches the previous one, the length goes back to 1."
5. "I will trace `[1, 2, 2, 3, 4]`: the lengths are 1, 2, 1, 2, 3, so the answer is 9."
6. "This is $O(n)$ time and $O(1)$ space, and the total needs 64 bits in C++ or Java."
