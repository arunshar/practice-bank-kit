# s005: Top-K selection in three forms: keep in order, rank stores, return the largest

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | difficulty easy | roles MLE, SWE | level not stated | round Microsoft AI phone screen, 45 minutes | reported May 2026 (two reports) and Aug 2026 | mentions 3

**Source:** reported Microsoft interviews (May 2026 and Aug 2026). The source gives the input and output of each form in one or two lines. It gives no examples, no limits and no function names. One output line was incomplete in the source, but the heading of that form confirms the order rule.

This is a warm-up that comes back often. The behavioral talk comes first, and the coding part then gets about 10 to 20 minutes. You write your own test cases. The source says that careful tie handling and a stated cost count as much as working code.

## Problem

An interview uses one of three forms. Each form picks the `k` best items from a list under a simple ranking rule. Prepare all three.

**Form 1, keep in order:** You receive a list of integers `nums` and an integer `k`. Keep only the `k` largest values and drop the rest. The values that stay must appear in the same order as in `nums`. Write `keep_k_largest(nums, k)`.

**Form 2, rank stores:** You receive a list of business candidates. Each one has a `score`, a `distance` and a flag `is_open`. Return the best `k` candidates, ordered by score from high to low. When two scores are equal, the smaller distance comes first. Write `rank_stores(stores, k, open_rule="filter")`, where each store is a `Store(score, distance, is_open)`. The prompt lists the open flag but does not always say what it does, so `open_rule` names the three readings:

- `"filter"` removes closed stores before the ranking.
- `"ignore"` ranks every store and does not look at the flag.
- `"tiebreak"` ranks every store, and an open store comes before a closed one when score and distance are both equal.

**Form 3, return the largest:** You receive `nums` and `k`. Return the `k` largest values. Write `top_k_largest(nums, k)`, which returns them from largest to smallest.

The prompts leave several rules open on purpose. Ask about them before you write code. The Assumptions section holds the choices that the tests use.

## Examples

The source shows no examples, so all of these are mine.

| Call | Result |
|---|---|
| `keep_k_largest([3, 1, 5, 2, 4], 3)` | `[3, 5, 4]` |
| `keep_k_largest([4, 7, 4, 9, 4], 3)` | `[4, 7, 9]` |
| `keep_k_largest([2, 1], 5)` | `[2, 1]` |
| `top_k_largest([3, 2, 1, 5, 6, 4], 3)` | `[6, 5, 4]` |
| `top_k_largest([5, 1, 5, 3], 2)` | `[5, 5]` |
| `top_k_largest([7, 7], 0)` | `[]` |
| `top_k_largest([1, 2], -1)` | `ValueError` |

For the store form, use these four candidates.

| Name | `score` | `distance` | `is_open` |
|---|---|---|---|
| A | 4.5 | 2.0 | true |
| B | 4.8 | 9.0 | true |
| C | 4.5 | 1.0 | true |
| D | 4.9 | 0.5 | false |

With `k = 2`, the rule `"filter"` returns B, C. The rule `"ignore"` returns D, B.

## Constraints

- The source states no limits. The tests go up to 200000 values.
- `k` is an integer that is at least 0, and it may be larger than the list.
- Values may repeat, and they may be negative.
- Aim for better than a full sort when `k` is much smaller than `n`, and state the cost of what you write.

## Variants

The source describes the three forms above. The first two variants below settle the tie and duplicate questions in the other direction. The last two ask for the second method that the source tells you to prepare.

1. **Keep every tie at the cutoff:** Write `keep_k_largest_with_ties(nums, k)`. It keeps each value that is at least as large as the k-th largest value, in the original order. The result may hold more than `k` values. For `[4, 7, 4, 9, 4]` and `k = 3`, the result is `[4, 7, 4, 9, 4]`.
2. **Different values only:** Write `top_k_distinct(nums, k)`. It returns the `k` largest different values, from largest to smallest. For `[5, 1, 5, 3]` and `k = 2`, the result is `[5, 3]`.
3. **Keep in order, tighter time:** Write `keep_k_largest_tighter(nums, k)`. It has the contract of `keep_k_largest`, and its expected time must be $O(n)$ for every `k`. It may use $O(n)$ extra space.
4. **Return the largest, tighter time:** Write `top_k_largest_tighter(nums, k)`. It has the contract of `top_k_largest`, uses $O(k)$ extra space, and its expected time must be better than $O(n \log k)$ when `k` is large.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. You now have two methods for the keep-in-order form. When is each one the better choice?
2. The values arrive as a stream and you do not know `n`. Which forms still work?
3. The order of the store ranking changes from request to request. How do you keep the code clean?
4. The stores are spread over many machines. How do you find the global best `k`?
5. Which test cases would you write first?

## Assumptions

- **Tie at the cutoff, form 1:** The result holds exactly `min(k, n)` values. When equal values compete for the last places, the ones that appear earlier in `nums` stay. Variant 1 has the other rule.
- **Duplicates, form 3:** Equal values take separate places. Variant 2 has the other rule.
- **Output order, form 3:** The result goes from largest to smallest.
- **Range of k:** `k` must be a plain integer that is at least 0. A negative `k`, a float, `True` or `False` raises `ValueError`. When `k` is larger than the number of available items, the result holds all of them. The store form needs this rule, because the caller does not know how many stores are open.
- **Open flag:** The default is `"filter"`, because a closed store is rarely a useful answer to a person who wants to visit now. Any other text than the three rules raises `ValueError`.
- **Full ties between stores:** When every compared field is equal, the store that comes earlier in the input is ranked first. The same rule decides who stays at the cutoff. Under `"ignore"`, the flag is not a compared field.
- **Store fields:** Scores and distances may be integers or floats. A NaN in either one raises `ValueError`, and so does a negative distance or a flag that is not a boolean. This check covers every store, even a closed one that is removed later.
- **Input safety:** No function changes the caller's list.
