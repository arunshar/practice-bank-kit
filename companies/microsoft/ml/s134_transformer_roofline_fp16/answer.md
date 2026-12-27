# s134 answer bank: Transformer roofline estimate, CUDA kernel and FP32 to FP16 casting

**Provenance:** The source names only the four tasks. The code, the numbers and all answers here were written for this bank. The hardware figures are recalled from the public A100 specification.

**What was run:** The NumPy script in concept 9 was run, and its output is copied below it. The CUDA kernel was not compiled with `nvcc` or run on a GPU. Its logic was checked on a CPU with one thread per CUDA thread and a barrier for `__syncthreads`, on four matrix shapes that included partial tiles. The PyTorch code was not run.

## The 60-second answer

The matrix multiplies of one block cost about 7.15 TFLOPs, so the forward pass needs at least 22.9 ms on an A100 at FP16. The projections and the feed-forward multiplies do more than 1,800 FLOPs per byte, so they are compute-bound. The two attention multiplies do only 114 FLOPs per byte if the scores go to device memory. The ridge is 156, so they are memory-bound until I fuse them.

For the cast, I keep the residual stream in FP32 and run only the heavy branches in FP16. The identity path then carries the gradient back in FP32. The branch gradient still passes through FP16, so the skip does not protect the branch weights. Loss scaling protects them.

## How to run the hour

This time split is my suggestion.

| Minutes | Task | What to show |
|---|---|---|
| 0 to 8 | Read the code | Shapes, the eight matrix multiplies, and the unsafe FP16 lines |
| 8 to 23 | Roofline | Assumptions, then FLOPs, bytes, intensity, time and verdict |
| 23 to 43 | CUDA | A stated contract, a tiled kernel, a test against a CPU reference |
| 43 to 57 | Cast | The backward equation, underflow, loss scaling, stream dtype |
| 57 to 60 | Close | The gap between the estimate and a real run |

## Part A: Reading the code and the roofline

### 1. What the block computes

**One breath:** This is a pre-norm transformer block. Attention mixes information across tokens, the feed-forward layer transforms each token, and each result is added to a residual stream of shape (B, T, d).

**Math:**

$$
x' = x + \mathrm{Attn}(\mathrm{LN}(x)), \qquad y = x' + W_2\,\mathrm{GELU}(W_1\,\mathrm{LN}(x'))
$$

The queries, keys and values have shape (8, 32, 2048, 128). The scores have shape (8, 32, 2048, 2048), which is 1.07 billion entries, or 2.15 GB in FP16.

**Intuition:** The stream is a shared running sum. Each layer reads it, computes a correction, and adds the correction back.

**Next follow-up:** Why put the norm inside the branch?

**Answer:** The skip path then has no operation on it, so its Jacobian is exactly the identity. In a post-norm block the gradient passes through a norm at every layer.

### 2. The roofline model

**One breath:** A kernel can run no faster than peak compute, and no faster than bandwidth times its FLOPs per byte. The smaller limit wins.

**Math:** Let $F$ be FLOPs, $Q$ bytes moved, $P$ peak compute and $\beta$ bandwidth.

$$
I = \frac{F}{Q}, \qquad R = \min(P,\ \beta I), \qquad t = \max\left(\frac{F}{P},\ \frac{Q}{\beta}\right)
$$

The ridge point is $I^* = P/\beta = 312/2.0 = 156$ FLOPs per byte in FP16.

**Intuition:** The GPU can do 156 FLOPs in the time that it moves one byte. A kernel that does less work per byte waits for memory.

**Next follow-up:** Is this the real wall-clock time?

**Answer:** It is a lower bound. Launch cost, imperfect tiling, synchronization and clock limits add time. If I guess 70% efficiency, 22.9 ms becomes about 33 ms. I would measure the efficiency before I promised a number.

### 3. FLOPs and time for every multiply

**One breath:** An $m \times k$ by $k \times n$ multiply costs $2mkn$ FLOPs and moves $s(mk + kn + mn)$ bytes, where $s$ is the bytes per element.

**Math:** Let $N = BT = 16{,}384$ tokens.

$$
F_{\text{proj}} = 4 \cdot 2Nd^2 = 8Nd^2, \qquad F_{\text{ffn}} = 2 \cdot 2Nd(4d) = 16Nd^2, \qquad F_{\text{attn}} = 2 \cdot 2BT^2d
$$

| Multiply | FLOPs | Bytes (FP16) | FLOP/byte | Compute | Memory | Bound |
|---|---|---|---|---|---|---|
| 4 projections (q, k, v, o) | 2.199e12 | 1.208 GB | 1820 | 7.05 ms | 0.60 ms | compute |
| Feed-forward up | 2.199e12 | 0.805 GB | 2731 | 7.05 ms | 0.40 ms | compute |
| Feed-forward down | 2.199e12 | 0.805 GB | 2731 | 7.05 ms | 0.40 ms | compute |
| Scores, $QK^T$ | 2.749e11 | 2.416 GB | 114 | 0.88 ms | 1.21 ms | memory |
| Weights times $V$ | 2.749e11 | 2.416 GB | 114 | 0.88 ms | 1.21 ms | memory |

The compute times sum to 22.9 ms. If every score goes to device memory, the two attention multiplies take 1.21 ms each and the total becomes 23.6 ms.

**Intuition:** The feed-forward layer alone takes about 62% of the FLOPs. Attention is only 8% of the FLOPs at this length.

**Next follow-up:** How long is a training step for this block?

**Answer:** The backward pass needs two multiplies for each forward multiply, one for the input gradient and one for the weight gradient. Training therefore costs about three times the forward pass, or about 69 ms. Activation checkpointing adds one more forward pass.

### 4. Why attention is memory-bound here

**One breath:** The score matrix is huge compared with the work that produces it, because each score uses only 128 multiply-adds.

**Math:** The bytes are two inputs of $BTd$ elements and one output of $BHT^2$ elements.

$$
I = \frac{2BT^2 d}{2\,(2BTd + BHT^2)} = \frac{T d_h}{2 d_h + T} = \frac{2048 \times 128}{2304} = 113.8
$$

As $T$ grows, $I$ approaches $d_h = 128$. That is below 156, so a longer sequence never fixes it.

**Intuition:** Each FP16 score takes 2 bytes to write and about 256 FLOPs to compute. That gives at most 128 FLOPs per byte.

**Next follow-up:** How do you fix it?

**Answer:** I fuse the score multiply, the softmax and the value multiply, and I keep score tiles on the chip. This is the idea behind FlashAttention. In the ideal case only $Q$, $K$, $V$ and the output touch device memory. Traffic falls to 0.54 GB, intensity rises to 1024, and attention becomes compute-bound at 1.76 ms. Real tiling reads $K$ and $V$ more than once, so the true intensity is lower.

**Second follow-up:** What does the separate softmax cost?

**Answer:** It reads and writes 2.15 GB each way, which takes 2.15 ms and does almost no arithmetic. It costs more time than either multiply beside it, so fusion matters even more than the matmul table shows.

### 5. What the cast does to the roofline

**One breath:** FP16 halves the bytes for every kernel. It also raises the compute peak, and the size of that gain depends on which FP32 path you start from.

**Math:** These are the times for the feed-forward up multiply and the score multiply.

| Precision | Peak | Ridge | Up: compute / memory | Scores: compute / memory |
|---|---|---|---|---|
| FP32, regular cores | 19.5 TFLOP/s | 9.75 | 112.8 / 0.81 ms | 14.1 / 2.42 ms |
| TF32, Tensor Cores | 156 TFLOP/s | 78 | 14.1 / 0.81 ms | 1.76 / 2.42 ms |
| FP16, Tensor Cores | 312 TFLOP/s | 156 | 7.05 / 0.40 ms | 0.88 / 1.21 ms |

The up multiply gains 16 times from true FP32 and 2 times from TF32. The score multiply gains 11.7 times from true FP32, because it changes from compute-bound to memory-bound.

**Intuition:** A memory-bound kernel gains only from smaller elements. A compute-bound kernel gains from faster units.

**Next follow-up:** Why does TF32 not save memory?

**Answer:** TF32 is a compute format. Tensors stay in 32-bit storage, and the Tensor Core rounds the inputs to 10 mantissa bits. The multiply gets faster and the traffic does not change.

### 6. Decode at batch size 1

**One breath:** Decode handles one new token per step, so each weight is used once and the block is strongly memory-bound.

**Math:** The block has $12d^2 = 201$ million weights. One token needs 0.403 GFLOPs and reads 0.403 GB, so $I \approx 1$. Memory takes 0.20 ms and compute takes 1.3 microseconds. The KV cache read is extra.

**Intuition:** Reading a weight costs the same whether 1 token or 16,384 tokens use it.

**Next follow-up:** What helps?

**Answer:** Batching shares the weight read, and quantized weights shrink it. A GPU with more bandwidth also helps. Faster arithmetic does nothing here.

## Part B: The CUDA kernel

### 7. A tiled FP16 multiply

**One breath:** Each thread block owns one 16 x 16 output tile. It loads matching tiles of A and B into shared memory, multiplies them, and repeats along the inner dimension. Storage is FP16 and the accumulator is FP32.

```cpp
#include <cuda_fp16.h>
#include <stddef.h>

constexpr int TILE = 16;   // launch with a 16 x 16 thread block

// C = A * B, row-major. A is m x k, B is k x n, C is m x n.
// Storage is FP16. Arithmetic and the accumulator are FP32.
__global__ void gemm_fp16_tiled(const __half* __restrict__ A,
                                const __half* __restrict__ B,
                                __half* __restrict__ C,
                                int m, int k, int n) {
  __shared__ float As[TILE][TILE];
  __shared__ float Bs[TILE][TILE];

  const int tx = threadIdx.x, ty = threadIdx.y;
  const int row = blockIdx.y * TILE + ty;   // output row of this thread
  const int col = blockIdx.x * TILE + tx;   // output column of this thread
  float acc = 0.0f;

  for (int p = 0; p < k; p += TILE) {
    const int ak = p + tx;                  // inner index for the A tile
    const int bk = p + ty;                  // inner index for the B tile
    As[ty][tx] = (row < m && ak < k) ? __half2float(A[(size_t)row * k + ak]) : 0.0f;
    Bs[ty][tx] = (bk < k && col < n) ? __half2float(B[(size_t)bk * n + col]) : 0.0f;
    __syncthreads();                        // both tiles are complete before any read
    for (int q = 0; q < TILE; ++q) acc += As[ty][q] * Bs[q][tx];
    __syncthreads();                        // all reads finish before the next overwrite
  }
  if (row < m && col < n) C[(size_t)row * n + col] = __float2half_rn(acc);
}

// Launch from the host.
void launch_gemm(const __half* A, const __half* B, __half* C, int m, int k, int n) {
  dim3 block(TILE, TILE);
  dim3 grid((n + TILE - 1) / TILE, (m + TILE - 1) / TILE);   // x covers columns, y covers rows
  gemm_fp16_tiled<<<grid, block>>>(A, B, C, m, k, n);
}
```

**Math:** In one step a block reads two tiles and does $2T^3$ FLOPs for tile size $T$, so

$$
I = \frac{2T^3}{2 \cdot 2T^2} = \frac{T}{2} = 8\ \text{FLOP/byte}
$$

Without tiling, each multiply-add reads two FP16 values, so $I = 2/4 = 0.5$.

**Intuition:** Shared memory lets 16 threads reuse every value that the block loads. The reuse factor sets the intensity.

**Next follow-up:** How far is this kernel from the roofline estimate?

**Answer:** It is far away, and I would say so first. The estimate used 312 TFLOP/s, which needs Tensor Cores. This kernel multiplies on regular FP32 cores, whose peak is 19.5. At 8 FLOPs per byte, bandwidth allows about 16 TFLOP/s if no read hits the L2 cache. The feed-forward up multiply would then take about 137 ms, against 7 ms in the estimate. In production I would call cuBLAS or build on CUTLASS.

**Second follow-up:** Would a larger tile reach the Tensor Core peak?

**Answer:** The formula needs $T/2 \ge 156$, so $T$ must be at least 312. Two FP16 tiles and one FP32 tile of that size take about 0.8 MB, which exceeds the 192 KB of L1 and shared memory in one A100 streaming multiprocessor. Fast libraries therefore block at several levels: L2, shared memory and registers.

**Third follow-up:** Why accumulate in FP32?

**Answer:** FP16 has 11 significant bits. If you add 1.0 repeatedly in FP16, the sum stops at 2048, because the spacing there is 2. Here $k$ reaches 16,384, so late terms could vanish. Tensor Cores also accumulate FP16 products in FP32.

### 8. Reviewing CUDA from an AI assistant

**One breath:** I give the assistant a precise contract, then I check indexing, synchronization, types and edges myself, and I test against a CPU reference.

**The contract I would type:** "Write a CUDA kernel for row-major C = A * B. A is m x k, B is k x n, and all three are FP16. Use 16 x 16 thread blocks, shared-memory tiles and an FP32 accumulator. Handle sizes that are not multiples of 16."

**What I check, in order:**

- **Barriers:** There must be one after the tile load and one after the multiply loop. Without the second, a fast thread overwrites a tile that another thread still reads.
- **Barrier reach:** Every thread in the block must reach each `__syncthreads`. A bounds check must not return early and skip it.
- **Tile indexing:** Rows of the A tile use `ty` for the output row. Columns of the B tile use `tx` for the output column. Swapped indices still pass a test on symmetric matrices.
- **Index width:** `row * k` can overflow a 32-bit integer, so the kernel converts to `size_t` first.
- **Edges:** Test sizes such as 17 x 33 x 20 and 1 x 5 x 40.
- **Types:** The accumulator is `float`, and rounding to FP16 happens once, at the end.

**Intuition:** An assistant writes plausible code quickly. The interviewer wants to see whether I can tell plausible from correct.

**Next follow-up:** What error should the test allow?

**Answer:** The final rounding allows half an FP16 spacing of the result, which is $2^{-11}$ in relative terms. FP32 accumulation adds an error of at most about $k\,2^{-24}\,(|A||B|)_{ij}$. That part is usually small, but it can dominate when large positive and negative terms cancel. I therefore allow $2^{-11}|C_{ij}| + k\,2^{-24}\,(|A||B|)_{ij}$, plus $2^{-25}$ for subnormal results. A fixed absolute tolerance would be too strict for large outputs and too loose for small ones.

**Second follow-up:** How do you profile it?

**Answer:** I use Nsight Systems for the timeline and Nsight Compute for the kernel. I compare measured FLOP/s and bytes with my hand counts. If the bytes are higher than expected, reuse is failing. If both match and the kernel is slow, I look at stalls and occupancy.

## Part C: The residual gradient under FP16

### 9. The backward pass through the skip

**One breath:** The skip adds an identity term to the Jacobian, so part of the gradient reaches earlier layers without passing through the branch. The dtype of the stream decides how exactly that part travels.

**Math:** Let $C_{16}$ and $C_{32}$ be the casts, $J$ the branch Jacobian and $g_y = \partial L / \partial y$.

$$
y = x + C_{32}\big(F(C_{16}(x))\big), \qquad
g_x = \underbrace{g_y}_{\text{FP32}} + \underbrace{C_{32}\big(J^\top C_{16}(g_y)\big)}_{\text{through FP16}}
$$

Over many layers this becomes

$$
g_0 = \Big(\prod_{l=1}^{L} (I + J_l)^\top\Big)\, g_L = g_L + \sum_l J_l^\top g_L + \dots
$$

The weights of a branch see only the FP16 term. For a layer with input $h$ and output gradient $\delta$,

$$
\frac{\partial L}{\partial W} = \delta h^\top, \qquad \delta \text{ comes from } C_{16}(g_y)
$$

**Intuition:** The skip carries the signal to earlier layers. It does not carry any signal into the weights of its own branch.

**Next follow-up:** Does the residual connection solve FP16 underflow?

**Answer:** It does not. It addresses shrinkage with depth, where many Jacobians multiply together. Underflow depends on the size of each number. If $g_y$ is $10^{-8}$, FP16 rounds it to zero at the cast. With an FP32 stream, earlier layers still receive $g_y$, but this branch gets a zero update and nothing raises an error.

**A small experiment:** This chain has 24 residual blocks of width 64. The gradient at the output has a standard deviation of $3 \times 10^{-8}$, which I chose to sit at the FP16 underflow limit.

```python
import numpy as np

L, D = 24, 64
f16, f32, f64 = np.float16, np.float32, np.float64

def run(stream, branch, scale, seed=0, g_std=3e-8):
    """Residual chain x <- x + W2 tanh(W1 x). Returns the unscaled input gradient and every W1 gradient."""
    rng = np.random.default_rng(seed)
    Ws = [(rng.normal(0, 0.3 / D**0.5, (D, D)).astype(branch),
           rng.normal(0, 0.3 / D**0.5, (D, D)).astype(branch)) for _ in range(L)]
    x, tape = rng.normal(0, 1, D).astype(stream), []
    for W1, W2 in Ws:
        h = x.astype(branch)                       # forward cast
        t = np.tanh(W1 @ h).astype(branch)
        tape.append((h, t))
        x = x + (W2 @ t).astype(stream)            # residual add in the stream dtype
    g = (rng.normal(0, g_std, D) * scale).astype(stream)
    grads = []
    for (W1, W2), (h, t) in zip(Ws[::-1], tape[::-1]):
        gb = g.astype(branch)                      # backward of the up-cast
        d = ((W2.T @ gb) * (1 - t * t)).astype(branch)
        grads.append(np.outer(d, h).astype(branch).astype(f64) / scale)
        g = g + (W1.T @ d).astype(stream)          # identity path + branch path
    return g.astype(f64) / scale, np.array(grads)

ref_g, ref_w = run(f64, f64, 1.0)
rel = lambda a, b: np.linalg.norm(a - b) / np.linalg.norm(b)
for name, s, b, k in [("FP32 everywhere", f32, f32, 1.0),
                      ("FP16 everywhere, no scaling", f16, f16, 1.0),
                      ("FP32 stream, FP16 branch, no scaling", f32, f16, 1.0),
                      ("FP16 everywhere, scale 2^16", f16, f16, 2.0**16),
                      ("FP32 stream, FP16 branch, scale 2^16", f32, f16, 2.0**16)]:
    g, w = run(s, b, k)
    print(f"{name:38s} input-grad err {rel(g, ref_g):.1e}  "
          f"W1-grad err {rel(w, ref_w):.1e}  zero W1 grads {np.mean(w == 0):.0%}")
```

The printed output was:

```text
FP32 everywhere                        input-grad err 1.3e-07  W1-grad err 1.5e-07  zero W1 grads 0%
FP16 everywhere, no scaling            input-grad err 7.3e-01  W1-grad err 1.0e+00  zero W1 grads 100%
FP32 stream, FP16 branch, no scaling   input-grad err 3.7e-01  W1-grad err 1.0e+00  zero W1 grads 100%
FP16 everywhere, scale 2^16            input-grad err 8.5e-04  W1-grad err 1.2e-03  zero W1 grads 0%
FP32 stream, FP16 branch, scale 2^16   input-grad err 2.1e-04  W1-grad err 5.7e-04  zero W1 grads 0%
```

The errors are relative to an FP64 run. Three points follow.

- Without scaling, every first-matrix weight gradient is zero in both FP16 designs. The FP32 stream does not save them.
- Without scaling, the FP32 stream halves the error at the input, because the identity term survives and only the branch terms are lost.
- With a scale of $2^{16}$, both designs work, and the FP32 stream is about four times more accurate at the input.

### 10. The FP16 range

**One breath:** FP16 has 5 exponent bits and 10 stored mantissa bits. It overflows above 65,504, and values below about $3 \times 10^{-8}$ round to zero.

**Math:**

| Format | Significant bits | Largest value | Smallest normal | Smallest subnormal |
|---|---|---|---|---|
| FP32 | 24 | 3.4e38 | 1.2e-38 | 1.4e-45 |
| BF16 | 8 | 3.4e38 | 1.2e-38 | 9.2e-41 |
| FP16 | 11 | 65,504 | $2^{-14}$ = 6.1e-5 | $2^{-24}$ = 6.0e-8 |

A mean loss over $N = 16{,}384 = 2^{14}$ tokens gives this gradient for the logits of one token:

$$
\frac{\partial L}{\partial z} = \frac{p - \text{onehot}}{N}, \qquad \left|\frac{\partial L}{\partial z}\right| \le \frac{1}{N} = 2^{-14}
$$

**Intuition:** At this batch size the largest possible logit gradient equals the smallest normal FP16 number. Almost every logit gradient is already subnormal or zero before the backward pass starts.

**Next follow-up:** Why do gradients suffer more than activations?

**Answer:** Norm layers keep activations near 1. Gradients carry the $1/N$ factor and often span many orders of magnitude, so many of them fall below the FP16 range.

### 11. Loss scaling

**One breath:** I multiply the loss by a large constant $S$ before the backward pass and divide the gradients by $S$ in FP32 before the optimizer step. The backward pass is linear in the starting gradient, so the result is the same up to rounding.

**Math:**

$$
\frac{\partial (S L)}{\partial W} = S\,\frac{\partial L}{\partial W}, \qquad g = \frac{1}{S}\,C_{32}(g_{\text{scaled}})
$$

With $S = 2^{16}$, the logit bound moves from $2^{-14}$ to 4, which is well inside the normal range.

**Intuition:** Scaling slides all gradients up the number line so that the small ones land where FP16 has values.

**Next follow-up:** Why must the loss stay in FP32?

**Answer:** The default starting scale in PyTorch is 65,536, and the largest FP16 value is 65,504. An FP16 loss would become infinite when it is scaled. The softmax and the sum over tokens also need FP32 precision.

**Second follow-up:** How does dynamic scaling work?

**Answer:** If any gradient is infinite or NaN, the scaler skips the optimizer step and halves the scale. After 2,000 clean steps in a row it doubles the scale. These are the PyTorch defaults.

**Third follow-up:** Where does gradient clipping go?

**Answer:** It goes after unscaling. Otherwise the threshold would compare against gradients that are $S$ times too large, and nearly every step would be clipped.

### 12. Why the residual stream stays in FP32

**One breath:** The stream is a long running sum, and FP16 loses small updates when the sum is large. I cast at the branch input and cast back before the add.

**Math:** For a stream value in $[64, 128)$, the FP16 spacing is $2^{-4} = 0.0625$. An update below half of that disappears:

$$
\mathrm{fp16}(100 + 0.03) = 100
$$

The backward pass has the same fork, because $g_y$ and the branch gradient are summed there. A small branch term can vanish into a large identity term.

**Intuition:** It is the same reason that I accumulate a matrix multiply in FP32. The inputs can be short, but the running sum should be long.

**Next follow-up:** What does the FP32 stream cost?

**Answer:** One residual add moves 0.403 GB when everything is FP16. It moves 0.671 GB when the stream is FP32 and the branch is FP16, because it reads 4 bytes, reads 2 and writes 4. The norm that reads the stream also reads twice as much. The two adds and two norms together cost about 0.4 ms more per block, which is under 2% of the 22.9 ms of multiplies. The saved stream also takes 268 MB per layer, up from 134 MB.

**Second follow-up:** Does PyTorch autocast do this?

**Answer:** Mostly yes. Linear layers and matrix multiplies run in FP16. If the embedding output is FP32, then `x + branch` promotes to FP32, so the stream stays in FP32. Calling `model.half()` is different, because it casts the weights and the whole stream.

**Third follow-up:** When would you accept a 16-bit stream?

**Answer:** Inference is the usual case, because there is no gradient and no weight update. I would still compare logits with the FP32 model on real inputs and check the largest stream value at each layer.

### 13. The derivative of a cast

**One breath:** Autograd treats a cast as the identity and converts the gradient back to the input dtype.

**Math:** The true rounding function is a staircase, so its derivative is zero almost everywhere. Autograd uses

$$
\frac{\partial C_{16}(x)}{\partial x} := 1
$$

For normal values the relative rounding error is at most $2^{-11}$, or about 0.05%.

**Intuition:** Rounding is small noise around the identity, so the identity is the useful slope. This is a straight-through estimator.

**Next follow-up:** Is the resulting gradient biased?

**Answer:** Round-to-nearest error is close to zero-mean for normal values, so it acts like small noise. Underflow is different. It always moves small values to zero, so those updates are lost in every step.

### 14. The unsafe lines in the given code

**One breath:** The code casts everything, so the mask constant, the softmax, the stream and the weights all need attention.

| Line or choice | Problem in FP16 | Fix |
|---|---|---|
| `masked_fill(..., -1e9)` | The value is outside the FP16 range, so PyTorch raises an error or the value becomes minus infinity. | Use `float("-inf")` when each row keeps one valid entry, or `torch.finfo(dtype).min`. |
| `q @ k.transpose` before the division | The raw dot product can overflow before the scale is applied. | Divide `q` by $\sqrt{d_h}$ first. |
| `s.softmax(-1)` | Small probabilities round to zero, and the sum over 2,048 entries loses precision. | Compute the softmax in FP32. |
| `x = x + ...` with an FP16 `x` | Small updates vanish in both passes. | Keep `x` in FP32 and cast the branch. |
| `block.half()` | Weight updates below about $2^{-11}$ of the weight vanish. | Keep FP32 master weights. |
| No loss scale | Small gradients become zero. | Use dynamic loss scaling, or use BF16. |

**A safe forward pass:**

```python
def forward(self, x):                         # x and the weights stay in FP32
    with torch.autocast("cuda", dtype=torch.float16):
        a = self.attn(self.ln1(x))            # matmuls in FP16, softmax in FP32
    x = x + a.float()                         # the add is in FP32
    with torch.autocast("cuda", dtype=torch.float16):
        f = self.w2(F.gelu(self.w1(self.ln2(x))))
    return x + f.float()
```

Here `self.attn` holds the attention lines of the original block, with the two attention fixes above.

**Intuition:** Large multiplies tolerate low precision. Sums, exponentials and constants need a check.

**Next follow-up:** Why do FP32 master weights matter?

**Answer:** Take a weight of 1.0 and an update of $4 \times 10^{-4}$. The FP16 spacing above 1.0 is $9.8 \times 10^{-4}$, so the update rounds away. The FP32 copy keeps it, and many such updates add up.

### 15. BF16 as the alternative

**One breath:** BF16 keeps the FP32 exponent, so it removes the need for loss scaling. It has only 8 significant bits, so it makes lost updates worse.

**Math:** In $[64, 128)$ the BF16 spacing is $2^{-1} = 0.5$, against 0.0625 for FP16. An update of 0.2 vanishes in a BF16 stream and survives in an FP16 stream.

**Intuition:** FP16 spends its bits on precision and BF16 spends them on range. Gradients need range, and running sums need precision.

**Next follow-up:** Which one would you choose on an A100?

**Answer:** I would choose BF16 for training, because both formats have the same peak speed and BF16 avoids scaling failures. I would still keep the stream, the loss and the master weights in FP32. FP16 fits hardware without BF16 support.

### 16. Proving that the cast is safe

**One breath:** I compare with an FP32 run on the same batch, then I watch a few signals during training.

**The checks:**

1. Compare the per-layer weight gradients with FP32 by relative error and cosine similarity on one fixed batch.
2. Log the fraction of exact zeros in each gradient, because underflow is silent.
3. Log the largest absolute value in the stream at each layer.
4. Log the loss scale and the skipped steps. A scale that keeps falling points to a real overflow.
5. Overfit one batch in both precisions and compare the loss curves.

**Math:** For layer $l$ I track

$$
e_l = \frac{\lVert g_l^{16} - g_l^{32} \rVert}{\lVert g_l^{32} \rVert}
$$

**Intuition:** A falling loss does not prove that every layer learns. The skip can carry the model while some branches get no update.

**Next follow-up:** The loss becomes NaN at step 3,000. What do you do?

**Answer:** I save the batch and replay it in FP32. If FP32 is clean, I use forward hooks to find the first layer with an infinite value. The usual suspects are the attention scores, a mask row with no valid entry, and an FP16 loss. If FP32 also fails, the cause is the data or the learning rate.

## Rapid-fire questions

1. **How many FLOPs does an $m \times k$ by $k \times n$ multiply cost?** It costs $2mkn$ when a multiply-add counts as two.
2. **What is the ridge point?** It is peak compute divided by bandwidth, which is 156 FLOPs per byte here.
3. **When is a kernel compute-bound?** It is compute-bound when its FLOPs per byte exceed the ridge point.
4. **What intensity does a residual add have?** It does one FLOP per 6 bytes in FP16, so it is 0.17 and memory-bound.
5. **Which part of the block costs the most?** The feed-forward layer takes about 62% of the multiply FLOPs at this length.
6. **When does attention pass the feed-forward layer in FLOPs?** $4BT^2d = 16BTd^2$ gives $T = 4d$, which is 16,384 tokens.
7. **Does FlashAttention lower the FLOPs?** It does not. It lowers the traffic to device memory.
8. **What is the largest FP16 value?** It is 65,504.
9. **What is the smallest positive FP16 value?** It is $2^{-24}$, or about $6 \times 10^{-8}$.
10. **At what input does a square overflow in FP16?** It overflows at 256, because $256^2 = 65{,}536$. A hand-written norm should therefore square in FP32.
11. **What happens to an epsilon of 1e-8 in FP16?** It becomes zero, so it no longer prevents division by zero.
12. **Does loss scaling change the learning rate?** It does not, because the gradients are unscaled before the step.
13. **Does loss scaling fix lost stream updates?** It does not. It multiplies every gradient by the same factor, so their relative sizes stay the same.
14. **What does `__syncthreads` do?** It makes every thread in one block wait at the same point.
15. **Can two thread blocks share shared memory?** They normally cannot. Hopper GPUs allow it inside a thread block cluster.
16. **What is coalescing?** The hardware merges neighboring reads from one warp into fewer memory transactions.
17. **How many threads are in a warp?** An NVIDIA warp has 32 threads.
18. **Why can GPU utilization read 100% on a slow kernel?** It reports that a kernel was running, and it does not report how much of the peak was used.
19. **How do you time a kernel correctly?** Launches are asynchronous, so I synchronize or use CUDA events, and I discard warm-up runs.
20. **Does pre-norm or post-norm keep a clean skip path?** Pre-norm does, because the norm sits inside the branch.

## Mistakes to avoid

- Do not give a time before you state the peak, the bandwidth and the FLOP convention.
- Do not quote the Tensor Core time for a kernel that uses regular cores.
- Do not say that the skip connection prevents underflow. It only carries the gradient past the branch.
- Do not say that BF16 removes every problem. It fixes range and loses precision.
