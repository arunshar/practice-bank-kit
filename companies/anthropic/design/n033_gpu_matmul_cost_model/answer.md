# n033 answer: Model the cost of matrix multiplications on one GPU, then across layers

**The answer in brief:** I compare each shape with the machine balance of the GPU, which is about 201 FLOPs per byte in BF16. Shapes above it are limited by compute, and shapes below it are limited by memory bandwidth. For my practice stack, one GPU needs about 507 ms and has only 1 GB to spare. Tensor parallelism on two GPUs cuts latency to about 262 ms. Pipeline parallelism keeps latency near 508 ms but starts a new batch every 254 ms.

Every time below is a model output. I did not measure any of them on a GPU.

**Clarify:**

I ask six questions, and I state a default for each so that the work can start.

1. Which precision do we use? I take BF16 at 2 bytes per element. The peak rate depends on this choice.
2. What counts as a byte moved? I count each matrix once between HBM and the chip.
3. Is this inference or training? I take the forward pass only. Training adds gradients, optimizer state and saved activations.
4. How do the layers chain? I take type 1 as `(m x n)(n x k)` and type 2 as `(m x k)(k x n)`. The output of each type is then the input of the other.
5. Which link joins the two GPUs? I take NVLink at 300 GB/s in each direction, and I also check PCIe at 32 GB/s.
6. Do we care about the latency of one batch or about throughput? This decides Part 3.

**Framing and baseline:** The task is a prediction problem. The input is a shape and a machine, and the output is a time. The roofline formula is the baseline, and it has no fitted parameters. A later version can fit efficiency factors to measured times.

**Scale:**

*Step 1: find the machine balance before any row.*

```
balance = 312e12 FLOP/s / 1.555e12 B/s = 200.6 FLOP/byte
```

If the sheet says 1.5 TB/s, the balance is 208.

*Step 2: simplify the intensity.* Divide the top and the bottom by `m*k*n`.

```
intensity = 2*m*k*n / (s*(m*k + k*n + m*n)) = (2/s) / (1/m + 1/k + 1/n)
```

In BF16 the factor `2/s` is 1. The intensity is therefore always smaller than the smallest dimension. This gives a quick rule that needs no spreadsheet:

- If any dimension is below 201, the row is memory-bound.
- If the other two dimensions are huge, compute becomes the limit once the smallest passes about 201.
- A square matrix has intensity `n/3`, so it needs `n` of at least 602.

*Step 3: fill in Part 1.*

| m | k | n | FLOPs | Bytes | Intensity | Regime | Compute time | Memory time | Predicted |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 4096 | 4096 | 3.36e7 | 33.6 MB | 1.0 | memory | 0.11 us | 21.6 us | 21.6 us |
| 64 | 4096 | 16384 | 8.59e9 | 136.8 MB | 62.8 | memory | 27.5 us | 88.0 us | 88.0 us |
| 256 | 4096 | 4096 | 8.59e9 | 37.7 MB | 227.6 | compute | 27.5 us | 24.3 us | 27.5 us |
| 512 | 512 | 512 | 2.68e8 | 1.57 MB | 170.7 | memory | 0.86 us | 1.01 us | 1.01 us |
| 1024 | 1024 | 1024 | 2.15e9 | 6.29 MB | 341.3 | compute | 6.88 us | 4.05 us | 6.88 us |
| 4096 | 32768 | 8192 | 2.20e12 | 872.4 MB | 2520.6 | compute | 7.05 ms | 0.56 ms | 7.05 ms |

Rows 2 and 3 have equal FLOPs, but row 2 takes about three times as long. FLOPs alone do not predict time.

*Step 4: Part 2 with `m = 4096`, `n = 8192` and `k = 32768`.* Both layer types touch the same three sizes, so they have the same FLOPs and the same bytes. The 72 layers cost 72 times one layer.

```
FLOPs per layer   = 2 * 4096 * 8192 * 32768              = 2.199e12
compute per layer = 2.199e12 / 312e12                    = 7.048 ms
bytes per layer   = 67.1 MB + 536.9 MB + 268.4 MB        = 872.4 MB
memory per layer  = 872.4e6 / 1.555e12                   = 0.561 ms
72 layers         : compute 507.5 ms, HBM transfer 40.4 ms
predicted time    = 72 * max(7.048, 0.561)               = 507.5 ms
```

*Step 5: check memory.*

```
all weights       = 72 * 536.9 MB                        = 38.65 GB
live activations  = 67.1 MB (m x n) + 268.4 MB (m x k)   =  0.34 GB
total                                                    = 38.99 GB
```

The total is under 40 GB on paper, with 1.01 GB left. I would call this unsafe, because the CUDA context, the allocator and the workspace buffers also need memory. One layer alone needs 0.87 GB for its input, output and weight, so the last check in Part 3 passes easily.

Forward-only work can free each activation after its use. Training must keep them, which adds about 12.1 GB for this stack. The 19.3 billion weights also need 38.7 GB of BF16 gradients and 154.6 GB for two FP32 Adam moments. Training cannot fit on one GPU.

*Step 6: the same stack with `m = 1`.* This resembles one step of token-by-token decoding. The intensity falls to about 1, and the stack becomes memory-bound. Compute needs 0.12 ms and HBM traffic needs 24.9 ms, so the predicted time is 24.9 ms.

**API:**

In the round, the interface is a set of sheet columns. A notebook version has three functions.

```python
def matmul_cost(m, k, n, gpu, s=2):
    flops = 2 * m * k * n
    moved = s * (m * k + k * n + m * n)
    t_compute, t_memory = flops / gpu.flops, moved / gpu.hbm_bw
    regime = "compute" if t_compute >= t_memory else "memory"
    return flops, moved, flops / moved, regime, max(t_compute, t_memory)

def stack_cost(layers, gpu): ...            # sums the time of each layer and tracks peak memory
def shard_cost(layers, gpu, link, plan): ... # adds collectives on the critical path
```

The sheet formulas for a row with `m, k, n` in columns A to C are below. `PEAK`, `HBM_BW` and `ELEM_BYTES` are named cells for the spec values.

```
D (FLOPs)     =2*A2*B2*C2
E (bytes)     =ELEM_BYTES*(A2*B2+B2*C2+A2*C2)
F (intensity) =D2/E2
G (regime)    =IF(F2>=PEAK/HBM_BW,"compute","memory")
H (time)      =MAX(D2/PEAK,E2/HBM_BW)
```

**Data model:**

| Table | Fields |
|---|---|
| Machine | peak FLOPS per precision, HBM bandwidth, memory size, cache size |
| Link | bandwidth in one direction, startup latency |
| Operation | m, k, n, element bytes, layer type, index of the operation it depends on |
| Plan | split axis, number of workers, collective, layer to stage map |
| Prediction | FLOPs, bytes, compute time, memory time, network time, peak live memory, regime |
| Measurement | operation, machine, library version, median time, spread |

The spec values stay in one place. A change of precision then updates every row.

**Architecture:**

```
 spec sheet --> [machine constants] --+
                                      v
 (m,k,n) rows --> [FLOPs, bytes] --> [regime test] --> [time per operation]
                                                              |
 layer order --> [dependency chain] --------------------------+
                                                              v
 split plan --> [collectives on the critical path] --> [latency, throughput]
                                                              |
              [peak live memory per GPU] --> [fits or not] ---+--> [compare plans]
                                                              ^
              [measured kernels] --> [efficiency factors] ----+
```

The two plans for two GPUs look like this.

```
Pipeline:  GPU0 [layers 1-36] --(m x n, 67.1 MB)--> GPU1 [layers 37-72]

Tensor:    GPU0 [half of k, layer 1][half of k, layer 2] --+
                                                          all-reduce (m x n), then the next pair
           GPU1 [half of k, layer 1][half of k, layer 2] --+
```

**Deep dives:**

*1. How the regimes scale.* Suppose `k` and `n` stay fixed and `m` grows. In the memory-bound regime the weight dominates the bytes, so time barely changes. In the compute-bound regime, time grows in proportion to `m`. For `n = 8192` and `k = 32768`, the change happens at about `m = 207`. Batching up to that point is almost free. Past it, the model shows more latency and no gain in throughput.

*2. Is one pass over each matrix realistic?* The matrices exceed the on-chip cache, so a real kernel works in blocks and may reload data. A known lower bound for the elements moved is on the order of `2*m*k*n / sqrt(Z)`, where `Z` is the cache size in elements. The A100 40 GB has about 40 MB of L2 cache, so `Z` is about 20 million BF16 elements. The bound then caps intensity near 2,236 FLOPs per byte. This is slightly below the 2,520 of my big layer, so the simple count is a little optimistic there. The cap is still 11 times the machine balance, so the regime does not change.

*3. Pipeline parallelism on two GPUs.* Each GPU holds 36 layers. The cut falls after a type 2 layer, so the small `m x n` activation crosses the link.

```
hop        = 67.1 MB / 300 GB/s      = 0.22 ms
latency    = 507.5 + 0.22            = 507.7 ms
throughput = one batch per 253.7 ms, when both stages stay busy
memory     = 19.33 GB weights + 0.34 GB activations = 19.66 GB per GPU
```

A single batch gains nothing in latency, because its layers still run in order. Splitting the batch into microbatches helps when its rows are independent. With 4 microbatches of 1,024 rows, the latency is about 5 slots of 63.4 ms, or 317 ms. Each microbatch is still compute-bound, with intensity 886.

*4. Tensor parallelism on two GPUs.* I split along `k`. A type 1 weight is split by columns, so each GPU makes half of the `m x k` activation. A type 2 weight is split by matching rows, so that half is used where it was made. Each GPU then holds a partial `m x n` sum, and an all-reduce adds the two. One all-reduce therefore serves two layers.

```
all-reduce per pair = 2*(p-1)/p * 67.1 MB = 67.1 MB sent per GPU = 0.22 ms
36 pairs            = 8.05 ms
latency             = 507.5/2 + 8.05 = 261.8 ms, a speedup of 1.94
memory              = 19.33 GB weights + about 0.27 GB activations and buffer = 19.60 GB per GPU
```

The split axis matters. If I split every weight by columns and gather after every layer, communication grows to 20.1 ms. The link matters more. On PCIe the 36 all-reduces take 75.5 ms, latency rises to 329 ms, and the speedup falls to 1.54.

*5. Feed-forward variant.* One type 1 layer followed by one type 2 layer is a feed-forward network with `T = m`, `d = n` and `f = k`. It needs `4*T*d*f` FLOPs and `2*d*f*s` weight bytes. The table uses `T = 4096`, `d = 8192` and `f = 32768` with NVLink. Token sharding includes the cost of gathering the output on every worker. The split along `d` leaves each worker with its own output columns. A gather would add 0.11 ms at 2 workers and 0.17 ms at 4.

| Split | Workers | FLOPs per worker | Weights per worker | Live X and H | Compute | Network | Total |
|---|---|---|---|---|---|---|---|
| none | 1 | 4.40e12 | 1.074 GB | 335.5 MB | 14.10 ms | 0 | 14.10 ms |
| tensor, along f | 2 | 2.20e12 | 0.537 GB | 201.3 MB | 7.05 ms | 0.22 ms | 7.27 ms |
| tensor, along f | 4 | 1.10e12 | 0.268 GB | 134.2 MB | 3.52 ms | 0.34 ms | 3.86 ms |
| tokens, along T | 2 | 2.20e12 | 1.074 GB | 167.8 MB | 7.05 ms | 0.11 ms | 7.16 ms |
| tokens, along T | 4 | 1.10e12 | 1.074 GB | 83.9 MB | 3.52 ms | 0.17 ms | 3.69 ms |
| tensor, along d | 2 | 2.20e12 | 0.537 GB | 302.0 MB | 7.05 ms | 0.89 ms | 7.94 ms |
| tensor, along d | 4 | 1.10e12 | 0.268 GB | 285.2 MB | 3.52 ms | 1.34 ms | 4.87 ms |

Every split here is compute-bound. The split along `f` also needs a `T x d` output buffer of 67.1 MB, and `X` stays whole on every worker. The split along `d` cuts `X` and the output by the number of workers, but each worker holds a full-size partial hidden activation. An all-reduce must sum that activation, which is four times wider than the output, so it sends four times as much data as the split along `f`. If messages use another precision than the stored weights, the network column needs its own element size. If the next step can use the rows where they are, token sharding needs no output gather at all.

*6. When does communication become the limit?* I set the compute time of the split along `f` equal to its all-reduce time.

```
4*T*d*f / (p*F)  =  2*(p-1)/p * T*d*s / B_link
f = (p-1) * F * s / (2 * B_link)
```

`T` and `d` cancel. On NVLink the limit is `f = 1040 * (p-1)`, so `f = 32768` supports about 32 workers. On PCIe the limit is `f = 9750 * (p-1)`, so it supports only about 4 workers. This leaves out startup latency and assumes that the link speed stays the same as workers are added.

*7. Order of the maximum and the sum.* Compute and HBM traffic overlap inside one kernel, so I take their maximum. Dependent stages run one after another, so I add them. The all-reduce waits for the partial sums, so I add it too. One maximum over the totals of the whole network would hide these sequential costs.

*8. Sharding check.* I ran a small NumPy test with `T = 6`, `d = 8` and `f = 16`. The sum of the partial outputs matched the unsharded output for 1, 2 and 4 tensor shards. The joined output also matched for 2 token shards.

```python
parts = [relu(X @ a) @ b for a, b in zip(np.split(W1, p, axis=1), np.split(W2, p, axis=0))]
assert np.allclose(sum(parts), relu(X @ W1) @ W2)
```

This works because the activation function acts on each element alone. The same reasoning fails for a split along `d`, where the partial hidden values must be summed before the activation.

**Features, labels and model:** The features are the shape, precision, bytes, FLOPs, cache fit, split axis and link type. The label is the median measured time of a warmed-up kernel. The baseline is the roofline formula. The next model fits one compute efficiency and one bandwidth efficiency for each kernel family and precision, plus a fixed launch cost. I would try a learned regressor only if this simple model leaves large errors.

**Metrics:**

- **Offline:** I report the median absolute percentage error on shapes that were held out, and the share of rows with the correct regime. I also check whether the model ranks the sharding plans in the measured order, because that order drives the decision.
- **Online:** I compare predicted and measured step time in real jobs. I also count out-of-memory failures in plans that the model called safe.

**Serving:** The model is cheap arithmetic, so it runs as a library inside a job planner or a notebook. Its constants are stored with the machine type and the library version.

**Feedback loops:** Production timings can refresh the efficiency factors. These timings cover only the plans that the model picked, so I also schedule a small set of benchmarks on plans that it rejected.

**Safety:** A wrong plan can waste a large reservation or crash a job. The planner keeps a memory reserve, shows its assumptions, and runs a short trial before a long job. It falls back to the last known good plan when the trial disagrees with the prediction.

**Trade-offs:**

| Question | Pipeline, 2 GPUs | Tensor, 2 GPUs | Token sharding, 2 GPUs |
|---|---|---|---|
| Latency of one batch | 507.7 ms, or about 317 ms with 4 microbatches | 261.8 ms | 253.7 ms before any gather |
| Steady throughput | one batch per 253.7 ms | one batch per 261.8 ms | one batch per 253.7 ms before any gather |
| Memory per GPU | 19.66 GB | 19.60 GB | 38.65 GB of weights, so it saves almost nothing |
| Communication | one hop of 67.1 MB | 36 all-reduces of 67.1 MB | input placement and output gathering |
| Weak link | works well | suffers | works well |
| Main weakness | idle stages while the pipeline fills, and uneven stages | sensitive to link speed and startup latency | full weights on every GPU |

I choose tensor parallelism when one request must finish quickly and the GPUs share NVLink. I choose pipeline parallelism when throughput matters or the link is slow. Large systems often combine them, with tensor parallelism inside a node and pipeline parallelism between nodes.

Quantization is another lever. INT8 weights would halve the weight bytes and could keep the stack on one GPU. It lowers latency only when memory bandwidth is the limit, or when the hardware runs INT8 faster. It also needs an accuracy check.

**Failure modes and monitoring:**

- **Peak rates are ceilings:** Real kernels run below them. I would multiply both limits by measured efficiency factors, and I would label the first estimate as a lower bound.
- **Wrong precision:** With FP32 the peak is 19.5 TFLOPS, so the balance drops to about 12.5 and each element takes 4 bytes. A 512 cube then moves from memory-bound to compute-bound.
- **Small shapes:** Kernel launch costs and poor use of the compute units dominate, and the formula predicts too little time. A sweep over sizes shows where this starts.
- **Peak memory hidden by totals:** Workspace buffers, collective buffers and fragmentation do not appear in the weight total. I would track the allocator's peak for each device.
- **Slow collective:** One slow GPU delays every all-reduce. I would log the time of each collective and of each rank.
- **Uneven pipeline stages:** The slowest stage sets the throughput. I would watch the idle time of each stage.
- **Alerts:** I would alert when measured time differs from the calibrated prediction by more than an agreed margin.

**Follow-ups:**

1. **How do the regimes respond to the shape?** The smallest dimension sets the ceiling on intensity. Growing it helps most when it is below 201. Growing it past the balance adds time in proportion.
2. **What does the cost table look like at 1, 2 and 4 workers?** Deep dive 5 has the table. Tensor sharding saves weight memory, and token sharding sends less data.
3. **How do you check the sharded output?** Deep dive 8 compares the summed shards with the full result on small arrays.
4. **What moves the bottleneck?** The big shape has 12.6 times more compute time than memory time, so doubling HBM bandwidth changes nothing. Doubling the compute rate halves the time, because compute would still be the limit. A PCIe link adds 75.5 ms to tensor parallelism and only about 2 ms to pipeline parallelism.
5. **Why can fewer weight bytes fail to lower latency?** The big layer waits on compute, so moving fewer weight bytes does not shorten it. A split can also add an all-reduce that costs more than it saves.
6. **What changes for decoding with `m = 1`?** Tensor parallelism halves the HBM time from 24.9 ms to 12.4 ms. The messages are only 16 KB, so startup latency matters more than bandwidth. If one all-reduce takes 10 us, which I assume here, the 36 of them add 0.36 ms.
7. **What if the weights do not fit on the GPU?** Streaming one 537 MB layer over PCIe takes about 16.8 ms, and its compute takes 7.0 ms. PCIe then becomes the limit. Loading all 38.65 GB once takes about 1.2 s.

**What a strong answer shows at each level:**

The report gives no level, so these bands are my own guide.

- **Mid level:** The candidate fills in the table correctly, uses the right units, and separates the two regimes. They compare the weights and activations with 40 GB.
- **Senior level:** The candidate computes the machine balance first and reduces intensity to the smallest dimension. They see that both layer types cost the same. They separate latency from throughput and place each collective on the critical path.
- **Staff level:** The candidate derives the crossover `f = (p-1) * F * s / (2 * B_link)` and explains which plan survives a slower link. They question the byte count, reserve memory for the runtime, and say how they would calibrate the model with a few measurements.

**A plan for the 60 minutes:** I would spend 5 minutes on questions, 15 on Part 1, 15 on Part 2, 20 on Part 3 and 5 on checks.
