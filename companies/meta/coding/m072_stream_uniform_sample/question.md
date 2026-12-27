# m072: Uniform random sample from a stream

**Kind:** coding | **Topic:** probability and statistics | **Roles:** MLE | **Level:** not stated | **Round:** ML coding | **Difficulty:** medium (my estimate) | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Sep 2026). Only a title and three keywords (sampling, streaming, MLE) were available. An MLE loop report from the same month also names this task as an example of the ML coding round. The statement below is the standard form of the problem in my words, so the real wording may differ.

## Problem

Items arrive one at a time from a stream. You do not know how many items will come, you see each item once, and you cannot go back.

Keep `k` items so that the sample is uniform. If `n` items have arrived and `n >= k`, every set of `k` of those `n` items must be equally likely to be the one you hold. This must be true after every item, because the stream can stop at any moment. If fewer than `k` items have arrived, hold all of them.

Use `O(k)` memory. Then prove that the sample is uniform.

Write these two names for the base problem:

- `sample_stream(stream, k, rng=None)` reads an iterable to its end and returns the sample as a list.
- `StreamSampler(k, rng=None)` has `add(item)`, `sample()` and the property `seen`, so a caller can ask for the sample at any time.

## Examples

The source shows no examples. All of these are mine:

| Stream | k | Result |
|---|---|---|
| `a b c d` | 2 | each of the 6 pairs has probability 1/6 |
| `x y z` | 1 | each item has probability 1/3 |
| `10 20` | 3 | both items, with certainty |
| `5 5 5 5` | 3 | `[5, 5, 5]`, because equal values at different positions are different items |
| empty | 3 | `[]` |

## Constraints

The source gives no limits. This entry uses these:

- `k >= 1`, and `k` fits in memory.
- The stream length `n` is unknown and can be far larger than memory.
- One pass is allowed, and memory is `O(k)` items plus a counter.

## Variants

The source lists no variants. These are mine, and each one has code and tests:

1. **Two streams:** Two machines each hold a uniform sample of their own stream, and each knows how many items it saw. Write `merge_samples(sample_a, seen_a, sample_b, seen_b, k, rng=None)`, which returns a uniform sample of both streams together.
2. **Few random numbers:** Random numbers are now expensive. Write `sample_stream_fewer_draws(stream, k, rng=None)`, which returns the same kind of sample. On a long stream it must draw far fewer random numbers than there are items.
3. **Weights:** Each stream entry is a pair `(item, weight)`. Write `sample_weighted_stream(stream, k, rng=None)`. The result must follow the law of `k` draws without replacement, where each draw picks a remaining item with probability equal to its share of the remaining weight. For weights `1, 1, 2` on items `a, b, c` and `k = 2`, the pairs `ab`, `ac` and `bc` have probabilities 1/6, 5/12 and 5/12.

## Follow-ups

The source lists no follow-ups. These are mine:

1. Prove that every set of `k` items is equally likely. Why is it not enough to show that each item is kept with probability `k / n`?
2. How would you test a function whose output is random?
3. How would you sample with replacement from the stream?
4. How would you keep a uniform sample of only the last `W` items?
5. A training pipeline shuffles data with a fixed-size buffer. Is that the same thing as this sample?
6. The stream has many shards, and a job may restart. What must you save, and how do you make the run repeatable?

## Assumptions

- **Uniform:** The law covers whole sets of positions. The order of the returned list carries no meaning and is not promised to be random.
- **Equal values:** Items are told apart by position, so equal values can appear together in the sample. Items need not be hashable or comparable.
- **Short stream:** When `n <= k`, the sample holds all `n` items. The case `n = k` also returns every item.
- **Bad k:** A `k` below 1, a boolean, or a value that is not an integer raises `ValueError`.
- **Returned list:** `sample()` returns a new list, so a caller who edits it does not change the sampler.
- **Randomness:** `rng` is a `random.Random`. If it is `None`, the code creates a new one. The generator is treated as ideal in the proofs.
- **Merge input:** Each input sample must hold exactly `min(k, seen)` items, and each count must be an integer that is at least 0. Anything else raises `ValueError`. The two streams share no positions and their random choices are independent.
- **Weights:** A weight of 0 is legal, and that item is never returned. A weight that is negative, infinite, NaN, a boolean, or not an `int` or a `float` raises `ValueError`. If fewer than `k` items have a positive weight, the result holds all of those.
