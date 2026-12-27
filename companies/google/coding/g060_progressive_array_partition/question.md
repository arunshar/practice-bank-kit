# g060: Progressive array partitioning (distinct group sizes, then consecutive straights)

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not stated | round phone screen, 45 minutes | reported Aug 2026 (last asked Aug 2026) | mentions 1

**Source note:** This is a reported Google interview (Aug 2026). The report tags it Medium, with array, hash map and sorting tags. The interviewer revealed the second stage only after the candidate finished the first stage.

## Problem

You get an array of integers. The question comes in two stages, and the second stage changes the grouping rule. Write the first stage so that its data model adapts easily to a new rule.

**Stage 1:** Put every copy of the same integer into one group, so the array splits into one group per distinct value. The split is valid only when every group has a different size. Return true when the array meets this rule and false otherwise.

**Stage 2:** The rule changes. Now split the array into groups where each group is a straight. A straight is a run of consecutive integers such as 4, 5, 6. Every array element must land in exactly one group. Return true when such a split exists and false otherwise.

The report left one point open. It never said how long a straight must be, but the negative example only makes sense with some length rule. Asking about this length rule is part of the expected clarification.

## Examples

| Stage | Input | Output | Reason |
|---|---|---|---|
| 1 | [1,2,3,4,2,3,3,4,4,4] | true | The values 1, 2, 3 and 4 appear 1, 2, 3 and 4 times, so all group sizes differ. |
| 1 | [1,2,3] | false | Each value appears once, so three groups share size 1. |
| 2 | [1,2,2,3,3,4,4,5,5,6] | true | With k = 5 the groups are [1,2,3,4,5] and [2,3,4,5,6]. With k = 2 the groups are [1,2], [2,3], [3,4], [4,5], [5,6]. |
| 2 | [4,5,6,7,7,8,9] | false | The array has 7 elements. Equal-length groups of length at least 2 would need length 7, and the duplicate 7 blocks a single run of length 7. |

## Variants

1. **Stage 2 with a given length k:** Every straight has exactly k elements, and k is an input. This matches the hand-of-straights style of the question.
2. **Stage 2 with a free common length:** Every straight has the same length, the length is at least 2, and you may choose it. Return whether some length works. This version needs no extra input and reproduces both reported Stage 2 examples.
3. **Stage 2 with a minimum length:** Straights may have different lengths, but each straight must have at least m elements (m = 3 is the classic case). Note that this reading returns true on the negative example, because [4,5,6,7] and [7,8,9] work. The interviewer cannot have meant this rule, and the solution file explains why.
4. **Stage 2 that returns the groups:** Return the actual list of straights for the given-k version, or an empty result when no split exists.

## Follow-ups

The report lists no explicit follow-ups. These are the natural next questions for a phone screen of this shape.

1. Why does the greedy choice of always starting a group at the smallest remaining value never fail?
2. What happens when the values are huge or negative, such as values near $10^9$?
3. For Stage 1, what is the smallest number of deletions that makes all group sizes distinct?
4. How would you handle the input as a stream, where elements arrive one at a time?
5. Can Stage 2 with a given k run without sorting the keys?

## Assumptions

**Assumptions:**

1. The input holds Python integers, which may be negative, zero or very large. The code uses a hash map and never indexes an array by value.
2. An empty array is valid in every stage. Stage 1 has no groups, so no two sizes clash, and Stage 2 needs zero straights.
3. Stage 1 counts sizes per distinct value only. The order of elements does not matter.
4. The base Stage 2 takes the straight length k as an input with k at least 1. When k equals 1, every array is valid, and the code accepts that case because the caller chose it.
5. When the interviewer gives no k, the default reading is Variant 2. Every straight shares one length of at least 2, and the solver may pick that length. This is the simplest rule that matches both reported Stage 2 examples.
6. Each element is used exactly once. Duplicates must go into different straights, because a straight cannot hold the same value twice.
7. Stage 2 returns a boolean. Variant 4 returns the groups in ascending order of their first value.
