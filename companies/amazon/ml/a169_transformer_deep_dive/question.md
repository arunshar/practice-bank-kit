# a169: Transformer and attention deep dive

- **Kind:** ml-fundamentals
- **Topic:** attention and Transformers
- **Roles:** Research Scientist or Applied Scientist, and Machine Learning Engineer
- **Level:** The level is not fixed. One reported version is a senior Applied Scientist phone screen.
- **Round:** phone screen, onsite research round or onsite deep dive, in a 60 minute slot
- **Reported month:** Aug 2026 and Sep 2026 (last asked 28 Sep 2026)
- **Mentions:** 8 related reports, with a high frequency badge
- **Difficulty:** medium
- **Source:** a reported Amazon interview (Aug 2026, Sep 2026)

## Problem

The interviewer spends the round on the Transformer, from the attention equation up to serving and training systems. You answer aloud and write the key formulas on a board. Prepare to do each of these tasks:

1. **Attention math:** Derive $\mathrm{softmax}(QK^\top/\sqrt{d_k})\,V$ from the idea of a soft lookup. Justify the scale factor and the softmax.
2. **Encoder and decoder:** Say what each stack does, which masks each one needs, and when one stack alone is enough.
3. **Multiple heads:** Say why the model splits attention into heads, count the parameters, and discuss how large each head should be.
4. **Modern systems:** Explain the KV cache at inference, the memory-saving method in Flash Attention, and the RoPE position formula.
5. **Head sharing:** Compare multi-head attention (MHA), multi-query attention (MQA) and grouped-query attention (GQA). Explain why sharing keys and values helps at inference.
6. **Model families:** Name encoder-only and decoder-only families and say which tasks suit each one.
7. **Training choices:** Compare optimizers and describe the main ways to train across many devices.

## Examples

These are the reported prompts, restated:

| # | Prompt | Concept in `answer.md` |
|---|---|---|
| 1 | Describe the whole architecture. When is an encoder alone or a decoder alone the right choice? | 1, 5 |
| 2 | What is the reason for the $\sqrt{d_k}$ divisor? | 3 |
| 3 | Put the RoPE equation on the board. | 8 |
| 4 | How do Adam and AdamW differ, and when would you move to SGD with momentum? | 13 |
| 5 | What does distributed training mean? When is data, tensor or pipeline parallelism the best fit? | 14 |
| 6 | How do MHA, MQA and GQA differ? | 10 |
| 7 | Which models in use today are encoder-only, and which are decoder-only? | 5 |

The suggested practice tensor has shape `(B=2, H=4, T=16, D=8)`. Here `B` is the batch size, `H` is the number of heads, `T` is the sequence length and `D` is the size of one head.

## Constraints

- The slot lasts 60 minutes. Some Applied Scientist screens also spend part of it on Leadership Principles or a coding warm-up.
- Several loops want exact formulas for scaled attention and the RoPE rotation. A description in words is not enough.
- A correct coding warm-up does not make up for weak attention answers on an Applied Scientist screen.
- The practice target is to write attention and one Transformer block in plain PyTorch in under 15 minutes, without `nn.MultiheadAttention`.
- Interviewers usually move from theory to your own projects, so each concept needs a true story of about 30 seconds.

## Variants

- **Senior Applied Scientist phone screen:** Define self-attention and contrast it with cross-attention. Explain why a Transformer needs position information. List the ways to decode text from a language model.
- **Coding ladder:** Work through five steps in order.
  1. Write the attention formula and justify the scale factor.
  2. Implement scaled dot-product attention on the `(2, 4, 16, 8)` tensor.
  3. Add a causal mask and check that position `t` sees only positions `0` to `t`.
  4. Extend it to multiple heads with `view` and `transpose`.
  5. Add a small KV cache loop and check that step `t` equals the full forward pass at position `t`.
- **Scaling map:** Match each scaling problem to its remedy. The problems are memory at long context, KV memory at inference, generalization to new positions, and training throughput.

## Follow-ups

1. How did you handle masking in the multi-turn agent that you built?
2. What happens when the context grows past the position range used in training?
3. Which project of yours met each scaling problem, and what did you do about it?

## Assumptions

- **Notation:** $T$ is the sequence length, $d$ is the model width, $h$ is the number of heads, $g$ is the number of key and value heads, and $d_k = d/h$ is the size of one head. Data vectors are rows of $Q$, $K$ and $V$.
- **Mask convention:** `True` means that attention is allowed. The report writes the same rule as `mask == 0` positions being filled with negative infinity.
- **Block type:** The default is a pre-norm decoder block, because most current language models use it. The 2017 design used post-norm.
- **RoPE base:** The base is 10000, as in the original method. Some models use a larger base.
- **Parameter counts:** The counts ignore bias terms and include the output projection.
- **Same-result claim for Flash Attention:** The output is the same in exact arithmetic. Floating-point results can differ slightly because the order of operations changes.
- **DP, TP and PP:** These mean data, tensor and pipeline parallelism.
- **Model names:** The examples cover well-known families as of late 2026 knowledge. Refresh them before an interview, because this list goes out of date.
- **Code:** The code task is practice, so this entry has no graded tests. The bank covers graded attention code in a058 and a092.
