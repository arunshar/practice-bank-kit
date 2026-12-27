# n032: Design an LLM inference API with batched GPU serving, answer

**Short answer for the full service:** A stateless gateway handles identity, limits, safety checks and streaming. A router sends each request to a replica that has low queued work and, if possible, already holds the prompt prefix. Each replica runs continuous batching, a paged KV cache and chunked prefill. Under my assumptions the fleet needs 36 replicas of 4 GPUs at peak, and 54 replicas to survive the loss of a zone.

**Short answer for the fixed-batch service:** A few batchers share two priority queues. A batch leaves when it has 100 requests or when its oldest request has waited 50 ms. It then goes to a free GPU. The floor is 10 GPUs at 10,000 requests per second. I would run 14, and 21 across three zones.

**Plan for the 55 minutes:** Spend 3 minutes finding out which version you have and what may change. Spend 7 minutes on the arithmetic and 5 on the request path. Then spend 25 minutes on batching and one more deep area, and keep 15 for follow-ups. Do not walk through every section of this file in the room. Name your depth area early, for example: "I will start with batching and KV memory, because they decide GPU count. Tell me if you prefer rate limiting."

**Two terms to define early:** Prefill reads the whole prompt in parallel and produces the first token. Decode then produces one token per step for each sequence. Prefill is usually limited by compute, and decode is usually limited by memory bandwidth. Most of the design follows from this difference.

## **Clarify:**

The first question decides the whole round: "Can I change how the GPU runs a batch, or is the batch function fixed?" If it is fixed, go to deep dive 1. For the full service, I ask the questions below and assume an answer when the interviewer leaves one open.

| Question | Assumed answer | Why it matters |
|---|---|---|
| Who calls the service? | Many customers call a streaming API | It needs quotas and isolation |
| Which model, and do we choose it? | A dense model with 70 billion parameters | It sets GPU count per replica |
| How many requests, and how long are they? | 50 per second on average and 200 at peak, with 1,500 input and 300 output tokens | Tokens drive cost, not request count |
| What latency is needed? | First visible token within 1.5 s and later tokens within 50 ms, both at p95 | It limits the batch size |
| How long can a prompt be? | 32,000 tokens | It drives KV memory |
| Is there offline work? | Yes, at low priority | It fills idle GPUs |
| How many models and versions? | A few busy models and a long tail of idle ones | It decides warm pools and cold starts |
| Which parts are fixed? | Only what the interviewer names | In a review, it saves time on closed topics |
| What must never happen? | One customer sees another customer's text | It shapes caching and logging |

**Framing:** The product goal is a useful answer, delivered fast, at a cost that the business can pay. The serving goal is to maximize goodput, which is the number of requests per second that meet both latency targets. Raw tokens per second is a poor goal, because a huge batch raises it while every user waits.

## **Scale:**

**Formula to write first:** Candidates often stumble on the GPU count, so I write both forms before I use any number.

```text
fixed batch   GPUs     >= requests per second x seconds per batch / requests per batch
              servers  >= ceil(1000 / (B x C)) at 10,000 per second and 0.1 s per batch
                          B = requests achieved per batch, C = independent batch slots per server
LLM           active sequences = requests per second x output tokens x seconds per token
              replicas         = active sequences / sequences that one replica holds at that speed
```

**Traffic for the full service:**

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

**Cost:** At an illustrative price of $3 per GPU-hour, 216 GPUs cost $15,552 per day. That is about $0.0036 per request, or $2.00 per million tokens of input and output together, with no autoscaling. An output token uses 0.155 ms of replica work and an uncached input token uses 0.088 ms, so output costs about 1.8 times as much. A cached input token costs almost nothing.

**Memory or compute:** Prefill runs out of compute first. Decode at a small batch runs out of memory bandwidth first, because each step reads all 70 GB of weights to give each sequence only one token. One sequence alone gets at most 1 / 0.0087 = 115 tokens per second from 4 GPUs. A batch shares that read, and this is why batching matters so much. Memory capacity becomes the limit when prompts are long.

**What the numbers say:** Prefill is 63% of the load, so prefix caching is the largest single saving. Without it, L rises from 25.3 to 35.9 and the fleet at peak grows from 36 to 51 replicas.

**Fixed-batch arithmetic:**

```text
one GPU               100 requests / 0.1 s             = 1,000 per second
floor at 10,000/s     10,000 / 1,000                   = 10 GPUs at 100% use
planned at 75% use    10 / 0.75                        = 14 GPUs
survive one of three zones   14 / (2/3)                = 21 GPUs, 7 per zone
100 per second        10 batches of 10 per second      = 1 GPU of work, so 2 or 3 GPUs
servers               B = 70, C = 8:  ceil(1000 / 560) = 2 before headroom
                      B = 100, C = 1: ceil(1000 / 100) = 10 before headroom
```

A server with eight GPUs has C = 8 only for a model that needs one GPU. For a model that needs all eight, C = 1.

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
- **Non-streaming:** With `stream = false` the gateway collects the tokens and returns one body. The engine does the same work in both cases.
- **Idempotency:** The key stops a retry from starting or billing the same generation twice. A retry with the same key joins the running request or gets the stored result for a short time. The same key with a different body returns a 409.

**Fixed-batch API:** The public call is a synchronous `POST /v1/complete` with `request_id` and `input`. It returns one string, a 503 with a retry time, or a 504 when the deadline passes. The request also carries its deadline inside the service, so the batcher can drop work that nobody still waits for.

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
| Batch (fixed-batch version) | `batch_id` | ordered list of request ids, worker, attempt, start time | dispatcher memory |
| Request (fixed-batch version) | `tenant_id, request_id` | tier, arrival, deadline, batch id, position, state | dispatcher memory, with results in a short-lived shared store |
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

**Fixed-batch version:**

```text
 client --HTTP, waits--> gateway --> [paid queue] --+
                                 --> [free queue] --+--> batcher --> free GPU worker
                                                         100 or 50 ms     |  batchstring, 100 ms
 client <-- answer <-- collator (batch id, position) <--------------------+
```

**Path of one request in the full service:**

1. The gateway checks identity, applies the chat template of the chosen version and counts the tokens.
2. It reserves input tokens plus `max_output_tokens` from the customer's quota. It returns the unused part at the end.
3. The input safety check runs at the same time as prefill, so it adds no delay when the prompt is allowed.
4. The router chooses a version and then a replica.
5. The replica scheduler finds cached prefix blocks and prefills the rest in chunks.
6. The sequence joins the running batch. Tokens flow back through the output check to the client.
7. When the sequence ends, its private blocks are freed and its shared blocks stay cached. The gateway writes one usage record.

**Smallest first version:** One gateway group, several replicas of an existing engine such as vLLM, TensorRT-LLM or SGLang, and least-loaded routing are enough to launch. I would add prefix-aware routing after measuring the hit rate. I would not write my own engine. The interviewer will follow up on any engine that I name, so I name only one whose design I have read.

## **Deep dives:**

**1. Fixed-batch dispatch and collation:** The function cannot change, so the only controls are when a batch closes, what goes into it and which GPU gets it.

- **Closing rule:** A batch closes at 100 requests, or when its oldest request has waited 50 ms. At 10,000 requests per second it fills in 10 ms, so the size rule decides. At 100 per second only about 6 requests arrive in time, so the timeout decides.
- **While all GPUs are busy:** The batch stays open and keeps filling up to 100. Closing it early would gain nothing.
- **When a GPU is idle at low traffic:** Run time does not depend on size, so waiting only saves GPU time. If the GPUs would sit idle anyway, I can shorten the timeout to zero. I keep a wait when other models need the GPUs.
- **Number of batchers:** Many separate batchers split the traffic into small batches. With 20 gateways that each batch alone, one gateway sees 500 requests per second and collects only about 25 in 50 ms. I use one logical batcher per model with a standby, or a few shards that each see enough traffic.
- **Choosing a worker:** Each GPU runs one batch at a time, so workers pull a batch when they are free. This pull model balances load by itself.
- **Priority:** The batcher fills from the paid queue first and keeps a small share, such as 10 of 100 places, for free requests. Unused places go to the other queue. A request that has passed its deadline is dropped before dispatch.
- **Collation:** Output order equals input order, so position i in the batch belongs to request i. The collator checks that the output length matches the input length and then wakes each waiting caller.

If the interviewer rules out autoscaling and rate limits, overload control still fits in this layer. Priority, the free share and the deadline drop decide who is served, and the caller gets a quick 503.

The table comes from `dispatch_sim.py` in this folder. It uses random arrivals over 60 simulated seconds, and it leaves out the network, failures and changes in run time.

| Requests per second | GPUs | Timeout | Batchers | Average batch | P95 of wait plus run |
|---|---|---|---|---|---|
| 100 | 2 | 0 ms | 1 | 5 | 152 ms |
| 100 | 2 | 50 ms | 1 | 6 | 150 ms |
| 100 | 2 | 150 ms | 1 | 16 | 250 ms |
| 10,000 | 10 | 50 ms | 1 | 100 | 179 ms, with no spare capacity |
| 10,000 | 14 | 50 ms | 1 | 100 | 110 ms |
| 10,000 | 14 | 50 ms | 20 | 71 | 364 ms |

Splitting the batcher 20 ways more than triples P95 on the same GPUs. This is the strongest argument for a shared queue.

```text
P95 budget with one retry
gateway and network                   50 ms
wait for the batch to close           50 ms
wait for a free GPU                   50 ms
first try fails, detected at         150 ms after it starts
second try                           100 ms
collate and return                    10 ms
total                                410 ms of 500 ms
```

**2. Continuous batching:** With static batching, a batch waits for its longest answer, and finished sequences waste their places. Continuous batching makes a new decision after every step. A finished sequence leaves at once and a waiting one takes its place. The scheduler has a token budget for each step. It gives decode tokens their share first and fills the rest with prefill chunks.

**3. Chunked prefill:** A 4,000-token prompt processed in one step takes 4,000 x 0.088 = 354 ms. Every active user would see their stream pause for that time. Chunks of 256 tokens keep each step near 41 ms. A smaller chunk protects the gap between tokens and delays the first token. This setting is the main latency control, so I would tune it with a replay of real traffic.

**Kernels:** Tensor parallelism splits the model over the 4 GPUs. Flash-attention kernels compute the same attention result with fewer memory transfers, and they mostly help long prefills. Both work together with paged attention and continuous batching.

**Several schedulers or several replicas:** Chunked prefill already separates the two phases inside one scheduler. Follow-up 2 covers separate pools.

**4. KV memory and paged attention:** The KV cache stores the keys and values of past tokens, so each new token needs only its own computation. A simple server reserves the maximum length for each request and wastes most of it. Paged allocation splits the cache into fixed blocks and assigns one only when the sequence grows. Requests of very different lengths then fit together with little fragmentation. This method is called paged attention. Requests with the same prefix share blocks, and a reference count protects them.

- **Admission:** Reserving the full output for every request is safe but admits few of them. I admit based on predicted length and keep 5% of blocks free.
- **When blocks run out:** The scheduler evicts unused prefix blocks first, starting with the least recently used. It then preempts the newest low-priority sequence.
- **Preempted work:** The scheduler can recompute the sequence or copy its KV to CPU memory. Recomputing 1,650 tokens costs about 146 ms of a replica's compute. I start with recompute because it is simpler.

**5. Load balancing and prefix-aware routing:** Random and round-robin dispatch assume equal requests and equal replicas. Here one request can hold 20 times the tokens of another, so the number of open requests is a weak signal. I balance on queued tokens. Round-robin also sends the second turn of a chat to a replica that has never seen the first. Pure prefix routing has the opposite problem, because one popular system prompt can overload one replica. I score each candidate and choose the lowest expected wait:

```text
wait = (queued prefill tokens + uncached tokens of this request) / prefill rate
       + penalty when free KV blocks are low
```

The estimate treats a cache hit as saved work, so a long queue cancels its advantage. The router state is slightly old, so I pick two good candidates and take the better one. A hot prefix then spreads to several replicas by itself.

**6. Rate limits, bursts and overload:** Limits count tokens, because one 32,000-token request can cost more than twenty normal ones. The account holds the main limit, so a customer cannot gain capacity by making more keys. Each key can have a lower limit inside the account, which contains a leaked key or a faulty script. Paid accounts have a guaranteed rate, and free accounts share what is left.

A static token bucket is not enough. It does not know whether the GPUs are busy, so it rejects work when they are idle and admits too much after a failure. I keep the bucket as a contract limit and add a controller that watches the queue:

```text
every second, for each model:
  wait = queued tokens / tokens per second that the healthy replicas drain
  if wait > 500 ms:  multiply the free limit by 0.7. When it reaches its floor, cut paid burst next
  if wait < 250 ms:  raise the limits by 5%, paid first
guaranteed paid rate is the last limit to fall
```

The fast cut and slow rise stop the system from swinging. The two thresholds are first guesses for a load test. Queue depth in requests is a weaker signal than wait in seconds, because the same depth is harmless on a large fleet and serious on a small one.

**Where the queue lives:** Interactive requests wait in a short queue in the router's memory, because a client that waits for tokens cannot use a message from ten minutes ago. Batch jobs wait in a durable queue such as SQS or Kafka, and its depth drives scaling for that work. If an interviewer wants a durable queue for all requests, every message needs a deadline.

The scheduler uses weighted fair queueing by tokens. When predicted wait passes the budget, the service takes these actions in order:

1. It pauses batch work.
2. It lowers the maximum output length for free or low tiers, if the product allows it, and reports this in the finish reason.
3. It sends suitable requests to a smaller model, only for customers who accepted that.
4. It rejects new requests with a 503 and a retry time.

Early rejection is better than a long queue, because a request that times out has already used GPU time.

**7. Several models, versions and cold starts:** Each version has its own replica group, and an alias maps traffic to versions by weight. A replica is in one of four states.

| State | Where the weights are | Time until it serves |
|---|---|---|
| Hot | GPU memory | none |
| Warm | CPU memory of the host | about 1 s to copy 17.5 GB to each of 4 GPUs at 25 GB/s, plus setup |
| Local | local disk | 14 s at 5 GB/s, plus engine warm-up |
| Cold | object storage, no machine | minutes |

Busy models keep a minimum number of hot replicas. Rare models stay warm and share GPUs. The first request to a warm model waits in the queue. A request to a cold model gets a 503 with a realistic retry time, or the customer pays for a reserved replica. Many small fine-tunes of one base are cheaper as adapters, because the base weights stay loaded.

**8. ML parts of the serving layer:** The large model is given, but two small learned models can improve the system.

- **Router between a small and a large model:** It predicts whether the small model's answer would be good enough.
  - **Labels:** I run both models on a sample of consented or synthetic prompts. The label says whether the small answer is at least as good, judged by people or by task checks. A model judge can add labels after we measure its agreement with people.
  - **Features:** They include prompt length, language, task type, a prompt embedding, the requested output format and past escalations. Every feature must exist before generation starts.
  - **Baseline:** The first baseline sends everything to the large model. The second is a rule on length and task type. The learned model is a small classifier with calibrated scores, and it must beat both.
  - **Threshold:** I choose the threshold that saves the most cost while the quality loss stays inside an agreed limit. I also check that limit for each language and task.
- **Output length predictor:** Its label is the actual output length, which is free but cut off at the limit. The baseline is a running average per customer and task. It affects admission and ordering only, so an error costs time and never changes an answer.

**9. Metrics:**

| Type | Metrics |
|---|---|
| Offline quality | task success, human preference, format validity, refusal rate, safety test results, all split by language and task |
| Offline system | goodput at each request rate, p50, p95 and p99 of both latency targets, on replayed traffic |
| Online product | task completion, regeneration rate, stop rate, user ratings, escalations to a person |
| Online system | latency targets, error rate, prefix hit rate, cost per successful request |
| Guardrails | unsafe output rate, wrong refusals, quality for each segment |

An A/B test assigns by user, because one person's chat turns are not independent. Latency also changes behavior, so I record it for both arms. Otherwise a quality gain and a speed gain look the same.

**10. Feedback loops:** A router that sends easy prompts to the small model changes the data that we later see. I send a small random share of consented traffic to the large model, so the labels stay unbiased. User ratings come from a small and unusual group, so I use them to find problems and not as the only label. Text that the model wrote never enters a training set without review.

**11. Safety:** I put checks both before and after the model. The input check stops harmful requests before they use much GPU time. The output check catches harm that only appears in the answer.

- **Input and output checks:** Small classifiers check the prompt during prefill and check the output in short windows. Holding back 8 tokens costs about 230 ms once. A longer hold-back catches more but delays the first visible text. Higher-risk products should use a longer one.
- **Prompt injection:** Text from documents or tools is untrusted data. The serving layer never runs tools by itself, and the calling application must check permissions.
- **Tenant isolation:** A shared prefix cache can leak through timing, because a fast first token shows that someone sent the same text. The tenant salt in the block key prevents sharing across customers. Only public system prompts that we own are shared.
- **When a safety check is down:** High-risk products fail closed. Others switch to a simpler filter and raise an alarm.

**12. Release process:** A version is a bundle of weights, tokenizer, chat template, precision and engine settings. A change in any of them can change the output, so all of them go through the same gates.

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
| Continuous batching | Fixed micro-batches | Finished sequences leave at once, but the engine is more complex |
| Few shared batchers (fixed version) | One batcher per gateway | Full batches, at the price of a standby for each batcher |
| Batch closes at 50 ms (fixed version) | Longer wait | Saves latency, and uses more GPU time at low traffic |
| Prefix and load routing | Round-robin | Saves prefill work, but needs fresh replica state |
| Recompute after preemption | Copy KV to CPU | Simpler, and preemption should be rare |
| Early rejection | Unlimited queue | Protects accepted users during overload |
| Existing engine | Custom engine | The team works on routing, quality and cost, where it adds value |

The main tension is among latency, cost and quality. A larger batch lowers cost and slows every stream. A smaller model lowers both cost and latency, but it can lower quality. I would show the product owner this curve and agree on one point.

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| GPU or worker dies | missed heartbeat, engine error | All 4 GPUs leave service, and active streams restart elsewhere |
| One input crashes every batch | the same request ids in two failed batches | Stop retrying the full batch, split it and isolate the bad input |
| Batcher dies (fixed version) | missed lease renewal | Standby takes over, and clients retry with the same request id |
| Half of the cluster is lost | capacity below the planned level | Cut free traffic first, as in follow-up 7 |
| Slow GPU | step time above its peers | Drain the replica and check the hardware |
| Zone loss | many heartbeats stop | Router uses the other zones, and batch work pauses |
| KV memory runs out | preemption rate rises | Admit less, and evict cached prefixes |
| Hot prefix | one replica has a long queue | Load term spreads the requests |
| Router state is stale | age of heartbeat | Fall back to least-loaded routing with local counts |
| Bad release | guardrail or quality drop | Route back to the old version |
| Client retry storm | repeated keys and 503s | Add jitter, a retry budget and early rejection |
| Broken numbers or repeated text | invalid values, repetition detector | Stop the stream and quarantine the replica |

**Autoscaling signal:** GPU utilization is a poor signal, because it reads high even when a replica has room. I scale on queued prefill tokens, predicted wait and KV use. A new replica must load 70 GB, which takes 14 s at 5 GB/s, plus engine warm-up. Getting a new node can take minutes. The fleet therefore needs scheduled scaling and a warm reserve.

**Dashboards:** For the fixed-batch service I track batch fill, the reason each batch closed, queue age by tier and GPU idle time. For the full service I track first-token time, token gap, queue time, batch size, prefix hit rate, free KV blocks, preemptions, rejections and cost per request. Each one is split by version, zone and input length, because an average hides long prompts. One trace links the gateway, router and engine for each request.

**Alarms:** I page a person when the error budget burns fast, when capacity falls below the zone-loss level or when unsafe output rises. A single failed replica opens a ticket.

## **Follow-ups:**

The first 14 match the numbered list in `question.md`. The others are likely extra questions, written for practice.

**1. Continuous batching or fixed micro-batches?** I use continuous batching for text generation, because output lengths differ a lot. If the longest answer in a static batch has 1,000 tokens and the average has 300, about 70% of the batch places are wasted. Fixed micro-batches are right when every item takes the same time, as in embeddings or the `batchstring` function.

**2. Prefill and decode on different replicas?** I start with one pool and chunked prefill. Separate pools let each side scale alone and stop long prompts from slowing other streams. The cost is moving the KV cache. A 4,000-token prompt has 1.3 GB, which takes about 26 ms at 50 GB/s. I would split when chunked prefill cannot meet both latency targets, or when long prompts dominate. The split adds a second scheduler and a new failure point.

**3. What holds back traffic while GPUs start?** The router holds a short queue with a deadline. The controller in deep dive 6 tightens limits as the predicted wait grows, and free traffic feels it first. Batch work pauses, and the service rejects the rest early with a retry time. Spare capacity covers the first minutes. In my plan, the 54 replicas can serve about 300 requests per second before the average token gap passes 30 ms, which is 1.5 times the peak.

**4. How can GPU machines become ready sooner?** I measure each stage first and attack the longest one.

| Stage | Fix |
|---|---|
| Getting a machine | Keep a small warm pool, reserve capacity, and scale ahead of the daily pattern |
| Starting the image | Bake drivers and the engine into the machine image, and load image layers on demand |
| Loading weights | Keep them on local disk, or copy them from a nearby replica. At 12.5 GB/s, 70 GB takes about 6 s |
| Engine warm-up | Save compiled kernels, and restore a snapshot of a started process where the engine supports it |
| Joining the pool | Pass a health check with a real prompt, and then raise traffic in steps |

Loading each GPU's own shard in parallel also helps. A borrowed GPU from a batch job is faster than any new machine.

**5. Limits and bursts:** Deep dive 6 gives the design. In a burst, a paid account may go above its guaranteed rate while the queue is short. When the wait grows, the controller removes that extra room and cuts free traffic first. Clients get a 429 when they pass their own limit and a 503 when the service is full.

**6. A GPU fails in the middle of a batch:** In the fixed-batch service, the batch table shows which requests were on that worker. The dispatcher sends the same batch to another worker at the front of the queue. An attempt number lets the collator ignore a late answer from the first worker. The user-facing request id makes a client retry safe.

One bad input could crash every worker that receives it, so I retry a full batch only once. After that I split it in halves on a quarantined worker. Finding one bad input among 100 takes about 7 rounds, so those requests miss the 500 ms budget and get an error.

In the streaming service, the gateway has every token that it sent. It sends the prompt plus those tokens to another replica and continues from the next index. The client sees a pause. If the output follows a schema, the new replica must also replay the text through the grammar state. The gateway tries this once, and then it returns an error marked as retryable.

**7. Half of the cluster dies:** I protect paid latency by admitting less work. With 27 of 54 replicas, full peak traffic would give a step time of about 136 ms. The remaining replicas can hold the 30 ms average for about 150 requests per second, so I shed a quarter of the peak. If free users are 40% of traffic, cutting about 62% of free requests is enough and paid users lose nothing. Batch work stops at once. The steps are backpressure at the router, tighter limits per tier and then free traffic out. At average traffic of 50 requests per second, I need to shed nothing. In the fixed-batch service, 21 GPUs fall to 10. At 75% use they serve 7,500 requests per second, so a quarter of the peak must go there too.

**8. Theoretical maximum and the online gap:** One fixed-batch GPU has a ceiling of 1,000 requests per second. An offline job reaches it, because it always has 100 inputs ready. An online service must send some batches before they are full, and it needs idle capacity so that queues stay short. At 14 GPUs and 10,000 requests per second, each GPU delivers 714 per second, or 71% of the ceiling. That gap is the price of the latency target. I would report throughput at the P95 limit and never the peak alone.

**9. Is a cache worth having?** I estimate it before I add it. Suppose 2% of requests repeat exactly at 10,000 per second. A cache saves 2% of 14 GPUs, which is 0.28 of a GPU, so it does not remove even one. Keeping 10 minutes of answers at 2 KB each needs 6 million entries and 12 GB. It also adds stale answers and a privacy risk. I would leave it out until the hit rate is above about 7%, where it saves one GPU. The KV prefix cache is a different case. Its 40% hit rate saves 15 replicas at peak.

**10. Load balancing across GPUs:** In the fixed-batch service, free workers pull work from a shared queue, so no GPU has a private queue that can grow. In the LLM service, I send work to the replica with the lowest expected wait, and I weight it by that replica's measured speed. Random choice can work when requests are equal and load is low. Taking the better of two random replicas is a cheap improvement when the router's data is old.

**11. How many servers?** The lower bound is ceil(1000 / (B x C)) at 10,000 per second and 0.1 s per batch. I cannot give a number until I know B, C, the GPUs that each model needs and the traffic split across models. Then I add headroom for queueing, for uneven batch fill and for a failed zone. With several models I compute the GPU need of each one, add them, and share the spare capacity.

**12. One-GPU and eight-GPU batches on eight GPUs:** The rules are short.

1. A small batch reserves one GPU. A large batch reserves all eight in one atomic step and never holds a partial set while it could still be refused.
2. The scheduler chooses the large queue when its oldest batch has waited past a limit. It also starts a large batch at once when all eight GPUs are free and no small batch waits.
3. Once the large batch is chosen, no new small batch starts. Running batches finish, and then the large batch runs.
4. After one large batch, the turn goes to the small queue if anything waits there. Neither queue can starve.

This trace uses a waiting limit of 40 ms and batches of 100 ms:

| Time (ms) | Event | GPUs |
|---|---|---|
| 0 | L1 and S1 to S5 arrive. L1 has not reached its limit, so the small batches start | 5 busy, 3 free |
| 30 | S6 arrives and starts | 6 busy, 2 free |
| 40 | L1 has waited 40 ms, so it is chosen and the drain starts | GPUs 7 and 8 stay empty |
| 50 | S7 and S8 arrive and must wait | no change |
| 100 | S1 to S5 finish | 1 busy, 7 held for L1 |
| 130 | S6 finishes, and L1 reserves all eight | 8 busy with L1 |
| 150 | L2 arrives | no change |
| 230 | L1 finishes, and the turn goes to the small queue, so S7 and S8 start | 2 busy |
| 230 | L2 has waited 80 ms, so it is chosen next and the second drain starts | 6 held for L2 |
| 330 | S7 and S8 finish, and L2 starts | 8 busy with L2 |

The first drain wastes 2 x 90 + 5 x 30 = 330 GPU-ms. The worst case is 7 x 100 = 700 GPU-ms per large batch, so this policy does not give the best throughput. It buys a bounded wait. If small batches start together on a 100 ms tick, the drain costs less, but small requests wait for the tick. Filling the gap with extra small batches does not help here, because each one lasts as long as the drain or longer.

My simulation shows why the drain is needed. With 40 small and 2 large batches per second, a policy that waits for eight free GPUs by chance left 419 large batches waiting after 300 seconds. The drain policy with a 200 ms limit left 1. Its P95 wait was 637 ms for large batches and 222 ms for small ones, before the 100 ms run. Large requests therefore miss a 500 ms budget at that load. I would lower the limit, add GPUs or give the large model a looser target.

**13. Safety checks before or after the model?** I use both. Deep dive 11 covers the positions, the 8-token hold-back and what happens when a check fails. In the fixed-batch service, the output check runs after collation and must fit in the 90 ms that the budget leaves.

**14. What do long prompts do?** A 32,000-token prompt uses 10.5 GB of KV, so only 20 fit in a replica. It needs 125 chunks of 256 tokens, which take about 5 seconds, so its own first token is late. It also slows every neighbor, because reading its KV adds about 1.3 ms to each step. Typical latency barely moves when long prompts are rare, but the tail grows quickly. I would give them their own pool, larger chunks and a separate target. I would also limit how many each replica accepts.

**15. Critique this design document:** I start with batching and spend at most a minute on each other flaw. These are common planted weaknesses.

| Weak design | Problem | Fix |
|---|---|---|
| A batch waits until it has 100 requests | Requests can wait without limit at low traffic | Add a timeout |
| Each gateway batches alone | Batches stay small | Use a shared queue |
| A static batch runs until its longest answer ends | GPU places sit empty | Use continuous batching if it is allowed |
| Round-robin over GPUs | One slow worker builds a queue | Let workers pull, or route by queued tokens |
| Unlimited queue | Work runs for clients who have left | Add deadlines and early rejection |
| Static token bucket | It ignores the real load | Tie limits to the measured wait |
| Autoscaling on GPU utilization | It reads high too early and says little about waiting | Scale on queued tokens and wait |
| Retries with no key | Work and billing happen twice | Use the request id |
| Full batch retried forever | One bad input takes down workers | Retry once and then split |
| Shared cache with no tenant in the key | One customer can learn about another | Add the tenant to the key |

**16. How would you serve hundreds of customer fine-tunes?** I would use low-rank adapters (LoRA) on one base model. One batch can mix several adapters. Popular adapters stay in GPU memory, and others load from CPU memory or disk. The adapter id is part of the KV block key, because the adapter changes the cached values.

**17. How would you halve the cost?** I would work in this order and measure after each step.

1. Scale with daily traffic and fill quiet hours with batch jobs.
2. Raise the prefix hit rate by putting stable text first in every prompt. Going from 40% to 60% lowers L, the replicas of work from the scale section, from 25.3 to 20.0, so the peak fleet falls from 36 to 29 replicas.
3. Shorten prompts and answers where the product allows it.
4. Send easy requests to a smaller or distilled model.

An exact-response cache also helps when requests repeat exactly and the answer does not depend on the user. I avoid a similarity cache at first, because two similar questions can need different answers.

**18. When does speculative decoding help?** A small draft model proposes k tokens, and the large model checks them in one step. If each proposal is accepted with probability 0.7 and k is 4, one step gives (1 - 0.7^5) / 0.3 = 2.8 tokens on average. It helps when batches are small, because the weight read dominates and is shared across the tokens. It can hurt at high load, because rejected tokens waste compute that other users need. I would turn it off when the queue grows. With the correct acceptance rule, it does not change the output distribution.

**19. What changes for a mixture-of-experts model that spans several nodes?** Each token uses only a few experts, so compute per token is lower than the total size suggests, but all experts still need memory. Experts are spread across GPUs, and each step exchanges data among all of them. The network and uneven expert load become new limits. One failed node now stops a larger group, so spare groups cost more.

## **What a strong answer shows at each level:**

The report has no level tag for this question. These bars are a practice judgment and do not come from the source.

- **Mid level:** The candidate draws a correct request path and explains prefill, decode, the KV cache and continuous batching. They estimate KV memory per token and name both latency targets. In the fixed-batch version, they use a size limit and a timeout, and they reach the floor of 10 GPUs.
- **Senior:** The candidate sizes the fleet from tokens and explains why latency rises near capacity. They handle overload, prefix routing, failures during a stream and safe releases without a prompt. They explain why 10 GPUs is only a floor, why many small batchers hurt, and why limits must follow the queue.
- **Staff:** The candidate connects goodput, cost and quality to a business choice. They say what to leave out of version 1, state which guesses a load test must replace, and give a clear reason to split prefill from decode or to leave out a cache. They schedule the eight-GPU case without starvation and admit what the drain costs.

**Common mistakes:** Weak answers walk through a generic template and reach batching too late. They put a load balancer in front of "a GPU server" and stop there. They count requests and not tokens, scale on GPU utilization, forget cancellation, or ignore output quality after quantization.
