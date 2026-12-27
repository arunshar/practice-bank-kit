# a176 answer bank: Compute-bound or memory-bound analysis of one MLP layer

**Notation:** $B$ is the batch size and $D = 4096$. $P = 10^{14}$ FLOP/s is peak compute, and $\beta = 10^{12}$ bytes/s is HBM bandwidth.

**Provenance:** The reported model covers the assumptions, the two time formulas, the four times, the two verdicts and the crossover near 108. This bank derived everything else from the same formulas.

## The 60-second answer

I assume a square BF16 weight matrix, one weight read from HBM per call, a fused epilogue, and perfect overlap of compute and data movement. The matrix multiply costs $2BD^2$ FLOPs. The HBM traffic is $2D^2 + 6BD + 2D$ bytes. The weights take 33.55 MB, so they do not fit in the 25 MB SRAM.

| | Batch 1 | Batch 256 |
|---|---|---|
| FLOPs | 33,554,432 | 8,589,934,592 |
| HBM bytes | 33,587,200 | 39,854,080 |
| Compute time | 0.336 us | 85.9 us |
| Memory time | 33.6 us | 39.9 us |
| Latency with overlap (max) | 33.6 us | 85.9 us |
| Latency without overlap (sum) | 33.9 us | 125.8 us |
| Arithmetic intensity | 0.999 FLOP/byte | 215.5 FLOP/byte |
| Verdict | memory-bound | compute-bound |

The machine can do 100 FLOPs in the time that it moves one byte. Batch 1 does about 1 FLOP per byte, so memory limits it. Batch 256 does about 216 FLOPs per byte, so compute limits it. The bound changes at batch 108.

## How to run the round

1. **State assumptions (1 minute):** Cover the shape of W, the data type, where the weights live, fusion, and overlap. Ask whether the interviewer wants different ones.
2. **Check what fits (30 seconds):** Compare the 33.55 MB of weights with the 25 MB of SRAM. This check decides whether weight traffic exists.
3. **Count FLOPs, then bytes (2 minutes):** Keep both as formulas in $B$ before you insert numbers.
4. **Divide and compare (2 minutes):** Fill the table above.
5. **Prove the bound (2 minutes):** Compare intensity with machine balance, then show that the verdict survives weaker assumptions.
6. **Say what you would do about it (1 minute):** Batch more or shrink the weights at batch 1. Raise compute throughput at batch 256.

## Concepts

### 1. State assumptions first

**One-breath answer:** The prompt does not fix the shape of W or where the weights live, so the numbers mean nothing until I state both.

**Math:** The four choices that move the answer are the size of W, the bytes per element, the number of weight reads per call, and the number of activation transfers. With $s$ bytes per element, the traffic is

$$
Q = s\,(D^2 + 3BD + D)
$$

and BF16 gives $s = 2$.

**Intuition:** A time estimate is a count divided by a rate. The rates are given, so all the risk sits in the counts.

**Next follow-up:** Which assumption matters most?

**Answer:** The weight read matters most. At batch 1 it is 33.55 MB of the 33.59 MB total. If the weights already sat in SRAM, the batch 1 verdict would change.

### 2. The SRAM capacity check

**One-breath answer:** The BF16 weights take 33.55 MB, which is more than 25 MB of SRAM, so every call must fetch weights from HBM.

**Math:**

$$
2D^2 = 2 \times 4096^2 = 33{,}554{,}432 \text{ bytes} = 33.55 \text{ MB} = 32 \text{ MiB}
$$

The activations are small by comparison. At batch 256, X, the residual and Y take $2BD = 2.10$ MB each, or 6.29 MB together.

**Intuition:** X stays on the chip while W streams past it in blocks of columns. Each block finishes some columns of Y, so the chip reads W once and never spills partial sums.

**Next follow-up:** Does reading 25 MB as 25 MiB change anything?

**Answer:** It does not. 25 MiB is 26.21 MB, which is still below 33.55 MB. I label the units because the gap is about 5%, and it could matter in a closer case.

### 3. Compute time

**One-breath answer:** The matrix multiply costs $2BD^2$ FLOPs, so compute time grows linearly with batch size.

**Math:** Each of the $BD$ outputs needs $D$ multiplies and $D-1$ adds. The bias supplies one more add, so the total is exactly $2BD^2$.

$$
t_{\text{comp}} = \frac{2BD^2}{P}
$$

$$
B=1:\ \frac{3.355 \times 10^{7}}{10^{14}} = 0.336\ \mu s
\qquad
B=256:\ \frac{8.590 \times 10^{9}}{10^{14}} = 85.9\ \mu s
$$

**Intuition:** Every row of X touches every weight once, so twice the rows means twice the work.

**Next follow-up:** What if the vendor counts one multiply-add as one operation?

**Answer:** Then the work is $BD^2$ and both compute times halve, to 0.168 us and 42.9 us. Batch 256 stays compute-bound, but only just, because memory time is 39.9 us with fusion. Without fusion it would be memory-bound (concept 8). The crossover moves to about batch 235, so I always state the convention.

### 4. Elementwise work

**One-breath answer:** GELU and the residual add are about a tenth of a percent of the work, so I leave them out and say so.

**Math:** Let one GELU cost $c$ FLOPs. The residual adds one more FLOP per element, and the bias is already counted. The ratio to the matrix multiply is

$$
\frac{(c+1)BD}{2BD^2} = \frac{c+1}{2D}
$$

With an assumed $c = 10$, the ratio is $11/8192$, or 0.13%.

**Intuition:** The matrix multiply does about $2D$ operations per output element, while the epilogue does a handful.

**Next follow-up:** When does the elementwise part matter in practice?

**Answer:** It matters when the epilogue is not fused, because each separate operation reads and writes its whole tensor. It also matters when GELU runs on a much slower vector unit than the matrix unit.

### 5. Memory time

**One-breath answer:** The traffic is one read of the weights plus three activation transfers plus the bias, and only the activation part grows with batch size.

**Math:**

$$
Q = \underbrace{2D^2}_{W} + \underbrace{2BD}_{X} + \underbrace{2BD}_{\text{residual}} + \underbrace{2BD}_{Y} + \underbrace{2D}_{\text{bias}} = 2D^2 + 6BD + 2D
$$

$$
t_{\text{mem}} = \frac{Q}{\beta}
$$

$$
B=1:\ \frac{33{,}587{,}200}{10^{12}} = 33.6\ \mu s
\qquad
B=256:\ \frac{39{,}854{,}080}{10^{12}} = 39.9\ \mu s
$$

**Intuition:** The weight read is a fixed fee per call. A batch of 256 shares that fee, so memory time rises by only 19% for 256 times the work.

**Next follow-up:** What if X and the residual are the same tensor, as in a true skip connection?

**Answer:** Then the chip reads it once and the activation term drops to $4BD$. Batch 256 traffic falls to 37.8 MB, or 37.8 us, and neither verdict changes.

### 6. Latency with and without overlap

**One-breath answer:** With perfect overlap the latency is the larger time, and without overlap it is the sum, so I report them as two separate models.

**Math:**

$$
\max(t_{\text{comp}}, t_{\text{mem}}) \;\le\; T \;\le\; t_{\text{comp}} + t_{\text{mem}} \;\le\; 2\max(t_{\text{comp}}, t_{\text{mem}})
$$

Batch 1 lies between 33.6 us and 33.9 us. Batch 256 lies between 85.9 us and 125.8 us.

**Intuition:** With overlap, the chip fetches the next block of W while it computes on the current one. The slower of the two activities sets the pace.

**Next follow-up:** Which model is closer to real hardware?

**Answer:** A well-tiled kernel with prefetch or double buffering comes close to the max. Launch cost, synchronization and imperfect prefetch add time on top. The sum ignores those fixed costs too, so it bounds this model and not a real measurement.

### 7. Arithmetic intensity and machine balance

**One-breath answer:** Intensity is the FLOPs per byte that the layer needs, balance is the FLOPs per byte that the chip supplies, and comparing them gives the bound.

**Math:**

$$
I(B) = \frac{2BD^2}{2D^2 + 6BD + 2D} = \frac{BD}{D + 3B + 1}
\qquad
I^* = \frac{P}{\beta} = 100\ \text{FLOP/byte}
$$

$$
I(1) = \frac{4096}{4100} = 0.999
\qquad
I(256) = \frac{1{,}048{,}576}{4865} = 215.5
$$

The roofline model gives the attainable rate:

$$
R = \min(P,\ \beta I)
$$

Batch 1 reaches about 1 TFLOP/s, which is 1% of peak. Batch 256 can reach the full 100 TFLOP/s.

**Intuition:** At batch 1 each 2-byte weight is used for one multiply and one add, so the layer does about 1 FLOP per byte. Batching reuses each weight $B$ times.

**Next follow-up:** Does intensity grow forever with batch size?

**Answer:** It does not. As $B$ grows, $I(B)$ approaches $D/3 = 1365$, because activation traffic then dominates. The model also needs X to stay in SRAM, and X alone fills 25 MB at about 3,051 rows. Beyond that the chip must split the batch and read W again for each piece.

### 8. The proof

**One-breath answer:** The layer is compute-bound exactly when its intensity is at least 100 FLOPs per byte, and the two batch sizes sit far on opposite sides of that line.

**Math:** The definition and one step of algebra give

$$
t_{\text{comp}} \ge t_{\text{mem}} \iff \frac{F}{P} \ge \frac{Q}{\beta} \iff \frac{F}{Q} \ge \frac{P}{\beta} \iff I(B) \ge 100
$$

Since $I(1) = 0.999 < 100$, batch 1 is memory-bound. Since $I(256) = 215.5 > 100$, batch 256 is compute-bound.

The verdicts also hold under weaker assumptions, which makes the proof stronger.

- **Batch 1, best case for memory:** Suppose SRAM is already full of weights from the previous call. At least $33.55 - 25 = 8.55$ MB must still come from HBM. That takes 8.55 us, which is about 25 times the 0.336 us of compute. The layer is still memory-bound.
- **Batch 256, worst case for memory:** Suppose nothing is fused. The three intermediates (after the multiply, after the bias and after GELU) are each written and read back, which adds $12BD$ bytes. The traffic becomes $2D^2 + 18BD + 2D = 52.4$ MB, or 52.4 us. That is still below 85.9 us, so the layer is still compute-bound.

**Limit of the proof:** The batch 256 check still uses 2 FLOPs per multiply-add. If the 100 TFLOP/s figure counted one multiply-add as one operation, compute time would be 42.9 us. The fused layer would stay compute-bound against 39.9 us, but the unfused layer would become memory-bound against 52.4 us.

**Intuition:** A verdict that survives a kinder and a harsher memory assumption is safer than one that rests on a single guess. It still depends on the shape of W and on the FLOP convention.

**Next follow-up:** What would break the batch 1 verdict?

**Answer:** Weights that fit in SRAM would break it. INT8 weights take 16.8 MB, so they could stay on the chip between calls. Memory time then falls to about 0.03 us and the layer becomes compute-bound.

### 9. The crossover batch size

**One-breath answer:** Setting the two times equal gives about 107.9, so batch 107 is memory-bound and batch 108 is compute-bound.

**Math:** Set $I(B) = I^*$ and solve for $B$:

$$
\frac{BD}{D + 3B + 1} = I^*
\;\Rightarrow\;
B^* = \frac{I^*(D+1)}{D - 3I^*} = \frac{409{,}700}{3796} = 107.9
$$

As a check, $I(107) = 99.2$ and $I(108) = 100.06$.

**Intuition:** If activation traffic were free, each weight would need 100 uses and the answer would be about 100. The activation bytes push it up to 108.

**Next follow-up:** Can a layer stay memory-bound at every batch size?

**Answer:** It can when $D \le 3I^*$, which is 300 here. The intensity limit $D/3$ then never exceeds the balance. Narrow layers on compute-heavy chips behave this way.

### 10. Latency against throughput

**One-breath answer:** Going from batch 1 to batch 256 makes a call 2.6 times slower and raises throughput 100 times.

**Math:**

$$
\text{throughput} = \frac{B}{T}:\quad \frac{1}{33.6\ \mu s} \approx 29{,}800/s
\qquad
\frac{256}{85.9\ \mu s} \approx 2.98 \times 10^{6}/s
$$

At batch 108 the latency is 36.2 us, which is only 8% above batch 1.

**Intuition:** Below the crossover, extra rows are nearly free because the chip is waiting for weights anyway. Above it, throughput is flat and each extra row only adds latency.

**Next follow-up:** Which batch size would you run?

**Answer:** I would start near the crossover, because it gets close to full throughput for almost no added layer latency. I would then subtract the time that requests wait for a batch to fill, and check the result against the latency target.

## Answers to the practice probes

1. **Crossover:** The formula is $B^* = I^*(D+1)/(D - 3I^*)$, which gives 107.9. Concept 9 has the derivation.
2. **Partly cached W at batch 1:** The layer stays memory-bound, because at least 8.55 MB must still be fetched. Concept 8 has the numbers.
3. **Unfused operations at batch 256:** The layer stays compute-bound at 85.9 us against 52.4 us of memory time. This needs the convention of 2 FLOPs per multiply-add.
4. **Quantized weights:** Assume that compute stays in BF16 and that conversion is free. With streamed weights, batch 1 memory time falls to 16.8 us for INT8 and 8.4 us for INT4. The crossover falls to about 54 and about 27. Both sizes also fit in SRAM, so a chip that keeps them there removes the weight traffic completely.
5. **D to 4D to D block:** The two matrices take $16D^2 = 268$ MB, and the work is $16BD^2$ FLOPs. The hidden activation is 8.4 MB at batch 256, so it stays in SRAM. Batch 1 takes 2.7 us of compute and 268.5 us of memory. Batch 256 takes 687 us of compute and 275 us of memory. The verdicts are the same, and the crossover is about 101.
6. **Hardware upgrades:** Batch 1 needs more HBM bandwidth or enough SRAM to hold W, and doubling bandwidth halves its latency to 16.8 us. Batch 256 needs more compute. Doubling peak compute gives 42.9 us, which is still just above its 39.9 us of memory time.
7. **Confirming on a real chip:** Sweep the batch size and plot latency. The curve is nearly flat while memory limits the layer, and it becomes a straight line through the origin when compute does. Then read the counters for HBM bandwidth and matrix-unit utilization. As a second test, lower the compute clock alone, because a memory-bound layer should barely slow down.
8. **Prefill and decode:** Decode handles one new token per sequence, so $B$ is the number of active sequences and small batches are memory-bound. Prefill handles the whole prompt, so one 512-token prompt already gives 512 rows and is compute-bound. This is why continuous batching helps decode. Attention adds KV-cache reads, which this layer does not have.

## Common mistakes

- **Mixing models:** Some candidates quote the max for one batch size and the sum for the other. Choose one model per table.
- **Skipping the capacity check:** The analysis needs a reason for the weight read, and the reason is that 33.55 MB exceeds 25 MB.
- **Forgetting the factor of 2:** One factor of 2 is FLOPs per multiply-add, and the other is bytes per BF16 value. They are unrelated, although they make the batch 1 FLOPs equal the weight bytes.
- **Forgetting transfers:** Count the residual read and the output write as well as the input read.
- **Claiming that peak is reachable:** Real kernels reach a fraction of both peaks. Say that these times are lower bounds.

## Rapid-fire

1. **What is the machine balance?** It is 100 TFLOP/s divided by 1 TB/s, or 100 FLOPs per byte.
2. **How large is W in BF16?** It is 33,554,432 bytes, which is 33.55 MB or 32 MiB.
3. **Does W fit in SRAM?** It does not, because SRAM holds 25 MB.
4. **How many FLOPs does batch 1 need?** It needs 33,554,432 FLOPs.
5. **How many FLOPs does batch 256 need?** It needs 8,589,934,592 FLOPs.
6. **Why does batch 1 have an intensity near 1?** Each 2-byte weight takes part in one multiply and one add.
7. **What fraction of peak does batch 1 reach?** It reaches about 1%.
8. **How busy is HBM at batch 256?** It is busy about 46% of the time, which is 39.9 us out of 85.9 us.
9. **What is the largest possible intensity in this model?** The limit is $D/3$, or about 1365 FLOPs per byte.
10. **What bandwidth would balance batch 1?** It would need about 100 TB/s.
11. **What bandwidth does batch 256 need at full speed?** It needs about 0.46 TB/s.
12. **Does more SRAM help batch 1?** It helps a lot if W fits and stays there between calls. A small increase below that size helps only in proportion to the weights that it keeps.
13. **Does a faster matrix unit help batch 1?** It does not help with overlap, because the unit is already idle about 99% of the time.
14. **What does fusion save at batch 256?** It avoids $12BD$ bytes, which is 12.6 MB or 12.6 us of memory time. Latency with overlap does not change, because compute sets it.
15. **How does splitting W across two chips help batch 1?** Each half is 16.8 MB and can stay in one chip's SRAM. The weight traffic disappears, and the link between chips becomes the new cost to check.
16. **What if real chips reach 60% of peak compute and 80% of peak bandwidth?** The balance falls to 75 FLOPs per byte and the crossover falls to about batch 79.
17. **Is memory-bound the same as out of memory?** It is not. Memory-bound means that bandwidth limits speed, while out of memory means that capacity ran out.
18. **Why is the sum at most twice the max?** Each of the two times is no larger than the max.
19. **Is INT8 always faster here?** It cuts batch 1 memory time in half when weights stream. It does not help batch 256 unless the chip also has faster INT8 compute.
20. **What single sentence ends the answer?** Batch 1 waits for weights, batch 256 waits for arithmetic, and the change happens at batch 108.
