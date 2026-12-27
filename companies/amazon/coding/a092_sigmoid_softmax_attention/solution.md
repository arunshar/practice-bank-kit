# a092 solution: Sigmoid, softmax and attention from scratch

**Clarifying questions:**

- May I use NumPy, or do you want plain Python? I assume plain Python here.
- Is the input one vector or a batch, and which axis does softmax use?
- Are the queries, keys and values already projected, and is one head enough?
- Does `True` in the mask mean visible or hidden? Libraries disagree on this.
- What should happen when a query can see nothing?
- How large can the logits be? This decides whether the textbook formulas are safe.

**Brute force:** Type each formula exactly as it is written. The cost is already $O(1)$ for sigmoid, $O(n)$ for softmax and $O(mn(d+v))$ for attention. The problem is correctness. `math.exp(1000)` raises `OverflowError` in Python, so `sigmoid(-1000)` and `softmax([1000, 1000])` both crash. In NumPy the same softmax becomes inf divided by inf, which is NaN. With `softmax([-1000, -1000])`, every exponential becomes 0 and the code divides by zero.

**Optimal approach:** The key insight is that both functions can be rewritten so that `exp` never receives a positive number.

1. **Sigmoid:** For $x \ge 0$ use $1/(1+e^{-x})$. For $x < 0$ multiply the top and bottom by $e^x$ and use $e^x/(1+e^x)$. The two forms are equal, and each one calls `exp` with an argument of at most 0.
2. **Softmax:** Subtract the maximum $c$ from every value first. This is safe because $e^{x_i-c} = e^{x_i}e^{-c}$, and the factor $e^{-c}$ cancels between the top and the bottom. The largest exponential is now $e^0 = 1$, so the sum lies between 1 and $n$. It cannot overflow, and it cannot be zero.
3. **Attention:** For each query, take the dot product with each visible key and divide by $\sqrt{d}$. Apply softmax over the visible keys, then add up the value rows with those weights. A hidden key never enters the softmax, so its weight is exactly 0.

Here is Example 4 by hand. The dot products are 1 and 0, and $\sqrt{2} \approx 1.4142$, so the scores are 0.7071 and 0. After the shift they are 0 and $-0.7071$. The exponentials are 1 and 0.4931, and their sum is 1.4931. The weights are 0.6698 and 0.3302, so the output is $[6.698, 3.302]$.

**Why it is optimal:** Changing any one finite logit changes the exact softmax output when $n \ge 2$. A correct algorithm must therefore read all $n$ values, and one pass of $O(n)$ matches that bound. For attention, the function returns $mn$ weights and must read $(m+n)d + nv$ inputs, so it needs at least that much work. The direct method takes $O(mn(d+v))$. I do not claim that this is the best possible exponent, because fast matrix multiplication lowers it in theory. The direct method is the standard one in practice.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `sigmoid` | $O(1)$ | $O(1)$ |
| `softmax` | $O(n)$ | $O(n)$ |
| `attention` | $O(mn(d+v))$ | $O(mn + mv)$, including the results |

If the caller wants only the outputs, attention can process one query at a time and keep $O(n)$ weights in memory.

**Variants:**

1. **Temperature:** Divide the shifted values by $T$. A small $T$ sharpens the distribution toward the maximum, and a large $T$ flattens it toward uniform. Shifting before dividing matters, because `values[i] / T` can overflow when $T$ is tiny. After the shift it can only reach $-\infty$, and `exp` turns that into 0.
2. **Log probabilities:** Use $x_i - c - \log\sum_j e^{x_j-c}$. Taking `log(softmax(x))` fails, because a probability such as $e^{-2000}$ rounds to 0 and its logarithm is undefined.
3. **Sigmoid gradient:** The derivative is $\sigma(x)(1-\sigma(x))$. At $x = 50$, $\sigma(x)$ rounds to 1 and the second factor becomes 0. Since $1-\sigma(x) = \sigma(-x)$, the product $\sigma(x)\sigma(-x)$ keeps the correct value near $1.9 \times 10^{-22}$.
4. **Softmax gradient:** $\partial p_i/\partial x_j = p_i(\delta_{ij} - p_j)$. Each row sums to 0, because adding a constant to every logit changes nothing. Building the full matrix costs $O(n^2)$. A backward pass needs only the product with a gradient vector $g$, which is $p_i(g_i - \sum_j p_j g_j)$ and costs $O(n)$.
5. **Causal attention:** Pass a lower triangular mask that includes the diagonal.

**Follow-ups:**

1. **Why divide by $\sqrt{d}$:** Suppose the entries of a query and a key are independent, with mean 0 and variance 1. Each product then has variance 1, so the dot product has variance $d$ and a typical size of $\sqrt{d}$. Without the division, large $d$ gives large scores. Softmax then puts almost all weight on one key, and its gradient becomes close to zero.
2. **Sigmoid and softmax:** Softmax over the two logits $[x, 0]$ gives $\sigma(x)$ for the first class. Use softmax when exactly one class is correct, because its outputs compete and sum to 1. Use one sigmoid per label when several labels can be true together.
3. **Gradient under cross-entropy:** With a one-hot target $y$ and $p = \text{softmax}(x)$, the gradient with respect to the logits is $p - y$. Sigmoid with binary cross-entropy gives the same form, $\sigma(x) - y$. This gradient stays large when the model is confident and wrong. Squared error after a sigmoid has the extra factor $\sigma(x)\sigma(-x)$, which vanishes in that case.
4. **Safe binary cross-entropy:** Use $\max(x, 0) - xy + \log(1 + e^{-|x|})$ with `log1p`. It never takes the logarithm of 0. Frameworks offer a loss that takes logits for this reason.
5. **Vectorizing and long sequences:** Use matrix products, as in the NumPy code below. Self-attention on $n$ tokens costs $O(n^2 d)$ time and $O(n^2)$ memory if the weights are stored. FlashAttention computes the same exact result in tiles and does not write the full weight matrix to GPU main memory. Sliding-window attention changes the model, because each token sees only nearby tokens.
6. **Multiple heads and a cache:** Project the input to queries, keys and values and split them into $h$ heads of width $d/h$. Run this function on each head, concatenate the results and apply an output projection. For decoding, append the keys and values of each new token to a cache. Each new token then needs one query against all cached keys. Question a058 in this bank builds both parts.
7. **Combining masks:** With `True` as visible, take the logical AND of the causal mask and the padding mask. Padding hides columns, because no query should read a padding key. The rows of padding queries are usually ignored later by the loss mask. With padding on the left, the first rows can end up fully hidden, so the all-hidden rule matters.

Here is the NumPy form of the same function for batches. It was run against `solution.py` on random inputs with and without a mask, and the results agreed.

```python
import numpy as np

def attention_np(q, k, v, mask=None):
    """q: [..., m, d], k: [..., n, d], v: [..., n, c], mask: True = visible."""
    scores = q @ np.swapaxes(k, -1, -2) / np.sqrt(q.shape[-1])
    if mask is None:
        mask = np.ones(scores.shape, dtype=bool)
    mask = np.broadcast_to(mask, scores.shape)
    # A hidden key must not decide the maximum, so hide it before the shift.
    scores = np.where(mask, scores, -np.inf)
    top = scores.max(axis=-1, keepdims=True)
    top = np.where(np.isfinite(top), top, 0.0)   # rows with nothing visible
    exps = np.exp(scores - top)
    total = exps.sum(axis=-1, keepdims=True)
    weights = exps / np.where(total == 0, 1.0, total)
    return weights @ v, weights
```

**Pitfalls:**

- Calling `exp` on a raw logit overflows above about 709.
- Applying softmax over the queries instead of the keys gives weights whose rows do not sum to 1.
- Dividing by $d$, or by the number of keys, is a common slip. The divisor is the square root of the key width.
- Multiplying the weights by the mask after softmax leaves rows that no longer sum to 1. The mask must act before softmax.
- Filling hidden scores with 0 does not hide them, because $e^0 = 1$.
- A fully hidden row gives 0 divided by 0, which becomes NaN and spreads through the network. Decide the rule before coding.
- The mask polarity is easy to reverse, so say it aloud.

**How to say it in the interview:**

1. "I will write the definition first and then make it safe for large inputs." Write the sigmoid formula and point out that $x = -1000$ overflows.
2. Write the two-branch sigmoid. Explain that both branches are the same function and that `exp` only sees numbers of at most 0.
3. For softmax, show in one line that subtracting a constant cancels out. Pick the maximum, and say that the sum is then at least 1.
4. For attention, write the four shapes before any code. Confirm the mask polarity and the rule for a fully hidden query.
5. Code the loop, then dry-run the two-key example and get weights 0.67 and 0.33. State $O(mn(d+v))$ time.
