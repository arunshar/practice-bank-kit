# e006: Embedding model service with batched requests and shutdown

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** SWE, MLE
- **Level:** not stated
- **Round:** 60 minutes, and the round itself is not stated
- **Reported month:** not shown
- **Difficulty:** untagged, with a Low frequency label
- **Mentions:** 2
- **Source:** a reported Perplexity interview (month not shown)

**What was available:** only a two-sentence summary was available. It says that an embedding model is given, that the service needs batched requests, shutdown and concurrent processing, and that one version adds a batch size limit and a token limit. The class names, the signatures, the examples and every detailed rule below are mine.

## Problem

You are given an embedding model. One call takes a list of token sequences and returns one vector for each sequence, in the same order. One call with many sequences is much cheaper than many calls with one sequence each.

Build a service around the model for many caller threads. Each caller usually has one short sequence. The service must combine sequences from different callers into shared model calls, let requests arrive while a model call is running, and stop cleanly.

```python
Model = Callable[[list[tuple[int, ...]]], Sequence[Vector]]

class EmbeddingService:
    def __init__(self, model, max_batch_size=32, max_wait_seconds=0.005,
                 max_batch_tokens=None, count_padding=False,
                 num_workers=1, max_pending=None): ...
    def submit(self, tokens) -> Future: ...
    def submit_many(self, sequences) -> list[Future]: ...
    def embed(self, tokens, timeout=None) -> Vector: ...
    def shutdown(self, drain=True, timeout=None) -> bool: ...
```

**Part 1, batching:** `submit` accepts one sequence and returns a future at once. A model call holds at most `max_batch_size` sequences. A batch that is not full leaves once its oldest request has waited `max_wait_seconds`.

**Part 2, concurrency:** any number of threads may call the service. Up to `num_workers` model calls may run at the same time.

**Part 3, shutdown:** `shutdown` refuses new requests and then stops the workers. By default it first answers every accepted request. With `drain=False` it cancels the requests that the model has not received yet. No accepted future may stay unresolved after the workers stop. The service also works in a `with` statement, and leaving the block calls `shutdown()` with its default arguments.

**Helper for practice:** `plan_batches(lengths, max_batch_size, max_batch_tokens=None, count_padding=False)` applies the same batch rules to a fixed list of lengths. It returns lists of indices, and it needs no threads.

## Examples

All of these examples are mine, because the source showed none. The model in them returns `[sum of token ids, number of tokens]`.

**Example 1, a full batch:**

```text
max_batch_size = 3, max_wait_seconds = 30
submit([1, 2]), submit([3]), submit([4, 5, 6])
model receives one call: [(1, 2), (3,), (4, 5, 6)]
results: [3.0, 2.0], [3.0, 1.0], [15.0, 3.0], without the 30 second wait
```

**Example 2, a size limit in the helper:**

```text
plan_batches([1, 1, 1, 1, 1], 2) -> [[0, 1], [2, 3], [4]]
```

**Example 3, a size limit and a token limit:**

```text
plan_batches([3, 4, 2, 6, 1], 3, 8) -> [[0, 1], [2, 3], [4]]
```

Sequences 0 and 1 hold 7 tokens, and sequence 2 would make 9. Sequences 2 and 3 hold exactly 8, which is allowed.

**Example 4, counting the padding:**

```text
plan_batches([1, 1, 4, 4], 4, 8)       -> [[0, 1, 2], [3]]
plan_batches([1, 1, 4, 4], 4, 8, True) -> [[0, 1], [2, 3]]
```

## Constraints

The source states no numeric limits. These are the working rules for the drill.

- Token ids are non-negative integers, and a sequence holds at least one token.
- `max_batch_size`, `max_batch_tokens`, `num_workers` and `max_pending` are integers of at least 1 when they are given.
- `max_wait_seconds` is finite and at least 0.
- Callers must not be blocked by a running model call when they submit.
- Use only the Python standard library.

## Variants

1. **Batch limits (reported):** one version limits each batch by a maximum batch size and by a maximum token count. Here `max_batch_tokens` adds the second limit.
2. **Padded token count (mine):** many models pad each sequence to the longest one in the batch. With `count_padding=True` the token count of a batch is its size times its longest length.
3. **Limited backlog (mine):** `max_pending` limits the accepted requests that the model has not received yet. A request above the limit fails at once.

## Follow-ups

The source showed no follow-ups. These are likely ones that I wrote.

1. How do you choose `max_batch_size` and `max_wait_seconds`?
2. Does more than one worker help when there is one GPU?
3. One bad sequence makes the whole batch fail. How do you protect the other callers?
4. Short and long sequences are mixed. How do you reduce wasted padding, and what can go wrong?
5. How would you write this with `asyncio`?
6. What should happen when requests arrive faster than the model can serve them?
7. The process receives a termination signal during a deploy. What do you do?
8. Which metrics and tests would you add before production?

## Assumptions

1. **Model interface:** the model takes a list of token-id tuples and returns one vector for each, in order. The source does not show the interface.
2. **Meaning of batched requests:** the service groups separate requests into one model call. A caller that already has several sequences may use `submit_many`, which accepts all of them or none. Its sequences may be spread over several model calls.
3. **Order:** batches are filled strictly in arrival order. A later short sequence never overtakes an earlier one that does not fit.
4. **Exact limits:** a batch may reach a limit exactly. It leaves at once when the next waiting sequence does not fit, or when no further sequence of one token could fit.
5. **Wait rule:** the wait is measured from the arrival of the oldest request in the batch, and later arrivals do not extend it. With a wait of 0, a free worker takes whatever has already arrived.
6. **Oversized sequence:** a sequence longer than `max_batch_tokens` raises `ValueError` at submission. It is never truncated silently.
7. **Invalid input:** an empty sequence, or a token id that is negative, a boolean or not an integer, raises `ValueError`. Settings out of range also raise `ValueError`.
8. **Model error:** every caller in the failed batch receives the exception, and later batches still run. A wrong number of vectors counts as an error and raises `RuntimeError`.
9. **Shutdown:** draining is the default. A drain does not wait for `max_wait_seconds`. A model call that has already started is allowed to finish in both modes.
10. **Repeated shutdown:** `shutdown` may be called again. A second call with `drain=False` cancels what a slow drain has not reached. It returns `False` when its timeout runs out first. A call from a future's callback on a worker thread returns `False` without waiting.
11. **After shutdown:** a new request raises `ServiceClosedError`.
12. **Caller cancellation:** a future can be cancelled until its batch goes to the model. A cancelled sequence is left out of the call, but it still counts toward the limits while its batch fills.
13. **Thread safety of the model:** the default is one worker, so the model never sees overlapping calls. A larger `num_workers` requires a model that allows them.
