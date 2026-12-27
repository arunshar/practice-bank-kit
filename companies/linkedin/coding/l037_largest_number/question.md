# l037: Largest number from non-negative integers

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE (taken from the question it was paired with, because this entry has no role tag) | **Level:** untagged | **Round:** phone screen, first of two questions in one session | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). Only a short statement was available. It matches LeetCode 179, and it says that any changes made in the real interview are not known. The second question in that session was l009 (shortest_word_distance).

## Problem

You receive a list of non-negative integers. Write all of them side by side, in any order you like, so that the digits read as one long number. Every integer must be used exactly once, and its own digits must stay together and in order.

Implement `largest_number(values)`, which returns the largest number that can be formed this way. Return it as a string, because it may be too large for a machine integer.

## Examples

The source gives no examples. All of these are mine:

```text
[10, 2]          -> "210"
[7, 72, 70, 4]   -> "772704"
[12, 121]        -> "12121"
[8, 0, 0]        -> "800"
[0, 0]           -> "0"
[5]              -> "5"
```

In the second example, "772704" is 7, 72, 70, 4 in that order. In the third example, the other order gives "12112", which is smaller.

## Constraints

- The list is not empty, and every value is a non-negative integer. (Both limits come from the source.)
- The source gives no limit on the list length or on the size of a value. I plan for about $10^5$ values of up to 10 digits.

## Variants

The source lists no variants. These three are mine:

1. **Smallest number:** Implement `smallest_number(values)`. It joins all the integers to form the smallest number. Zeros may come first, and the returned string drops them. For example, `[0, 12, 5]` gives `"125"`, and `[7, 72, 70, 4]` gives `"470727"`.
2. **Smallest number that starts with a nonzero integer:** Implement `smallest_number_nonzero_start(values)`. The first integer in the order must not be 0, unless every value is 0. For example, `[0, 5, 3]` gives `"305"`, and `[0, 12, 121]` gives `"120121"`.
3. **Use exactly `count` of the integers:** Implement `largest_number_choosing(values, count)`. It picks `count` list entries and joins them to form the largest number. For example, `[9, 80, 7, 81]` with `count = 2` gives `"8180"`.

## Follow-ups

The source lists no follow-ups. These five are mine:

1. How do you know that your order gives the largest number? Prove it.
2. What are the time and space costs in terms of the number of values and their digit lengths?
3. Your language only lets you sort by a key, with no custom comparison. What do you do?
4. Can you do better than $O(n \log n)$ comparisons when every value has at most 10 digits?
5. The list does not fit in the memory of one machine. How do you produce the answer?

## Assumptions

- Integers are written in base 10 with no sign and no leading zeros, so 0 is written as "0".
- Equal values at different positions are separate entries, and each one is used once.
- Two orders can give the same string, for example with 1 and 11. Only the string is returned, so either order is fine.
- When every used value is 0, the answer is the single character "0", in the base problem and in all three variants.
- An empty list raises `ValueError`. A negative value, a `bool` or anything else that is not an `int` also raises `ValueError`.
- In `largest_number_choosing`, `count` must be an `int` from 1 to the length of the list. Any other value raises `ValueError`.
- The functions do not change the caller's list.
- Each value has at most 4300 digits, because Python refuses by default to convert longer integers to text.
