# p002 solution: Transformer attention with masks and multiple heads

**Clarifying questions:**

1. Do you want PyTorch tensors, NumPy or plain Python, and may I use a built-in attention function?
2. Is this self-attention only, or can keys and values come from another sequence?
3. In your mask, does `True` mean "may read" or "blocked"?
4. Which masks do you need: padding, causal or both?
5. What should a query return when all of its keys are masked?
6. Should I return the attention weights, and do you want bias and dropout?

**Inputs and outputs:** The input is `(B, T, M)`, which holds one vector per token. The output has the same shape. Each output vector is a weighted average of value vectors, followed by a final projection. The weights come from how well the token's query matches each key.

**Brute force:** Follow the index formula directly. For each query, key and head, compute that head's query and key vectors from the raw tokens, and take their dot product. This repeats the projections for every pair of tokens. One pair costs $O(M \cdot D)$ per head and $O(M^2)$ over all heads, so the total time is $O(B\,T^2 M^2)$. The test file uses this version as its reference.

**Optimal approach:** Project every token once, and then compare the projected vectors. For one head the formula is

$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{D}} + \text{mask}\right)V$$

where the mask term is 0 for a visible key and $-\infty$ for a blocked key.

The key insight is that heads act like an extra batch dimension. One big projection of width $M$ is cut into $H$ slices of width $D$, and each slice runs the same attention on its own. These are the shapes at each step.

| Step | Shape |
|---|---|
| Input | `(B, T, M)` |
| Project to Q, K, V | `(B, T, M)` each |
| Reshape | `(B, T, H, D)` |
| Swap the head and sequence axes | `(B, H, T, D)` |
| Scores, `Q @ K^T / sqrt(D)` | `(B, H, Tq, Tk)` |
| Mask, then softmax over the last axis | `(B, H, Tq, Tk)` |
| Multiply by V | `(B, H, Tq, D)` |
| Swap back and join the heads | `(B, Tq, M)` |
| Output projection | `(B, Tq, M)` |

The mask goes in before the softmax. A blocked score of $-\infty$ becomes a weight of exactly 0, and the visible weights still sum to 1. The softmax subtracts the largest score first, so `exp` cannot overflow.

**Why it is optimal:** The layer returns one weight per head, query and key. That output alone has $B H T_q T_k$ numbers, so any code that returns it needs at least that much time and memory. Our scoring step adds a factor of $D$, because each score reads two vectors of length $D$. The projections add $O(B\,TM^2)$ on top. This is the standard cost with ordinary matrix multiplication. I do not claim that it is the lowest possible cost when only the output is needed.

**Complexity:** This is for self-attention with length $T$.

- **Projections:** They take $O(B\,T M^2)$ time.
- **Scores and weighted sums:** They take $O(B H T^2 D) = O(B\,T^2 M)$ time.
- **Memory:** The attention weights take $O(B H T^2)$, and Q, K, V and the output take $O(B\,T M)$.

The $T^2$ term dominates when $T$ is much larger than $M$. Counting multiplications, the four projections take $4BTM^2$ and the two attention products take $2BT^2M$, so the two parts are equal at $T = 2M$.

**Variants:**

1. **Bare prompt:** Write the interface first, as `forward(x, context=None, mask=None)`. Put a shape comment on every line. Get one version working without a mask, and add the mask next.
2. **PyTorch module:** This version follows the same steps. I have not run it.

```python
import math
import torch
from torch import nn

class MultiHeadAttention(nn.Module):
    def __init__(self, d_model: int, num_heads: int):
        super().__init__()
        if d_model % num_heads:
            raise ValueError("d_model must be divisible by num_heads")
        self.h, self.d = num_heads, d_model // num_heads
        self.wq = nn.Linear(d_model, d_model, bias=False)
        self.wk = nn.Linear(d_model, d_model, bias=False)
        self.wv = nn.Linear(d_model, d_model, bias=False)
        self.wo = nn.Linear(d_model, d_model, bias=False)

    def _split(self, x):                                        # (B, T, M) -> (B, H, T, D)
        B, T, _ = x.shape
        return x.view(B, T, self.h, self.d).transpose(1, 2)

    def forward(self, x, context=None, mask=None):              # mask broadcasts to (B, H, Tq, Tk)
        source = x if context is None else context
        q, k, v = self._split(self.wq(x)), self._split(self.wk(source)), self._split(self.wv(source))
        scores = q @ k.transpose(-2, -1) / math.sqrt(self.d)    # (B, H, Tq, Tk)
        if mask is not None:
            scores = scores.masked_fill(~mask, float("-inf"))
        weights = scores.softmax(dim=-1)
        if mask is not None:
            weights = weights.masked_fill(~mask, 0.0)           # a fully masked row is NaN before this
        out = (weights @ v).transpose(1, 2).contiguous()        # (B, Tq, H, D)
        return self.wo(out.view(x.shape[0], x.shape[1], -1)), weights

T = 5
lengths = torch.tensor([5, 3])
causal = torch.ones(T, T, dtype=torch.bool).tril()[None, None]              # (1, 1, T, T)
padding = (torch.arange(T)[None] < lengths[:, None])[:, None, None, :]      # (B, 1, 1, T)
mask = causal & padding                                                     # (B, 1, T, T)
```

   `nn.Linear` stores its weight as the transpose of the matrices in `solution.py`. Transpose them before you compare the two versions.
3. **Debugging:** The snippet has six defects.
   - The reshape goes straight to `(B, H, T, D)`. The sizes are legal, but features of different tokens get mixed. It must reshape to `(B, T, H, D)` and then swap axes 1 and 2.
   - The scale uses $\sqrt{M}$. It must use $\sqrt{D}$, the width of one head.
   - The softmax runs over the queries, `dim=-2`. It must run over the keys, `dim=-1`.
   - The mask is applied after the softmax. The visible weights then no longer sum to 1, and blocked tokens still change the normalizer.
   - The mask has shape `(B, T, T)`. Against `(B, H, T, T)` its batch axis lines up with the head axis. That raises an error for most sizes. It is silently wrong when `B == H`, and it happens to be right when `B == 1`, so a test with one sequence misses it. It needs `mask[:, None]`.
   - The last reshape joins the axes without swapping the head and sequence axes back.
4. **Cross-attention:** Pass `context`. The score matrix becomes `(B, H, Tq, Tk)`. A causal mask usually makes no sense here, and the padding mask must come from the context lengths.

**Follow-ups:** The source shows none, so these are answers to the likely ones that I added.

1. **Why divide by the square root of the head width?** Suppose that the entries of $q$ and $k$ are independent with mean 0 and variance 1. Then $q \cdot k$ has variance $D$. Large scores push the softmax toward a single 1, where its gradient is close to 0. Dividing by $\sqrt{D}$ brings the variance back to 1.
2. **How do the masks broadcast?** Padding differs per sequence and is the same for every query, so its shape is `(B, 1, 1, Tk)`. The causal rule is the same for every sequence and differs per query, so its shape is `(1, 1, Tq, Tk)`. Their logical AND has shape `(B, 1, Tq, Tk)`, and it broadcasts over the heads.
3. **What if every key is masked?** A softmax over only $-\infty$ computes 0 divided by 0, which gives NaN. One NaN then spreads through later layers. I return zeros, and in training I also drop those positions from the loss.
4. **What changes in half precision?** The largest `float16` value is 65504, so a constant such as `-1e9` does not fit. I use `-inf`, or `torch.finfo(scores.dtype).min`. Many implementations also compute the softmax in `float32`.
5. **Do more heads cost more?** With $D = M / H$, the four matrices hold $4M^2$ parameters for any $H$. The score time $O(B\,T^2 M)$ also stays the same. The attention weights do grow, because they take $B H T^2$ memory. Each head also gets a narrower space.
6. **How do you generate token by token?** Keep the keys and values of past tokens. A new token computes one query, one key and one value, and it attends to all stored keys. That step costs $O(B(M^2 + T M))$, and the store takes $O(B\,T M)$ memory per layer. This is valid because a causal mask means that later tokens never change earlier outputs. One test checks that property.
7. **What about very long sequences?** First, do not store the full weight matrix. Computing it in blocks gives the same output with far less memory, and fused kernels do this. Next, a sliding window of size $W$ cuts the time for scores and weighted sums to $O(B\,T W M)$, but it loses direct long-range links. Sharing keys and values across heads makes the generation store smaller.
8. **How do you test it?** I use small cases that I can work out by hand and a slow reference. I also use three property checks. Changing a future token must not change an earlier output. Changing the content of padding must not change a real token's output. Weights must sum to 1 for each query that has a visible key.

**Pitfalls:**

- Reshaping without the axis swap gives legal shapes and wrong numbers. Use different values for `B`, `H`, `T` and `D` in tests, and check values as well as shapes.
- Mask conventions differ inside PyTorch. In `F.scaled_dot_product_attention` a boolean `True` means "take part". In `nn.MultiheadAttention` a `True` in `key_padding_mask` means "ignore". State your rule out loud.
- A padding mask belongs on the key axis. Putting it on the query axis lets real tokens read padding.
- A causal mask with `j < i` hides the token from itself, and the first row then has no visible key.
- A test where `B`, `H` and `T` are equal can hide a wrong broadcast.
- In PyTorch, `view` after `transpose` needs `contiguous()`, or you can call `reshape`.
- Attention without a mask or position information ignores token order. Permuting the input permutes the output in the same way.

**How to say it in the interview:**

1. "The input is batch by length by model width, and the output has the same shape. I will use `True` to mean that a query may read a key."
2. "I project once to queries, keys and values. Then I reshape to batch, length, heads, head width, and I swap the head and length axes."
3. "Scores are Q times K transposed, divided by the square root of the head width. The shape is batch, heads, query length, key length."
4. "I set blocked scores to minus infinity before the softmax, so the visible weights still sum to one. Padding broadcasts per sequence, and the causal mask broadcasts per query position."
5. "I multiply by V, swap the axes back, join the heads and apply the output projection."
6. "Time is batch times length squared times model width, plus the projections. The weights take batch times heads times length squared in memory. I will test with a hand example, a changed future token and changed padding."
