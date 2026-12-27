# a176: Compute-bound or memory-bound analysis of one MLP layer

**Metadata:** kind ml-fundamentals | topic deep learning basics | roles EM | level not reported | round phone screen | difficulty medium | reported Aug 2026 | mentions 1 (single report)

**Source:** a reported Amazon interview (Aug 2026)

## Problem

You are given one layer of a neural network and a simple description of an accelerator. The layer multiplies an input by a weight matrix, adds a bias, applies GELU, and then adds a residual:

`Y = GELU(X @ W + bias) + residual`

Do the following work by hand for batch size 1 and again for batch size 256.

1. Calculate the compute time.
2. Calculate the memory time.
3. Calculate the end-to-end latency of the layer.
4. Prove whether the layer is compute-bound or memory-bound.

The prompt leaves several facts open. State what you assume about them before you calculate.

## Examples

These are the results that the source reports under its own assumptions, which are listed in the last section. Use them to check your work after you finish.

| Batch size | Compute time | Memory time |
|---|---|---|
| 1 | about 0.336 us | about 33.6 us |
| 256 | about 85.9 us | about 39.9 us |

## Constraints

| Quantity | Value |
|---|---|
| Model dimension | 4096 |
| HBM bandwidth | 1 TB/s |
| On-chip SRAM | 25 MB |
| Peak BF16 throughput | 100 TFLOP/s |
| Batch sizes | 1 and 256 |

- **Practice target:** Rebuild the whole table of FLOPs, bytes and times from a blank page in under 10 minutes.

## Variants

- **No overlap (reported):** Suppose the chip cannot move data and compute at the same time. Report the sum of the two times as a separate upper-bound model, and do not mix it with the overlap model.
- **Batch sweep (reported as preparation):** Write a small roofline calculator and raise the batch size until the bound changes. Under the source's assumptions the change happens near batch 108.

## Follow-ups

The source shows no follow-up questions. The probes below are practice probes written for this bank, and `answer.md` answers each one.

1. At what batch size does the bound change, and what is the formula?
2. Does the batch 1 result survive if SRAM keeps part of W from the previous call?
3. Does the batch 256 result survive if the operations are not fused and every intermediate goes to HBM?
4. What changes if the weights are INT8 or INT4?
5. What changes for a full MLP block that expands from D to 4D and back?
6. Which hardware upgrade helps each batch size?
7. How would you confirm the bound on a real chip?
8. What does this say about LLM prefill and decode?

## Assumptions

The first eight choices follow the source's model. The last three are this bank's choices.

1. **Shape of W:** The prompt does not give it. W is square, 4096 x 4096.
2. **Shapes of the other tensors:** X, the residual and Y are each B x 4096, and the bias has 4096 entries.
3. **Data type:** Every tensor is BF16, so each element takes 2 bytes.
4. **Weight traffic:** The prompt does not say whether weights are read on each call. W is read from HBM exactly once per call.
5. **Intermediates:** Bias, GELU and residual are fused with the matrix multiply, so no intermediate leaves SRAM.
6. **Activations:** X and the residual are read from HBM, and Y is written to HBM.
7. **Overlap:** Data movement and compute overlap perfectly, so latency is the larger of the two times.
8. **Elementwise work:** It is left out of the main count because it is lower order. Add it only after stating how many FLOPs one GELU costs.
9. **FLOP convention:** One multiply-add counts as 2 FLOPs, and the 100 TFLOP/s peak uses the same convention.
10. **Units:** MB and TB are decimal, so 25 MB is 25,000,000 bytes and 1 TB/s is 10^12 bytes per second.
11. **Batch size:** B is the number of rows in X. With sequences, B would be batch size times tokens processed per sequence.
