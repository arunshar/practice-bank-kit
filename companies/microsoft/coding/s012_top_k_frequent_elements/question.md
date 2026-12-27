# s012: Top K frequent elements

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, RS, MLE, and a Software Engineer screen on Azure Compute | **Level:** research intern in one report, untagged in the other | **Round:** phone screen (video) | **Difficulty:** medium | **Frequency:** low, marked new | **Reported month:** Sep to Oct 2026 | **Mentions:** 2

**Source:** two reported Microsoft interviews (Sep and Oct 2026). Both reports give little more than the name of the problem. The source fills in the limits, the output order and one example from the standard form of the problem, and it says that the report does not confirm them. The answer is reused and adapted from the apple bank (p046).

## Problem

You receive a list of integers `nums` and an integer `k`. Find the `k` different values that occur most often in `nums`.

Write `top_k_frequent(nums, k)`. Return the chosen values in ascending order, so that every input has one expected output. The order only makes checking easier, and it does not change which values are chosen.

The running time must grow more slowly than O(n log n), where n is the length of `nums`.

## Examples

Example 1 comes from the source. Examples 2 to 5 are mine.

| # | nums | k | Result | Note |
|---|---|---|---|---|
| 1 | [1, 1, 1, 2, 2, 3] | 2 | [1, 2] | 1 occurs three times and 2 occurs twice. |
| 2 | [6] | 1 | [6] | The list has one value. |
| 3 | [9, 9, 9, -4, -4, 5] | 2 | [-4, 9] | The result is ordered by value and not by count. |
| 4 | [4, 4, 7, 7] | 2 | [4, 7] | Equal counts are fine when both values are in the answer. |
| 5 | [7, 7, 4, 4] | 1 | [4] | This input breaks the uniqueness promise. Assumption 2 settles it. |

## Constraints

- 1 <= nums.length <= 100000
- -10000 <= nums[i] <= 10000
- k is at least 1 and at most the number of distinct values in `nums`.
- Exactly one set of `k` values is correct.

## Variants

The source asks for variants 1 and 2. I added variants 3 to 6 as likely next steps, because the reports record no variants of the task itself.

1. **Second build:** Write `top_k_frequent_alternative(nums, k)`. It returns the same result as the base function, but it must select the values in a different way. The source advises you to prepare two builds and to compare both with a simple reference.
2. **JSON form:** Write `answer_json(text)`. The text is one JSON object with `nums` and `k`, such as `{"nums": [1, 1, 1, 2, 2, 3], "k": 2}`. The result is JSON text for the array, here `[1, 2]`.
3. **Words:** One report speaks of elements in general and not of integers. Write `top_k_words(words, k)`, which returns the words from the highest count to the lowest.
4. **Growing stream:** Numbers arrive one at a time, and the current answer can be requested at any moment. Write `TopKStream(k)` with `add(num)` and `top_k()`.
5. **Sliding window:** Only the last `window` numbers count. Write `SlidingTopK(k, window)` with `add(num)` and `top_k()`.
6. **Several servers:** Each server holds its own part of the data. Write `top_k_from_servers(server_values, k)`, which returns the exact answer for all parts together. `server_values` holds one list of integers per server.

**Round formats in the reports:**

- **Copilot research intern:** The video interview was almost entirely this exercise. An MLE interviewer gave hints, and there were no research questions.
- **Azure Compute:** One phone screen held this task and a design question about an Azure control plane (s114). Little time was left for the code.

## Follow-ups

Neither report records a follow-up. Questions 1 to 3 come from the preparation notes in the source. Questions 4 to 8 are mine.

1. What are the time and space costs of each build? Does your bound also hold for `k = 1`?
2. Why can one build run in linear time when sorting cannot?
3. How would you test both builds, given that a valid answer may come in any order?
4. Which build would you choose, and when?
5. What do you return when several values tie for the last place?
6. Each server sends only its own top `k`. Is a merge of those lists correct?
7. What changes when the counts do not fit in memory?
8. What changes when the values can be any integers and the output must still be ascending?

## Assumptions

1. The limits, the uniqueness promise and the ascending output follow the standard form. Confirm them with the interviewer.
2. If the uniqueness promise is broken, the smaller value wins a tie for the last place. Example 5 shows this rule.
3. `k` and `window` must be integers of at least 1. Any other value raises `ValueError`, and so do `True` and `False`.
4. The base function and the second build raise `ValueError` when `k` is larger than the number of distinct values. An empty list therefore raises it for every `k`.
5. The base function and the second build raise `ValueError` for any value that is not an integer from -10000 to 10000. A boolean or `1.0` is not accepted. The length limit is not enforced.
6. The JSON form raises `ValueError` for invalid JSON, for a missing key, for a `nums` that is not a list, and for everything that the base function rejects. Extra keys are ignored.
7. Variants 3 to 6 return the highest count first, and a smaller value or word wins a tie. They return everything they have when fewer than `k` distinct values exist, so empty input gives an empty list.
8. Words are compared by Unicode code point, so an uppercase ASCII letter comes before a lowercase one. Two words are equal only when their text matches exactly.
9. Variants 4 to 6 accept any integers, with no range limit.
10. In the sliding window, element number i leaves when element number i + window arrives. A window that is not yet full counts everything seen so far.
