# a160: LLM serving system, answer

**Short answer:** Put a stateless gateway in front of a pool of GPU replicas. The gateway handles identity, token quotas, safety checks and streaming. A router sends each request to a replica that already holds its prefix in cache, unless that replica is too busy. Each replica runs continuous batching, a paged KV cache and chunked prefill. Under my assumptions the fleet needs 36 replicas of 4 GPUs at peak, and 54 replicas to survive the loss of a zone.

**Plan for the round:** Leadership Principles questions often take 20 to 30 minutes, so expect 25 to 35 minutes for the design. Spend 4 minutes on scope, 6 on arithmetic, 3 on the API, 6 on the diagram and the rest on two deep dives. Choose batching with KV memory first, and routing second.

**Two terms to define early:** Prefill reads the whole prompt in parallel and produces the first token. Decode then produces one token per step for each sequence. Prefill is usually limited by compute, and decode is usually limited by memory bandwidth. Most of the design follows from this difference.

## **Clarify:**

I would ask these questions, and I give the answer that I assume when the interviewer leaves it open.

| Question | Assumed answer | Why it matters |
|---|---|---|
| Who calls the service? | Many customers call a streaming API | It needs quotas and isolation |
| Which model, and do we choose it? | A dense model with 70 billion parameters | It sets GPU count per replica |
| How many requests, and how long are they? | 50 per second on average and 200 at peak, with 1,500 input and 300 output tokens | Tokens drive cost, not request count |
| What latency is needed? | First visible token within 1.5 s and later tokens within 50 ms, both at p95 | It limits the batch size |
| How long can a prompt be? | 32,000 tokens | It drives KV memory |
| Is there offline work? | Yes, at low priority | It fills idle GPUs |
| What must never happen? | One customer sees another customer's text | It shapes caching and logging |

**Framing:** The product goal is a useful answer, delivered fast, at a cost that the business can pay. The serving goal is to maximize goodput, which is the number of requests per second that meet both latency targets. Raw tokens per second is a poor goal, because a huge batch raises it while every user waits.

## **Scale:**

**Traffic:**

```text
requests per day      50 x 86,400            = 4.32 million
peak input tokens     200 x 1,500            = 300,000 per second
peak uncached input   300,000 x 0.6          = 180,000 per second
peak output tokens    200 x 300              =  60,000 per second
```

**Memory for one replica:** The weights take 70 GB at 8 bits. One 80 GB GPU has almost no space left for the KV cache, so I use 4 GPUs with tensor parallelism.

```text
KV per token     2 x 80 layers x 8 heads x 128 dims x 2 bytes = 327,680 bytes
KV pool          320 GB x 0.9 - 70 GB weights - 8 GB working  = 210 GB
tokens in pool   210 GB / 327,680 bytes                       = about 640,000
average sequence 1,500 input + half of 300 output             = 1,650 tokens = 0.54 GB
largest sequence 32,000 tokens                                = 10.5 GB, so only 20 fit
```

**Time for one step:** I assume that the GPUs reach 60% of peak bandwidth and 40% of peak compute. These are guesses that a load test must replace. The model also adds the memory and compute times together and leaves out communication between GPUs.

```text
bandwidth       4 x 3.35 TB/s x 0.6  = 8.04 TB/s
compute         4 x 989 TFLOP/s x 0.4 = 1,582 TFLOP/s
read weights    70 GB / 8.04 TB/s                    = 8.7 ms per step
read KV         0.54 GB / 8.04 TB/s                  = 0.067 ms per sequence
compute token   2 x 70 billion / 1,582 TFLOP/s       = 0.088 ms per token
```

**Fleet size:** Let N be the number of replicas and T the step time in seconds. Every active sequence emits one token per step, so each replica holds T x 60,000 / N sequences. It also prefills T x 180,000 / N tokens per step.

```text
T = 0.0087 + T x L / N
L = 60,000 x (0.067 + 0.088) ms + 180,000 x 0.088 ms = 9.34 + 15.93 = 25.3 replicas of work
T = 0.0087 / (1 - 25.3 / N)

N = 27   T = 136 ms     far too slow
N = 30   T =  55 ms     misses the target
N = 36   T =  29 ms     meets the 30 ms average
N = 54   T =  16 ms     normal state with all three zones
```

The first 26 replicas only keep up with the work. The next 10 buy latency. The step time rises very sharply as N gets close to 25.3, so a small drop in capacity can cause a large latency problem.

**Failure headroom:** The fleet must still have 36 replicas after one of three zones fails. I run 18 per zone, which is 54 replicas, 216 GPUs and 27 nodes.

**Concurrency check:** By Little's law, 60,000 tokens per second x 0.0292 s gives about 1,750 active sequences. That is 49 per replica at N = 36, and they use about 80,000 of the 640,000 KV tokens. Average traffic therefore does not fill KV memory. The free space holds cached prefixes and absorbs long prompts.

**First-token check:** I cap prefill at 256 tokens per step. A step with 64 sequences then takes 8.7 + 10.0 + 22.6 = 41 ms, which is under the 50 ms limit.

```text
gateway and network                     100 ms
prefill of 4,000 tokens, 16 steps x 41  660 ms
output safety hold-back, 8 tokens       230 ms
left for queueing                       510 ms
total                                 1,500 ms
```

The cap allows about 6,200 prefill tokens per second per replica. Peak demand after a zone loss is 180,000 / 36 = 5,000, so prefill runs at about 81% of its cap. This is the tightest part of the design, and it is the first number that I would test.

**Cost:** At an illustrative price of $3 per GPU-hour, 216 GPUs cost $15,552 per day. That is about $0.0036 per request with no autoscaling.

**What the numbers say:** Prefill is 63% of the load, so prefix caching is the largest single saving. Without it, L rises from 25.3 to 35.9 and the fleet at peak grows from 36 to 51 replicas.

## **API:**

```text
POST /v1/generate
  headers  Authorization, Idempotency-Key
  body     model, messages, max_output_tokens, temperature, top_p, stop,
           response_schema (optional), priority = interactive | batch, stream

  stream   started  {request_id, model_version}
           token    {index, text}
           finished {reason, input_tokens, cached_tokens, output_tokens}
           error    {code, retryable}

DELETE /v1/requests/{request_id}      stops generation and frees GPU memory
POST   /v1/batches                    takes a file of requests for offline work
```

- **Streaming:** I use server-sent events, because data flows one way and HTTP proxies handle it well. The gateway turns off proxy buffering.
- **Errors:** A 400 means bad input or a prompt over the context limit. A 429 means that the customer is over quota. A 503 means that the service is overloaded. The service sends all three before the first token.
- **Cancellation:** A closed connection cancels the request. Otherwise the GPU keeps working for a user who has left.
- **Token index:** Each token event has an index, so a client can detect a gap or a repeat.
- **Idempotency:** The key stops a retry from starting the same generation twice while the first one is running. It does not promise the same text, because sampling is random.

## **Data model:**

| Data | Key | Main fields | Store |
|---|---|---|---|
| Model version | `model_id, version` | weights location, checksum, tokenizer, chat template, precision, engine settings, state | replicated key-value table, weights in object storage |
| Route | `model alias` | version weights such as 95% v12 and 5% v13 | same table, cached by routers |
| Tenant policy | `tenant_id` | tokens per minute, maximum concurrency, priority, logging consent | same table |
| Quota counter | `tenant_id, window` | reserved and used tokens | in-memory store |
| Usage record | `request_id` | tenant, version, token counts, latency, finish reason | append-only stream, then object storage |
| Idempotency record | `tenant_id, key` | request hash, request id, state | in-memory store with a short expiry |
| Replica state | `replica_id` | queued tokens, free KV blocks, heartbeat, prefix hints | in-memory store with a short expiry |
| KV block | hash chain | reference count, last use | GPU memory, with an optional CPU tier |

- **KV block key:** The key is hash(parent hash, token ids in this block, model version, adapter, tenant salt). The chain means that a block matches only when everything before it matches.
- **Source of truth:** KV blocks and replica state can be lost and rebuilt. Usage records need durable storage because they drive billing.
- **Text:** Usage records hold counts and no prompt text. A customer who consents gets sampled text logs, which are redacted, encrypted and deleted on a schedule.

## **Architecture:**

```text
 client
   |  HTTPS, server-sent events
   v
+-------------------------------+      +---------------------+
| Gateway (stateless)           |----->| Quota and policy    |
| auth, tokenize, quota, stream |      +---------------------+
| input and output safety       |----->| Usage stream        |--> billing, metrics
+-------------------------------+      +---------------------+
   |
   v
+-------------------------------+      +---------------------+
| Router                        |<-----| Replica state       |
| version, prefix, load         |      | queue, KV, health   |
+-------------------------------+      +---------------------+
   |               |            |                 ^
   v               v            v                 | heartbeat
 zone A          zone B       zone C              |
 18 replicas     18 replicas  18 replicas --------+
   |
   |  inside one replica (4 GPUs)
   v
+------------------------------------------------------+
| Scheduler: admit, continuous batching, chunked prefill|
| KV manager: paged blocks, prefix cache, eviction      |
| Workers: tensor-parallel model on 4 GPUs, sampler     |
+------------------------------------------------------+
   ^
   |  weights, checked against a checksum
 object storage <-- model registry <-- release pipeline (evals, shadow, canary)

 batch jobs --> durable queue --> router (low priority, only when there is room)
```

**Path of one request:**

1. The gateway checks identity, applies the chat template of the chosen version and counts the tokens.
2. It reserves input tokens plus `max_output_tokens` from the customer's quota. It returns the unused part at the end.
3. The input safety check runs at the same time as prefill, so it adds no delay when the prompt is allowed.
4. The router chooses a version and then a replica.
5. The replica scheduler finds cached prefix blocks and prefills the rest in chunks.
6. The sequence joins the running batch. Tokens flow back through the output check to the client.
7. When the sequence ends, its private blocks are freed and its shared blocks stay cached. The gateway writes one usage record.

**Smallest first version:** One gateway group, several replicas of an existing engine such as vLLM or SGLang, and least-loaded routing are enough to launch. I would add prefix-aware routing after measuring the hit rate. I would not write my own engine.

## **Deep dives:**

**1. Continuous batching:** With static batching, a batch waits for its longest answer, and finished sequences waste their places. Continuous batching makes a new decision after every step. A finished sequence leaves at once and a waiting one takes its place. The scheduler has a token budget for each step. It gives decode tokens their share first and fills the rest with prefill chunks.

**2. Chunked prefill:** A 4,000-token prompt processed in one step takes 4,000 x 0.088 = 354 ms. Every active user would see their stream pause for that time. Chunks of 256 tokens keep each step near 41 ms. A smaller chunk protects the gap between tokens and delays the first token. This setting is the main latency control, so I would tune it with a replay of real traffic.

**3. KV memory:** A simple server reserves the maximum length for each request and wastes most of it. Paged allocation splits the cache into fixed blocks and assigns one only when the sequence grows. Requests with the same prefix share blocks, and a reference count protects them.

- **Admission:** Reserving the full output for every request is safe but admits few of them. I admit based on predicted length and keep 5% of blocks free.
- **When blocks run out:** The scheduler evicts unused prefix blocks first, starting with the least recently used. It then preempts the newest low-priority sequence.
- **Preempted work:** The scheduler can recompute the sequence or copy its KV to CPU memory. Recomputing 1,650 tokens costs about 146 ms of a replica's compute. I start with recompute because it is simpler.

**4. Prefix-aware routing:** Round-robin sends the second turn of a chat to a replica that has never seen the first. Pure prefix routing has the opposite problem, because one popular system prompt can overload one replica. I score each candidate and choose the lowest expected wait:

```text
wait = (queued prefill tokens + uncached tokens of this request) / prefill rate
       + penalty when free KV blocks are low
```

The estimate treats a cache hit as saved work, so a long queue cancels its advantage. The router state is slightly old, so I pick two good candidates and take the better one. A hot prefix then spreads to several replicas by itself.

**5. Fairness and overload:** Limits count tokens, because one 32,000-token request can cost more than twenty normal ones. Each customer has a token bucket and a concurrency limit. The scheduler uses weighted fair queueing by tokens. When predicted wait passes the budget, the service takes these actions in order:

1. It pauses batch work.
2. It lowers the maximum output length for free or low tiers, if the product allows it, and reports this in the finish reason.
3. It sends suitable requests to a smaller model, only for customers who accepted that.
4. It rejects new requests with a 503 and a retry time.

Early rejection is better than a long queue, because a request that times out has already used GPU time.

**6. ML parts of the serving layer:** The large model is given, but two small learned models can improve the system.

- **Router between a small and a large model:** It predicts whether the small model's answer would be good enough.
  - **Labels:** I run both models on a sample of consented or synthetic prompts. The label says whether the small answer is at least as good, judged by people or by task checks. A model judge can add labels after we measure its agreement with people.
  - **Features:** They include prompt length, language, task type, a prompt embedding, the requested output format and past escalations. Every feature must exist before generation starts.
  - **Baseline:** The first baseline sends everything to the large model. The second is a rule on length and task type. The learned model is a small classifier with calibrated scores, and it must beat both.
  - **Threshold:** I choose the threshold that saves the most cost while the quality loss stays inside an agreed limit. I also check that limit for each language and task.
- **Output length predictor:** Its label is the actual output length, which is free but cut off at the limit. The baseline is a running average per customer and task. It affects admission and ordering only, so an error costs time and never changes an answer.

**7. Metrics:**

| Type | Metrics |
|---|---|
| Offline quality | task success, human preference, format validity, refusal rate, safety test results, all split by language and task |
| Offline system | goodput at each request rate, p50, p95 and p99 of both latency targets, on replayed traffic |
| Online product | task completion, regeneration rate, stop rate, user ratings, escalations to a person |
| Online system | latency targets, error rate, prefix hit rate, cost per successful request |
| Guardrails | unsafe output rate, wrong refusals, quality for each segment |

An A/B test assigns by user, because one person's chat turns are not independent. Latency also changes behavior, so I record it for both arms. Otherwise a quality gain and a speed gain look the same.

**8. Feedback loops:** A router that sends easy prompts to the small model changes the data that we later see. I send a small random share of consented traffic to the large model, so the labels stay unbiased. User ratings come from a small and unusual group, so I use them to find problems and not as the only label. Text that the model wrote never enters a training set without review.

**9. Safety:**

- **Input and output checks:** Small classifiers check the prompt during prefill and check the output in short windows. Holding back 8 tokens costs about 230 ms once. A longer hold-back catches more but delays the first visible text. Higher-risk products should use a longer one.
- **Prompt injection:** Text from documents or tools is untrusted data. The serving layer never runs tools by itself, and the calling application must check permissions.
- **Tenant isolation:** A shared prefix cache can leak through timing, because a fast first token shows that someone sent the same text. The tenant salt in the block key prevents sharing across customers. Only public system prompts that we own are shared.
- **When a safety check is down:** High-risk products fail closed. Others switch to a simpler filter and raise an alarm.

**10. Release process:** A version is a bundle of weights, tokenizer, chat template, precision and engine settings. A change in any of them can change the output, so all of them go through the same gates.

1. Run the offline quality, safety and load tests against the current version.
2. Send copied traffic to the new version and discard its answers.
3. Move real traffic to 1%, then 5%, 25% and 100%, with automatic rollback on the guardrails.
4. Keep the old version running for a day, so a rollback is a change of route and not a reload.

Eight-bit weights need the same quality test as a new model. Average scores can hide a loss on long outputs or less common languages.

## **Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| 8-bit weights on 4 GPUs | 16-bit weights, 140 GB | Halves the weight read in each step, at the price of a quality check |
| 4 GPUs per replica | 8 GPUs per replica | Smaller failures and finer scaling, but fewer cached prefixes in one place |
| Chunked prefill on one pool | Separate prefill and decode pools | Simpler to run until long prompts dominate |
| Prefix and load routing | Round-robin | Saves prefill work, but needs fresh replica state |
| Recompute after preemption | Copy KV to CPU | Simpler, and preemption should be rare |
| Early rejection | Unlimited queue | Protects accepted users during overload |
| Existing engine | Custom engine | The team works on routing, quality and cost, where it adds value |

The main tension is among latency, cost and quality. A larger batch lowers cost and slows every stream. A smaller model lowers both cost and latency, but it can lower quality. I would show the product owner this curve and agree on one point.

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| GPU or worker dies | missed heartbeat, engine error | All 4 GPUs leave service, and active streams restart elsewhere |
| Slow GPU | step time above its peers | Drain the replica and check the hardware |
| Zone loss | many heartbeats stop | Router uses the other zones, and batch work pauses |
| KV memory runs out | preemption rate rises | Admit less, and evict cached prefixes |
| Hot prefix | one replica has a long queue | Load term spreads the requests |
| Router state is stale | age of heartbeat | Fall back to least-loaded routing with local counts |
| Bad release | guardrail or quality drop | Route back to the old version |
| Client retry storm | repeated keys and 503s | Add jitter, a retry budget and early rejection |
| Broken numbers or repeated text | invalid values, repetition detector | Stop the stream and quarantine the replica |

**Autoscaling signal:** GPU utilization is a poor signal, because it reads high even when a replica has room. I scale on queued prefill tokens, predicted wait and KV use. A new replica must load 70 GB, which takes 14 s at 5 GB/s, plus engine warm-up. Getting a new node can take minutes. The fleet therefore needs scheduled scaling and a warm reserve.

**Dashboards:** I track first-token time, token gap, queue time, batch size, prefix hit rate, free KV blocks, preemptions, rejections and cost per request. Each one is split by version, zone and input length, because an average hides long prompts. One trace links the gateway, router and engine for each request.

**Alarms:** I page a person when the error budget burns fast, when capacity falls below the zone-loss level or when unsafe output rises. A single failed replica opens a ticket.

## **Follow-ups:**

**1. Long prompts of 32,000 tokens:** One uses 10.5 GB of KV, so only 20 fit in a replica. It also needs 125 chunks of 256 tokens, which take about 5 seconds. I would give long prompts their own pool, larger chunks and a separate latency target. I would limit how many each replica accepts, so they cannot block short requests.

**2. Separate prefill and decode pools:** Separation lets each pool scale by itself and removes the interference between them. The cost is moving the KV cache. A 4,000-token prompt has 1.3 GB, which takes about 26 ms at 50 GB/s. That is acceptable on a fast network. I would do it when chunked prefill cannot meet both targets, or when long prompts dominate. It adds a second scheduler and a new failure point, so it is not in version 1.

**3. Half the cost:** I would work in this order and measure after each step.

1. Scale with daily traffic and fill quiet hours with batch jobs.
2. Raise the prefix hit rate by putting stable text first in every prompt. Going from 40% to 60% lowers L from 25.3 to 20.0, so the peak fleet falls from 36 to 29 replicas.
3. Shorten prompts and answers where the product allows it.
4. Send easy requests to a smaller or distilled model.

An exact-response cache also helps when requests repeat exactly and the answer does not depend on the user. I avoid a similarity cache at first, because two similar questions can need different answers.

**4. Speculative decoding:** A small draft model proposes k tokens, and the large model checks them in one step. If each proposal is accepted with probability 0.7 and k is 4, one step gives (1 - 0.7^5) / 0.3 = 2.8 tokens on average. It helps when batches are small, because the weight read dominates and is shared across the tokens. It can hurt at high load, because rejected tokens waste compute that other users need. I would turn it off when the queue grows. With the correct acceptance rule, it does not change the output distribution.

**5. Hundreds of fine-tunes:** I would use low-rank adapters (LoRA) on one base model. The base weights stay loaded, and one batch can mix several adapters. Popular adapters stay in GPU memory, and others load from CPU memory or disk. The router prefers replicas that already hold the adapter. The adapter id is part of the KV block key, because the adapter changes the cached values. A customer with very high traffic can get merged weights and a separate pool.

**6. Traffic triples in one minute:** New GPUs will not arrive in time. The 54-replica fleet can meet the average token gap up to about 300 requests per second, and 600 is double that. Batch work stops first. Quotas then hold each customer to a fair share, and the service rejects the rest early. Accepted users keep their latency. Reserve capacity and new nodes arrive after that, and I raise limits slowly.

**7. A node dies during a stream:** The gateway has every token that it sent. It resubmits the prompt plus those tokens to another replica and continues from the next index. The client sees a pause of about a second or more. If the output follows a schema, the new replica must also replay the text through the grammar state. If recovery fails, the client gets an error event marked as retryable. The gateway retries once only, so a prompt that crashes the engine cannot spread across the fleet.

**8. A large mixture-of-experts model:** The model must spread over several nodes. Each token uses only a few experts, so compute per token is lower than the total size suggests, but all experts still need memory. Experts are spread across GPUs, and each step exchanges data among all of them. The network and uneven expert load become new limits. One failed node now stops a larger group, so spare groups cost more.

**9. Managed service or own fleet:** I would start with a managed service such as Amazon Bedrock when it offers a suitable model, because the team learns the real traffic first. My own fleet makes sense when volume is high and steady, when the model is custom, or when the latency or isolation needs are special. The comparison must include on-call work and idle GPUs, and not only the price per token.

## **What a strong answer shows at each level:**

The report has no level tag. These bars are a practice judgment and do not come from the source.

- **L4:** The candidate draws a correct request path and explains prefill, decode, the KV cache and continuous batching. They estimate KV memory per token and name both latency targets.
- **L5, which includes SDE II:** The candidate sizes the fleet from tokens and explains why latency rises near capacity. They handle overload, prefix routing, failures during a stream and safe releases without a prompt.
- **L6 and above:** The candidate connects goodput, cost and quality to a business choice. They say what to leave out of version 1, state which guesses a load test must replace, and give a clear reason to split prefill from decode or to buy a managed service.

**Common mistakes:** Weak answers put a load balancer in front of "a GPU server" and stop there. They count requests and not tokens, scale on GPU utilization, forget cancellation, or ignore output quality after quantization.
