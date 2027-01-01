# e006: Solution

The source gives only a short summary, so this answer solves the standard form that `question.md` states.

**Clarifying questions:**

- What does the model accept and return, and is it safe to call from two threads?
- Does a request hold one sequence or several?
- Does shutdown finish the queued work or cancel it?
- Is the token limit on real tokens or on padded tokens?
- What happens to one sequence that is longer than the limit?
- If the model fails, who receives the error?
- What latency may I add to form a larger batch?

**Brute force:** Put a lock around the model and call it once per request. This is correct, but $n$ requests cost $n$ model calls, and each caller waits behind all earlier ones. If one call on $b$ sequences takes about $a + c\,b$ seconds, the fixed cost $a$ is paid $n$ times.

**Optimal approach:** Separate accepting a request from running it. `submit` checks the sequence, puts it with a new `Future` in a queue, wakes a worker and returns. A worker does two steps in a loop:

1. It collects a batch while it holds the lock. It moves requests from the front of the queue until the next one does not fit. It then leaves if the batch is full, if the oldest request has waited long enough, or if the service is closing. Otherwise it sleeps on the condition variable for the time that remains.
2. It releases every lock, calls the model once, and gives each future its own vector.

The key insight is that batches grow by themselves under load. While the model runs, new requests collect in the queue, so the next batch is larger. The wait time matters mostly when traffic is light.

Three details make it correct:

- **One collector at a time:** a separate lock lets only one worker fill a batch. Without it, two idle workers would each take half of the traffic and wait with half-empty batches. The model call runs outside this lock, so calls can still overlap.
- **One lock for the closed flag and the queue:** `submit` checks the flag and adds the request under the same lock that `shutdown` uses. A request is therefore either refused or visible to the workers. No request can enter after the last worker has seen an empty, closed queue.
- **The forming batch is shared state:** a request that a worker holds in a partial batch is not in the queue any more. `shutdown(drain=False)` has to cancel it too, so the partial batch lives in `self._forming` under the same lock.

**Why it is optimal:** The claim is limited to a fixed list of requests that must be served in arrival order, and it concerns the number of model calls. Both token rules are monotone, which means that removing sequences from a batch never makes it break a limit. Compare the greedy plan with any other valid plan. Suppose that greedy batch $k-1$ ends at or after batch $k-1$ of the other plan. Then the remaining part of the other plan's batch $k$ is a suffix of a valid batch, so it is valid, and the greedy batch $k$ reaches at least as far. By induction the greedy plan never falls behind, so it uses the fewest batches. The tests confirm this against every possible split on small inputs. If requests may be reordered, fewer batches can be possible, and that problem is bin packing. No claim is made about latency, because the best wait time depends on traffic that the service cannot see in advance.

**Complexity:** Each request enters the queue once, enters a forming batch once and leaves once. Batching therefore costs $O(1)$ amortized per request, plus $O(L)$ to check and copy a sequence of $L$ tokens. A worker also does $O(1)$ work each time it wakes. Memory is $O(P)$ requests for a backlog of $P$, plus the batches in flight. `plan_batches` takes $O(n)$ time.

**Variants:**

- **Size and token limits:** keep three running values for the open batch, which are the count, the sum of lengths and the longest length. One `fits` function answers whether one more sequence is allowed. An oversized sequence is refused in `submit`, because it would otherwise sit at the front of the queue and never fit.
- **Padded token count:** the cost becomes $(\text{count}+1)\cdot\max(\text{longest}, \text{new length})$. One long sequence can now raise the cost of every short one in the batch.
- **Limited backlog:** compare the queue plus the forming batch with `max_pending`, and raise `ServiceOverloadedError`. `submit_many` is accepted whole or not at all, so a caller never has to clean up half a request.

**Follow-ups:**

1. **Choosing the limits:** I would measure the time of a call at several batch sizes on the real hardware. With the model $a + c\,b$, throughput is $b/(a + c\,b)$, which rises toward $1/c$ and flattens. I pick a size near the point where it flattens, and I check that memory holds at the longest lengths. A lone request pays up to the full wait, so I set the wait from the latency target. I then confirm both on recorded traffic.
2. **More workers with one GPU:** two calls on one GPU compete for the same compute, so I start with one worker. A second worker can help when tokenization or data copying happens inside the call, because it prepares the next batch while the GPU runs. With several GPUs I use one worker and one model copy per GPU. Python threads give real overlap only when the model releases the global interpreter lock, as native tensor libraries usually do during heavy work.
3. **One bad sequence:** I validate in `submit`, so most bad input never reaches a batch. If a batch still fails, I split it in half and retry each half until the bad sequence is alone. One bad item in a batch of $b$ costs $O(\log b)$ extra calls. I retry only errors that depend on the input. An out-of-memory error can use the same split, but a dead device should fail fast.
4. **Mixed lengths:** I keep one queue per length range, so similar lengths share a batch and padding falls. The risk is that a rare length waits too long. Each queue keeps its own oldest arrival time, and the worker serves an expired queue first. Results may then finish out of arrival order, which is fine because each future belongs to one caller.
5. **Using asyncio:** the queue becomes an `asyncio.Queue`, and one task collects batches with a deadline. The model call goes to an executor through `loop.run_in_executor`, because a direct call would block the event loop. The closed check and the insert need no lock if no `await` separates them. Callers on other threads must enter through `asyncio.run_coroutine_threadsafe`.
6. **Overload:** a queue without a limit turns overload into growing latency and memory. I limit the backlog and refuse early with a clear error, so the caller can retry with backoff. I also attach a deadline to each request and drop expired ones before the model call. Adding replicas is the lasting fix.
7. **Termination signal:** the handler only sets an event. The main thread then fails the readiness check, so new traffic goes elsewhere, and calls `shutdown(drain=True, timeout=t)` with `t` below the platform's grace period. If that returns `False`, it calls `shutdown(drain=False, timeout=s)` so that the waiting callers get a fast cancellation. The sum of `t` and `s` must stay below the grace period, because this call also waits for a model call that is still running.
8. **Metrics and tests:** I track queue time, batch size, tokens per batch, padding share, model time, errors and refusals. The tests use a fake model that blocks on an event, so the order of steps is controlled. I add a race test where callers submit in a loop during shutdown and every accepted future must finish.

**Pitfalls:**

- Holding the lock during the model call blocks every `submit` and removes the benefit.
- Restarting the wait on each arrival lets steady light traffic delay the first request without a limit.
- Checking the closed flag outside the lock can leave a future that never resolves.
- An exception that escapes the worker loop kills the thread, and all later callers hang.
- Setting a result on a cancelled future raises an error. `set_running_or_notify_cancel` closes that gap.
- A future's callback runs on the worker thread. A callback that calls `embed` and waits will deadlock a service with one worker. A callback that calls `shutdown` must not join any worker. Joining its own thread fails, and two callbacks on two workers would wait for each other forever. The code therefore closes the service and returns `False` at once.
- The workers are daemon threads, so a program that exits without `shutdown` loses its queued work. The `with` form avoids this.
- All callers of a failed batch receive the same exception object, so they should not modify it.

**How to say it in the interview:**

1. "I will first confirm the model interface, whether it is thread safe, and what shutdown should do with queued work."
2. "Callers put a request in a queue and get a future. A worker thread builds batches and calls the model without holding a lock."
3. "A batch leaves when it is full, when its oldest request has waited long enough, or when we are closing."
4. "I will write the size-only version first and test it with a fake model. Then I add the token limit in one `fits` function."
5. "For shutdown, the closed flag and the queue share a lock, so each request is either refused or resolved. Draining is the default, and cancelling is an option."
6. "Finally I will cover model errors, cancelled callers and a limit on the backlog, and then discuss how to tune the batch size and the wait."
