# b088: CLIP contrastive loss

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported:** month not shown | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported ByteDance interview (month not shown). Only the title of this question was available. The statement below is the standard form of the CLIP loss, and I wrote every example, variant and follow-up in this file.

## Problem

CLIP trains an image encoder and a text encoder together, so that a picture and its caption land near each other. You write the loss function that drives this training.

You get a batch of N pairs. `images[i]` is the embedding of picture i, and `texts[i]` is the embedding of its caption. Both are plain vectors of width d, and they are not normalized yet. Every other caption in the batch counts as a wrong match for picture i, and every other picture counts as a wrong match for caption i.

Write `clip_loss(images, texts, logit_scale)` in these steps:

1. Scale every vector to unit length.
2. Build the N by N matrix whose entry (i, j) is the logit scale times the cosine similarity of image i and text j.
3. For each row i, take the softmax cross-entropy with i as the correct class. Average over the rows. This is the image-to-text loss.
4. Do the same for each column. This is the text-to-image loss.
5. Return the average of the two losses.

Do not call a built-in loss or softmax function. Also write the cross-entropy helper `cross_entropy(scores, target)` and the matrix helper `clip_logits(images, texts, logit_scale)`.

## Examples

The source shows no example. All of these are mine, and the values are rounded to six decimals.

| # | images | texts | scale | loss |
|---|---|---|---|---|
| 1 | [[1, 0], [0, 1]] | [[1, 0], [0, 1]] | 1 | 0.313262 |
| 2 | [[2, 0], [0, 3]] | [[5, 0], [3, 4]] | 2 | 0.298736 |
| 3 | three copies of [1, 1] | three copies of [2, 2] | any | 1.098612, which is log 3 |
| 4 | [[1, 0], [0, 1]] | [[0, 1], [1, 0]] | 100 | 100 |
| 5 | [[1, 2]] | [[-3, 1]] | any | 0 |

**Example 2 in detail:** The matrix is `[[2, 1.2], [0, 1.6]]`. The two row losses are 0.371101 and 0.183901. The two column losses are 0.126928 and 0.513015. The mean of the four numbers is 0.298736.

## Constraints

- The source gives no limits.
- My working limits are a batch of at least one pair, a width of at least one, and finite inputs.
- The code must not overflow or return NaN when the scale or the embeddings are large.
- The reference uses the Python 3 standard library. Ask whether the interviewer wants PyTorch.

## Variants

The source shows no variant. I added these because they are natural next steps.

1. **Other forms of the temperature:** The parameter can arrive as a divisor (0.07) or as a learned log scale. Convert each form to a multiplier, and cap the learned scale at 100.
2. **Less memory:** Return the same loss without storing the N by N matrix.
3. **Gradients by hand:** Return the gradient for the raw image embeddings, the raw text embeddings and the log scale.
4. **Distributed batch:** Each worker owns pairs `start` to `stop - 1` of a gathered global batch. Compute the loss of one worker's pairs against the full batch.
5. **Several correct matches:** Each pair has a group id, and all pairs with the same id match each other. Spread the target evenly over the matches. For example, images `[[1, 0], [3, 4], [0, 1]]`, texts `[[1, 0], [4, 3], [0, 1]]` and scale 2 give 0.615200 with the base loss. With groups `[cat, cat, dog]` they give 0.801867.
6. **Sigmoid loss (SigLIP):** Treat every one of the N squared pairs as its own yes or no question, with a learned bias. Divide the total by N. For example, the vectors of example 1 with scale 1 and bias 0 give 1.006409.

## Follow-ups

The source shows no follow-up. I wrote these.

1. Why does the loss use both the rows and the columns?
2. What does the temperature do, why is its logarithm learned, and why is the scale capped?
3. What happens if you forget to normalize the embeddings?
4. What is the gradient with respect to the logits, and which negatives matter most?
5. Why do large batches help, and does gradient accumulation replace them?
6. How do you compute this loss across many GPUs?
7. What do false negatives do, such as two pictures with nearly the same caption?
8. How does the sigmoid loss differ, and when would you choose it?
9. How do you check that a new implementation is correct before a long training run?

## Assumptions

- **Framework:** The source does not name one. The reference is pure Python, and `solution.md` also shows a PyTorch version.
- **Temperature:** `logit_scale` multiplies the cosine. The default is 1/0.07, about 14.2857, which is the usual CLIP starting value. A scale that is zero, negative, infinite or NaN raises `ValueError`.
- **Reduction:** The result is the mean over the N rows and the N columns, so it is a single float.
- **Input form:** The vectors arrive after the projection into the shared space and before normalization. The function normalizes them and does not change the caller's lists.
- **Bad shapes:** An empty batch, a different number of images and texts, rows of unequal width, and a width of zero all raise `ValueError`.
- **Zero vectors:** A zero vector has no direction, so it raises `ValueError`. Some libraries divide by a small epsilon and return a zero vector.
- **Non-finite input:** NaN and infinity in an embedding raise `ValueError`.
- **Ties:** The loss does not need a tie rule, because it uses scores and never picks a winner. If all scores are equal, the loss is log N.
- **One pair:** With N = 1 there are no negatives, so the loss is exactly 0.
- **Target index:** `cross_entropy` accepts an integer from 0 to len(scores) - 1. A negative index, a boolean or a float raises `ValueError`.
- **Scale range:** The tests cover scales up to 1e300. Beyond that, the gap between two scores can exceed the largest float.
- **Cap:** `scale_from_log` returns exactly the cap when the scale is equal to it or above it.
- **Worker range:** `start` is included and `stop` is excluded. An empty or out-of-range slice raises `ValueError`. Workers of unequal size need a weighted average to recover the global loss.
- **Gradient size:** The gradient for a raw vector grows like 1 over its length. For a length near 1e-308 it no longer fits in a float and becomes infinite, although the loss is still correct.
- **Groups:** Two ids match when they are equal in Python. A pair always matches itself, and there must be one id per pair.
- **Recursion:** No function uses recursion, so there is no depth limit.
