# o019: solution

**Clarifying questions:**

- Is the entropy in nats or bits? I assume nats.
- Does each arrival add one class to the same distribution, or is it a new full vector? I assume one more class.
- Can logits be negative infinity, as in masking? I treat them as probability zero.
- What should happen on an empty input, NaN or positive infinity? I raise `ValueError`.
- Do we need the entropy after every arrival or only at the end? The class supports both.

**Brute force:** Compute `exp` of every logit, normalize, and sum $-p \ln p$. This takes $O(n)$ time and $O(n)$ memory. It fails in four ways, and I ran each case:

- `[1000, 1000]` raises an overflow error in `exp`.
- `[-1000, -1000]` underflows to a zero total, so the division fails.
- `[0, -1000]` gives $p = 0$, so `log(0)` fails.
- `[0, -40]` returns 1.699e-16, but the true value is 1.742e-16. The large probability rounds to 1, so its share of the entropy is lost.

For a stream, the brute force stores every logit and recomputes. That costs $O(n)$ per query and $O(n)$ memory.

**Optimal approach:** Measure every logit from the largest one. Let $m = \max_i z_i$ and define

$$w_i = e^{z_i - m}, \qquad S = \sum_i w_i, \qquad D = \sum_i w_i (m - z_i).$$

Then $p_i = w_i / S$ and $-\ln p_i = (m - z_i) + \ln S$. Averaging the second expression over $p$ gives

$$H = \ln S + \frac{D}{S}.$$

The key insight is that this form is safe in every part. Each exponent is at most 0, so `exp` cannot overflow. The largest logit has weight 1, so $S \ge 1$ and the division is safe. Both terms are non-negative, so no cancellation happens when they are added.

One more step protects tiny entropies. I store $R = S - 1$, which is the sum of all weights except one copy of the maximum. Then $\ln S$ becomes `log1p(R)`, which stays accurate when $R$ is far below $10^{-16}$.

For the stream, the state is the triple $(m, R, D)$. Suppose a new logit $z$ arrives.

- When $z \le m$, let $d = m - z$ and $w = e^{-d}$. Add $w$ to $R$ and $wd$ to $D$.
- When $z > m$, let $\delta = z - m$ and $f = e^{-\delta}$. Every old weight shrinks by $f$, and every old gap grows by $\delta$. So the new values are $R' = f(1 + R)$ and $D' = f\,(D + \delta(1 + R))$. The new maximum is $z$.

These two cases are one operation. Both combine two summaries and rescale the one with the smaller maximum. A single logit is the summary $(z, 0, 0)$. The code therefore has one helper, and `update` and `merge` both call it.

**Why it is optimal:** Take $n \ge 2$ finite logits and suppose an algorithm skips one of them. Hold the others fixed. The entropy is positive for any finite value of the skipped logit, but it tends to 0 as that logit grows without bound. So two inputs that look the same to the algorithm have different answers, and it cannot be right on both. Every logit must be read, which gives an $\Omega(n)$ time bound. The streaming version matches it with one pass and constant memory.

**Complexity:**

| Operation | Time | Extra memory |
|---|---|---|
| `softmax_entropy` | $O(n)$ | $O(n)$ in this code, because it keeps the terms for an exact `fsum` |
| `update`, `entropy`, `merge` | $O(1)$ | $O(1)$, three floats and a counter |
| `running_entropies` | $O(n)$ | $O(n)$ for the output |

Part 1 can also run in $O(1)$ extra memory by feeding the stream class. I keep the two versions separate, so that each one checks the other.

**Variants:**

1. **Running values:** Call `update` and then `entropy` for each arrival. No extra idea is needed.
2. **Merging:** Combine the two triples with the same helper. In exact arithmetic the result does not depend on how the logits were split. In floating point the last digits can differ.

**Follow-ups:**

1. **Streaming:** The triple $(m, R, D)$ above is enough. The only hard case is a new maximum, and the rescaling formula handles it without looking back.
2. **Rounding on a long stream:** All stored sums hold non-negative terms, so errors add up slowly and are never amplified by cancellation. A simple worst-case bound on the relative error grows in proportion to $n$ times the machine precision. In the test, 100,000 rising logits agree with the full-list answer to a relative 1e-10. For tighter error, I would merge chunks in a balanced tree or use compensated summation.
3. **Sliding window or removal:** Subtracting an old weight is unsafe. It can cancel badly, and it cannot recover weights that underflowed when the old maximum was much larger. I would build a queue from two stacks and store a merged summary with each element. Each logit then moves between the stacks once, so the amortized cost is $O(1)$ per step and the memory is $O(\text{window})$.
4. **Temperature:** Divide each logit by $T$ before the update, for a fixed $T > 0$. The triple for one temperature does not give the answer for another, because a new temperature raises every weight to a new power, and the stored sums do not determine the sums of those powers. If a few temperatures are known early, keep one triple for each.
5. **Batches in low precision:** Subtract the row maximum, exponentiate, and compute $\ln S + D/S$ along the last axis. Mask the product where the weight is 0, so that `0 * inf` does not create NaN. In float16, small weights underflow much sooner, so I would do the exponentials and sums in float32.
6. **Gradient:** $\partial H / \partial z_k = -p_k (\ln p_k + H)$. The gradient is zero for a uniform distribution, which is the maximum of the entropy. Compute $\ln p_k$ as $(z_k - m) - \ln S$, and not as the log of a rounded probability.

**Pitfalls:**

- **Subtracting two large numbers:** The formula $\operatorname{logsumexp}(z) - \sum_i p_i z_i$ is correct on paper. For `[1e16, 1e16]`, with $p_i$ computed as $e^{z_i - \operatorname{logsumexp}(z)}$, it returned -1e16 in my run, and the answer is $\ln 2$. The shift by $m$ has to be used in both terms.
- **Zero times infinity:** The gap between 1.7e308 and -1.7e308 overflows to infinity. Its weight is 0, and `0 * inf` is NaN. The code skips zero weights.
- **Forgetting the old gaps:** When a new maximum arrives, the old gaps grow by $\delta$. Scaling $D$ by $f$ alone gives a wrong answer that still looks plausible.
- **Dropping every tied maximum:** Only one copy of the maximum is left out of $R$. The other copies each add weight 1.
- **Adding a small constant inside the log:** Writing `log(p + 1e-9)` hides the crash but biases the answer.
- **Changing state before validation:** Validate first, so that a rejected logit does not alter the count.

**How to say it in the interview:**

1. "I will assume nats, and I will treat negative infinity as a masked class. Each arrival adds one class to the same distribution."
2. "The direct formula overflows for large logits and takes the log of zero for distant ones, so I will measure everything from the maximum."
3. "With shifted weights, the entropy is $\ln S$ plus the weighted average gap. Both parts are non-negative, so nothing cancels."
4. "For the stream I keep the maximum, the sum of weights and the sum of weighted gaps. When a new maximum arrives, I shrink the weights by one factor and shift the gaps."
5. "That is constant work per logit and constant memory. The same step merges two workers' summaries."
6. "I will test equal logits at 1000, a masked logit, a huge gap and random inputs against high-precision decimal arithmetic. I will also try a rising stream, because every arrival there is a new maximum."
