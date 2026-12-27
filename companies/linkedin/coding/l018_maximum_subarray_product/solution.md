# l018: Maximum product subarray, solution

**Clarifying questions:**

- Can the subarray be empty? The source says no, so one negative number alone returns itself.
- Can the list hold zeros and negative numbers? It can hold both, with values from -10 to 10.
- Do all products fit in 32 bits? The source promises this for every subarray.
- Do you want only the product, or also the position of the subarray? The base problem asks for the product.

**Brute force:** Fix each start, extend the end one step at a time, and keep a running product. This checks all $n(n+1)/2$ subarrays in $O(n^2)$ time and $O(1)$ extra space. For $n = 2 \cdot 10^4$ that is about $2 \cdot 10^8$ multiplications, which is slow in Python.

**Optimal approach:** Look at the subarrays that end at the current position. Keep two numbers about them, the largest product `highest` and the smallest product `lowest`.

The key insight is that a negative number reverses order. When the next value is negative, the smallest product so far becomes the largest one after the multiplication. A solution that keeps only the largest product has already lost the number it needs.

For the next value $x$, a subarray that ends at $x$ is either $x$ alone or an extension of a subarray that ended one step earlier. The new states therefore come from three candidates: $x$, `highest` $\cdot x$ and `lowest` $\cdot x$. Take their maximum and minimum, then compare the new `highest` with the best answer so far.

Zeros need no special branch. At a zero, all three candidates are 0. At the next value $x$, the candidate $x$ alone starts a new run.

Here is a dry run on `[-2, 3, -4]`:

| value | candidates | highest | lowest | best |
|---|---|---|---|---|
| -2 | first element | -2 | -2 | -2 |
| 3 | 3, -6, -6 | 3 | -6 | 3 |
| -4 | -4, -12, 24 | 24 | -12 | 24 |

**Why it is optimal:** The proof of correctness uses induction on the end position. Let $P$ be the set of products of subarrays that end at the previous position. The products that end at $x$ are $x$ itself and $p \cdot x$ for each $p$ in $P$. For a fixed $x$, the function $p \cdot x$ only rises or only falls as $p$ grows, or it stays at 0. Its maximum and minimum over $P$ are therefore reached at the largest or smallest $p$, and these are the two states we kept. Every subarray ends somewhere, so the best `highest` over all positions is the answer.

The time matches a lower bound. Suppose a correct algorithm skips some position on the input where every value is 1, and returns 1. Change the skipped value to 2 and the algorithm still returns 1, but the right answer is now 2. Any correct algorithm must therefore read all $n$ values of that input, which takes $\Omega(n)$ time. The extra space is already constant.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$. Both counts treat one multiplication as one step, which the 32-bit promise justifies.

**Variants:**

- **Report the subarray (mine):** Store the smallest start next to each state. Prefer the smaller start on a tie, and update the best answer only for a larger product or an equal product with a smaller start. The end only grows during the scan, so keeping the first match also gives the smallest end. Zeros need no special branch, although the start stored with a zero product may not be the smallest one. It matters only when the best product is 0. Then no subarray has a positive product, so the list cannot open with two nonzero values. Two negative values would have a positive product, and any other nonzero pair holds a positive value. The first zero is therefore at position 0 or 1, and the tie rule finds start 0 there. No later choice can beat start 0. The cost stays $O(n)$ time and $O(1)$ space.
- **Two-direction scan (an alternative for the base problem):** Take running products from the left and from the right, restart after each zero, and return the largest value seen. In a stretch without zeros, an even count of negatives makes the whole stretch the best choice. With an odd count, the best choice drops everything up to the first negative or everything from the last negative onward. This holds because every nonzero integer has size at least 1, so it would fail for fractions such as 0.5. The rule leaves a suffix or a prefix of the stretch, and a stretch with one element is its own prefix. A zero must also count as a candidate answer. This method has the same complexity, but it needs two passes.

**Follow-ups:**

1. **Why the sum solution fails:** Adding a number keeps the order of two running sums, so the largest sum is enough. Multiplying by a negative number reverses the order, so the smallest product can become the largest and we must keep it too.
2. **Overflow of intermediate values:** This cannot happen under the stated promise. `highest` and `lowest` are products of real subarrays that end at the previous position. Each candidate is therefore also the product of a real subarray, and the source promises that all of those fit in 32 bits.
3. **Without the 32-bit promise:** With 20,000 values of 10, the product is $10^{20000}$. Python integers stay exact, but each multiplication then costs time that grows with the length of the number, so the total becomes quadratic in $n$ in the worst case. In C++ or Java I would use a big-integer type, or ask whether the caller only needs the position. Sums of $\log |x|$ with a separate sign can rank candidates approximately, but rounding can misjudge very close products. For integers from -10 to 10, an exact comparison is possible by counting the prime factors 2, 3, 5 and 7, and then comparing big integers only for the final candidates.
4. **Stream:** The scan already works this way. Keep `highest`, `lowest` and `best` as object state, update them in $O(1)$ for each new number, and return `best`. The caller does not need to store old numbers.
5. **Floating-point values:** The recurrence stays the same in exact arithmetic, including for values between -1 and 1. In practice, long products can underflow to 0 or overflow to infinity, and infinity times 0 gives NaN, which breaks `max` and `min`. I would reject NaN and infinite inputs, and use a sign with a sum of logarithms when the range is large. Zero has no logarithm, so each zero must start a new run.

**Pitfalls:**

- Updating `highest` first and then using the new value to compute `lowest` gives wrong answers. Compute all candidates from the old states.
- Starting `best` at 0 returns 0 for `[-5]`, and the right answer is -5. Start all three variables from the first element.
- Leaving out the candidate $x$ alone keeps the state at 0 forever after the first zero.
- Returning the final `highest` is wrong, because the best subarray can end earlier. `[2, 3, -2, 4]` shows this.
- An empty list needs a stated rule. This solution raises `ValueError`.

**How to say it in the interview:**

1. "I will confirm that the subarray is nonempty, and that zeros and negatives are allowed."
2. "Brute force tries every start and end in quadratic time. I want one pass."
3. "For the sum version, I would keep the best sum that ends here. A negative number reverses the order of products, so here I keep both the largest and the smallest product that end here."
4. "For each value, the candidates are the value alone and the value times each old state. The value alone also handles the element after a zero."
5. "I will dry run `[-2, 3, -4]` by hand, where the smallest product -6 turns into 24. Then I will check `[-2, 0, -1]` and a single negative number."
6. "This takes linear time and constant space, and any correct solution has to read every element."

Code execution is often off in this interview, so practice the dry run aloud. The two problems share one call, so aim to finish the easier sum problem in well under half of the time.
