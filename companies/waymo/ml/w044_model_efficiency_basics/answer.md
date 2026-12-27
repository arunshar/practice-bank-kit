# w044: Answer bank

Give the one-breath answer first. Then give one number, one cost and one condition under which you would choose something else.

All hardware and traffic numbers below follow from the assumptions in `question.md`. They are practice estimates and not measurements.

## The shared estimate

Every answer refers back to this section.

**Roofline:** Arithmetic intensity $I$ is the number of FLOPs done per byte moved to or from device memory. Reachable throughput is

$$
P = \min(P_{\text{peak}},\; I \cdot BW)
$$

The ridge point is $I^* = P_{\text{peak}} / BW = 312 \times 10^{12} / (2 \times 10^{12}) = 156$ FLOPs per byte. A workload below it is memory-bound, and a workload above it is compute-bound.

**Decode at batch 1:** One token needs about $2 \times 7 \times 10^9 = 14$ GFLOPs and reads 14 GB of FP16 weights, so $I \approx 1$. The memory time is $14 / 2000 = 7$ ms, and the compute time is about 0.045 ms. Decode is strongly memory-bound.

**KV cache:** Each token stores $2 \times 32 \times 4096 \times 2$ bytes, or about 0.52 MB. A sequence of 2,048 tokens stores about 1.07 GB.

**Memory budget at two precisions:**

| Weights | KV cache | Weights (GB) | Left for KV (GB) | KV per sequence (GB) | Sequences that fit |
|---|---|---:|---:|---:|---:|
| FP16 | FP16 | 14 | 58 | 1.07 | 54 |
| INT8 | FP16 | 7 | 65 | 1.07 | 60 |
| INT8 | INT8 | 7 | 65 | 0.54 | 121 |

State that grows with the batch fills the memory here. Quantizing only the weights adds six sequences. Quantizing the cache as well more than doubles the count.

**Step time at batch 54:** A step reads $14 + 58 = 72$ GB, which takes about 36 ms and yields about 1,500 tokens per second.

**Fleet size:** The load is $10^8 \times 10 / 86400 \approx 11{,}600$ requests per second on average and about 34,700 at peak. At 100 output tokens each, that is about 3.47 million tokens per second. The fleet needs about 2,300 devices for decode alone, before any headroom or prefill work.

These times are lower bounds, because no real kernel reaches full bandwidth.

## 1. Kernel fusion

**One-breath answer:** Kernel fusion merges several operations into one kernel, so intermediate values stay in registers or on-chip memory. The device no longer writes each intermediate to main memory and reads it back. It also launches fewer kernels.

**Math:** Take $y = \mathrm{relu}(a x + b)$ with scalars $a, b$ and $N$ FP16 values. Three separate kernels each read $2N$ bytes and write $2N$ bytes. One fused kernel reads $x$ once and writes $y$ once.

$$
\text{bytes: } 12N \rightarrow 4N, \qquad I: \frac{3N}{12N} = 0.25 \rightarrow \frac{3N}{4N} = 0.75
$$

The FLOPs stay the same and the traffic falls by three times. A memory-bound chain can therefore run up to three times faster.

**Intuition:** A cook who does three steps at one counter avoids two trips to the storeroom. The cooking work is the same, and the walking falls.

**Cost:** A fused kernel takes time to compile, may need more registers, and is harder to profile. Dynamic shapes can trigger recompilation. Fusion can also repeat work when an intermediate has several consumers.

**When to choose it:** Use it for chains of elementwise operations, for normalization or activation after a matrix multiply, and for attention. It gives little when one large matrix multiply already dominates the time.

**Link to the estimate:** Fusion removes intermediate traffic and temporary buffers. It does not remove the 72 GB of weights and cache that a decode step must read. Quantization or a smaller model must reduce that part.

**Next follow-up:** What stops a compiler from fusing two operations?

**Answer:** Common barriers are an intermediate that another operation or the user needs, incompatible loop shapes, a data-dependent branch, and a call into an opaque library kernel. A fused group can also exceed the register or on-chip memory limit. In PyTorch, a graph break under `torch.compile` ends the captured graph, so fusion cannot cross it.

## 2. How fusion changes the roofline verdict

**One-breath answer:** Fusion keeps the FLOPs about constant and lowers the bytes, so arithmetic intensity rises. The workload moves right on the roofline. The verdict changes only if the intensity crosses the ridge point.

**Math:** If fusion cuts traffic from $B_0$ to $B_1$, then

$$
I_1 = I_0 \cdot \frac{B_0}{B_1}, \qquad \text{speedup} = \frac{\min(P_{\text{peak}},\, I_1 BW)}{\min(P_{\text{peak}},\, I_0 BW)}
$$

**A case that does not flip:** The elementwise chain moves from 0.25 to 0.75. Both values are far below 156, so the chain is still memory-bound. It still gains the full three times.

**A case that flips:** Consider one attention head over a full sequence with $n = 4096$ and head width $d = 128$ at FP16. The two matrix products need about $4 n^2 d$ FLOPs.

- **Separate kernels:** The $n \times n$ scores are written, read by softmax, written again and read again, which moves $8n^2$ bytes. The inputs and output add $8nd$ bytes. The intensity is $nd / (2(n+d)) \approx 62$, so the work is memory-bound.
- **Fused kernel:** The kernel processes 256 query rows at a time and keeps the score tiles on chip. It rereads $K$ and $V$ for each of the 16 query tiles. Traffic is $4nd(16 + 1)$ bytes, so the intensity is $n / 17 \approx 241$. The work is now compute-bound.

The speedup is at most $156 / 62 \approx 2.5$ times, although the intensity rose by almost four times. The compute ceiling limits the rest.

**Intuition:** Widening a road helps until the factory at its end is the slowest part.

**Next follow-up:** The verdict is now compute-bound. What do you do next?

**Answer:** More bandwidth work no longer helps. I would reduce FLOPs through distillation or pruning, use a precision with a higher peak rate, or raise utilization with better tensor-core use. I would then profile again, because the roofline gives only an upper bound.

**Second follow-up:** Does a larger batch make decode compute-bound?

**Answer:** It helps at first, because the batch shares one read of the weights. Each sequence also reads its own cache, which costs about 1.07 GB and does about one FLOP per byte. The intensity is about

$$
I(B) = \frac{15.07\,B}{14 + 1.07\,B}
$$

This approaches 14 as $B$ grows, which is far below 156. Decode with this context length stays memory-bound at every batch size. Prefill processes many tokens per weight read, so it is usually compute-bound.

## 3. Contiguous and coalesced access

**One-breath answer:** Memory hardware moves fixed-size blocks and not single values. Peak bandwidth is reachable only when almost every byte of each block is used. Contiguous access does this, and scattered access pays for bytes that it discards.

**Math:**

$$
BW_{\text{useful}} \approx BW_{\text{peak}} \cdot \frac{\text{useful bytes}}{\text{bytes transferred}}
$$

A typical NVIDIA GPU groups 32 threads in a warp and uses 128-byte cache lines made of 32-byte sectors. If the 32 threads read 32 adjacent 4-byte floats, one line serves all of them. If each thread reads a float 128 bytes from the next, the load touches 32 sectors and uses 4 of every 32 bytes. Efficiency falls to 12.5%.

**Link to the estimate:** At 12.5% efficiency, 2 TB/s becomes 0.25 TB/s of useful data. The 7 ms weight read at batch 1 would take 56 ms. The model did not change, and only the layout did.

**Intuition:** A delivery truck costs the same whether it carries one box or a full load.

**What to do:** Store fields that are used together next to each other. For lidar points, a structure of arrays keeps all $z$ values contiguous. If a kernel reads only $z$ from packed 16-byte $(x, y, z, \text{intensity})$ records, it uses 25% of the bytes. Align buffers, order loops to match the layout, and avoid needless transposes. For convolutions, test the channels-last layout.

**Cost:** Converting a layout is itself a pass over memory. It pays off when the data is read several times afterward.

**Next follow-up:** Is the best layout the same on a CPU and a GPU?

**Answer:** Often it is not. A CPU thread wants its own contiguous run of data, because it walks through cache lines over time. GPU threads in a warp load at the same moment, so neighboring threads should read neighboring addresses. For a per-row task on a matrix, a CPU often prefers row-major order and a GPU can prefer column-major order.

## 4. Quantization-aware training

**One-breath answer:** Quantization-aware training (QAT) simulates low-precision rounding in the forward pass while it trains or fine-tunes the model. The weights learn to tolerate the rounding error. The deployed model then uses real low-precision values with less accuracy loss than plain post-training quantization often gives.

**Math:** With scale $s$, zero point $z$ and an integer range, the fake-quantize operation is

$$
\hat{x} = s \left( \mathrm{clamp}\!\left( \mathrm{round}(x/s) + z,\; q_{\min},\; q_{\max} \right) - z \right)
$$

Rounding has zero gradient almost everywhere. The straight-through estimator uses

$$
\frac{\partial \hat{x}}{\partial x} \approx \begin{cases} 1 & \text{inside the range} \\ 0 & \text{outside it} \end{cases}
$$

Under a uniform error model, the rounding error variance is $s^2 / 12$. One less bit doubles $s$ for a fixed range, so it makes this variance four times larger. As an example, $s = 0.1$, $z = 0$ and $x = 0.37$ give $\hat{x} = 0.4$.

**Intuition:** A musician who will perform on a cheap piano should practice on that piano.

**What it buys:** INT8 halves the FP16 bytes. With INT8 weights and cache at batch 54, a step reads 36 GB and takes about 18 ms, down from 36 ms. The fleet falls from about 2,300 to about 1,200 devices. The cache capacity rises from 54 to 121 sequences.

**What it costs:** It needs training data, a training pipeline, accelerator time and a new validation cycle. The result is tied to the chosen bit width and quantization scheme. Accuracy on rare classes can still fall.

**When to choose it:** Start with post-training quantization, because it needs only a small calibration set. Move to QAT when that loses too much accuracy, which is more likely at 4 bits or in small models. Skip it if the hardware has no fast path for the chosen format.

**Next follow-up:** Post-training INT8 loses accuracy. What do you try before QAT?

**Answer:** I would measure the sensitivity of each layer and keep the worst layers at FP16. I would use one scale per weight channel, and clip activation outliers with a percentile or error-based calibration. I would also check that the calibration set matches real traffic. QAT is the next step if the gap remains.

**Second follow-up:** Does INT8 help a compute-bound workload?

**Answer:** It helps only if the accelerator runs INT8 arithmetic faster than FP16 and the kernels use those units. Weight-only quantization that converts back to FP16 before the multiply saves bytes, but it does not raise the compute peak.

## 5. Knowledge distillation

**One-breath answer:** Knowledge distillation trains a small student model to match the outputs of a larger teacher. The soft probabilities of the teacher carry more information than a hard label. We then serve only the student.

**Math:** Let $p^T$ and $q^T$ be the teacher and student softmax outputs at temperature $T$.

$$
L = \alpha\, T^2\, \mathrm{KL}\!\left(p^T \,\|\, q^T\right) + (1 - \alpha)\, \mathrm{CE}(y, q^1)
$$

The soft-target gradient shrinks roughly as $1/T^2$, so the $T^2$ factor keeps the two terms balanced when $T$ changes. For teacher logits $(4, 2, 0)$, the probabilities are about $(0.87, 0.12, 0.02)$ at $T = 1$ and $(0.51, 0.31, 0.19)$ at $T = 4$. The higher temperature exposes how the teacher ranks the wrong classes.

**Intuition:** A hard label says "cyclist". The teacher adds that the object looked somewhat like a pedestrian and not at all like a truck.

**What it buys:** Suppose the student has half the layers at the same width. Weights, cache traffic and FLOPs all fall by about half. At batch 54 and FP16, the step falls from 36 ms to about 18 ms. INT8 on top would bring it to about 9 ms.

**What it costs:** It needs a good teacher, a full student training run and a lot of teacher inference. The student usually has lower accuracy than the teacher, and it can copy the teacher's mistakes. Rare cases need their own check.

**When to choose it:** Choose it when the model has too many FLOPs or layers, because quantization alone does not reduce operations. It also suits the case where unlabeled data is plentiful, since the teacher can label it.

**Next follow-up:** Would you choose QAT or distillation first?

**Answer:** I would let the bottleneck decide. If the workload is memory-bound and close to its target, quantization is cheaper and keeps the architecture. If it needs several times less work or is compute-bound, I would distill first and then quantize the student. The two methods combine well, and the FP16 teacher can also guide the QAT run.

**Second follow-up:** What can the student match besides output probabilities?

**Answer:** It can match hidden features, attention maps or relations between examples. Feature matching often needs a projection layer when the widths differ. For a sequence model, the student can also train on text that the teacher generates.

## 6. Contrastive learning

**One-breath answer:** Contrastive learning trains an encoder so that related pairs have similar embeddings and unrelated pairs have different ones. The pairs can come from augmentation, from time or from two sensors, so labels are not required.

**Math:** For an anchor $z_i$, its positive $z_i^+$ and a batch of $N$ candidates, the InfoNCE loss is

$$
L_i = -\log \frac{\exp(\mathrm{sim}(z_i, z_i^+)/\tau)}{\sum_{j=1}^{N} \exp(\mathrm{sim}(z_i, z_j^+)/\tau)}
$$

This is a cross-entropy loss that asks which of $N$ candidates is the true partner. A model that guesses uniformly has a loss of $\log N$, which is about 5.55 for $N = 256$. That value is a useful check at the start of training. A smaller $\tau$ puts more weight on the hardest negatives.

**Intuition:** The model plays a matching game. It must learn what makes two views the same scene, because the pixels themselves differ.

**Driving example:** A camera crop and the lidar points of the same object form a positive pair. Objects from other scenes are negatives.

**Cost:** Good results often need many negatives, so the batch can be large and activation memory grows with it. A queue of past embeddings or cached gradients can reduce that memory. The augmentations also decide what the model learns to ignore.

**Link to the estimate:** Contrastive learning does not shrink a model by itself. It can give one shared encoder for several tasks. If the embeddings are cached, a request may need only a dot product or a small head, which removes a full forward pass.

**Next follow-up:** What are false negatives, and how do you handle them?

**Answer:** A false negative is a related pair that the loss treats as unrelated. Two nearby frames of the same car are one example. I would exclude pairs from the same track or time window, use labels when they exist, or use a loss that allows several positives.

**Second follow-up:** What is collapse?

**Answer:** Collapse means that the encoder maps every input to almost the same vector. Negatives prevent it, because identical embeddings leave the loss at $\log N$. Methods without negatives need another mechanism, such as a stop-gradient with a predictor, or a variance term.

## 7. model.eval() and the evaluation harness

**One-breath answer:** `model.eval()` sets the `training` flag to false on the module and all its children. Dropout stops dropping values, and batch normalization uses its stored running statistics. It does not turn off gradients, so I pair it with `torch.inference_mode()` or `torch.no_grad()`.

**Math:** In training mode, dropout with rate $p$ computes $x \cdot m / (1 - p)$ with $m \sim \mathrm{Bernoulli}(1-p)$. The mean is $x$ and the variance is $x^2 p / (1 - p)$. In evaluation mode the output is exactly $x$. Batch normalization in evaluation mode computes

$$
y = \gamma \, \frac{x - \mu_{\text{run}}}{\sqrt{\sigma^2_{\text{run}} + \epsilon}} + \beta
$$

The running values come from training updates of the form $\mu_{\text{run}} \leftarrow (1 - m)\,\mu_{\text{run}} + m\,\mu_{\text{batch}}$. PyTorch uses $m = 0.1$ by default. This $m$ is the momentum and not the dropout mask.

**Intuition:** `eval()` changes how layers behave. `inference_mode()` changes what autograd records. They are two independent switches.

**What fails without it:** Dropout makes scores noisy. Batch normalization makes each prediction depend on the other items in the batch, and it also updates the stored statistics with test data. This changes the model during its own test.

**Link to the estimate:** `eval()` alone does not save activation memory, because autograd still keeps tensors for a backward pass. Disabling gradient recording frees them, which matters for the out-of-memory limit.

**Harness order:**

1. Load the exact artifact that will be served, including its quantized weights and fused kernels.
2. Save the current mode, call `model.eval()`, and enter `torch.inference_mode()`.
3. Fix the data version, the preprocessing and the seeds.
4. Compute quality overall and on important slices, such as night, rain and rare object classes.
5. Measure latency after warm-up, at the real batch size and load. Synchronize the accelerator before each clock read, because GPU calls return early.
6. Report P50 and P99, peak memory and quality next to the FP16 baseline.
7. Restore the saved mode if training continues, and apply pass or fail limits.

```python
import torch

def evaluate(model, loader, metric):
    was_training = model.training
    model.eval()
    try:
        with torch.inference_mode():
            for x, y in loader:
                metric.update(model(x), y)
    finally:
        model.train(was_training)
    return metric.compute()
```

This restore step sets one mode for every submodule. If some layers were frozen in evaluation mode during training, save and restore the flag of each module.

**Next follow-up:** A model scores well in training mode and badly after `model.eval()`. What do you check?

**Answer:** I suspect batch normalization first. The running statistics may be stale, or they may come from very small batches or a different data distribution. I would compare them with statistics from a fresh pass over training data. I would then recompute them, or switch to group or layer normalization. I would also check that preprocessing is the same in both modes.

**Second follow-up:** Does `model.eval()` always disable dropout?

**Answer:** It disables `nn.Dropout` modules. A direct call to `F.dropout(x, p)` uses `training=True` by default, so the author must pass `training=self.training`. Custom layers must also read the flag themselves.

## Which method fixes which limit

| Method | Bytes moved | FLOPs | Device memory | Needs training | Main risk |
|---|---|---|---|---|---|
| Kernel fusion | Fewer intermediate bytes | About the same | Fewer temporary buffers | No | Compile time and fusion barriers |
| Better layout | Fewer wasted bytes | Same | About the same | No | Conversion cost |
| QAT to INT8 | About half of FP16 | Same count, sometimes faster units | About half for quantized tensors | Yes | Accuracy on rare cases |
| Distillation | Fewer, by student size | Fewer | Less | Yes | Student quality |
| Contrastive learning | No direct change | No direct change | No direct change | Yes | False negatives |
| `eval()` with `inference_mode()` | Little direct change | About the same | Fewer saved activations | No | Wrong mode gives wrong metrics |

## Two-minute scripts

**Fusion:** "Fusion merges operations so that intermediates stay on chip. My decode step is memory-bound, so I care about bytes. In a three-step elementwise chain, fusion cuts traffic by three times at equal FLOPs. In full-sequence attention, it can move the intensity from about 62 to about 241, which crosses my ridge point of 156. After that, more bandwidth work gives nothing, and I would reduce FLOPs. The costs are compile time and harder profiling. Fusion does not shrink the weight and cache reads, so I also need quantization."

**Quantization-aware training:** "QAT inserts simulated rounding in the forward pass and passes gradients straight through it. INT8 weights and cache halve my bytes, so a 36 ms step has a new lower bound of 18 ms. The cache fits 121 sequences where 54 fit before. The cost is a training run and a new validation cycle. I would try post-training quantization with per-channel scales first, and use QAT if accuracy misses the limit."

**Distillation:** "Distillation trains a small student on the soft outputs of a large teacher. It is the method that cuts FLOPs, bytes and memory together. A student with half the layers halves my step time. The cost is a full training run, teacher inference and some accuracy. I would choose it when quantization cannot reach the target or when the work is compute-bound. I would then quantize the student and check rare classes separately."

## Rapid fire

1. **What is arithmetic intensity?** It is FLOPs divided by bytes moved to or from device memory.
2. **What is the ridge point?** It is peak FLOP/s divided by bandwidth, and it is 156 FLOPs per byte in our example.
3. **Is single-stream decode compute-bound or memory-bound?** It is memory-bound, because its intensity is about 1 at FP16.
4. **Is prefill usually compute-bound?** Yes, because many tokens share each read of the weights.
5. **Does fusion reduce FLOPs?** It usually does not. It reduces memory traffic and launch overhead.
6. **Does fusion always change the verdict?** No. An elementwise chain stays memory-bound and still runs faster.
7. **What does coalesced mean on a GPU?** Loads from the threads of a warp combine into a few memory transactions.
8. **Which layout suits a kernel that reads one field of many points?** A structure of arrays suits it, because the field is contiguous.
9. **What is the straight-through estimator?** It treats rounding as the identity function in the backward pass.
10. **What is the difference between QAT and post-training quantization?** QAT trains with simulated rounding. Post-training quantization converts a finished model and may use calibration data.
11. **Why use per-channel scales?** Weight ranges differ between channels, and one shared scale wastes precision on the small ones.
12. **How much memory do 7 billion parameters need?** They need 28 GB at FP32, 14 GB at FP16, 7 GB at INT8 and 3.5 GB at 4 bits, plus small overhead for scales.
13. **Why does the distillation loss have a $T^2$ factor?** It offsets the $1/T^2$ shrinkage of the soft-target gradients.
14. **When does distillation beat quantization?** It wins when the workload needs fewer FLOPs or fewer layers.
15. **What is the InfoNCE loss under uniform guessing?** It is $\log N$ for $N$ candidates.
16. **What does a low contrastive temperature do?** It focuses the loss on the hardest negatives, and it also makes false negatives more harmful.
17. **Does `model.eval()` disable gradients?** No. Use `torch.inference_mode()` or `torch.no_grad()` for that.
18. **Does `torch.no_grad()` disable dropout?** No. The `training` flag controls dropout.
19. **Does `model.eval()` change layer normalization?** No. Layer normalization keeps no running statistics and acts the same in both modes.
20. **What usually causes an out-of-memory error in serving?** The source points to activations and batch size. In our example the KV cache takes 58 GB and the weights take 14 GB.
21. **Which quick changes avoid that error?** You can lower the batch limit, cap the context length, or store the cache at lower precision.
22. **Why synchronize before you time a GPU?** Kernel launches are asynchronous, so the clock can stop before the work ends.
23. **Why report P99 as well as the mean?** Larger batches can raise throughput and the mean can look fine while the slowest requests miss the budget.

## Self-check

- Did you give a number with each optimization?
- Did you say what each method costs and when you would not use it?
- Did you state whether the workload was memory-bound before you chose a method?
- Did you label your model, traffic and hardware figures as assumptions?
