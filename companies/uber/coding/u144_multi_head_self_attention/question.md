# u144: Multi-head self-attention as a PyTorch module

**Kind:** coding | **Topic:** attention and Transformers | **Roles:** MLE, research scientist | **Level:** not given | **Round:** usually a phone screen variant of the ML coding round, 60 minutes | **Difficulty:** medium | **Reported:** last asked in Apr 2026 | **Mentions:** 1 as a floor

**Source:** a reported Uber interview (Apr 2026). The frequency label of the whole "ML coding from scratch" round is "medium", and the source counts four reports of that round (Aug 2025 to Apr 2026). The interviewer picks one of four tasks for that round, and entry u066 lists the other three. Entry m026 of the Meta bank was the starting point for the answer.

## Problem

Write multi-head self-attention as an `nn.Module`. In self-attention, one input `x` supplies the queries, the keys and the values.

```python
class MultiHeadSelfAttention(nn.Module):
    def __init__(self, d_model: int, num_heads: int): ...
    def forward(self, x: torch.Tensor, mask: torch.Tensor | None = None) -> torch.Tensor: ...
```

- `x` has shape `(B, T, D)` for batch, tokens and model width, where `D = d_model`. The result has the same shape.
- `d_model` must be divisible by `num_heads`. Each head has the width `head_dim = d_model // num_heads`.
- The layer has four linear projections of size `d_model` to `d_model`: query, key, value and output.
- `mask` is optional. A padding mask has shape `(B, T)`, and a full mask has shape `(B, T, T)`. Both must work with the score tensor of shape `(B, H, T, T)`.
- You may use `torch` and `nn.Module`. You may not call `nn.MultiheadAttention`, because you must write the attention computation yourself.

The interviewer wants you to name the shape of every tensor while you write. Write only the attention module. A residual path, layer norm and a feed-forward part belong to a full Transformer block, and you add them only when asked.

**Tested model in this bank:** PyTorch is not installed for the tests, so `solution.py` holds the same class in NumPy with the same names. `layer(x, mask)` calls `forward`. The projections `q_proj`, `k_proj`, `v_proj` and `out_proj` have a `weight` of shape `(D, D)` and a `bias` of shape `(D,)`, as in `nn.Linear`, and they compute `x @ weight.T + bias`. After a call, `layer.attention` holds the weights with shape `(B, H, T, T)`. The constructor takes an extra `seed` for the random start values.

## Examples

**Example 1 (from the source):** With `num_heads = 4`, an input of shape `(2, 5, 16)` gives an output of shape `(2, 5, 16)`. Each row of the attention weights sums to 1.

The next examples are mine. Here `x = [[[1, 0], [0, 1]]]`, every projection is the 2 x 2 identity without a bias, and the numbers are rounded to four places.

| Example | Setting | Output |
|---|---|---|
| 2 | `num_heads = 1` | `[[[0.6698, 0.3302], [0.3302, 0.6698]]]` |
| 3 | `num_heads = 2` | `[[[0.7311, 0.5], [0.5, 0.7311]]]` |
| 4 | `num_heads = 1`, each token may read itself and earlier tokens | `[[[1, 0], [0.3302, 0.6698]]]` |

## Constraints

- About 40 of the 60 minutes remain for code.
- The source states no size limits. Assume that `B`, `T` and `D` are at least 1.
- NumPy is required for the tests of this entry.

## Follow-ups

The first four come from the source.

1. Add a causal mask for a model that generates text token by token. In this bank, write `causal_mask(length)`, which returns a boolean array of shape `(1, length, length)`. Token `i` may read the tokens 0 to `i`.
2. Why do you divide the scores by the square root of `head_dim`?
3. Compare three separate projections for query, key and value with one fused projection.
4. What do time and memory cost for long sequences?

These are mine.

5. How do you combine a causal mask with a padding mask?
6. What changes when the model generates one token at a time?
7. How do you test the module without a reference implementation?

## Assumptions

- **Mask meaning:** The mask is boolean, and `True` means that the token may be read. A mask of another type raises `ValueError`.
- **Padding mask:** It hides tokens from every reader. A hidden token still gets an output row of its own, and the caller ignores that row.
- **Mask shapes:** A batch axis of size 1 serves every sequence. A mask of shape `(T, T)` is refused, because it cannot be told from a padding mask when `B = T`.
- **Row without a readable token:** The NumPy model gives zero weights, so the context is zero. The plain PyTorch version gives NaN there.
- **Sizes:** `d_model` and `num_heads` must be positive integers, and `num_heads` must divide `d_model`. Other values raise `ValueError`.
- **Input:** An `x` with the wrong width, an empty axis, NaN or infinity raises `ValueError`.
- **Bias:** All four projections have a bias, which is the default of `nn.Linear`.
- **Left out:** There is no dropout and no position information.
