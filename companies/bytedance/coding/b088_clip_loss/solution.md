# b088 solution: CLIP contrastive loss

Only the title of this question was available, so this answer covers the standard form of the loss.

**Clarifying questions:**

- Do you want PyTorch, NumPy or plain Python?
- Are the embeddings already normalized?
- Is the temperature a divisor, a multiplier or a learned log scale?
- Is pair i the only correct match for image i, or can the batch hold duplicates?
- Is this one device, or a batch that is spread over several workers?

**Brute force:** Handle one row or column at a time from the definition. For each of the $2N$ classification problems, normalize the vectors again, compute $N$ similarities, and evaluate $-\log(e^{s_{ii}} / \sum_j e^{s_{ij}})$ directly. The time is $O(N^2 d)$ with a large constant, because every vector is normalized many times and every similarity is computed twice. The larger problem is numerical. In double precision, $e^{s}$ overflows once $s$ is above about 709. In half precision it already overflows above about 11, and CLIP scores can reach 100.

**Optimal approach:** The key insight is that one matrix holds both classification problems. Entry $(i, j)$ is the score of image $i$ with text $j$. Row $i$ asks "which caption fits this picture?", and column $j$ asks "which picture fits this caption?". The correct answer is on the diagonal in both cases.

Let $u_i$ and $v_j$ be the unit vectors and $a$ the logit scale. Then

$$S_{ij} = a\, u_i^\top v_j, \qquad
L = \frac{1}{2N} \sum_{i=1}^{N} \left[ -\log \frac{e^{S_{ii}}}{\sum_j e^{S_{ij}}} - \log \frac{e^{S_{ii}}}{\sum_j e^{S_{ji}}} \right]$$

1. Normalize each vector once. The code divides by the largest absolute coordinate first, so the squares cannot overflow.
2. Compute the matrix $S$ once.
3. Apply cross-entropy to the rows with target $i$, and to the columns with target $j$.
4. Return the mean of the two averages.

The cross-entropy needs care. Write it with the gaps $g_j = S_{ij} - S_{ii}$, so the loss is $\log \sum_j e^{g_j}$ and the gap of the target is 0. Let $m$ be the largest gap.

- If $m > 0$, the loss is $m + \log \sum_j e^{g_j - m}$. No exponent is positive, so nothing overflows.
- If $m = 0$, the target has the top score. The loss is then $\log(1 + \sum_{j \ne i} e^{g_j})$, and `log1p` keeps it accurate. For matched unit vectors at scale 100 the true loss is about $3.7 \times 10^{-44}$, and a plain logarithm would return 0.

The same loss in PyTorch is short. I did not run this snippet, because PyTorch was not installed where I tested the bank code.

```python
import torch
import torch.nn.functional as F

def clip_loss_torch(images, texts, log_scale):
    images = F.normalize(images, dim=-1)
    texts = F.normalize(texts, dim=-1)
    logits = log_scale.exp().clamp(max=100.0) * images @ texts.T
    target = torch.arange(logits.shape[0], device=logits.device)
    return (F.cross_entropy(logits, target)
            + F.cross_entropy(logits.T, target)) / 2
```

The clamp in this snippet has a gradient of zero when the scale is above 100. If an update pushes `log_scale` past the cap, the loss can no longer pull it back. In training I would clamp the parameter itself to at most $\log 100$ after each optimizer step, without tracking gradients.

If the interviewer bans `F.cross_entropy`, use `-(logits.diag() - logits.logsumexp(dim=1)).mean()` for the rows and `dim=0` for the columns.

**Why it is optimal:** Reading the input is a true lower bound, so any exact algorithm needs $\Omega(Nd)$ time for $N \ge 2$. Here is the argument. Take the batch where every vector is $(1, 0, \dots, 0)$, so the loss is $\log N$. Suppose the algorithm skips one coordinate of one image.

- If it is a later coordinate, change it from 0 to 1. If it is the first coordinate, change it from 1 to -1.
- The scores of that image all change by the same amount, so its row loss does not change.
- Let $r = e^{-\text{drop}} < 1$ be the factor by which its exponentials shrink. The column losses now add up to $N \log(N - 1 + r) - \log r$.
- By the inequality of arithmetic and geometric means, $\log\frac{N-1+r}{N} > \frac{1}{N}\log r$, so the sum is above $N \log N$.
- The true loss has changed, but the algorithm gives the same answer for both batches, so it is wrong on one of them.

The same argument works for a text by symmetry. A function that also returns the score matrix must write $N^2$ numbers. I do not claim that $O(N^2 d)$ is the best possible time, because fast matrix multiplication lowers the exponent in theory. It is the standard exact method, and a GPU runs it as one matrix product.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `clip_loss` | $O(N^2 d)$ | $O(N^2 + Nd)$ |
| `clip_loss_low_memory` | $O(N^2 d)$ | $O(Nd)$ for the unit vectors and $O(N)$ more |
| `clip_loss_and_gradients` | $O(N^2 d)$ | $O(N^2 + Nd)$ |
| `local_clip_loss` with $B$ local pairs | $O(BNd)$ | $O(Nd)$ |
| `clip_loss_with_groups` | $O(N^2 d + N^2 k)$ | $O(N^2 + Nd)$ |
| `sigmoid_pair_loss` | $O(N^2 d)$ | $O(N^2 + Nd)$ |

Here $k$ is the size of the largest group. The group code calls the cross-entropy helper once per match, which is simple to read. One log-sum-exp per row and column would remove the $N^2 k$ term.

**Variants:**

- **Other forms of the temperature:** `scale_from_temperature` returns $1/\tau$. `scale_from_log` returns $\min(e^t, 100)$, and it compares the logarithms first so that `exp` cannot overflow.
- **Less memory:** `clip_loss_low_memory` visits the scores one by one. It first computes the $N$ diagonal scores. Each column then keeps a running log-sum-exp as two numbers, the largest gap so far and a sum relative to it. When a new largest gap arrives, the old sum is scaled down.
- **Gradients by hand:** Let $P$ be the softmax over each row and $Q$ the softmax over each column. Then $G = \partial L / \partial S = (P + Q - 2I) / (2N)$. For an image, $\partial L / \partial u_i = a \sum_j G_{ij} v_j$. The step back through normalization is $\partial L / \partial x = (g - (g^\top u) u) / \lVert x \rVert$, where $g$ is the gradient for the unit vector. For the log scale, the gradient is $\sum_{ij} G_{ij} S_{ij}$. The tests compare all of these with finite differences.
- **Distributed batch:** `local_clip_loss` scores the worker's own rows and columns against the full batch. The target is the global index. A worker that starts at pair 256 must use targets 256, 257 and so on.
- **Several correct matches:** `clip_loss_with_groups` averages the cross-entropy over all matches. Its minimum is above 0 when a group has more than one member, because the target itself is spread out.
- **Sigmoid loss:** `sigmoid_pair_loss` returns $\frac{1}{N} \sum_{ij} \log(1 + e^{-z_{ij}(S_{ij} + b)})$ with $z_{ij} = 1$ on the diagonal and $-1$ elsewhere.

**Follow-ups:**

1. **Why both the rows and the columns?** The two directions are different problems. Example 2 has row losses 0.371101 and 0.183901, but column losses 0.126928 and 0.513015. With rows only, each image learns to pick its caption, but nothing directly makes a caption pick its image. One caption could score high with many pictures. Retrieval needs both directions.
2. **What does the temperature do?** A cosine lies between -1 and 1, so without a scale the softmax stays nearly flat for a large batch. With $N$ pairs, scale $a$ and the best possible cosines of 1 and -1, one row still costs $\log(1 + (N-1)e^{-2a})$. A larger scale sharpens the softmax and puts more weight on the hardest negatives. The model learns $t = \log a$, so $a = e^t$ stays positive and each update changes the scale by a ratio. The cap at 100 keeps training stable. The usual starting value is $a = 1/0.07$, so $t$ is about 2.66.
3. **What if you forget to normalize?** The score then depends on vector length. The model can lower the loss by making vectors longer, which acts like a hidden and uncapped temperature. The cap no longer controls the scores, and retrieval by cosine no longer matches the training objective.
4. **What is the gradient for the logits?** It is $(P + Q - 2I)/(2N)$. The correct pair is pulled together with strength $2 - P_{ii} - Q_{ii}$, and a wrong pair is pushed apart with strength $P_{ij} + Q_{ij}$, both divided by $2N$. The hardest negatives have the largest probabilities, so they get the largest push. The gradient fades when the model is already sure and right.
5. **Why do large batches help?** Each pair gets $N - 1$ negatives in each direction, so a larger batch is more likely to contain hard ones. There is also an information view. The InfoNCE bound says that the mutual information is at least $\log N - L$, so the bound can never exceed $\log N$. Plain gradient accumulation does not replace a large batch, because each small batch sees only its own negatives. A cached method does work. First compute all embeddings without a graph, then get the gradient of the full loss for each embedding, and finally run the encoders again in small batches and feed in those gradients.
6. **How do you compute it across many GPUs?** Gather all embeddings on every worker, and let each worker score only its $B$ local pairs against the $N$ global ones. The work per worker drops from $O(N^2 d)$ to $O(BNd)$, and the target needs the worker's offset. Gradients need care too. A plain gather returns tensors without gradients. With the local loss, my embedding is also a negative in the rows and columns of other workers, and those terms would be lost. Use a gather that passes gradients back. The other choice is to compute the full loss on every worker and put the local embeddings, with their graph, back into the gathered matrix. In that second case each worker holds only its own part of the gradient. A framework that averages gradients then returns the true gradient divided by the number of workers, so check the scaling.
7. **What do false negatives do?** The loss pushes apart two items that really match. The softmax handles exact copies well. If all texts in a group are identical, their columns and their entries in each row are identical too, so the grouped loss equals the base loss. A test checks this. The harm comes from near copies, whose embeddings differ. Fixes include removing duplicates from the batch, using group targets as in variant 5, and mixing in soft targets from a slowly updated copy of the model.
8. **How does the sigmoid loss differ?** The softmax couples each score with its whole row and column. The sigmoid loss is a plain sum over independent pairs. A device can process one block of the matrix at a time and never needs a global normalizer. The price is a strong imbalance, with $N$ positives against $N^2 - N$ negatives. The learned bias handles that at the start. From memory, the SigLIP paper starts with scale 10 and bias -10, so check it before you quote it. I would choose it when memory or communication between devices is the limit, or when an item can have several correct matches.
9. **How do you check a new implementation?**
   - Equal embeddings must give $\log N$ up to rounding. Random ones in a high dimension should start near it, or a little above it. For $N = 256$, $\log N$ is about 5.545.
   - Swapping images and texts must not change the loss.
   - Shuffling only the texts of a trained batch must raise the loss.
   - The model should overfit one small batch to a loss near 0.
   - The gradient should match finite differences, and the sharded loss should match the single-device loss.

**Pitfalls:**

- Dividing by the logit scale, or multiplying by the temperature, inverts the effect of the parameter.
- Applying softmax before a library cross-entropy applies it twice, because that function expects raw logits.
- Using targets 0 to B - 1 on every worker is wrong for all workers except the first.
- Using the same softmax axis twice computes the row loss two times. Example 2 catches this, and a symmetric example does not.
- Exponentiating raw scores overflows at a large scale.
- A negative target silently reads from the end of a Python list, so the helper rejects it.
- A zero embedding gives NaN after normalization unless the code handles it.
- Loss values from different batch sizes are not comparable, because the value for a model that knows nothing is $\log N$.

**How to say it in the interview:**

1. "I will confirm the setup first. Pair i matches pair i, every other item in the batch is a negative, and the scale multiplies the cosine."
2. "I normalize both sides, so the dot product is a cosine. Then I build one N by N score matrix."
3. "Each row is a classification over captions, and each column is a classification over images. The correct class is on the diagonal, and I average the two losses."
4. "I compute the cross-entropy with log-sum-exp, because raw exponentials overflow at a scale of 100."
5. "I test it quickly. One pair gives 0, equal embeddings give log N, and an asymmetric example separates the rows from the columns."
6. "The cost is N squared times d. At scale I would gather embeddings, compute only local rows and columns, and offset the targets. I would also mention the sigmoid loss."
