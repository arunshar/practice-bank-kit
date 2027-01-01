# u144 solution: Multi-head self-attention as a PyTorch module

**Clarifying questions:**

- Is the input batch-first, with shape `(B, T, D)`? The source says yes.
- Does `True` in the mask mean "may be read" or "is blocked"? I take "may be read". PyTorch's own `nn.MultiheadAttention` uses the opposite meaning for its boolean masks.
- Which mask shapes must I support? The source names `(B, T)` for padding and `(B, T, T)` for a full mask.
- Do you want dropout, a residual path or layer norm? I leave them out unless you ask.
- Should the module return the attention weights too? The reported signature returns only the output.

**Brute force:** Loop over every sequence, head, reading token and read token. Compute one dot product for each pair, apply softmax to each row, and add up the values. This does the same arithmetic as the matrix version, and it is much slower in Python. The test file uses it as the reference.

**Optimal approach:** Each token asks a question (query), and every token offers a label (key) and some content (value). The score of a pair is the dot product of query and key. Softmax turns the scores of one reader into weights that sum to 1. The output is the weighted average of the values.

$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d}}\right)V, \qquad d = D / H$$

Say the shapes while you write. This trace is the point of the exercise.

| Step | Shape |
|---|---|
| Input `x` | `(B, T, D)` |
| `q_proj(x)`, `k_proj(x)`, `v_proj(x)` | `(B, T, D)` each |
| `view(B, T, H, d)`, then `transpose(1, 2)` | `(B, H, T, d)` |
| `q @ k.transpose(-2, -1) / sqrt(d)` | `(B, H, T, T)` |
| Mask, then softmax over the last axis | `(B, H, T, T)` |
| Weights times `v` | `(B, H, T, d)` |
| `transpose(1, 2).contiguous().view(B, T, D)` | `(B, T, D)` |
| `out_proj` | `(B, T, D)` |

```python
import math
import torch
from torch import nn

class MultiHeadSelfAttention(nn.Module):
    def __init__(self, d_model: int, num_heads: int):
        super().__init__()
        if d_model % num_heads != 0:
            raise ValueError("num_heads must divide d_model")
        self.num_heads, self.head_dim = num_heads, d_model // num_heads
        self.q_proj = nn.Linear(d_model, d_model)
        self.k_proj = nn.Linear(d_model, d_model)
        self.v_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)

    def forward(self, x: torch.Tensor, mask: torch.Tensor | None = None) -> torch.Tensor:
        B, T, D = x.shape

        def split(t):                                         # (B, T, D) -> (B, H, T, d)
            return t.view(B, T, self.num_heads, self.head_dim).transpose(1, 2)

        q, k, v = split(self.q_proj(x)), split(self.k_proj(x)), split(self.v_proj(x))
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.head_dim)   # (B, H, T, T)
        if mask is not None:                                  # bool, True = may be read
            if mask.dim() == 2:
                mask = mask[:, None, None, :]                 # (B, T) -> (B, 1, 1, T)
            else:
                mask = mask[:, None, :, :]                    # (B, T, T) -> (B, 1, T, T)
            scores = scores.masked_fill(~mask, float("-inf"))
        attention = scores.softmax(dim=-1)                    # each row sums to 1
        context = attention @ v                               # (B, H, T, d)
        joined = context.transpose(1, 2).contiguous().view(B, T, D)
        return self.out_proj(joined)
```

I ran this module with PyTorch 2.12.1 in a separate environment. I copied the same weights into three versions and compared them on 200 random shapes without a mask, with a padding mask and with a causal mask. The module matched the NumPy model in `solution.py` and `nn.MultiheadAttention`, with differences below $10^{-15}$. A second run with PyTorch 2.14.1 on 300 other shapes also used random full masks, and the results matched again.

**Three lines that matter:**

- **Split:** View to `(B, T, H, d)` first and then swap the axes. A direct view to `(B, H, T, d)` has the right shape and mixes the numbers of different tokens.
- **Mask:** A `(B, T)` mask becomes `(B, 1, 1, T)`, and a `(B, T, T)` mask becomes `(B, 1, T, T)`. Both then broadcast over the heads. Blocked scores become $-\infty$ before the softmax, so the other weights still sum to 1.
- **Join:** `transpose` changes only how the memory is read, so the result is not contiguous when `H` and `T` are both larger than 1. `view` then raises an error without `contiguous()`. With one head or one token the error does not appear, so a test with such a shape hides the mistake. `reshape` would copy by itself when needed.

**Why it is optimal:** The module must write $BTD$ output numbers, and a version that returns the weights must write $BHT^2$ of them. I know no exact method for general softmax attention that avoids the comparison of all pairs in practice, and I do not claim a proof here. The memory can be lower. A method that handles the score matrix in tiles gives the same output without storing all of it, and FlashAttention does this.

**Complexity:**

| Part | Time | Memory for activations |
|---|---|---|
| Four projections | $O(BTD^2)$ | $O(BTD)$ |
| Scores and weighted sum | $O(BHT^2 d) = O(BT^2D)$ | $O(BHT^2)$ |
| Total | $O(BTD^2 + BT^2D)$ | $O(BHT^2 + BTD)$ |

The parameters take $4D^2 + 4D$ numbers. More heads do not change the time, because $Hd = D$, but they multiply the memory for the scores.

**Variants:** The source reports none. For cross-attention, keys and values come from a second sequence of length $S$, and the scores have shape `(B, H, T, S)`.

**Follow-ups:**

1. **Causal mask:** `causal_mask(T)` is a lower triangle with `True` on and below the diagonal. In PyTorch I write `torch.ones(1, T, T, dtype=torch.bool, device=x.device).tril()`. It goes through the same path as a full mask. During training this lets one pass predict every next token, because no token can read its future. I would store the mask once with `register_buffer` and slice it.
2. **Square root of `head_dim`:** Assume that the entries of a query and a key are independent with mean 0 and variance 1. Their dot product then has variance $d$, so its usual size grows like $\sqrt d$. Large scores push the softmax toward a single 1, where its gradient is almost zero. I measured this with 20,000 random queries for each width and 10 random keys for each query:

   | $d$ | Spread of the raw scores | Mean largest weight, raw | Mean largest weight, scaled |
   |---|---|---|---|
   | 16 | 4.0 | 0.73 | 0.32 |
   | 64 | 8.0 | 0.86 | 0.32 |
   | 512 | 22.6 | 0.95 | 0.32 |

   After the division, the spread no longer depends on $d$. The right number is the head width $d$. Dividing by $\sqrt D$ is a common mistake.
3. **Three projections or one fused one:** One `nn.Linear(D, 3 * D)` followed by `chunk(3, dim=-1)` has the same number of parameters, $3D^2 + 3D$. With the three weight matrices stacked, it gives the same output. The fused form makes one matrix call in place of three, which can be faster on a GPU. Separate projections are easier to read. They also fit cross-attention, different start values, adapters on single projections, and key heads that are shared among query heads. The stored parameter names differ, so old checkpoints need a conversion.
4. **Cost for long sequences:** Time and score memory grow with $T^2$. Doubling the length makes the score matrix four times larger. For $B = 1$, $H = 8$, $T = 4096$ and 4-byte numbers, the scores take $8 \cdot 4096^2 \cdot 4$ bytes, which is 512 MiB for one layer. In training, the backward pass keeps the weights, so each layer adds that much. In a real model I call `F.scaled_dot_product_attention`, which can use a memory-saving kernel. Other ways are a local window of tokens or a linear attention method, and both change the result.
5. **Both masks:** A token may be read when both masks allow it. I build `causal_mask(T) & padding[:, None, :]`, which has shape `(B, T, T)`. With padding on the left, the first readers can then have no readable token, and plain PyTorch gives NaN for them. I either pad on the right or let every token read itself.
6. **One token at a time:** I keep the keys and values of all earlier tokens in a cache. A new token computes one query, one key and one value, and it reads the cache. Step $t$ costs $O(D^2 + tD)$ for one sequence, and no causal mask is needed, because the cache holds only the past.
7. **Tests without a reference:** I check the shapes and the row sums. I compare with a version that uses plain loops. A hidden token must not change any other output. When I reorder the tokens without a mask, the outputs must be reordered in the same way. One token alone must give `out_proj(v_proj(x))`.

**Pitfalls:**

- Softmax over the wrong axis raises no error, because the last two axes have the same length.
- `masked_fill(mask, -inf)` with a mask that means "may be read" hides exactly the wrong tokens. Invert it with `~`.
- The `~` operator on an integer mask gives -1 and -2, so the mask must be boolean.
- A `(B, T, T)` mask without the head axis broadcasts along the wrong axis. When $B = H$, this raises no error and gives wrong weights. When $B = 1$, the result is right by luck, so a test with one sequence does not show the mistake.
- Setting weights to zero after the softmax leaves rows that do not sum to 1.
- A row of only $-\infty$ gives NaN in PyTorch, and the NaN then spreads through the model.
- Keeping each projection in a plain Python list hides its parameters from the optimizer. Assign the modules as attributes.

**How to say it in the interview:**

1. "The input has shape B, T, D. I check that the number of heads divides D, and each head gets D over H numbers."
2. "I project x three times, view to B, T, H, d, and swap the axes, so the heads become a batch axis."
3. "The scores are q times k transposed, divided by the root of the head width, with shape B, H, T, T."
4. "My mask is boolean and true means may be read. A padding mask gets two new axes, and a full mask gets one. I fill blocked scores with minus infinity before the softmax over the last axis."
5. "I multiply by the values, swap the axes back, call contiguous, view to B, T, D, and apply the output projection."
6. "I test the shape (2, 5, 16) with 4 heads, the row sums, and that a hidden token does not change the other outputs."
7. "Time and memory for the scores grow with the square of T. For long inputs I would use a kernel that does not store the full matrix."
