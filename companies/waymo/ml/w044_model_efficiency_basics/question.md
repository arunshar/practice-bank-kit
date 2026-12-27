# w044: Spoken questions on model and accelerator efficiency

**Kind:** ml-fundamentals | **Topic:** deep learning basics | **Roles:** MLE (runtime and optimization) | **Level:** not stated | **Round:** follow-ups inside a 60 minute onsite system design round | **Reported month:** May 2026 | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Waymo interview (May 2026).

## Problem

You have just sized an inference serving stack for a model with about 100 million daily active users (w042). The interviewer now moves down to the accelerator and the ML framework. Answer each question aloud in two minutes or less, and connect each answer to bandwidth, latency or device memory.

1. What is kernel fusion, and how does it cut the memory traffic of intermediate results?
2. How can a fused kernel change your verdict that a workload is compute-bound or memory-bound?
3. Why does contiguous or coalesced memory access matter for reaching peak bandwidth?
4. What is quantization-aware training? What does it cost, and when would you choose it?
5. What is knowledge distillation? What does it cost, and when would you choose it?
6. What is contrastive learning?
7. What does `model.eval()` do, and where does it belong in an evaluation harness?

## Examples

The source gives no worked examples. A drill can use these practice inputs, which were made up for this bank.

| Item | Value |
|---|---|
| Model | Decoder transformer, 7 billion parameters, 32 layers, width 4,096 |
| Accelerator | 312 TFLOP/s peak at FP16, 2 TB/s memory bandwidth, 80 GB memory |
| Context | 2,048 cached tokens per sequence |
| Memory reserve | 8 GB for the runtime, activations and fragmentation |

## Constraints

- The parent design serves about 100 million daily active users.
- The two failures that matter are high tail latency under load and running out of device memory.
- The source states no model, accelerator, request rate or latency target.
- The source advises a two-minute answer on each of fusion, quantization-aware training and distillation. Each one should say what the method gains and what it costs.

## Variants

No variants are reported.

## Follow-ups

- Link each optimization to the bandwidth, latency or memory estimate from w042. The source says that this link is what the round rewards, and that a bare list of techniques is not enough.
- Compute the arithmetic intensity of a workload, classify it, and then say which optimizations help.
- Derive the memory budget (weights, activations and cache) at two precisions. Show how batch size and sequence length lead to an out-of-memory error.

## Assumptions

1. **Wording:** The source names topics and does not quote the interviewer. The seven questions are phrased for this bank.
2. **Model and accelerator:** Neither is stated. The answers use the practice inputs in Examples, and a real interview needs the interviewer's numbers.
3. **Traffic:** Requests per user are not stated. The answers assume 10 requests per user per day, a peak factor of 3, and 100 output tokens per request. These inputs differ from the ones in w042 on purpose, so that you practice the method on a second model and device. Do not mix numbers from the two entries.
4. **Model family:** The source mentions KV or other intermediate state, so the answers assume a transformer decoder. The same method works for a perception model without a KV cache.
5. **Framework:** `model.eval()` is a PyTorch call, so the answers assume PyTorch.
6. **Answer length:** The target is a one-breath answer first, followed by detail up to two minutes.
7. **Code:** No coding is reported for these questions, so this entry has no tests.
