# l002: solution

**Clarifying questions:**

- Should the result be an index from 0 or a face from 1?
- Must the input sum to 1, or are these weights that I should normalize? What tolerance do you want?
- Can an entry be 0? What should happen with negative numbers, NaN or an empty list?
- How many draws follow one setup, and do the weights change between draws?
- Are the inputs probabilities or logits?
- May I pass in the random source, so that I can test the code?

**Brute force:** Draw $u$ from $[0, 1)$ and walk through the list. Subtract each probability from $u$ until the result is negative. This needs no setup, but each draw costs $O(N)$. With $N = 10^5$ and $10^5$ draws, it takes up to $10^{10}$ steps.

**Optimal approach:** Lay the categories side by side on the segment $[0, 1)$, so that category $i$ covers a piece of length $p_i$. A uniform point lands in piece $i$ with probability $p_i$, which is exactly what we need. This method is called inverse CDF sampling.

1. The right end of piece $i$ is the prefix sum $c_i = p_0 + \dots + p_i$. The setup computes all of them once.
2. The setup divides every prefix sum by the last one. The last boundary is then exactly 1.0, because $x / x = 1$ for a positive finite float.
3. A draw takes $u$ from $[0, 1)$ and finds the first boundary that is strictly greater than $u$. The boundaries never decrease, so binary search finds it.

`bisect_right(bounds, u)` returns exactly that position. The strict comparison gives the closed left end and the open right end. It also handles zeros: if $p_i = 0$ with $i > 0$, then $c_i = c_{i-1}$, so category $i$ is never the first boundary above $u$. If $p_0 = 0$, then $c_0 = 0$, and no $u \ge 0$ is below it.

The source traces its first example in this way. The probabilities `[0.1, 0.2, 0.3, 0.4]` give the boundaries `[0.1, 0.3, 0.6, 1.0]`. The draw 0.55 lies between 0.3 and 0.6, so the result is index 2. Both source examples agree with the code.

**Why it is optimal:** Consider any method that finds the category only by yes/no comparisons on $u$. Its decisions form a binary tree, and each category with a positive probability needs at least one leaf. A binary tree with $N$ leaves has depth at least $\lceil \log_2 N \rceil$, so some draw needs that many comparisons. Binary search matches this up to one comparison. The setup must read at least $N - 1$ entries. If two entries stayed unread, probability could move from one to the other, and the code would return the same results for two different distributions. Array indexing is not a yes/no comparison, and this is why the alias method in follow-up 2 can draw in $O(1)$ time.

**Complexity:** The setup takes $O(N)$ time. Each draw takes $O(\log N)$ time. The stored boundaries take $O(N)$ space.

**Variants:**

- **Logits:** Subtract the largest logit before the exponential, so the largest exponent is 0 and `exp` cannot overflow. The subtraction multiplies the numerator and the denominator by the same factor, so the softmax does not change. The same idea in log space is called log-sum-exp. For a single draw there is a shortcut: add independent Gumbel noise $-\log(-\log u)$ to each logit and take the argmax. It costs $O(N)$ per draw.
- **Ranker weights:** The division by the last prefix sum already normalizes the weights, so only the check on the sum changes. The code first rescales by a power of two when the sum would overflow.
- **Multinomial counts:** Call the sampler `num_draws` times and count. The time is $O(N + m \log N)$ for $m$ draws. When $m$ is much larger than $N$, go through the categories once and draw each count from a binomial, given the draws and the probability that are left. That needs $N$ binomial draws.
- **Exact integer weights:** Keep integer prefix sums and draw an integer ticket with `randrange(total)`. Python integers do not round, so each probability is exactly $w_i / W$, given a uniform ticket.
- **Exponential draw:** Solve $u = 1 - e^{-\lambda x}$ for $x$, which gives $x = -\ln(1 - u) / \lambda$. The code uses `log1p(-u)`, which stays accurate for tiny $u$.
- **Gaussian draw:** The normal CDF has no elementary inverse, so the code uses the Box-Muller method. For two independent standard normal values, half of the squared distance from the origin is exponential with rate 1, and the angle is uniform. The code draws both and converts them to $x$ and $y$.

**Follow-ups:**

1. **The probabilities do not sum to 1:** I ask what the numbers mean. If they are weights, I divide by the total and accept any positive sum. If the caller promises probabilities, I accept a rounding error of `1e-9`, rescale, and raise an error for anything larger. A sum of 0.7 usually signals a bug in an earlier step, and silent rescaling would hide it.
2. **Huge and concentrated distribution:**
   - **Speed:** The alias method (`RepeatedDrawSampler`) draws in $O(1)$ time after an $O(N)$ setup. It cuts the total probability into equal columns. Each column holds at most two categories, stored in two arrays: the share that the column keeps for its own category, and the index of the other category. A draw picks a uniform column and then flips one biased coin. The setup repeatedly takes one column below the average and one above it, and fills the low one from the high one. Every step finishes one column, so it is linear. The code gives a column only to positive weights, so the table shrinks when most weights are 0.
   - **Simple option:** Sort by falling probability and scan. The expected number of checks is $\sum_r r \, p_{(r)}$, where $p_{(r)}$ is the $r$-th largest probability. This is small when a few values hold most of the mass. A search tree shaped by a Huffman code needs less than $H(p) + 1$ comparisons on average, where $H$ is the entropy in bits.
   - **Accuracy:** Floats just below 1 are about $1.1 \times 10^{-16}$ apart. A tail category with a smaller probability can vanish between two boundaries. For example, `Sampler([1.0, 1e-17])` never returns index 1. Adding the small values first helps the sums. A better fix is two steps: first choose head or tail, and then sample inside the tail with its own normalization. Integer weights remove the problem.
3. **Uniform point in a circle:** The chance of a distance at most $r$ is the area ratio $(r/R)^2$. Setting this equal to $u$ gives $r = R\sqrt{u}$. The angle is uniform on $[0, 2\pi)$. Without the square root, half of the points would fall inside $R/2$, which holds only a quarter of the area. A second method draws points in the square around the circle and rejects those outside. It needs $4/\pi \approx 1.27$ proposals on average.
4. **Streaming weights:**
   - **Items arrive one at a time:** `StreamPicker` keeps the running total $W$ and one item. A new item with weight $w$ replaces the held item with probability $w / W$, where $W$ includes $w$. Item $j$ is held at the end with probability $\frac{w_j}{W_j} \cdot \frac{W_j}{W_{j+1}} \cdots \frac{W_{n-1}}{W_n} = \frac{w_j}{W_n}$. This is weighted reservoir sampling. For $k$ items without replacement, keep the $k$ largest keys $u_i^{1/w_i}$ in a heap.
   - **Weights change between draws:** One change can shift all later prefix sums, so the plain array needs $O(N)$ per change. `AdjustableSampler` keeps a binary tree of sums. A change updates the parents of one leaf, and a draw walks down from the root. Both take $O(\log N)$ time. A Fenwick tree also works, but it adds differences, so float error builds up over many changes. The tree here recomputes each parent from its children.
5. **Cost of rejection sampling:** One proposal is accepted with probability $\sum_i \frac{1}{N} \cdot \frac{p_i}{p_{\max}} = \frac{1}{N p_{\max}}$. The number of proposals is geometric, so its mean is $N p_{\max}$. This is 1 for a uniform list and $N$ when one category holds all the mass. With $N = 10^6$ and $p_{\max} = 0.9$, the mean is 900000 proposals. The method therefore suits nearly flat distributions, and it needs only the largest weight as setup.
6. **Corner cases:** I would name an empty list, one category, zeros at the start, middle and end, negative numbers, NaN, a sum slightly off 1, `u = 0`, and the largest `u` below 1. The tests cover all of them.

**Pitfalls:**

- `bisect_left` is wrong here. For `[0.25, 0.5, 0.25]` and $u = 0.25$ it returns face 1, and the source expects face 2. With a zero at the front and $u = 0$, it returns a category that has probability 0.
- Prefix sums that are not divided by the last one can end below 1. Adding 0.1 ten times, one step at a time, gives 0.9999999999999999. The largest draw below 1 then falls past the end of the list.
- Decimal boundaries move a little in floats. In the first source example the second boundary is stored as 0.30000000000000004, so `pick(0.3)` returns index 1. The effect on the probabilities is about $10^{-16}$. Tests should use probabilities such as 0.25, which floats store exactly.
- When you need one probability again, read it from the input list. Subtracting two nearly equal prefix sums to recover a small $p_i$ loses most of its digits.
- NaN passes a check such as `p < 0`, because every ordering comparison with NaN is false. The code checks `isfinite` first.
- The source warns that candidates lose points when they start with rejection sampling. State the prefix-sum method first, and then discuss alternatives.
- A second problem can share the hour. The source suggests writing the sampler in under eight minutes and the interval merge in under ten.
- A statistical test needs a fixed seed and a tolerance based on the standard deviation $\sqrt{n p (1 - p)}$. The tests here allow five of them.

**How to say it in the interview:**

1. "First I want to confirm whether you want an index from 0 or a face from 1, and whether the input should already sum to 1."
2. "I picture the probabilities as pieces of a segment from 0 to 1. A uniform point lands in each piece with the right probability."
3. "I store the right end of every piece once, in linear time. For each draw I binary search for the first end that is strictly greater than the point, which takes log N time."
4. "The strict comparison means a zero-probability face is never chosen, and dividing by the last sum makes the final end exactly 1, so the search stays in range."
5. "I will add a `pick(u)` method, so I can trace 0, an exact boundary and a value just below 1 by hand."
6. "If draws dominate, the alias method gives constant time per draw. If weights change, a tree of sums gives log N for both changes and draws."
