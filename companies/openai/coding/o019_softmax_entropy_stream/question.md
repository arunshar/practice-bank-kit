# o019: Numerically stable softmax entropy, then streaming

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Roles:** Research scientist, research engineer, machine learning engineer
- **Level:** not stated
- **Round:** not stated, 60 minutes
- **Reported month:** not shown
- **Mentions:** 5 linked discussions
- **Difficulty and frequency:** medium and medium
- **Source:** a reported OpenAI interview (month not shown)

**What the source gave:** Only a two-sentence summary and two related problem titles were available. The titles add that the streaming version makes a single pass. The signatures, examples and edge rules below were written for this bank.

## Problem

A model produces a list of real scores called logits, $z_1, \dots, z_n$. Softmax turns them into probabilities:

$$p_i = \frac{e^{z_i}}{\sum_j e^{z_j}}$$

The entropy of that distribution is $H = -\sum_i p_i \ln p_i$.

**Part 1:** Write `softmax_entropy(logits)`, which returns $H$ as a float. The answer must stay accurate when the logits are very large, very negative or very far apart, even though `exp` and `log` can fail on such values.

**Part 2:** The logits now arrive one at a time. Write a class `StreamingEntropy` with these members:

- `update(logit)` accepts the next logit.
- `entropy()` returns the entropy of the softmax over all logits accepted so far. It can be called after any update.
- `count` is the number of logits accepted so far.

The stream is read once, and it may be too long to store.

## Examples

All of these examples are mine, because the source gave none. Values are rounded.

| Logits | Entropy | What it checks |
|---|---|---|
| `[0, 0]` | 0.693147 | Two equal logits give $\ln 2$. |
| `[0, ln 3]` | 0.562335 | The probabilities are 1/4 and 3/4. |
| `[1, 2, 3]` | 0.832396 | This is an ordinary case. |
| `[1000, 1000, 1000]` | 1.098612 | The answer is $\ln 3$. |
| `[-1000, -1000, -1000]` | 1.098612 | The answer is $\ln 3$ again. |
| `[0, -40]` | 1.741825e-16 | A tiny entropy is not rounded to zero. |
| `[-inf, 5, 5]` | 0.693147 | A masked logit adds nothing. |

For the stream `1, 2, 3`, the entropy after each arrival is `0`, `0.582203` and `0.832396`.

## Constraints

- The source states no limits on size or value.
- Finite logits may take any double value, so a difference between two logits may itself overflow.
- The streaming object should not keep the logits it has seen.
- The tests use a relative tolerance of 1e-12 on most fixed cases, 1e-11 on random cases and 1e-10 on a rising stream of 100,000 logits.

## Variants

The source reports no variants. These two are mine:

1. **Running values:** `running_entropies(logits)` returns the entropy after each arrival.
2. **Merging:** `a.merge(b)` returns a new stream object for the logits of both `a` and `b`, without changing either one. This is useful when several workers each read part of the stream.

## Follow-ups

1. (From the source) Make the computation streaming, with logits that arrive one at a time. This is Part 2 above.
2. (Mine) How does rounding error behave on a very long stream?
3. (Mine) How would you support a sliding window, or the removal of an old logit?
4. (Mine) What changes when a temperature is applied to the logits?
5. (Mine) How would you do this for a batch of rows on a GPU in float32 or float16?
6. (Mine) What is the gradient of the entropy with respect to each logit?

## Assumptions

- **Unit:** The entropy is in nats, so `log` is the natural logarithm. Divide by $\ln 2$ to get bits.
- **Meaning of streaming:** Each arrival is one more class score of the same distribution. It is not a new full vector of logits.
- **Negative infinity:** This logit has probability zero and adds nothing, by the convention $0 \ln 0 = 0$. It still increases `count`.
- **NaN and positive infinity:** These raise `ValueError`, because no distribution is defined. An integer too large for a float also raises `ValueError`. A rejected logit leaves the stream unchanged.
- **No finite logit:** An empty input, or one with only negative infinity, raises `ValueError`. For a stream, `entropy()` raises the error, and `update(-inf)` is accepted.
- **Running values:** An empty input returns an empty list. A list whose first logit is negative infinity raises `ValueError`.
- **Ties:** Equal logits are separate classes with equal probability, including when they tie for the largest value.
- **One finite logit:** The entropy is exactly 0.
- **Underflow:** When a logit is so far below the largest one that its weight is zero in double precision, it adds nothing. So `[1000, 0]` returns 0.0, although the exact entropy is about $1001\,e^{-1000}$. A weight between about $10^{-323}$ and $10^{-308}$ is stored with fewer digits, so an entropy that rests only on such weights loses relative accuracy.
