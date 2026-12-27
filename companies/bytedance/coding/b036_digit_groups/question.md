# b036: Repeatedly replace digit groups with their sums

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** intern or new grad | **Round:** online assessment | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

This is a reported ByteDance interview (Sep 2026). The rules were available on a full question page and in a short listing card. They showed no example, gave no size limits, and did not state the allowed range of `k`. The bank adds one note: the task matches LeetCode 2243.

## Problem

You receive a string `digits` that holds decimal digits, and an integer `k`.

Repeat the following round while the string has more than `k` characters:

1. Cut the string from left to right into groups of `k` digits. The last group may be shorter.
2. Add up the digits inside each group, and write each sum as a decimal number.
3. Join these sums in the same order. The joined string replaces the old one.

Return the string as soon as it has at most `k` characters. A string that is short enough at the start is returned as it is.

## Examples

The source shows no example. All eight examples were written for this bank and worked out by hand.

| # | `digits` | `k` | Rounds | Result |
|---|---|---|---|---|
| 1 | `"1234567"` | 3 | `"1234567"` → `"6157"` → `"127"` | `"127"` |
| 2 | `"00000"` | 2 | `"00000"` → `"000"` → `"00"` | `"00"` |
| 3 | `"999"` | 2 | `"999"` → `"189"` → `"99"` | `"99"` |
| 4 | `"9999"` | 2 | `"9999"` → `"1818"` → `"99"` | `"99"` |
| 5 | `"100"` | 2 | `"100"` → `"10"` | `"10"` |
| 6 | `"42"` | 2 | none | `"42"` |
| 7 | `"007"` | 3 | none | `"007"` |
| 8 | `""` | 3 | none | `""` |

In the first round of example 1, the groups are `123`, `456` and `7`. Their sums are 6, 15 and 7, so the new string is `"6157"`.

## Constraints

- The string holds only the digits `0` to `9`.
- The source did not confirm the range of `k`. For practice, assume `k >= 2`.
- The source gives no length limit. For practice, assume up to 200,000 digits. This limit is the bank's choice.
- The source suggests about 15 minutes for the code and 10 minutes for hand traces.

## Variants

The source reports no variant. These four were added for practice.

1. **Full history:** Return every string in order, from the input to the answer. The number of rounds is the length of this list minus 1.
2. **In place:** The digits arrive as a list with one character per cell. Overwrite the list, use `O(1)` extra space, and return the length of the answer.
3. **Any `k` from 1:** Accept `k = 1` too, and return `None` when the process never ends.
4. **Stream:** The digits arrive one at a time, and there are too many to store. Support `push(digit)` and `result()`, where `result()` gives the answer for all digits so far.

## Follow-ups

The source reports no follow-up. The third question comes from a warning in its notes, and the others were added for practice.

1. How do you know that the loop ends when `k >= 2`?
2. How many rounds can there be, and what is the total running time over all rounds?
3. What happens when `k = 1`, and what should the function do?
4. Can you skip the simulation and compute the answer from the digit sum of the whole input?
5. How would you use several threads or machines on a very long input?
6. The assessment has hidden tests and the statement shows no example. Which cases do you test yourself?

## Assumptions

The source does not state these points, except where noted, so each one is a choice of this bank.

- **Range of `k`:** The base problem needs `k >= 2`, which is also the unconfirmed practice assumption in the source. A smaller value, a Boolean or a value that is not an integer raises `ValueError`, even when the string is already short.
- **Boundary:** A string with exactly `k` characters is finished, and no round runs on it. A string with `k + 1` characters gets at least one round.
- **Unchanged length:** A round can leave the length the same, as in example 3. The process still continues, because only the length limit stops it.
- **Zeros:** A group of zeros becomes a single `"0"`. The answer keeps its leading zeros, because it is a string.
- **Empty string:** The answer for `""` is `""`.
- **Characters:** Only the ten ASCII digits are allowed. A sign, a space, a letter or a digit from another script raises `ValueError`.
- **In place:** The cells after the returned length hold leftover data, and the caller ignores them.
- **Variant 3:** With `k = 1`, a string of at most one character is returned, and a longer one gives `None`. A value below 1 raises `ValueError`.
- **Stream:** `result()` does not change the state, so more digits may follow it. Before the first digit it returns `""`. A `push` of anything other than one digit raises `ValueError`.
