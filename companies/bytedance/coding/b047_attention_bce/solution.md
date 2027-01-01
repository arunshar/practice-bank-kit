# b047 solution: Self-attention and cross-entropy from scratch

**Clarifying questions:**

- Is NumPy fine, or do you want PyTorch?
- Is the mask boolean or additive, and does True mean "keep" or "hide"?
- What should a query return when every key is hidden?
- Do Q, K and V arrive already projected, or do I own the projection matrices?
- Are the inputs to the loss raw logits or probabilities? Is the reduction a mean?

**Brute force:** Write the formula as nested loops over the batch, the queries and the keys, with one more loop for each dot product and each weighted sum. This does the same arithmetic as the matrix form, $O(B\,n\,m\,(d_k + d_v))$, but it is slow in Python. For the loss, compute $p = \sigma(z)$ first and then $-[y \log p + (1-y)\log(1-p)]$. This is correct on paper, but it fails for large logits.

**Optimal approach:** The arithmetic of attention stays the same, and matrix products replace the loops.

$$\text{Attention}(Q, K, V) = \text{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$

1. Compute the scores `Q @ swapaxes(K, -1, -2) / sqrt(d_k)`, with shape [batch, n, m].
2. Set each hidden score to $-\infty$.
3. Subtract the maximum of each row. The softmax does not change, because the same factor $e^{-\max}$ appears in the numerator and in the denominator. The largest exponent is now 0, so nothing overflows.
4. Normalize over the last axis, which is the key axis, and multiply by V.

The key insight for the mask is to hide a key before the softmax. The remaining weights then still add up to 1. If you multiply the weights by the mask after the softmax, the hidden scores have already taken part of the total.

A fully hidden row needs care. Its maximum is $-\infty$, and $-\infty - (-\infty)$ is NaN. The code subtracts 0 in that row, gets a sum of 0, and divides by 1 in place of 0. The row then has zero weights.

The loss comes from the Bernoulli distribution:

1. The model gives $p = \sigma(z) = 1/(1 + e^{-z})$, so $z$ is the log-odds $\log\frac{p}{1-p}$.
2. The likelihood of a label is $p^y(1-p)^{1-y}$. It equals $p$ when $y = 1$ and $1 - p$ when $y = 0$.
3. The samples are independent, so the likelihoods multiply. The negative logarithm turns the product into a sum, and maximizing the likelihood becomes minimizing the loss.
4. One sample costs $\ell = -y\log p - (1-y)\log(1-p)$.
5. Now substitute the sigmoid: $-\log\sigma(z) = \log(1+e^{-z})$ and $-\log(1-\sigma(z)) = \log(1+e^{z}) = z + \log(1+e^{-z})$. So $\ell = (1-y)z + \log(1+e^{-z})$.
6. For $z < 0$, use $\log(1+e^{-z}) = -z + \log(1+e^{z})$. Both cases then fit one stable formula:

$$\ell = \max(z, 0) - zy + \log\left(1 + e^{-|z|}\right)$$

The exponent is never positive, and `log1p` keeps the tiny last term accurate. The gradient is simple: $\partial \ell/\partial z = \sigma(z) - y$.

**Why it is optimal:** For the loss, the per-sample loss strictly increases or strictly decreases in $z$, because its slope $\sigma(z) - y$ is never 0 for a finite $z$. A change in any single logit therefore changes the exact mean, so every algorithm must read all $B$ logits. The $O(B)$ solution matches this bound.

For attention, a function that returns the weight matrix must write $n \cdot m$ numbers per batch item, so $\Omega(Bnm)$ is a lower bound for that output. I do not claim that $O(Bnm(d_k+d_v))$ is the best possible time. Fast matrix multiplication lowers the exponent in theory. When only the output is needed, $n \cdot m$ is no longer a proven bound by this argument. From memory, published results show that exact attention in clearly less than quadratic time would contradict the Strong Exponential Time Hypothesis, so check the paper before you quote it. The version here is the standard exact method.

**Complexity:**

| Piece | Time | Extra space |
|---|---|---|
| Attention | $O(B\,n\,m\,(d_k + d_v))$ | $O(B\,n\,m)$ for the weights, plus the output |
| Binary cross-entropy | $O(B)$ | $O(B)$ |
| Multi-class cross-entropy | $O(B\,C)$ | $O(B\,C)$ |
| Multi-head attention | $O(B\,T\,D^2 + B\,T^2 D)$ | $O(B\,h\,T^2 + B\,T\,D)$ |
| Decoder block | multi-head cost plus $O(B\,T\,D\,d_{ff})$ | multi-head space plus $O(B\,T\,d_{ff})$ |

Here $B$ is the batch size, $T$ the sequence length, $D$ the model width, $h$ the number of heads and $C$ the number of classes. The number of heads does not change the order of the arithmetic, because each head has width $D/h$.

**Variants:**

- **Multi-head attention:** Project x with three matrices, split the feature axis into heads, run the same attention, merge the heads, and apply the output projection. The split is `reshape(B, T, h, D/h)` and then `transpose(0, 2, 1, 3)`. A direct reshape to (B, h, T, D/h) has the right shape, but it mixes features of different tokens. A mask of shape [batch, T, T] needs a new head axis. Without it, a batch of size $h$ broadcasts with no error and gives wrong results.
- **Transformer decoder block:** `decoder_block` computes `x = x + attention(norm(x))` and then `x = x + ffn(norm(x))`. The causal mask is built in, and a padding mask is combined with a logical AND. The original Transformer put LayerNorm after each residual sum. The pre-norm form is common in later models because it usually trains more stably.
- **Multi-class cross-entropy:** The loss is $-\log \text{softmax}(z)_y = \log\sum_c e^{z_c - m} - (z_y - m)$ with $m = \max_c z_c$. With two classes and logits $[0, z]$ it equals the binary loss, and a test checks this.
- **PyTorch version:** This sketch follows the tested NumPy code. PyTorch was not installed on the build machine, so I have not run it.

```python
class MultiHeadAttention(nn.Module):
    def __init__(self, d_model, num_heads):
        super().__init__()
        if d_model % num_heads != 0:
            raise ValueError("num_heads must divide d_model")
        self.h, self.d = num_heads, d_model // num_heads
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.out = nn.Linear(d_model, d_model, bias=False)

    def forward(self, x, mask=None):               # mask: bool [B or 1, T or 1, T], True = keep
        B, T, D = x.shape
        q, k, v = (t.view(B, T, self.h, self.d).transpose(1, 2)
                   for t in self.qkv(x).chunk(3, dim=-1))
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.d)
        empty = None
        if mask is not None:
            mask = mask[:, None]                   # head axis
            empty = ~mask.any(dim=-1, keepdim=True)
            scores = scores.masked_fill(~(mask | empty), float("-inf"))
        weights = scores.softmax(dim=-1)
        if empty is not None:
            weights = weights.masked_fill(empty, 0.0)   # fully hidden rows
        return self.out((weights @ v).transpose(1, 2).reshape(B, T, D))
```

The code opens a fully hidden row before the softmax and sets its weights to zero afterwards. If you only replace the NaN after the softmax, the backward pass can still produce NaN gradients.

**Follow-ups:**

1. **Role of the feed-forward network:** Attention moves information between tokens. For fixed weights, its output is a linear mix of the value vectors. The feed-forward network then works on each token alone, with the same weights at every position. It expands the vector (often to $4D$), applies a nonlinearity, and projects back to $D$. It gives the block its nonlinear processing of features. With the usual $4D$ width it has about $8D^2$ weights, and the four attention projections have $4D^2$, so most parameters of the block sit there.
2. **Reason for the scaling:** Assume that the components of q and k are independent with mean 0 and variance 1. The dot product then has variance $d_k$, so its typical size grows like $\sqrt{d_k}$. Large scores push the softmax toward a one-hot vector. Its Jacobian is $\text{diag}(p) - pp^\top$, which goes to 0 when $p$ is one-hot, so gradients vanish. Division by $\sqrt{d_k}$ brings the variance back to 1. Division by $d_k$ would make the variance $1/d_k$ and the weights almost uniform. In multi-head attention, $d_k$ is the width of one head.
3. **Large logits in the loss:** On the correct side the loss is close to $e^{-|z|}$ and goes to 0. On the wrong side it is close to $|z|$, so it grows linearly. The gradient $\sigma(z) - y$ stays between -1 and 1, and a confident wrong answer has a gradient close to size 1. The naive form breaks because the sigmoid rounds to exactly 1. This happens above about $z = 36.7$ in float64 and about $z = 16.6$ in float32. Then $\log(1-p)$ is $-\infty$, and a term such as $0 \cdot \log 0$ gives NaN. Clipping $p$ avoids the infinity, but it caps the loss and removes the gradient. The logits form has neither problem.
4. **Causal mask and its test:** During training the model predicts every next token in parallel. Without the mask, position i could read token i + 1, which is its own answer. To test the block, replace token t with a new random vector and check that all outputs before t stay the same. Also check that the outputs from t onward do change, because a block that ignores its input would pass the first check. Do not just add one constant to every feature of token t. In this pre-norm block, LayerNorm removes that shift before attention reads the token, so the outputs after t would stay the same up to rounding even though the block is correct.
5. **Cross-entropy, F1 and GRPO:**
   - Cross-entropy is $H(q, p) = -\sum_c q_c \log p_c$. With a one-hot target it is $-\log p_y$. It equals the entropy of $q$ plus $KL(q \| p)$, so minimizing it over $p$ also minimizes the KL divergence.
   - F1 is the harmonic mean of precision and recall: $F_1 = \frac{2PR}{P+R} = \frac{2TP}{2TP + FP + FN}$. It ignores true negatives, so it suits rare positive classes. It needs a threshold and is not differentiable, so people train on cross-entropy and tune the threshold on validation data.
   - GRPO samples a group of answers for each prompt and scores each one. The advantage of an answer is its reward minus the group mean, divided by the group standard deviation. This replaces the learned value network of PPO. The update keeps the clipped probability ratio and usually adds a KL penalty toward a reference model.

**Pitfalls:**

- The two most common omissions in the reports are the scale and the mask.
- `K.T` reverses all axes of a batched tensor. Use `swapaxes(-1, -2)`.
- The softmax must run over the keys, which is the last axis.
- The value -1e9 in place of $-\infty$ looks harmless. In a fully hidden row it gives equal weights to all hidden keys, so padding leaks into the output. It also does not fit in float16.
- Mask conventions differ inside PyTorch. In `scaled_dot_product_attention` a boolean True means "take part". In `nn.MultiheadAttention` True means "hide". Say your convention aloud.
- A padding mask of shape [batch, T] can be misread as [T, T] when batch equals T. Build it as [batch, 1, T].
- Logits of shape [batch, 1] with labels of shape [batch] broadcast to [batch, batch] and give a wrong mean without an error.
- A class label of -1 reads the last class in Python and NumPy, so check the range first.
- An older solution in this project used -1e9. On 3,000 random cases it matched this one on every row with at least one visible key. It differed on fully hidden rows, where it averaged the hidden values.

**How to say it in the interview:**

1. "I will use NumPy with shapes [batch, seq, d_k]. My mask is boolean, True means visible, and a fully hidden row returns zeros. Is that fine?"
2. "The scores are Q times K transposed, divided by the square root of d_k, which keeps their variance near 1 so the softmax does not saturate."
3. "I hide keys with minus infinity before the softmax, and I subtract the row maximum so that the exponential cannot overflow."
4. "For the loss I start from the Bernoulli likelihood, take the negative log, and substitute the sigmoid. That gives max(z, 0) - z y + log1p(exp(-|z|)), which keeps the loss of each sample finite and accurate for every finite logit."
5. "Let me check by hand: scores 0 and log 3 give weights of 0.25 and 0.75, and a logit of 0 gives a loss of log 2."
6. "With the time left I will add heads: reshape, transpose, reuse the same function, merge, and project. For a decoder I add the causal mask and test it by changing a later token."
