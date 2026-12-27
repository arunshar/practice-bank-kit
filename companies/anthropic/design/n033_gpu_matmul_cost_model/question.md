# n033: Model the cost of matrix multiplications on one GPU, then across layers

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Performance Engineer, MLE, Infrastructure Engineer | **Level:** not reported | **Round:** onsite or technical screen, 60 minutes, open document in Google Sheets or Colab | **Reported month:** last asked Sep 2026 | **Mentions:** 3 related discussions on the listing, and 1 in the May to Oct 2026 trend count (the two counts overlap) | **Difficulty:** hard

**Source:** a reported Anthropic interview (Sep 2026).

## Problem

You receive two inputs. The first is the spec sheet of one A100 GPU with 40 GB of memory, which lists its FLOP rate, its memory bandwidth and its memory size. The second is a spreadsheet whose rows hold the shape values `(m, k, n)` of matrix multiplications. You predict run time on paper, and you explain what limits it.

**Part 1, one multiplication:** Fill in four columns for every row.

1. The number of floating point operations, which is `2 * m * k * n`.
2. The arithmetic intensity, which is the operations divided by the bytes moved.
3. The regime. High intensity means that compute is the limit, and low intensity means that memory bandwidth is the limit.
4. The predicted time, which is `max(FLOPs / peak_FLOPS, bytes / bandwidth)`.

**Part 2, a stack of 72 layers:** Every layer is one of two types, and each type works through three matrix sizes.

- Type 1 uses the sizes `m*n`, `n*k` and `m*k`.
- Type 2 uses the sizes `m*k`, `k*n` and `m*n`.

Find the total compute time and the total data transfer time. Then decide whether the weights and the activations fit in 40 GB together.

**Part 3, two GPUs:** Compare pipeline parallelism on two GPUs with tensor parallelism. Cover end-to-end latency, memory on each GPU, and what each choice gives up. Also check whether one input activation, one output activation and the weight of the layer fit in GPU memory at the same time.

## Examples

The report shows no `(m, k, n)` values and no expected outputs. It quotes these approximate A100 numbers, which you should check against the sheet that you are given.

| Quantity | Value |
|---|---|
| Peak rate in BF16 | about 312 TFLOPS |
| HBM bandwidth | about 1.5 TB/s |
| GPU memory | 40 GB |
| Layers | 72 |

The rows below are practice data made for this bank. They were not in the report.

| m | k | n |
|---|---|---|
| 1 | 4096 | 4096 |
| 64 | 4096 | 16384 |
| 256 | 4096 | 4096 |
| 512 | 512 | 512 |
| 1024 | 1024 | 1024 |
| 4096 | 32768 | 8192 |

## Constraints

- The round lasts 60 minutes, and you work in a spreadsheet or a notebook that the interviewer can see.
- The answer is a model on paper. You have no GPU to measure on.
- The interviewer watches whether you name the regime before you do the arithmetic.
- The parallelism part gives partial credit. Correct trade-offs count for more than one chosen architecture.

## Variants

**Infrastructure variant, sharding a feed-forward network:** You use a spreadsheet-like tool to cost several ways of splitting a standard feed-forward network over workers.

1. Compute the FLOPs, the memory and the network traffic of each split.
2. Decide whether compute, memory bandwidth or communication is the limit.
3. Compare the strengths and weaknesses of the splits.

## Follow-ups

The parallelism comparison in Part 3 is the reported follow-up. The report's preparation notes suggest the next five questions.

1. How do the two regimes respond when you change `m`, `k` or `n`?
2. What does the feed-forward cost table look like at 1, 2 and 4 workers, for token sharding and for tensor sharding?
3. How do you show on small arrays that the sharded output equals the unsharded output?
4. How does the bottleneck move when you change the compute rate, the HBM bandwidth or the network bandwidth and keep the shape fixed?
5. Why can a smaller weight footprint fail to lower latency?

## Assumptions

- **Shapes:** One multiplication takes an `m x k` matrix and a `k x n` matrix and returns an `m x n` matrix.
- **Precision:** Every stored element is BF16, so it takes `s = 2` bytes. The report does not state the precision.
- **Bytes moved:** Each of the three matrices crosses the HBM bus once, so `bytes = s * (m*k + k*n + m*n)`. This is a simple estimate, and answer.md checks it against cache limits.
- **Units:** 1 GB is 1e9 bytes. The answer uses 1.555 TB/s for the HBM, and the sheet in the round wins if it differs.
- **Layer types:** Type 1 multiplies an `m x n` activation by an `n x k` weight and returns `m x k`. Type 2 multiplies an `m x k` activation by a `k x n` weight and returns `m x n`. The report lists only the sizes, and this reading lets the layers chain.
- **Layer order:** The types alternate, so there are 36 layers of each type. Every layer has its own weight.
- **Transfer time:** This means HBM traffic in Part 2 and link traffic between GPUs in Part 3. Loading weights from the host is costed separately.
- **Workload:** The model covers the forward pass only. Bias terms and activation functions are ignored.
- **Practice shape:** The stack uses `m = 4096`, `n = 8192` and `k = 32768`, because the report gives no shape.
- **Links:** Two GPUs share NVLink at 300 GB/s in each direction. A PCIe link at 32 GB/s in each direction is the slow alternative.
- **Feed-forward network:** `H = act(X W1)` and `Y = H W2`, with `X` of size `T x d`, `W1` of size `d x f` and `W2` of size `f x d`.
