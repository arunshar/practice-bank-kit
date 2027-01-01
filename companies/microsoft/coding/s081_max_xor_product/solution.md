# s081: Maximum XOR product, solution

**Clarifying questions:**

- Do I maximize the true product and reduce it afterward? I assume yes.
- Is $2^n$ itself excluded, so that `n = 0` leaves only `x = 0`? The statement says so.
- Do you want the score or the `x` that reaches it? The base problem wants the score.
- Can the inputs be wider than 64 bits? The limits say 50 bits.

**Brute force:** Try every `x` from 0 to $2^n - 1$ and keep the largest product. This takes $O(2^n)$ time and $O(1)$ space. At `n = 50` that is about $10^{15}$ products, which is far too slow. It is still the right oracle for small tests.

**Optimal approach:** Write $L = a \oplus x$ and $R = b \oplus x$. Only the low $n$ bits of $L$ and $R$ can change, so the higher bits are fixed. Look at each free bit position.

- **The bits of a and b are equal:** `x` can turn both result bits into 1, and it should. Both factors grow.
- **The bits differ:** One result bit is 1 and the other is 0, whatever `x` does. We only choose which side gets the 1.

The key insight is that the differing bits add the same total to $L + R$ in every case. The sum is therefore fixed once the equal bits are set. Two numbers with a fixed sum have the largest product when they are closest together. So we scan from the highest free bit to the lowest and give each contested 1 to the side that is smaller so far. If the sides are level, either one may take it.

For `12 5 4`, the numbers are 1100 and 0101. The bits differ at positions 3 and 0, and they are equal at positions 2 and 1. One side takes the 1 at position 3, so the other side takes the 1 at position 0. The factors are 1110 and 0111, which are 14 and 7.

**Why it is optimal:**

1. **Equal bits:** Suppose both results have a 0 at an equal position $i$. Flipping bit $i$ of `x` changes $LR$ into $(L + 2^i)(R + 2^i)$, which is strictly larger. Every best `x` therefore sets both results to 1 at every equal position.
2. **Fixed sum:** Each differing position $i$ adds exactly $2^i$ to $L + R$. After step 1, the sum $S = L + R$ is the same for all remaining choices.
3. **Smallest gap:** $LR = (S^2 - (L - R)^2) / 4$, so the best choice minimizes $|L - R|$.
4. **The scan reaches the smallest gap, case 1:** Suppose the fixed high parts differ. Then they differ by at least $2^n$. The free differing bits sum to less than $2^n$, so they cannot close the gap. The gap is smallest when all of them go to the smaller side, and the scan does that.
5. **Case 2:** Suppose the fixed high parts are equal. Let $t$ be the highest differing free position. One side gets $2^t$. The lower differing bits sum to less than $2^t$, so giving all of them to the other side makes the gap smallest. The scan does that too. If no position differs, there is nothing to choose.

The scan is also optimal in the number of bits it reads, up to a constant. Take $a = b = 0$ with $1 \le n \le 50$, where the score is $(2^n - 1)^2$. If a method skips free bit $i$ of $b$, setting that bit changes the score to $(2^n - 1)(2^n - 1 - 2^i)$. The two scores differ by $2^i (2^n - 1)$. The modulus is prime and it divides neither factor for these $n$, which I checked by direct computation. The two answers differ after reduction, so the method would be wrong on one of the inputs. Any correct method must therefore read all $n$ free bits of $b$ on this input.

**Complexity:** The scan takes $O(n)$ steps and $O(1)$ extra space when the values fit in a machine word. With $n \le 50$ that is at most 50 steps.

**Variants:**

1. **Report the choice:** Build `x` during the same scan. A tie between the sides happens only at the highest differing bit when the high parts are equal. After it, every later choice is forced. Setting that bit of `x` to 0 gives the smaller `x`. The function `max_xor_product` calls this one and multiplies the two factors.
2. **No loop:** Let `differ` be the free positions where `a` and `b` differ, and let `common` be the other free positions. Both sides get `common`. If the high parts differ, the smaller side also gets all of `differ`. If they are equal, one side gets the top bit of `differ` and the other gets the rest. This is $O(1)$ word operations.
3. **Any upper bound:** Let `end = limit + 1`. Any `x < end` first falls below `end` at some bit where `end` has a 1. At that bit `x` has a 0, above it `x` copies `end`, and below it `x` is free. Each set bit of `end` therefore gives one block of the form "fixed prefix plus $i$ free bits". XOR the prefix into `a` and `b`, solve the block with variant 2, and keep the largest true product. There are at most 50 blocks for a 50-bit limit, so the time is $O(\log limit)$ word operations.

**Follow-ups:**

1. **Why the modulus waits:** Reduction does not keep order. A score of 1,000,000,008 beats a score of 5, but its remainder is 1. The comparison between the two sides must use the true prefixes for the same reason. In variant 3 the comparison between blocks must use true products.
2. **C++ or Java:** Each factor is below $2^{50}$, so it fits in a signed 64-bit integer. The product can approach $2^{100}$, so it does not fit. Reduce each factor first, and then the product is below $2^{60}$. Write `1LL << bit` in C++ and `1L << bit` in Java, because a plain `1 << bit` is only 32 bits wide. Variant 3 compares true products, so it needs `__int128` in C++ or `BigInteger` in Java.
3. **Convincing argument:** Say the three facts in order. Equal bits become 1 on both sides, the sum is then fixed, and a fixed sum wants the smallest gap. Then support it with a brute-force check on small inputs.
4. **How many best values:** There are one or two. Step 1 forces `x` at every equal position. If the high parts differ, or if no free bit differs, the rest is forced as well and there is one best `x`. If the high parts are equal and some free bit differs, either side may take the top differing bit. That gives two values, such as 2 and 11 for `12 5 4`.
5. **Millions of queries:** Use the version without a loop, because it needs only a few word operations per query. The queries are independent, so they can also be split across threads or vector lanes.

**Pitfalls:**

- Do not reduce the factors before the scan is finished, because the scan compares their true sizes.
- Start the prefixes at `a >> n` and `b >> n`. Starting both at 0 ignores the fixed high bits and gives a wrong answer on `8 3 2`, where the correct result is 24.
- Free bits run from $n - 1$ down to 0. Bit $n$ is not free.
- Do not give every contested 1 to the same side when the high parts are equal. For `12 5 4` that gives $15 \cdot 6 = 90$.
- Handle `n = 0`, where the answer is simply $ab$ modulo 1,000,000,007.

**How to say it in the interview:**

1. "I will confirm that we maximize the true product, and that the modulus only applies to the output."
2. "Trying every x costs $2^n$, so I will look at one bit position at a time."
3. "Where a and b agree, I can make both results 1. Where they differ, exactly one side gets the 1."
4. "The sum of the two factors is then fixed, so the best product comes from the closest pair. I go from the top bit and give each contested 1 to the smaller side."
5. "On 12, 5 and 4 this gives 14 times 7, which is 98."
6. "It takes n steps and constant space. I would test n = 0, equal inputs, different high bits, and a small brute force."
