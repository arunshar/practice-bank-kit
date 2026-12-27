# l002: Weighted sampling from a discrete distribution (biased die)

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** MLE, SWE, RS | **Level:** Staff AI Engineer in one report, otherwise untagged | **Round:** phone screen and onsite coding (including the data coding round), listed as 60 minutes | **Reported month:** Oct 2026 | **Mentions:** 7

**Source:** a reported LinkedIn interview (Oct 2026).

## Problem

You get a list `probs` of N numbers. Entry `i` is the probability of category `i`, for example one face of an unfair die. Build an object that can be asked for a random category many times.

- The setup may read the whole list.
- Each request returns one category, and category `i` must come up with probability `probs[i]`.
- Each request should take $O(\log N)$ time.
- Requests are independent of each other.

The source describes two interfaces for the same task, and they differ in how they number the categories.

- `Sampler(probs)` has `sample()`, which returns an index from 0 to N - 1.
- `WeightedDie(probabilities)` has `roll()`, which returns a face from 1 to N.

Both classes also have `pick(u)`, which takes the uniform draw `u` as an argument, so a test can check the result without randomness. The interval of category 0 starts at 0, and the other intervals follow it in index order. Each interval includes its left end and excludes its right end. In this bank both constructors also accept an optional `rng`, which is a `random.Random` object.

The source gives a program form as well. `faces_for_draws(text)` reads a JSON object with `probabilities` and `draws`, and it returns a JSON array with the face for each draw.

In one onsite report this question shared the hour with a second problem about merging overlapping intervals (l052), so speed matters.

## Examples

These two examples come from the source.

| Input | Draw | Result |
| --- | --- | --- |
| `probs = [0.1, 0.2, 0.3, 0.4]` | `u = 0.55` | index `2` |
| `{"probabilities": [0.25, 0.5, 0.25], "draws": [0.0, 0.25, 0.74, 0.75]}` | as listed | faces `[1, 2, 2, 3]` |

These examples were added for this bank.

| Input | Draw | Result |
| --- | --- | --- |
| `probs = [0.0, 0.0, 0.5, 0.0, 0.5, 0.0]` | `0.0`, `0.49`, `0.5` | indices `2`, `2`, `4` |
| `probs = [1.0]` | any valid draw | index `0` |
| `probs = [0.5, 0.6]` | none | `ValueError` |

## Constraints

The candidate who reported the question gave no limits. The source page added these rules so that the problem can be run.

- $1 \le N \le 100000$, and there are up to 100000 requests. A request must not read the whole list again.
- Each probability is a finite, nonnegative number.
- The sum may differ from 1 by at most `1e-9`. A list inside this tolerance is rescaled so that its sum is 1.
- An invalid list raises `ValueError`.
- A draw satisfies `0 <= u < 1`.
- A category with probability 0 is never returned.

## Variants

The source names the first three variants. Its preparation notes mention the exponential and Gaussian draws. The integer version was added for this bank, after a source remark about exact sampling.

1. **Logits:** The input is a list of logits, and the probabilities are their softmax. Write `probabilities_from_logits(logits)`.
2. **Ranker weights:** The input is a list of nonnegative weights from a recommender or ranker, with any positive sum. Write `WeightSampler(weights)` with `pick(u)` and `sample()`.
3. **Multinomial counts:** The input is a multinomial parameter vector, and a later calibration step needs the simulated draws. Write `draw_counts(probs, num_draws)`, which returns the count of each index.
4. **Exact integer weights:** Index `i` owns `weights[i]` consecutive tickets, numbered from 0 in index order. Write `IntegerWeightSampler(weights)` with `pick(ticket)` and `sample()`. No rounding is allowed.
5. **Other continuous draws:** Write `exponential_from_uniform(u, rate)`, which returns the `x` with $P(X \le x) = u$. Write `gaussian_pair()`, which returns two independent standard normal draws.

## Follow-ups

The first four titles come from the source, but the panels were closed, so only the titles were visible. The page summary names the fifth one. The sixth comes from the onsite report. The function names are choices made for this bank.

1. **Sum other than 1:** The probabilities do not sum to 1. What do you do, and when do you refuse the input?
2. **Huge and concentrated:** The list is very long, but a few values hold most of the probability. What changes in speed and in accuracy? Write `RepeatedDrawSampler(weights)` for the case where draws far outnumber setups, so that the time of one `sample()` no longer grows with N. Its method `probability_of(index)` returns the probability that the stored state gives to an index, so a test can check it.
3. **Circle:** Sample a point uniformly from the area of a circle. Write `point_in_disk(radius)`, which returns `(x, y)`.
4. **Streaming weights:** The weights arrive as a stream. This title has two readings, and the bank covers both.
   - Items arrive one at a time, and their number is unknown. Write `StreamPicker()` with `add(item, weight)` and `current()`. The held item must be a correct weighted choice among all items so far, with constant memory.
   - The weights change between draws. Write `AdjustableSampler(weights)` with `set_weight(index, weight)`, `pick(u)` and `sample()`.
5. **Rejection sampling:** What does it cost here? Write `rejection_sample(weights)`, which returns `(index, proposals used)`. Write `expected_rejection_proposals(weights)`, which returns the mean number of proposals per accepted draw. A proposal is a uniform index, and it is accepted with probability `weight / largest weight`.
6. **Corner cases:** Which ones does your code handle? The interviewer asked about corner cases, but the report does not list them.

## Assumptions

- **Numbering:** `Sampler` and every later class use indices from 0, and only `WeightedDie` and `faces_for_draws` use faces from 1. The source shows both, so confirm this first.
- **Boundary rule:** A draw that equals a stored boundary belongs to the category on its right. The stored boundary is a float, so it can differ from the decimal value by a rounding error.
- **Zero length:** A category with probability 0 has an empty interval and is never returned, also at the start or the end of the list and for `u = 0`.
- **Invalid numbers:** Negative numbers, NaN, infinity, text, `None` and booleans raise `ValueError`. An integer too large for a float also raises it.
- **Invalid draws:** `u < 0`, `u >= 1`, NaN and non-numbers raise `ValueError`.
- **Empty input:** An empty list raises `ValueError`.
- **Strict and loose sums:** `Sampler`, `WeightedDie` and `draw_counts` apply the `1e-9` tolerance. The classes that take `weights` accept any positive sum. A list of zeros raises `ValueError`, except in `AdjustableSampler`, where `pick` and `sample` raise it until some weight is positive.
- **Overflow:** `WeightSampler`, `RepeatedDrawSampler` and the rejection functions accept finite weights whose float sum overflows. `StreamPicker` and `AdjustableSampler` raise `ValueError` for such a total and keep their old state.
- **Logits:** Negative infinity marks a blocked category and gives probability 0. NaN, positive infinity and a list with only negative infinity raise `ValueError`.
- **Indices and tickets:** `set_weight`, `probability_of` and `IntegerWeightSampler.pick` raise `ValueError` for a negative, too large, boolean or non-integer argument.
- **Counts:** `num_draws` is an integer of at least 0, and 0 gives a list of zeros.
- **Streams:** An item with weight 0 is accepted and never held. `current()` raises `ValueError` until an item with a positive weight has arrived.
- **Disk:** The disk is centered at the origin. Radius 0 returns the origin, and a negative or non-finite radius raises `ValueError`.
- **Exponential:** `rate` must be finite and positive, and `u = 0` returns 0.
- **Limits:** The limit on N describes the test sizes, and the code does not reject a longer list.
- **Copies:** A change to the input list after the setup has no effect on the sampler.
