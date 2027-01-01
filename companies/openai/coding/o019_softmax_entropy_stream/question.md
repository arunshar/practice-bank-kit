# o019: Numerically stable softmax entropy, then streaming

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Roles:** Research scientist, research engineer, machine learning engineer
- **Level:** not stated
- **Round:** technical screen, 60 minutes. The source adds that the style is that of a research scientist onsite.
- **Reported month:** Jul 2026
- **Mentions:** 5 linked discussions. The source says that only one of them describes the question in detail.
- **Difficulty and frequency:** medium and medium
- **Source:** a reported OpenAI interview (Jul 2026)

**What the source gave:** The source gives the task, the four parts in order with their function names, the skeleton of Part 3, the test arrays and Variant 1. The checks for finite and real input, the expected values and Variants 2 to 4 belong to this bank.

## Problem

You get a one-dimensional NumPy array `logits` of shape `(N,)`. Every value is a finite floating-point number, and `N > 0`. Softmax turns the logits into probabilities:

$$p_i = \frac{e^{x_i}}{\sum_j e^{x_j}}$$

The entropy of that distribution is $H = -\sum_i p_i \ln p_i$.

**Sign:** The prompt sometimes shows only $\sum_i p_i \ln p_i$, without the minus sign. That value is the negative entropy. Ask which one the interviewer wants. Here every function returns $H$ by default, and `standard_entropy=False` returns the sum without the minus sign.

Write four versions, in this order:

1. **Direct:** `softmax_entropy(logits)` follows the two formulas with NumPy. It only has to work for moderate logits.
2. **Safe:** `softmax_entropy_safe(logits)` is accurate for any finite logits. It uses a helper `log_softmax_safe(logits)`, which returns $\ln p_i$ for every entry. The helper must return a finite log even when the probability itself rounds to zero.
3. **In blocks:** `compute_entropy_blockwise(logits, block_size=2)` returns the value of Part 1 with only $O(1)$ extra space for a fixed block size. You may not build the full array of probabilities.
4. **In blocks and safe:** `compute_entropy_blockwise_safe(logits, block_size=2)` returns the value of Part 2 with the memory limit of Part 3. It reads the array only once.

The skeleton for Part 3 looks like this:

```python
def compute_entropy_blockwise(logits):
    block_size = 2
    block_nums = logits.shape[0] // block_size
    ...
    return entropy
```

`N` may be odd, and then the count in this skeleton needs care.

## Examples

The source gives the arrays and says that all safe versions must agree on them, with a relative and an absolute tolerance of 1e-12. The expected values are mine, and they are rounded.

| Logits | Entropy | What it checks |
|---|---|---|
| `[1, 2, 3]` | 0.832396 | This is an ordinary case. |
| `[1000, 1001, 999]` | 0.832396 | The logits are large. |
| `[0, -1000, -1001]` | 0 | Two probabilities round to zero. |
| `[5]` | 0 | One logit gives a certain outcome. |
| `[2, -1, 0.5, 7, -3]` | 0.054787 | `N` is odd. |
| `[1e16, 1e16, 1e16]` | 1.098612 | The answer is $\ln 3$. |
| `[1, 2, 3, -1]` | 0.887543 | Parts 1 and 3 must also match here, because the logits are moderate. |

These examples are mine:

| Logits | Entropy | What it checks |
|---|---|---|
| `[0, 0]` | 0.693147 | Two equal logits give $\ln 2$. |
| `[0, ln 3]` | 0.562335 | The probabilities are 1/4 and 3/4. |
| `[0, -40]` | 1.741825e-16 | Variant 4 keeps this tiny value accurate. Parts 2 and 4 only promise the absolute tolerance here. |
| `[-inf, 5, 5]` | 0.693147 | A masked logit adds nothing. Only Variants 2 to 4 accept it. |

For the stream `1, 2, 3` in Variant 2, the entropy after each arrival is `0`, `0.582203` and `0.832396`.

## Constraints

- The logits are finite and `N > 0`. The source states no other limit.
- Finite logits may take any double value, so the distance between two logits may itself overflow. Only then may `log_softmax_safe` return minus infinity for an entry.
- For a fixed block size, Parts 3 and 4 may hold one block and a few numbers.
- The tests use the tolerance of the source for the NumPy functions. For Variants 2 to 4 they use a relative tolerance of 1e-12 on most fixed cases, 1e-11 on random cases and 1e-10 on a rising stream of 100,000 logits.

## Variants

1. **Several reads (from the source):** The interviewer may not need a single read. Then `compute_entropy_blockwise_three_reads(logits, block_size=2)` may read the array more than once, still one block at a time. It returns the value of Part 2.
2. **One logit at a time (the source names the idea, and the class is mine):** `StreamingEntropy` has `update(logit)`, `entropy()` and `count`. The method `entropy()` can be called after any update, and the object does not keep the logits. `running_entropies(logits)` returns the entropy after each arrival.
3. **Merging (mine):** `a.merge(b)` returns a new `StreamingEntropy` for the logits of both `a` and `b`, without changing either one. This is useful when several workers each read part of the stream.
4. **Tiny entropies (mine):** `precise_softmax_entropy(logits)` returns $H$ with a small relative error, even when $H$ is far below $10^{-16}$.

## Follow-ups

1. (From the source) Write the closed form that Part 4 uses on the board, and derive how its state changes when the next block arrives.
2. (From the source) Which numerical failure remains when `exp` no longer overflows?
3. (Mine) How does rounding error behave on a very long stream?
4. (Mine) How would you support a sliding window, or the removal of an old logit?
5. (Mine) What changes when a temperature is applied to the logits?
6. (Mine) How would you do this for a batch of rows on a GPU in float32 or float16?
7. (Mine) What is the gradient of the entropy with respect to each logit?

## Assumptions

- **Unit:** The entropy is in nats, so `log` is the natural logarithm. Divide by $\ln 2$ to get bits.
- **Bad arrays:** The NumPy functions raise `ValueError` when the input is empty, is not one-dimensional, does not hold real numbers, or holds NaN or an infinity. Integers and smaller floats are converted to float64.
- **Block size:** `block_size` is a positive integer, or the function raises `ValueError`. It may be larger than `N`.
- **Direct versions:** Parts 1 and 3 may return NaN for logits that are large or far apart. That is the failure that Parts 2 and 4 repair.
- **Meaning of streaming:** Each arrival is one more class score of the same distribution. It is not a new full vector of logits.
- **Negative infinity:** In Variants 2 to 4 this logit has probability zero and adds nothing, by the convention $0 \ln 0 = 0$. It still increases `count`.
- **NaN and positive infinity:** In Variants 2 to 4 these raise `ValueError`, because no distribution is defined. An integer too large for a float also raises `ValueError`. A rejected logit leaves the stream unchanged.
- **No finite logit:** In Variants 2 to 4, an empty input or one with only negative infinity raises `ValueError`. For a stream, `entropy()` raises the error, and `update(-inf)` is accepted.
- **Running values:** An empty input returns an empty list. A list whose first logit is negative infinity raises `ValueError`.
- **Ties:** Equal logits are separate classes with equal probability, including when they tie for the largest value.
- **One finite logit:** The entropy is exactly 0.
- **Underflow:** When a logit is so far below the largest one that its weight is zero in double precision, it adds nothing. So `[1000, 0]` returns 0.0, although the exact entropy is about $1001\,e^{-1000}$. A weight between about $10^{-323}$ and $10^{-308}$ is stored with fewer digits, so an entropy that rests only on such weights loses relative accuracy.
