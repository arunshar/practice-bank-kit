# o056 answer: User-facing AI feature with live or streamed answers

**Short version:** The browser creates a generation with a `POST` and reads its events over SSE. An admission step reserves tokens and a concurrency slot before any model work starts. A worker owns the model call and writes numbered events to a short-lived buffer, so any gateway can serve a reconnect. Cost stays bounded because every request has a token cap, a reservation and a routed model. When capacity runs short, the feature degrades in a fixed order that the user can see.

**Suggested pace for 60 minutes:** Spend 6 minutes on scope, 4 on numbers, 8 on the API and data model, and 10 on one end-to-end request. Spend 20 on deep dives, 7 on failures and monitoring, and 5 on 10x growth.

**Clarify:**

- I would ask what the feature is. I assume a general text assistant with saved conversations.
- I would ask whether traffic flows both ways during an answer. I assume that the user only sends a prompt and sometimes a cancel.
- I would ask whether an answer must survive a closed tab. I assume a 30-second grace period and then a cancel.
- I would ask who pays. I assume that each organization has a plan with token limits and a monthly budget.
- I would ask which matters more under overload, speed or answer quality. I assume that paid users keep quality, and free users keep speed.
- I would ask whether we run the models. I assume an internal serving cluster behind an API.

**Scale:**

All inputs are assumptions. The capacity per machine must come from a load test.

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests per day | 10M users x 5 | 50M |
| Average rate | 50M / 86,400 s | about 580 per s |
| Peak rate | 580 x 3 | about 1,740 per s |
| Time per answer | 1 s wait + 400 / 50 tokens per s | 9 s |
| Open streams at peak | 1,740 x 9 s | about 15,700 |
| Streams that are writing | 1,740 x 8 s | about 13,900 |
| Output tokens at peak | 1,740 x 400 | about 700,000 per s |
| Input tokens at peak | 1,740 x 1,500 | about 2.6M per s |
| Model replicas | 700,000 / 2,500 per replica / 70% load | about 400 |
| Answer slots | 400 replicas x 50 streams each | 20,000 |
| Events, one per 100 ms | 13,900 x 10 | about 139,000 per s |
| Event traffic | 139,000 x 150 bytes | about 21 MB per s |
| Event buffer | 1,740 x (9 s + 60 s) x 20 KB | about 2.4 GB |
| Saved text | 50M x 3 KB | 150 GB per day |

Three facts follow:

1. The network and the event buffer are cheap, and model capacity is the scarce resource. Admission control therefore matters more than web server count.
2. A request holds a slot for about 9 seconds, so a limit on requests per second is not enough. I also need limits on tokens and on concurrent answers.
3. If full, the system frees about 20,000 / 9 = 2,200 slots per second. A queue of 22,000 requests already means a 10-second wait, so the queue must be short.

**Cost arithmetic with placeholder prices:** The large model costs $0.50 per million input tokens and $2 per million output tokens. The small model costs one tenth of that.

| Step | Cost per request | Cost per day |
|---|---|---|
| All requests on the large model | 1,500 x $0.50/M + 400 x $2/M = $0.00155 | $77,500 |
| Add prefix caching: 60% of input at 10% of its price | $0.000345 + $0.0008 = $0.001145 | $57,250 |
| Also send half of the requests to the small model | ($0.001145 + $0.0001145) / 2 = $0.00063 | about $31,500 |

**API:**

| Call | Purpose |
|---|---|
| `POST /v1/generations` | Start an answer. It returns `202` with an ID and a stream address |
| `GET /v1/generations/{id}/events` | Read the events, and resume with `Last-Event-ID` |
| `POST /v1/generations/{id}/cancel` | Stop the answer. Repeating the call is safe |
| `GET /v1/generations/{id}` | Read the status, the saved text and the usage |
| `GET /v1/conversations/{id}/messages?cursor=` | Load history in pages |

```text
POST /v1/generations
Idempotency-Key: 7f3c...            (made by the browser, one per send)
{ "conversation_id": "c1", "input": "Summarize this document",
  "model": "auto", "max_output_tokens": 1000, "stream": true }

202 Accepted
{ "generation_id": "gen_123", "status": "queued",
  "stream_url": "/v1/generations/gen_123/events" }
```

The stream looks like this:

```text
id: 1
event: status
data: {"state":"queued","estimated_wait_ms":3000}

id: 2
event: status
data: {"state":"generating","model":"small-v4"}

id: 3
event: message.delta
data: {"text":"The document says"}

id: 84
event: usage
data: {"input_tokens":1500,"cached_tokens":900,"output_tokens":400}

id: 85
event: done
data: {"finish_reason":"stop"}
```

- **Event rules:** IDs rise by one within a generation. A stream ends with exactly one `done` or one `error`. A comment line every 15 seconds shows that the connection is alive. I add a `status` event to the reported list because the user must see the queue. `tool_call.delta` carries tool arguments in the same way as text.
- **Idempotency:** The same key returns the same `generation_id`. A retry after a lost reply never starts a second paid answer.
- **Ownership:** Every read, resume and cancel checks that the caller owns the generation. The ID alone gives no access.

| Error | Where | Meaning | What the UI does |
|---|---|---|---|
| `400` or `413` | Create call | The input is invalid or too long | Keep the draft and explain the limit |
| `401` | Any call | The session expired | Sign in again and keep the draft |
| `429` with `Retry-After` | Create call | This user or organization reached a limit | Show the time when it resets |
| `503` with `Retry-After` | Create call | The system is full | Say that the service is busy and offer Retry |
| `error` event with `retryable` | In the stream | The model failed after `200` was sent | Keep the partial text and offer Retry |

The separate create call costs one extra round trip. In return, limits come back as normal HTTP errors, and the browser knows the ID before any text arrives. It needs that ID for cancel and resume.

**Data model:**

```text
conversations(id PK, org_id, user_id, title, created_at, updated_at)

messages(id PK, conversation_id, role, content, status, created_at)
   index (conversation_id, created_at)

generations(id PK, org_id, user_id, conversation_id, message_id,
            idempotency_key, status, model, prompt_version, max_output_tokens,
            finish_reason, error_code, trace_id,
            created_at, first_token_at, ended_at)
   unique (user_id, idempotency_key)

usage_records(generation_id PK, org_id, user_id, feature, model,
              input_tokens, cached_tokens, output_tokens, cost_micros, created_at)
```

- **Durable store:** A relational database such as PostgreSQL holds these tables. The final text, the final status and the usage row commit in one transaction. The primary key on `usage_records` stops double billing.
- **Fast store:** Redis holds limit counters, slot leases, queue state and the event buffer. It holds no only copy of a finished answer.
- **State machine:** `queued -> generating -> completed | failed | cancelled`. An update succeeds only when the current state is not final. The first final state wins, which settles a race between cancel and the last token.
- **Writes during streaming:** The database gets one insert at the start and one transaction at the end. A write per token would add about 700,000 writes per second for little benefit.

**Architecture:**

```text
Browser
  |  POST create, POST cancel             ^  SSE events
  v                                       |
CDN / WAF ---------------------------> Stream gateway
  |                                    (holds connections, replays, no logic)
  v                                       ^
API gateway (auth, size check,            |  live publish + replay
  coarse limits)                          |
  v                                    Event buffer (Redis)
Generation service                        ^
  |-- input safety check                  |  one event per 100 ms
  |-- admission: tokens and slot          |
  |-- router: small or large model        |
  |                                       |
  |-- slot free ----------> Generation worker <----- fair queue
  |-- full, short wait ---> fair queue       |  (lease, cancel, output safety)
  '-- full, long wait ----> 503              v
                                        Model gateway
  PostgreSQL <--- final text, usage ---  (retry, failover, token count)
                                             v
                                        LLM serving cluster
```

**One request, step by step:**

1. The browser shows the user's message at once and sends the create call with an idempotency key.
2. The API gateway checks the session and the body size. The generation service loads the history and counts the input tokens.
3. The service inserts the `generations` row first, so a repeated key finds the existing answer and reserves nothing. The admission step then reserves input tokens plus `max_output_tokens`, and it takes a slot or a queue place. The service returns `202`. If admission refuses, the service deletes the row, so a later retry with the same key can succeed.
4. A worker takes a lease on the generation and calls the model gateway.
5. The worker sends the first token at once. After that it groups tokens into one event per 100 ms, adds each event to the buffer, and publishes it.
6. The stream gateway forwards each event to the browser.
7. At the end, the worker commits the text, status and usage. It then emits `usage` and `done`, returns unused tokens, and frees the slot.
8. On cancel, the UI stops at once. The service sets a cancel flag, the worker aborts the model call, and the user pays only for tokens already made.

**Deep dives:**

**1. Protocol:** I choose SSE, because the text flows one way.

| Option | Strength | Weakness here |
|---|---|---|
| SSE | It is plain HTTP, it works with normal load balancers, and it defines `Last-Event-ID` | It flows one way, so cancel is a separate call |
| WebSocket | It sends messages both ways with little overhead | It needs its own heartbeat, resume, sign-in refresh and error format |
| Polling | It is simple and passes every proxy | It adds delay and many empty requests |

I would switch to WebSocket for voice, shared editing, or tools that need frequent approval during an answer. Three details make SSE work in practice. Proxies must not buffer the response, their idle timeout must exceed the 15-second heartbeat, and HTTP/2 avoids the browser's limit of about six HTTP/1.1 connections per site. I read the stream with `fetch`, because `EventSource` cannot set custom headers and hides the HTTP status. My client must then handle reconnects itself.

**2. Resume without lost or repeated text:**

- The worker appends every event to a Redis stream for that generation and also publishes it on a channel for live delivery.
- On connect, the gateway subscribes first and replays from `Last-Event-ID` second. It then drops any live event with an ID that it already sent.
- Publish can lose a message. The gateway sees a gap in the IDs and reads the missing events from the buffer.
- If the buffer has expired, the gateway sends the final status, and the client loads the saved message.
- While a client is connected, the gateway refreshes a short-lived "reader present" key in Redis. The worker checks this key, and it cancels the model call when the key has been missing for 30 seconds.
- The gateway holds no state that matters, so a deploy can close its connections. Clients reconnect to another gateway after a random short delay.

**3. Admission and fairness:** I check cheap limits first and scarce ones last.

| Level | Limits | Purpose |
|---|---|---|
| User | Requests per minute, 3 concurrent answers | Stop abuse and runaway tabs |
| Organization | Input tokens and output tokens per minute, concurrent answers, monthly budget, costly tool calls | Enforce the plan |
| Global | Slots per model, queue wait | Protect the model tier |

- **Reserve and settle:** The service reserves the worst case and returns the difference at the end. Without a reservation, many parallel requests could all pass the check and then exceed the budget together.
- **Atomic check:** One Redis script checks and updates the user and organization counters. Both keys share a hash tag for the organization, so they live on one shard. The global limit uses small batches of slots leased to each service instance, which avoids one hot key.
- **Slot leases:** A slot expires unless its worker renews it. A crashed worker cannot leak capacity forever.
- **Queue only when full:** A request skips the queue when a slot is free. Otherwise it waits in a queue with one lane per organization. The scheduler takes from the lanes in weighted turns and counts tokens, so one large tenant cannot block the rest.
- **Bounded wait:** The service estimates the wait as position divided by 2,200 slots per second. It returns `503` when the estimate exceeds 10 seconds. A fast refusal is better than an answer that arrives after the user has left.
- **Slow readers:** Each connection has a small output buffer. When it fills, the gateway closes the connection, and the client resumes later. A slow phone never holds up the model.

**4. Cost controls:**

- **Caps:** Every request has an output cap. Old turns are summarized or cut so that the context stays within a limit.
- **Prefix cache:** The stable part of the prompt comes first, so the serving tier can reuse its work. This cache does not change the answer.
- **Answer cache:** I cache full answers only for stable, non-personal prompts, such as suggested starter questions. The key holds the tenant, model version, prompt version, settings and exact input. I avoid matching on similar meaning at first, because a wrong match returns a wrong answer.
- **Accounting:** The model gateway's token counts are the source of truth. Each usage row names the user, organization, feature and model.
- **Budgets:** An alert fires at 80% of a budget, and a hard cap stops new requests at 100%. A sudden jump for one tenant also raises an alert.
- **Batching:** The serving cluster already batches live requests as they arrive. I hold requests for larger batches only for offline work such as summaries.

**5. Model router, the learned part:**

- **Framing:** For each request, predict whether the small model's answer would be as good as the large model's answer. Send the request to the small model when that probability is high enough.
- **Labels:** Run both models on a sample of consented or synthetic prompts. Human raters compare the pairs, and a calibrated model judge extends the set.
- **Features:** Use prompt length, language, task type, presence of code, a prompt embedding, conversation length and plan. All of them are known before generation.
- **Baseline and model:** Start with rules, for example short questions without code go to the small model. Then train a logistic regression or gradient-boosted trees on the features. The router must answer in under 20 ms.
- **Offline metrics:** Plot quality loss against cost for each threshold. Check calibration, and check results by language and task type.
- **Online metrics:** Run an A/B test on regenerate rate, thumbs-down rate, retention, time to first token and cost per accepted answer.
- **Serving:** Load the router inside the generation service with a version tag. If it fails, fall back to the rules.
- **Feedback loop:** The logs show only the chosen model's answer. Send about 1% of traffic to a random model, so that new training data is not biased by the old router.

**6. Safety and privacy:**

- Check the input before the model runs. Check the output in windows of text while it streams.
- Checking before display adds a small delay, and checking after display may show harmful text for a moment. I hold back a short window for risky topics and check in parallel for the rest. A failed check ends the stream with an `error` event, and the UI removes the text.
- Treat model output as untrusted. The page sanitizes the rendered Markdown and does not load remote images automatically.
- Logs hold IDs, sizes, timings and codes. Prompt text stays out of them, and access to saved conversations is audited.

**7. Frontend:**

```text
idle -> submitting -> queued -> generating -> completed
             |           |          |  ^
             |           |          v  |
             |           |      reconnecting
             v           v          |
        rate-limited   cancelled    v
                     (also from   failed
                      generating)
```

- **Rendering:** Keep the growing text outside the main page state, and update the screen about every 50 ms. Only the active message renders again. Parse the last Markdown block, and leave finished blocks alone.
- **Events:** Apply an event only when its ID is above the last applied ID. This makes replays harmless.
- **Loading:** Show the user's message at once. Show the queue estimate if there is a wait, and a typing mark before the first token.
- **Cancel:** Stop the text at once and keep what is there. Ignore late events. If the cancel call fails, retry it in the background.
- **Timeouts:** With no heartbeat for 30 seconds, treat the connection as dead and reconnect. Wait 1, 2, 4 and 8 seconds with random variation, and then show Retry.
- **Failures:** Keep the partial answer, say in plain words what happened, and keep the user's draft. Retry creates a new generation with a new key.
- **Accessibility:** Announce "answer started" and "answer finished" to screen readers. Do not announce every token. Do not scroll the page when the user has scrolled up.

**Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| SSE with a separate cancel call | Simple HTTP and easy debugging | A second path to protect and test |
| Create call and then stream | Clear errors, and an ID before the text | One extra round trip |
| Event buffer in Redis | Any gateway can resume any stream | More operations, and a best-effort promise |
| One event per 100 ms | About one fifth of the events | Text moves in slightly larger steps |
| Worst-case token reservation | Budgets hold under parallel load | Some capacity looks used when it is not |
| Short queue and early `503` | No long, silent waits | Some users see a refusal |
| Cancel 30 s after a disconnect | It saves tokens nobody reads | A user who returns later sees a partial answer |
| Router with a small model | About half the cost in the estimate above | Some answers may be weaker |

**Failure modes and monitoring:**

| Failure | What the system does | What the user sees |
|---|---|---|
| Model error before the first token | The model gateway retries once on another replica, within a retry budget | A slightly longer wait |
| Model error after some text | It saves the partial text and sends `error`. It does not restart silently, because a second run writes different text | Partial text with Retry |
| Worker crash | The lease expires. A sweeper restarts the work if no text was sent, and otherwise marks it failed | A pause, then an answer or Retry |
| Stream gateway crash | Clients reconnect elsewhere and replay | A short "reconnecting" note |
| Redis shard loss | New work moves to other shards. Affected live streams fall back to the saved message | Text may stop and then appear whole |
| Limit counters unavailable | Each instance applies a small local limit, so the model tier stays protected | Lower limits for a while |
| Database unavailable | It refuses new requests. Workers keep each finished answer in memory, extend the expiry of its buffered events and retry the commit | A busy notice for new requests |
| Retry storm | `Retry-After`, random delays and a retry budget limit the extra load | A countdown |

**Degradation order:** Each step has a switch, and each one shows a short note when it changes the answer.

1. Pause offline work.
2. Send more free traffic to the small model.
3. Lower the output cap and turn off costly tools.
4. Queue low-priority requests, and serve cached answers where they are valid.
5. Refuse new low-priority requests with `Retry-After`.

**Metrics:**

- **User experience:** Time to first token, tokens per second, total time, stream disconnect rate, resume success rate, cancel rate and regenerate rate.
- **Capacity:** Slots in use, queue wait, refusals by reason, and lease expiries.
- **Cost:** Tokens and dollars by organization, feature and model, plus cache hit rates.
- **Errors:** Rates by model, version, region and error code.
- **Alerts:** Page when time to first token stays above target, when the share of streams that end without `done` jumps, or when the error budget burns too fast. A 99.9% target allows about 43 minutes of failure in a 30-day month.

**How to trace one bad answer:** The user reports a frozen answer and the UI shows a request ID. The engineer opens the trace, which has spans for admission, queue wait, routing, first token, each safety check, the final commit and delivery. If the worker wrote event 60 and the browser last confirmed event 20, the fault is in delivery. If the worker stopped at event 20, the fault is in the model tier or the worker. The engineer then compares the error rate by model version and gateway version, and rolls back the one that changed.

**Follow-ups:**

**1. What changes at 10x?** The peak becomes about 17,400 requests per second and 157,000 open streams. Output reaches about 7 million tokens per second, which needs about 4,000 replicas at the same efficiency.

- **Model tier first:** GPUs cannot be added in seconds, so I would forecast demand, reserve capacity and raise the share of small-model traffic. Prefix caching and better serving efficiency matter most here.
- **Redis:** Appends plus publishes grow from about 280,000 to 2.8 million operations per second. At a planning value of 50,000 per shard, that is 56 shards before headroom. I would split the event buffer from the limit counters, so that one cannot slow the other.
- **Database:** Writes grow from about 3,500 to 35,000 transactions per second. I would shard by organization, split very large ones by user, and move old conversations to cheaper storage.
- **Regions:** Each region gets its own gateways, buffer, queue and model pool. A conversation has a home region. Organization budgets are divided among regions and rebalanced every few seconds, so a limit can be exceeded slightly.
- **Isolation:** The largest tenants get their own lanes or pools.
- **10x calls without 10x users:** Agents and tool loops cause this. I would add a limit on steps and tokens per task, not only per call.

**2. How does it degrade?** It follows the five steps above. If the main model pool is down, the model gateway opens a circuit breaker and moves traffic to a second pool or model. The backup may lack room for everyone, so admission limits drop at the same moment.

**3. Is this the same as a chat app?** The path is nearly the same. A one-shot feature such as "summarize this page" has no history, a higher cache hit rate and a tighter output cap. The core of the design does not change.

**4. Why not stream straight from the model to the browser?** It would be simpler and slightly faster. It would also tie the answer to one connection, so resume, output checks and exact billing would be much harder.

**5. How would you test it?** I would unit-test the state machine and the event reducer with repeated, missing and late events. A fake model that stalls, fails midway or sends odd chunks drives the end-to-end tests. A load test holds 15,700 streams open, and a fault test kills workers and gateways during it.

**6. How would you release it?** I would start with staff, then 1%, 10% and all users. Time to first token, disconnect rate and cost per request must stay inside set limits at each step.

**What a strong answer shows at each level:**

The report gives no level, so these are coaching targets.

- **Mid level:** The candidate draws a correct request path, picks SSE with reasons, and defines create, stream and cancel. The UI has loading, error and cancelled states, and there is a basic rate limit.
- **Senior:** The candidate sizes concurrency and tokens, reserves budget before work starts, and makes resume and cancel correct under races. Every failure has a stated effect on the screen, and the candidate can trace a fault.
- **Staff:** The candidate finds that model capacity and cost drive the whole design. The answer covers tenant fairness, the order of degradation, limits across regions, capacity planning and a safe rollout. The candidate also says what to leave out of version one.
