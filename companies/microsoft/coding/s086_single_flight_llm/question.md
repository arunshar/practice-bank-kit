# s086: SingleFlight component in front of an LLM service

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Difficulty:** not reported | **Roles:** Software Engineer | **Level:** not reported | **Round:** coding round without AI tools, the third of four rounds, on HackerRank | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Jun 2026). Only a two-sentence summary was available. It says that the task was a SingleFlight component in front of an LLM service that batches burst traffic, that the code had to run, and that a talk about edge cases followed. The candidate's final code did not run, and the candidate saw that as the reason for failing. The interface, the exact rules and all examples below are mine.

## Problem

An LLM service is slow and costs money for every call. Traffic comes in bursts. Many callers ask at the same moment, and many of them ask the same thing. Write a component that stands between the callers and the service. Each caller runs in its own thread and wants to make one plain blocking call.

The words "SingleFlight" and "batch" name two different ideas, so the task has two parts.

**Part 1, share equal calls:** `SingleFlight` has these methods:

- `do(key, fn, timeout=None)` returns the result of `fn()`. If a call with an equal key is already running, it does not run `fn`. It waits for the running call and returns that result.
- `forget(key)` makes the next `do` with this key start its own call, even if an old one is still running. Callers that already share the old call still get its outcome.
- `waiters(key)` returns how many callers wait for the call that a new caller with this key would share. The caller that runs `fn` does not count.

**Part 2, batch different requests:** The service also has an endpoint that takes a list of requests. `BurstFrontDoor(batch_fn, max_batch, max_wait, max_parallel=1, key_of=None)` has these methods:

- `ask(request, timeout=None)` blocks and returns the answer to this one request. Equal requests share one place in a batch until they are answered.
- `pending()` returns how many different requests have not been sent yet.
- `waiters(request)` returns how many callers wait for the answer to this request.
- `close()` refuses new requests, sends the waiting ones at once, and returns when all are answered. The class also works in a `with` statement.

`batch_fn` gets a list of 1 to `max_batch` different requests and returns their answers in the same order. A batch leaves when `max_batch` requests are waiting, or when the oldest one has waited for `max_wait` seconds. At most `max_parallel` calls of `batch_fn` run at the same time. `key_of(request)` gives the hashable value that decides whether two requests are equal.

In both parts, an error of the service must reach every caller that shares the call, and no caller may be left waiting.

## Examples

The source shows no examples. All of these are mine.

**Part 1:** Five threads call `do("capital of France", fn)`, and the first call is still running when the others arrive.

| Event | `fn` runs so far | Result |
| --- | --- | --- |
| All five calls overlap, and `fn` returns `"Paris"` | 1 | all five return `"Paris"` |
| One more call arrives afterwards | 2 | it returns its own new result |
| Three calls overlap, and `fn` raises `ConnectionError` | 3 | all three raise `ConnectionError` |
| One more call arrives afterwards | 4 | the error was not kept, so `fn` runs again |

**Part 2:** `batch_fn` changes text to upper case, `max_batch` is 3 and `max_wait` is 60.

| Step | `pending()` | Calls of `batch_fn` so far |
| --- | --- | --- |
| `ask("a")` | 1 | none |
| `ask("b")` | 2 | none |
| `ask("a")` from another thread | 2 | none |
| `ask("c")` | 0 | `["a", "b", "c"]` |
| `ask("d")` | 1 | `["a", "b", "c"]` |
| `close()` | 0 | `["a", "b", "c"]`, `["d"]` |

The callers get `"A"`, `"B"`, `"A"`, `"C"` and `"D"`.

## Constraints

- The source gives no limits on size or time.
- Plan for hundreds of calling threads and for upstream calls that take seconds.
- Work for one key must not wait for the upstream call of another key in Part 1.
- The memory may grow with the open calls, and it must not grow with all keys ever seen.

## Variants

The source shows none. These are mine.

1. **Keep good answers for a short time:** `CachingSingleFlight(ttl, clock=time.monotonic)` has the same `do`. A successful result is reused while it is younger than `ttl` seconds. `size()` returns how many unexpired results are kept.
2. **asyncio:** `AsyncSingleFlight` has `await do(key, fn)`, where `fn()` returns an awaitable. Cancelling one caller must not disturb the others, even when it came first. When every caller is cancelled, the upstream call is cancelled too.

## Follow-ups

The first question comes from the source. The others are mine.

1. Which edge cases does your code need to handle?
2. When is it wrong to share one LLM answer between two callers, and what belongs in the key?
3. How do you choose `max_batch` and `max_wait`?
4. The burst is larger than the service can take. What do you do?
5. How do retries fit in?
6. The front door runs on 20 machines. Does it still work?
7. Callers want streamed tokens. What changes?
8. The LLM server already does continuous batching. Do you still need this component?
9. How do you test code like this without flaky tests?
10. What would you measure in production?

## Assumptions

1. **Threads:** The callers are threads of one process. Variant 2 covers asyncio.
2. **Equal calls:** Keys are compared with `==` and must be hashable. An unhashable key raises `TypeError`.
3. **What "running" means:** Only overlapping calls share. A caller that arrives after any sharing caller has got the outcome starts a new call. An answer of `None` is a normal answer.
4. **Errors:** Every sharing caller gets the same exception object. Errors are never kept. If the first caller is stopped by `KeyboardInterrupt` or `SystemExit`, it raises that, and the others get `RuntimeError`.
5. **Timeout in Part 1:** `timeout` limits waiting for somebody else's call. It does not limit the caller that runs `fn` in its own thread. The running call goes on, and only the late caller gets `TimeoutError`.
6. **Timeout in Part 2:** `timeout` applies to every caller. A request that is not sent yet and that no caller waits for is dropped. A request that was already sent keeps running, and a new equal request joins it.
7. **Zero and bad times:** A timeout of 0 means that the caller does not wait. A `max_wait` of 0 means that a request leaves as soon as a call of `batch_fn` is allowed. Negative, NaN and infinite times raise `ValueError`, and so do booleans and values that are not numbers.
8. **Exact moments:** A batch leaves at exactly `max_batch` requests, and when the age of the oldest request is `max_wait` or more. In Variant 1, a result whose age is exactly `ttl` has expired. The age counts from the moment when `fn` returned.
9. **Joining:** An equal request that joins does not restart the `max_wait` clock and does not count toward `max_batch`.
10. **Order:** Requests leave in the order in which they first arrived.
11. **Bad upstream result:** An exception object inside the returned list fails only its own request. A wrong length raises `ValueError` in the whole batch. A result that is neither a list nor a tuple raises `TypeError` in the whole batch.
12. **Nested call:** `do` with the same key inside `fn`, in the same thread, raises `RuntimeError`, because it would wait for itself.
13. **Bad arguments:** `max_batch` and `max_parallel` must be integers of at least 1, and `ttl` must be above 0. Anything else raises `ValueError`.
14. **After close:** `ask` raises `RuntimeError`. Calling `close` again is allowed.
