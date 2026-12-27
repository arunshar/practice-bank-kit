# a120 solution: Write the InfoNCE loss

**Clarifying questions:**

- Is key $i$ the positive of query $i$, and are the other keys in the batch the negatives?
- Are the embeddings already normalized, or should the function do that?
- Is the temperature fixed or learned?
- Do you want one direction or the symmetric version?
- May I call `cross_entropy`, or should I write the log-softmax as well?
- Can two rows in a batch describe the same item? Such a row would be a false negative.

**Brute force:** Type the definition as it is written. For each query, compute every score, take `exp` of each one, divide and take the log. This costs $O(N^2 d)$ time, which is already the usual cost. The weak point is the arithmetic. In Python `math.exp(900)` raises `OverflowError`, so Example 5 crashes. In PyTorch the same step gives inf divided by inf, which is NaN. When the positive share underflows to 0, the log is undefined.

**Optimal approach:** The key insight is that InfoNCE is ordinary softmax cross-entropy. The classes are the keys of the batch, and the correct class of row $i$ is column $i$.

1. Scale each row to length 1.
2. Build the $N \times N$ score matrix $S = QK^T/\tau$, where $\tau$ is the temperature.
3. For each row, compute the loss from score differences, so that no large exponential appears.
4. Take the mean.

Step 3 needs one line of algebra. Divide the top and bottom of the share by $e^{s_{ii}}$ and define the gap $g_j = s_{ij} - s_{ii}$:

$$L_i = \log\Big(1 + \sum_{j \ne i} e^{g_j}\Big)$$

Let $m$ be the largest gap. There are two cases:

- **The positive has the top score, so $m \le 0$:** Every exponential is at most 1. The code uses `log1p`, because `log(1 + 1e-22)` rounds to 0 and `log1p(1e-22)` does not. Example 6 tests this.
- **A negative has the top score, so $m > 0$:** Factor out $e^m$ to get $L_i = m + \log(e^{-m} + \sum_{j \ne i} e^{g_j - m})$. Every exponent is again at most 0, and the value inside the log is at least 1.

Here is Example 4 by hand. The unit queries are $(0.6, 0.8)$ and $(1, 0)$, and the unit keys are $(0.8, 0.6)$ and $(0, 1)$. The similarities are 0.96 and 0.8 in row 1, then 0.8 and 0 in row 2. Dividing by 0.5 gives the rows $(1.92, 1.6)$ and $(1.6, 0)$. The gaps are $-0.32$ and $1.6$. The losses are $\log(1+e^{-0.32}) \approx 0.5459$ and $\log(1+e^{1.6}) \approx 1.7839$, and their mean is about 1.1649.

This is the PyTorch version that you would write in the round. It was not run for this bank, because PyTorch was not installed.

```python
import torch

def info_nce(q, k, temperature=0.07):
    # q and k have shape [N, d]. Row i of k is the positive of row i of q.
    q = q / q.norm(dim=-1, keepdim=True).clamp_min(1e-12)
    k = k / k.norm(dim=-1, keepdim=True).clamp_min(1e-12)
    logits = q @ k.T / temperature                                   # [N, N]
    log_prob = logits - torch.logsumexp(logits, dim=1, keepdim=True)  # [N, N]
    return -log_prob.diagonal().mean()
```

If library calls are allowed, the last two lines become `F.cross_entropy(logits, torch.arange(len(q), device=q.device))`. The PyTorch version gives a row of zeros the score 0, while `solution.py` raises an error. It can also round a tiny loss to 0, which is harmless in training.

**Why it is optimal:** With normalization off and $N \ge 2$, the loss can depend on every one of the $2Nd$ input numbers, so a correct method must read them all. This gives a lower bound of $\Omega(Nd)$. The method here takes $O(N^2 d)$, so the bound does not prove that it is optimal. It is the direct method, because the definition contains $N^2$ scores. Fast matrix multiplication can lower the exponent in theory. In practice people compute the full matrix product on a GPU.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `info_nce_loss`, `symmetric_info_nce_loss` | $O(N^2 d)$ | $O(N^2 + Nd)$ |
| `info_nce_with_labels`, $M$ keys | $O(NMd)$ | $O(NM + (N+M)d)$ |
| `info_nce_with_negative_pool`, $K$ negatives | $O(NKd)$ | $O(NK + (N+K)d)$ |
| `nt_xent_loss` | $O(N^2 d)$ on $2N$ rows | $O(N^2 + Nd)$ |
| `info_nce_gradients` | $O(N^2 d)$ | $O(N^2 + Nd)$ |

The one-way loss can handle one row of scores at a time. This lowers the space to $O(N + Nd)$. The code keeps the full matrix because it mirrors the PyTorch version.

**Variants:**

1. **Explicit labels:** Only the target column changes. The code checks each label first, because `row[-1]` silently reads the last key in Python. In PyTorch, a label of $-100$ is ignored by default in `cross_entropy`, so check labels there too.
2. **Symmetric loss:** Score the matrix once. Apply the row loss to $S$ and to $S^T$, then average. CLIP trains on this form, because image-to-text and text-to-image retrieval both matter.
3. **Shared negatives:** Each query gets one row with its own positive first and the pool after it. The target is always column 0. MoCo uses this form with a queue of old keys.
4. **Two views in one pool:** Stack both views into $2N$ rows. The partner of row $i$ is row $(i+N) \bmod 2N$. Remove the diagonal, because a row has similarity 1 with itself and would act as a very hard negative. SimCLR uses this form. In PyTorch, fill the diagonal with negative infinity before the softmax.
5. **Gradients:** Let $p_{ij}$ be the softmax of row $i$, and let $\delta_{ij}$ be 1 when $i = j$ and 0 otherwise. Then $\partial L/\partial s_{ij} = (p_{ij} - \delta_{ij})/N$. The chain rule gives $\partial L/\partial q_i = \frac{1}{N\tau}\sum_j (p_{ij}-\delta_{ij})k_j$ and $\partial L/\partial k_j = \frac{1}{N\tau}\sum_i (p_{ij}-\delta_{ij})q_i$. The tests compare both with finite differences.

**Follow-ups:**

1. **Effect of the temperature:** The temperature scales the score differences. A small $\tau$ makes the softmax sharp, so the gradient concentrates on the hardest negatives. That can speed up learning, but it also amplifies false negatives and can make training unstable. A large $\tau$ treats all negatives almost the same. With cosine scores, the loss of one query cannot go below $\log(1+(N-1)e^{-2/\tau})$, because every gap is at least $-2/\tau$. A large $\tau$ therefore keeps the loss high even for good embeddings. CLIP learns $\log(1/\tau)$ and caps the scale at 100.
2. **Reason to normalize:** Without it, the model can lower the loss by making the vectors longer, and that acts like a smaller temperature. With unit vectors, only direction matters and the scores stay within $\pm 1/\tau$. The gradient by the raw vector $x$ is $(I - uu^T)g/\lVert x \rVert$, where $u = x/\lVert x \rVert$ and $g$ is the gradient by $u$. It has no part along $x$.
3. **Expected loss at the start:** If all scores in a row are about equal, the loss is about $\log N$. For $N = 256$ that is 5.545. A starting loss far above $\log N$ suggests wrong pairing or a temperature that is too small for random scores. A loss that stays at $\log N$ suggests collapsed embeddings. Overfitting one small batch is a good second check.
4. **Gradient at each score:** Before the $1/N$ factor it is $p_{ij} - \delta_{ij}$. The positive is pulled with force $1 - p_{ii}$. Each negative is pushed with force $p_{ij}$. A negative with a high score gets most of the push, so the loss focuses on hard negatives by itself.
5. **Large batches:** More negatives make the task harder and raise the $\log N$ ceiling of the bound in question 7. On several GPUs, gather the embeddings from all devices and offset the labels by rank times the local batch size. Plain `all_gather` does not carry gradients back to the other devices, so use a version that does or put the local block back in. A memory queue gives many negatives with a small batch. Gradient accumulation alone does not add negatives. A cached two-pass method does: it computes all embeddings without a graph, gets the gradient by each embedding, and then runs the encoder again in chunks.
6. **False negatives:** A false negative is a key that really matches the query but sits in the batch as a negative. Two purchases of the same product are an example. The loss then pushes a correct pair apart. Remove duplicate items when you build the batch, mask known matches in the score matrix, or use a loss with several positives, such as supervised contrastive loss. Popular items also appear often as in-batch negatives, and retrieval systems correct this by subtracting the log of the sampling probability from the score.
7. **Link to mutual information:** When the negatives are independent draws from the key distribution, $I(q;k) \ge \log N - \mathbb{E}[L]$, where $N$ counts the positive and the negatives. The bound can never exceed $\log N$, so a large true value needs a large $N$. A tighter bound does not have to give better features, so I treat this as background and judge the model on retrieval metrics.
8. **Mixed precision:** Half precision has about three decimal digits and a maximum near 65504. Cosine scores at $\tau = 0.07$ stay below 15, but $e^{14.3}$ is about 1.6 million, which is already too large for it. Use `logsumexp` or `cross_entropy`, and compute the scores and the loss in 32-bit precision.
9. **One-minute concept answers:**
   - **Transformer:** Each layer applies multi-head self-attention and then a feed-forward network. Both have residual connections and layer normalization. Attention mixes information between positions with weights $\mathrm{softmax}(QK^T/\sqrt{d_k})$ and costs $O(n^2 d)$ for $n$ tokens. InfoNCE has the same matrix product and row softmax, with the temperature in the place of $\sqrt{d_k}$.
   - **Adam:** It keeps running averages of the gradient, $m$, and of its square, $v$. It corrects their bias toward zero in early steps, then updates by $-\eta\,\hat m/(\sqrt{\hat v}+\epsilon)$. Each parameter gets its own step size. AdamW applies weight decay directly to the weights and does not mix it into the gradient.
   - **RoPE:** It rotates pairs of coordinates of each query and key by an angle proportional to the position. The dot product of two rotated vectors then depends on the two vectors and their relative position, and not on the absolute positions. It adds no learned parameters, and it is applied to queries and keys but not to values.

**Pitfalls:**

- Do not leave the positive out of the denominator. That is a different loss, and it can be negative.
- Take the softmax over the keys, which is `dim=1` when the queries are the rows. The wrong axis gives the key-to-query loss without any error.
- Do not pass probabilities to `cross_entropy`. It expects raw scores and applies the softmax itself.
- Divide by the temperature. Multiplying by it is a common slip and flattens the softmax.
- In the two-view version, remove the self pair. After the removal, every column to the right of the diagonal moves one place left, so the target index changes too.
- Do not write `log(softmax(x))` as two steps. A share that underflows to 0 gives negative infinity.
- Put the labels on the same device as the scores in PyTorch.

**How to say it in the interview:**

1. "I will assume that row $i$ of the keys is the positive of row $i$ of the queries, and that the other rows are negatives. I will normalize inside the function."
2. "The loss is cross-entropy over the keys of the batch, and the correct class of row $i$ is column $i$."
3. "I normalize both matrices, multiply them to get an $N$ by $N$ score matrix, and divide by the temperature." Say each shape aloud while you type it.
4. "I use the log-sum-exp form, because a score of 900 would overflow a plain exponential."
5. "I check it by hand. With two orthogonal pairs and temperature 1, the loss is $\log(1+e^{-1})$, about 0.313. With equal scores it is $\log N$."
6. "It takes $O(N^2 d)$ time and $O(N^2)$ memory for the scores. Next I would add the symmetric version and gather negatives across GPUs."
