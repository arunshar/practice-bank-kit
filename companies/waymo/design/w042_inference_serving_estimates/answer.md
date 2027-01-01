# w042 answer: Inference serving for about 100 million daily users

All model, traffic and hardware values below are the assumptions from `question.md`. Sizes use decimal units, so 1 GB is 10^9 bytes. Fleet sizes are estimates, and a load test must confirm them.

**The answer in one paragraph:** Peak load is about 17,400 requests per second. Prefill is compute-bound and decode is memory-bound, so they need different fixes. A BF16 baseline needs about 3,150 GPUs with headroom and region redundancy. FP8, a larger decode batch and prefix caching bring that to about 1,060. Admission control that reserves KV memory for each request prevents most out-of-memory failures, and chunked prefill protects tail latency.

## **Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

1. **Model:** Is it autoregressive, or does it run one forward pass? I assume an 8B language model because the prompt mentions KV state.
2. **Request shape:** What are the prompt and output lengths, and what is the longest context? I assume means of 1,000 and 200 tokens, with a cap of 8,192.
3. **Latency:** Is the answer streamed? I assume yes, with P99 TTFT of 500 ms and P99 TPOT of 50 ms.
4. **Accelerator:** Is the hardware fixed? I assume an 80 GB device with 3.35 TB/s.
5. **Quality:** How much quality loss is acceptable from compression? I assume that a release needs non-inferiority on a fixed evaluation set.

**ML framing:** The task is to produce the next token given the context, at a fixed quality bar and at the lowest cost that meets the latency target. The serving choices of precision, student size and cache policy change the model's output, so they are ML decisions as well as systems decisions.

## **Scale:**

### Step 1: users to peak requests

```
requests per day   = 100M users x 5               = 500M
average rate       = 500M / 86,400 s              = 5,787 requests/s
peak rate          = 5,787 x 3                    = 17,361 requests/s
peak output tokens = 17,361 x 200                 = 3.47M tokens/s
peak prompt tokens = 17,361 x 1,000               = 17.4M tokens/s
```

### Step 2: memory footprint

```
weights, BF16      = 8.03B x 2 bytes              = 16.1 GB
weights, FP8       = 8.03B x 1 byte               = 8.0 GB
KV per token, BF16 = 2 (K and V) x 32 layers x 8 heads x 128 x 2 bytes
                                                  = 131,072 bytes
KV per mean request (1,200 tokens)                = 157 MB
KV per longest request (8,192 tokens)             = 1.07 GB
```

I use 90% of the device, which is 72 GB, and I reserve 4 GB for activations and the runtime.

| Item | BF16 | FP8 weights and 8-bit KV |
|---|---|---|
| Weights | 16.1 GB | 8.0 GB |
| Activations and runtime | 4 GB | 4 GB |
| Left for KV | 51.9 GB | 60.0 GB |
| Mean requests that fit | 330 | 762 |
| Longest requests that fit | 48 | 111 |

The weights fit easily. The danger is the last row. A batch of 64 mean requests needs 10.1 GB of KV, but a batch of 64 longest requests needs 68.7 GB. That does not fit in 51.9 GB, so a limit on batch size alone does not prevent an out-of-memory failure.

Two activation mistakes can also exhaust memory:

- **Logits for every position:** A batch of 64 prompts of 1,000 tokens needs 64 x 1,000 x 128,256 x 4 bytes = 32.8 GB in FP32. Serving needs only the last position, which takes 32.8 MB.
- **Stored attention scores:** One 8,192-token sequence needs 32 x 8,192^2 x 2 bytes = 4.3 GB per layer. A fused attention kernel never stores this matrix.

### Step 3: FLOPs, bytes and the roofline verdict

The ridge point is peak compute divided by peak bandwidth. For BF16 it is 989 / 3.35 = 295 FLOPs per byte. With the efficiency guesses it is (0.5 x 989) / (0.6 x 3.35) = 246. A workload below the ridge waits on memory, and a workload above it waits on arithmetic.

A forward pass costs about 2 FLOPs per parameter per token, plus a small attention term.

**Prefill of 1,000 tokens:**

```
FLOPs     = 2 x 8.03B x 1,000 + attention = 16.3 TFLOP
bytes     = one read of the weights       = 16.1 GB (other traffic is small)
intensity = 16.3T / 16.1G                 = about 1,016 FLOPs/byte
time      = 16.3T / (0.5 x 989T)          = 33 ms
verdict   = compute-bound
```

**Decode of one step, with a batch of B and a mean context of 1,100 tokens:**

```
FLOPs = B x 16.6 GFLOP
bytes = 16.1 GB of weights + B x 144 MB of KV
time  = bytes / (0.6 x 3.35 TB/s) + 2 ms
```

| Precision | B | Bytes per step | FLOPs per byte | Step time | Tokens/s per GPU |
|---|---|---|---|---|---|
| BF16 | 1 | 16.2 GB | 1.0 | 10.1 ms | 99 |
| BF16 | 64 | 25.3 GB | 42 | 14.6 ms | 4,389 |
| BF16 | 256 | 53.0 GB | 80 | 28.4 ms | 9,029 |
| FP8 | 64 | 12.6 GB | 84 | 8.3 ms | 7,720 |
| FP8 | 128 | 17.3 GB | 123 | 10.6 ms | 12,092 |

Decode is memory-bound in every row. Batching shares the weight read, but each sequence still reads its own KV. The BF16 intensity can therefore never pass 16.6 GFLOP / 144 MB = 115 FLOPs per byte at this context length. That limit is below the ridge, so no batch size makes this decode compute-bound.

**Bytes for one request:** Prefill moves 16.1 GB if the prompt runs alone. At B = 64, each output token carries 25.3 / 64 = 0.40 GB, so 200 tokens move about 79 GB. At B = 1, the same answer would move about 3.2 TB. Batching is the largest single saving in the system.

### Step 4: device count

| Step | BF16, B = 64 | FP8, B = 128, 40% of prompt tokens cached |
|---|---|---|
| Prefill time per request | 33 ms | 10 ms |
| Prefill GPUs at peak | 573 | 173 |
| Decode GPUs at peak | 791 | 287 |
| Sum | 1,364 | 460 |
| Divide by 0.65 target utilization | 2,098 | 708 |
| Multiply by 1.5 to survive one lost region | 3,147 | 1,062 |

The 40% cache hit rate is a guess that depends on how many requests share a system prompt or a conversation history. The sum is also conservative. Prefill waits on compute while decode waits on memory, so running both in one step can overlap part of the work.

### Step 5: latency

An idle GPU gives a TTFT near 33 ms plus the network. In BF16 at B = 64, each output token takes 14.6 ms, so a full answer takes about 200 x 14.6 ms = 2.9 s. The mean request is inside both the TTFT and the TPOT target, so queueing, interference and long prompts decide the P99.

| P99 TTFT budget | Time |
|---|---|
| Network and TLS | 60 ms |
| Gateway, tokenizer and input safety check | 40 ms |
| Queue wait | 250 ms |
| Prefill | 100 ms |
| First sample, output check and first flush | 50 ms |
| Total | 500 ms |

The 100 ms prefill line covers a prompt of about 2,900 tokens in BF16 when the prompt runs alone. Chunked prefill on a shared GPU is slower, because each 512-token chunk shares its step with 64 decodes and takes about 21 to 31 ms. The same 100 ms then covers only 3 to 4 chunks, or about 1,500 to 2,000 tokens. The longest prompt of 8,192 tokens needs about 302 ms alone and about 370 to 540 ms in 16 chunks, so it misses the target if it also waits the full 250 ms in the queue. I would give long prompts their own TTFT target, or serve them from a separate pool.

## **API:**

```
POST /v1/generate
  { request_id, session_id, model_alias, messages,
    max_output_tokens, priority, deadline_ms, stream: true }
-> stream of { token_text, index }, then { finish_reason, usage, model_version }

DELETE /v1/generate/{request_id}     cancels the request and frees its KV blocks
```

- `max_output_tokens` is required because admission control uses it to reserve memory.
- `request_id` makes a retry safe before the first token is sent. A stream that has started is not retried silently.
- The service returns 429 with a retry time when it sheds load. It rejects a prompt over the context limit before the prompt reaches a GPU.

## **Data model:**

| Record | Main fields | Store |
|---|---|---|
| ModelVersion | version, weights location, checksum, precision, evaluation report, state | Registry with a relational database |
| Deployment | region, version, traffic share, batch limits | Config store with rollback |
| Sequence | request id, tokens, block list, deadline, state | GPU worker memory |
| KVBlock | block id, prefix hash, reference count, last use | GPU memory, with host memory as a second tier |
| RequestLog | version, lengths, TTFT, TPOT, finish reason, sampled text if the user consents | Event stream, then object storage |

At about 4 bytes per token, full logs of 500M requests with 1,200 tokens would take about 2.4 TB per day. I log metrics for every request and text only for a consented sample.

## **Architecture:**

```
 clients
    |
 [edge + regional gateway]  auth, rate limit, length check
    |
 [input safety check] --- refuse ---> client
    |
 [router]  prefix hash affinity, free KV blocks, queue depth
    |
    +--------------------+--------------------+
    v                    v                    v
 [GPU worker]         [GPU worker]         [GPU worker]
   admission: reserve KV blocks
   scheduler: continuous batching + chunked prefill
   engine:    fused kernels, FP8
   KV pool:   paged blocks, prefix cache
    |
 [output safety check + stream] ---> client
    |
 [event log] -> [metrics, alerts] -> [autoscaler]
            -> [evaluation set, training data] -> [registry] -> [canary]
```

One request passes through these steps:

1. The gateway checks the user, the quota and the length.
2. The router prefers a worker that already holds the prefix. It chooses another worker if that one is short of KV blocks or has a long queue.
3. The worker admits the request only when it can reserve enough blocks.
4. The scheduler adds prompt chunks to steps that also decode running sequences.
5. Each token is checked and streamed, and the blocks are freed or kept as prefix cache at the end.

**The model and its baseline:** The baseline is the BF16 model with static batching. Each candidate changes one thing, such as FP8 weights, 8-bit KV or a distilled student. I compare each candidate with the baseline on quality, latency and cost.

**Features and labels:** The input features are the prompt, the conversation history and any retrieved text. The labels are reference answers, human preference pairs and safety labels. Thumbs-up signals are weak labels because few users give them and those users are not typical.

**Metrics:**

- **Offline quality:** Track task accuracy, preference win rate against the baseline, safety violation rate, and perplexity as a fast check. Report results by language and by prompt length.
- **Offline performance:** Replay a real arrival trace and record P50, P95 and P99 for TTFT and TPOT.
- **Online:** Track goodput, which is the number of requests per second that meet both latency targets. Also track task completion, regeneration rate and cost per 1,000 requests.

## **Deep dives:**

### 1. Keeping P99 latency low under load

- **Continuous batching:** Static batching makes short answers wait for the longest one. Continuous batching adds and removes sequences at every step, so a free slot is used at once.
- **Chunked prefill:** An unchunked 8,192-token prompt takes about 302 ms, and every running stream on that GPU would pause for that time. A 512-token chunk takes about 17 ms. A BF16 step with 64 decodes and one chunk takes about 21 ms if compute and memory traffic overlap fully. It takes about 31 ms if they do not overlap. Both values are under the 50 ms target.
- **Batch size limit:** A larger batch raises throughput and also raises TPOT. In BF16, moving from B = 64 to 256 doubles tokens per second and raises the step from 14.6 to 28.4 ms. I choose the largest batch that keeps P99 TPOT inside the target with chunks included.
- **Headroom:** Queue wait grows very quickly as utilization approaches 100%, so I plan for 65%.
- **Load shedding:** The worker drops requests whose deadline has already passed. It sheds low-priority work first.
- **Separate prefill and decode pools:** This split removes interference and lets each pool scale alone. The KV of a 1,000-token prompt is 131 MB, which takes about 2.6 ms on a 400 Gb/s link. I start with chunked prefill on shared workers and split them only if P99 TPOT still fails.

### 2. Preventing out-of-memory failures

1. Allocate one fixed KV pool at startup, so that the cache never competes with activations.
2. Divide it into blocks of 16 tokens. Each block is 2.1 MB across all layers in BF16. Paging avoids reserving a full 8,192-token area for each request.
3. Admit a request only if its prompt blocks and its expected output blocks fit. Keep a reserve for running sequences that grow.
4. When the pool is nearly full, evict unused prefix blocks first. Then pause the newest low-priority sequence, and swap its KV to host memory or recompute it later.
5. Cap prefill tokens per step, because this cap also bounds activation memory.
6. Test the worst case before release with a full batch of the longest prompts.

Expected output length is a prediction, so reserving for the mean admits more work and causes some preemption. Reserving for the maximum is safe and wastes memory. I would reserve for a high percentile and alert on the preemption rate.

### 3. Choosing optimizations from the verdict

| Technique | Prefill (compute-bound) | Decode (memory-bound) |
|---|---|---|
| FP8 weights and arithmetic | Helps through higher peak FLOP/s | Helps by halving the weight bytes |
| 8-bit KV | Small effect | Helps, and doubles KV capacity |
| Larger batch | Little effect once compute is full | Large effect until KV reads dominate |
| Prefix cache | Removes the cached prefill work | No direct effect |
| Speculative decoding | No effect | Helps most at small batch sizes |
| Smaller student | Helps | Helps |

Speculative decoding uses a small draft model to propose tokens that the large model checks in one pass. With 4 proposed tokens and an independent 70% acceptance rate, each pass yields (1 - 0.7^5) / 0.3 = 2.8 tokens on average. The gain shrinks at large batch sizes because the extra checked tokens cost compute and KV space.

### 4. Overlapping compute with memory transfer

The engine can prepare the next batch on the CPU while the GPU runs the current step. It can also copy swapped KV blocks from host memory on a separate stream. Both changes hide transfer time behind useful work, and the second needs explicit synchronization between the copy and the compute streams.

## **Trade-offs:**

| Choice | Benefit | Cost | My decision |
|---|---|---|---|
| Large or small batch | More throughput | Higher TPOT | Use the largest batch that meets P99 |
| FP8 or BF16 | Half the bytes | Possible quality loss | Use FP8 after the quality gate passes |
| Shared or separate pools | Simple and flexible | Prefill interferes with decode | Start shared, then split if data shows a need |
| Prefix affinity or even load | Saves prefill | Hot workers | Use affinity with a queue limit |
| One large GPU or several small ones | No cross-device traffic | Less flexible supply | Use one GPU per replica, since 8B fits |
| Region redundancy | Survives a lost region | 50% more devices | Keep it, and run batch jobs on idle capacity |

## **Failure modes and monitoring:**

| Failure | Signal | Response |
|---|---|---|
| Traffic spike | Queue wait and P99 TTFT rise | Shed load, shorten output caps, scale out |
| KV pool is full | Free blocks fall and preemptions rise | Evict prefix blocks, tighten admission |
| Activation memory spike | Allocator peak nears the 4 GB reserve | Lower the prefill token cap |
| Slow GPU | Step time is high against its peers | Drain the worker and replace it |
| Worker crash | Heartbeat is lost | Retry requests with no output yet, and report an error on started streams |
| Region loss | Health checks fail | Shift traffic to the two other regions |
| Bad model release | Quality or safety metric falls in the canary | Roll back through the model alias |
| Quality drift | Sampled scores fall for one user group | Refresh the evaluation set and review the data |

**Autoscaling:** I scale on queue wait and on free KV blocks. GPU utilization is a poor signal because a memory-bound GPU can report high utilization at low throughput. A new worker must load 16 GB of weights, which takes 8 s at 2 GB/s before warm-up. I therefore keep warm spares and scale ahead of the daily peak.

**Release path:** A new version passes the offline gate, then shadow traffic, then a 1% canary, then a gradual ramp. Quality, safety and latency each hold a veto.

**Feedback loops:** Logged answers can become training data, and the model then learns from its own output. I tag model-written text, keep a fixed human-written evaluation set, and send a small random sample to human raters. Cached or shortened answers also change user behavior, so I record the policy with each log line.

**Safety:** Input and output checks run on every request, and they fail closed for high-risk topics. The prefix cache is separated by tenant so that timing cannot leak another user's prompt. Quantized and distilled models repeat the full safety evaluation, because average quality can hide a safety regression.

## **Follow-ups:**

**1. How does kernel fusion cut intermediate traffic?** Fusion runs several operations in one kernel and keeps intermediate values in registers or on-chip cache. Take `y = silu(a * x + b)` on 2-byte tensors. Three separate kernels make 5 reads and 3 writes, so they move 16 bytes per element. One fused kernel reads `a`, `x` and `b` and writes `y`, so it moves 8 bytes. The traffic halves, and two extra launches disappear. The costs are compile time, more kernel variants, harder debugging, and possible register pressure.

**2. When does fusion change the verdict?** In the example above, counting about 3 FLOPs per element, intensity rises from 0.19 to 0.38 FLOPs per byte. That is far below 295, so the kernel is twice as fast and still memory-bound.

Attention can cross the ridge. For one head with T tokens, the two matrix products cost about 512 T^2 FLOPs.

- **Separate kernels:** The score matrix is written, read, written and read again, which moves about 8 T^2 bytes. The intensity is at most 64, and it is about 57 at T = 1,000 once Q, K, V and the output are counted. The work is memory-bound.
- **Fused kernel:** Only Q, K, V and the output touch device memory, which is about 1,024 T bytes. The intensity is about T / 2, so it is 500 at T = 1,000.

Under ideal caching, the fused kernel becomes compute-bound above roughly 590 tokens. After that point, more bandwidth work does not help, and faster arithmetic does. Fusion does not remove the weight reads in decode, so decode stays memory-bound.

**3. Which memory layout reaches peak bandwidth?** GPU memory is fetched in fixed-size pieces. If threads read neighboring addresses, the hardware merges the reads, and this is called coalescing. If each thread uses 4 bytes from a separate 32-byte sector, only one eighth of the traffic is useful. The useful peak falls from 3.35 to about 0.42 TB/s. I store each KV block contiguously per layer, with the token and head dimensions in the order that the attention kernel reads. I also align tensors, avoid needless transposes, and use separate arrays per field.

**4. What about quantization-aware training (QAT)?** QAT simulates rounding in the forward pass and passes gradients through it with a straight-through estimator. The weights then learn to tolerate low precision. It costs a training run, training data and tuning time. I try post-training quantization first because it needs only a small calibration set. I choose QAT when that result fails the quality gate, which is more likely at 4 bits than at 8.

**5. What about distillation?** A small student learns to match a large teacher's output distribution, often with a softened KL loss plus the normal label loss. A 3B student would need about 3/8 of the weight bytes and FLOPs per token. It costs teacher inference, a full training run and usually some quality on rare cases. I choose it when quantization is not enough and the product can accept a narrower model. The student can also act as the draft model for speculative decoding.

**6. Where does contrastive learning fit?** It trains an encoder to pull matching pairs together and push other pairs apart, usually with the InfoNCE loss. Batch size, hard negatives and temperature matter most. In this system it could train the embedding model for retrieval. It could also support a semantic cache, but near matches can return a wrong answer. I would use exact prefix caching first.

**7. What does `model.eval()` do?** It switches layers such as dropout and batch normalization to inference behavior. It does not turn off gradient tracking. The harness also needs `torch.inference_mode()`, which avoids storing autograd state and saves memory. A model with only layer normalization and zero dropout gives the same output in both modes, but the call is still a safe habit. The harness should also fix the tokenizer, prompt template, sampling settings and seeds. It must test the same precision, kernels and batch sizes that production uses.

**Practice variant, single-pass model:** The KV row disappears and activations dominate the batch limit. The model usually runs above the ridge at moderate batch sizes, so FP8 arithmetic and dynamic batching with a short wait matter most.

**Practice variant, onboard model:** The batch is one and the deadline is fixed, so worst-case latency replaces average throughput. Memory is allocated statically. Autoscaling, load shedding and retries do not apply, and the vehicle needs a safe fallback when a frame misses its deadline.

## **What a strong answer shows at each level:**

The report does not state a level or show a scoring sheet. It says that the round rewards candidates who lead the estimate and tie each optimization to it. The split below is our judgment.

- **Mid level:** The candidate gets from users to peak requests, sizes the weights correctly, and proposes batching and quantization. They need some prompting to include the KV cache.
- **Senior:** The candidate leads the estimate, separates prefill from decode, and uses the ridge point to choose fixes. They budget for the longest request and state a P99 target early.
- **Staff:** The candidate also shows why KV reads cap decode intensity at any batch size, and explains when fusion crosses the ridge. They name which guesses matter most, plan the measurement, and connect cost, quality gates and region failure.

**Suggested pace for 60 minutes:** Spend 5 minutes on questions, 15 on estimates, 10 on the architecture, 20 on the two failure modes, and 10 on follow-ups.

**Common mistakes:** Candidates draw boxes before they have numbers. They budget only for weights. They call the whole model compute-bound without splitting prefill from decode. They also list techniques without saying which number each one changes.
