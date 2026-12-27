# m026 solution: Implement attention, then discuss FlashAttention and linear attention

**Clarifying questions:**

- Are Q, K and V given, or do I project them from X? I write one function for each case.
- Do you want one head or several, and is there a batch axis? The source suggests a simple version first.
- Do you need a mask or cross-attention? If so, does `True` mean "allowed" or "blocked"?
- What should a query with no allowed key return? I return zeros.
- Should I use NumPy or PyTorch? The source tags both.

**Brute force:** Loop over every query and every key, compute one dot product, apply softmax to each row, and add up the values. For one head this takes $O(L^2 d)$ time and $O(L^2)$ memory for the weights. The matrix version does the same arithmetic. It runs faster only because one matrix multiplication replaces the Python loops. The test file uses the loop version as its reference.

**Optimal approach:** Attention is a soft lookup. Each query is compared with every key, the scores become weights that sum to 1, and the output is the weighted average of the values.

$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d}}\right)V$$

The steps below give the shapes for self-attention, with $d = D / H$.

| Step | Shape |
|---|---|
| Input `x` | `(B, L, D)` |
| `x @ w_q`, `x @ w_k`, `x @ w_v` | `(B, L, D)` each |
| Reshape to `(B, L, H, d)`, then swap axes 1 and 2 | `(B, H, L, d)` |
| Scores `q @ k.T / sqrt(d)` | `(B, H, L, L)` |
| Mask, then softmax over the last axis (keys) | `(B, H, L, L)` |
| Weights times `v` | `(B, H, L, d)` |
| Swap the axes back and reshape | `(B, L, D)` |
| `@ w_o` | `(B, L, D)` |

The key insight for the heads is that they are only another batch axis. One matrix multiplication handles all heads at once, and no loop over heads is needed.

Two details keep the numbers safe. First, softmax does not change when a constant is subtracted from a row, so I subtract the row maximum and the largest exponent becomes 0. Second, the mask sets blocked scores to $-\infty$ before the softmax, so the remaining weights still sum to 1.

**Why it is optimal:** The answer has two parts.

- **Memory:** A function that returns the weights must write $BHL^2$ numbers, so $O(BHL^2)$ is needed for that output. A function that returns only the output does not need them all at once, and `attention_bounded` shows this.
- **Time:** Any method must read the whole input, which gives a bound of $\Omega(BLD)$. I do not have an unconditional proof that exact attention needs $L^2$ work. There is a conditional result by Alman and Song (2023). It says that, under the Strong Exponential Time Hypothesis, no truly subquadratic algorithm approximates softmax attention well when the entries can be large. The dense method is the standard exact one, and I would say that much and no more.

**Complexity:** These are the costs for self-attention.

| Part | Time | Activation memory |
|---|---|---|
| Four projections | $O(BLD^2)$ | $O(BLD)$ |
| Scores and weighted sum | $O(BHL^2 d) = O(BL^2 D)$ | $O(BHL^2)$ |
| Total | $O(BLD^2 + BL^2D)$ | $O(BHL^2 + BLD)$ |

The parameters add $O(D^2)$ memory. The projections dominate the time when $L < D$, and the attention part dominates when $L > D$. More heads do not change the time, because $Hd = D$, but they do multiply the score memory.

For one leading index, the variants cost the following. Here $R$ is `query_rows` and $C$ is `key_rows`.

| Function | Time | Extra memory besides the output |
|---|---|---|
| `attention` | $O(L_q L_k (d + d_v))$ | $O(L_q L_k)$ |
| `attention_bounded` | $O(L_q L_k (d + d_v))$ | $O(RC + R d_v)$ plus the validation scan |
| `softmax_free_attention` | $O((L_q + L_k)\, d\, d_v)$ | $O((L_q + L_k) d + d\, d_v)$ |

The validation scan builds one boolean array per input, so it adds memory that is linear in the input size.

**Variants:**

- **Research scientist version:** Write `multi_head_attention` first and test it with the checks below. Then move to k-means, which is question m075. No test cases are given, so bring your own.
- **Cross-attention:** Only the source of K and V changes. The scores become `(B, H, L, Lk)`.
- **Bounded memory:** `attention_bounded` works on tiles of the score matrix. For each query row it keeps three things: the largest score so far $m$, the sum of exponentials $s$ relative to $e^m$, and the weighted average $a$ of the values seen so far. When a tile raises the maximum from $m$ to $m'$, I first multiply $s$ by $e^{m - m'}$. The tile adds $t$ to the sum, so the new sum is $s + t$. The new average is $(s \, a + \sum_j e^{\text{score}_j - m'} v_j) / (s + t)$. After the last tile, $a$ is the output, and it equals the full softmax in exact arithmetic. The code divides before it adds, because a plain weighted sum of huge values can overflow even when the average fits.
- **Without softmax:** The raw weight is $\phi(q_i) \cdot \phi(k_j)$, so the sum over keys can move inside:

  $$\sum_j \big(\phi(q_i)^\top \phi(k_j)\big) v_j^\top = \phi(q_i)^\top \Big(\sum_j \phi(k_j) v_j^\top\Big)$$

  The bracket is one $d \times d_v$ matrix that all queries share. The causal version updates that matrix one token at a time.

Here is the same forward pass in PyTorch. I did not run this block, because PyTorch is not installed on this machine.

```python
import math
import torch
from torch import nn

class MultiHeadAttention(nn.Module):
    def __init__(self, width: int, num_heads: int):
        super().__init__()
        if num_heads < 1 or width % num_heads != 0:
            raise ValueError("num_heads must divide width")
        self.num_heads, self.head_width = num_heads, width // num_heads
        self.qkv = nn.Linear(width, 3 * width, bias=False)
        self.out = nn.Linear(width, width, bias=False)

    def forward(self, x, mask=None):                      # x: (B, L, D)
        B, L, D = x.shape
        q, k, v = (t.view(B, L, self.num_heads, self.head_width).transpose(1, 2)
                   for t in self.qkv(x).chunk(3, dim=-1))  # each (B, H, L, d)
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.head_width)
        if mask is not None:                              # bool, True = allowed
            scores = scores.masked_fill(~mask, float("-inf"))
        heads = scores.softmax(dim=-1) @ v                # (B, H, L, d)
        return self.out(heads.transpose(1, 2).reshape(B, L, D))
```

This version returns NaN for a query with no allowed key. The mask must broadcast to `(B, H, L, L)`.

**Follow-ups:**

1. **Costs:** Time is $O(BLD^2 + BL^2D)$, and activation memory is $O(BHL^2 + BLD)$. As an example, take $L = 8192$, $H = 32$ and $B = 1$ with 2-byte scores. The score matrix alone needs $32 \cdot 8192^2 \cdot 2$ bytes, which is 4 GiB for one layer.
2. **FlashAttention:** It computes exact attention with the same $O(L^2 d)$ arithmetic, and it changes how data moves. On a GPU, moving scores between the large slow memory (HBM) and the small fast memory (SRAM) often takes more time than the arithmetic. The standard code writes the $L \times L$ scores to HBM, reads them for the softmax, writes the weights, and reads them again.

   FlashAttention loads one tile of Q, K and V into SRAM, computes that tile completely, and keeps only the running maximum, the running sum and the partial output. The score matrix is never written to HBM. Extra memory falls from $O(L^2)$ to $O(L)$ per head.

   The HBM traffic can be counted. Let $M$ be the SRAM size in numbers. A tile covers about $M/d$ queries and $M/d$ keys, so there are about $(Ld/M)^2$ tiles. Each tile loads about $M$ numbers, so the total is $O(L^2 d^2 / M)$. The standard method moves $O(Ld + L^2)$. Because $d^2$ is usually much smaller than $M$, the tiled method moves far less. The paper also proves that no exact method beats this growth rate for every $M$ between $d$ and $Ld$.

   The name refers to speed. The paper's title calls the method fast, memory-efficient, exact and IO-aware. I do not know of an official expansion of the word, so I would not invent one. Later versions improve how the work is split across GPU threads and use newer hardware features. The math stays the same.
3. **Linear attention:** It targets the quadratic cost in sequence length. It replaces $\exp(q \cdot k / \sqrt d)$ with a similarity of the form $\phi(q) \cdot \phi(k)$. The product can then be regrouped as $\phi(Q)(\phi(K)^\top V)$, which costs $O(L d^2)$ per head when $\phi$ keeps the width at $d$.

   There are two families, and the question's words "approximate or replace" cover both. The elu + 1 version from Katharopoulos and coauthors replaces softmax with a different similarity. It does not try to match softmax values. Performer approximates the softmax kernel with random features, so its error shrinks as the number of features grows. Linformer is a related idea that shortens K and V along the length axis with a low-rank projection.

   The price is quality. Without a causal mask, the weight matrix has rank at most the feature width, so it cannot express some sharp patterns, such as each token looking only at itself in a long sequence. The model must also be trained with the new rule.
4. **The square root:** Assume that the entries of $q$ and $k$ are independent with mean 0 and variance 1. Their dot product then has variance $d$, so its typical size grows like $\sqrt d$. Large scores push softmax toward a single 1, and its gradients become very small. Dividing by $\sqrt d$ brings the variance back to 1. The right width is the head width $d$, and using $D$ is a common mistake.
5. **Which one to pick:** I use FlashAttention by default, because the output is the same up to rounding and no retraining is needed. It still does quadratic arithmetic. I consider linear attention for very long or streaming inputs, where a fixed-size state matters more than exact softmax behavior. I would measure quality on tasks that need precise recall over a long context before I commit.
6. **Token-by-token inference:** With softmax, I store the K and V rows of past tokens in a cache. Step $t$ then costs $O(tD)$ for the attention part, and the cache holds $O(tD)$ numbers per layer. Sharing K and V among groups of query heads makes the cache smaller. With linear attention, the state is two running sums per head. One is a $d \times d$ matrix and the other is a vector of length $d$, so the state does not grow with $t$.
7. **Backward pass:** Ordinary backpropagation would store the $L \times L$ weights. FlashAttention stores the output and the two softmax statistics of each row, and it computes the weights again, tile by tile, from Q, K and V. This adds arithmetic, but it still runs faster because it avoids the slow memory traffic.

**Pitfalls:**

- Reshaping straight from `(B, L, D)` to `(B, H, L, d)` gives the right shape with scrambled data. Reshape to `(B, L, H, d)` and then swap the axes. Reverse both steps when joining.
- Softmax must run over keys, which is the last axis. When $L_q = L_k$, the wrong axis raises no error.
- Setting weights to zero after the softmax leaves rows that do not sum to 1. Mask the scores before it.
- A `(B, L, Lk)` mask needs a head axis at position 1. When $B = H$, a missing axis broadcasts silently along heads.
- A row of only $-\infty$ gives NaN in a plain softmax. The code replaces that row maximum with 0 and divides by 1.
- Describing FlashAttention as an approximation, or as subquadratic, is wrong. It is exact and does quadratic arithmetic.
- The source has no examples, so there was no source answer to check my examples against.

**How to say it in the interview:**

1. "I will take `x` with shape B, L, D and four projection matrices. I assume a boolean mask where true means allowed. Is that fine?"
2. "I start with single-head attention: scores, scaling, mask, stable softmax over keys, then the weighted sum." I write the shape next to each line.
3. "Heads are another batch axis, so I reshape, swap axes, call the same function, and reverse both steps."
4. "There are no test cases, so I will check a few facts. One token must give the value projection followed by the output projection. Identical tokens must give identical rows. A loop over heads must match the batched result."
5. "The projections cost $BLD^2$, the attention costs $BL^2D$, and the stored scores cost $BHL^2$. That last term is what FlashAttention removes."
6. "FlashAttention keeps the math and reduces memory traffic. Linear attention changes the math to remove the quadratic term, and it gives up exact softmax."
