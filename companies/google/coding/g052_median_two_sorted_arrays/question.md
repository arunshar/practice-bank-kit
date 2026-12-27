# g052: Median of Two Sorted Arrays (LC 4) with a many-array follow-up

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE (also useful for Research Scientist and Engineer coding rounds) | level L5 | round tech screen, R1 coding | reported Oct 2026 (last asked Oct 2026) | mentions 1

**Source note:** This entry comes from a reported Google interview (Oct 2026). The report gives the question names and the interviewer's redirect, but it gives no worked examples. The examples below are ones written for this bank.

## Problem

You receive two arrays of numbers, and each one is already sorted in non-decreasing order. Treat all of their elements as one combined collection and return its median.

When the combined length is odd, the median is the middle element in sorted order. When it is even, the median is the average of the two middle elements. The interviewer expects a solution that uses the fact that both inputs are sorted. A full merge works, but it is the warm-up answer.

In the reported round, the candidate first reached for the streaming two-heap method (LC 295). The interviewer stopped that path because the inputs are static and sorted, and that structure should drive the solution.

## Examples

**Odd total:** With a = [1, 3] and b = [2], the combined order is [1, 2, 3], so the median is 2.0.

**Even total:** With a = [1, 2] and b = [3, 4], the combined order is [1, 2, 3, 4], so the median is (2 + 3) / 2 = 2.5.

**One side empty:** With a = [] and b = [5], the median is 5.0.

**Duplicates across arrays:** With a = [1, 1] and b = [1, 1], the median is 1.0.

**Disjoint ranges:** With a = [1, 2, 3] and b = [10, 11, 12, 13], the combined length is 7, so the median is the 4th element, which is 10.0.

**Many arrays (follow-up):** With arrays [[1, 4, 7], [2, 5], [3, 6, 8, 9]], the combined order is [1, 2, 3, 4, 5, 6, 7, 8, 9], so the median is 5.0.

## Variants

**Base:** Return the median of two sorted arrays in $O(\log \min(m, n))$ time.

**Kth smallest of two arrays:** Return the k-th smallest element (1-indexed) of the union of two sorted arrays. The median is a special case, and many interviewers ask this version directly.

**Many sorted arrays:** The input becomes a list of k sorted arrays, which is the same setting as LC 23 (Merge k Sorted Lists). Return the median of all elements.

## Follow-ups

**Follow-up 1:** Generalize from two arrays to k sorted arrays. Compare a min-heap merge, a divide-and-conquer merge, and a binary search on the answer value, and say which wins as k grows.

**Follow-up 2:** Explain why the streaming two-heap method (LC 295) is the wrong tool here, and say when it would be the right tool.

**Follow-up 3:** Explain how the answer changes when the values are floats instead of integers, since a binary search on the value range then needs a different stopping rule.

## Assumptions

**Assumptions:**

1. Both arrays are sorted in non-decreasing order, and duplicates are allowed within and across arrays.
2. Either array may be empty, but the combined length is at least 1. A combined length of 0 raises a ValueError.
3. The function returns a float, including when the median is a single element.
4. Elements are integers or floats that fit in normal Python numbers. For the value-range binary search in the many-array variant, elements are integers.
5. The k-th smallest variant uses a 1-indexed k with 1 <= k <= m + n.
6. The inputs are not modified, and they fit in memory.
