# l076: Answer bank

The source's suggested answer covers the main formulas and trade-offs. The derivations, numbers and follow-up answers here were added for this bank. All timing numbers use the assumed hardware in `question.md`.

## The two-minute answer

Say this first, and then let the interviewer choose where to go deeper.

"I will assume a decoder-only model with dense attention. For one layer, prefill costs $O(BLd^2)$ for the projections and the feed-forward network, plus $O(BL^2d)$ for attention. Writing out the attention matrices would take $O(BhL^2)$ space.

With a KV cache, one new token costs $O(Bd^2 + BLd)$ per layer, and the cache grows linearly with context and batch. Prefill is usually limited by compute. Decoding is usually limited by memory bandwidth, because each step reads all the weights and the whole cache to produce one token per sequence.

GQA lets groups of query heads share key and value heads, so the cache shrinks by $h/h_{kv}$. FlashAttention computes exact attention in tiles that fit in on-chip memory. It keeps the same arithmetic order and removes most of the traffic for the quadratic matrix. The two methods fix different costs, so they work well together."

## Quick reference

| Quantity (one layer) | Result |
|---|---|
| Prefill, projections and feed-forward | $O(BLd^2)$ |
| Prefill, attention | $O(BL^2d)$ |
| Stored attention matrices | $O(BhL^2)$ |
| One decoded token with a cache | $O(Bd^2 + BLd)$ |
| KV cache in bytes | $2BLh_{kv}d_hs$ |
| GQA cache reduction against MHA | $h/h_{kv}$ |
| FlashAttention arithmetic | $O(BL^2d)$, unchanged |
| FlashAttention extra memory | linear in $L$ for a fixed model |

## Part 1: Prefill

### 1. Time for one layer

**One-breath answer:** The projections and the feed-forward network cost $O(BLd^2)$, and attention costs $O(BL^2d)$. The first term dominates for short contexts, and the second dominates for long ones.

**Math:** The query, key, value and output projections are four $d \times d$ multiplications per token. That is $4d^2$ multiply-adds, or $8d^2$ FLOPs. A feed-forward network of width $4d$ needs $8d^2$ multiply-adds, or $16d^2$ FLOPs.

For attention, each head multiplies an $L \times d_h$ matrix by a $d_h \times L$ matrix. Over all heads this takes $hL^2d_h = L^2d$ multiply-adds. Applying the weights to the values takes the same amount again.

$$
\text{FLOPs per layer} \approx B\left(24Ld^2 + 4L^2d\right) = O(BLd^2 + BL^2d)
$$

**Intuition:** The feed-forward network treats each token alone, so its cost is linear in $L$. Attention compares every pair of tokens, so its cost is quadratic in $L$.

**Next follow-up:** At what length does attention cost more than the rest?

**Answer:** Set $4L^2d = 24Ld^2$, which gives $L = 6d$. For $d = 4096$ the crossover is about 24,600 tokens with the dense count. A kernel that skips the masked half moves it to about $12d$. The head count cancels, because $h\,d_h = d$.

### 2. Space for the attention matrices

**One-breath answer:** Each head has one $L \times L$ matrix, so full storage takes $O(BhL^2)$ elements per layer.

**Math:** In the practice configuration, with 2 bytes per element, one layer needs the following space for one sequence.

$$
32 \times 8192^2 \times 2 \text{ bytes} = 4 \text{ GiB}
$$

**Intuition:** The head size disappears from this formula because a score is a single number per token pair. More heads mean more matrices, although the arithmetic stays the same.

**Next follow-up:** Do inference engines need this memory?

**Answer:** They do not. Later steps need the attention output of size $B \times L \times d$ and the keys and values that go into the cache. No later step needs the scores. A fused kernel such as FlashAttention processes the scores in tiles and discards them.

### 3. Effect of the causal mask

**One-breath answer:** The mask makes about half of the entries useless, but the bound stays quadratic.

**Math:** The useful entries per head are

$$
\frac{L(L+1)}{2} = \Theta(L^2)
$$

**Intuition:** Each token looks only at earlier tokens, so the useful scores form a triangle. A triangle has half the area of the square, and a constant factor does not change the order.

**Next follow-up:** Can you still save that half in practice?

**Answer:** Yes. A tiled kernel can skip tiles that lie fully above the diagonal. The saving approaches a factor of two when tiles are small compared with $L$.

## Part 2: Decoding and the KV cache

### 4. Why the cache exists

**One-breath answer:** Keys and values of earlier tokens never change under a causal mask, so the model stores them and computes only the new token's query, key and value.

**Math:** Without a cache, each new token repeats the whole prefix at $O(Ld^2 + L^2d)$ per layer. With a cache, that step costs $O(d^2 + Ld)$. For a prompt of $P$ tokens and $N$ generated tokens, the cached decoding work per layer is

$$
O\left(Nd^2 + d\left(NP + \tfrac{N^2}{2}\right)\right)
$$

**Intuition:** An earlier token cannot see later tokens, so nothing that arrives later can change its key or value. The cache trades memory for repeated work.

**Next follow-up:** Why are queries not cached?

**Answer:** An old query was used only to compute the old token's output. The new token needs its own query against all the stored keys, so old queries have no further use.

### 5. Work for one new token

**One-breath answer:** One token costs $O(Bd^2)$ for projections and the feed-forward network, plus $O(BLd)$ to attend over $L$ cached tokens.

**Math:** With the same constants as before,

$$
\text{FLOPs per layer per step} \approx B\left(24d^2 + 4Ld\right)
$$

For 32 layers, $d = 4096$ and $L = 8192$, this is about 17.2 GFLOP per token. At 300 TFLOP/s the arithmetic alone would take about 0.06 ms.

**Intuition:** The new token runs through the layer once and compares itself with each stored token once. The attention matrix has become a single row per head.

**Next follow-up:** Then why does a real token take several milliseconds?

**Answer:** The step must also read 16 GB of weights. At 2 TB/s this takes 8 ms, which is more than 100 times the arithmetic time. Memory bandwidth sets the speed.

### 6. Size and growth of the cache

**One-breath answer:** The cache grows linearly with context, batch, layers and the number of key and value heads.

**Math:** The factor 2 counts keys and values. For $n$ layers,

$$
M_{KV} = 2\,n\,B\,L\,h_{kv}\,d_h\,s \text{ bytes}
$$

| Scheme | $h_{kv}$ | Per token | At 8192 tokens | At 131,072 tokens |
|---|---|---|---|---|
| MHA | 32 | 512 KiB | 4 GiB | 64 GiB |
| GQA | 8 | 128 KiB | 1 GiB | 16 GiB |
| MQA | 1 | 16 KiB | 0.125 GiB | 2 GiB |

**Intuition:** Every token leaves one key and one value per key/value head in every layer. The cache is that record for all tokens so far.

**Next follow-up:** How many 8192-token sequences fit on an 80 GB GPU?

**Answer:** Subtract 16 GB of weights and allow about 4 GB for other use, so 60 GB remain. GQA at about 1.07 GB per sequence fits 55 sequences. MHA at about 4.29 GB fits 13. The cache therefore limits the batch size, and the batch size limits throughput.

### 7. Compute-bound prefill and bandwidth-bound decoding

**One-breath answer:** Prefill reuses each weight for many tokens, so arithmetic dominates. Decoding uses each weight once per sequence per step, so memory reads dominate.

**Math:** Compare the work per byte with what the hardware can balance. The assumed GPU balances at

$$
\frac{300 \times 10^{12} \text{ FLOP/s}}{2 \times 10^{12} \text{ byte/s}} = 150 \text{ FLOP/byte}
$$

A 2-byte weight does one multiply-add per token, so decoding at batch size $B$ performs about $B$ FLOPs per byte of weights read. Prefill performs about $BL$. A batch of one is far below 150, and a prompt of 8192 tokens is far above it.

A lower bound on the step time, when bandwidth is the limit, is

$$
t_{step} \gtrsim \frac{M_{weights} + M_{KV}}{\text{bandwidth}}
$$

**Intuition:** Reading a weight from memory is expensive, and using it is cheap. Prefill spreads one read over thousands of tokens.

**Next follow-up:** Does a larger batch remove the bandwidth limit in decoding?

**Answer:** It helps with weights, because all sequences share them. It does not help with the cache, because each sequence reads its own. At long contexts the cache reads dominate, and GQA or a lower-precision cache is the direct fix. The true limit depends on the model, the batch, the context and the hardware, so I would profile it.

## Part 3: Serving goals

### 8. Time to first token (TTFT)

**One-breath answer:** TTFT is queueing time plus prefill time, so I shorten the queue, avoid repeated prefill and make the remaining prefill faster.

**Math:**

$$
TTFT \approx t_{queue} + \frac{n\left(24Ld^2 + 4L^2d\right)}{\text{sustained FLOP/s}}
$$

For the practice configuration the prefill needs about 141 TFLOP, which takes about 0.47 s at 300 TFLOP/s. This uses the full MHA projections. The 8 key/value heads in the configuration lower the $24Ld^2$ term to $21Ld^2$, so the total falls to about 128 TFLOP and 0.43 s.

| Method | Benefit | Cost |
|---|---|---|
| Prefix caching | It skips prefill for a shared prefix. | It uses cache memory and needs an exact token match. |
| Fused attention kernels | They speed up long prompts. | They depend on hardware support. |
| Tensor parallelism | It splits one request's work across GPUs. | It adds communication in every layer. |
| Shorter prompts | They reduce both cost terms. | They may remove useful context. |

**Intuition:** The user sees nothing until the whole prompt has been read. The cheapest prefill is one that another request already paid for.

**Next follow-up:** Does chunked prefill lower TTFT?

**Answer:** It mainly improves fairness. Splitting a long prompt lets decoding steps of other users run between the chunks, so their token delay stays steady. The long request itself may finish prefill a little later.

### 9. Inter-token latency (ITL)

**One-breath answer:** ITL is the time of one decoding step, so I reduce the bytes that a step reads or produce more than one token per step.

**Math:** With 16 GB of weights at 2 TB/s, the floor is 8 ms. An 8192-token cache adds about 0.54 ms with GQA and about 2.15 ms with MHA. Weights of 4 bits instead of 16 cut the weight read to about 2 ms.

| Method | Benefit | Cost |
|---|---|---|
| KV cache | It removes repeated prefix work. | It uses memory that grows with context. |
| Lower-precision weights | They reduce bytes read per step. | They can reduce quality and need calibration. |
| GQA or MQA | They reduce cache reads. | They must be trained into the model. |
| Fused kernels | They remove launch and copy overhead. | They take engineering work. |
| Speculative decoding | It can yield several tokens per large-model step. | It wastes work when drafts are rejected. |

**Intuition:** A decoding step is mostly a large memory read. Fewer bytes give a faster step.

**Next follow-up:** Why can a larger batch hurt ITL?

**Answer:** Each step then reads more cache and does more arithmetic. Long prefills that share the GPU can also delay the step. A service therefore caps the batch size at the value that still meets its latency target.

### 10. Speculative decoding

**One-breath answer:** A small draft model proposes $k$ tokens, and the large model checks them in one pass. The output distribution stays the same when the accept rule is applied correctly.

**Math:** Let $q$ be the draft distribution and $p$ the target distribution. Accept a proposed token $x$ with probability

$$
\min\left(1, \frac{p(x)}{q(x)}\right)
$$

After a rejection, sample from the normalized positive part of $p - q$. If each draft token is accepted independently with probability $\alpha$, the expected tokens per round are

$$
E = \frac{1 - \alpha^{k+1}}{1 - \alpha}
$$

Let one draft step cost $c$ target steps. The speedup is about $E/(1 + kc)$. With $k = 4$ and $c = 0.1$, $\alpha = 0.8$ gives about 2.4 times, and $\alpha = 0.3$ gives about 1.02 times.

**Intuition:** Checking several tokens costs the large model almost the same memory read as producing one. The method spends spare compute to save bandwidth.

**Next follow-up:** When does it make serving slower?

**Answer:** It hurts when acceptance is low, or when the batch is already large enough to use all the compute. The rejected tokens then take compute from useful work.

### 11. Throughput

**One-breath answer:** I raise throughput with continuous batching and careful cache allocation, because both keep more active sequences on the GPU.

**Math:** For a batch of $B$ active sequences,

$$
\text{tokens per second} \approx \frac{B}{t_{step}(B)}
$$

While the weight read dominates, $t_{step}$ grows slowly and throughput rises almost in proportion to $B$. After compute or cache reads dominate, throughput levels off and delay keeps rising.

| Method | Benefit | Cost |
|---|---|---|
| Continuous batching | It fills a slot as soon as a sequence ends. | It needs a scheduler that works at every step. |
| Paged cache allocation | It avoids reserving the maximum length. | It adds block tables and a preemption policy. |
| Pipeline parallelism | It fits larger models and keeps stages busy. | It does not shorten a single request. |
| Larger batches | They share each weight read. | They increase queueing delay and ITL. |

**Intuition:** With static batching, short answers wait for the longest answer. Continuous batching replaces a finished sequence at the next step.

**Next follow-up:** What happens when the cache memory runs out in the middle of decoding?

**Answer:** The scheduler preempts a sequence. It can drop that cache and recompute it later, or copy it to CPU memory. It should also limit admissions, so that preemption stays rare.

### 12. Memory, quantization and parallelism

**One-breath answer:** I quantize weights first and the cache second, and I check quality on the real task after each change.

**Math:** Going from 16 to 8 bits halves the bytes, and 4 bits cuts them to a quarter, before a small overhead for scales. For a scale $\Delta$ and values inside the clipping range, uniform rounding gives

$$
\hat{x} = \Delta \cdot \text{round}(x/\Delta), \qquad |x - \hat{x}| \le \Delta/2
$$

**Intuition:** Weights are fixed, so they can be calibrated offline. The cache changes with every request, so its range is harder to predict and long contexts can expose errors.

**Next follow-up:** When do you choose tensor parallelism over pipeline parallelism?

**Answer:** I choose tensor parallelism for latency on GPUs with a fast link, because it splits every layer. I choose pipeline parallelism across slower links, because it sends activations only between stages. Both add communication, so I avoid them when the model and its cache fit on one GPU.

## Part 4: GQA, MHA and MQA

### 13. What GQA changes

**One-breath answer:** GQA keeps all $h$ query heads but gives them only $h_{kv}$ key and value heads, so each group of $h/h_{kv}$ query heads shares one pair.

**Math:** For query head $i$ in group $g(i)$,

$$
\text{head}_i = \text{softmax}\left(\frac{Q_i K_{g(i)}^{\top}}{\sqrt{d_h}}\right)V_{g(i)}, \qquad g(i) = \left\lfloor \frac{i\,h_{kv}}{h} \right\rfloor
$$

Here $i$ runs from 0 to $h-1$. MHA has $h_{kv} = h$, MQA has $h_{kv} = 1$, and GQA usually has $1 < h_{kv} < h$. The cache shrinks by $h/h_{kv}$, which is 4 times for 32 query heads and 8 key/value heads.

**Intuition:** Several readers can ask different questions of the same index. The queries stay diverse, and the stored index gets smaller.

**Next follow-up:** Does the attention arithmetic also shrink by $h/h_{kv}$?

**Answer:** It does not. Every query head still computes its own scores and its own weighted sum, so the $4L^2d$ term stays. Only the key and value projections, the cache size and the cache reads shrink. With $h_{kv}/h = 1/4$, the four projections fall from $4d^2$ to $2.5d^2$ multiply-adds per token.

### 14. Choosing between MHA, GQA and MQA

**One-breath answer:** MHA has the most capacity, MQA has the smallest cache, and GQA is the usual middle choice.

**Math:** The cache ratio is $M_{GQA}/M_{MHA} = h_{kv}/h$. The total memory saved also depends on the weights. At 8192 tokens and batch 1, moving from MHA to GQA saves 3 GiB next to 16 GB of weights. At batch 32 it saves 96 GiB.

**Intuition:** The benefit grows with batch and context, because the cache does. A model that serves short single requests gains little.

**Next follow-up:** Why not always use MQA?

**Answer:** One shared key and value head limits what the heads can represent, and it can reduce quality or make training less stable. A few groups usually recover most of the quality while they keep most of the memory saving.

### 15. Converting an MHA model

**One-breath answer:** I average the key heads and the value heads inside each group to form the new heads, and then I continue training to recover quality.

**Math:** For a group $G$ of MHA heads,

$$
W^K_G = \frac{1}{|G|}\sum_{i \in G} W^K_i, \qquad W^V_G = \frac{1}{|G|}\sum_{i \in G} W^V_i
$$

**Intuition:** The average is a starting point that keeps some of the learned information. The heads were trained apart, so the queries must adapt to the shared keys.

**Next follow-up:** Can you skip the extra training?

**Answer:** I would not expect that to keep quality. The GQA paper calls the extra step uptraining and used about 5% of the original pretraining compute. I would treat that figure as a reference point and set the real budget with evaluations.

## Part 5: FlashAttention

### 16. How it lowers memory traffic

**One-breath answer:** FlashAttention splits queries, keys and values into blocks, computes each score tile in fast on-chip memory, and updates the output without writing the full matrix to GPU main memory (HBM).

**Math:** Consider one head with on-chip memory of size $S$ elements, where $d_h \le S \le Ld_h$. The FlashAttention paper gives these HBM access counts.

$$
\text{standard: } \Theta(Ld_h + L^2), \qquad \text{FlashAttention: } \Theta\left(\frac{L^2d_h^2}{S}\right)
$$

The tiled method wins when $d_h^2$ is much smaller than $S$. The derivation is short. A block holds $\Theta(S/d_h)$ tokens, so there are $\Theta(Ld_h/S)$ blocks on each side. Each pair of blocks loads $\Theta(S)$ elements, and the product gives the result.

**Intuition:** The standard method writes a huge score table to slow memory and reads it back for softmax and again for the value product. The tiled method finishes all three steps on a small tile before it moves on.

**Next follow-up:** Does the arithmetic complexity change?

**Answer:** It stays $O(BL^2d)$. The gain comes from moving fewer bytes. The quadratic matrix is never stored, so the extra memory is linear in $L$ for a fixed model.

### 17. Online softmax

**One-breath answer:** Softmax needs the maximum and the sum of a whole row, so FlashAttention keeps a running maximum, a running sum and a running output, and it rescales them when a new block arrives.

**Math:** For one query, keep $m$, $\ell$ and $o$. A new block has scores $s_j$ and values $v_j$.

$$
m' = \max(m, \max_j s_j)
$$

$$
\ell' = e^{m-m'}\ell + \sum_j e^{s_j-m'}, \qquad o' = e^{m-m'}o + \sum_j e^{s_j-m'}v_j
$$

After the last block the answer is $o/\ell$.

**Worked example:** The scores are $[1,3]$ and then $[2,4]$, with values $[10,20]$ and $[30,40]$. After the first block, $m = 3$, $\ell = 1.1353$ and $o = 21.3534$. After the second block, $m = 4$, $\ell = 1.5530$ and $o = 51.9155$. The result is about 33.429, and the direct softmax gives the same value.

**Intuition:** Changing the maximum only multiplies every old term by the same factor. The old terms can be corrected together, so they never need to be read again.

**Next follow-up:** Is the result exact?

**Answer:** It is exact in real arithmetic. Floating-point results can differ slightly because the additions happen in another order. FlashAttention is therefore neither a sparse nor an approximate method.

### 18. FlashAttention together with GQA

**One-breath answer:** GQA shrinks the stored keys and values, while FlashAttention avoids storing and moving the score matrix. They target different costs and combine well.

**Math:** GQA changes $2BLh_{kv}d_hs$, which is linear in $L$. FlashAttention removes the $BhL^2$ intermediate, which is quadratic in $L$.

**Intuition:** GQA is a change to the model, so it needs training and it can change outputs. FlashAttention is a change to the kernel, so any trained model with standard attention can use it.

**Next follow-up:** Does FlashAttention help during single-token decoding?

**Answer:** It helps much less there. With one query, the score matrix is a single row of length $L$ per head, so there is no quadratic table to avoid. The main cost is reading the weights and the cache. FlashAttention matters most in training, in prefill and for long prompts.

## Putting it together

**Question:** The service needs a tight token delay and a high request rate. What do you change first?

**Answer:** I would follow this order, and I would measure after each step.

1. I set separate targets for TTFT and ITL at a high percentile, and I profile queueing, prefill and decoding.
2. I turn on continuous batching, paged cache allocation and a fused attention kernel. These keep the model's outputs the same apart from small numerical differences.
3. I add prefix caching if many requests share a system prompt.
4. I add chunked prefill if long prompts cause spikes in ITL. If spikes remain at large scale, I separate prefill and decoding onto different GPUs and accept the cost of moving the cache.
5. I quantize weights and then the cache, with a quality gate on the real task.
6. I test speculative decoding at the real batch size, because its gain shrinks under load.
7. I choose a GQA model at the next training or model-selection cycle.

## Rapid-fire section

1. **What is the prefill time per layer?** It is $O(BLd^2 + BL^2d)$.
2. **Does the number of heads change the attention arithmetic?** It does not at fixed $d$, because $h\,d_h = d$.
3. **Does the number of heads change the attention matrix memory?** Yes. It grows as $BhL^2$.
4. **What does one cached decoding step cost per layer?** It costs $O(Bd^2 + BLd)$.
5. **How does total cached decoding work grow with output length $N$?** The attention part grows as $NP + N^2/2$ for a prompt of $P$ tokens, because each new token reads a longer cache. The quadratic term $N^2/2$ becomes the larger one when $N > 2P$.
6. **Which factors multiply the KV cache size?** They are 2, layers, batch, length, key/value heads, head size and bytes per element.
7. **What does the feed-forward network add to the KV cache?** It adds nothing, because it does not mix tokens.
8. **What are the key/value head counts?** MHA uses $h$, MQA uses 1, and GQA uses a number between them.
9. **By how much does GQA shrink the cache with 32 query heads and 8 key/value heads?** It shrinks the cache by 4 times.
10. **Does GQA reduce the number of query heads?** It does not. All $h$ query heads remain.
11. **Is FlashAttention approximate?** It is exact apart from floating-point differences.
12. **What does FlashAttention reduce?** It reduces HBM traffic and removes the stored quadratic matrix.
13. **What state does online softmax keep per query?** It keeps a running maximum, a running sum and a running output vector.
14. **Which phase is usually bandwidth-bound?** Decoding is, especially at a small batch size.
15. **Which phase sets TTFT?** Prefill does, together with queueing.
16. **Why does pipeline parallelism not shorten one request?** The request still passes through every stage in order.
17. **What does prefix caching require?** It requires an exact match of tokens from the start of the prompt.
18. **Why does continuous batching beat static batching?** It refills a finished slot at the next step.
19. **When does speculative decoding help most?** It helps when acceptance is high and spare compute is available.
20. **Why does paged allocation raise throughput?** It wastes less cache memory, so more sequences fit.
21. **Does quantizing weights shrink the KV cache?** It does not. The cache has its own precision.
22. **What is the bandwidth floor for 16 GB of weights at 2 TB/s?** It is 8 ms per step.
23. **Why divide scores by $\sqrt{d_h}$?** With independent unit-variance entries, a dot product has variance $d_h$, and the division returns it to 1.

## Common mistakes

- A candidate says that a KV cache makes decoding constant time. Each step still reads a cache that grows with $L$.
- A candidate says that FlashAttention makes attention linear in time. Only the extra memory becomes linear.
- A candidate says that GQA cuts all attention arithmetic. It cuts the cache and the key/value projections.
- A candidate lists optimizations without naming the metric that each one improves or the cost that it adds.
- A candidate leaves out the $O(BLd^2)$ term, which is the larger term for short and medium contexts.
