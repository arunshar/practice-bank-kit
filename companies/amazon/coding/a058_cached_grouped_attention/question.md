# a058: Multi-head and grouped-query attention with a KV cache

**Kind:** coding | **Topic:** attention and Transformers | **Roles:** RS, reported for an AGI Applied Scientist role by someone whose profile lists a PhD | **Level:** not stated | **Round:** onsite, first coding round | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged, and the candidate called the loop "not very difficult" overall

**Source:** a reported Amazon interview (Sep 2026). The candidate's own account of this round is one sentence, which names multi-head attention, a KV cache and the cached forward pass of GQA. The function signature, shapes and limits below come from the practice version that the source built from that sentence. The interview's own interface is not confirmed. The report's header places the interview between January and March 2026.

## Problem

A decoder-only Transformer writes text one token at a time. Each new token attends to itself and to every earlier token. The keys and values of earlier tokens do not change, so the model stores them in a key-value (KV) cache.

In grouped-query attention (GQA), several query heads share one key/value head. Let `Hq` be the number of query heads and `Hkv` the number of KV heads, where `Hkv` divides `Hq`. The first `Hq / Hkv` query heads use KV head 0, the next `Hq / Hkv` use KV head 1, and so on.

**Main task:** Use Python and NumPy to write `gqa_attention_forward(q, k_new, v_new, past_k=None, past_v=None)`. The queries, keys and values are already projected and split into heads.

| Argument | Shape | Meaning |
|---|---|---|
| `q` | `[B, T, Hq, D]` | queries of the `T` new tokens |
| `k_new`, `v_new` | `[B, T, Hkv, D]` | keys and values of the same `T` new tokens |
| `past_k`, `past_v` | `[B, P, Hkv, D]` or `None` | cached keys and values of the `P` earlier tokens, and `None` on the first call |

The function must do four things.

1. Add the new keys and values to the end of the cache.
2. Score each query against the keys of its KV head with $QK^T / \sqrt{D}$.
3. Hide later tokens, so that each new token sees only itself and the tokens before it.
4. Take a softmax over the key tokens, and use the weights to average the values.

Return a tuple of three arrays: `output` with shape `[B, T, Hq, D]`, then `new_k_cache` and `new_v_cache`, each with shape `[B, P + T, Hkv, D]`.

**Warm-up task:** The report also asks for plain multi-head attention with a KV cache. Write `mha_forward(x, w_q, w_k, w_v, w_o, num_heads, past_k=None, past_v=None)`. Here `x` has shape `[B, T, E]`, the first three weight matrices have shape `[E, H * D]`, and `w_o` has shape `[H * D, E]`. Return the output `[B, T, E]` and the two new caches `[B, P + T, H, D]`. This signature is mine.

## Examples

The source shows no example, because its test cases were not available. All of these examples are mine. The first two use `D = 1` and queries of zero, so each visible token gets the same weight.

**Example 1, the past is visible:** `B = 1`, `Hq = Hkv = 1`, `P = 1` and `T = 2`.

| | Cached token | New token 0 | New token 1 |
|---|---|---|---|
| Key | 7 | 5 | 6 |
| Value | 2 | 4 | 9 |
| Query | not needed | 0 | 0 |
| Output | none | 3 | 5 |

The new key cache is `7, 5, 6`, and the new value cache is `2, 4, 9`.

**Example 2, shared heads:** `B = T = 1`, `P = 0`, `Hq = 4` and `Hkv = 2`. Both keys are 1, and the values of the two KV heads are 10 and 20. The four query heads return `10, 10, 20, 20`.

**Example 3, the scale:** `B = T = 1`, `P = 1`, `Hq = Hkv = 1` and `D = 4`.

- The query is `[2 ln 3, 0, 0, 0]`.
- The cached key is `[0, 0, 0, 0]`, and the cached value is `[0, 4, 0, 0]`.
- The new key is `[1, 0, 0, 0]`, and the new value is `[8, 0, 0, 4]`.
- The scores are `0` and `ln 3`, so the weights are `1/4` and `3/4`. The output is `[6, 1, 0, 3]`.

**Example 4, the warm-up task:** `E = 2`, two heads with `D = 1`, and all four weight matrices are the 2 by 2 identity. The input is `x = [[[0, 0], [s, 0]]]` with `s = sqrt(ln 3)`. The output is `[[[0, 0], [0.75 s, 0]]]`, which is about `0.786` in the only nonzero place.

## Constraints

The source gives these limits.

- $1 \le B \le 8$, $1 \le T \le 512$ and $0 \le P \le 8192$
- $1 \le Hkv \le Hq \le 64$, and `Hq % Hkv == 0`
- $1 \le D \le 256$
- You do not need FlashAttention or any other special kernel. The question tests the head mapping, the causal mask and the cache.

## Variants

1. **A full GQA layer:** Write `gqa_layer_forward(x, w_q, w_k, w_v, w_o, num_query_heads, num_kv_heads, past_k=None, past_v=None)`. `w_q` has shape `[E, Hq * D]`, `w_k` and `w_v` have shape `[E, Hkv * D]`, and `w_o` has shape `[Hq * D, E]`. The source describes the projections, and this signature is mine.
2. **Padding:** Sequences in a batch can have different lengths. Write `gqa_attention_forward_with_padding(q, k_new, v_new, key_valid, past_k=None, past_v=None)`, where `key_valid` has shape `[B, P + T]` and a 0 marks a padding token. No query may see a padding token. The source asks you to treat padding apart from the causal rule and to define what a query returns when it sees no key. As my own example 5, take three tokens with zero queries, values `100, 4, 8` and `key_valid = [[0, 1, 1]]`. The outputs are `0, 4, 6`.
3. **The two extremes:** What do you get when `Hkv = Hq`, and when `Hkv = 1`?

## Follow-ups

The report has one follow-up, which is the step from multi-head attention to GQA. The source's practice notes suggest questions 2 and 3. I added the rest.

1. Move from multi-head attention to GQA. What changes in the code, in the memory and in the time?
2. How do you test that the cached version is correct?
3. How many numbers does the cache hold per layer, and what does one new token cost?
4. Each call copies the whole cache. Write a class `KVCache(batch, max_tokens, kv_heads, head_dim)` with `append(k_new, v_new)`, `length`, `keys` and `values`, and a function `gqa_step(q, k_new, v_new, cache)`, so that a step does not copy the old tokens.
5. How do position encodings such as RoPE work with the cache?
6. What happens to memory at the largest sizes in the constraints, and how do you reduce it?
7. How do you limit the cache when the text grows without end?

## Assumptions

The source leaves these points open, so I made each choice below.

- **Causal rule:** New token `t` has absolute position `P + t`. It sees the key at position `j` when `j <= P + t`, so it sees itself.
- **Number type:** Inputs become float64, and every output is float64. The source's sample code does the same.
- **Bad input:** Entries must be real numbers, so text and complex numbers raise `ValueError`. A shape that does not fit, `Hq` that is not a multiple of `Hkv`, or a size of 0 in `B`, `T`, `Hq`, `Hkv` or `D` raises `ValueError`. NaN and infinity also raise `ValueError`.
- **Size limits:** The code does not enforce the upper limits in the constraints.
- **Magnitude:** Inputs are small enough that no dot product overflows float64. Large finite scores must still give finite weights.
- **Empty past:** A cache with `P = 0` gives the same result as `None`. Exactly one `None` among the two past arrays raises `ValueError`.
- **Side effects:** No function changes its input arrays, and a returned cache shares no memory with them.
- **Layer weights:** `x` holds row vectors, so a projection is `x @ w`. Head `h` owns columns `h * D` to `(h + 1) * D - 1`. The layer has no bias, no dropout and no position encoding.
- **Head counts:** A count must be a positive integer. Zero, a negative number, a boolean or a float raises `ValueError`.
- **Padding mask:** It covers the cached tokens and the new ones, and it holds only 0 and 1 (or False and True). Any other value raises `ValueError`. The arrays must hold finite numbers at padding positions too.
- **No visible key:** The output for that query is all zeros. Without padding this case cannot occur, because a token sees itself.
- **Fixed-capacity cache:** An `append` that fills the cache exactly is allowed. One token more raises `ValueError` and leaves the cache unchanged, and so does any other bad input. An `append` of zero tokens raises `ValueError`. `keys` and `values` are read-only.
