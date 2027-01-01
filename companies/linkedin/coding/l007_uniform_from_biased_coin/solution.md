# l007: Uniform 0 to 6 sampler from a biased coin (solution)

**Clarifying questions:**

- Are the coin calls independent, and does p stay the same on every call? The whole method depends on both facts.
- Is p strictly between 0 and 1? A coin that always gives the same side carries no randomness.
- Must the probabilities be exact, or is an approximation enough? Here they must be exact.
- Is a loop with no fixed upper limit acceptable? The proof below shows that an exact method needs one.
- For the reverse part, how is p stored? A `Fraction` and a `float` lead to different exact answers.

**Brute force:** Flip the coin seven times. If exactly one flip is 1, return its position. Otherwise, start again. Each position has the same probability $p^6(1-p)$, so the answer is exactly uniform. A round succeeds with probability $7p^6(1-p)$, so the mean cost is $\frac{7}{7p^6(1-p)} = \frac{1}{p^6(1-p)}$ flips. That is 128 flips at $p = 1/2$, and it grows quickly as p falls. The tests use this method as an independent check.

A different first idea is to estimate p from many flips and then correct for it. An estimate has error, so the result would not be exactly 1/7.

**Optimal approach:** Build the sampler in three steps.

1. **Make a fair bit:** Flip the coin twice. The results (0, 1) and (1, 0) both have probability $p(1-p)$, because multiplication does not depend on order. Return 0 for (0, 1) and 1 for (1, 0). Throw away (0, 0) and (1, 1) and flip a new pair. This is von Neumann's trick, and it never needs the value of p.
2. **Make a number from 0 to 7:** Draw three fair bits and compute $4b_0 + 2b_1 + b_2$. Each of the eight values has probability 1/8.
3. **Reject 7:** If the value is 7, draw three new bits. The seven values that remain were equally likely before, so each has probability $\frac{1/8}{7/8} = \frac{1}{7}$.

The key insight is that rejection keeps equal chances equal. You need a set of equally likely outcomes that is large enough, and then you discard the extra ones.

**Source worked table:** The source gives this table for p = 0.3.

| Pair of coin flips | Result |
|---|---|
| (0, 0) | retry |
| (0, 1) | 0 |
| (1, 0) | 1 |
| (1, 1) | retry |

| Three fair bits | Result |
|---|---|
| (0, 0, 0) | 0 |
| (0, 0, 1) | 1 |
| ... | ... |
| (1, 1, 1) | 7, which is rejected |

The code follows these labels. Swapping the two labels in step 1 would be just as correct.

**Two slips on the source page:** They do not change the method.

- The page gives $\frac{1}{2p(1-p)}$ as the expected number of coin calls per fair bit. That number counts pairs. Each pair has two calls, so the number of calls is $\frac{1}{p(1-p)}$. The page's own total at the end uses the correct factor of 2.
- The page labels the range before rejection as [0, 7). Three bits give the values 0 to 7, which is [0, 8).

**Why it is optimal:** The claim has three parts, and each has its own limit.

- **The unbounded loop is necessary:** Suppose a method always stops within $m$ flips. At $p = 1/2$ every sequence of $m$ flips has probability $1/2^m$, so every output has a probability of the form $c/2^m$ with $c$ an integer. The equation $c/2^m = 1/7$ needs $7c = 2^m$, and 7 does not divide a power of 2. A method that works for every unknown p must also work at $p = 1/2$, so no such method exists.
- **The number of fair bits is the smallest possible for 7:** Steps 2 and 3 use $3 \cdot \frac{8}{7} = \frac{24}{7} \approx 3.43$ fair bits on average. View any method as a binary tree in which a leaf at depth $k$ has probability $2^{-k}$ and adds $k 2^{-k}$ to the mean. If one output has two leaves at depth $k$, then one leaf at depth $k-1$ has the same probability and a smaller cost. So the cheapest set of depths for an output uses each depth at most once, which is the binary expansion of 1/7. That expansion is $0.001001001\ldots$, with depths 3, 6, 9 and so on. The minimum is $7\sum_{j \ge 1} \frac{3j}{8^j} = \frac{24}{7}$, and the method reaches it.
- **The number of biased flips is not the smallest possible:** For a fixed p, the flips must supply the entropy of the output, so any exact method needs a mean of at least $\log_2 7 / H(p)$ flips, where $H(p)$ is the entropy of one flip in bits. At $p = 1/2$ this bound is about 2.81 flips, and the method uses about 13.71. Elias and Peres describe ways to extract more fair bits from longer blocks. They cost more code, and the simple method is the one to write in an interview.

**Complexity:** A pair succeeds with probability $2p(1-p)$, so a fair bit takes $\frac{2}{2p(1-p)} = \frac{1}{p(1-p)}$ calls on average. One output takes

$$3 \cdot \frac{8}{7} \cdot \frac{1}{p(1-p)} = \frac{24}{7p(1-p)}$$

calls on average. This is about 13.71 calls at $p = 0.5$, 16.33 at $p = 0.3$ and 38.10 at $p = 0.1$. A run of 100,000 samples per p gave 13.71, 16.35 and 38.04. The mean is a constant for a fixed p, and it grows without limit as p approaches 0 or 1. The space is $O(1)$. The worst case has no bound, but the function finishes with probability 1 when $0 < p < 1$.

**Variants:**

1. **Reverse direction, `get_random_01_biased`:** Write p exactly as $a/b$ in lowest terms. Draw a uniform integer X in $[0, b)$ from $k = \lceil \log_2 b \rceil$ fair bits, and redraw when $X \ge b$. Return 0 if $X < a$ and 1 otherwise. Exactly $a$ of the $b$ equally likely values give 0, so the probability is exactly $a/b$. A batch succeeds with probability $b/2^k > 1/2$, so the mean is below two batches, which is $O(\log b)$ calls. The end points have $b = 1$, so they use no calls. The cost has no worst-case bound when $b$ is not a power of 2.
2. **Fewer calls, `get_random_01_biased_few_calls`:** Think of the fair bits as the binary digits of a uniform real U in [0, 1). Return 0 when $U < p$. Compare the digits of U and p from the left, and stop at the first difference. Each digit differs with probability 1/2, so the mean is at most 2 calls for every p. Long division by $b$ produces the digits of p with exact integers. If the remainder of p reaches 0, all later digits of p are 0, so $U \ge p$ and the answer is 1. When $b = 2^k$, this method also has a worst case of k calls.

The value `0.1` shows why the type of p matters. As a `float` it is a fraction with denominator $2^{55}$, so the batch method draws 55 bits per call. `Fraction(1, 10)` needs 4 bits per batch. The digit method needs at most 2 calls on average for either one.

**Follow-ups:**

1. **Can it be O(1) in the worst case?** No. The first proof above covers every exact method that works for an unknown p. Say this directly, because the interviewer wants to hear the limit named. If a fixed time limit matters more than exactness, stop after R rounds and return a fallback value. For step 3 alone, R batches of fair bits leave a failure probability of $(1/8)^R$, and that number bounds the bias.
2. **How does it extend to [0, N)?** Take the smallest k with $2^k \ge N$, draw k fair bits, and reject values of N or more. In code, k is `(n - 1).bit_length()`. More than half of the $2^k$ values are accepted when $N \ge 2$, so the mean is below 2k fair bits, or $\frac{2k}{p(1-p)}$ coin calls. The batch method does not reach the minimum for every N. For N = 5 it uses 4.8 fair bits, and the binary-expansion argument above gives 3.6. Reusing the leftover randomness of a rejected value closes part of that gap.
3. **How do you sample a disk uniformly?** Draw the angle uniformly in $[0, 2\pi)$ and set $r = R\sqrt{U}$. The share of the area within distance r is $F(r) = (r/R)^2$. Setting $F(r) = U$ and solving gives the square root, which is inverse-CDF sampling. Using $r = RU$ would place half of the points in the inner quarter of the area. Another correct method draws points in the enclosing square and rejects those outside the disk. It accepts a share $\pi/4$ of them, or about 78.5%.
4. **How do you go in the reverse direction?** Use Variant 1. Ask how p is stored, keep p as the probability of 0, and never round p without saying so.
5. **What is the expected number of biased calls?** It is $\frac{24}{7p(1-p)}$. Say whether you count pairs or calls, because the two differ by a factor of 2.
6. **What if the coin always returns the same value?** The loop never ends. In a real service I would add a limit on consecutive equal pairs and raise an error that names the coin as the likely cause. With $p = 1/2$, 100 equal pairs in a row have probability $2^{-100}$. The limit must be larger for a very unfair coin.

**Pitfalls:**

- Do not reuse the second flip of a failed pair as the first flip of the next pair. With overlapping pairs the loop stops at the first change, so the result depends only on the very first flip, and the bias comes back.
- Do not map 7 to a valid value with `% 7`. The value 0 would then have probability 2/8.
- Do not keep some bits of a rejected batch without a proof. Bits from the batch (1, 1, 1) are known, so they carry no randomness.
- Do not add three fair bits together. The sum has a binomial distribution and it is not uniform.
- Do not use `n.bit_length()` for k. It draws one extra bit when N is a power of 2, and it then rejects half of the batches on average. The right width rejects no batches in that case.
- A few thousand samples cannot prove exactness. The tests list every coin sequence up to a fixed length and add the probabilities as fractions.

**Practice targets from the source:**

- Write the three steps of the main method on a board in less than 4 minutes.
- Write Variant 1 for an exact fraction in 15 minutes, with both end points.
- For a few small denominators, spend 10 minutes listing every k-bit batch. Check that exactly a of the b accepted values give 0. State the acceptance probability, and keep the expected cost apart from the worst case.

**How to say it in the interview:**

1. "I will first confirm that the flips are independent with a fixed p between 0 and 1, and that you want exactly 1/7."
2. "I flip twice. The results 01 and 10 have the same probability, p times 1 minus p, so they give me a fair bit. I retry on 00 and 11."
3. "Three fair bits give eight equally likely values. I reject 7 and retry, so each of the other seven has probability exactly 1/7."
4. Write the fair-bit helper, then the general [0, N) helper, and call it with 7. Trace one accepted case and one rejected case by hand.
5. "The expected cost is 24 over 7p(1 - p) coin calls. That counts calls and not pairs."
6. "There is no worst-case bound. With p equal to one half, m flips only give probabilities of the form c over 2 to the m, and 1/7 is not one of them."
