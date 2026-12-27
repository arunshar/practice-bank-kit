# l076: Transformer complexity, KV cache, GQA and FlashAttention

**Metadata:** kind: ml-fundamentals | topic: attention and Transformers | roles: MLE | level: Staff AI Engineer | round: onsite AI modeling and fundamentals, 60 minutes | reported: Oct 2026 | difficulty: untagged | mentions: 1 | source: a reported LinkedIn interview (Oct 2026)

## Problem

This is a spoken fundamentals question. The interviewer wants you to work out what a Transformer costs at inference time and then explain how to make it cheaper. The report names four subjects: Transformer complexity, inference optimization, grouped-query attention (GQA) and FlashAttention.

Use a decoder-only model with dense self-attention and feed-forward layers. Answer five parts.

1. **Prefill cost:** Derive the leading time cost of one layer while the model reads the whole prompt. Then give the space needed if every attention matrix is written out in full.
2. **Decoding with a KV cache:** Say what must be computed to produce one more token when earlier keys and values are stored. Then say how the cache grows with the context.
3. **Serving goals:** Propose ways to lower time to first token, to lower the delay between tokens, and to raise throughput. Give the cost of each choice.
4. **GQA:** Explain it and place it relative to multi-head attention (MHA) and multi-query attention (MQA).
5. **FlashAttention:** Explain how it lowers traffic to GPU memory. Then say whether it changes the arithmetic complexity of standard attention.

## Examples

The report gave no examples. The practice configuration below was added for this bank, so that each formula can be turned into a number.

```text
layers n = 32        width d = 4096         query heads h = 32
head size d_h = 128  key/value heads = 8    bytes per element s = 2
context L = 8192     batch B = 1            feed-forward width = 4d
weights = 16 GB      GPU memory bandwidth = 2 TB/s (assumed)
sustained compute = 300 TFLOP/s (assumed)
```

Use it to compute four quantities:

- the bytes needed to store one layer's attention matrices
- the KV cache size per token and for the full context
- the approximate prefill time
- the lower bound on time per output token

## Constraints

- The symbols are batch size $B$, sequence length $L$, width $d$, query heads $h$, and head size $d_h = d/h$.
- The feed-forward width is of order $d$.
- Attention is dense. Sparse and approximate attention are outside the main question.
- This model setup came with the source's write-up. The candidate's report did not state any configuration, so ask the interviewer for one.
- The round is spoken. Expect to derive formulas aloud or on a shared page, and no code was reported.

## Variants

The sources show no variants. The same round also covered other standard ML concepts, which are in l074 (ml_fundamentals_oral).

## Follow-ups

**Reported:** The candidate had not prepared these subjects well, and the interviewer then moved to questions about the candidate's resume. The report recommends more preparation on fundamentals for this round.

**Added for practice (these were not reported):**

1. At what context length does attention cost more than the rest of the layer?
2. Why is prefill usually limited by compute while decoding is usually limited by memory bandwidth?
3. Does GQA make the attention arithmetic cheaper by the same factor as the cache?
4. How would you convert a trained MHA model to GQA?
5. Does FlashAttention help during single-token decoding?
6. Can softmax be computed correctly when only part of a row is visible?
7. When does speculative decoding make serving slower?
8. Your service must meet a tight token delay and a high request rate together. What do you change first?

## Assumptions

- **Model configuration:** The report gave none. The answer uses the decoder-only setup in the Problem section and says so first.
- **Feed-forward width:** The source only says that it is of order $d$. The numeric work uses $4d$ with two linear layers.
- **Head size:** $d_h = d/h$ holds, so $h\,d_h = d$. GQA keeps this head size and changes only the number of key and value heads, written $h_{kv}$.
- **Cost unit:** One multiply-add counts as two floating-point operations (FLOPs).
- **Meaning of $L$ in decoding:** It is the number of tokens already in the cache when the new token is produced.
- **Output head and embeddings:** The question asks about one layer, so these costs are left out.
- **Hardware numbers:** The bandwidth and compute figures are round assumptions for practice. They are not measurements.
- **Causal mask:** The mask is present. The bounds count the dense matrix, and the answer notes the factor of two that a kernel can save.
- **Hidden hint:** The source had a hint panel that was closed in the source pages, so its content is unknown. The question and the source's suggested answer were both visible.
- **"GQ Attention":** The report uses this short form. The bank reads it as grouped-query attention, as the source's write-up does.
