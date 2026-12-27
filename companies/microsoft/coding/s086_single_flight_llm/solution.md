# s086: Solution

**Clarifying questions:**

1. Do you want equal requests to share one call, different requests to travel in one batch, or both? The word SingleFlight means only the first.
2. What makes two requests equal? Is it the prompt alone, or also the model, the sampling settings and the user?
3. Are the callers threads or asyncio tasks?
4. Does a finished answer stay available, or do only overlapping calls share?
5. What do the waiting callers get when the shared call fails?
6. Does the service have a batch endpoint, and can one item of a batch fail alone?
7. How much extra delay may a request get while a batch fills?

**Brute force:** Every caller calls the service itself. For $n$ callers this makes $n$ upstream calls, even when all of them ask the same thing. I use it in the tests as the oracle for the answers. A second simple idea is one global lock around the service. It never shares anything, and it makes unrelated requests wait for each other.

**Optimal approach:**

*Part 1.* Keep a dictionary from key to the call that is running now. One lock protects the dictionary. The key insight is that "look up" and "insert if missing" must be one step under the lock. Exactly one thread then finds no entry and becomes the leader. Everyone else finds the leader's entry and waits on its event.

The leader does four things in this order:

1. It runs `fn` without holding the lock, so other keys are not blocked.
2. It writes the value or the error into the call object.
3. It removes the key from the dictionary, but only if the entry is still its own. After `forget`, the entry may belong to a newer call.
4. It sets the event, and all waiters wake up.

Steps 3 and 4 sit in a `finally` block, so they also happen when `fn` raises. Removing before waking means that nobody can receive an answer, ask again, and join the finished call.

*Part 2.* Use the same dictionary, and add an ordered queue of the calls that are not sent yet. A new request goes into both. An equal request finds the entry in the dictionary, so it joins whether the call is queued or running. `max_parallel` worker threads share one condition variable. A worker waits until the queue is full enough, or the oldest entry is old enough, or the door is closed. It then takes up to `max_batch` entries, releases the lock, and calls the service.

The worker computes the remaining wait again after every wake-up. A wake-up therefore does no harm when it is early or when another worker took the batch.

**Why it is optimal:**

- **Part 1, lower bound:** At least one run of `fn` is needed for each group of overlapping calls, because somebody must produce the answer. The dictionary holds at most one entry per key, and only the thread that inserts it runs `fn`. So a group costs exactly one run, unless `forget` is used.
- **Part 2, lower bound:** Let $d$ be the number of queued slots after sharing, and let $B$ be `max_batch`. A batch carries at most $B$ slots, so at least $\lceil d/B \rceil$ calls are needed.
- **Part 2, the bound is reached for a tight burst:** Suppose that all $d$ slots arrive within `max_wait` of the first one, and none is dropped. A batch with fewer than $B$ slots leaves only when its oldest slot has waited for `max_wait`. By then the whole burst has arrived, so a short batch takes everything that is left. All batches except possibly the last are therefore full, which gives $\lceil d/B \rceil$.
- **Limit of this claim:** For slower arrivals there is a trade-off between delay and batch size. No rule without knowledge of the future is best for both.

**Complexity:** Hash operations count as $O(1)$ on average.

| Operation | Time besides waiting and upstream work |
| --- | --- |
| `do`, `ask`, `forget`, `waiters`, `pending` | $O(1)$ |
| Waking $w$ sharing callers | $O(w)$ |
| Building a batch of $b$ requests | $O(b)$ |
| `CachingSingleFlight.do` | $O(1)$ amortized, because each kept result is dropped once |

The memory is $O(k + w)$ for $k$ open keys and $w$ waiting callers. Variant 1 adds the unexpired results. Each submit wakes all idle workers, which costs $O(\text{max\_parallel})$.

**Variants:**

1. **Keep good answers:** Check the kept results first. On a miss, go through `SingleFlight`, and let the leader check once more before it calls the service. Without the second check, a caller can miss, be paused while another call finishes and stores, and then run `fn` again. The test `test_quick_calls_still_run_once_per_key` catches this bug. All entries have the same lifetime, so an ordered dictionary has the oldest entry in front, and expired entries are dropped from there.
2. **asyncio:** No lock is needed, because the event loop switches tasks only at an `await`, and there is none between the look-up and the insert. The upstream call runs in its own task, so it does not die with the first caller. Callers use `asyncio.wait`, which leaves the task alone when the caller is cancelled. The last caller to leave cancels the task, which stops paying for tokens that nobody reads.

**Follow-ups:**

1. **Which edge cases does your code need to handle?** These are the ones I would name, and the tests cover each of them.
   - The call fails, and every waiter must wake up and see the error.
   - The answer is `None`, which must not look like "no answer yet".
   - A waiter times out, and the others go on.
   - The first caller is stopped, and the others must not hang.
   - An old call finishes after `forget`, and it must not remove the newer entry.
   - `fn` asks for its own key and would wait for itself.
   - The service returns too few answers, too many, or an error for one item.
   - A request is alone, so the batch never fills, and the timer must send it.
   - All callers of a queued request leave, so it should not be sent.
   - The component closes while requests wait.
2. **When is sharing wrong?** The key must hold everything that changes the answer: model name and version, the full messages, the system prompt, the tools, the temperature and other sampling settings, and the token limit. It must also hold the tenant or user when the answer may contain private data. With a temperature above 0, callers may want different samples, so sharing should be a choice of the caller. A call that triggers a tool with side effects should not be shared by its prompt alone.
3. **How do you choose the two limits?** `max_batch` comes from the service, for example from its memory or its request limit. `max_wait` comes from the delay budget, and it should be small compared with the upstream time. If a call takes 2 seconds, a wait of 10 to 20 milliseconds is hardly visible. I would load test and plot throughput against the 95th percentile of the delay. LLM requests differ in length, so a limit on total tokens per batch is a useful third rule.
4. **The burst is too large:** The queue must have a limit. Past it, `ask` should fail fast with an overload error, and the edge can answer with status 429 and a retry time. Equal requests may still join, because they add no upstream work. My code has no such limit, and I would add it as a check on `len(queue)` inside `ask`. A fair queue per tenant stops one client from filling it.
5. **How do retries fit in?** Put them inside `fn` or `batch_fn`, so that a group retries once as a group. If each waiter retries alone, the first retry leads and the others join it, but late ones start more calls. Use exponential backoff with jitter, limit the attempts, and respect the callers' deadlines. Retry only errors that may pass.
6. **Twenty machines:** Each process shares only its own calls, so one key can cost up to 20 upstream calls at a time. That is often good enough. To do better, route equal keys to the same machine with consistent hashing. The other way is a shared store with a lock per key that expires, and that needs care when the lock holder dies.
7. **Streamed tokens:** One result object is not enough. The shared call keeps a list of the chunks so far, and each caller has its own read position. A late caller first reads the old chunks and then follows the live ones. Slow readers must not block the upstream reader, and the call is cancelled when the last reader leaves.
8. **Continuous batching:** A server such as vLLM adds and removes sequences between decoding steps, so waiting to fill a batch at the client mostly adds delay. I would then drop the timer and send requests at once, with a limit on parallel calls. Sharing equal requests still saves work. Prefix caching in the server is related, but it saves only the prompt work.
9. **Testing:** I control the upstream function with events, so the test decides when it starts and ends. I use `waiters` and `pending` to know when a caller has joined, and I do not guess with sleeps. A random schedule of arrivals, finishes and `forget` calls is compared with a small model. Every wait has a limit, so a bug fails the test and does not hang it.
10. **Measurements:** I would track callers per upstream call, batch size, time in the queue, upstream time, timeouts, errors, and dropped requests. The ratio of shared to total calls shows whether the component is worth its complexity.

**Pitfalls:**

- Holding the lock while `fn` runs makes all keys wait for one slow call.
- Checking the dictionary outside the lock lets two leaders start.
- Forgetting `finally` leaves waiters stuck forever after an error.
- Mapping answers to requests by anything other than the list position gives callers the wrong answer.
- Sharing one answer object is risky when it can be changed. One caller's edit is then seen by the others, so return immutable values or copies.
- The callers also share one exception object, so its traceback may show frames from several threads.
- Two keys whose functions call each other in opposite order can still deadlock. My check finds only the simple case of the same key in the same thread.
- `batch_fn` must not call `ask` on its own door. With one worker, it would wait for itself.
- A thread cannot be stopped from outside in Python. A timeout frees the caller, but the upstream call goes on, so the HTTP client needs its own timeout.

**How to say it in the interview:**

1. "SingleFlight means that equal requests share one call. Batching means that different requests travel together. I will build the sharing first and then add the batches. Is that what you want?"
2. "I keep a dictionary of running calls under one lock. The first caller inserts and leads, and the others wait on its event."
3. "The leader works outside the lock. It then stores the outcome, removes the key and wakes everyone, all in a `finally` block."
4. "I will run this now with five threads and a slow fake service, before I add anything." The report says that code that did not run was the problem, so get a small version running early.
5. "For batches I add a queue and a worker. The worker sends when the batch is full or when the oldest request has waited long enough."
6. "Now the edge cases: errors, timeouts, a lone request, a wrong number of answers, and shutdown. Then I would talk about the key, overload and many machines."
