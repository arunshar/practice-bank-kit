# w042: Inference serving for about 100 million daily users

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** ML engineer (runtime and optimization) | **Level:** not stated | **Round:** onsite system design, 60 minutes | **Reported month:** May 2026 | **Mentions:** 1 | **Difficulty:** hard | **Source:** a reported Waymo interview (May 2026)

## Problem

A model has about 100 million daily active users. Design the system that serves its predictions.

Your answer must begin with numbers that you derive yourself. Estimate these three quantities from first principles:

1. **Memory footprint:** Find how much device memory the model needs while it serves traffic.
2. **Memory bandwidth per request:** Find how many bytes the accelerator must move to answer one request.
3. **Latency:** Find the latency that the chosen accelerator can reach.

The interviewer cares most about two ways the system can fail:

- **Slow answers under load:** The slowest requests, such as the 99th percentile, become too slow when traffic is high.
- **Running out of device memory:** The weights, the activations, and the KV cache or other intermediate state do not fit together on the device.

Expect the talk to move across three connected layers. They are the serving system, the efficiency of the accelerator, and the ML framework underneath.

## Examples

The source gives no example inputs or outputs.

## Constraints

- The load is about 100 million daily active users. This is the only number the source gives.
- The model type, model size, requests per user, accelerator and latency target are not stated. Ask about them, or state your own values and continue.

## Variants

The source reports no variants. The two below were written for this bank as extra practice. They are not reported questions.

1. **Single-pass model:** The model is a ranker or an image model with one forward pass and no KV cache. Redo the memory budget and the roofline check.
2. **Onboard model:** The model runs inside a vehicle with a fixed frame deadline and a batch of one. Say which parts of the cloud design no longer apply.

## Follow-ups

The source names these topics. The wording here is ours.

1. How does kernel fusion cut the memory traffic of intermediate results?
2. When does a fused kernel change the verdict between compute-bound and memory-bound?
3. Which memory layout gives contiguous or coalesced access, and why does that matter for peak bandwidth?
4. What does quantization-aware training cost, and when would you choose it?
5. What does knowledge distillation cost, and when would you choose it?
6. What is contrastive learning, and where could it appear in this system?
7. What does `model.eval()` do, and what else does a correct evaluation harness need?

Entry w044 drills these topics as short spoken questions.

## Assumptions

Each open point is resolved here by a choice made for practice. None of these values come from the source or from Waymo.

1. **Model:** The model is a decoder-only language model with 8.03 billion parameters. It has 32 layers, width 4,096, 32 query heads, 8 key-value heads of dimension 128, and a vocabulary of 128,256.
2. **Usage:** Each daily user sends 5 requests per day.
3. **Peak factor:** Peak traffic is 3 times the daily average.
4. **Request shape:** The mean prompt has 1,000 tokens and the mean answer has 200 tokens. The longest allowed context is 8,192 tokens.
5. **Accelerator:** The device has 80 GB of memory, 3.35 TB/s of memory bandwidth, and dense peaks of 989 TFLOP/s in BF16 and 1,979 TFLOP/s in FP8. These match an H100 SXM class GPU.
6. **Efficiency:** Real kernels reach 60% of peak bandwidth and 50% of peak compute. Each decode step adds 2 ms of fixed overhead. Measurements must replace these guesses.
7. **Latency targets:** The 99th percentile target is 500 ms for time to first token (TTFT) and 50 ms for time per output token (TPOT).
8. **Availability:** Three regions serve traffic, and any two of them can carry the full peak.
9. **Response style:** Tokens are streamed to the user as they are produced.
