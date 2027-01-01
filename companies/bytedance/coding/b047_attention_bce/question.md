# b047: Self-attention and cross-entropy from scratch

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE, Research Scientist | **Level:** untagged, with new-grad, intern and PhD-level variants | **Round:** phone screen, 60-minute onsite coding | **Reported:** Oct 2026 | **Mentions:** 8 | **Difficulty:** hard

**Source:** a reported ByteDance interview (Oct 2026). Two sources were merged. One was a full question page without its approach section, and one was a short summary.

## Problem

This is the coding part of a machine learning phone screen. You write two small pieces of code, and the interviewer asks oral questions while you type.

**Task 1, attention:** Write `self_attention(Q, K, V, mask=None)`, which computes scaled dot-product attention with one head. Each input has shape [batch, seq_len, d_k]. The optional mask says which positions each query may look at. You add several heads if time is left.

**Task 2, loss:** Derive binary cross-entropy starting from the probability of one label, and then write `binary_cross_entropy(logits, labels)`. The logits have shape [batch], and the labels have the same shape and hold only 0 and 1. Show three parts: the sigmoid, the loss of one sample, and the mean over the batch.

Pseudocode, NumPy and PyTorch were all accepted in the reported round. This entry uses NumPy. Both tasks are written from scratch, so do not call a library function that computes attention or the loss for you.

## Examples

The source gives no example. The examples below are mine.

**Mine, two tokens:** With `Q = K = V = [[[1, 0], [0, 1]]]`, the output is `[[[0.669762, 0.330238], [0.330238, 0.669762]]]`. With the mask `[[True, False], [True, True]]`, the first output row becomes `[1, 0]` and the second row does not change.

**Mine, a fully hidden query:** With `Q = [[1], [1]]`, `K = [[0], [2]]`, `V = [[10], [20]]` and the mask `[[False, False], [True, True]]`, the output is `[[0], [18.807971]]`.

**Mine, loss:**

| logits | labels | per-sample loss | mean |
|---|---|---|---|
| [0, 0] | [0, 1] | [0.693147, 0.693147] | 0.693147 |
| [2, -1] | [1, 0] | [0.126928, 0.313262] | 0.220095 |
| [1000, -1000] | [1, 0] | [0, 0] | 0 |
| [1000, -1000] | [0, 1] | [1000, 1000] | 1000 |

## Constraints

- The question page gives only the tensor shapes and no size limits.
- This entry asks that neither the softmax nor the loss overflows or returns NaN.
- One listed slot is 60 minutes. The source suggests that you should be able to write both tasks from an empty file in 25 minutes.

## Variants

1. **Multi-head attention alone:** Several loops now ask for this as its own task. Write `multi_head_attention(x, w_q, w_k, w_v, w_o, num_heads, mask=None)`. The reported settings were these:
   - A first Ads or Search screen for PhD-level candidates asked for it after a paper discussion, together with an algorithm problem.
   - A new-grad Research Scientist screen in international e-commerce used it as the only coding task.
   - The first round of a US Research Scientist intern loop asked for it in PyTorch after a deep paper discussion, with questions about the implementation. The second round had another paper discussion and a medium LeetCode problem.
   - One round left only 25 minutes for it, because the resume, fundamentals and behavioral parts came first.
2. **Transformer decoder block:** A USDS new-grad MLE round spent about 20 minutes on the resume. It then gave about 30 minutes for this block, with no starter code and no interface. You define the interface, and then write masked self-attention, residual connections with LayerNorm, and a feed-forward network. The tests use `decoder_block(x, p, mask=None)`, where `p` is the `DecoderParams` object of the exercise file.
3. **Multi-class cross-entropy:** The short summary says only "cross-entropy", so prepare the softmax version too. Write `cross_entropy(logits, labels)`. The logits have shape [batch, classes], and each label is a class index. For example (mine), logits `[[1, 2, 3]]` with label `[2]` give 0.407606.

## Follow-ups

1. What does the feed-forward sub-layer do in each block?
2. Why are the attention scores divided by sqrt(d_k)?
3. How does binary cross-entropy with logits behave when the size of the logit z is large?
4. Why does a decoder need a causal mask, and how do you test it?
5. The new-grad Research Scientist screen continued with the cross-entropy formula, the F1 score and GRPO. How would you explain each one briefly?

Follow-ups 1, 2, 3 and 5 come from the reports. I worded number 4 from the source's advice on the decoder variant.

## Preparation advice from the source

- Candidates often forget the scaling or the mask, and interviewers ask about both.
- The recruiter's name for a round may not match its content, so expect multi-head attention in any MLE or Research Scientist round.
- Start with attention in NumPy, add a causal mask, and then add heads. Practice until the full multi-head version takes less than 25 minutes.
- For the decoder, agree on the shapes and the interface first. Practice one block in 30 minutes, and check the output shape and the effect of changing a later token.
- Practice the loss derivation from the sigmoid and the Bernoulli likelihood, and learn the stable form with logits.
- Prepare 60-second answers on the feed-forward network and on the scaling. The source says that both come up in almost every MLE round.

## Assumptions

- **Helper functions:** The tests also call small helpers, and this entry chose their rules. `bce_per_sample` returns one loss per sample. `bce_gradient` returns the derivative of the batch mean with respect to each logit. `causal_mask(seq_len)` has shape [seq_len, seq_len]. `padding_mask(lengths, seq_len)` has shape [batch, 1, seq_len] and hides the keys after each real length. `split_heads` turns [batch, seq, d_model] into [batch, heads, seq, d_head], and `merge_heads` undoes it.
- **Mask meaning:** The mask is boolean, and True means that the query may attend to the key. The source does not state this. Any other mask type raises `ValueError`, because a mask of 0 and minus infinity would silently mean the opposite.
- **Mask shape:** The mask must broadcast to [batch, n, m]. A two-dimensional mask is read as [n, m] and is shared by the whole batch. A padding mask must therefore have shape [batch, 1, m].
- **Fully hidden row:** A query that may attend to nothing gets zero weights and a zero output row.
- **Hidden score:** Hidden scores are set to minus infinity, so their weights are exactly 0.
- **Ties:** Keys with equal scores get equal weights.
- **Return value:** `self_attention` returns only the output. A separate function, `attention_weights`, returns the weights.
- **Shapes:** Q may have a different length from K and V, and V may have its own width d_v. This is a choice of this entry. K and V must have the same length, because each key needs one value. The batch axes of Q, K and V must be equal, and no batch axis is broadcast. A mismatch in either rule raises `ValueError`.
- **Empty inputs:** Every axis has size at least 1. An empty tensor or an empty batch raises `ValueError`, because the mean of zero losses is not defined.
- **Values:** Inputs must be finite real numbers. The code does not guard against inputs near the largest float, where a dot product or the sum of the batch losses can overflow.
- **Binary labels:** A label must equal 0 or 1. Boolean labels are accepted, and soft labels such as 0.5 raise `ValueError`.
- **Class labels:** A class label must be an integer from 0 to classes - 1. A negative label raises `ValueError`.
- **Reduction:** The loss is the plain mean over the batch in natural logarithm units.
- **Causal mask:** Position i may attend to positions 0 to i, and this includes itself.
- **Multi-head form:** The projections are [d_model, d_model] matrices without bias, and num_heads must divide d_model.
- **Decoder form:** The block is decoder-only, so it has no cross-attention. It uses LayerNorm before each sub-layer, ReLU in the feed-forward network, and no dropout.
