# n029 answer: Review a flawed design document

This answer uses the practice document in `question.md`. The method works for any document. The numbers belong to the practice document.

**Opening line to say aloud:** "I would not approve this yet. The two-server plan cannot carry the stated peak without the cache, and three choices in the request path break the 500 ms target. The decision to defer continuous batching is sound, so I will leave it alone."

## Plan for the 55 minutes

| Minutes | What to do |
|---|---|
| 0 to 10 | Read once for the goal and the fixed items. Read again and check every number. |
| 10 to 13 | Ask the scope questions and state the verdict. |
| 13 to 30 | Discuss the three or four largest risks, each with a fix and its cost. |
| 30 to 45 | Take the follow-up, which is often the eight-GPU scheduler. |
| 45 to 55 | Name the missing sections, the rollout conditions and your remaining doubts. |

**Reading checklist:** Goals, non-goals, alternatives, scale and cost, failure modes, rollout and rollback, observability, security and privacy, and migration.

**How to prepare:** Write a structured critique of three real design documents, each after a timed 10-minute read. Then do a mock with someone who has reviewed many documents. Candidates report that they had little time to prepare for this round.

**Ranking rule:** Ask three things about each flaw. Does it break a stated goal? How likely is it in the first month? Is it hard to undo? A flaw with three bad answers goes first. A naming complaint stays out of the discussion.

**Clarify:**

1. Which items may I change? I assume that the batch function, the fixed fleet and the absence of customer limits all stay.
2. Does "no rate limiting" also forbid refusing a request that has already missed its deadline? I assume that refusal is allowed.
3. Does the 500 ms target include queueing, and does it apply to both models? I assume yes to both.
4. Where did the 60% cache hit rate come from, and does staging traffic look like real traffic?
5. Is an output deterministic for a given prompt? A cached answer is only safe when the caller accepts a repeated answer.
6. Does a prompt contain customer data? I assume that it does.

**Scale:**

*Step 1. The general floor.* Let B be the achieved requests per batch, and let C be the independent batch slots per server. One server completes B * C / 0.1 requests per second. The floor for 10,000 requests per second is ceil(1000 / (B * C)) servers.

| B | C | Floor in servers |
|---|---|---|
| 100 | 1 | 10 |
| 50 | 1 | 20 |
| 100 | 8 | 2 |
| 50 | 8 | 3 |
| 1 | 8 | 125 |

The phone-screen prompt gives neither B nor C, so no single number is correct there. State the formula, ask for both values, and then add headroom.

*Step 2. The document's error.* The document gives both models eight slots per server. Large uses all eight GPUs, so it has one slot.

- Small needs 9,000 / 1,000 = 9 GPUs with perfect batches.
- Large needs 1,000 / 1,000 = 1 whole server, which is 8 GPUs.
- The total is 17 GPUs at 100% load with full batches. Two servers have 16, so the plan is below even the ideal floor when the cache does not help.

*Step 3. Dependence on the cache.* With a hit rate h on both models, the need is 17 * (1 - h) GPUs. One server has 8 GPUs, so it needs h of at least 1 - 8/17 = 53%. At 60% the need is 6.8 of 8 GPUs, which is 85% load with perfect batches. A cold cache after a deploy removes the entire margin.

*Step 4. A realistic size.* I assume no cache benefit, an average batch of 80 and a planned load of 60%.

- Small: 9,000 / (80 / 0.1) = 11.25 GPUs. Dividing by 0.6 gives 18.75, so 19 GPUs, or 3 servers.
- Large: 1,000 / 800 = 1.25 servers. Dividing by 0.6 gives 2.08, so 3 servers.
- Six servers run at 47% load for Small and 42% for Large. If one server is lost, its model rises to 70% or 63%.
- I would ask for a seventh server, so a rolling deploy and a failure can happen together.

The real answer is about seven servers, and the document asks for two. This gap changes the budget, so it is my first comment.

*Step 5. Latency budget at P95.*

| Step | Budget |
|---|---|
| Network, authentication and parsing | 30 ms |
| Wait to form a batch | 20 ms for Small, 80 ms for Large |
| Wait for a free slot | 150 ms |
| Batch run | 100 ms |
| Return | 20 ms |
| Total | 320 ms for Small, 380 ms for Large |

The remaining 120 ms for Large is margin for one resubmission after a crash. That margin fits only when the crash is noticed early, so some requests will still miss the target.

**Review comments:**

These are written as they would appear in the document thread. The first four block approval.

1. **Capacity (blocking):** "The estimate gives Large eight slots per server, but a Large batch uses all eight GPUs. I get 17 GPUs at perfect load without the cache, and two servers have 16. With batches of 80 and 60% load I get six servers, plus one for deploys. Can we size without the cache and treat hits as extra room?"
2. **Batch launch rule (blocking):** "A queue launches only at 100 requests, and there is no timeout. With 16 Small queues at the uncached peak, each queue needs about 178 ms to fill. At night each queue gets 5.6 requests per second and needs about 18 seconds. Can we launch at 100 requests or at a maximum age, whichever comes first?" The 60% hit rate makes this worse, because each queue then needs about 444 ms.
3. **Large can starve (blocking):** "Large waits until all eight GPUs happen to be idle. With full batches and no cache, each GPU is about 56% busy with Small. If the GPUs were independent, all eight would be idle about 0.13% of the time. We need a reservation and a bounded wait." The independence is an approximation, but the conclusion does not depend on the exact figure.
4. **Overload and retries (blocking):** "An unlimited queue does not avoid drops. It turns them into timeouts. If we receive 12,000 per second and can serve 10,000, the backlog reaches 60,000 after 30 seconds, and a new request waits 6 seconds. Each client then sends up to four copies. Can we limit the queue by deadline and give clients a retry budget?"
5. **Cache key (blocking if the cache ships):** "The key is only the prompt hash. Small could return an answer from Large, an old model version could answer for a new one, and one customer could receive an answer created for another. The key needs the customer, the model, the version and the sampling settings."
6. **Privacy:** "We keep full prompts for 90 days. Who may read them, and which policy allows it? I suggest logging sizes, times and request ids by default. Full text should need a sampled and approved path with a short retention."
7. **Rollout:** "All teams move on one day and both servers change together, so there is no healthy version to return to. The section also needs a rollback step. I would like to see a staged move with stop conditions."
8. **Monitoring:** "Mean latency hides the P95 target. GPU utilization also misleads here, because a batch of one keeps a GPU as busy as a batch of 100. Can we add batch fill, queue age and P95 per model?"

**What I would leave alone:** The author rejected continuous batching for a stated reason and named the event that would reopen the choice. I would write "Agreed, and thank you for stating the trigger." Raising it again would waste time and would show poor judgment.

**What is missing:** The document has no non-goals, no cost estimate, no alternatives for the request path, no owner on call, no migration plan and no load test.

**Useful sentence pattern:** "The section on X does not say Y. I would want to see Y and Z before we ship."

**API:**

```text
POST /v1/generate
  headers: Idempotency-Key, Authorization
  body:    model, prompt, params, deadline_ms (default 500)
  200:     request_id, model_version, output
  503:     Retry-After, reason = overloaded | deadline_unreachable
  504:     the deadline passed while the request was in progress

Internal
  enqueue(request, deadline)            gateway to dispatcher
  lease(slot_group, batch_id, epoch)    dispatcher to server
  complete(batch_id, epoch, outputs)    server to dispatcher
```

- The gateway holds the client's HTTP connection until the answer arrives.
- The idempotency key belongs to one customer. A repeated key joins the running request or returns the finished answer.
- The 503 answer is fast, so a client learns about overload before its own timeout.

**Data model:**

| Record | Fields | Where it lives |
|---|---|---|
| Request | id, customer, model, arrival, deadline, state | Gateway memory for its lifetime |
| Queue entry | request id, arrival, deadline | Dispatcher memory, one queue per model |
| Batch lease | batch id, epoch, request ids, GPU set, expected end | Dispatcher memory |
| GPU slot | server, GPU, state (free, reserved, running), free-at time | Dispatcher memory, rebuilt from server reports |
| Finished answer | customer, idempotency key, output | Short-lived store, 60 seconds |
| Cache entry, optional | customer, model, version, params hash, prompt hash, output | Redis, with a time limit |

A durable queue is not needed. The client is waiting on an open connection, so work that outlives the connection has no reader.

**Architecture:**

```text
 clients
    |
 load balancer            (balances connections only)
    |
 gateways                 (auth, deadline, idempotency, optional cache)
    |            \
    v             v
 Small dispatcher  Large dispatcher     each has a standby with a lease
 one queue         one queue            launch at 100 or at max age
    |             |
    | whole batches go to a free slot
    v             v
 3 Small servers   3 Large servers      + 1 flexible server
 (24 slots)        (3 slots)              (deploys, failures, spikes)
```

The important change is the position of the queue. The document balances single requests across servers and then forms batches in 16 separate queues. The new design forms one batch per model centrally and then gives the full batch to a free slot.

- With one Small queue at 9,000 per second, 100 requests arrive in about 11 ms. Sixteen queues need about 178 ms.
- With one Large queue at 1,000 per second, an 80 ms age limit gives batches of about 80. Two separate queues would give about 40.
- Load balancing becomes simple because every free slot is equal. There is no uneven queue behind a busy server.

**Deep dives:**

*1. Batch formation.* A batch launches when a slot is free and one of two things is true. The queue holds 100 requests, or the oldest request has reached its age limit. When no slot is free, the batch keeps growing. This gives a useful effect under load: batches fill up, so capacity rises. The 24 Small slots serve about 19,200 per second at a batch size of 80 and 24,000 at 100.

*2. Eight GPUs shared by both models.* This is the most common follow-up.

- **Queues:** Keep one queue per model, because a batch holds only one model.
- **Reservation:** A Small batch reserves one GPU. A Large batch reserves all eight in one step. Partial holding by several Large batches could deadlock, so only one Large reservation may exist at a time.
- **Drain:** Once a Large batch is chosen, new Small batches stop. Running work finishes, and then Large starts.
- **Turns:** After a Large batch runs, Small gets one turn of up to eight batches if any are waiting. The next Large batch then gets its turn. Neither side waits without limit.
- **Bound:** With equal 100 ms batches, the first batch in the Large queue waits at most about 200 ms. That is 100 ms for the current batch and 100 ms for one Small turn. The first eight Small batches have the same bound. Longer turns save drains but raise this bound by 100 ms for each extra frame.

*Cost of a drain.* Suppose eight Small batches have random finish times over the next 100 ms. The last one ends after 89 ms on average. The eight GPUs lose about 311 GPU-ms in total while they wait. A Large batch uses 800 GPU-ms, so one drain adds about 39% to its cost. This policy is fair and simple, and it does not give the best possible throughput.

*A cheaper form.* Both models have the same batch latency, so the pool can run in frames of 100 ms. Each frame holds one Large batch or up to eight Small batches. All GPUs then finish together, and the drain costs almost nothing. The price is that a Small batch may wait for the next frame. If the latencies drift apart, the drain cost comes back.

*Setting the priority from measurements.* Compute the frames that each model needs per second. The pool offers 10.

- Small needs its batches per second divided by 8. At 4,000 requests per second and full batches, that is 40 batches and 5 frames.
- Large needs one frame per launch. At 300 requests per second and a 250 ms age limit, it launches 4 times with about 75 requests each, so it needs 4 frames.
- The total is 9 of 10 frames, so the pool is stable but tight. A 200 ms limit would need 5 Large frames and fill the pool completely.
- This load does not fit a strict 500 ms limit. The oldest Large request can need 30 + 250 + 200 + 100 + 20 = 600 ms, where 200 ms is the bound on the wait for a turn. I would say this aloud, and then ask for more GPUs or a looser target for Large.

These figures show that the launch rate of Large sets its GPU cost. The request rate matters only through the launch rate. The rules are then:

| Signal | Effect on the policy |
|---|---|
| Request rate per model | Sets the ratio of turns, such as 5 Small to 4 Large, with a minimum of one turn each |
| Age of the oldest request | Launches a partial batch, and moves a queue ahead when its deadline is near |
| Turns since the last run | Forces a turn, so starvation is impossible |
| Drain loss and batch fill | Lengthens a turn, so two Large batches share one drain when deadlines allow it |

If the needed frames exceed 10, no scheduler helps. The answer is then to shed load or add GPUs.

*3. Trace of Example 4.* I use the strict policy first.

| Time (ms) | Event | GPUs |
|---|---|---|
| 0 | L1 is chosen. GPUs 4 to 8 are reserved, and S4 and S5 wait. | 3 running, 5 reserved |
| 30, 60 | GPUs 1 and 2 finish and join the reservation. | 1 running, 7 reserved |
| 90 | GPU 3 finishes. L1 starts on all eight. | 8 running |
| 120 | L2 becomes ready. Small is owed the next turn. | 8 running |
| 190 | L1 ends. S4 to S9 start on GPUs 1 to 6. L2 reserves GPUs 7 and 8. | 6 running, 2 reserved |
| 200 | S10 arrives and waits, because L2 is draining the pool. | 6 running, 2 reserved |
| 290 | S4 to S9 end. L2 starts on all eight. | 8 running |
| 390 | L2 ends. S10 starts. | 1 running |

The first drain wastes 5 * 90 + 60 + 30 = 540 GPU-ms. S4 and S10 each wait 190 ms, and L2 waits 170 ms.

*Improvement with backfill.* A Small batch may start during a drain when it barely delays the Large batch. If a 10 ms delay is allowed, S4 and S5 start at time 0 and end at 100. L1 starts at 100, and the first drain wastes 420 GPU-ms. S6 to S10 then start at 200, and L2 starts at 300. L1 and L2 each start 10 ms later than before, and so do S6 to S9. In return, S4, S5 and S10 start 190 ms earlier.

*4. Overload.* The dispatcher estimates the wait as the batches ahead divided by the slots, times 100 ms. It refuses a request at once when the estimated finish is past the deadline. It also removes expired entries before it forms a batch, so GPUs never work for a client that has left. Clients retry with random delay, and retries may add at most 10% to normal traffic. If the interviewer forbids refusals too, I would still remove expired entries. I would also say plainly that latency cannot be protected above capacity.

*5. The cache.* I would launch without it. The 60% figure comes from staging, where test prompts repeat. I would log keyed hashes of prompts per customer for a week and measure the real rate. A cache is worth adding when real hits save more GPU cost than the store and its privacy review add. Capacity planning should still assume an empty cache.

**Trade-offs:**

| Choice | Gain | Cost | When I would choose differently |
|---|---|---|---|
| Central queue per model | Fuller batches and even load | A dispatcher that needs a standby | Many regions, where one queue per region is better |
| Separate servers per model | No drains and simple reasoning | Idle GPUs when the traffic mix moves | Small fleets, where the shared scheduler is necessary |
| Age limit on batches | Bounded wait | Smaller batches at low traffic, when GPUs are idle anyway | Offline jobs, which can wait for full batches |
| Refusing late work | Useful answers for accepted requests | Some visible 503 errors | Asynchronous clients, who can accept a long queue |
| No cache at launch | No stale or leaked answers | More GPUs | Measured high repetition with deterministic output |
| Seven servers | Survives a failure during a deploy | More than three times the requested hardware | A lower peak or a looser latency target |

**Failure modes and monitoring:**

- **Server crash:** The dispatcher sees a missed heartbeat or a late batch and marks the slots as lost. It puts unexpired requests back at the front of the queue. The epoch in the lease makes it ignore a late result from the old batch.
- **Dispatcher crash:** The standby takes the lease with a higher epoch. Gateways still hold the open requests and submit them again. Servers report their running batches, which rebuilds the slot table.
- **Poison prompt:** One input may crash every batch that contains it. After a second crash, the dispatcher splits the batch and isolates the bad input.
- **Slow GPU:** A server with batch times far above 100 ms leaves the pool, because it breaks the scheduler's assumptions.
- **Restart cost:** At the peak, a 30-second outage of the whole service fails about 300,000 requests. The 99.9% target allows about 43 minutes per 30 days, so the count of restarts matters.

| Watch | Alert when |
|---|---|
| P95 and P99 latency per model | P95 is above 450 ms for 5 minutes |
| Age of the oldest queued request | It is above twice the age limit |
| Batch fill at launch | It falls while the queue grows |
| Refused and expired requests | They pass 0.1% of traffic, which is the whole error budget |
| Large wait and drain loss | Large waits more than 200 ms for a turn |
| Retry share | It is above 10% |

The alert values are starting points, and a load test should set the final ones.

**Rollout:** Start with a copy of real traffic whose answers are discarded, after a privacy check. Then move one internal team, 5%, 25% and 100%. Each step needs a full daily peak inside the targets. Keep the old path running for two weeks, and return to it with one routing change.

**Follow-ups:**

1. **How do you schedule the shared pool?** Use two queues, one atomic reservation, a drain and alternating turns. State the 39% drain cost, and offer frames as the cheaper form.
2. **What sets priority?** The request rate sets the share of turns. The age of the oldest request sets urgency. A turn limit prevents starvation. Drain loss decides how many Large batches run in a row.
3. **What is the smallest number of servers?** It is ceil(1000 / (B * C)). B, C and the GPU needs of each model are missing from the phone-screen prompt.
4. **Where does headroom enter?** It enters after the floor. Real batches are not full, a high load makes queues long, and a failure removes slots. I divide by the achieved fill and by the planned load, and then I check the loss of one server.
5. **What happens above capacity?** Batches fill first, which adds some capacity. After that, the service refuses requests that would miss their deadline.
6. **What if the hit rate is near zero?** The new plan does not change, because it never counted on hits. The original plan needs 17 GPUs and has 16, so its queues grow without limit.
7. **Would you approve it?** I would not approve it today. I would approve after the capacity is recomputed, the batch rule has an age limit, Large has a bounded wait, and overload has a deadline rule. The cache can wait for a later release.
8. **What does the wider version add?** I would add limits per customer that tighten as the measured queue grows. I would also add the corrected cache and the idempotency store.
9. **How would you tell the author?** I would thank them for the clear constraints and lead with the capacity number. I would offer to rework the estimate together, because the remaining fixes depend on it.

**What a strong answer shows at each level:**

- **Senior:** The candidate checks the arithmetic, finds the slot error and the missing timeout, and designs a correct drain and reservation. Each fix comes with its cost.
- **Staff:** The candidate also ranks the risks by impact, separates fixed items from open ones and accepts the sound batching decision. They derive the drain cost, question the source of the 60% figure and set conditions for approval.
- **Engineering manager:** The candidate also names the owner of each open item, the budget effect of two servers against seven, and the staged move for product teams. The comments are direct and kind, and they leave the design in the author's hands.
- **Weak at any level:** The candidate lists fifteen small flaws, redesigns a fixed item, or gives a server count without asking for B and C.
