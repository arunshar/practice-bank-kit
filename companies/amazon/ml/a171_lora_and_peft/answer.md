# a171: Answer bank for LoRA and other PEFT variants

The follow-ups here are practice questions written for this bank. The source lists only the topic areas. Published findings are recalled from the literature, so check a paper before you quote it in writing.

## Opening answer (about 60 seconds)

LoRA freezes the pretrained weights and learns a low-rank correction $\frac{\alpha}{r}BA$ for selected linear layers. It cuts the trainable parameters to well under one percent in common setups, and the correction can be merged into the weights for serving. QLoRA stores the frozen base in 4 bits, so it mainly saves memory. DoRA separates the size of each weight vector from its direction, which targets quality at low rank. AdaLoRA moves the rank budget toward the layers that need it. I start with plain LoRA and a small full fine-tuning baseline when I can afford one. I then change one thing at a time, based on whether memory or quality is the limit.

## 1. LoRA and its rank parameterization

**One-breath answer:** LoRA keeps $W_0$ fixed and learns two thin matrices whose product is the weight change, so the change has rank at most $r$.

**Math:**

$$
h = W_0 x + \frac{\alpha}{r} B A x, \qquad A \in \mathbb{R}^{r \times d_{in}}, \quad B \in \mathbb{R}^{d_{out} \times r}
$$

The trainable count for one layer is $r(d_{in}+d_{out})$, compared with $d_{in}d_{out}$ for the full matrix. With $d_{in}=d_{out}=4096$ and $r=16$, LoRA trains 131,072 parameters where the full matrix has 16,777,216. That is about 0.78%. If only the query and value projections of 32 layers are adapted, the total is about 8.4 million parameters, or roughly 0.12% of a 7B model.

Let $s=\alpha/r$ and let $G=\partial L/\partial W$ be the gradient for the full matrix. The chain rule gives

$$
\frac{\partial L}{\partial B} = s\, G A^\top, \qquad \frac{\partial L}{\partial A} = s\, B^\top G
$$

**Initialization:** $A$ starts random and $B$ starts at zero. The first forward pass therefore matches the pretrained model exactly. At step one $B$ gets a useful gradient, and $A$ gets zero gradient because $B=0$. $A$ starts to learn once $B$ has moved.

**Intuition:** The pretrained model already holds most of the needed features. $A$ picks $r$ directions of the input to read, and $B$ says how each one changes the output. Fine-tuning often needs only a few such directions, which is an empirical claim and can fail for a very different task.

**Next follow-up:** Why not set both $A$ and $B$ to zero?

**Answer:** Both gradients contain the other matrix as a factor. If both are zero, both gradients are zero and training never starts. If both are random, the model starts with a random disturbance to its weights.

**Next follow-up:** Does LoRA reduce the compute of training as much as it reduces parameters?

**Answer:** No. The forward pass still runs the full model, and the backward pass must still carry gradients through the frozen layers to reach earlier adapters. LoRA skips the weight gradients and optimizer states of the frozen matrices. The memory saving is large, and the time saving is much smaller.

## 2. The scaling factor

**One-breath answer:** The factor $\alpha/r$ sets the size of the update, and it is tied closely to the learning rate.

**Math:** Take one plain gradient step of size $\eta$ from $B=0$. The weight change is

$$
\Delta W = -\eta\, s^2\, G A^\top A
$$

If the entries of $A$ are independent with variance $\sigma^2$, then $\mathbb{E}[A^\top A] = r\sigma^2 I$. With $s=\alpha/r$ the expected step scales as $\alpha^2\sigma^2/r$, so it shrinks as the rank grows. With $s=\alpha/\sqrt{r}$ it scales as $\alpha^2\sigma^2$, which does not depend on the rank. The second choice is called rank-stabilized LoRA (rsLoRA).

**Intuition:** A higher rank adds capacity, but the standard factor also turns down the volume of every direction. A rank sweep with fixed $\alpha$ therefore changes two things at once.

**Next follow-up:** You raised the rank from 8 to 64 and saw no gain. What do you check?

**Answer:** I check the scale first. With $\alpha$ fixed, $s$ fell by a factor of eight. I rerun with rsLoRA, which keeps the expected step the same across ranks, and I tune the learning rate again. Holding $\alpha/r$ constant is the other common choice, but the formula above then makes the step grow in proportion to $r$, so a higher rank may need a smaller learning rate. If quality still does not move, rank was not the limit, and I look at the data or the choice of layers.

**Caveat:** This derivation uses plain gradient descent. Adam rescales gradients, so the exact dependence changes, but scale and rank are still coupled.

## 3. LoRA with full fine-tuning

**One-breath answer:** Full fine-tuning can change every weight in any direction, while LoRA limits each change to low rank. You can compare them, run them in sequence, or mix them across layers.

**Math:** Full fine-tuning learns an unrestricted $\Delta W$. LoRA solves the same problem under

$$
\operatorname{rank}(\Delta W) \le r
$$

When $r = \min(d_{in}, d_{out})$, the factors can represent any $\Delta W$. The training path still differs, because the gradient acts on $A$ and $B$ and not on $W$.

**Ways to combine them:**

| Pattern | When it fits | Main risk |
|---|---|---|
| Full fine-tuning first, then LoRA for each task | One shared domain model serves many tasks | A change to the base makes the adapters stale |
| LoRA first, then merge and continue with full fine-tuning | A cheap trial comes before a larger run | Full training can overwrite what the adapter learned |
| LoRA on large matrices, full training of small parts | New tokens or a new output head are needed | Embedding tables are large and raise adapter size |
| Full fine-tuning, then extract an adapter | You want a small file from a finished model | The true change may not be low rank |

The last pattern uses the truncated singular value decomposition of $W_{ft}-W_0$. That gives the best rank-$r$ approximation in Frobenius norm, with error

$$
\left\| \Delta W - \Delta W_r \right\|_F = \sqrt{\sum_{i>r} \sigma_i^2}
$$

**Intuition:** LoRA is a constrained edit. The constraint saves memory and also acts as a regularizer, so the model tends to forget less of what it knew. The same constraint can hurt when the model must absorb a lot of new knowledge.

**Memory comparison:** Mixed-precision training with Adam needs about 16 bytes per trained parameter. That covers the half-precision weight and gradient, the full-precision master copy and two moments. A fully trained 7B model needs about 112 GB before activations. LoRA keeps the frozen base at 2 bytes per parameter, or about 14 GB, and pays the 16 bytes only for the adapter.

**Next follow-up:** When do you choose full fine-tuning?

**Answer:** I choose it for a large shift such as a new language or a long run of continued pretraining, when I have plenty of data and compute. I also choose it when a LoRA rank sweep keeps improving up to the highest rank I can try. LoRA is my default for instruction or style tuning with limited data, and when many tasks share one base.

**Next follow-up:** Can you apply an adapter to a newer version of the base model?

**Answer:** Not safely. The adapter was trained as a correction to one exact set of weights. It may load without error and still give worse results. I pin the base version with the adapter, then retrain and evaluate when the base changes.

## 4. QLoRA

**One-breath answer:** QLoRA stores the frozen base in 4 bits and trains LoRA matrices in higher precision on top, so a large model fits on much smaller hardware.

**Math:**

$$
h = \operatorname{dequant}\!\left(W_0^{NF4}\right) x + \frac{\alpha}{r} B A x
$$

**The three main parts:**

1. **NF4 data type:** The 16 levels follow the quantiles of a normal distribution. Trained weights are roughly bell-shaped around zero, so more levels sit where most weights are.
2. **Double quantization:** Weights are scaled in blocks of 64. One 32-bit scale per block costs $32/64 = 0.5$ bits per parameter. QLoRA quantizes the scales to 8 bits in groups of 256, which costs

$$
\frac{8}{64} + \frac{32}{64 \cdot 256} \approx 0.127 \text{ bits per parameter}
$$

3. **Paged optimizer states:** Optimizer memory can move to the CPU during short spikes, which helps to avoid out-of-memory failures.

A 7B base takes about 3.6 GB at 4.127 bits per parameter, compared with 14 GB at 16 bits. In practice some layers stay in higher precision, so the real figure is a little larger.

**Intuition:** The base model is a reference that nobody edits, so it can be stored roughly. The adapter is the part being edited, so it needs precision. The adapter is trained against the quantized base, so it can also correct some of the quantization error.

**Next follow-up:** How can gradients pass through a quantized weight?

**Answer:** The base weight is frozen, so no gradient for it is needed. The layer is still linear in $x$ with the dequantized weight, so the gradient with respect to $x$ is ordinary. A straight-through estimator is needed only when you train the weights that are being quantized.

**Next follow-up:** Is QLoRA faster than LoRA?

**Answer:** Usually it is slower per step on the same hardware, because each forward pass dequantizes the weights. It wins when 16-bit LoRA does not fit, or when it lets you use fewer devices.

**Next follow-up:** How do you merge a QLoRA adapter?

**Answer:** I load the base in 16 bits, add the scaled product, and save the result. The model has now moved from the 4-bit base that it was trained on, so I evaluate again. If I quantize the merged model for serving, that adds a new rounding error and needs one more evaluation.

## 5. DoRA

**One-breath answer:** DoRA splits each weight vector into a length and a direction, trains the length directly, and uses LoRA to change the direction.

**Math:**

$$
W' = m \odot \frac{W_0 + sBA}{\left\| W_0 + sBA \right\|}
$$

The norm is taken separately for each weight vector, and $m$ holds one learned length for each. At the start $m$ equals the norms of $W_0$ and $B=0$, so $W'=W_0$. For one vector $v$ of $W_0 + sBA$ with length parameter $m$, the gradients are

$$
\nabla_m L = \frac{v^\top \nabla_{w'} L}{\|v\|}, \qquad
\nabla_v L = \frac{m}{\|v\|}\left(I - \frac{v v^\top}{\|v\|^2}\right)\nabla_{w'} L
$$

The projection in the second formula removes the part of the gradient that points along $v$. The direction update is therefore separate from the length update.

**Intuition:** Plain LoRA must use the same few directions to turn a vector and to resize it. DoRA gives resizing its own parameter, so the low-rank part can spend its capacity on turning.

**Cost:** The extra parameters are tiny, at one number per weight vector. Training is slower and uses more memory because the norm of the merged weight must be computed. A common shortcut treats the norm as a constant in the backward pass. After merging, serving costs the same as the base model.

**Next follow-up:** When does DoRA help most?

**Answer:** The reported gains are clearest at low rank, where LoRA has little capacity. At high rank the gap can shrink. I would run it as an ablation against LoRA with a tuned learning rate, because a poorly tuned baseline can create a false gain.

**Next follow-up:** Along which axis is the norm taken?

**Answer:** Papers and libraries use different layouts, so I check the code. In a layer with a weight of shape output by input, common library code takes one norm per output unit.

## 6. AdaLoRA

**One-breath answer:** AdaLoRA gives each layer its own rank by scoring singular directions during training and removing the least useful ones under a global budget.

**Math:**

$$
W = W_0 + P \Lambda Q, \qquad \Lambda = \operatorname{diag}(\lambda_1, \dots, \lambda_r)
$$

A penalty keeps $P$ and $Q$ close to orthogonal, so the form acts like a singular value decomposition without computing one:

$$
R(P,Q) = \left\| P^\top P - I \right\|_F^2 + \left\| Q Q^\top - I \right\|_F^2
$$

Each direction $i$ gets a sensitivity score from $s(w) = |w \cdot \nabla_w L|$:

$$
S_i = s(\lambda_i) + \frac{1}{d_{out}}\sum_j s(P_{ji}) + \frac{1}{d_{in}}\sum_j s(Q_{ij})
$$

The scores are smoothed over steps. The method ranks all directions across all layers and sets $\lambda_i=0$ for those outside the budget. The budget starts high, falls during the middle of training, and then stays fixed while the model finishes training.

**Intuition:** A uniform rank is like giving every department the same budget. AdaLoRA starts with extra money everywhere and takes it back from the departments that are not using it.

**Next follow-up:** Why score a direction by weight times gradient and not by $|\lambda_i|$ alone?

**Answer:** The product is a first-order estimate of how much the loss changes if the weight is set to zero. A large value with no effect on the loss can be removed. Single-batch scores are noisy, so the method smooths them.

**Next follow-up:** Why is it used less often than plain LoRA?

**Answer:** It adds a starting rank, a target rank, a schedule and a penalty weight to tune. It also needs the total step count in advance for the schedule. Different ranks per layer make batched serving of many adapters harder. A small sweep over rank and target layers often gets most of the gain.

## 7. Practical hyperparameter trade-offs

**One-breath answer:** I tune the learning rate first, then the target layers, then the rank. When I change the rank, I also control the scale and check the learning rate again.

The starting values below are common practice and not laws. The validation set decides.

| Setting | Starting point | If too low | If too high |
|---|---|---|---|
| Rank $r$ | 8 to 16 | Training loss stays above full fine-tuning | More memory and more overfitting |
| Scale $\alpha/r$ | 1 to 2 | The adapter learns slowly | Training becomes unstable |
| Learning rate | 1e-4 to 2e-4 with AdamW | Underfitting that looks like a rank problem | Loss spikes and forgetting |
| Target layers | All attention and MLP linear layers | Capacity sits in the wrong place | More parameters and slower steps |
| Dropout on the adapter input | 0 to 0.1 | Overfitting on small data | Underfitting |

**Math:** At a fixed parameter budget, rank trades against coverage. The total is

$$
N = \sum_{\ell \in \text{targets}} r_\ell \,(d_{in,\ell} + d_{out,\ell})
$$

Rank 32 on two square layers costs the same as rank 8 on eight square layers of the same size. Broad coverage at a lower rank is often the better use of the budget.

**Intuition:** Rank decides how rich each edit is, target layers decide where edits are allowed, and scale with learning rate decides how fast edits grow.

**Diagnosis order:**

1. I confirm that the adapter can overfit one batch. If it cannot, I look for a bug such as wrong target names or a broken label mask.
2. If training loss is high, I raise the learning rate, then add layers, then raise the rank.
3. If training loss is low and validation loss is high, I fix the data, stop earlier, lower the rank or add dropout.
4. I check a general benchmark too, because a good task score can hide forgetting.

**Next follow-up:** Why can LoRA use a higher learning rate than full fine-tuning?

**Answer:** The base cannot move, and $B$ starts at zero with a scaled output. The update is confined to a small subspace, so a larger step does less damage. LoRA+ goes further and gives $B$ a larger learning rate than $A$.

**Next follow-up:** Do you merge the adapter for serving?

**Answer:** I merge when one task owns the deployment, because then there is no extra latency. I keep adapters separate when many tasks share one base. Each request then pays an extra $r(d_{in}+d_{out})$ multiplications per token for each adapted layer, and the server can batch requests that use different adapters.

## 8. Other PEFT families

The summary does not name these methods. One sentence on each is enough unless the interviewer asks for more.

| Method | What is trained | Main trade-off |
|---|---|---|
| Bottleneck adapters | Small down-and-up networks inside each block | They add serving latency because they cannot be merged |
| Prefix tuning | Extra key and value vectors at every attention layer | They use up attention length and can be hard to train |
| Prompt tuning | Extra input embeddings only | It is tiny but weaker on small models |
| IA3 | Scaling vectors on keys, values and MLP activations | It has very few parameters and limited capacity |
| BitFit | Bias terms only | It does little for models without biases |
| VeRA | Scaling vectors around shared frozen random matrices | It stores less than LoRA but needs a higher internal rank |

**Math:** IA3 multiplies an activation by a learned vector, so $h' = \ell \odot h$. Prefix tuning changes attention to

$$
\operatorname{softmax}\!\left(\frac{Q\,[P_K; K]^\top}{\sqrt{d_k}}\right)[P_V; V]
$$

**Intuition:** Prompt methods change what the model reads, adapters add new steps, and LoRA changes the existing weights.

**Next follow-up:** Why did LoRA become the default?

**Answer:** It merges to zero added latency, it works on any linear layer, and it starts exactly at the pretrained model. It also uses no context length.

## Code sketch if asked

```python
import math
import torch
import torch.nn as nn

class LoRALinear(nn.Module):
    """A frozen linear layer plus a trainable low-rank correction."""

    def __init__(self, base: nn.Linear, r: int = 8, alpha: float = 16.0):
        super().__init__()
        if r <= 0:
            raise ValueError("r must be positive")
        self.base = base
        for p in self.base.parameters():
            p.requires_grad_(False)
        w = base.weight
        self.A = nn.Parameter(torch.empty(r, base.in_features, device=w.device))
        self.B = nn.Parameter(torch.zeros(base.out_features, r, device=w.device))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.scale = alpha / r

    def forward(self, x):
        # The base may be in half precision, but A and B train in float32.
        out = self.base(x)
        delta = self.scale * (x.to(self.A.dtype) @ self.A.T) @ self.B.T
        return out + delta.to(out.dtype)

    @torch.no_grad()
    def merged(self) -> nn.Linear:
        w = self.base.weight
        out = nn.Linear(self.base.in_features, self.base.out_features,
                        bias=self.base.bias is not None,
                        device=w.device, dtype=w.dtype)
        out.weight.copy_(w + self.scale * self.B @ self.A)
        if self.base.bias is not None:
            out.bias.copy_(self.base.bias)
        return out
```

The order of multiplication matters. Computing $(xA^\top)B^\top$ costs $r(d_{in}+d_{out})$ per token, while forming $BA$ first would cost far more memory and time.

## Rapid-fire questions

1. **What is the rank of the sum of two LoRA updates of rank $r$?** It is at most $2r$.
2. **Which matrix starts at zero?** $B$ starts at zero, so the model is unchanged at step zero.
3. **What gradient does $A$ receive at the first step?** It is zero, because it contains $B$ as a factor.
4. **Are $A$ and $B$ unique?** No. For any invertible $M$, the pair $BM$ and $M^{-1}A$ gives the same product.
5. **Does LoRA add latency after merging?** No, because the merged layer has the same shape as the original.
6. **How many parameters does rank 8 add to a 4096 by 4096 layer?** It adds 65,536.
7. **What does LoRA save most?** It saves gradient and optimizer memory for the frozen weights.
8. **Does LoRA remove activation memory?** No. Gradient checkpointing addresses that cost.
9. **What stays in high precision in QLoRA?** The adapter matrices do, and normalization layers usually do too.
10. **Why NF4 over evenly spaced 4-bit levels?** Its levels are denser near zero, where most weights lie.
11. **What does double quantization compress?** It compresses the scale factors of the weight blocks.
12. **What extra parameter does DoRA train?** It trains one length for each weight vector.
13. **Can DoRA be merged?** Yes. The final weight is one ordinary matrix.
14. **What does AdaLoRA set to zero?** It sets the diagonal entries $\lambda_i$ with the lowest scores to zero.
15. **Can a direction removed by AdaLoRA return?** Yes, because its $\lambda_i$ can still get a gradient while the budget is changing.
16. **What does rsLoRA change?** It uses $\alpha/\sqrt{r}$ in place of $\alpha/r$.
17. **You added new tokens. Is LoRA on attention enough?** No. The new embedding rows, and often the output head, must be trained too.
18. **Why can two merged adapters interfere?** Their updates add in the same weights, and neither was trained with the other present.
19. **The adapter has no effect at inference. What do you check first?** I check that it loaded, that the layer names match, and that $B$ is not all zeros.
20. **What must be stored with an adapter?** Store the exact base version, the target layers, the rank, the scale and the tokenizer.

## Mistakes that cost points

- A candidate says that LoRA makes training as cheap as its parameter count suggests. The full forward pass still runs.
- A candidate says that QLoRA trains 4-bit weights. The 4-bit weights are frozen.
- A candidate compares ranks at a fixed $\alpha$ and forgets that the scale $\alpha/r$ changed too.
- A candidate says that LoRA always matches full fine-tuning. The result depends on the task, the data size and the target layers.
