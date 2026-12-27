# e011: Uniform random sample from a stream, with an empirical check

**Kind:** coding | **Topic:** probability and statistics | **Roles:** SWE, MLE, DS | **Level:** not stated | **Round:** not stated | **Difficulty:** medium (my estimate) | **Reported month:** not shown | **Mentions:** 1

**Source:** a reported Perplexity interview (month not shown). Only a title, topic tags and a two-line summary were available, and the last sentence of the summary was cut off. The task below follows that summary, and the details are the standard form in my words. Part 1 and the three variants are reused from my earlier answer to the same sampling question. Part 2 is new.

## Problem

**Part 1, the sampler:** Items arrive one at a time from a stream. You do not know how many items will come, you see each item once, and you cannot go back.

Keep `k` items so that the sample is uniform. If `n` items have arrived and `n >= k`, every set of `k` of those `n` items must be equally likely to be the one you hold. This must be true after every item, because the stream can stop at any moment. If fewer than `k` items have arrived, hold all of them.

Use `O(k)` memory and one pass.

**Part 2, the check:** Write a simulation that runs a sampler many times and decides whether the selected items are close to uniformly distributed. It must accept a correct sampler and reject a biased one.

Write these names for the base problem:

- `sample_stream(stream, k, rng=None)` reads an iterable to its end and returns the sample as a list.
- `StreamSampler(k, rng=None)` has `add(item)`, `sample()` and the property `seen`, so a caller can ask for the sample at any time.
- `check_uniformity(sampler, n, k, trials, rng=None, alpha=0.001, by="item")` calls `sampler(stream, k, rng)` once per trial. Each stream is a fresh one-pass iterator over the positions `0` to `n - 1`. It returns a `UniformityReport`.
- `UniformityReport` has the fields `counts`, `expected`, `largest_gap`, `p_value` and `passed`. The field `counts` maps each outcome to how often it occurred. The field `expected` is the average count of an outcome under a uniform sampler. The field `largest_gap` is the largest `abs(count - expected) / expected`. The field `p_value` is the approximate chance that a uniform sampler gives counts at least this uneven, and `passed` says whether `p_value >= alpha`.

With `by="item"`, an outcome is one position. With `by="set"`, an outcome is one whole sample, written as a sorted tuple of positions.

## Examples

The source shows no examples. All of these are mine:

| Stream | k | Result |
|---|---|---|
| `a b c d` | 2 | each of the 6 pairs has probability 1/6 |
| `x y z` | 1 | each item has probability 1/3 |
| `10 20` | 3 | both items, with certainty |
| `5 5 5 5` | 3 | `[5, 5, 5]`, because equal values at different positions are different items |
| empty | 3 | `[]` |

These two examples for the check are also mine. Both use `n = 4`, `k = 2` and 6000 trials:

| Sampler | `by` | `expected` | `passed` |
|---|---|---|---|
| returns positions 0 and 1 in every trial | `"item"` | 3000 | `False`, with counts 6000, 6000, 0, 0 |
| cycles through the 6 pairs in turn | `"set"` | 1000 | `True`, with every count equal to 1000 |

## Constraints

The source gives no limits. This entry uses these:

- `k >= 1`, and `k` fits in memory.
- The stream length `n` is unknown and can be far larger than memory.
- One pass is allowed, and memory is `O(k)` items plus a counter.
- The check runs on a small `n`, so it may use memory that grows with the number of outcomes.

## Variants

The source lists no variants. These are mine, and each one has code and tests:

1. **Two streams:** Two machines each hold a uniform sample of their own stream, and each knows how many items it saw. Write `merge_samples(sample_a, seen_a, sample_b, seen_b, k, rng=None)`, which returns a uniform sample of both streams together.
2. **Few random numbers:** Random numbers are now expensive. Write `sample_stream_fewer_draws(stream, k, rng=None)`, which returns the same kind of sample. On a long stream it must draw far fewer random numbers than there are items.
3. **Weights:** Each stream entry is a pair `(item, weight)`. Write `sample_weighted_stream(stream, k, rng=None)`. The result must follow the law of `k` draws without replacement, where each draw picks a remaining item with probability equal to its share of the remaining weight. For weights `1, 1, 2` on items `a, b, c` and `k = 2`, the pairs `ab`, `ac` and `bc` have probabilities 1/6, 5/12 and 5/12.

## Follow-ups

The source reports one follow-up, and its sentence was cut off:

1. Show with repeated trials that your sampler is correct.

The rest are mine:

2. How many trials do you need, and how do you choose the tolerance?
3. Prove that every set of `k` items is equally likely. Why is it not enough to show that each item is kept with probability `k / n`?
4. How would you put these checks in an automated test suite without random failures?
5. How would you sample with replacement from the stream?
6. How would you keep a uniform sample of only the last `W` items?
7. A training pipeline shuffles data with a fixed-size buffer. Is that the same thing as this sample?
8. The stream has many shards, and a job may restart. What must you save, and how do you make the run repeatable?

## Assumptions

- **Uniform:** The law covers whole sets of positions. The order of the returned list carries no meaning and is not promised to be random.
- **Equal values:** Items are told apart by position, so equal values can appear together in the sample. Items need not be hashable or comparable.
- **Short stream:** When `n <= k`, the sample holds all `n` items. The case `n = k` also returns every item.
- **Bad k:** A `k` below 1, a boolean, or a value that is not an integer raises `ValueError`.
- **Returned list:** `sample()` returns a new list, so a caller who edits it does not change the sampler.
- **Randomness:** `rng` is a `random.Random`. If it is `None`, the code creates a new one. The generator is treated as ideal in the proofs.
- **Merge input:** Each input sample must hold exactly `min(k, seen)` items, and each count must be an integer that is at least 0. Anything else raises `ValueError`. The two streams share no positions and their random choices are independent.
- **Weights:** A weight of 0 is legal, and that item is never returned. A weight that is negative, infinite, NaN, a boolean, or not an `int` or a `float` raises `ValueError`. If fewer than `k` items have a positive weight, the result holds all of those.
- **Close to uniform:** The source gives no test and no tolerance. I choose a false alarm rate `alpha`, which is 0.001 by default. The check passes when `p_value >= alpha`, so equality passes.
- **Accuracy of `p_value`:** A large-sample approximation is good enough. It must still be close to the true chance for every `k`, and not only for `k = 1`.
- **Too few trials:** If `k < n`, every outcome must be expected to occur at least 5 times, and to be absent from at least 5 trials. Exactly 5 is allowed. Fewer raises `ValueError`.
- **Certain outcomes:** If `k >= n`, a valid sampler returns everything in every trial. The report then has `p_value` 1.0 and passes, for any number of trials.
- **Invalid samples:** The check raises `ValueError` if a sample has the wrong size, repeats a position, or holds something that is not an integer position from `0` to `n - 1`. That is a broken sampler, and no statistics are needed.
- **Bad check arguments:** `n` and `trials` must be integers that are at least 1, and booleans are rejected. `alpha` must be a float strictly between 0 and 1, and `by` must be `"item"` or `"set"`. Anything else raises `ValueError`.
