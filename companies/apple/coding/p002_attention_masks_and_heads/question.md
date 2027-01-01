# p002: Transformer attention with masks and multiple heads

**Kind:** coding. **Topic:** attention and Transformers. **Roles:** MLE (Apple AIML and MLE rounds). **Level:** not reported. **Round:** phone screen and onsite coding, 45 minutes. **Reported difficulty:** medium. **Reported month:** Jun 2026. **Mentions:** 3 (low frequency).

**Source:** a reported Apple interview (Jun 2026). The report gives a list of tasks and some notes. It gives no starter code, no function signature and no worked example, so the signatures and examples below are mine.

## Problem

You write or change the attention code of a Transformer during a live round. The reported tasks are these five.

1. Say what goes into self-attention and what comes out.
2. Add the multi-head structure.
3. Add an attention mask.
4. Keep every tensor shape right across the batch, head, sequence and hidden dimensions.
5. Explain the complexity and the common ways this code fails.

In this bank you write the forward pass on plain nested Python lists, so every index is visible. The letters are `B` for batch, `H` for heads, `T` for sequence length, `M` for model width and `D = M / H` for head width. `Tq` counts queries and `Tk` counts keys. In every mask, `True` means that the query may read the key.

| Name | What it returns |
|---|---|
| `softmax(scores)` | Weights for one row of scores. A score of `-inf` gets weight 0. |
| `split_heads(x, num_heads)` | `(B, T, M)` rearranged to `(B, H, T, D)`. |
| `merge_heads(x)` | `(B, H, T, D)` rearranged to `(B, T, H * D)`. |
| `causal_mask(length)` | A `(T, T)` mask that hides later positions. |
| `padding_mask(lengths, max_length)` | A `(B, T)` mask that is `True` on real tokens. |
| `combine_masks(batch, query_length, key_length, causal=None, padding=None)` | One `(B, Tq, Tk)` mask that obeys every mask given. |
| `scaled_dot_product_attention(query, key, value, mask=None)` | `(output, weights)` with shapes `(B, H, Tq, Dv)` and `(B, H, Tq, Tk)`. |
| `MultiHeadAttention(w_query, w_key, w_value, w_output, num_heads)` | A layer whose `forward(x, context=None, mask=None)` returns `(output, weights)` with shapes `(B, Tq, M)` and `(B, H, Tq, Tk)`. |

A token is a row vector, so a projection is `token @ weight`. Each weight matrix has shape `(M, M)`.

## Examples

The source shows no examples. All of these are mine, and the decimals are rounded to four places.

**Example 1 (head layout):** `split_heads([[[0, 1, 2, 3], [4, 5, 6, 7]]], 2)` returns `[[[[0, 1], [4, 5]], [[2, 3], [6, 7]]]]`. `merge_heads` turns that result back into the input.

**Example 2 (one head, no mask):** The input is `x = [[[1, 0], [0, 1]]]`, and all four weight matrices are the 2 by 2 identity.

```
weights = [[[[0.6698, 0.3302], [0.3302, 0.6698]]]]
output  = [[[0.6698, 0.3302], [0.3302, 0.6698]]]
```

**Example 3 (one head, causal mask):** The input and the matrices are the same as in Example 2.

```
weights = [[[[1.0, 0.0], [0.3302, 0.6698]]]]
output  = [[[1.0, 0.0], [0.3302, 0.6698]]]
```

**Example 4 (two heads, no mask):** The input and the matrices are the same as in Example 2, with `num_heads = 2`.

```
weights = [[[[0.7311, 0.2689], [0.5, 0.5]], [[0.5, 0.5], [0.2689, 0.7311]]]]
output  = [[[0.7311, 0.5], [0.5, 0.7311]]]
```

**Example 5 (both masks):** The batch holds two sequences with 3 and 2 real tokens, padded to length 3. The combined mask is this one, with `T` for `True` and `.` for `False`.

```
sequence 0    sequence 1
T . .         T . .
T T .         T T .
T T T         T T .
```

## Constraints

The source states no limits. These are mine.

- Every dimension is at least 1, and `num_heads` divides `M`.
- All tensor entries are finite numbers.
- Only the forward pass is needed. There is no training, dropout or bias.
- The code uses the Python standard library.

## Variants

1. **Bare prompt (from the source):** Some MLE phone screens, including rounds with the Vision team, only ask for multi-head attention from scratch. You get no starter code and no signature. You choose the interface and write the Q, K and V projections, the head reshape and the scaled dot product yourself.
2. **PyTorch module (from the source notes):** The question is tagged PyTorch, and the notes advise practicing a minimal self-attention module. Write the same layer as an `nn.Module`.
3. **Debugging (the source names the task, the code is mine):** The round can start from broken attention code. Find every defect in this method.

```python
def forward(self, x, mask):                    # x: (B, T, M), mask: (B, T, T), True = may read
    B, T, M = x.shape
    q = self.wq(x).reshape(B, self.h, T, M // self.h)
    k = self.wk(x).reshape(B, self.h, T, M // self.h)
    v = self.wv(x).reshape(B, self.h, T, M // self.h)
    scores = q @ k.transpose(-2, -1) / math.sqrt(M)
    weights = scores.softmax(dim=-2)
    weights = weights * mask
    return self.wo((weights @ v).reshape(B, T, M))
```

4. **Cross-attention (mine):** Queries come from one sequence, and keys and values come from another one with a different length.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. Why are the scores divided by the square root of the head width?
2. How do a padding mask and a causal mask broadcast in a tensor library?
3. What happens when every key of a query is masked?
4. What changes in half precision?
5. Do more heads cost more parameters or more time?
6. How do you generate one token at a time without repeating work?
7. The sequence is very long. What do you do about memory?
8. How do you test this code?

## Assumptions

- **Mask meaning:** `True` means that the query may read the key. Masks hold only `True` and `False`, and any other entry raises `ValueError`.
- **Causal boundary:** Position `i` may read position `j` when `j <= i`, so a token can read itself.
- **Padding side:** Padding sits on the right. A length of 0 and a length equal to `max_length` are both legal.
- **Padding scope:** The padding mask hides keys only. A padded query still gets an output row, and the loss has to ignore it.
- **Fully masked query:** Its weights are all 0 and its output is all 0. They are not NaN.
- **Head sharing:** All heads use the same mask.
- **Uneven split:** A model width that `num_heads` does not divide raises `ValueError`.
- **Bad input:** Empty, ragged or non-finite tensors, mismatched shapes, head counts or mask sizes below 1, and padding lengths outside 0 to `max_length` raise `ValueError`. A count, a size or a length that is a `bool` or not an integer also raises `ValueError`.
- **Overflow:** Finite inputs so large that a visible score becomes plus infinity or NaN raise `ValueError`. A visible score that overflows to minus infinity gets weight 0, as if its key were blocked.
- **Same width everywhere:** The context has the same model width as the query input.
- **Weights returned:** The layer returns the attention weights, because the tests check them.
