# a169: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks.

**Notation:** $T$ is the sequence length, $d$ is the model width, $h$ is the number of heads, $g$ is the number of key and value heads, $d_k = d/h$ is the head size and $L$ is the number of layers.

## Plan for the 60 minutes

1. Draw one block and name the tensor shapes.
2. Write the attention formula, then justify the softmax and the scale factor.
3. Add masks, heads and positions, in that order.
4. Move to inference (KV cache, GQA) and then to training (Flash Attention, optimizers, parallelism).
5. Attach one true project fact to each part.

## 1. The whole architecture

**One breath:** A Transformer turns tokens into vectors, adds position information, and passes them through $L$ identical blocks. Each block mixes information across positions with attention, then transforms each position alone with a feed-forward network. Residual connections and normalization keep deep stacks trainable.

**Math:** A pre-norm block computes

$$
x' = x + \mathrm{Attn}(\mathrm{LN}(x)), \qquad y = x' + \mathrm{FFN}(\mathrm{LN}(x')).
$$

With a feed-forward width of $4d$, one block has about $4d^2$ attention weights and $8d^2$ feed-forward weights, so the total is about $12d^2$.

**Intuition:** Attention lets positions exchange information. The feed-forward network then processes what each position has collected.

**Next follow-up:** Why do current models prefer pre-norm to post-norm?

**Answer:** Pre-norm leaves an identity path from the last layer to the first, so gradients pass through many layers without repeated normalization. Post-norm often needs careful learning rate warmup in deep models. Pre-norm needs one extra normalization at the end of the stack.

## 2. Scaled dot-product attention from first principles

**One breath:** Attention is a soft dictionary lookup. Each query scores every key with a dot product, softmax turns the scores into weights, and the output is the weighted average of the values.

**Math:** Start with $Q = XW_Q$, $K = XW_K$ and $V = XW_V$. For one query $q$ with scores $s_j = q \cdot k_j$, choose the weights that favor high scores but keep some spread:

$$
\max_{p}\ \sum_j p_j s_j + \tau H(p) \quad \text{subject to} \quad \sum_j p_j = 1, \qquad H(p) = -\sum_j p_j \log p_j.
$$

The Lagrange condition is $s_j - \tau(\log p_j + 1) - \lambda = 0$, which gives

$$
p_j = \frac{e^{s_j/\tau}}{\sum_l e^{s_l/\tau}}.
$$

Setting $\tau = \sqrt{d_k}$ and stacking all queries gives

$$
\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V.
$$

The softmax runs over the key axis, so each row sums to 1.

**Why softmax:** The weights are positive, they sum to 1, and they are differentiable everywhere. The largest scores dominate, and adding a constant to every score changes nothing. A masked score of $-\infty$ gives a weight of exactly 0.

**Intuition:** The query says what a position is looking for. The key says what a position offers, and the value is the content that it hands over.

**Next follow-up:** What does attention cost?

**Answer:** Time is $O(T^2 d)$. A direct implementation stores $O(hT^2)$ attention weights. The $T^2$ term dominates at long context.

## 3. Why divide by the square root of $d_k$

**One breath:** The variance of a dot product grows linearly with $d_k$. Large scores push the softmax toward a one-hot output, where its gradient is close to zero. Dividing by $\sqrt{d_k}$ brings the variance back to 1.

**Math:** Let the entries of $q$ and $k$ be independent with mean 0 and variance 1. Each product $q_i k_i$ has mean 0 and variance 1, so

$$
\mathrm{Var}(q \cdot k) = \sum_{i=1}^{d_k} \mathrm{Var}(q_i k_i) = d_k, \qquad \mathrm{Var}\!\left(\frac{q \cdot k}{\sqrt{d_k}}\right) = 1.
$$

The softmax Jacobian is

$$
\frac{\partial p_i}{\partial s_j} = p_i(\delta_{ij} - p_j).
$$

Every entry goes to 0 when $p$ approaches a one-hot vector.

**Numeric check:** A local simulation drew 20,000 random queries with 16 keys each in PyTorch. The last two columns average over the queries, and a rerun changes only the last digits.

| $d_k$ | Scores | Variance | Largest weight | Jacobian trace |
|---|---|---|---|---|
| 8 | raw | 8.02 | 0.563 | 0.571 |
| 64 | raw | 63.87 | 0.846 | 0.218 |
| 512 | raw | 512.59 | 0.945 | 0.078 |
| 512 | scaled | 1.00 | 0.247 | 0.867 |

**Intuition:** The divisor is a temperature that keeps the starting attention pattern soft enough to learn from.

**Next follow-up:** Why not divide by $d_k$?

**Answer:** The variance would become $1/d_k$. The scores would be nearly equal, and attention would start as a plain average. The independence assumption holds only near initialization. After training, the model can learn larger scores when it needs sharp attention.

## 4. Self-attention and cross-attention

**One breath:** In self-attention, the queries, keys and values all come from the same sequence. In cross-attention, the queries come from one sequence and the keys and values come from another.

**Math:** With decoder states $Y \in \mathbb{R}^{T_y \times d}$ and encoder states $X \in \mathbb{R}^{T_x \times d}$,

$$
\text{self: } Q=YW_Q,\ K=YW_K,\ V=YW_V \qquad \text{cross: } Q=YW_Q,\ K=XW_K,\ V=XW_V.
$$

The cross-attention weight matrix has shape $T_y \times T_x$, so it need not be square.

**Intuition:** Self-attention lets a sentence read itself. Cross-attention lets the output read the input.

**Next follow-up:** Which mask does cross-attention need, and how is it cached?

**Answer:** It needs only the source padding mask, because the whole source is already known. The encoder keys and values are computed once and reused at every decoding step.

## 5. Encoder, decoder and model families

**One breath:** An encoder reads the whole input in both directions and returns a representation. A decoder reads only the past and generates one token at a time. I use both when a separate input must be turned into a separate output.

| Design | Self-attention | Usual training goal | Good fit | Families |
|---|---|---|---|---|
| Encoder-only | Bidirectional | Masked tokens | Classification, tagging, embeddings, reranking | BERT, RoBERTa, DeBERTa, ModernBERT |
| Decoder-only | Causal | Next token | Generation, chat, code, in-context learning | GPT, Llama, Mistral, Qwen, DeepSeek |
| Encoder-decoder | Bidirectional, then causal plus cross-attention | Sequence to sequence | Translation, summarization, speech to text | T5, BART, Whisper |

**Math:** The encoder models a masked token from both sides, and the decoder factorizes the joint probability:

$$
\text{encoder: } p(x_i \mid x_{\setminus i}) \qquad \text{decoder: } p(x_{1:T}) = \prod_{t=1}^{T} p(x_t \mid x_{<t}).
$$

**Intuition:** An encoder can use the end of a sentence to understand its start. A decoder cannot, because the end does not exist yet during generation.

**Next follow-up:** Why did decoder-only models become the default for language models?

**Answer:** One next-token objective trains on every position of unlabeled text. Prompting turns most tasks into generation, and the KV cache makes serving simple. An encoder is still the cheaper choice for a high-volume classifier or retriever, because it needs one forward pass and can be small.

## 6. Masks

**One breath:** A mask sets forbidden scores to $-\infty$ before the softmax, so their weights become exactly 0. The causal mask hides the future, and the padding mask hides filler tokens along the key axis.

**Math:**

$$
A = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}} + M\right), \qquad M_{ij} = \begin{cases} 0 & j \le i \text{ and } j \text{ is a real token} \\ -\infty & \text{otherwise.} \end{cases}
$$

The condition $j \le i$ includes the diagonal, so each position attends to itself. A strict $j < i$ is the most common mask bug. It also leaves row 0 with no allowed key, and the softmax then returns NaN.

| Location | Causal mask | Padding mask |
|---|---|---|
| Encoder self-attention | No | Source |
| Decoder self-attention | Yes | Target |
| Cross-attention | No | Source |

**Intuition:** Training scores every position in parallel. Without the causal mask, position $t$ could copy the answer at $t+1$.

**Next follow-up:** Why not set the weights to zero after the softmax?

**Answer:** The remaining weights would no longer sum to 1. The hidden tokens would also have changed the denominator, so information about the future would still leak.

**Second follow-up:** What changes when several documents share one packed training sequence?

**Answer:** The causal mask becomes block-diagonal, so a document cannot attend to its neighbor. Position indices usually restart for each document as well.

## 7. Multiple heads

**One breath:** One head produces one weighted average per query, so different relations get blended. Several heads run separate attention patterns in smaller subspaces at the same total parameter count.

**Math:**

$$
\mathrm{head}_i = \mathrm{Attention}(XW_Q^{(i)}, XW_K^{(i)}, XW_V^{(i)}), \qquad \mathrm{MHA}(X) = \mathrm{Concat}(\mathrm{head}_1,\dots,\mathrm{head}_h)\,W_O.
$$

With $d_k = d/h$, the parameter count does not depend on $h$:

$$
3 \cdot h \cdot d \cdot \frac{d}{h} + d^2 = 4d^2.
$$

For $d = 32$, both one head and four heads give 4,096 weights.

**Head size trade-off:** The score matrix $Q_iK_i^\top$ has rank at most $d_k$. Very small heads can express only simple patterns. A few very large heads give fewer separate patterns. The multiply count stays about the same, but a direct implementation stores $hT^2$ weights, so more heads need more memory for the attention map.

**Intuition:** One head might track the previous token while another links a pronoun to its noun. A single softmax would have to average the two patterns.

**Next follow-up:** Are all heads useful?

**Answer:** No. Published pruning studies removed many heads after training with a small loss in quality. Heads still help during training, and their redundancy is one reason that sharing key and value heads works.

## 8. Position information and RoPE

**One breath:** Attention alone ignores order, because permuting the inputs only permutes the outputs. RoPE fixes this by rotating each query and key by an angle proportional to its position, so their dot product carries the relative offset.

**Why position is needed:** For any permutation matrix $P$ and unmasked self-attention,

$$
\mathrm{Attn}(PX) = P\,\mathrm{Attn}(X).
$$

A causal mask breaks this symmetry in part, but the model still gets only a weak position signal.

**RoPE formula:** Split a head vector into $d_k/2$ pairs. At position $m$, pair $i$ turns by the angle $m\theta_i$:

$$
\begin{pmatrix} x_1' \\ x_2' \end{pmatrix} =
\begin{pmatrix} \cos m\theta_i & -\sin m\theta_i \\ \sin m\theta_i & \cos m\theta_i \end{pmatrix}
\begin{pmatrix} x_1 \\ x_2 \end{pmatrix}, \qquad \theta_i = 10000^{-2(i-1)/d_k},\quad i = 1,\dots,d_k/2.
$$

**Proof of the relative property:** Rotations satisfy $R_m^\top R_n = R_{n-m}$, so

$$
(R_m q)^\top (R_n k) = q^\top R_m^\top R_n k = q^\top R_{n-m}\, k.
$$

For fixed content vectors $q$ and $k$, only the offset $n-m$ matters. The rotation also keeps the vector length, so it does not change the score scale.

**Intuition:** Each pair is a clock hand. Fast hands encode short distances and slow hands encode long ones.

**Next follow-up:** Why rotate queries and keys but not values?

**Answer:** Position should affect who attends to whom, and the scores decide that. Leaving the values alone keeps position out of the content that gets averaged.

**Comparison:**

| Method | Where it acts | Behavior past the trained range |
|---|---|---|
| Learned absolute | Added to embeddings | No vector exists for new positions |
| Sinusoidal | Added to embeddings | It is defined, but quality usually falls |
| RoPE | Rotates $q$ and $k$ in every layer | It is defined, but quality falls without scaling |
| ALiBi | Subtracts $m_h\,(i-j)$ from the score for $j \le i$ | It was designed to extrapolate and favors nearby tokens |

## 9. KV cache

**One breath:** Past keys and values do not change during causal decoding, so I store them. Each step computes the query, key and value of only the new token, appends the key and value, and attends over the cache.

**Math:** At step $t$,

$$
K_{0:t} = [K_{0:t-1};\,k_t], \qquad V_{0:t} = [V_{0:t-1};\,v_t], \qquad o_t = \mathrm{softmax}\!\left(\frac{q_t K_{0:t}^\top}{\sqrt{d_k}}\right)V_{0:t}.
$$

Attention work for step $t$ falls from $O(t^2 d)$ to $O(td)$. The cost is memory:

$$
\text{bytes} = 2 \cdot L \cdot B \cdot T \cdot g \cdot d_k \cdot (\text{bytes per number}).
$$

**Worked example:** Take $L=32$, 32 heads of size 128, $T=8192$, $B=1$ and 2 bytes per number. MHA needs 4 GiB for one request, GQA with 8 groups needs 1 GiB, and MQA needs 0.125 GiB.

**Intuition:** The model keeps its notes on earlier tokens and does not reread them.

**Next follow-up:** Does the cache remove the memory problem?

**Answer:** No. The cache saves compute and creates the memory problem. GQA, quantized caches, sliding windows and paged allocation then reduce that memory. Paged allocation, as in vLLM, stores the cache in fixed-size blocks and cuts wasted space.

**Second follow-up:** What bugs appear in a cache loop?

**Answer:** The usual bug restarts positions at 0 for each new token, which breaks RoPE. Another bug builds a square mask for the new tokens only, when its shape must be new tokens by total tokens. A good test compares every step with the full forward pass.

## 10. MHA, MQA and GQA

**One breath:** All three keep $h$ query heads. MHA has $h$ key and value heads, MQA has one, and GQA has $g$ groups between those limits. Sharing shrinks the KV cache by $h/g$, which allows larger batches and faster decoding.

| Method | KV heads | Attention weights | Relative cache | Example families |
|---|---|---|---|---|
| MHA | $h$ | $4d^2$ | 1 | Llama 2 7B |
| GQA | $g$ | $2d^2(1 + g/h)$ | $g/h$ | Llama 3, Mistral 7B |
| MQA | 1 | $2d^2(1 + 1/h)$ | $1/h$ | PaLM, Falcon 7B |

**Why it helps inference:** Decoding one token does little arithmetic but must read the whole cache from memory. Memory bandwidth is therefore the usual limit. A smaller cache means fewer bytes read per token and more requests per GPU.

**Intuition:** Many readers can ask different questions of the same set of notes.

**Next follow-up:** Does sharing make training much faster?

**Answer:** No. The number of query heads and the $T \times T$ score work stay the same, so training gains are small. MQA can lose some quality, and GQA recovers most of it with a few groups. An MHA checkpoint can be converted by averaging the key and value heads in each group and then training a little more.

## 11. Flash Attention

**One breath:** Flash Attention computes exact attention in blocks that fit in fast on-chip SRAM. It keeps a running softmax for each query, never writes the $T \times T$ matrix to GPU memory, and recomputes the needed blocks in the backward pass.

**Math:** For one query, keep the running maximum $m$, the scaled denominator $\ell$ and the scaled output sum $o$. For a new block with scores $s_j$ and values $v_j$,

$$
m' = \max(m, \max_j s_j), \qquad \ell' = e^{m-m'}\ell + \sum_j e^{s_j - m'}, \qquad o' = e^{m-m'}o + \sum_j e^{s_j - m'} v_j.
$$

After the last block, the attention output is $o/\ell$.

**Cost:** The extra memory is $O(T)$ and not $O(T^2)$. The arithmetic is still $O(T^2 d)$. The reported speedup is about 2 to 4 times, and it comes from fewer slow memory reads and writes.

**Intuition:** Moving the big matrix costs more than computing it. The method computes a small tile, uses it and discards it.

**Next follow-up:** Is it an approximation, and how do I call it?

**Answer:** It is exact up to floating-point rounding, unlike sparse or linear attention. In PyTorch, `F.scaled_dot_product_attention` can choose a Flash kernel when the hardware, data type and mask allow it.

## 12. The scaling map

**One breath:** Each method solves a different problem, so I name the problem before I name the method.

| Problem | Method | What stays unsolved |
|---|---|---|
| Attention memory at long context | Flash Attention | Compute is still quadratic in $T$ |
| Repeated work in decoding | KV cache | The cache uses memory |
| KV memory at inference | MQA, GQA, paging, quantization | Memory still grows linearly with $T$ |
| New position range | RoPE with scaling, ALiBi | Quality must be tested at the new length |
| Training throughput | Data parallelism first, then tensor or sequence parallelism when the model or context does not fit | Communication limits the gain |

**Difference from the report:** The report lists the KV cache next to MQA and GQA as a remedy for KV memory at inference. The cache is what uses that memory, so name only MQA, GQA, paging and quantization as the remedies.

**Next follow-up:** A model runs out of memory at 32,000 tokens. What do you check first?

**Answer:** I ask whether it fails in training or in serving. In training, I check for a stored attention matrix, then turn on Flash Attention and activation checkpointing. In serving, I compute the KV cache size from the formula in section 9, then lower the batch size or use GQA, paging or a quantized cache.

## 13. Adam, AdamW and SGD with momentum

**One breath:** Adam scales each step by running estimates of the gradient mean and squared gradient. AdamW applies weight decay directly to the weights, so the adaptive scaling does not distort it. I use AdamW for Transformers and consider SGD with momentum for convolutional vision models.

**Math:**

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1)g_t, \qquad v_t = \beta_2 v_{t-1} + (1-\beta_2)g_t^2, \qquad \hat m_t = \frac{m_t}{1-\beta_1^t}, \qquad \hat v_t = \frac{v_t}{1-\beta_2^t}.
$$

$$
\text{Adam with L2: } g_t = \nabla f(w_{t-1}) + \lambda w_{t-1}, \qquad w_t = w_{t-1} - \eta\,\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}.
$$

$$
\text{AdamW: } g_t = \nabla f(w_{t-1}), \qquad w_t = w_{t-1} - \eta\,\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon} - \eta\lambda w_{t-1}.
$$

$$
\text{SGD with momentum: } u_t = \mu u_{t-1} + g_t, \qquad w_t = w_{t-1} - \eta u_t.
$$

**Intuition:** With L2 inside Adam, a weight with large gradients gets a large divisor and therefore little decay. AdamW shrinks every weight at the same rate.

**Next follow-up:** When would you switch to SGD with momentum?

**Answer:** I would try it for a well-tuned convolutional network, where it often generalizes as well or better. It also stores one buffer per weight, where Adam stores two. I would keep AdamW for Transformers, because their gradient scales vary across layers and their gradient noise has heavy tails.

**Second follow-up:** Why does Adam need bias correction?

**Answer:** Both averages start at 0, so early estimates are too small. Dividing by $1-\beta^t$ removes that bias.

## 14. Distributed training

**One breath:** Distributed training splits the work across devices. Data parallelism splits the batch, tensor parallelism splits each matrix, and pipeline parallelism splits the layers. I start with data parallelism and add the others only when the model does not fit.

| Strategy | What is split | Best fit | Main cost |
|---|---|---|---|
| Data (DP, DDP) | Batch | The model fits on one GPU | Gradient all-reduce at each step |
| Sharded data (FSDP, ZeRO) | Batch, plus weights, gradients and optimizer state | The model state does not fit on one GPU | Weights are gathered for each layer |
| Tensor (TP) | Matrices inside a layer | Very wide layers with fast links inside one node | Communication in every layer |
| Pipeline (PP) | Groups of layers | Deep models across nodes with slower links | Idle time and micro-batch tuning |
| Sequence (SP) | Token positions | Very long context | Attention must exchange data across devices |

**Math:** Data parallelism over $N$ workers averages gradients, $g = \frac{1}{N}\sum_{n=1}^{N} g_n$. This equals the large-batch gradient when the shards have equal size. A pipeline with $P$ equal stages and $M$ micro-batches is idle for a fraction

$$
\frac{P-1}{M+P-1}.
$$

Mixed-precision Adam needs about 16 bytes per weight (2 for the weight, 2 for the gradient, 4 for the 32-bit copy and 8 for the two moments). A model with 7 billion weights therefore needs about 112 GB before activations.

**Intuition:** Data parallelism hires more workers for the same job. Tensor parallelism shares one task among them, and pipeline parallelism builds an assembly line.

**Next follow-up:** How do you combine them for a very large model?

**Answer:** I use tensor parallelism inside a node, where links are fastest. I use pipeline parallelism across nodes and data parallelism over the remaining copies.

## 15. Ways to decode

**One breath:** Decoding turns next-token probabilities into text. Greedy and beam search look for likely text, while temperature, top-k and top-p sampling trade likelihood for variety.

| Method | Rule | Good fit |
|---|---|---|
| Greedy | Take the most likely token | Short factual answers |
| Beam search | Keep the $b$ best partial sequences | Translation and speech |
| Temperature | Sample from $\mathrm{softmax}(z/\tau)$ | A control on randomness |
| Top-k | Sample from the $k$ most likely tokens | Simple open-ended text |
| Top-p | Sample from the smallest set whose probability reaches $p$ | General chat |
| Constrained | Block tokens that break a grammar or schema | JSON and tool calls |
| Speculative | A small model drafts and the large model verifies | Lower latency |

**Math:** Beam search ranks sequences by log probability with a length correction:

$$
\mathrm{score}(y) = \frac{1}{|y|^{\alpha}} \sum_{t} \log p(y_t \mid y_{<t}, x).
$$

**Intuition:** Top-p adapts to the model's confidence. It keeps few tokens when the model is sure and many when it is not.

**Next follow-up:** Does speculative decoding change the output?

**Answer:** No, the output distribution stays that of the large model. A draft token $x$ is accepted with probability $\min(1, p(x)/q(x))$, where $p$ is the large model and $q$ is the draft model. A rejected token is redrawn from the normalized positive part of $p-q$.

## 16. Follow-up: masking in a multi-turn agent

**One breath:** Four different things are called masking here, so I separate them: the causal mask, the padding mask, the training loss mask and the choice of what enters the context.

- **Causal mask:** The whole conversation is one sequence, so the ordinary causal mask covers every turn.
- **Padding mask:** Batched generation usually pads on the left, so the last position of every row is a real token.
- **Loss mask:** Fine-tuning should score only the assistant tokens. User text and tool outputs stay visible as context but do not count in the loss:

$$
\mathcal{L} = -\frac{\sum_t w_t \log p(x_t \mid x_{<t})}{\sum_t w_t}, \qquad w_t = 1 \text{ only for assistant tokens.}
$$

- **Context selection:** An application that calls a hosted model cannot set the attention mask. It controls only which messages it sends.

**Next follow-up:** Can a mask stop prompt injection from a tool output?

**Answer:** No. The model must read the tool output to use it, so the mask cannot hide it. The defense belongs outside the model, through limited tool permissions, output validation and human approval for risky actions.

## 17. Follow-up: context longer than the trained position range

**One breath:** The result depends on the position method. Learned positions fail outright, while RoPE still computes a value but meets rotation angles that it never saw, so quality drops.

**Math:** Position interpolation maps a longer range back into the trained one. For a trained length $T_0$ and a new length $T_1 > T_0$,

$$
m \rightarrow m \cdot \frac{T_0}{T_1}.
$$

This keeps every angle inside the trained range but makes neighbors harder to tell apart. NTK-aware scaling raises the RoPE base, so slow pairs stretch more than fast pairs. YaRN treats the frequency bands differently and also adjusts the attention temperature.

**Practical order of fixes:**

1. Count tokens and reject or trim the input before the limit, so nothing is lost silently.
2. Keep the system message and recent turns, and summarize older turns.
3. Move old facts to storage and retrieve them when needed.
4. Use a model trained for the length, or apply RoPE scaling with some fine-tuning.
5. Test at the target length with facts placed at the start, middle and end.

**Intuition:** The slow clock hands have never turned that far, so the model cannot read them reliably.

**Next follow-up:** Does a model with a long limit use all of its context well?

**Answer:** Not always. Studies found weaker recall for facts in the middle of a long context. Cache memory and prompt processing cost also grow, so retrieval can still be the better design.

## 18. Code drill

This program covers the reported ladder in one file. It ran locally with PyTorch 2.12.1 and printed `all checks passed`. The checks compare the attention function with the PyTorch built-in, confirm that future edits cannot change earlier outputs, and match the cached loop to the full forward pass for MHA, GQA and MQA.

```python
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

def attention(q, k, v, mask=None):
    """q: (B, H, Tq, D), k and v: (B, H, Tk, D). mask is True where attention is allowed."""
    scores = q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))   # (B, H, Tq, Tk)
    if mask is not None:
        scores = scores.masked_fill(~mask, float("-inf"))
    return scores.softmax(dim=-1) @ v                          # (B, H, Tq, D)

def rope(x, pos, base=10000.0):
    """Rotate each pair (x1, x2) of x: (B, H, T, D) by pos * theta_i."""
    d = x.size(-1)                                             # d must be even
    theta = base ** (-torch.arange(0, d, 2, dtype=x.dtype) / d)
    ang = pos.to(x.dtype)[:, None] * theta[None, :]            # (T, D/2)
    x1, x2 = x[..., 0::2], x[..., 1::2]
    out = torch.stack((x1 * ang.cos() - x2 * ang.sin(),
                       x1 * ang.sin() + x2 * ang.cos()), dim=-1)
    return out.flatten(-2)

class SelfAttention(nn.Module):
    """n_kv = n_heads gives MHA, n_kv = 1 gives MQA, and a value between them gives GQA."""

    def __init__(self, d_model, n_heads, n_kv=None):
        super().__init__()
        self.h, self.g = n_heads, n_kv or n_heads
        assert d_model % n_heads == 0 and n_heads % self.g == 0
        self.d = d_model // n_heads
        self.wq = nn.Linear(d_model, self.h * self.d, bias=False)
        self.wk = nn.Linear(d_model, self.g * self.d, bias=False)
        self.wv = nn.Linear(d_model, self.g * self.d, bias=False)
        self.wo = nn.Linear(d_model, d_model, bias=False)

    def forward(self, x, cache=None):
        B, T, _ = x.shape
        past = 0 if cache is None else cache[0].size(2)
        q = self.wq(x).view(B, T, self.h, self.d).transpose(1, 2)
        k = self.wk(x).view(B, T, self.g, self.d).transpose(1, 2)
        v = self.wv(x).view(B, T, self.g, self.d).transpose(1, 2)
        pos = torch.arange(past, past + T)                     # absolute positions, not 0..T-1
        q, k = rope(q, pos), rope(k, pos)
        if cache is not None:
            k = torch.cat((cache[0], k), dim=2)
            v = torch.cat((cache[1], v), dim=2)
        new_cache = (k, v)                                     # stored with g heads, before repeating
        r = self.h // self.g
        k, v = k.repeat_interleave(r, dim=1), v.repeat_interleave(r, dim=1)
        total = past + T
        mask = torch.ones(total, total, dtype=torch.bool).tril()[past:]   # (T, total)
        y = attention(q, k, v, mask)
        return self.wo(y.transpose(1, 2).reshape(B, T, -1)), new_cache

class Block(nn.Module):
    """Pre-norm decoder block."""

    def __init__(self, d_model, n_heads, n_kv=None):
        super().__init__()
        self.n1, self.n2 = nn.LayerNorm(d_model), nn.LayerNorm(d_model)
        self.attn = SelfAttention(d_model, n_heads, n_kv)
        self.ffn = nn.Sequential(nn.Linear(d_model, 4 * d_model), nn.GELU(),
                                 nn.Linear(4 * d_model, d_model))

    def forward(self, x, cache=None):
        a, cache = self.attn(self.n1(x), cache)
        x = x + a
        return x + self.ffn(self.n2(x)), cache

if __name__ == "__main__":
    torch.manual_seed(0)
    torch.set_default_dtype(torch.float64)
    q, k, v = (torch.randn(2, 4, 16, 8) for _ in range(3))
    tril = torch.ones(16, 16, dtype=torch.bool).tril()
    assert torch.allclose(attention(q, k, v, tril),
                          F.scaled_dot_product_attention(q, k, v, attn_mask=tril))
    x = torch.randn(2, 16, 32)
    for n_kv in (4, 2, 1):                                     # MHA, GQA, MQA
        block = Block(32, 4, n_kv)
        full, _ = block(x)
        changed = x.clone()
        changed[:, 10:] += 1.0                                 # edit only the future
        assert torch.allclose(block(changed)[0][:, :10], full[:, :10])
        cache, steps = None, []
        for t in range(16):
            y, cache = block(x[:, t:t + 1], cache)
            steps.append(y)
        assert torch.allclose(torch.cat(steps, dim=1), full)
        assert cache[0].shape == (2, n_kv, 16, 8)
    print("all checks passed")
```

**Order for 15 minutes:** Write `attention` first, then the causal mask, then the head split. Add the block next. Add RoPE, the cache and head sharing only if time remains.

**Points to say aloud:**

- `transpose` comes after `view`, because a direct `view` to `(B, H, T, D)` would mix tokens with heads.
- The output needs `reshape`, or `contiguous` followed by `view`, because the transposed tensor is not contiguous.
- The cache stores $g$ heads and repeats them only when computing scores. Storing the repeated heads would waste the GQA saving.

## 20. Rapid fire

1. **What is the shape of the attention weights?** They have shape $(B, h, T_q, T_k)$, and each row over $T_k$ sums to 1.
2. **Over which axis does the softmax run?** It runs over the keys, which are the last axis.
3. **Does the parameter count of attention depend on sequence length?** No. Only learned position embeddings add weights that depend on length.
4. **What happens if every key in a row is masked?** The softmax returns NaN, so at least one key must stay allowed. Left padding with a causal mask causes this in the rows of the padding tokens, so let those rows attend to themselves and ignore their output.
5. **Why does the causal mask keep the diagonal?** Position $t$ predicts token $t+1$, so it may see token $t$.
6. **Why use dot products and not additive attention?** Dot products run as one fast matrix multiplication. Additive attention uses a small network for each pair.
7. **Why are $W_Q$ and $W_K$ separate?** A shared matrix would make the raw scores symmetric. Token $i$ would then score $j$ exactly as $j$ scores $i$.
8. **What does $W_O$ do?** It mixes the outputs of the heads back into one vector.
9. **Why LayerNorm and not BatchNorm?** LayerNorm works on each token alone, so it does not depend on batch size or padding.
10. **What is RMSNorm?** It divides by the root mean square and skips the mean subtraction, which makes it slightly cheaper.
11. **What is SwiGLU?** It is a gated feed-forward layer, $W_2(\mathrm{SiLU}(W_1x) \odot W_3x)$, used in Llama models.
12. **Does RoPE add parameters?** No. The angles are fixed by the base and the position.
13. **Does the KV cache change the output?** No. It matches the full forward pass up to rounding.
14. **Can an encoder use a KV cache while it reads the input?** No. A new token changes every earlier representation in a bidirectional model.
15. **Is Flash Attention linear in time?** No. Its extra memory is linear, but its time is still quadratic in $T$.
16. **What are prefill and decode?** Prefill processes the prompt in parallel and is limited by compute. Decode makes one token at a time and is usually limited by memory bandwidth.
17. **Which latency does each phase control?** Prefill drives the time to the first token, and decode drives the time per later token.
18. **What does weight tying mean?** The input embedding and the output layer share one matrix, which saves $|\text{vocab}| \cdot d$ weights.
19. **Why use learning rate warmup?** Early Adam statistics are noisy, and small first steps prevent unstable updates.
20. **Which weights usually skip weight decay?** Bias and normalization weights usually skip it.
21. **What is teacher forcing?** Training feeds the true previous tokens, so all positions are scored in one pass.
22. **How do you get a sentence vector from an encoder?** Use the first special token or the average over real tokens. The model should be trained for that use.
23. **What is prefix caching?** The server reuses the KV cache of a shared prompt start, such as a long system message.
24. **What is multi-head latent attention?** DeepSeek models store a small compressed vector per token and rebuild keys and values from it, which shrinks the cache.

## 21. Mistakes to avoid

- Do not say that $\sqrt{d_k}$ is only for numerical stability. Give the variance argument and the gradient argument.
- Do not say that heads add parameters. The gain comes from separate attention patterns.
- Do not call Flash Attention an approximation.
- Do not say that the KV cache saves memory. It spends memory to save compute.
- Do not say that RoPE handles any length for free.

**Related entries:** a058 covers cached grouped attention, a092 covers sigmoid and softmax attention, a170 covers classical machine learning breadth and optimizers, and a171 covers LoRA.
