# x043: Answer bank for attention, LoRA, optimizers and vision transformers

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. The follow-ups are practice questions written for this bank.

**What is computed and what is recalled:** The tables with numbers come from the formulas shown here or from a small local simulation. Published findings are recalled from the literature, so say "as I remember it" when you quote them.

**Notation:** $T$ is the number of tokens, $d$ is the model width, $h$ is the number of heads, $d_k = d/h$ is the size of one head, $r$ is the LoRA rank and $P$ is the patch side in pixels.

## Plan for the call

1. Spend the first 30 minutes on one project. Give the problem, your own part, the main result and one limit.
2. Answer each concept question in 30 to 45 seconds, then offer the derivation in one line.
3. Give the reason with every fact, because two of the seven questions ask "why".
4. Use the last 10 minutes for questions about the team's research problem and how it measures success.

## 1. Self-attention

**One-breath answer:** Self-attention lets every token build its new vector as a weighted average over all tokens in the same sequence. Each token makes a query, a key and a value. The dot product of a query with each key gives a score, softmax turns the scores into weights, and the weights average the values.

**Math:** For an input $X \in \mathbb{R}^{T \times d}$,

$$
Q = XW_Q, \qquad K = XW_K, \qquad V = XW_V
$$

$$
\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V
$$

The softmax runs over the keys, so each row of weights sums to 1. The weight matrix has shape $T \times T$. With several heads, each head has its own projections of size $d/h$, and a final matrix $W_O$ mixes the joined outputs:

$$
\mathrm{MHA}(X) = \mathrm{Concat}(\mathrm{head}_1, \dots, \mathrm{head}_h)\,W_O
$$

The four projections hold about $4d^2$ weights for any number of heads. The time cost is $O(Td^2 + T^2d)$, and a direct implementation stores $hT^2$ attention weights.

**Worked example:** Let the three tokens be $(1,0)$, $(0,1)$ and $(1,1)$, and let all three projections be the identity. The first token has raw scores $1, 0, 1$. After division by $\sqrt{2}$ and softmax, its weights are about $0.401, 0.198, 0.401$. Its output is about $(0.802, 0.599)$.

**Intuition:** The query says what a token is looking for. The key says what a token offers, and the value is the content that it hands over.

```python
import numpy as np

def self_attention(X, Wq, Wk, Wv, causal=False):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    scores = Q @ K.T / np.sqrt(K.shape[-1])
    if causal:
        future = np.triu(np.ones(scores.shape, dtype=bool), k=1)
        scores = np.where(future, -np.inf, scores)
    scores = scores - scores.max(axis=-1, keepdims=True)   # avoids overflow
    weights = np.exp(scores)
    weights /= weights.sum(axis=-1, keepdims=True)
    return weights @ V, weights
```

**Next follow-up:** Does self-attention know the order of the tokens?

**Answer:** No. If you permute the input tokens, the outputs permute in the same way. The model therefore needs position information, such as learned position vectors or rotary embeddings. A causal mask also breaks this symmetry, because it depends on position.

**Second follow-up:** Why use several heads?

**Answer:** One head produces one set of weights per token, so it must blend different relations. Several heads can follow different relations at about the same parameter count and compute.

**Third follow-up:** How does cross-attention differ?

**Answer:** The formula is the same. The queries come from one sequence, and the keys and values come from another.

## 2. Why the scores are divided by the square root of the dimension

**One-breath answer:** The variance of a dot product grows in proportion to $d_k$. Large scores push softmax toward a one-hot output, and its gradient is then close to zero. Dividing by $\sqrt{d_k}$ keeps the variance near 1, so the model can learn from the start.

**Math:** Let the entries of $q$ and $k$ be independent with mean 0 and variance 1. Then

$$
\mathrm{Var}(q \cdot k) = \sum_{i=1}^{d_k}\mathrm{Var}(q_i k_i) = d_k, \qquad \mathrm{Var}\!\left(\frac{q \cdot k}{\sqrt{d_k}}\right) = 1
$$

The derivative of softmax with weights $p$ and scores $s$ is

$$
\frac{\partial p_i}{\partial s_j} = p_i(\delta_{ij} - p_j)
$$

Every entry goes to 0 as $p$ approaches a one-hot vector.

**Numeric check:** A local simulation drew 2,000 random queries with 16 keys each. The trace column is the sum of $p_i(1-p_i)$, which measures how much gradient can pass.

| $d_k$ | Scores | Variance | Mean largest weight | Mean Jacobian trace |
|---|---|---|---|---|
| 8 | raw | 8.03 | 0.556 | 0.578 |
| 64 | raw | 63.76 | 0.841 | 0.224 |
| 512 | raw | 510.82 | 0.941 | 0.083 |
| 512 | scaled | 0.99 | 0.247 | 0.868 |

**Intuition:** The divisor acts as a softmax temperature. It keeps the first attention pattern soft, so many tokens still receive gradient.

**Next follow-up:** Why not divide by $d_k$?

**Answer:** The standard deviation of the dot product is $\sqrt{d_k}$, so that is the factor that gives unit variance. Dividing by $d_k$ would give a variance of $1/d_k$. The scores would be almost equal, and attention would start close to a plain average.

**Second follow-up:** Is it $d_k$ or the model width?

**Answer:** It is the head size $d_k$, because the dot product sums over $d_k$ terms. With $d = 768$ and 12 heads, the divisor is $\sqrt{64} = 8$.

**Third follow-up:** Does the assumption hold after training?

**Answer:** It holds only roughly, and mainly near initialization. The model can later learn larger projections when it needs sharp attention. Some models also normalize the queries and keys to keep the scores bounded.

## 3. LoRA and its benefits

**One-breath answer:** LoRA freezes the pretrained weights and learns a small low-rank correction for chosen linear layers. It trains far fewer parameters, uses less memory, and gives a small adapter file for each task. After training, the correction can be merged into the weights, so serving has no extra cost.

**Math:**

$$
h = W_0x + \frac{\alpha}{r}BAx, \qquad A \in \mathbb{R}^{r \times d_{in}}, \quad B \in \mathbb{R}^{d_{out} \times r}
$$

One layer trains $r(d_{in}+d_{out})$ parameters, where the full matrix has $d_{in}d_{out}$. For a 4096 by 4096 layer with $r = 16$, LoRA trains 131,072 parameters against 16,777,216. That is about 0.78%.

**Initialization:** $A$ starts random and $B$ starts at zero, so the first forward pass equals the pretrained model. $A$ gets no gradient at the first step, because its gradient contains $B$ as a factor. It starts to learn once $B$ has moved.

**Benefits:**

1. It cuts gradient and optimizer memory, which question 4 explains.
2. One base model can serve many tasks, because each adapter is small and easy to swap.
3. The merged model has the same shape and the same latency as the original.
4. The low-rank limit often reduces overfitting and forgetting on small datasets.

**Limits:** The full forward pass still runs, so training time falls much less than the parameter count. LoRA can also trail full fine-tuning when the task is far from the pretraining data.

**Intuition:** The pretrained model already holds most of the needed features. $A$ picks $r$ directions of the input to read, and $B$ decides how each one changes the output.

**Next follow-up:** How do you choose the rank and the layers?

**Answer:** I start with rank 8 or 16 on all attention and MLP linear layers, and I tune the learning rate first. If the training loss stays high, I raise the rank. I also watch the scale $\alpha/r$, because raising the rank at a fixed $\alpha$ makes the scale smaller.

**Second follow-up:** Why not start both matrices at zero?

**Answer:** Each gradient contains the other matrix as a factor. Both gradients would be zero, and training would never start.

**Third follow-up:** When would you choose full fine-tuning?

**Answer:** I would choose it for a large change of domain with plenty of data and compute. I would also choose it when quality keeps rising up to the highest rank that I can afford.

## 4. Why LoRA lowers GPU memory

**One-breath answer:** Training memory holds weights, gradients, optimizer states and activations. LoRA keeps the frozen weights in memory, but it stores gradients and optimizer states only for the small adapter. With Adam, those states are most of the memory per parameter, so the saving is large.

**Math:** Mixed-precision training with Adam uses about 16 bytes for each trained parameter.

| Item | Bytes per trained parameter | Bytes per frozen parameter |
|---|---|---|
| Weight in 16 bits | 2 | 2 |
| Gradient in 16 bits | 2 | 0 |
| Master weight in 32 bits | 4 | 0 |
| Two Adam moments in 32 bits | 8 | 0 |
| Total | 16 | 2 |

For $N$ base parameters and $n$ adapter parameters, the memory before activations is

$$
M_{\text{full}} \approx 16N, \qquad M_{\text{LoRA}} \approx 2N + 16n
$$

**Worked example:** Take a 7B model with 32 layers and width 4096. Put rank 16 on the query and value projections. The adapter has $2 \cdot 32 \cdot 16 \cdot 8192 = 8{,}388{,}608$ parameters, or about 0.12% of the base. Here GB means $10^9$ bytes.

| Method | Memory before activations |
|---|---|
| Full fine-tuning | about 112 GB |
| LoRA on a 16-bit base | about 14.1 GB |
| LoRA on a 4-bit base (QLoRA, 4.127 bits per weight) | about 3.7 GB |

**Intuition:** A weight that never changes needs no gradient and no optimizer history. You pay the full training cost only for the weights that you edit.

**Next follow-up:** Does LoRA reduce activation memory?

**Answer:** It reduces it only a little. Gradients must still pass through the frozen layers to reach the earlier adapters, so most intermediate values are kept. A frozen linear layer without an adapter does not need its input saved. An adapted layer does need it, because the gradient of $A$ uses $x$. Gradient checkpointing, a smaller batch or a shorter sequence reduces this part.

**Second follow-up:** Does LoRA save memory at inference?

**Answer:** It does not for one task, because the full base model is still loaded. It does when many tasks share one base, because each extra task adds only its adapter.

**Third follow-up:** Why does QLoRA save even more?

**Answer:** LoRA leaves the 16-bit base as the largest item. QLoRA stores that base in 4 bits and trains the adapter in higher precision. The price is extra work to dequantize the weights at each step.

## 5. Adam and SGD

**One-breath answer:** SGD uses one learning rate for every parameter and steps along the minibatch gradient. Adam keeps a running mean of the gradient and of its square, so each parameter gets its own step size. Adam needs less tuning and suits transformers. SGD with momentum uses less memory and often generalizes as well or better on CNNs.

**Math:** SGD with momentum is

$$
u_t = \mu u_{t-1} + g_t, \qquad \theta_t = \theta_{t-1} - \eta u_t
$$

Adam works per coordinate:

$$
m_t = \beta_1 m_{t-1} + (1-\beta_1)g_t, \qquad v_t = \beta_2 v_{t-1} + (1-\beta_2)g_t^2
$$

$$
\hat m_t = \frac{m_t}{1-\beta_1^t}, \qquad \hat v_t = \frac{v_t}{1-\beta_2^t}, \qquad \theta_t = \theta_{t-1} - \eta\,\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}
$$

| Point | SGD with momentum | Adam |
|---|---|---|
| Step size | One rate for all parameters | Scaled for each parameter |
| Effect of a larger gradient scale | The step grows with it | The step barely changes |
| Extra state per parameter | One value | Two values |
| Tuning | Sensitive to the rate and the schedule | Works over a wider range |
| Typical use | CNNs for vision | Transformers and sparse features |

**Worked example:** Take $f(x,y) = \tfrac{1}{2}(100x^2 + y^2)$ from the point $(1,1)$. Plain SGD diverges once $\eta > 2/100$, so the steep $x$ direction limits the rate. With $\eta = 0.019$, one step moves $x$ to $-0.9$ but moves $y$ only to $0.981$. Adam with $\eta = 0.02$ moves both to about $0.98$, because it divides out the gradient scale.

**Intuition:** SGD trusts the size of the gradient. Adam mostly trusts its sign and its consistency, so a steady gradient gives a full step and a noisy one gives a small step.

**Next follow-up:** Why does Adam need bias correction?

**Answer:** Both averages start at zero, so the early values are too small. With a constant mean gradient, $\mathbb{E}[m_t] = (1-\beta_1^t)\,\mathbb{E}[g]$, and the division removes that factor. Without it, the first step would be about $0.1/\sqrt{0.001} \approx 3.16$ times too large.

**Second follow-up:** What does AdamW change?

**Answer:** In Adam with an L2 penalty, the decay term is divided by $\sqrt{\hat v_t}$, so weights with large gradients decay less. AdamW subtracts $\eta\lambda\theta_{t-1}$ directly, so every weight shrinks at the same relative rate. For plain SGD the two forms are equivalent after rescaling $\lambda$.

**Third follow-up:** Why do transformers usually train with Adam?

**Answer:** Gradient sizes differ a lot between embeddings, attention and normalization layers, so one global rate fits badly. The gradient noise also tends to have heavy tails, and the per-coordinate scaling limits its effect. This is mostly an empirical result, and I would tune both before I claim a winner.

## 6. ViT and CNN: strengths and weaknesses

**One-breath answer:** A CNN builds in locality and translation equivariance, so it learns well from less data and works well at high resolution. A ViT has weaker built-in assumptions and can relate any two patches from the first layer. It usually needs large pretraining or strong augmentation, and then it scales very well.

**Math:** A ViT cuts an $H \times W$ image into $N = HW/P^2$ patches and projects each one to a token:

$$
z_0 = [x_{\text{cls}};\ x_1E;\ \dots;\ x_NE] + E_{\text{pos}}, \qquad E \in \mathbb{R}^{(P^2C)\times d}
$$

Attention costs $O(N^2d)$ per layer. A convolution with kernel size $k$ costs $O(HWk^2C_{in}C_{out})$, which grows only linearly with the number of pixels. With stride 1, $L$ stacked layers see a window of only

$$
R = 1 + L(k-1)
$$

Ten layers with $k = 3$ therefore see 21 pixels across. Strides and pooling make this window grow faster.

| Point | CNN | ViT |
|---|---|---|
| Built-in assumptions | Local filters shared over positions | Patches and shared token layers only |
| Data need | Works on small and medium datasets | Needs large data, distillation or strong augmentation |
| Global context | Grows with depth | Available in the first layer |
| High resolution | Cost is linear in pixels | Global attention is quadratic in tokens |
| Feature maps | Several scales, which suits detection | One scale in the plain model |
| Position handling | Built into the filters | Needs position embeddings |
| Multimodal use | Needs an adapter to make tokens | Outputs tokens that join easily with text |
| Pretraining by masking | Awkward, because filters slide over masked areas | Natural, because masked patches can be dropped |

**Intuition:** A CNN is told that nearby pixels matter and that a pattern means the same thing everywhere. A ViT must learn much of this from data, but it is free to learn other relations too.

**Next follow-up:** You have 10,000 labeled images. Which one do you choose?

**Answer:** I would fine-tune a pretrained model of either type, because pretraining matters more than the architecture here. If I had to train from scratch, I would choose a CNN. I would compare both on the same validation set at equal latency.

**Second follow-up:** Which models sit between the two?

**Answer:** Swin computes attention inside shifted windows, so its cost is linear in the number of tokens, and it builds several scales. ConvNeXt is a CNN with design choices taken from transformers. Hybrid models use convolution layers first and attention later.

**Third follow-up:** Is a CNN exactly translation invariant?

**Answer:** No. Convolution with stride 1 is translation equivariant, apart from the borders. Strides and pooling break this for small shifts. Global pooling adds approximate invariance at the end.

## 7. What determines the ViT patch size

**One-breath answer:** Patch size trades detail against cost. Smaller patches keep fine detail but create more tokens, and the token count grows as $1/P^2$. I choose it from the size of the objects, the image resolution, the task, the compute and latency budget, and the pretrained checkpoint that I want to use.

**Math:** The token count and the main compute terms for $L$ layers are

$$
N = \frac{HW}{P^2}, \qquad \text{MACs} \approx L\left(12Nd^2 + 2N^2d\right)
$$

Halving $P$ gives 4 times the tokens. The first term grows 4 times and the attention term grows 16 times. The table uses the ViT-Base shape ($d = 768$, 12 layers, 12 heads) and includes the class token and the patch projection.

| Image side | $P$ | Patches | Total GMACs | Attention term | Stored attention weights |
|---|---|---|---|---|---|
| 224 | 32 | 49 | 4.4 | 0.05 | 0.4 million |
| 224 | 16 | 196 | 17.6 | 0.7 | 5.6 million |
| 224 | 14 | 256 | 23.2 | 1.2 | 9.5 million |
| 224 | 8 | 784 | 78.1 | 11.4 | 88.7 million |
| 384 | 16 | 576 | 55.5 | 6.1 | 47.9 million |

The last column counts the weights for one image over all layers in a direct implementation. Memory-efficient attention avoids storing them. The parameter count stays near 86 to 88 million in every row, so patch size changes compute and memory far more than model size.

**The factors:**

1. **Detail:** An object smaller than one patch is mixed into a single token. Small text, faces and thin structures need small patches.
2. **Resolution:** The useful quantity is the number of patches per image. A larger image with the same $P$ also gives more tokens.
3. **Task:** Classification accepts coarse patches. Segmentation and detection need a finer grid.
4. **Budget:** Training memory, latency and batch size all limit the token count.
5. **Data:** Longer sequences cost more per example. With limited compute, the choice competes with training longer or using a larger model.
6. **Token width:** A patch holds $3P^2$ raw values. That is 768 for $P=16$ and 3,072 for $P=32$. With $d = 768$, the larger patch must be compressed at the first layer.
7. **Checkpoint:** A pretrained model fixes $P$. The image side should be a multiple of it.
8. **Video:** The patch also has a length in time, so the token count depends on the number of frames too.

**Intuition:** Patch size sets the size of the smallest unit that attention can see. Attention can relate two patches, but only the patch projection can separate pixels inside one patch.

**Next follow-up:** You fine-tune at a higher resolution with the same patch size. What must change?

**Answer:** The patch projection still works, but there are more patches than learned positions. I keep the class position, reshape the other position vectors to their grid, and interpolate them to the new grid. From 224 to 384 pixels with $P=16$, the grid goes from 14 by 14 to 24 by 24.

**Second follow-up:** Can you change the patch size of a trained model?

**Answer:** You can resize the projection filters and the position vectors, but quality usually drops until you fine-tune. FlexiViT trains with random patch sizes, so one model works at several sizes.

**Third follow-up:** How do you get fine detail without the full cost?

**Answer:** I can use windowed attention, merge or drop tokens that carry little information, or use a small convolutional stem with overlap. Another way is to process a coarse view of the full image and fine crops of the important areas.

## Rapid-fire questions

1. **What is the shape of the attention weight matrix?** It is $T \times T$ for each head.
2. **Over which axis does softmax run?** It runs over the keys, so each row sums to 1.
3. **What happens if you remove the values and average the inputs directly?** The model loses the choice of what content each token passes on.
4. **Is self-attention linear in the input?** No. The weights depend on the input through a product and a softmax.
5. **Where does the causal mask go?** It sets future scores to $-\infty$ before the softmax.
6. **What is the variance of $q \cdot k$ for $d_k = 64$ with unit-variance entries?** It is 64, so the standard deviation is 8.
7. **What does the scale factor protect?** It protects the gradient through the softmax.
8. **Which LoRA matrix starts at zero?** $B$ does.
9. **How many parameters does rank 8 add to a 768 by 768 layer?** It adds $8 \cdot 1536 = 12{,}288$.
10. **What is the rank of the LoRA update?** It is at most $r$.
11. **Does merged LoRA add latency?** No, because the layer keeps its original shape.
12. **What does LoRA save most with Adam?** It saves the gradients, master weights and two moments of the frozen parameters.
13. **Does LoRA help as much with plain SGD?** The saving is smaller, because plain SGD has no moment buffers.
14. **How many extra values does Adam store per parameter?** It stores two.
15. **How large is Adam's first step?** It is about $\eta$ per coordinate, for almost any gradient size.
16. **What does $\epsilon$ do in Adam?** It prevents division by zero and limits steps when gradients are tiny.
17. **Why use learning rate warmup with Adam?** The second-moment estimate rests on few gradients at first, so early steps are unreliable.
18. **How many patches does a 224 pixel image give with $P = 16$?** It gives 196 patches, and 197 tokens with the class token.
19. **How can you implement the patch projection?** Use a convolution with kernel size $P$ and stride $P$.
20. **You halve the patch side. What happens to the attention term?** It grows about 16 times.
21. **Does patch size change the parameter count much?** No. It changes only the patch projection and the position table.
22. **Is a class token required?** No. Averaging the patch tokens also works.
23. **Why does a ViT need position embeddings?** Without them, attention cannot tell where a patch came from.
24. **Can you apply LoRA to a ViT?** Yes. Its attention and MLP layers are linear layers, so the method is the same.

## Mistakes that cost points

- A candidate says that the scale factor only prevents numeric overflow. The main reason is the vanishing softmax gradient.
- A candidate divides by the square root of the model width. The right size is the head size.
- A candidate says that LoRA shrinks the model. The base model stays in memory at full size.
- A candidate says that Adam always generalizes worse than SGD. The result depends on the model, the weight decay and the tuning.
- A candidate says that ViT always beats CNN. The result depends on the data, the pretraining and the resolution.
- A candidate gives patch size as a pure accuracy choice and never mentions the token count.
