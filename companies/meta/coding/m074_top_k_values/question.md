# m074: Return the k largest values in descending order

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | difficulty medium | roles MLE | level not stated | round ML coding | reported Sep 2026 | mentions 1

**Source:** a reported Meta interview (Sep 2026). A short report names top-k selection as an ML coding topic. A practice statement attached to that report gives the full rules, the limits and one example. That statement may differ from what an interviewer actually said.

## Problem

You receive an integer list `nums` with `n` values and an integer `k`. Return the `k` largest values, ordered from largest to smallest.

Write `top_k_largest(nums, k)`. Two rules limit how you may do it:

- You may not sort the whole list.
- The target is $O(n \log k)$ time and $O(k)$ extra space. The returned list does not count toward the space.

The source also defines a text format. The first line holds `n` and `k`, and the second line holds the `n` values. The output is the `k` values on one line with a space between neighbors, or an empty line when `k` is 0. Write `solve_text(text)`, which takes the whole input and returns the output line without a newline at the end.

## Examples

The first example comes from the source. The others are mine.

| Origin | `nums` | `k` | Result |
|---|---|---|---|
| source | `[3, 2, 1, 5, 6, 4]` | 3 | `[6, 5, 4]` |
| mine | `[5, 1, 5, 3]` | 2 | `[5, 5]` |
| mine | `[-4, -1, -9]` | 2 | `[-1, -4]` |
| mine | `[2, 8, 4]` | 3 | `[8, 4, 2]` |
| mine | `[7, 7]` | 0 | `[]` |
| mine | `[]` | 0 | `[]` |
| mine | `[1, 2]` | 3 | `ValueError` |

The source example in the text format has the input lines `6 3` and `3 2 1 5 6 4`. Its output line is `6 5 4`.

## Constraints

- $0 \le k \le n$
- $0 \le n \le 200000$
- $-10^9 \le nums[i] \le 10^9$
- Values may repeat, and they may be negative.

## Variants

The source shows no variants. It lists two related named problems: the k-th largest element, which is m006 in this bank, and the k most frequent elements. The second one is variant 2 here. The contracts below, and the other variants, are mine.

1. **Positions of the best scores:** Write `top_k_indices(scores, k)`. It returns the positions of the `k` highest scores, best first. For `[0.2, 0.9, 0.9, 0.1]` and `k = 3`, the result is `[1, 2, 0]`.
2. **Most frequent values:** Write `top_k_frequent(nums, k)`. It returns the `k` different values that occur most often, most frequent first. For `[4, 4, 1, 1, 9]` and `k = 2`, the result is `[1, 4]`.
3. **Sorted shards:** Several machines each send a list that is already ordered from largest to smallest. Write `merge_top_k(shards, k)`, which returns the `k` largest values overall. For `[[9, 4], [], [8, 7, 1]]` and `k = 3`, the result is `[9, 8, 7]`.
4. **A tighter time target:** Write `top_k_largest_tighter(nums, k)`. It has the same contract as the base function and still uses $O(k)$ extra space. Its expected time must be better than $O(n \log k)$ when `k` is large.

## Follow-ups

The source shows no follow-ups. These are mine.

1. The values arrive as a stream and you do not know `n`. What changes?
2. What would you do when `k` is close to `n`?
3. The data is spread over many machines. How do you find the global answer, and how much data moves?
4. How would you do this for a batch of model scores in a numerical library?
5. How does the running time depend on the order of the input?

## Assumptions

- **Duplicates:** Equal values take separate places in the result, except in `top_k_frequent`, where each different value appears at most once.
- **Range of k:** `k` must be a plain integer from 0 to the number of available items. Anything else raises `ValueError`, and `True` and `False` do not count as integers. The available items are the values, the positions, the different values or the total over all shards.
- **Input safety:** No function changes the caller's lists.
- **Ties between positions:** `top_k_indices` puts the smaller position first when two scores are equal. The same rule decides which position is kept at the cutoff.
- **Ties between frequencies:** `top_k_frequent` puts the smaller value first when two counts are equal. The same rule applies at the cutoff.
- **Scores:** Scores may be integers or floats. A NaN score raises `ValueError`, because it has no place in an ordering. Infinite scores are allowed.
- **Shards:** `merge_top_k` trusts the promise that each shard is in descending order, and it does not check it. Shards may be empty.
- **Text format:** Any whitespace separates tokens, so an empty list may have an empty or missing second line. Each token must be an optional sign followed by ASCII digits. A missing `n` or `k`, a bad token, a negative `n` or a wrong number of values raises `ValueError`.
- **Limits:** The functions do not reject a list that is longer than 200000 or a value outside the stated range.
