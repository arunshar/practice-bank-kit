# o019: solution

**Clarifying questions:**

- Do you want $H = -\sum p \ln p$, or the bare sum $\sum p \ln p$? The prompt sometimes leaves out the minus sign.
- Is the entropy in nats or bits? I assume nats.
- Are all logits finite, and is the array non-empty? The source says yes.
- May I read the array more than once in the block versions? If I may, the code is simpler.
- What is the block size, and can `N` be odd? I handle a short last block.

**Brute force:** This is Part 1. Compute `exp` of every logit, normalize, and sum $-p \ln p$. It takes $O(N)$ time and $O(N)$ memory. It fails in three ways, and I ran each case:

- `[1000, 1001, 999]` overflows to infinity in `exp`, and infinity divided by infinity is NaN.
- `[-1000, -1000]` underflows to a zero total, so the division gives NaN.
- `[0, -1000, -1001]` gives $p = 0$, and `0 * log(0)` is NaN.

**Optimal approach:** Measure every logit from the largest one.

*Part 2, the safe version.* Let $m = \max_i x_i$ and $S = \sum_i e^{x_i - m}$. Then

$$\ln p_i = (x_i - m) - \ln S.$$

Each exponent is at most 0, so `exp` cannot overflow. The largest logit has weight 1, so $S \ge 1$ and its log is safe. The log of the probability comes from a subtraction, and the code never takes the log of a probability. That order matters. For `[0, -1000]`, the probability rounds to 0 and its log would be minus infinity, but the formula gives $-1000$. Then $p_i \ln p_i$ is $0 \cdot (-1000) = 0$. One more case needs care: two finite doubles can be so far apart that their distance overflows. The code skips every entry with $p_i = 0$, so `0 * -inf` does not appear.

*Part 3, blocks with little memory.* One read adds up $Z = \sum_i e^{x_i}$, one block at a time. A second read adds $p_i \ln p_i$, again one block at a time. Nothing of size $N$ is stored. This version still overflows, like Part 1.

The skeleton computes `block_nums = N // block_size`, which drops the last logit when $N$ is odd and the block size is 2. I loop over `range(0, N, block_size)`. Slicing makes the last block shorter when it has to be.

*Part 4, blocks and safe in one read.* Write the entropy through the log of the sum of exponentials:

$$H = \ln Z - \sum_i p_i x_i.$$

This form is correct on paper, but it subtracts two numbers of size $|m|$. So keep three centered numbers:

$$m = \max_i x_i, \qquad s = \sum_i e^{x_i - m}, \qquad u = \sum_i e^{x_i - m} (x_i - m).$$

Then $\ln Z = m + \ln s$ and $\sum_i p_i x_i = m + u/s$. The two $m$ cancel in the algebra, before any rounding:

$$H = \ln s - \frac{u}{s}.$$

Here $s \ge 1$ and $u \le 0$, so both terms are at least 0 and nothing cancels when they are added.

The hard step is a block with a different maximum. The source calls this step the most important one on the board. Let the old state be $(m, s, u)$ and let the block have $(m_b, s_b, u_b)$. Set $m' = \max(m, m_b)$. When the reference moves from $m$ to $m'$, every old weight shrinks by $f = e^{m - m'}$, and every old distance $x_i - m$ changes by $m - m'$. So the old state becomes

$$s \to s f, \qquad u \to (u + s\,(m - m'))\, f.$$

Apply the same rule to the block with $f_b = e^{m_b - m'}$, and add the two results:

$$s' = s f + s_b f_b, \qquad u' = (u + s (m - m')) f + (u_b + s_b (m_b - m')) f_b.$$

One of the two factors is 1, because $m'$ is one of the two maxima.

*Trace for `[1, 2, 3]` with block size 2:*

| Step | $m$ | $s$ | $u$ |
|---|---|---|---|
| block `[1, 2]` | 2 | 1.367879 | -0.367879 |
| old state measured from 3 | 3 | 0.503215 | -0.638550 |
| block `[3]` | 3 | 1 | 0 |
| sum | 3 | 1.503215 | -0.638550 |

The result is $\ln 1.503215 + 0.638550 / 1.503215 = 0.832396$.

**Why it is optimal:** Take $N \ge 2$ finite logits and suppose an algorithm skips one of them. Hold the others fixed. The exact entropy is positive for any finite value of the skipped logit, but it tends to 0 as that logit grows without bound. So two inputs that look the same to the algorithm have different answers, and it cannot be right on both. Every logit must be read, which gives an $\Omega(N)$ time bound. Part 4 meets it with one read and constant memory for a fixed block size.

**Complexity:** $N$ is the number of logits and $B$ is the block size.

| Function | Time | Extra memory | Reads | Safe |
|---|---|---|---|---|
| `softmax_entropy` | $O(N)$ | $O(N)$ | 1 | no |
| `softmax_entropy_safe`, `log_softmax_safe` | $O(N)$ | $O(N)$ | 1 | yes |
| `compute_entropy_blockwise` | $O(N)$ | $O(\min(B, N))$ | 2 | no |
| `compute_entropy_blockwise_safe` | $O(N)$ | $O(\min(B, N))$ | 1 | yes |
| `compute_entropy_blockwise_three_reads` | $O(N)$ | $O(\min(B, N))$ | 3 | yes |
| `update`, `entropy`, `merge` | $O(1)$ | $O(1)$, three floats and a counter | | yes |
| `running_entropies` | $O(N)$ | $O(N)$ for the output | 1 | yes |
| `precise_softmax_entropy` | $O(N)$ | $O(N)$, because it keeps the terms for an exact `fsum` | 1 | yes |

"Reads" counts how often the code goes through the whole array. The memory column assumes that the input is already a NumPy array. A Python list is first copied into one. A block size of 2 makes about $N/2$ separate rounds of NumPy calls, and each call has a fixed cost. In my run with 100,000 logits, block size 2 took about 0.7 seconds and block size 1024 took about 2 milliseconds.

**Variants:**

1. **Several reads:** The first read finds $m$, the second adds up $s$, and the third adds $p_i \ln p_i$ with $\ln p_i = (x_i - m) - \ln s$. There is no rescaling step, so this is easier to explain. It is often called the two-pass version, but it reads the data three times. It does not work on a stream that can be read only once.
2. **One logit at a time:** This is Part 4 with a block size of 1, kept in an object. `running_entropies` calls `update` and then `entropy` for each arrival.
3. **Merging:** Two summaries combine with the same rescaling step as a state and a block. In exact arithmetic the result does not depend on how the logits were split. In floating point the last digits can differ.
4. **Tiny entropies:** For `[0, -40]`, the sum $s$ rounds to exactly 1, so its log is lost. Parts 2 and 4 return 1.699e-16, and the true value is 1.742e-16. The fix is to store $R = s - 1$, the sum of all weights except one copy of the maximum. Then $\ln s$ becomes `log1p(R)`. The class uses this form too. It stores the gap sum $D = -u$, so that $H = \ln(1 + R) + D/(1 + R)$.

**Follow-ups:**

1. **The closed form and its update:** I write $H = \operatorname{LSE}(x) - \langle p, x \rangle$, where LSE is the log of the sum of exponentials. Then I center both parts at $m$, and I derive the update above. There is one detail to get right. If the second sum is the plain $\sum e^{x_i - m} x_i$, a new maximum only multiplies it by $f$. If the sum is centered, as here, it also needs the shift term $s(m - m')$. The centered form is the accurate one.
2. **The failure that remains:** Subtracting the maximum stops the overflow, but a distant logit still gets a weight that rounds to 0. Then `log(0)` is minus infinity, and the product with 0 is NaN. The centered subtraction keeps the log finite.
3. **Rounding on a long stream:** In the class, all stored sums hold non-negative terms, so errors add up slowly and are never amplified by cancellation. A simple worst-case bound on the relative error grows in proportion to $N$ times the machine precision. In the test, 100,000 rising logits agree with the full-list answer to a relative 1e-10. For tighter error, I would merge chunks in a balanced tree or use compensated summation.
4. **Sliding window or removal:** Subtracting an old weight is unsafe. It can cancel badly, and it cannot recover weights that underflowed when the old maximum was much larger. I would build a queue from two stacks and store a merged summary with each element. Each logit then moves between the stacks once, so the amortized cost is $O(1)$ per step and the memory is $O(\text{window})$.
5. **Temperature:** Divide each logit by $T$ before the update, for a fixed $T > 0$. The summary for one temperature does not give the answer for another, because a new temperature raises every weight to a new power, and the stored sums do not determine the sums of those powers. If a few temperatures are known early, keep one summary for each.
6. **Batches in low precision:** Subtract the row maximum, exponentiate, and compute $\ln s - u/s$ along the last axis. Mask the product where the weight is 0, so that `0 * inf` does not create NaN. In float16, small weights underflow much sooner, so I would do the exponentials and sums in float32.
7. **Gradient:** $\partial H / \partial x_k = -p_k (\ln p_k + H)$. The gradient is zero for a uniform distribution, which is the maximum of the entropy. Use `log_softmax_safe` for $\ln p_k$.

**Pitfalls:**

- **The lost tail:** `N // block_size` blocks miss the last logit when $N$ is odd. Use a range with a step, or round the number of blocks up.
- **Hidden copies:** `np.asarray(logits, dtype=np.float64)` copies the whole array when it holds another number type, and then the extra memory is $O(N)$. The code converts one block at a time.
- **Subtracting two large numbers:** I computed $\operatorname{LSE}(x) - \sum_i p_i x_i$ without centering. For `[1e16, 1e16]`, with $p_i$ computed as $e^{x_i - \operatorname{LSE}(x)}$, it returned -1e16 in my run, and the answer is $\ln 2$.
- **Forgetting the old distances:** When a new maximum arrives, scaling a centered $u$ by $f$ alone gives a wrong answer that still looks plausible. In the trace above it gives 0.497637 and not 0.832396.
- **Zero times infinity:** The distance between 1.7e308 and -1.7e308 overflows to infinity. Its weight is 0, and `0 * inf` is NaN. The code skips zero weights.
- **Starting the state at $m = -\infty$:** The distance from minus infinity to the first maximum is infinite, and multiplying it by $s = 0$ gives NaN. Start from the first block, or handle the empty state separately.
- **Dropping every tied maximum:** In the precise version, only one copy of the maximum is left out of $R$. The other copies each add weight 1.
- **Adding a small constant inside the log:** Writing `log(p + 1e-9)` hides the crash but biases the answer.

**How to say it in the interview:**

1. "I will return the positive entropy in nats. Please confirm the sign, because the prompt shows $p \ln p$ without a minus."
2. "First I write the direct version as a reference. It overflows for large logits and takes the log of zero for distant ones."
3. "For the safe version I subtract the maximum, and I compute the log-probability as a difference. I never take the log of a probability."
4. "For blocks I need two sums. I step through the array with a range, so an odd length is fine."
5. "For the safe block version I keep the maximum, the sum of weights and the centered weighted sum. When the maximum changes, I rescale both sums and shift the second one." Write the two update lines on the board.
6. "If you allow several reads, I can avoid the rescaling: one read for the maximum, one for the sum and one for the entropy."
7. "I will test `[1, 2, 3]`, the same values shifted by 1000, a distant logit, a single logit, an odd length and three equal logits at 1e16."
