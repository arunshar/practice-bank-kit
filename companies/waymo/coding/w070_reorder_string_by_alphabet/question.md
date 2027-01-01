# w070: Reorder a string to follow a given character order

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 45 minutes | **Reported:** Jan 2026 (last asked 23 Jan 2026, and the linked report is from Mar 2026) | **Mentions:** 1 (frequency label: single report) | **Difficulty:** easy

**Source:** a reported Waymo interview (Jan 2026). The source gives the rules and solving notes, and it says that the task equals LeetCode 791. It gives no example with data and no limits.

## Problem

You receive two strings, `target` and `order`. No character appears twice in `order`, so `order` defines a custom alphabet.

Rearrange the characters of `target`. Take any two different characters `x` and `y` that both appear in `order`. If `x` comes before `y` in `order`, then every `x` must come before every `y` in the result.

A character of `target` that is not in `order` may stand anywhere in the result. The result must use every character of `target` exactly as often as `target` does.

Write `reorder(target, order) -> str`. Any valid result is accepted.

## Examples

The source shows no examples. All of these are mine.

| `target` | `order` | One valid result | Reason |
|---|---|---|---|
| `"cabba"` | `"cba"` | `"cbbaa"` | This is the only valid result. |
| `"cabbad"` | `"cba"` | `"cbbaad"` | The `d` may stand anywhere, so `"dcbbaa"` is valid too. |
| `"xyzzy"` | `"zx"` | `"zzxyy"` | Both `y` characters are free. |
| `"Ab"` | `"bA"` | `"bA"` | Upper and lower case are different characters. |
| `"hello"` | `""` | `"hello"` | Without an order, every arrangement is valid. |
| `""` | `"abc"` | `""` | There is nothing to arrange. |

## Constraints

The source states no limits. I chose these.

- `target` and `order` have between 0 and 200000 characters each.
- Any Unicode character may appear.

## Variants

Variants 1 and 2 come from the source, which calls the second one a common extra question for the L5 level. Variant 3 is mine. The signatures are mine.

1. **Long order, short targets:** `order` is very long, and many short targets arrive one after another. Write a class `FixedOrder(order)` with the method `reorder(target) -> str`. A call should not read the whole order again.
2. **Longest part that is already in order:** Replace each character of `target` by its position in `order`, and keep the sequence as it stands. Return the length of the longest increasing subsequence of these positions. Write `longest_in_order(target, order, strict=True) -> int`. With `strict=False`, equal positions may follow each other. For `target = "bacab"` and `order = "cba"`, the results are `2` and `3`.
3. **Other characters do not move:** Each character that is not in `order` must keep its index. Write `reorder_keep_others(target, order) -> str`. For `target = "a-b-c"` and `order = "cba"`, the result is `"c-b-a"`.

## Follow-ups

The source mentions the topic of the first one. The others are likely ones that I chose.

1. Which slower method needs less code, and when would you still choose it?
2. What does the result of variant 2 tell you about the number of characters that have to move?
3. `target` does not fit into memory. What changes?
4. `order` may now contain the same character twice. What should happen?
5. How do you test a function that has many correct results?

## Assumptions

- **Equal characters:** The rule compares two different characters. Copies of one character are equal, so their order among themselves cannot be seen.
- **Free characters:** My code puts them at the end, in the order in which they appear in `target`. The tests accept every valid result.
- **Order without repeats:** The source calls `order` a permutation. The functions raise `ValueError` when it repeats a character.
- **Characters that are only in `order`:** They do not appear in the result.
- **Character:** A character is one Unicode code point, as in a Python string. An accent that is stored as its own code point counts as its own character.
- **Variant 2, other characters:** Characters outside `order` have no position, so they are skipped. The source does not say this.
- **Variant 2, equal characters:** The source does not say whether equal positions may follow each other. The default follows the word "increasing" strictly.
