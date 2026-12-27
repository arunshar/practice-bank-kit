# m077: Product of the last K values in a stream, solution

The source gives only a one-line mention and a one-line preparation hint. The hint suggests a circular buffer with a running product that is rebuilt around zeros. That hint fits a fixed `k`, so it appears under Variant A. The base solution handles a different `k` on every query.

**Clarifying questions:**

- Is `k` fixed for the whole stream, or does each query bring its own `k`? This answer decides the data structure.
- Can the values be zero or negative? Are they integers?
- Can `k` be larger than the number of values so far? I raise an error in that case.
- Do the products fit in a machine word, or do I need big integers or a modulus?
- Is the stream long enough that I must bound the memory?

**Brute force:** Store every value, and multiply the last $k$ values on each query. An `add` costs $O(1)$ and a query costs $O(k)$. With $n$ adds and $q$ queries the total is $O(n + qk)$ multiplications, which reaches about $4 \times 10^8$ for 20,000 adds and 20,000 full-length queries.

**Optimal approach:** Store running products. Let $P_i$ be the product of the first $i$ values, with $P_0 = 1$. When no value is zero, the product of the last $k$ of $n$ values is $P_n / P_{n-k}$. The early values cancel, and the division has no remainder.

A zero breaks this formula, because every later $P_i$ would be 0. The key insight is that a zero also makes the old history useless. Any query that reaches back to the zero has the answer 0, and any query that does not reach it needs only the values after it. So `add(0)` resets the list to `[1]`. The list then covers only the run of nonzero values since the latest zero. If `k` is larger than the length of that run, the answer is 0. Otherwise the answer is one division.

Here is the trace for Example 1. After 6, 0, 2, 7, 3 the list is `[1, 2, 14, 42]`, and the run length is 3.

| Query | Work | Result |
| --- | --- | --- |
| `get_product(2)` | 42 / 2 | 21 |
| `get_product(3)` | 42 / 1 | 42 |
| `get_product(4)` | 4 is larger than the run length 3 | 0 |

**Why it is optimal:** Each call does a constant number of arithmetic steps, and no method can do less than constant work per call. Memory that grows with the stream is also necessary when products can be arbitrarily large. Suppose that every value is 1 or 2, and $n$ values have arrived. The answers for $k = 1, \dots, n$ reveal every value, because the answer for $k$ divided by the answer for $k - 1$ is the $k$-th latest value. The $2^n$ possible streams therefore need different memory states, so the structure needs at least $n$ bits. The same argument with only 1 and -1 keeps every product inside 32 bits, so the bound also holds under the stated constraints.

**Complexity:** `add` takes amortized $O(1)$ time, because a Python list sometimes resizes. `get_product` takes $O(1)$ time. The memory is $O(r)$ words, where $r$ is the length of the longest nonzero run, and $r \le n$. These bounds count one arithmetic operation as one step. That is fair under the 32-bit constraint, because the stored products are products of contiguous parts of the stream. Without that constraint, $P_i$ can have $O(i)$ bits, and each multiplication or division costs more.

**Variants:**

- **Variant A, fixed window:** Keep the last $k$ values in a circular buffer. Also keep the number of zeros in the window and the product of its nonzero values. A new value overwrites the oldest one. If the old value is zero, reduce the zero count, and otherwise divide it out. The answer is 0 when the count is positive, and it is the stored product otherwise. Each call takes $O(1)$ arithmetic steps, and the memory is $O(k)$. No rebuild is needed. Python integers cannot overflow, but a fixed-width integer can. The stored product skips zeros, so it can leave 32 bits although every real window product fits. For the values 100, 100, 100, 100, 0, 100, 100, 100, 100 it reaches $10^{16}$. In such a language I would use the queue from Variant B without the modulus, because it only stores products of contiguous parts.
- **Variant B, modulus:** Division modulo a composite number may not exist, so the code avoids division. It keeps the window as a queue made of two stacks. The older stack stores products from each value to the end of that stack, and the newer stack stores raw values with one running product. The answer multiplies the two products. Each value moves between the stacks at most once, so `add` is amortized $O(1)$, with a worst case of $O(k)$ for one call. The memory is $O(k)$.
- **Variant C, capped k:** Use the base solution, but trim the list. When it holds more than $2 \cdot max\_k + 1$ entries, keep the last $max\_k + 1$ entries and divide each one by the first. A trim costs $O(max\_k)$ and leaves room for $max\_k$ more adds, so the cost per add is amortized $O(1)$. The division also stops the integers from growing with the stream.

**Follow-ups:**

1. **Endless stream:** Exact answers for every possible `k` need memory that grows with the nonzero run, by the argument above. So I would ask for a limit on `k`. A fixed `k` leads to Variant A, and a maximum `k` leads to Variant C. A `k` larger than the limit should raise an error, because a silent wrong answer is worse.
2. **Overflow or modulus:** I would first ask for the range of the products. If only a remainder is needed, Variant B works for a fixed window and any modulus. For a changing `k` and a prime modulus $p$, I can keep the prefix products and multiply by a modular inverse, which costs $O(\log p)$ per query. A multiple of $p$ must then reset the list exactly as a zero does. For a changing `k` and a composite modulus, a segment tree over the values answers in $O(\log n)$ without division.
3. **Worst case for zeros:** In the base solution `add(0)` drops the old list. The logical work is constant, although freeing a long list takes time that is linear in its length. That cost is paid once per stored entry, so it stays amortized $O(1)$. In the fixed window, the source hint rebuilds the product when a zero is involved. If the rebuild happens only when the last zero leaves the window, two rebuilds are more than $k$ adds apart, so the cost is amortized $O(1)$ with single calls of $O(k)$. The zero count removes those slow calls.
4. **Floating-point values:** Prefix products can overflow to infinity or underflow to 0, and a division then gives a wrong answer. Repeated division in a window also builds up rounding error. I would use the two-stack queue without a modulus, because it only multiplies values that are in the window. Another option is to store sums of logarithms with a sign count and a zero count. That option gives an approximate answer, and it handles very large and very small products.
5. **Changing an older value:** One change can affect every later prefix product, so a prefix list needs $O(n)$ per update. A segment tree that stores the product of each block supports an update and a range product in $O(\log n)$ each. It handles zeros without a special case.
6. **Last T seconds:** Keep a queue of (timestamp, value) pairs with the zero count and the nonzero product from Variant A. The overflow warning there also applies here. Before each query, remove every pair that is too old. Each pair enters once and leaves once, so the cost is amortized $O(1)$. I would ask whether an item that is exactly T seconds old counts, and what an empty window should return.
7. **Threads:** An `add` changes the count and the list together, and a query reads both. I would put one lock around each method, because the critical sections are short. If reads dominate, a writer can publish an immutable snapshot, but copying the list on each add costs $O(r)$. I would measure before I choose that.

**Pitfalls:**

- Keeping one running product with no plan for zero makes every later answer 0 and leads to a division by zero.
- The comparison is `k > run length`. An off-by-one error here returns 0 for a query that starts just after the zero.
- In Python, `prefix[-1 - k]` with a bad `k` can read a valid but wrong entry. Check `k` before you index.
- A `k` that is larger than the whole stream is an error, but a `k` that only reaches past a zero gives 0. The total count tells the two cases apart.
- Use `//` and not `/`. Float division loses precision above $2^{53}$. Floor division is safe for negative numbers here because the division is exact.
- In the fixed window, remove the evicted value by checking the evicted value itself, not the new one.

**How to say it in the interview:**

1. "First I want to confirm whether `k` changes per query, and whether zeros and negative values can appear."
2. "The direct solution multiplies the last `k` values each time. That is $O(k)$ per query, and I want $O(1)$."
3. "I will store prefix products, so the answer is the latest prefix divided by the prefix from `k` steps ago."
4. "A zero breaks the division. But any range that includes the zero has product 0, so I reset the list at each zero and return 0 when `k` is larger than the current run."
5. "Let me trace 6, 0, 2, 7, 3 with `k` equal to 3 and 4, because those two queries sit on each side of the zero."
6. "Both calls are $O(1)$ in arithmetic steps, and the memory is linear in the nonzero run. If `k` is fixed, I would switch to a circular buffer with a zero count, which needs only $O(k)$ memory."
