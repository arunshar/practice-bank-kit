# g061: Random Pick with Weight (LC 528)

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE (useful for Research Engineer prep) | level L5 | round onsite coding, second half of a round that opened with a code-reading task | reported Oct 2026 (a reported Google interview, Oct 2026) | mentions 1

## Problem

You receive a list `w` of positive integer weights, one weight per index. Build an object that answers repeated requests for a random index. Each request must return index `i` with probability `w[i] / sum(w)`. Indices are zero-based, and every request is an independent fresh draw.

The practice version calls the class `WeightedPicker(w)` and the sampling method `pickIndex()`. Because random output is hard to grade, the practice version also asks for a deterministic method `locate(target)`. It returns the smallest index `i` whose running total `w[0] + ... + w[i]` is at least `target`, for any integer `target` from 1 to `sum(w)`. The grader sends a JSON object with `w` and a list `targets`, and it expects the list of matching indices back. The grader adds `locate` only for testing, so you must still implement `pickIndex()`.

## Examples

- `w = [1, 3]`: index 0 comes back with probability 1/4 and index 1 with probability 3/4.
- Input `{"w": [1, 3], "targets": [1, 2, 3, 4]}` gives output `[0, 1, 1, 1]`.
- With `w = [1, 3]`, one million calls should return index 1 about 75% of the time.

## Constraints

- `1 <= len(w) <= 10000`
- `1 <= w[i] <= 100000`
- At most 10000 calls to `pickIndex()` or `locate()` in total.

## Variants

- **Variant A, one-based targets:** Draw an integer target uniformly from `[1, total]` and find the first index whose prefix sum is `>= target`. This is the base convention.
- **Variant B, zero-based targets:** Draw an integer target uniformly from `[0, total)` and find the first index whose prefix sum is strictly `> target`. The interviewer may ask you to code both conventions and explain why mixing them skews the ends.
- **Variant C, deterministic `locate(target)`:** Return the index for a given target, which makes the sampler testable.

## Follow-ups

1. The weights change between picks (point updates). How do you keep picks fast?
2. Picks vastly outnumber builds. Can a pick run in $O(1)$?
3. The weights are floating-point numbers. What changes?
4. How do you test a randomized function?
5. Sample `k` distinct indices without replacement, weighted by `w`.
6. The weights arrive as a stream and you need one weighted sample at the end with $O(1)$ memory.

## Assumptions:

- Every weight is a positive integer, so every index has a nonzero chance and prefix sums are strictly increasing.
- `w` is never empty. The code still raises `ValueError` on an empty list so misuse fails loudly.
- `locate` receives an integer target in `[1, total]`. A target outside that range raises `ValueError`.
- The picker may take an optional seeded `random.Random` so tests are reproducible.
- Python integers do not overflow, so the total up to $10^9$ needs no special care. In Java or C++ the total still fits in a 64-bit integer.
- For follow-up 5, "without replacement" means each draw removes the chosen index and renormalizes the rest.
