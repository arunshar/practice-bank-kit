# n032: Design an LLM inference API with batched GPU serving

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** SWE, MLE, Infra Eng | **Level:** not given | **Round:** phone screen and onsite system design, 55 minutes | **Reported month:** Oct 2026 (last asked 20 Oct 2026) | **Mentions:** 22 on the listing card, and 11 in the trend guide for May to Oct 2026 (the counts overlap) | **Frequency:** very high | **Difficulty:** hard

**Source:** a reported Anthropic interview (Oct 2026). Part of the answer is reused from the LLM serving entry in the Amazon bank (a160).

**Round format:** This is the default system design round. You type in a plain Google Doc. The interviewer often gives you three boxes (client, API, GPU pool) and wants written reasoning more than drawing. The discussion goes deep on one or two areas and skips a full template walk.

## Problem

Design an API that serves large language models from a pool of GPUs. Many clients send prompts, and the service must group their requests into batches so that the GPUs stay busy.

The service must do the following:

- It accepts generation requests, and each client chooses a streamed answer or one complete answer.
- It sends each request to one of many model replicas spread over the GPUs.
- It forms batches at the model layer. GPU use should be high, and tail latency must stay within a limit.
- It hosts several models and several versions of each model at the same time.
- It handles the slow first request to a model that has been idle and is not loaded.

Be ready to discuss these points:

- how throughput trades against latency
- what the key-value (KV) cache does, and why decoding limits speed
- what one token costs, and whether GPU memory or GPU compute runs out first
- what long prompts do to normal latency and to tail latency
- where safety checks belong in the request path

## Examples

The full service has no published example. This exchange was made up for practice.

```text
Request:   model = "chat-large", stream = true, max_output_tokens = 400
           messages = [user: "Explain what a KV cache stores."]

Stream:    started   request_id = "r1", model_version = "v12"
           token     "A"
           token     " KV"
           ...
           finished  reason = "stop", input_tokens = 14, output_tokens = 180
```

The fixed-batch version of the round gives this function, which you may not change:

```python
def batchstring(inputs: list[str]) -> list[str]: ...
```

```text
input size     1 <= len(inputs) <= 100
output         one string for each input, in the same order
run time       about 100 ms for every batch, whatever its size
concurrency    one GPU instance runs exactly one batch at a time

batchstring(["p1", "p2", "p3"])  ->  ["answer to p1", "answer to p2", "answer to p3"]
```

## Constraints

- The full version gives no traffic, model size or latency target. You must state your own numbers.
- In the full version, a new GPU machine takes minutes to become ready.
- In the fixed-batch version, the client makes a synchronous HTTP call and waits for the answer.
- In the fixed-batch version, the 95th percentile (P95) end-to-end budget is typically 500 ms.
- In the fixed-batch version, the design must work at 100 requests per second and at 10,000 requests per second.
- Free and paid users share the service.

## Variants

1. **Fixed-batch GPU API:** You design only the layer that collects requests, calls `batchstring` and returns each answer to its caller. Free and paid requests wait in separate priority queues that feed one batcher. The report gives a floor of 10,000 / (100 / 0.1) = 10 GPUs at 10,000 requests per second.
2. **Design document review:** This form is becoming more common. You get a finished inference server design with deliberate weaknesses, and you critique it before the follow-ups start. The interviewer cares most about batching. Candidates who comment on every box run out of time.
3. **Fixed-batch review:** The document fixes the batch function. The interviewer rules out continuous batching, GPU autoscaling and rate limiting, so everything happens in collection and dispatch. Some interviewers give few hints and ask follow-ups only after they hear the expected answer. Keep proposing concrete mechanisms.
4. **Broader reviews:** One review in August 2026 covered batching, load shedding, rate limiting, caching and idempotency. Another fixed 10,000 queries per second and 100 ms per batch. It then asked for the server count, the overload plan and the split of capacity across models.
5. **Eight shared GPUs:** The pool has exactly eight GPUs. One model needs one GPU per batch, and the other needs all eight at once. You design the scheduling algorithm.
6. **Phone screen form:** You read the document for a few minutes and then only talk, with no diagram. Load balancing and batching come first, and variant 5 follows.
7. **Batch inference phone screen:** The trend guide lists one such screen (Oct 2026) with the keyword throughput. It gives no prompt, so its link to this question is a guess.

A nearby entry, n027 (model_weight_distribution), covers how weights reach many machines quickly.

## Follow-ups

1. Would you use continuous batching or fixed micro-batches?
2. Would you put prefill and decode on different replicas, or only under different schedulers?
3. A GPU machine takes minutes to start. What holds back the traffic until it is ready?
4. How can new GPU machines become ready sooner?
5. How do you set rate limits for paid and free users, and is the limit per key or per account? What happens in a burst?
6. A GPU fails in the middle of a batch. How do retries and idempotency keys work?
7. Half of the GPUs fail at once. How do you protect the service promise?
8. What is the theoretical maximum throughput, and why does an online service with a latency limit reach less than an offline benchmark?
9. Is a cache worth having when its hit ratio is low?
10. How do you balance load across GPUs, and why is random or round-robin dispatch not enough?
11. How many servers do you need, and which missing facts prevent an exact number?
12. Trace a mixed queue of one-GPU and eight-GPU batches on eight GPUs. Show each reservation, the drain and the moment when a waiting small batch runs.
13. Do safety checks run before the model, after it, or both?
14. What do long prompts do to latency?

## Assumptions

Each item settles one open point. The report states none of these choices unless the item says so.

1. **Version:** I ask first which version I have. `answer.md` covers the full service and the fixed-batch service.
2. **What may change:** In a review, I ask which parts of the design are fixed. If nobody says, I treat only the batch function as fixed.
3. **Model:** The full version uses a dense decoder with 70 billion parameters, 80 layers, 8 KV heads per layer and a head dimension of 128.
4. **Precision:** Weights use 8 bits, and KV entries use 16 bits.
5. **Traffic for the full version:** The average is 50 requests per second and the peak is 200. The average input is 1,500 tokens and the average output is 300 tokens.
6. **Prefix reuse:** The KV prefix cache already covers 40% of input tokens.
7. **Latency for the full version:** At P95, the first visible token arrives within 1.5 seconds for inputs up to 4,000 tokens. Later tokens arrive within 50 ms of each other, and the average gap is 30 ms.
8. **Context limit:** Prompts can have up to 32,000 tokens.
9. **Hardware:** Each GPU has 80 GB of memory, 3.35 TB/s of memory bandwidth and about 989 trillion 16-bit operations per second.
10. **Latency for the fixed-batch version:** The P95 budget is 500 ms end to end. The report calls this typical, so I confirm it.
11. **Failure target:** Peak traffic must survive the loss of one of three zones.
12. **GPU floor:** The floor of 10 GPUs assumes full batches, no failures and no queueing. It is a lower bound and not a plan.
13. **Eight-GPU variant:** Both models fit in GPU memory together, batches cannot be interrupted, and each batch takes 100 ms.
14. **Privacy:** Prompt text is not logged by default and is not used for training.
