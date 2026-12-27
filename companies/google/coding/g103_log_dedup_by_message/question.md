# g103: Batch and streaming log deduplication by message

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE, level not stated, round onsite coding, difficulty medium, reported Jul 2026, mentions 1.

Source: a reported Google interview (Jul 2026).

## Problem

You receive logs. Each log is a pair of an integer timestamp and a text message. Logs may arrive in an order that differs from their timestamp order. Two logs are duplicates when they carry the same message.

1. **Batch, keep first:** Given the whole list, keep only the first log of each message, where "first" means first in input order. Return the kept logs in ascending timestamp order.
2. **Batch, keep latest:** For each message, keep the log with the greatest timestamp. Return the kept logs in ascending timestamp order.
3. **Streaming:** Build an object with `add(timestamp, message)` and `get_next()`. The call `get_next()` returns the log with the smallest timestamp among the logs that are kept at that moment.

You must define one deterministic behavior for equal timestamps. You should also confirm whether messages are compared exactly or after some normalization.

## Examples

The source shows no examples. All examples here were written for this bank.

Input, in arrival order:

```
(5, "b"), (3, "a"), (1, "b"), (3, "c"), (9, "a")
```

1. Keep first returns `(3, "a"), (3, "c"), (5, "b")`.
2. Keep latest returns `(3, "c"), (5, "b"), (9, "a")`.
3. Streaming with keep latest: after `add(5, "b")` and `add(3, "a")`, `get_next()` returns `(3, "a")`. After `add(9, "a")`, it returns `(5, "b")`. After `add(1, "b")`, it still returns `(5, "b")`.

## Functions

The tests in this bank call these names. Each name beyond `add` and `get_next` was chosen for this bank.

- `keep_first(logs, normalize=None)` and `keep_latest(logs, normalize=None)` solve the two batch parts. `logs` holds `(timestamp, message)` tuples.
- `LogStream(policy=KEEP_LATEST, normalize=None)` is the streaming object. The policy is `KEEP_FIRST` (`"first"`) or `KEEP_LATEST` (`"latest"`), and any other value raises `ValueError`.
- `add(timestamp, message)` returns `True` when the offered log is now the kept log of its message, and `False` otherwise.
- `get_next()` and `pop_next()` return a `(timestamp, message)` tuple or `None`.
- `remove(message)` returns `True` when it dropped a waiting log, and `False` otherwise.
- `drain(watermark, duplicate_span=0)` returns the released logs as a list. It raises `ValueError` when the watermark moves backward or the span is negative.
- `expire(cutoff)` returns how many messages it forgot.
- `pending_count()` returns the number of waiting logs.
- `stored_entries()` returns the number of internal records that the object holds for waiting logs, including outdated ones. After every call it must be at most `2 * pending_count() + 16`.
- `merge_outputs(parts)` takes ordered results from machines that hold different messages, and returns one ordered list.

## Constraints

The source states no limits. For practice, assume up to $2 \cdot 10^5$ logs, integer timestamps of any sign, and arbitrary strings as messages.

## Variants

1. Keep the first occurrence of each message.
2. Keep the latest timestamp of each message.
3. Practice extension: let `get_next` have a companion call that also removes the returned log.
4. Practice extension: release logs only when their output order can no longer change.
5. Practice extension: compare messages after a caller-supplied normalization.

## Follow-ups

1. How do you expire old state after a time window?
2. How do you split the work across several machines?
3. What happens with consumers that need each log exactly once?
4. The stream keeps replacing kept logs. How do you stop outdated internal state from growing without bound?
5. What lateness or watermark guarantee is needed before the emitted order is final?
6. What are the amortized costs of `add` and `get_next`?

## Assumptions

- **Message comparison:** Messages are compared as exact strings, with case and spaces kept. A caller may pass a normalization function, and the returned log keeps its original text.
- **Equal timestamps, different messages:** The output is ordered by timestamp and then by the message text.
- **Equal timestamps, same message:** The two logs are identical under exact comparison. With normalization they may differ in text, and the one that arrived first is kept.
- **Meaning of get_next:** `get_next()` reads the log and does not remove it. It returns `None` when nothing is kept.
- **Removing call:** `pop_next()` returns the same log and removes it. The message is then remembered, and later logs with that message are dropped under either policy.
- **Explicit removal:** `remove(message)` drops a kept log that was not yet emitted. The same message may then be accepted again.
- **Keep first in a stream:** "First" means first to arrive, even when a later arrival has a smaller timestamp.
- **Watermark:** A watermark $W$ is a promise that later logs have timestamps of at least $W$. The watermark never moves backward. A log that arrives with a timestamp below $W$ is late and is dropped.
- **Release rule:** `drain(W, span)` releases kept logs with `timestamp + span < W`. The comparison is strict. Here `span` is a bound that the caller supplies on the timestamp gap between two duplicates.
- **Expiry:** `expire(cutoff)` forgets emitted messages whose emitted timestamp is strictly below `cutoff`. It does not touch logs that are still waiting.
- **Empty input:** Batch calls on an empty list return an empty list.
