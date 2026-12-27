# a058: solution

**Clarifying questions:**

- Do I receive `x` and the weight matrices, or are the queries, keys and values already projected and split into heads?
- What is the axis order? I use `[batch, token, head, width]`, as the source does. Many libraries put the head axis before the token axis.
- Can one call carry several new tokens after a nonempty cache? The source allows it, and this case breaks a careless mask.
- Do consecutive query heads share a KV head? The source says yes.
- Can the batch contain padding, and what should a query return when it sees no key?
- Should the function return a new cache or write into a buffer that already exists?

**Brute force:** One slow approach keeps no cache. To write $N$ tokens, it runs the full causal pass again for every new token. A pass over $n$ tokens costs $O(B \cdot Hq \cdot n^2 \cdot D)$, so the whole text costs $O(B \cdot Hq \cdot N^3 \cdot D)$. The cache removes this repeated work.

The source's sample solution does use the cache, and it loops over batch, token and query head in Python. It is correct and easy to write on a whiteboard. Its cost is $O(B \cdot T \cdot Hq \cdot (P + T) \cdot D)$, but the Python loops make it slow. The tests use the same idea, with plain Python numbers, as the independent check.

**Optimal approach:** The key insight is that a token's key and value depend only on that token and the tokens before it. They stay the same when later tokens arrive, so we compute them once and store them. Each new token needs only its own query against the stored keys.

Let $S = P + T$ and let $g = Hq / Hkv$ be the group size.

1. Join the past and the new arrays on the token axis. The result has $S$ tokens.
2. Reshape `q` from `[B, T, Hq, D]` to `[B, T, Hkv, g, D]`. Query head $h$ lands in row $\lfloor h / g \rfloor$, which is its KV head.
3. Move the axes so that the queries are `[B, Hkv, g, T, D]` and the keys are `[B, Hkv, 1, D, S]`. Matrix multiplication broadcasts the axis of length 1, so no key is copied for each query head.
4. Divide the scores by $\sqrt{D}$. The scale keeps the variance of a score near 1 when the entries of the query and the key are independent with mean 0 and variance 1.
5. Build the mask with absolute positions. New token $t$ sits at position $P + t$, so key $j$ is visible when $j \le P + t$. The mask has shape `[T, S]`, and a hidden score becomes $-\infty$.
6. Subtract the largest visible score in each row, and then take the exponential. The largest exponent is 0, so nothing overflows. The subtraction cancels in the ratio, so the weights do not change.
7. Multiply the weights by the values, and restore the order `[B, T, Hq, D]`.

**Worked check:** In example 1, $P = 1$. New token 0 sees positions 0 and 1, so its output is $(2 + 4) / 2 = 3$. New token 1 sees all three positions, so its output is $(2 + 4 + 9) / 3 = 5$. A mask that ignored $P$ would give 2 for the first token.

**Why it is optimal:** The output must read every cached value. In exact arithmetic, a softmax weight on a visible key is positive. The last new token sees all $S$ tokens, and every KV head serves at least one query head. A change to any one of the $B \cdot S \cdot Hkv \cdot D$ value entries therefore changes the output, so any exact method takes at least that many reads.

For one new token with $Hq = Hkv$, our cost $O(B \cdot S \cdot Hq \cdot D)$ matches this bound. For the other cases there is a gap of up to a factor of $T \cdot g$, and I do not prove that it cannot shrink. The direct method does constant work for each combination of query, key and width index, which is the standard cost of exact attention.

**Complexity:**

| Quantity | Cost |
|---|---|
| Time of one call | $O(B \cdot T \cdot Hq \cdot S \cdot D)$, and joining the cache adds $O(B \cdot S \cdot Hkv \cdot D)$ |
| Time for one new token | $O(B \cdot Hq \cdot S \cdot D)$ |
| Cache size per layer | $2 \cdot B \cdot Hkv \cdot S \cdot D$ numbers |
| Working memory for scores | $O(B \cdot Hq \cdot T \cdot S)$ |
| Writing $N$ tokens one at a time | $O(B \cdot Hq \cdot N^2 \cdot D)$, against $N^3$ with no cache |

The projections in a full layer add $O(B \cdot T \cdot E \cdot Hq \cdot D)$ time. This projection cost does not depend on $P$, because old tokens are never projected again.

**Variants:**

1. **A full GQA layer:** `gqa_layer_forward` projects `x`, splits the last axis into heads, calls the main function, joins the heads and applies `w_o`. Only `w_k` and `w_v` have fewer columns than in multi-head attention.
2. **Padding:** The causal mask is `[T, S]`, and the padding mask is `[B, S]`. I expand the padding mask to `[B, 1, 1, 1, S]` and combine the two with a logical AND. A row with no visible key has a maximum of $-\infty$, and $-\infty - (-\infty)$ is NaN. The code uses 0 as the maximum for such a row and divides by 1, so the weights and the output are zero.
3. **The two extremes:** `Hkv = Hq` is multi-head attention, so `mha_forward` is one call to the GQA layer. `Hkv = 1` is multi-query attention, where all query heads share one key and one value per token.

**Follow-ups:**

1. **From multi-head attention to GQA:** In the code, only the head mapping changes. The cache and the weights `w_k` and `w_v` shrink by the factor $g$. The number of dot products stays the same, because every query head still scores every token. The gain is less memory and less memory traffic, which often limits the speed of decoding. The price is that heads in a group share their keys and values, so the model has less capacity and quality can drop.
2. **Testing the cache:** I compare one full pass with token-by-token calls and with uneven chunks, using the same weights and no dropout. The uneven chunks matter, because code with no causal mask at all still passes the one-token test. A single new token may see everything in the cache. I also compare GQA with multi-head attention on repeated KV heads, change future tokens and check that earlier outputs stay the same, and check a single token, an empty cache and bad head counts.
3. **Cache size and step cost:** The cache holds $2 \cdot B \cdot Hkv \cdot S \cdot D$ numbers per layer. For $B = 1$, $Hkv = 8$, $S = 8192$ and $D = 128$, that is $16{,}777{,}216$ numbers, or 32 MiB per layer in float16. With 32 KV heads it would be 128 MiB. One new token costs $O(B \cdot Hq \cdot S \cdot D)$, so steps get slower as the text grows.
4. **No copy per step:** `KVCache` allocates room for `max_tokens` once and writes each new token into the next free place. An append then costs $O(B \cdot T \cdot Hkv \cdot D)$. Joining arrays for $N$ one-token steps copies about $N^2 / 2$ token slots, and the buffer writes only $N$. The attention itself still reads the whole cache, so the step has the same big-O cost as before. `gqa_step` checks every input before it appends, because a failure after the append would leave a token in the cache with no output.
5. **Position encodings:** RoPE rotates queries and keys by an angle that depends on the absolute position. I rotate the new keys once, before they enter the cache, and I start the positions at $P$ and not at 0. With left padding, positions should count only the real tokens. Values are not rotated.
6. **Memory at the limits:** With $B = 8$, $Hq = 64$, $T = 512$ and $S = 8704$, the score array alone has about 2.28 billion entries. That is 17 GiB in float64, and the code also makes temporary arrays of that size. I would split the new tokens into blocks of, for example, 32 queries, which cuts the score memory by 16 and gives the same output. Lower precision also helps, and the source's loop needs only $O(S)$ working memory. FlashAttention uses the same blocking idea to avoid storing the full score matrix on a GPU.
7. **Text without end:** A sliding window keeps only the last $W$ tokens, often in a ring buffer. After tokens are dropped, an index in the buffer is no longer an absolute position, so the cache must also store a position for each slot. The window changes the model's output, so the model should be trained or tested with it. Other choices are quantized caches and moving old blocks to slower memory.

**Pitfalls:**

- **The mask restarts for each chunk:** The rule $j \le t$ is wrong after the first call. The rule is $j \le P + t$.
- **The wrong head map:** `h % Hkv` interleaves the heads. The question asks for blocks, so the map is `h // (Hq // Hkv)`. Both maps agree when `Hkv = Hq` or `Hkv = 1`, so test a case in between, such as 4 and 2.
- **`np.tile` against `np.repeat`:** If you expand the KV heads, `np.repeat(k, g, axis=2)` gives blocks, and `np.tile` gives the interleaved order. Store the compact version, because a cache of repeated heads loses the memory gain.
- **Reshape without transpose:** Going from `[B, T, Hq, D]` to `[B, Hq, T, D]` needs a transpose. A reshape runs without an error and mixes tokens with heads.
- **The scale:** Divide by the square root of the width per head, and not by the square root of the full model width.
- **The softmax axis:** The sum runs over keys, which is the last axis of the scores.
- **One missing past array:** The source's sample code starts an empty cache whenever `past_k` is `None`, so it silently drops a `past_v` that was given. My version raises `ValueError`.
- **A shared cache:** On the first call, returning `k_new` itself would let a later edit of the input change the cache. The code returns a copy.

**How to say it in the interview:**

1. "I will fix the shapes first: batch, token, head, width. I will call the past length P and the new length T."
2. "Keys and values of old tokens never change, so I append the new ones on the token axis and compute queries only for the new tokens."
3. "For GQA, I reshape the query heads into KV head and group member. Broadcasting then shares each key without copying it. Multi-head attention is the case where the group size is one."
4. "New token t has absolute position P plus t, so it sees keys up to that index. I write the mask from absolute positions, so chunks of any size work."
5. "I subtract the row maximum before the exponential, and I state what a row with no visible key returns."
6. "To check it, I trace zero queries by hand, because the output is then a running average. Then I would compare a full pass with one-token and uneven chunks, and I would finish with the cache size and the cost per token."
