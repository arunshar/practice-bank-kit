# e017: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks.

**One idea joins both themes:** Find a small state that each block can compute alone, and find an associative rule that merges two states. A dot product needs one number. Attention needs a maximum, a sum and a partial output for each query.

**Notation:** $P$ is the number of workers, $n$ is the vector length, $L$ is the sequence length, $d$ is the model width, $h$ is the number of heads and $b = L/P$ is the segment length on one device.

## Plan for the 45 minutes

This split is a suggestion, because the report gives no timing inside the round.

1. **Minutes 0 to 5:** Ask whether they want code or a discussion, whether the result must be exact, and whether there is a mask.
2. **Minutes 5 to 15:** Do the dot product and the norm. State the merge rule for each one.
3. **Minutes 15 to 20:** Write the safe softmax.
4. **Minutes 20 to 35:** Write blockwise attention and test it against full attention.
5. **Minutes 35 to 45:** Move to several devices. Cover memory, traffic and the causal mask.

## 1. The map-reduce pattern for vectors

**One breath:** Each mapper reduces its shard to a small summary, and the reducer merges the summaries. This works when the merge is associative, so workers can combine results in any grouping. If the merge is also commutative, arrival order does not matter either.

**Math:** I need a map $f$, a merge $\oplus$ and a final step $g$ with

$$
F(x) = g\big(f(x^{(1)}) \oplus f(x^{(2)}) \oplus \dots \oplus f(x^{(P)})\big), \qquad (a \oplus b) \oplus c = a \oplus (b \oplus c).
$$

| Operation | State per shard | Merge | Final step | Sent per worker |
|---|---|---|---|---|
| Dot product | $\sum a_i b_i$ | add | none | 8 bytes |
| L2 norm | $\sum x_i^2$ | add | square root | 8 bytes |
| Cosine | $\sum a_i b_i,\ \sum a_i^2,\ \sum b_i^2$ | add each | divide by both norms | 24 bytes |
| Mean | sum, count | add each | divide | 16 bytes |
| Variance | count, mean, sum of squared deviations | formula in Section 3 | divide by count | 24 bytes |
| Largest $k$ | the local largest $k$, with indices | merge, keep $k$ | none | $16k$ bytes |
| `alpha * x + y` | the output shard itself | none | none | 0 bytes |

The byte counts assume 8-byte numbers and aligned shards. The safe norm in Section 3 sends two numbers, or 16 bytes. Section 2 covers matrix-vector traffic.

**Intuition:** The network should carry summaries and never raw data. A dot product of a billion entries sends one number per worker.

**Next follow-up:** Which operations do not fit this pattern?

**Answer:** An exact median has no small mergeable state in general. I would use several counting passes, or accept an approximate quantile sketch. The scaled sum needs no reduce step, but `x` and `y` must be sharded the same way.

## 2. Dot product: dense, sparse and matrix-vector

**One breath:** If both vectors share the same sharding, each worker computes a local dot product and one reduce adds them. If the sharding differs, I first join the entries by index.

**Math:**

$$
a \cdot b = \sum_{p=1}^{P} \sum_{i \in S_p} a_i b_i .
$$

The work is $O(n/P)$ per worker. A tree reduce of one number adds $O(\log P)$ steps.

**Sparse version:** The mapper emits `(index, (source, value))`. The shuffle groups by index, and a reducer multiplies the pairs that match. A second job adds the products. When one vector fits in memory, I broadcast it and skip the shuffle.

**Matrix-vector version:** With the matrix split by rows, each worker needs the whole vector and produces its part of the output. With the matrix split by columns, each worker needs only its part of the vector, and the reduce adds full-length partial outputs. For an $m \times n$ matrix of 8-byte numbers, the row split sends $8n$ bytes to each worker. The column split sends $8m$ bytes from each worker, if the vector is already sharded to match.

**Intuition:** The expensive step is bringing matching indices together. Good partitioning removes that step.

**Next follow-up:** What does a combiner do?

**Answer:** A combiner runs the reduce logic on the mapper's own output before the shuffle. It reduces traffic, and it is safe only when the merge is associative and commutative. For a mean, the combiner must emit the sum and the count, because an average of averages is wrong when shard sizes differ.

## 3. Numerically safe norms and variance

**One breath:** Squaring can overflow even when the norm itself is a normal number. I therefore keep the largest magnitude and a sum of scaled squares. For variance, I merge counts, means and squared deviations.

**Math for the norm:** Each shard keeps $t = \max |x_i|$ and $r = \sum (x_i/t)^2$, so its norm is $t\sqrt{r}$. To merge, let $T = \max(t_1, t_2)$ and compute

$$
r = r_1 (t_1/T)^2 + r_2 (t_2/T)^2 .
$$

A shard of zeros has $t = 0$ and $r = 0$, and the code must skip its division.

**Math for the variance:** Each shard keeps $n$, $\mu$ and $M = \sum (x_i - \mu)^2$. With $\delta = \mu_2 - \mu_1$,

$$
\mu = \mu_1 + \delta\,\frac{n_2}{n_1 + n_2}, \qquad M = M_1 + M_2 + \delta^2\,\frac{n_1 n_2}{n_1 + n_2}.
$$

**Worked check:** Shards `[1, 2]` and `[3, 6]` give means 1.5 and 4.5 and deviations 0.5 and 4.5. The merge gives $M = 0.5 + 4.5 + 9 \cdot 4/4 = 14$, so the variance is $14/4 = 3.5$.

**Intuition:** I factor out the largest value and keep a sum of numbers no larger than 1. The safe softmax in Section 5 uses the same trick with exponentials.

**Next follow-up:** Why not compute $E[x^2] - E[x]^2$?

**Answer:** Those two terms can be large and nearly equal. Their difference then loses most of its correct digits, and it can even come out negative.

## 4. Rounding when the order changes

**One breath:** Real addition is associative, but floating-point addition is only approximately so. The result can change in the last digits when the number of workers or the reduce order changes.

**Math:** Let $u$ be the unit roundoff. For a dot product, to first order,

$$
|\hat{s} - s| \lesssim n u \sum_i |a_i b_i| .
$$

Pairwise addition replaces the growth in $n$ for the additions with growth in $\log_2 n$. The relative error is large when $\sum |a_i b_i|$ is far larger than $|\sum a_i b_i|$, which means heavy cancellation.

**Intuition:** A tree reduce is both parallel and more accurate than one long running sum, because each number takes part in fewer additions.

**Next follow-up:** How do you test a distributed version?

**Answer:** I compare against a 64-bit reference with a tolerance, and I vary the shard count. If I need identical bits, I fix both the sharding and the reduce order.

## 5. Numerically robust softmax

**One breath:** I subtract the largest score before the exponential. The result is unchanged, the largest exponent becomes 0, and overflow cannot happen for finite scores.

**Math:** For any constant $c$,

$$
\frac{e^{x_i - c}}{\sum_j e^{x_j - c}} = \frac{e^{-c} e^{x_i}}{e^{-c} \sum_j e^{x_j}} = \mathrm{softmax}(x)_i, \qquad c = \max_j x_j .
$$

The denominator is then between 1 and $n$, so it is never 0 and never infinite. The exponential overflows near $x = 709.8$ in float64, $88.7$ in float32 and $11.1$ in float16.

For a loss I return the logarithm directly:

$$
\log \mathrm{softmax}(x)_i = x_i - c - \log \sum_j e^{x_j - c} .
$$

**Masks:** I set blocked scores to $-\infty$ before the maximum is taken, so blocked weights are exactly 0. A row with every key blocked has no valid softmax. The code must handle that row on purpose, because $-\infty - (-\infty)$ gives NaN.

**Intuition:** Softmax depends only on differences between scores. I measure every score from the largest one.

**Next follow-up:** Tiny weights can underflow to 0. Is that a problem?

**Answer:** It is harmless for the weighted average, because those terms are far below rounding error. It is a problem if I take a logarithm afterward, since that gives $-\infty$. I use log-softmax in that case.

## 6. Distributed softmax

**One breath:** The normalizer is global, so workers need two small reductions. The first finds the global maximum, and the second adds the shifted exponentials.

**Math:**

$$
m = \max_p m_p, \qquad s = \sum_p \sum_{j \in S_p} e^{x_j - m}, \qquad y_j = e^{x_j - m} / s .
$$

One pass also works. Each worker sends $(m_p, s_p)$ with $s_p = \sum_{j \in S_p} e^{x_j - m_p}$, and the merge is

$$
m = \max(m_1, m_2), \qquad s = s_1 e^{m_1 - m} + s_2 e^{m_2 - m} .
$$

**Intuition:** Each worker reports its sum in its own unit $e^{m_p}$. The merge converts both sums to the larger unit before it adds them.

**Next follow-up:** Would you use one pass or two in practice?

**Answer:** Standard collective libraries offer maximum and sum as built-in reductions, so two all-reduce calls are simple. The one-pass merge needs a custom reduction, or a gather of $P$ pairs, but it saves one round trip.

## 7. Blockwise attention that stays exact

**One breath:** I split queries and keys into blocks. For each query I keep a running maximum, a running sum of exponentials and a running weighted sum of values. I divide only once, after the last key block.

**Math:** For query $i$ and key block $B$, let $x_{ij} = q_i \cdot k_j / \sqrt{d}$. The state is

$$
m_B = \max_{j \in B} x_{ij}, \qquad s_B = \sum_{j \in B} e^{x_{ij} - m_B}, \qquad o_B = \sum_{j \in B} e^{x_{ij} - m_B} v_j .
$$

The merge uses $m = \max(m_1, m_2)$ and applies the same factors to both sums:

$$
s = s_1 e^{m_1 - m} + s_2 e^{m_2 - m}, \qquad o = o_1 e^{m_1 - m} + o_2 e^{m_2 - m}, \qquad \text{output} = o / s .
$$

**Code:** This is the version that I would write on the screen.

```python
import numpy as np

def softmax(x, axis=-1):
    z = np.exp(x - x.max(axis=axis, keepdims=True))
    return z / z.sum(axis=axis, keepdims=True)

def empty_state(rows, dv):
    return np.full((rows, 1), -np.inf), np.zeros((rows, 1)), np.zeros((rows, dv))

def block_state(q, k, v, blocked=None):
    x = q @ k.T / np.sqrt(q.shape[1])          # (rows, keys)
    if blocked is not None:
        x = np.where(blocked, -np.inf, x)
    m = x.max(axis=1, keepdims=True)
    e = np.exp(x - np.where(np.isneginf(m), 0.0, m))
    return m, e.sum(axis=1, keepdims=True), e @ v

def merge(a, b):
    m = np.maximum(a[0], b[0])
    unit = np.where(np.isneginf(m), 0.0, m)    # avoids -inf minus -inf
    fa, fb = np.exp(a[0] - unit), np.exp(b[0] - unit)
    return m, a[1] * fa + b[1] * fb, a[2] * fa + b[2] * fb

def finish(state):
    _, s, o = state
    return o / np.where(s == 0.0, 1.0, s)      # no allowed key gives zeros

def blockwise_attention(q, k, v, query_rows, key_rows, causal=False):
    out = np.empty((len(q), v.shape[1]))
    for i in range(0, len(q), query_rows):
        qi = q[i:i + query_rows]
        state = empty_state(len(qi), v.shape[1])
        for j in range(0, len(k), key_rows):
            if causal and j >= i + len(qi):
                break                          # every later key is in the future
            kj, blocked = k[j:j + key_rows], None
            if causal:
                rows = np.arange(i, i + len(qi))[:, None]
                blocked = np.arange(j, j + len(kj)) > rows
            state = merge(state, block_state(qi, kj, v[j:j + key_rows], blocked))
        out[i:i + query_rows] = finish(state)
    return out
```

**Cost:** Time stays $O(L_q L_k (d + d_v))$. Scores take $O(\text{query\_rows} \cdot \text{key\_rows})$ memory, where the full matrix takes $O(L_q L_k)$. For $L = 131{,}072$ in float16, the full score matrix is $2^{35}$ bytes, or 32 GiB for each head.

**Worked check:** The first example in `question.md` has scores 0 and $\ln 3$, with one key per block.

- Block 1 gives $m = 0$, $s = 1$ and $o = 0$.
- Block 2 gives $m = \ln 3$, $s = 1$ and $o = 4$.
- The merge gives $s = 1/3 + 1 = 4/3$ and $o = 4$, so the output is $3$.

**Intuition:** Each block reports a weighted sum and the total weight behind it. The final division happens once, after all the weights are known.

**Next follow-up:** Why can I not run softmax in each key block and average the outputs?

**Answer:** Each local softmax sums to 1, so a block of irrelevant keys gets the same say as a relevant block. In the worked check, the two local outputs are 0 and 4, and their average is 2. The correct output is 3. Splitting the queries is always safe, because each query row has its own softmax.

## 8. Segmenting Q, K and V across devices

**One breath:** Each device holds one segment of Q, K and V. It must still see every key and value, so the K and V segments travel around a ring while Q stays in place. This is the idea behind Ring Attention.

**Ring step:** Each device computes the state for its Q segment and the K and V segment that it holds now. It merges that state, passes K and V to its neighbor and repeats. After $P$ compute steps and $P - 1$ transfers, it divides once.

**Math:** The table counts, for one layer on one device, the numbers held or sent. It assumes that each token has $d$ numbers in each of Q, K and V, summed over all heads.

| Method | K and V held at once | Numbers sent per device | Limit |
|---|---|---|---|
| Gather all K and V | $2Ld$ | $2Ld\,(P-1)/P$ | memory grows with $L$ |
| Ring | about $2Ld/P$ per buffer | $2Ld\,(P-1)/P$ | many steps |
| All-to-all by heads | $2Ld/P$ | about $4(Ld/P)(P-1)/P$ | needs $P \le h$ |

The all-to-all method is the one in DeepSpeed-Ulysses. It reshuffles the data so that each device holds all tokens for some of the heads. After normal attention it reshuffles the output back. The four transfers are Q, K, V and the output.

**Intuition:** Gathering and the ring send the same amount in total. The ring wins on memory, because it never holds more than a few segments.

**Next follow-up:** Which one would you choose?

**Answer:** I choose all-to-all when there are enough heads and the network handles all-to-all traffic well, because it sends the least. I choose the ring when there are more devices than heads, or when only links between neighbors are fast. Both methods hold about $1/P$ of the keys and values, so memory does not decide between them. Gathering is simplest, and it is fine when K and V are small, for example with grouped-query attention.

**Second follow-up:** What breaks if each segment starts counting positions from 0?

**Answer:** Position encodings such as RoPE must use global positions. Each segment needs its own offset, and the causal mask needs global indices too.

## 9. Hiding communication behind computation

**One breath:** A device can compute on the current segment while it receives the next one. The transfer costs no extra time when computing on a segment takes at least as long as sending it.

**Math:** One segment pair costs about $4b^2 d$ floating-point operations, half for the scores and half for the weighted sums. The transfer moves $2bd$ numbers of $w$ bytes. With compute rate $F$ and bandwidth $B$,

$$
\frac{4 b^2 d}{F} \ge \frac{2 b d w}{B} \quad\Longrightarrow\quad b \ge \frac{wF}{2B} .
$$

**Illustrative numbers:** Take $F = 3 \times 10^{14}$ operations per second, $B = 10^{11}$ bytes per second and $w = 2$. The segment must then hold at least 3,000 tokens. These are round numbers and not measurements.

**Intuition:** Compute grows with the square of the segment, and traffic grows only linearly. Longer segments therefore make communication relatively cheap.

**Next follow-up:** What happens when I add devices at a fixed context length?

**Answer:** The segment $b = L/P$ shrinks, so at some point communication dominates and adding devices stops helping.

## 10. Causal masks and load balance

**One breath:** With contiguous segments, early devices have few keys to look at and late devices have many. Early devices therefore wait. Striped Attention fixes this by giving each device evenly spaced tokens.

**Math:** Count one full segment pair as 1 unit of work. A diagonal pair costs $1/2$. The first ring step costs $1/2$, and in each later step at least one device has a full pair. The elapsed time is $P - 1/2$ units, while the average useful work per device is $P/2$ units. The utilization is

$$
\frac{P/2}{P - 1/2} = \frac{P}{2P - 1},
$$

which is $8/15$, or about 53%, for $P = 8$. It approaches 50% as $P$ grows.

**Striped layout:** Device $p$ holds tokens $p, p + P, p + 2P, \dots$. Every segment pair is then about half masked, so all devices do nearly equal work in every step. The kernel must skip the masked half to gain the time.

**Intuition:** The work is a triangle. Contiguous segments cut it into rows of unequal length, and striping gives each device a mix of long and short rows.

**Next follow-up:** Is the saving real if the kernel computes masked scores anyway?

**Answer:** No. If the kernel computes the full block and masks it afterward, every step costs a full unit in both layouts.

## 11. Decoding with a sharded KV cache

**One breath:** During decoding there is one new query and a huge cache. I send the query to the shards and merge the small states, so the cache never moves.

**Math:** For one layer and one token, each device receives the query, about $d$ numbers. It returns $h$ maxima, $h$ sums and about $d$ numbers of partial output. That is $O(d + h)$ per device. Moving the cache would cost $O(Ld)$.

The cache itself holds

$$
2 \cdot \text{layers} \cdot h_{kv} \cdot d_{head} \cdot L \cdot w \ \text{bytes} .
$$

For example, 80 layers, 8 key and value heads of width 128, 131,072 tokens and 2 bytes per number give 40 GiB for one sequence.

**Intuition:** This is the dot product from Theme 1 again. The data stays in place, and only the summary travels.

**Next follow-up:** Why does training not do the same?

**Answer:** In training there are as many queries as keys. Sending all queries and returning all partial outputs costs about as much as moving K and V.

## 12. FlashAttention and the memory hierarchy

**One breath:** FlashAttention is exact blockwise attention inside one GPU. It computes each tile in the small fast memory and never writes the full score matrix to the large slow memory.

**Math:** With fast memory of size $M$, the paper gives $\Theta(Ld + L^2)$ slow-memory accesses for standard attention and $\Theta(L^2 d^2 / M)$ for FlashAttention. The arithmetic stays $O(L^2 d)$, and the extra memory falls from $O(L^2)$ to $O(L)$.

**Intuition:** The same block idea works at two levels. FlashAttention tiles between fast and slow memory on one GPU, and the ring tiles between GPUs. A real system uses both together.

**Next follow-up:** How does the backward pass work without the stored weights?

**Answer:** It recomputes them tile by tile from Q, K and V. If I save the final $m_i$ and $s_i$ for each query, any weight is $p_{ij} = e^{x_{ij} - m_i}/s_i$. In the ring version, gradients for K and V must also travel back to the devices that own those segments.

## 13. Exact or approximate attention

**One breath:** Blocks and parallelism fix memory and wall-clock time, but total work still grows with $L^2$. When that work is too large, I change the attention pattern and accept a different model.

**Math:** Doubling $L$ multiplies exact attention work by 4. A sliding window of width $W$ costs $O(LWd)$. Linear attention replaces the softmax weight with $\phi(q) \cdot \phi(k)$. The sum over keys can then be computed once, for $O(Ld^2)$ work when $\phi$ keeps the width $d$.

**Intuition:** Exact methods change where the work runs. Approximate methods change what is computed, so quality has to be measured again.

**Next follow-up:** What would you do for a search product with long retrieved documents?

**Answer:** I would first send less text, with better retrieval and reranking. I would then reuse the KV cache of shared prefixes. After that I would consider sharded exact attention. I would test an approximate method only against answer quality and citation accuracy.

## Rapid fire

1. **What must a reduce function satisfy?** It must be associative, and it should be commutative when arrival order can change.
2. **Is an average of shard averages correct?** It is correct only when all shards have the same size. Send the sum and the count.
3. **How much traffic does a dense dot product need?** Each worker sends one number.
4. **How do you find the global largest $k$?** Each shard keeps its largest $k$, and the merge keeps the largest $k$ of those.
5. **Why can a norm overflow when its value is fine?** The squares overflow first. Scale by the largest magnitude.
6. **What is a good way to handle a very frequent key in a shuffle?** Combine locally first, or split the key with a random suffix and merge twice.
7. **Why does softmax subtract the maximum and not the mean?** After subtracting the maximum, every exponent is at most 0. A mean gives no such bound.
8. **Over which axis does attention apply softmax?** It applies softmax over the keys, once per query.
9. **Can queries be split freely?** Yes. Each query row is independent.
10. **Can keys be split freely?** Yes, but the partial states must be merged before the division.
11. **What state does each query keep per head?** It keeps one maximum, one sum and one partial output vector.
12. **How do several heads change the state?** Each head has its own maximum and sum. The partial outputs of all heads together have about $d$ numbers per query.
13. **Does the block size change the answer?** It changes only rounding in the last digits.
14. **Why divide scores by $\sqrt{d}$?** With independent entries of mean 0 and variance 1, the dot product has variance $d$. The division returns the variance to 1. With several heads, use the head width.
15. **Why is $-10^9$ a poor mask value?** Float16 cannot represent it, and a finite value does not guarantee a weight of exactly 0. Use $-\infty$ and handle fully blocked rows.
16. **Does bfloat16 overflow as early as float16?** No. It has nearly the range of float32, but only about 2 to 3 decimal digits of precision.
17. **Does the ring reduce total traffic compared with gathering K and V?** No. It reduces peak memory.
18. **What limits the all-to-all method?** The number of devices cannot exceed the number of heads.
19. **What is the difference between tensor parallelism and context parallelism?** Tensor parallelism splits weights and heads. Context parallelism splits the tokens.
20. **Does FlashAttention approximate attention?** The standard version is exact. A block-sparse version is a separate approximation.
21. **How would you test blockwise attention?** Compare with full attention over many block sizes, include scores near 1000, use uneven last blocks and check the causal mask.
22. **What is the first optimization for one-token decoding on a sharded cache?** Move the query to the cache and merge the states.
