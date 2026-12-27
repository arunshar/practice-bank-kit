# a174: Answer bank for LLM architecture and vLLM

The report names only two topics, so the questions below are likely ones and not reported ones. All worked numbers use the Llama 3 8B shape from the Assumptions list in `question.md`.

## The two-minute answer

> A modern LLM is a stack of identical decoder blocks. Each block has causal self-attention, which moves information between tokens, and a feed-forward network, which processes each token alone. Generation has two phases. Prefill reads the whole prompt in parallel and is usually limited by compute. Decode produces one token at a time and is usually limited by memory bandwidth. The KV cache avoids repeated work, but it grows with every token and soon limits how many users fit on a GPU. vLLM addresses that limit. PagedAttention stores the cache in small blocks, so little memory is wasted. Continuous batching changes the batch at every step, so finished requests free their place at once. Prefix caching, chunked prefill, quantization and speculative decoding then target specific costs.

Offer to go deeper into the model or the engine, and let the interviewer choose.

## Part 1: Model architecture

### 1. Decoder-only Transformer

**One-breath answer:** Text becomes token ids, ids become vectors, a stack of decoder blocks updates the vectors, and a final linear layer turns the last vector into a distribution over the next token.

**Math:** A pre-norm block computes

$$
h = x + \mathrm{Attn}(\mathrm{Norm}(x)), \qquad y = h + \mathrm{FFN}(\mathrm{Norm}(h))
$$

Training minimizes the next-token loss

$$
\mathcal{L} = -\frac{1}{T-1}\sum_{t=1}^{T-1} \log p_\theta(x_{t+1} \mid x_{\le t})
$$

**Intuition:** The residual stream is a shared workspace. Each layer reads from it and adds a correction to it.

**Next follow-up:** Why did decoder-only models win over encoder-decoder models for chat?

**Answer:** One stack and one objective cover every task that can be written as text continuation. Every token position gives a training signal. The prompt and the output also share one cache, which makes serving simpler. Encoder-decoder models still fit tasks with a fixed input, such as translation.

### 2. Self-attention and the causal mask

**One-breath answer:** Each token compares its query with the keys of earlier tokens and takes a weighted average of their values.

**Math:**

$$
\mathrm{Attn}(Q,K,V) = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}} + M\right)V, \qquad M_{ij} = \begin{cases} 0 & j \le i \\ -\infty & j > i \end{cases}
$$

If the entries of $q$ and $k$ are independent with mean 0 and variance 1, then $\mathrm{Var}(q \cdot k) = d_k$. Dividing by $\sqrt{d_k}$ returns the variance to 1.

**Intuition:** Attention is a soft lookup. Without the scaling, large scores push the softmax toward a single choice and its gradients become very small.

**Next follow-up:** What is the cost in sequence length $T$?

**Answer:** A full pass costs $O(T^2 d)$ time. A naive implementation also stores $O(T^2)$ scores per head. FlashAttention computes the same result in tiles and avoids writing the score matrix to GPU main memory. The time stays quadratic.

### 3. MHA, MQA, GQA and MLA

**One-breath answer:** These variants differ in how much key and value data they store, because that data sets the cache size during serving.

**Math:** For $L$ layers, $H_{kv}$ key-value heads, head size $d_h$ and $b$ bytes per value, the cache per token is

$$
m_{\text{token}} = 2\, L\, H_{kv}\, d_h\, b
$$

- **MHA:** Every query head has its own key and value head, so $H_{kv} = H$.
- **MQA:** All query heads share one key and value head, so $H_{kv} = 1$.
- **GQA:** Groups of query heads share one, so $1 < H_{kv} < H$.
- **MLA:** The model stores a compressed latent vector per token, and keys and values are derived from it.

The reference model stores $2 \cdot 32 \cdot 8 \cdot 128 \cdot 2 = 131{,}072$ bytes, or 128 KiB per token. Full MHA would need 512 KiB.

**Intuition:** Many queries can share one set of notes. The model keeps varied questions but stores fewer answers.

**Next follow-up:** Why not always use MQA?

**Answer:** One shared head can lose quality because every query reads the same keys and values. GQA recovers most of the quality at a small memory cost, so it became a common choice.

### 4. Positions and RoPE

**One-breath answer:** RoPE rotates each query and key by an angle that depends on its position, so their dot product depends on the distance between tokens.

**Math:** For the coordinate pair $i$ at position $m$,

$$
\begin{pmatrix} x'_{2i} \\ x'_{2i+1} \end{pmatrix} = \begin{pmatrix} \cos m\theta_i & -\sin m\theta_i \\ \sin m\theta_i & \cos m\theta_i \end{pmatrix}\begin{pmatrix} x_{2i} \\ x_{2i+1} \end{pmatrix}, \qquad \theta_i = \beta^{-2i/d_h}
$$

The base $\beta$ was 10,000 in the original work. Rotations compose, so $\langle R_m q, R_n k \rangle = \langle q, R_{n-m} k \rangle$.

**Intuition:** Each pair of coordinates is a clock hand. Fast hands encode nearby order and slow hands encode long distance.

**Next follow-up:** How do you extend the context length?

**Answer:** Position interpolation squeezes positions into the trained range. YaRN scales the frequencies unevenly and adjusts the attention temperature. Some models train with a larger base. A longer window still needs evaluation, because accepting long input does not prove that the model uses it well.

### 5. RMSNorm, pre-norm and SwiGLU

**One-breath answer:** Pre-norm keeps the residual path clean for stable training, RMSNorm drops the mean subtraction, and SwiGLU adds a learned gate to the feed-forward layer.

**Math:**

$$
\mathrm{RMSNorm}(x) = \frac{x}{\sqrt{\frac{1}{d}\sum_i x_i^2 + \epsilon}} \odot g, \qquad \mathrm{SwiGLU}(x) = W_2\big(\mathrm{SiLU}(W_1 x) \odot W_3 x\big)
$$

**Intuition:** The norm controls the scale of the input to each sublayer. The gate lets the network decide which features pass for each token.

**Next follow-up:** Why is the feed-forward width often near $\tfrac{8}{3}d$ with SwiGLU?

**Answer:** SwiGLU has three matrices where the classic layer has two. The width $\tfrac{8}{3}d$ gives $3 \cdot \tfrac{8}{3} d^2 = 8d^2$ parameters, which matches the classic width of $4d$. Models can choose another value, and the reference model uses $3.5d$.

### 6. Parameter count and FLOPs

**One-breath answer:** Most weights sit in the feed-forward layers, and a forward pass costs about two floating-point operations per weight per token.

**Math:** For one layer of the reference model:

| Part | Formula | Parameters |
|---|---|---|
| Attention | $2d^2 + 2d H_{kv} d_h$ | 41,943,040 |
| Feed-forward | $3 d\, d_{ff}$ | 176,160,768 |
| Two norms | $2d$ | 8,192 |

The layer total is 218,112,000, and 32 layers hold 6,979,584,000. The separate embedding and output matrices add 1,050,673,152, and the last norm adds 4,096. The total is 8,030,261,248, or about 8.03 billion. At 2 bytes each, the weights take 16.06 GB, which equals 14.96 GiB.

$$
\text{FLOPs per token} \approx 2P \approx 16 \times 10^9
$$

**Intuition:** A matrix-vector product does one multiply and one add per weight. The estimate slightly overcounts, because the embedding is a lookup, and it leaves out the attention scores.

**Next follow-up:** How much memory does fine-tuning need?

**Answer:** Full training with Adam in mixed precision needs about 16 bytes per parameter before activations. That count includes 2 for the half-precision weight, 2 for its gradient, 4 for a full-precision copy and 8 for the two moments. The reference model therefore needs about 128 GB. LoRA cuts this because only the small adapters have gradients and optimizer state.

### 7. Mixture of experts

**One-breath answer:** A router sends each token to a few expert feed-forward networks, so total parameters grow without the same growth in compute per token.

**Math:** With router probabilities $g(x)$ and the top $k$ of $E$ experts,

$$
y = \sum_{e \in \mathrm{TopK}(g(x))} \tilde g_e(x)\, \mathrm{FFN}_e(x)
$$

where $\tilde g$ is $g$ renormalized over the chosen experts. Compute scales with $k$, and memory scales with $E$.

**Intuition:** A hospital employs many specialists, but each patient sees only a couple of them.

**Next follow-up:** Why are these models harder to serve?

**Answer:** All experts must stay in memory although each token uses few. Tokens in one batch go to different experts, so the load can be uneven. Experts on several GPUs also need all-to-all communication. Large batches help because each expert then receives enough tokens to run efficiently.

## Part 2: Inference basics

### 8. Prefill and decode

**One-breath answer:** Prefill processes the prompt in parallel and sets the time to first token, while decode makes one token per step and sets the time between tokens.

**Math:** With $N$ output tokens,

$$
\text{latency} \approx \mathrm{TTFT} + (N-1)\,\mathrm{ITL}
$$

At batch size 1, each decode step must read all the weights. On an A100 with about 2.04 TB/s of bandwidth, the bound is

$$
t_{\text{read}} \ge \frac{16.06 \text{ GB}}{2.04 \text{ TB/s}} \approx 7.9 \text{ ms}
$$

This caps one stream at about 127 tokens per second. The compute at a peak of 312 TFLOP/s takes only about 0.05 ms, so the arithmetic units mostly wait for memory.

**Intuition:** Decode loads the whole library to write one word. Batching lets many readers share that one load.

**Next follow-up:** How far does batching help?

**Answer:** On these peak numbers, compute time equals weight-read time at about 153 sequences. The real point comes earlier, because each sequence also reads its own cache. At 2,000 tokens each, 32 sequences add about 8.4 GB of reads per step, which is more than half the weight size. Kernels also run below peak, so the final answer needs a benchmark.

### 9. KV cache

**One-breath answer:** The cache stores the keys and values of past tokens, so each new token computes only its own and attends to the stored ones.

**Math:** For a batch of $B$ sequences with $T$ tokens each,

$$
M_{KV} = 2\, B\, T\, L\, H_{kv}\, d_h\, b
$$

A sequence of 8,192 tokens in the reference model uses exactly 1 GiB. Without the cache, generating $N$ tokens reprocesses the growing prefix each time, so the number of processed tokens is $O(N^2)$. With the cache it is $O(N)$. Attention still reads all earlier tokens at each step.

**Intuition:** The past does not change under a causal mask, so its keys and values can be saved once and reused.

**Next follow-up:** How do you shrink it?

**Answer:** GQA or MLA reduces it by design, but the model must be trained that way. Cache quantization to 8 bits halves it at some quality risk. Sliding-window attention limits its length. Prefix sharing removes duplicates, and offloading moves cold blocks to CPU memory.

## Part 3: vLLM

### 10. What vLLM is

**One-breath answer:** vLLM is an open-source inference engine that combines paged cache memory with per-step scheduling, and it exposes an OpenAI-compatible server and an offline Python interface.

**Math:** The memory left for the cache is

$$
M_{KV} = u \cdot M_{GPU} - M_{\text{weights}} - M_{\text{overhead}}
$$

where $u$ is `gpu_memory_utilization`. Assume a 24 GiB GPU, $u = 0.9$ and 1 GiB of overhead. Then $21.6 - 14.96 - 1 = 5.64$ GiB remains, and it holds about 46,000 tokens at 128 KiB each. That is about 23 active sequences of 2,000 tokens.

**Intuition:** Weights are a fixed rent, and the remaining memory decides how many guests can stay.

**Next follow-up:** Walk me through one request.

**Answer:** The API server applies the chat template and tokenizes the text. The engine core queues the request. The scheduler gives it tokens and cache blocks, and the workers run the model. The sampler picks a token, and the server converts it back to text and streams it. The loop repeats until a stop condition, and then the engine releases the blocks. The V1 engine runs the API work and the engine core in separate processes, so slow tokenization does not block the GPU loop.

### 11. PagedAttention

**One-breath answer:** PagedAttention splits each sequence's cache into fixed-size blocks and uses a block table, so the blocks need not be contiguous and are allocated only when needed.

**Math:** With block size $s$, a sequence of $T$ tokens uses $\lceil T/s \rceil$ blocks, and its waste is

$$
s\left\lceil \frac{T}{s} \right\rceil - T \le s - 1 \text{ tokens}
$$

With $s = 16$, one block of the reference model takes 2 MiB, and a sequence wastes at most 15 token slots. Reserving 8,192 slots for a sequence that uses 500 wastes about 94%.

**Intuition:** It copies virtual memory in an operating system. Blocks are pages, tokens are bytes, and requests are processes. The original paper measured that earlier systems used only 20.4%–38.2% of cache memory for real token states.

**Next follow-up:** Does it change the output, and how does it differ from FlashAttention?

**Answer:** It computes the same attention function, and only the storage layout changes. FlashAttention reorganizes the computation to reduce memory traffic. PagedAttention organizes where the cache lives. The two ideas work together.

### 12. Continuous batching

**One-breath answer:** The scheduler rebuilds the batch at every model step, so a finished request leaves at once and a waiting request can join.

**Math:** A static batch with output lengths $N_1, \dots, N_B$ runs for $\max_i N_i$ steps, so its slot use is

$$
\frac{\sum_i N_i}{B \max_i N_i}
$$

Lengths 10, 20, 30 and 200 give $260/800 = 32.5\%$. Continuous batching refills the empty slots while requests are waiting.

**Intuition:** A static batch is a tour bus that waits for its last passenger. A continuous batch is a ski lift that fills each seat as it passes.

**Next follow-up:** What happens when a long prompt arrives?

**Answer:** Its prefill can delay every running decode, and users see a pause. Chunked prefill splits the prompt and mixes each piece with the decodes under a token budget.

### 13. Scheduler, chunked prefill and preemption

**One-breath answer:** Each step has a token budget, running requests are served first, remaining budget goes to prompt chunks, and the engine preempts a request when cache blocks run out.

**Math:** With budget $C$ (`max_num_batched_tokens`) and $D$ decoding sequences, the prefill share of a step is at most $C - D$ tokens. A prompt of $P_r$ uncached tokens needs about

$$
\left\lceil \frac{P_r}{C - D} \right\rceil \text{ steps}
$$

With $C = 2{,}048$, $D = 48$ and $P_r = 8{,}000$, the prompt needs 4 steps.

**Intuition:** A small budget protects the time between tokens. A large budget finishes prompts sooner and raises throughput.

**Next follow-up:** What does preemption do, and how do you fix frequent preemption?

**Answer:** The engine frees the victim's blocks and later recomputes its cache from the prompt and the tokens made so far. Users see a latency spike but no lost text. The fixes are more cache memory, a lower `max_num_seqs`, a shorter context limit, more GPUs or admission control. Raising `gpu_memory_utilization` helps only until the GPU runs out of memory.

### 14. Automatic prefix caching

**One-breath answer:** Requests that begin with the same tokens can reuse the same full cache blocks, which removes repeated prefill work.

**Math:** Each full block has a chained hash

$$
h_j = \mathrm{Hash}(h_{j-1}, \text{tokens in block } j, \text{extra keys})
$$

The extra keys can include the LoRA adapter id and image content. If a prompt has $P$ tokens and $P_c$ are cached, prefill work falls by a factor of about $P / (P - P_c)$. A 2,000-token prompt with 1,600 cached tokens needs one fifth of the work.

**Intuition:** The parent hash matters because a block's keys and values depend on everything before it. The same sentence after a different start is a different block.

**Next follow-up:** When does it fail to help?

**Answer:** It fails when a timestamp or user id appears at the start of the prompt, because every later hash changes. It does not speed up decode. Put stable text first, and route users with the same prefix to the same replica. A shared cache can also leak timing information between tenants, so use a per-tenant salt when isolation matters. Blocks in use stay in place, and unused blocks are evicted in least-recently-used order.

### 15. Speculative decoding

**One-breath answer:** A cheap drafter proposes several tokens, the large model checks them in one pass, and a rejection rule keeps the output distribution unchanged.

**Math:** A draft token $x$ from $q$ is accepted with probability $\min(1, p(x)/q(x))$. After a rejection, the replacement comes from the normalized positive part of $p - q$. If each token is accepted independently with probability $\alpha$ and the draft has $\gamma$ tokens, the expected output per target pass is

$$
\mathbb{E}[\text{tokens}] = \frac{1 - \alpha^{\gamma+1}}{1 - \alpha}
$$

With $\alpha = 0.8$ and $\gamma = 4$, this is about 3.36.

**Intuition:** Decode has spare compute because it waits for memory. Speculation spends that spare compute on checking guesses.

**Next follow-up:** When does it hurt?

**Answer:** At a high batch size the GPU has little spare compute, so rejected drafts waste useful capacity. It also hurts when the acceptance rate is low or the drafter is slow. Measure it at the real load.

### 16. Quantization

**One-breath answer:** Fewer bits per weight free memory for the cache and reduce the bytes that decode must read.

**Math:** A symmetric scheme stores

$$
q = \mathrm{clip}\!\left(\mathrm{round}\!\left(\frac{w}{s}\right), -2^{b-1}, 2^{b-1}-1\right), \qquad \hat w = s\,q
$$

The reference model takes about 16.1 GB at 16 bits, 8.0 GB at 8 bits and 4.0 GB at 4 bits, before scales and any layers left unquantized.

**Intuition:** Decode speed follows bytes read, so smaller weights help even when the math still runs in 16 bits.

**Next follow-up:** GPTQ, AWQ or FP8?

**Answer:** GPTQ picks rounding choices that limit each layer's output error, using second-order information. AWQ rescales channels to protect the weights that matter most for the activations. Both are common for 4-bit weights. FP8 is a simple choice on GPUs with FP8 hardware, and it also speeds up the arithmetic. Check quality on your own task, because an average benchmark can hide a loss.

### 17. Multi-GPU serving

**One-breath answer:** Use one GPU if the model fits, tensor parallelism inside a node if it does not, pipeline parallelism across nodes, and replicas for more traffic.

**Math:** With tensor parallel size $N$, each GPU holds about $1/N$ of the weights and cache. Its step time is roughly

$$
t \approx \frac{t_{\text{1 GPU}}}{N} + 2L\, t_{\text{allreduce}}
$$

because each layer usually needs one all-reduce after attention and one after the feed-forward part.

**Intuition:** Tensor parallelism splits every layer, so GPUs talk often and need fast links. Pipeline parallelism splits the stack of layers, so they talk less often.

**Next follow-up:** Four GPUs and a model that fits on one. What do you do?

**Answer:** I would start with four replicas, because they avoid communication and usually give more total throughput. I would choose tensor parallelism if one GPU misses the time-between-tokens target or lacks cache memory for long contexts.

### 18. Separate prefill and decode

**One-breath answer:** Prefill and decode can run on different GPU pools, so long prompts no longer disturb token streaming.

**Math:** The cache must move between pools, which takes

$$
t_{\text{transfer}} = \frac{T\, m_{\text{token}}}{\text{bandwidth}}
$$

A 2,000-token prompt holds about 262 MB. A 100 Gb/s link carries 12.5 GB/s, so the transfer takes about 21 ms.

**Intuition:** The two phases stress different resources, so each pool can have its own hardware, batch size and scaling rule.

**Next follow-up:** When is it not worth it?

**Answer:** It is not worth it for low traffic or short prompts, or when chunked prefill already meets the latency target. It adds a transfer path, a second pool and new failure cases.

### 19. Sampling and structured output

**One-breath answer:** The engine turns logits into probabilities, removes unlikely or invalid tokens, and samples one.

**Math:**

$$
p_i = \frac{e^{z_i/\tau}}{\sum_j e^{z_j/\tau}}
$$

Top-k keeps the $k$ most likely tokens. Top-p keeps the smallest set whose total probability reaches $p$. Min-p keeps tokens with $p_i \ge m \cdot \max_j p_j$. For structured output, a grammar sets the logits of invalid tokens to $-\infty$.

**Intuition:** Temperature changes how bold the choice is. A grammar limits which choices exist.

**Next follow-up:** Is temperature 0 fully deterministic?

**Answer:** It is greedy, but it is not always bitwise repeatable. Batch composition can change the order of floating-point sums, and a near tie can then flip. The texts diverge after that token.

### 20. Metrics and tuning

**One-breath answer:** I set targets for time to first token and time between tokens, and then I raise the load until one target breaks.

**Math:** Little's law gives the average concurrency

$$
N_{\text{active}} = \lambda \cdot W
$$

Assume 10 requests per second, 0.3 s to the first token, 400 output tokens and 25 ms per token. Then $W \approx 10.3$ s and about 103 requests are active. With 1,500 prompt tokens, each holds about 1,700 tokens on average. The cache needs about 21.4 GiB. An 80 GiB GPU with $u = 0.9$ leaves about 56 GiB, so memory is enough. It must also sustain about 4,000 output tokens per second plus 15,000 prompt tokens per second, and only a benchmark can confirm that.

| Symptom | Likely cause | First action |
|---|---|---|
| High TTFT with a waiting queue | The service lacks capacity | Add replicas or limit admission |
| High TTFT with no queue | Prompts are long | Use prefix caching or a larger token budget |
| Pauses between tokens | Prefill disturbs decode | Lower the token budget |
| Frequent preemption | Cache memory is short | Lower `max_num_seqs` or add cache memory |
| Low GPU use and slow output | The CPU side or the client is slow | Profile tokenization and streaming |

**Intuition:** Throughput alone can look good while users wait. Goodput counts only the requests that meet their latency targets.

**Next follow-up:** Which signal would you use for autoscaling?

**Answer:** I would use waiting requests and cache use, with TTFT as a guard. GPU utilization is a weak signal because it can read near 100% at a small batch size. New replicas load weights slowly, so I would keep a warm margin.

## If it becomes a design question

1. Ask for the model, the prompt and output lengths, the request rate, the latency targets and the tenant isolation rules.
2. Compute weight memory, cache per token and active requests, as in sections 6, 9 and 20.
3. Draw a gateway with authentication and rate limits, then a router that knows prefixes and load, then vLLM replicas, then metrics.
4. Explain overload. The gateway caps the queue, rejects early with a retry hint and cancels the work of clients that disconnect.
5. Explain failure. A replica that dies loses its cache, so the router resends the request, and streamed text needs a clear retry rule.
6. Explain rollout. Test quality offline, send a small share of traffic to the new version, and compare latency and quality before you widen it.

## Honest answer about experience

Add details of your own vLLM runs only if you can name the model, the hardware and the measured result.

## Rapid-fire

1. **Which phase does TTFT mostly reflect?** It reflects queue time plus prefill time.
2. **Which resource usually limits decode at a small batch size?** Memory bandwidth limits it.
3. **What does the KV cache store?** It stores the key and value vectors of past tokens for every layer.
4. **Why are queries not cached?** Only the newest token's query is needed, and it is used once.
5. **Does GQA reduce query heads?** It does not. It reduces key and value heads.
6. **How large is the reference cache per token?** It is 128 KiB at 16 bits.
7. **What is the internal waste of a 16-token block?** It is at most 15 token slots per sequence.
8. **What idea from operating systems does PagedAttention use?** It uses paging with a block table.
9. **At what level does continuous batching schedule?** It schedules at every model step.
10. **What does `gpu_memory_utilization` control?** It sets the share of GPU memory that the engine may use for weights, overhead and cache.
11. **What does `max_num_seqs` control?** It caps the sequences that run in one step.
12. **What does `max_num_batched_tokens` control?** It caps the tokens processed in one step.
13. **Why lower `max_model_len`?** It rejects very long requests and limits the worst-case cache of each request.
14. **Can prefix caching reuse a half-filled block?** The standard scheme shares only full blocks.
15. **What must still run after a full prefix hit?** The engine must recompute at least the last token to get its logits.
16. **Does speculative decoding change quality?** The exact rejection rule keeps the target distribution, apart from numerical effects.
17. **When does speculation help most?** It helps at low load with a high acceptance rate.
18. **How can one server handle many LoRA adapters?** It keeps one base model and applies the right adapter to each request in the batch.
19. **Why does a MoE model need so much memory?** All experts must be loaded, even though each token uses only a few.
20. **Tensor or pipeline parallelism inside one node?** Tensor parallelism is the usual choice because the links are fast.
21. **What does weight tying mean?** The embedding and the output layer share one matrix.
22. **Why use pre-norm?** It leaves a direct residual path, so deep stacks train more stably.
23. **What does a wrong chat template cause?** It causes poor output without an error, because the model sees an unfamiliar format.
24. **How does vLLM compare with TensorRT-LLM?** vLLM is flexible and supports many models quickly, while TensorRT-LLM is tuned for NVIDIA hardware. Benchmark both on the real workload.
25. **What is SGLang known for?** It is known for reusing prefixes through a radix tree and for fast structured output.

## Common mistakes

- Candidates say that the KV cache makes attention constant time. Each step still reads all cached tokens.
- Candidates say that PagedAttention is a faster attention formula. It is a memory layout.
- Candidates quote a throughput number without the model, GPU, prompt length, output length and concurrency.
- Candidates mix GB and GiB. The reference weights are 16.06 GB or 14.96 GiB.
- Candidates report only average latency. Give p50 and p99 for both TTFT and time between tokens.
