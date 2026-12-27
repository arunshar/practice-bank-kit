# l041: K smallest products from two sorted arrays

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** Senior | **Round:** onsite, live algorithm round (round 2 of 5) | **Reported month:** Sep 2026 | **Mentions:** 1 (one report, also listed in a trends report)

**Source:** a reported LinkedIn interview (Sep 2026). Only a short summary was available. It gives the task in one sentence and the order in which the interviewer asked for solutions. It gives no examples, no limits, no function signature and no rule for negative values. Everything beyond that summary is my completion.

## Problem

You receive two arrays of numbers, `first` and `second`. Each one is already sorted from small to large. You also receive an integer `k`.

A product comes from one element of `first` multiplied by one element of `second`. Return the `k` smallest products.

Write `k_smallest_products(first, second, k)`. In this base version no value is negative. The result is in ascending order, and every index pair counts separately, so equal products may repeat.

The interviewer first wants a simple version that is correct. Write it as `k_smallest_products_simple(first, second, k)`.

## Examples

The source shows no examples, so all of these are mine.

```text
1. first = [1, 3, 5], second = [2, 4, 6], k = 4  ->  [2, 4, 6, 6]
2. first = [1, 1, 2], second = [1, 2, 3], k = 5  ->  [1, 1, 2, 2, 2]
3. first = [0, 2], second = [3, 5, 7], k = 4     ->  [0, 0, 0, 6]
4. first = [2, 3], second = [4], k = 10          ->  [8, 12]
```

- In example 1 the product 6 appears twice, as 1 * 6 and as 3 * 2.
- In example 2 the two equal values in `first` are different elements, so each one forms its own products.
- In example 4 there are only two pairs, so the result holds both of them.

## Constraints

The source gives no limits. These are mine:

- Each array holds between 0 and $10^5$ integers with absolute value up to $10^9$.
- `k` is an integer and is at least 0. In the list versions, `k` is at most about $10^5$ in practice.
- When `k` is small, the improved base version should read only a small part of each array.

## Variants

The source shows no variants. The first one settles the point that the source leaves open. The second one is a common related form, and a keyword in the trends report hints at it.

1. **Negative values allowed (mine):** Implement `k_smallest_products_signed(first, second, k)`. The values may be negative, zero or positive. For example, `[-3, 1]` and `[-2, 4]` with `k = 3` give `[-12, -2, 4]`.
2. **Only the kth product (mine):** Implement `kth_smallest_product(first, second, k)`. It returns one number, the product at position `k` counted from 1. The values may be negative, and `k` may be as large as $10^{10}$, so you cannot list the products. For the arrays above and `k = 3`, the answer is `4`.

## Follow-ups

1. Give a brute force solution first, and then improve it. (From the source. The source also names the data structure for the improvement, and solution.md repeats it.)
2. What breaks in your improved solution when values can be negative? (mine)
3. What changes when `k` is close to the total number of pairs? (mine)
4. What changes when the caller wants the index pairs, or only distinct products? (mine)
5. Can you do better when the `k` products may come back in any order? (mine)
6. What changes when there are more than two arrays? (mine)

## Assumptions

- The base version accepts only values that are at least 0. A negative value raises `ValueError`. The arrays are sorted, so checking the first value of each array is enough.
- The simple version accepts negative values too.
- Every index pair counts once. Equal products from different pairs all count, and their order does not matter, because the result holds only the products.
- The result is in ascending order. The source does not say whether order matters.
- If `k` is larger than the number of pairs, the list versions return all the products. If `k` is 0 or an array is empty, they return `[]`.
- `kth_smallest_product` needs `k` from 1 to the number of pairs. Any other `k` raises `ValueError`, so an empty array raises it for every `k`.
- A negative `k`, a `k` that is not an integer, and `True` raise `ValueError` in all four functions.
- The values are integers. The caller guarantees the sorted order, and the code does not check it, because a check would read both arrays in full.
- The inputs do not change.
